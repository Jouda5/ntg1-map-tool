"""v24 independent byte, numerical-certificate and cohort checks."""
import collections
import hashlib
import itertools
import json
import math
from pathlib import Path


def verify_bound(record,bound):
    pts=record['points'];r=bound['radius_native'];sxlo,sxhi=bound['x_scale_interval'];sy=bound['y_scale'];pad=bound['outward_numerical_margin']
    ox,oy=pts[0]['x'],pts[0]['y'];centres=[(p['x']-ox,p['y']-oy) for p in pts]
    # Backward DP, independently recomputing every corner-to-corner edge.
    corners=list(itertools.product((-1,1),repeat=2));values={c:0. for c in corners}
    for a,b in reversed(list(zip(centres,centres[1:]))):
        following={}
        for ca in corners:
            following[ca]=max(value+math.hypot((b[0]+r*cb[0]-a[0]-r*ca[0])*sxhi,(b[1]+r*cb[1]-a[1]-r*ca[1])*sy) for cb,value in values.items())
        values=following
    assert math.isclose(max(values.values())+pad,bound['upper'],abs_tol=1e-7)
    units=bound['lower_dual_vectors'];assert len(units)==len(pts)-1
    assert all(math.hypot(*u)<=1 for u in units)
    gradient=[[-units[0][0],-units[0][1]]]+[[a[0]-b[0],a[1]-b[1]] for a,b in zip(units,units[1:])]+[units[-1]]
    dual=sum((b[0]-a[0])*sxlo*u[0]+(b[1]-a[1])*sy*u[1] for a,b,u in zip(centres,centres[1:],units))-r*sum(abs(g[0])*sxlo+abs(g[1])*sy for g in gradient)
    assert math.isclose(max(0,dual-pad),bound['lower'],abs_tol=1e-7)


def main():
    blob=Path('outputs/precision-ordering-v24.json').read_bytes();d=json.loads(blob)
    assert d['verified_manifest_files']==9
    for name,h in d['input_sha256'].items():assert hashlib.sha256(Path('outputs',name).read_bytes()).hexdigest()==h
    raw=json.loads(Path('outputs/geometry-input-fixtures-v24.json').read_text())
    assert raw['iso']==d['iso'] and raw['selection_sha256']==d['selection_sha256']
    selection=Path('work/geometry-input-selection-v24.json').read_bytes();assert hashlib.sha256(selection).hexdigest()==d['selection_sha256']
    selected=json.loads(selection)
    for name,h in selected['input_sha256'].items():assert hashlib.sha256(Path('outputs',name).read_bytes()).hexdigest()==h
    case_keys=lambda rs:{(r['member'],r['source'],r['target'],tuple(r['prefix'])) for r in rs}
    assert case_keys(selected['requests'])==case_keys([c['request'] for c in d['cases']]) and len(d['cases'])==92
    checked=set()
    with open(d['iso'],'rb') as handle:
        for m in raw['members']:
            nodes={n['point_index']:n for n in m['nodes']}
            for c in m['cases']:
                for index in c['node_indices']:
                    n=nodes[index];key=(m['member'],n['record']['recordOffset'])
                    if key in checked:continue
                    checked.add(key)
                    handle.seek(n['iso_byte_offset']);words=n['record']['words']+[n['backlink_word']]
                    assert handle.read(2*len(words))==b''.join(w.to_bytes(2,'big') for w in words)
    counts=collections.Counter()
    for r in d['length_cases']:
        for name in ('half_cell','one_unit_cell'):verify_bound(r,r[name])
        q=r['request']['prefix'][2];step=4**(q>>12);q=(q&4095)*step
        for label,low,high in [('floor',q,q+step),('nearest',q-step/2,q+step/2),('ceil',q-step,q)]:
            reject=r['half_cell']['upper']<low or r['half_cell']['lower']>high
            assert reject==r['half_cell_disjoint'][label];counts[label]+=reject
    assert len(d['length_cases'])==28 and counts=={'floor':6,'nearest':4,'ceil':2}
    assert sum(c['reverse_greedy_status']=='branch' for c in d['cases'])==72
    assert all(c['path_certificate']['unique_simple_boundary_excluding_path'] for c in d['cases'])
    assert len(d['cost_difference_counterexamples'])==0
    assert sum(bool(c['metadata_words']) for c in d['cases'])==12
    fr=next(r for r in d['length_cases'] if r['request']['member']=='ED722_FR9N_1.xac' and r['request']['source']==356244)
    nl=next(r for r in d['length_cases'] if r['request']['member']=='ED722_NL10_1.xac' and r['request']['source']==534978)
    assert fr['half_cell']['upper']<184.5
    assert nl['one_unit_cell']['lower']>99
    out={'input_sha256':hashlib.sha256(blob).hexdigest(),'iso':d['iso'],'verified_manifest_files':9,
         'source_node_records_rechecked':len(checked),'length_bound_pairs_rechecked':28,
         'half_cell_rejections':counts,'fr9n_upper':fr['half_cell']['upper'],'nl10_one_unit_lower':nl['one_unit_cell']['lower'],
         'limitations':'Numerical enclosures with explicit outward margins; source bytes, backward DP and feasible dual vectors checked independently. Graph certificates and cost models remain conditional on boundary exclusions and the stated geometry/rounding assumptions.'}
    Path('outputs/precision-ordering-verification-v24.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS:',len(checked),'source node records; 28 forward/reverse bound records; retained source and cohort identities')


if __name__=='__main__':main()
