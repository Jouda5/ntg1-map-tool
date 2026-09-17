"""Probe whether local link references account for extra reference-domain blocks."""
import bisect
import collections
import json
from local_tail_probe import parse_tail


def main():
    fixtures = json.load(open('outputs/reference-context-fixtures-v11.json'))
    baseline = json.load(open('outputs/reference-full-paths-v12.json'))
    paths = baseline['paths']
    headers = json.load(open('outputs/vector-header-inventory-v13.json'))
    if len({fixtures['iso'],baseline['source_iso'],headers['iso']}) != 1 or any(d['verified_manifest_files'] != 9 for d in (fixtures,baseline,headers)):
        raise ValueError('Mismatched or incompletely verified source fixtures')
    inventory = {m['member']: m for m in headers['members']}
    grouped = collections.defaultdict(list)
    for p in paths:
        if p['status'] == 'unique':
            grouped[p['member']].append(p)
    totals, examples, candidate_failures = collections.Counter(), [], []
    for f in fixtures['fixtures']:
        edges = {e['recordOffset']: e for e in f['lower']['edges']}
        blocks = f['block_offsets']
        points = f['lower']['points']
        cutoff = inventory[f['member']]['cutoff_ordinals'][0]
        nodeblocks = [bisect.bisect_right(blocks, p['recordOffset'])-1 for p in points]
        incident, dependencies, referring = collections.defaultdict(list), {}, collections.defaultdict(set)
        for d,e in edges.items():
            incident[e['from']].append(d); incident[e['to']].append(d)
            records = parse_tail(e['attributeContext']['localTail']) if e['attributeContext']['localMode'] else []
            deps = []
            for record in records:
                block = record['block'] if record['block'] is not None else bisect.bisect_right(blocks,d)-1
                target = blocks[block] + (record['target'] & ~1)
                assert target in edges
                deps.append((record, target))
                referring[target].add(d)
            dependencies[d] = deps
        counts = collections.Counter()
        for p in grouped[f['member']]:
            explicit = {r['command']['absoluteWord'] >> 16 for r in p['runs']}
            wanted = set(p['compact01_block_ordinals'])
            nodes = {n for r in p['runs'] for n in r['nodes']}
            adjacent_edges = {d for n in nodes for d in incident[n]}
            basic = {nodeblocks[n] for d in adjacent_edges for n in (edges[d]['from'], edges[d]['to']) if nodeblocks[n]<cutoff} - explicit
            deps = {target for d in adjacent_edges for _,target in dependencies[d]}
            dep_blocks = {nodeblocks[n] for target in deps for n in (edges[target]['from'],edges[target]['to']) if nodeblocks[n]<cutoff}
            candidate = (basic | dep_blocks) - explicit
            def referenced_blocks(descriptors):
                return {nodeblocks[n] for d in descriptors for n in (edges[d]['from'],edges[d]['to']) if nodeblocks[n]<cutoff}
            outgoing_path = {target for d in p['descriptor_bytes'] for _,target in dependencies[d]}
            incoming_path = {source for d in p['descriptor_bytes'] for source in referring[d]}
            end_filtered = {target for d in adjacent_edges for record,target in dependencies[d]
                            if edges[d]['to' if record['header']&0x20 else 'from'] in nodes}
            compact_incident = {target for d in adjacent_edges for record,target in dependencies[d] if not record['header']&0x100}
            compact_selected = {target for d in adjacent_edges for record,target in dependencies[d]
                                if not record['header']&0x100 and edges[d]['to' if record['header']&0x20 else 'from'] in nodes}
            for label, ds in [('outgoing_path',outgoing_path),('incoming_path',incoming_path),
                              ('both_path',outgoing_path|incoming_path),('incident_selected_end',end_filtered),
                              ('compact_incident',compact_incident),('compact_selected_end',compact_selected)]:
                proposed = (basic | referenced_blocks(ds)) - explicit
                counts[label+'_exact'] += proposed == wanted
                counts[label+'_covers'] += wanted <= proposed
                if label in ('compact_incident','compact_selected_end') and proposed != wanted:
                    candidate_failures.append({'rule':label,'member':f['member'],'higher_descriptor_byte':p['higher_descriptor_byte'],
                        'explicit_blocks':sorted(explicit),'expected':sorted(wanted),'proposed':sorted(proposed),
                        'extra_blocks':sorted(proposed-wanted),'missing_blocks':sorted(wanted-proposed),
                        'path_descriptor_bytes':p['descriptor_bytes'],'dependency_descriptor_bytes':sorted(ds)})
            counts['paths'] += 1
            counts['exact_neighbor_plus_local_refs'] += candidate == wanted
            counts['covers_expected'] += wanted <= candidate
            counts['no_extra_blocks'] += candidate <= wanted
            if basic != wanted:
                evidence = []
                for d in adjacent_edges:
                    for record,target in dependencies[d]:
                        target_nodes = (edges[target]['from'],edges[target]['to'])
                        if {nodeblocks[n] for n in target_nodes} & (wanted-basic):
                            evidence.append({'source_descriptor_byte': d, 'target_descriptor_byte': target,
                                             'record': record, 'target_node_blocks': [nodeblocks[n] for n in target_nodes]})
                examples.append({'member':f['member'],'higher_descriptor_byte':p['higher_descriptor_byte'],
                                 'expected':sorted(wanted),'basic':sorted(basic),'with_local_references':sorted(candidate),
                                 'with_compact_references':sorted((basic|referenced_blocks(compact_incident))-explicit),
                                 'evidence':evidence})
        print(f['member'],dict(counts),flush=True);totals.update(counts)
    from pathlib import Path
    Path('outputs/local-link-dependencies-v14.json').write_text(json.dumps({'source_iso':fixtures['iso'],'verified_manifest_files':9,
        'totals':totals,'previous_counterexamples':examples,'candidate_failures':candidate_failures,
        'limitations':'Local addresses are independently validated. All block-list generation rules here are hypotheses, including bit-5 endpoint selection. Raw control bits and prefix values retain unassigned meanings. Baseline paths remain conditional.'},indent=2)+'\n')
    print('TOTAL',dict(totals))
    print('PREVIOUS COUNTEREXAMPLES',[(e['member'],e['higher_descriptor_byte'],e['with_local_references'],len(e['evidence'])) for e in examples])


if __name__ == '__main__':
    main()
