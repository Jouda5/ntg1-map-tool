"""Raw-source certificates for small v26 scale/rounding counterexamples."""
import hashlib
import json
import math
from fractions import Fraction as F
from pathlib import Path
from coefficient_constraints import nearest_component,nearest_norm,encode
from verify_vector_metrics import intervals,measure
from verify_integer_geometry import independent
from joint_integer_geometry import solve as precision_witness


def main():
    files=['geometry-input-fixtures-v26.json','integer-geometry-validation-v25.json','coefficient-context-v26.json']
    blobs={n:Path('outputs',n).read_bytes() for n in files};raw,source,context=[json.loads(blobs[n]) for n in files]
    assert all(d['verified_manifest_files']==9 and d['iso']==raw['iso'] for d in (source,context))
    selected=Path('work/geometry-input-selection-v26.json').read_bytes();assert hashlib.sha256(selected).hexdigest()==raw['selection_sha256']
    for n,h in json.loads(selected)['input_sha256'].items():assert hashlib.sha256(Path('outputs',n).read_bytes()).hexdigest()==h
    index={(r['member'],r['source'],r['target']):r for r in source['records']};checked=set();cases=[];keys=set()
    with open(raw['iso'],'rb') as handle:
        for m in raw['members']:
            ns={n['point_index']:n for n in m['nodes']};es={e['recordOffset']:e for e in m['edges']}
            for c in m['cases']:
                req=c['request'];key=m['member'],req['source'],req['target'];r=index[key];keys.add(key)
                def other(e,n):
                    assert n in (e['from'],e['to'])
                    return e['to'] if e['from']==n else e['from']
                ids=c['node_indices'];ids=[other(es[req['source']],ids[0])]+ids+[other(es[req['target']],ids[-1])]
                points=[[ns[i]['point']['x'],ns[i]['point']['y']] for i in ids]
                assert points==r['points'] and req['prefix']==r['prefix'] and c['path_descriptors']==r['descriptors'][1:-1]
                for i in ids:
                    n=ns[i];ident=m['member'],n['record']['recordOffset']
                    if ident in checked:continue
                    checked.add(ident);words=n['record']['words']+[n['backlink_word']]
                    handle.seek(n['iso_byte_offset']);assert handle.read(len(words)*2)==b''.join(w.to_bytes(2,'big') for w in words)
                if req['source']>req['target']:continue
                report=dict(member=m['member'],source=req['source'],target=req['target'],prefix=req['prefix'],points=points,
                            angular_range=r['angular_range'],node_records=[ns[i]['record']['recordOffset'] for i in ids],
                            node_metadata_words=[ns[i]['metadata_words'] for i in ids],node_coordinate_word_counts=[ns[i]['record']['coordinateWords'] for i in ids],
                            interior_payloads=[es[d]['attributeWords'] for d in c['path_descriptors']])
                if m['member']=='ED722_SP3A_1.xac' and req['source']==230414:
                    scales=[F(3,2)-F(1,1000000),F(3,2)];values=[]
                    for s in scales:
                        xy=[(b[0]-a[0],b[1]-a[1]) for a,b in zip(points[1:-2],points[2:-1])]
                        lens=[nearest_norm(nearest_component(dx,s),dy) for dx,dy in xy]
                        values.append(dict(scale=encode(s),rounded_lengths=lens,total=sum(lens)))
                    assert [v['total'] for v in values]==[27,29] and req['prefix'][2]==28
                    report['length_jump_certificate']=values
                if m['member']=='ED722_SP3A_1.xac' and req['source']==146962:
                    values=[]
                    for lo,hi in intervals(points,F(3,2),F(17,10)):
                        l,a=measure(points,(lo+hi)/2);assert l==18 and a!=183
                        values.append(dict(interval=encode([lo,hi]),length=l,angular=a))
                    report['angular_gap_certificate']=values
                if m['member']=='ED722_SP3A_1.xac':
                    report['conditional_precision_witness']=precision_witness(points,req['prefix'][2],r['angular_range'],radius=.49,kernel='native_integer')
                    trial=report['conditional_precision_witness']
                    if trial['feasible_on_grid']:
                        assert [[math.floor(v+.5) for v in p] for p in trial['witness']]==points
                        l,a=independent(trial['witness']);assert l==req['prefix'][2] and r['angular_range'][0]<=a<=r['angular_range'][1]
                cases.append(report)
    assert len(keys)==12 and len(cases)==6
    out=dict(iso=raw['iso'],verified_manifest_files=9,input_sha256={n:hashlib.sha256(b).hexdigest() for n,b in blobs.items()},
             source_node_records_rechecked=len(checked),directional_cases_checked=len(keys),cases=cases,
             limitations='Six selected physical cases, not fresh validation. Raw node words/backlinks and chain/boundary coordinates checked. Length jump assumes nearest integer X and Euclidean edge lengths; angular gaps assume nearest absolute degree headings. Precision witnesses are target-conditioned possibilities, not recovered source geometry.')
    Path('outputs/metric-counterexamples-v26.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PASS:',len(checked),'raw node records;',len(keys),'directional cases; exact length and angular gap certificates')


if __name__=='__main__':main()
