"""v25 stored-coordinate integer kernel screen on existing audited cohorts."""
import collections
import hashlib
import json
from pathlib import Path
from integer_cost_probe import angular_range
from integer_geometry_kernels import VECTOR_MODELS, LENGTH_MODELS, ANGLE_MODELS, vector_sets, predictions


def main():
    provenance = []
    def read(name):
        b = Path('outputs',name).read_bytes()
        provenance.append({'file':name,'sha256':hashlib.sha256(b).hexdigest()})
        return json.loads(b)
    table = read('cost-tables-v17.json')
    summary = read('local-summary-fixtures-v17.json')
    graph = read('reference-context-fixtures-v11.json')
    short = read('junction-pair-validation-v23.json')
    assert all(d['verified_manifest_files'] == 9 and d['iso'] == summary['iso'] for d in (graph,short))
    grouped = collections.defaultdict(list)
    for r in summary['records']: grouped[r['member']].append(r)
    stats = collections.defaultdict(lambda:collections.defaultdict(lambda: {
        'records':0,'unsupported_angles':0,'length':collections.Counter(), 'angle':collections.Counter(),
        'joint':collections.Counter(), 'length_abs_error':collections.Counter(), 'angle_interval_error':collections.Counter()}))
    cases = []; compact = []; hist = collections.defaultdict(collections.Counter)

    def evaluate(r,points,attrs,descriptors,cohort):
        ws = {table['primaryValues'][64*((a>>10)&7)+8*(a&7)+((a>>5)&7)] for a in attrs[1:-1]}
        fs = {table['auxiliaryValues'][a&7] for a in attrs}
        if r['prefix'][0]&7 != 7 or r['prefix'][2]>>12 or len(ws) != 1 or len(fs) != 1: return
        weight,factor = next(iter(ws)),next(iter(fs))
        target = angular_range(r['prefix'][2],r['prefix'][1],weight,factor)
        assert target is not None
        row = {k:r[k] for k in ('member','source','target','prefix','source_end','target_end')}
        row.update(points=points,attributes=attrs,descriptors=descriptors,weight=weight,factor=factor,
                   angular_range=target,cohort=cohort)
        compact.append(row)
        hist[cohort][str(len(points)-3)] += 1
        retained = dict(row,models={})
        for mode,vs in vector_sets(points).items():
            ls,ars,unsupported = predictions(vs); c = stats[cohort][mode]; c['records'] += 1
            c['unsupported_angles'] += unsupported is not None
            lm = [k for k,v in ls.items() if v == r['prefix'][2]]
            am = [k for k,v in ars.items() if target[0] <= v <= target[1]]
            c['length'].update(lm); c['angle'].update(am)
            c['joint'].update(f'{l}|{a}' for l in lm for a in am)
            for k,v in ls.items(): c['length_abs_error'][k] += abs(v-r['prefix'][2])
            for k,v in ars.items(): c['angle_interval_error'][k] += max(target[0]-v,0,v-target[1])
            if cohort == 'short_regression':
                retained['models'][mode] = {'lengths':ls,'angular_values':ars,'unsupported':unsupported,
                                           'length_matches':lm,'angle_matches':am}
        if cohort == 'short_regression': cases.append(retained)

    for f in graph['fixtures']:
        ps=f['lower']['points']; es={e['recordOffset']:e for e in f['lower']['edges']}
        for r in grouped[f['member']]:
            seq=[(es[r['source']],r['source_end']==1)]+[(es[e['descriptor']],e['forward']) for e in r['path']]+[(es[r['target']],r['target_end']==0)]
            ns=[(e['from'],e['to']) if forward else (e['to'],e['from']) for e,forward in seq]
            assert all(a[1]==b[0] for a,b in zip(ns,ns[1:]))
            pts=[ps[ns[0][0]]]+[ps[b] for _,b in ns]
            attrs=[e['attributeDecoding']['expandedDictionaryWord'] for e,_ in seq]
            evaluate(r,[[p['x'],p['y']] for p in pts],attrs,[e['recordOffset'] for e,_ in seq],'discovery')
        print('Integer geometry:',f['member'],flush=True)
    for r in short['short_controls']:
        evaluate(r,[[p['x'],p['y']] for p in r['points']],r['attributes'],
                 [r['source']]+r['path_descriptors']+[r['target']],'short_regression')
    winners = {}
    for cohort,models in stats.items():
        winners[cohort] = sorted([{'vector':mode,'pipeline':k,'matches':v,'records':c['records']}
                                for mode,c in models.items() for k,v in c['joint'].items()],
                               key=lambda r:(-r['matches'],r['vector'],r['pipeline']))[:12]
        # Include zero-match models, making the full hypothesis denominator explicit.
        for c in models.values():
            for l in LENGTH_MODELS: c['length'].setdefault(l,0)
            for a in ANGLE_MODELS: c['angle'].setdefault(a,0)
            for l in LENGTH_MODELS:
                for a in ANGLE_MODELS: c['joint'].setdefault(f'{l}|{a}',0)
    # Keep identities and predictions for every failure of the discovery leader.
    leader=winners['discovery'][0]; failures=[]
    lkey,akey=leader['pipeline'].split('|')
    for r in compact:
        ls,ars,unsupported=predictions(vector_sets(r['points'])[leader['vector']])
        a=ars.get(akey); ok=ls[lkey]==r['prefix'][2] and a is not None and r['angular_range'][0]<=a<=r['angular_range'][1]
        if not ok: failures.append(dict({k:r[k] for k in ('member','source','target','cohort')},
                                  length=ls[lkey],target_length=r['prefix'][2],angular=a,target_angular=r['angular_range'],unsupported=unsupported))
    metadata={'iso':summary['iso'],'verified_manifest_files':9,'inputs':provenance,
              'kernel_sha256':hashlib.sha256(Path('work/integer_geometry_kernels.py').read_bytes()).hexdigest(),
              'limitations':'Fixed control screen on reused discovery/regression members, not fresh validation or decoded vendor arithmetic. Angular targets inferred from stored cost/length. No fitted parameters. Ground metric remains empirical; absolute-plane origin zero is a fixed control. Zero headings remain unsupported.'}
    Path('outputs/integer-geometry-inputs-v25.json').write_text(json.dumps(dict(metadata,records=compact),separators=(',',':'))+'\n')
    Path('outputs/integer-geometry-v25.json').write_text(json.dumps(dict(metadata,statistics=stats,
        winners=winners,interior_edge_histogram=hist,short_controls=cases,discovery_leader_failures=failures),indent=2)+'\n')
    print('WINNERS',json.dumps(winners,indent=2))


if __name__ == '__main__': main()
