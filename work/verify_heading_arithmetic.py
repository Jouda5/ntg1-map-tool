"""Check v23 coverage and the FR9N bound using direct vector angle arithmetic."""
import hashlib
import json
import math
from pathlib import Path


def main():
    blob=Path('outputs/heading-arithmetic-v23.json').read_bytes();d=json.loads(blob)
    for item in d['inputs']:
        assert hashlib.sha256(Path('outputs',item['file']).read_bytes()).hexdigest()==item['sha256']
    old=json.loads(Path('outputs/local-cost-formula-v18.json').read_text())
    key=lambda r:(r['member'],r['source'],r['target'])
    expected={key(r) for r in old['failures']}
    actual={key(r) for r in d['retained_cases'] if r['cohort']=='discovery'}
    assert actual==expected and len(actual)==147
    stats=d['statistics'];assert len(stats['discovery'])==18
    assert all(c['records']==56924 for c in stats['discovery'].values())
    assert stats['discovery']['baseline']['cost_tolerance_matches']==56777
    assert all(c['records']==18 for c in stats['fresh_short_controls'].values())
    raw=json.loads(Path('outputs/geometry-input-fixtures-v22.json').read_text())
    member=next(m for m in raw['members'] if m['member']=='ED722_FR9N_1.xac')
    nodes={n['point_index']:n['point'] for n in member['nodes']};edges={e['recordOffset']:e for e in member['edges']}
    checks=[]
    for c in member['cases']:
        r=c['request'];ids=c['node_indices']
        def outside(e,n):return e['to'] if e['from']==n else e['from']
        points=[nodes[outside(edges[r['source']],ids[0])]]+[nodes[n] for n in ids]+[nodes[outside(edges[r['target']],ids[-1])]]
        attrs=[edges[x]['attributeDecoding']['expandedDictionaryWord'] for x in [r['source']]+c['path_descriptors']+[r['target']]]
        assert len(c['path_descriptors'])==24 and set(attrs)=={0x010110c4}
        vec=[]
        for p,q in zip(points,points[1:]):
            lat=(p['y']+q['y'])*.5*.000009*math.pi/180
            vec.append(((q['x']-p['x'])*111195/72000*math.cos(lat),(q['y']-p['y'])*111195*.000009))
        angular=sum(abs(math.atan2(a[0]*b[1]-a[1]*b[0],a[0]*b[0]+a[1]*b[1]))*180/math.pi for a,b in zip(vec,vec[1:]))
        linear=sum(math.hypot(*v)*100 for v in vec[1:-1])
        bound=linear+angular*181+25*181*(360/256)+24*100
        saved=next(f['bounds'] for f in d['fr9n'] if key(f)==key(r))
        assert math.isclose(bound,saved['all_grids_at_least_256_with_per_edge_metre_rounding_upper_cost'],abs_tol=1e-7)
        assert bound<52152 and saved['fine_grid_family_rejected']
        checks.append({'source':r['source'],'target':r['target'],'upper_cost':bound,'nearest_interval_lower':52152})
    fresh=json.loads(Path('outputs/junction-pair-validation-v23.json').read_text())
    names=set(fresh['selection']['fresh_members'])
    controls=[r for r in fresh['short_controls'] if r['member'] in names]
    assert len(controls)==18 and len({key(r) for r in controls})==18
    assert {key(r) for r in controls}=={key(r) for r in d['retained_cases'] if r['cohort']=='fresh_short_controls'}
    out={'input_sha256':hashlib.sha256(blob).hexdigest(),'discovery_failure_identities_reproduced':147,
         'fixed_models':18,'fresh_short_directional_controls':18,'fr9n_bound_checks':checks,
         'limitations':'Validates declared sample coverage, retained old failures and the stated bound. FR9N appears again as a regression short control; those two views are not additive independent samples.'}
    Path('outputs/heading-arithmetic-verification-v23.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS: all 147 baseline discrepancy identities, 18 fixed models, 18 fresh controls, both independent FR9N bounds')


if __name__=='__main__':main()
