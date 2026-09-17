"""Test block-list hypotheses against independently constrained paths.

All comparisons remain conditional on the reference count interpretation. No
candidate selects legal routes or replaces the stored compact block lists.
"""
import bisect
import collections
import json
from pathlib import Path
from reference_command_probe import load_fixture, geographic
from reference_path_constraints import constrain


def restrict_graph(incident, node_blocks, allowed):
    """Induced graph on nodes whose physical blocks are in the proposed domain."""
    return {n: [step for step in steps if node_blocks[step[2]] in allowed]
            for n, steps in incident.items() if node_blocks[n] in allowed}


def main():
    fixtures = json.load(open('outputs/reference-context-fixtures-v11.json'))
    baseline = json.load(open('outputs/reference-full-paths-v12.json'))
    inventory = json.load(open('outputs/vector-header-inventory-v13.json'))
    if len({fixtures['iso'], baseline['source_iso'], inventory['iso']}) != 1:
        raise ValueError('Mismatched source images')
    if any(d['verified_manifest_files'] != 9 for d in (fixtures, baseline, inventory)) or inventory['errors']:
        raise ValueError('Incomplete strict source validation')
    headers = {m['member']: m for m in inventory['members']}
    paths_by_member = collections.defaultdict(list)
    for p in baseline['paths']:
        paths_by_member[p['member']].append(p)
    totals, cohorts = collections.Counter(), collections.defaultdict(collections.Counter)
    member_summaries, counterexamples, filtered, features = [], [], [], []
    for f in fixtures['fixtures']:
        low, incident, anchor = load_fixture(f)
        header = headers[f['member']]
        blocks = f['block_offsets']
        if [b['offset'] for b in header['blocks']] != blocks or header['member_offset'] != f['member_offset']:
            raise ValueError('Fixture/header block disagreement')
        node_blocks = [bisect.bisect_right(blocks, p['recordOffset'])-1 for p in low['points']]
        cutoff, third = header['cutoff_ordinals'][0], header['cutoff_ordinals'][2]
        counts = collections.Counter()
        restricted_cache = {}
        # Candidate: entire connected components in bands between the first
        # and third boundaries, attached directly to any path node.
        component = {}
        component_blocks = []
        for n, block in enumerate(node_blocks):
            if not cutoff <= block < third or n in component:
                continue
            idx = len(component_blocks)
            pending, used = [n], set()
            component[n] = idx
            while pending:
                v = pending.pop()
                used.add(node_blocks[v])
                for _, _, q in incident.get(v, []):
                    if cutoff <= node_blocks[q] < third and q not in component:
                        component[q] = idx
                        pending.append(q)
            component_blocks.append(used)
        for p in paths_by_member[f['member']]:
            explicit = {r['command']['absoluteWord'] >> 16 for r in p['runs']}
            b01, b10 = set(p['compact01_block_ordinals']), set(p['compact10_block_ordinals'])
            allowed = explicit | b01
            if p['status'] == 'ambiguous':
                key = tuple(sorted(allowed))
                if key not in restricted_cache:
                    restricted_cache[key] = restrict_graph(incident, node_blocks, allowed)
                graph = restricted_cache[key]
                results = []
                for run in p['runs']:
                    initial = anchor(run['command'])
                    if node_blocks[initial[1]] not in allowed or node_blocks[initial[2]] not in allowed:
                        result = {'status': 'anchor_outside_domain'}
                    else:
                        result = constrain(graph, initial, run['target_nodes'], run['command']['opcode'])
                        if result['status'] == 'unique':
                            result['descriptor_bytes'] = [low['edges'][i]['recordOffset'] for i in result.pop('edges')]
                    results.append(result)
                states = {r['status'] for r in results}
                status = next((s for s in ('anchor_outside_domain', 'no_walk', 'budget_exceeded', 'ambiguous') if s in states), 'unique')
                counts['filtered_ambiguous_paths_'+status] += 1
                candidate = {'member': f['member'], 'higher_descriptor_byte': p['higher_descriptor_byte'],
                             'allowed_blocks': sorted(allowed), 'status': status, 'runs': results}
                if status == 'unique':
                    ordered_nodes, descriptors = [], []
                    for result in results:
                        if ordered_nodes and ordered_nodes[-1] != result['nodes'][0]:
                            raise ValueError('Filtered absolute runs do not meet')
                        ordered_nodes.extend(result['nodes'][1:] if ordered_nodes else result['nodes'])
                        descriptors.extend(result['descriptor_bytes'])
                    candidate['descriptor_bytes'] = descriptors
                    candidate['coordinates'] = [geographic(low['points'][n]) for n in ordered_nodes]
                    neighbor01 = {node_blocks[q] for n in ordered_nodes for _, _, q in incident.get(n, [])
                                  if node_blocks[q] < cutoff} - explicit
                    counts['filtered_unique_neighbor01_exact'] += neighbor01 == b01
                    counts['filtered_unique_neighbor01_covered'] += neighbor01 <= b01
                    candidate['neighbor01_candidate'] = sorted(neighbor01)
                    features.append({'type': 'Feature', 'properties': {
                        'member': f['member'], 'higher_descriptor_byte': p['higher_descriptor_byte'],
                        'baseline_status': 'ambiguous', 'allowed_blocks': sorted(allowed),
                        'descriptor_bytes': descriptors,
                        'interpretation': 'Unique only under count, within-run no-backtracking AND explicit+01 node-block domain hypotheses; not confirmed vendor selection or legal routing'},
                        'geometry': {'type': 'LineString', 'coordinates': candidate['coordinates']}})
                filtered.append(candidate)
                continue
            if p['status'] != 'unique':
                raise ValueError('Unexpected baseline path status')
            counts['unique_paths'] += 1
            nodes = {n for r in p['runs'] for n in r['nodes']}
            forward_blocks = {bisect.bisect_right(blocks, d)-1 for d in p['descriptor_bytes']}
            visited_blocks = {node_blocks[n] for n in nodes}
            neighbors = nodes | {q for n in nodes for _, _, q in incident.get(n, [])}
            neighbor_blocks = {node_blocks[n] for n in neighbors}
            neighbor01 = {b for b in neighbor_blocks-explicit if b < cutoff}
            bbox = (min(low['points'][n]['x'] for n in nodes), min(low['points'][n]['y'] for n in nodes),
                    max(low['points'][n]['x'] for n in nodes), max(low['points'][n]['y'] for n in nodes))
            overlaps = {i for i, b in enumerate(header['blocks']) if b['bounds'][0] <= bbox[2] and b['bounds'][2] >= bbox[0]
                        and b['bounds'][1] <= bbox[3] and b['bounds'][3] >= bbox[1]}
            touching_components = {component[q] for n in nodes for _, _, q in incident.get(n, []) if q in component}
            attached_blocks = set().union(*(component_blocks[i] for i in touching_components))
            comparisons = {
                'forward_blocks_within_explicit01': forward_blocks <= allowed,
                'node_blocks_within_explicit01': visited_blocks <= allowed,
                '01_equals_forward_blocks_minus_explicit': b01 == forward_blocks-explicit,
                '01_equals_node_blocks_minus_explicit': b01 == visited_blocks-explicit,
                '01_equals_neighbor_blocks_minus_explicit': b01 == neighbor01,
                '01_covers_neighbor_blocks_minus_explicit': neighbor01 <= b01,
                '10_equals_attached_middle_band_components': b10 == attached_blocks,
                '10_equals_bbox_overlaps_minus_explicit01': b10 == overlaps-allowed,
            }
            counts.update({k: int(v) for k, v in comparisons.items()})
            counts['compact01_entries'] += len(b01)
            counts['compact10_entries'] += len(b10)
            counts['compact01_bbox_overlaps'] += len(b01 & overlaps)
            counts['compact10_bbox_overlaps'] += len(b10 & overlaps)
            if neighbor01 != b01:
                counterexamples.append({'member': f['member'], 'cohort': f['cohort'],
                    'higher_descriptor_byte': p['higher_descriptor_byte'], 'explicit_blocks': sorted(explicit),
                    'compact01': sorted(b01), 'neighbor01_candidate': sorted(neighbor01),
                    'missing_candidate_blocks': sorted(b01-neighbor01), 'extra_candidate_blocks': sorted(neighbor01-b01),
                    'descriptor_bytes': p['descriptor_bytes'], 'native_nodes': [low['points'][n] for n in sorted(nodes)],
                    'coordinates': p['coordinates'], 'compact10': sorted(b10)})
        totals.update(counts)
        cohorts[f['cohort']].update(counts)
        member_summaries.append({'member': f['member'], 'cohort': f['cohort'], 'counts': counts})
        print(f['member'], dict(counts), flush=True)
    report = {'source_iso': fixtures['iso'], 'verified_manifest_files': 9,
              'totals': totals, 'cohorts': cohorts, 'members': member_summaries,
              'neighbor01_counterexamples': counterexamples, 'domain_filtered_ambiguous_paths': filtered,
              'limitations': 'Graph walks retain the baseline count and within-run non-backtracking assumptions. '
              'The explicit+01 induced graph is an additional hypothesis, not a proven routing rule. '
              'Bounding boxes use decoded nodes and stored block extents; curves are unknown. '
              'No observed compact list is replaced by a candidate generation rule.'}
    Path('outputs/reference-block-context-v13.json').write_text(json.dumps(report, indent=2)+'\n')
    Path('outputs/reference-domain-candidates-v13.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, indent=2)+'\n')
    print('TOTAL', dict(totals))


if __name__ == '__main__':
    main()
