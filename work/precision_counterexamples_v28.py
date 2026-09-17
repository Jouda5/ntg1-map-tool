"""Source-checked v28 axis counterexamples; no writes to recovery inputs."""
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path
from axis_precision_probe import (relaxed, grid_solve, first_quadrant_trig,
    product_interval, symmetric_nearest, certified_heading, nearest_norm, pack)
from x_precision_screen import reachable


def digest(data):
    return hashlib.sha256(data).hexdigest()


def translated_unit_cell_edge(a,b):
    """Enlarge over any common unit-cell translation in [-1/2,+1/2].

    Each vertex offset is beta + epsilon, with common beta in [-1/2,+1/2]
    and independent epsilon in [-1/2,+1/2]. Beta cancels in differences,
    so dx/dy retain +/-1 bounds; mean latitude can shift by a full unit.
    This covers nearest, floor and ceiling cell conventions as supersets.
    """
    dx,dy=b[0]-a[0],b[1]-a[1]
    lat=(F(a[1]+b[1],2)-1)*F(9,1000000),(F(a[1]+b[1],2)+1)*F(9,1000000)
    scale=first_quadrant_trig(lat[1])[0][0]*F(125,81),first_quadrant_trig(lat[0])[0][1]*F(125,81)
    projected=product_interval((F(dx-1),F(dx+1)),scale)
    xmin,xmax=map(symmetric_nearest,projected)
    vectors=[];zero=False
    for x in range(xmin,xmax+1):
        for y in range(dy-1,dy+2):
            if x==y==0:zero=True;continue
            vectors.append([certified_heading(x,y),nearest_norm(x,y),x,y])
    return dict(vectors=vectors,rounded_x_interval=[xmin,xmax],
        rounded_y_interval=[dy-1,dy+1],latitude_interval_degrees=pack(lat),
        scale_interval=pack(scale),zero_vector_enclosed=zero)


def main():
    names=['geometry-input-fixtures-v28.json','integer-geometry-validation-v25.json','cost-tables-v17.json']
    blobs={name:Path('outputs',name).read_bytes() for name in names}
    raw,source,tables=[json.loads(blobs[name]) for name in names]
    selection=Path('work/geometry-input-selection-v28.json').read_bytes()
    assert raw['selection_sha256']==digest(selection)
    assert all(d['iso']==source['iso'] and d['verified_manifest_files']==9 for d in (raw,source))
    for name,value in json.loads(selection)['input_sha256'].items():
        assert digest(Path('outputs',name).read_bytes())==value
    lookup={(r['member'],r['source'],r['target']):r for r in source['records']}
    checked=set();cases=[];directions=0
    with open(source['iso'],'rb') as handle:
        for m in raw['members']:
            ns={n['point_index']:n for n in m['nodes']};es={e['recordOffset']:e for e in m['edges']}
            for c in m['cases']:
                q=c['request'];r=lookup[(m['member'],q['source'],q['target'])];directions+=1
                def other(e,n):
                    assert n in (e['from'],e['to'])
                    return e['to'] if e['from']==n else e['from']
                ids=c['node_indices'];ids=[other(es[q['source']],ids[0])]+ids+[other(es[q['target']],ids[-1])]
                points=[[ns[i]['point']['x'],ns[i]['point']['y']] for i in ids]
                assert points==r['points'] and q['prefix']==r['prefix']
                assert [q['source']]+c['path_descriptors']+[q['target']]==r['descriptors']
                for i in ids:
                    n=ns[i];ident=m['member'],n['record']['recordOffset']
                    if ident in checked:continue
                    checked.add(ident);words=n['record']['words']+[n['backlink_word']]
                    handle.seek(n['iso_byte_offset'])
                    assert handle.read(len(words)*2)==b''.join(w.to_bytes(2,'big') for w in words)
                if q['source']>q['target']:continue
                attrs=[es[d]['attributeDecoding']['expandedDictionaryWord'] for d in r['descriptors']]
                weights={tables['primaryValues'][64*((a>>10)&7)+8*(a&7)+((a>>5)&7)] for a in attrs[1:-1]}
                factors={tables['auxiliaryValues'][a&7] for a in attrs}
                assert weights=={r['weight']} and factors=={r['factor']}
                row={k:r[k] for k in ('member','source','target','points','prefix','angular_range','descriptors','weight','factor')}
                row.update(node_record_offsets=[ns[i]['record']['recordOffset'] for i in ids],
                    node_metadata=[ns[i]['metadata_words'] for i in ids],
                    coordinate_word_counts=[ns[i]['record']['coordinateWords'] for i in ids],
                    interior_payloads=[es[d]['attributeWords'] for d in c['path_descriptors']],
                    source_node_hex=[b''.join(w.to_bytes(2,'big') for w in ns[i]['record']['words']+[ns[i]['backlink_word']]).hex() for i in ids])
                if m['member']=='ED722_DE3X_1.xac':
                    trials=[]
                    for axes in ('x','y','xy'):
                        enclosure=relaxed(points,F(1,2),axes,r['prefix'][2],r['angular_range'])
                        witness=grid_solve(points,F(49,100),axes,r['prefix'][2],r['angular_range'])
                        assert not witness['feasible_on_grid'] or enclosure['feasible_in_relaxation']
                        trials.append(dict(axes=axes,closed_half_cell_relaxation=enclosure,grid=witness))
                    x,y,xy=trials
                    assert not x['closed_half_cell_relaxation']['feasible_in_relaxation']
                    assert x['closed_half_cell_relaxation']['target_length_angular_values']==[26,28,29,30,31,32,33,34]
                    assert y['grid']['feasible_on_grid'] and xy['grid']['feasible_on_grid']
                    l=r['prefix'][2];a=y['grid']['measurement']['angular'];e=r['prefix'][1]>>12
                    unpacked=r['weight']*l+r['factor']*a
                    packed=(e<<12)|(unpacked//(4**e))
                    assert packed==r['prefix'][1]
                    row.update(axis_trials=trials,witness_cost_reconstruction=dict(length=l,angular=a,
                        unpacked_cost=unpacked,exponent=e,source_cost_word=r['prefix'][1],reconstructed_cost_word=packed))
                if m['member']=='ED722_FI2G_1.xac':
                    ordinary=relaxed(points,F(1,2),'xy',r['prefix'][2],r['angular_range'])
                    assert not ordinary['feasible_in_relaxation']
                    edges=[translated_unit_cell_edge(a,b) for a,b in zip(points,points[1:])]
                    enlarged=reachable(edges,r['prefix'][2],[0,180*(len(edges)-1)])
                    values=enlarged['target_angular_values']
                    assert values and not any(r['angular_range'][0]<=a<=r['angular_range'][1] for a in values)
                    assert values==ordinary['target_length_angular_values']
                    assert not any(e['zero_vector_enclosed'] for e in edges)
                    row.update(xy_closed_half_cell_relaxation=ordinary,
                        common_cell_translation_control=dict(beta_interval=[[-1,2],[1,2]],
                            edge_enclosures=edges,target_length_angular_values=values,
                            target_excluded=True,limitation='Common cell-origin shift, not independent larger per-vertex errors. Only admitted positive northern latitude domain.'))
                cases.append(row)
    assert directions==12 and len(cases)==6
    result=dict(iso=source['iso'],verified_manifest_files=9,
        input_sha256={name:digest(blob) for name,blob in blobs.items()},selection_sha256=digest(selection),
        script_sha256={p:digest(Path(p).read_bytes()) for p in ('work/precision_counterexamples_v28.py','work/axis_precision_probe.py','work/joint_integer_geometry.py','work/x_precision_screen.py')},
        raw_nodes_independently_rechecked=len(checked),directional_cases_rechecked=directions,cases=cases,
        limitations='Selected reused source cases. All raw node words/backlinks, incidence geometry, attributes and targets verified against source. DE3X excludes X-only and FI2G excludes both-axis continuous unit cells under the frozen integer kernel; Y/XY grid coordinates are target-conditioned witnesses, not recovered vendor precision. Common cell-origin shifts leave the FI2G exclusions unchanged. SP3A cases retain v27 provenance controls; their axis calculations are not rerun here.')
    Path('outputs/precision-counterexamples-v28.json').write_text(json.dumps(result,indent=2)+'\n')
    print('PASS:',len(checked),'raw nodes;',directions,'directions; DE3X X-only exclusion and Y-only cost witness; three FI2G XY exclusions')
    for row in cases:
        print(row['member'],row['source'], 'metadata',row['node_metadata'],'payloads',row['interior_payloads'],flush=True)

if __name__=='__main__':main()
