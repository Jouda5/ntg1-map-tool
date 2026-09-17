"""v22 source-addressed DE1W and FR9N analysis; no source writes."""
import collections
import hashlib
import json
from pathlib import Path
from geometry_input_probe import metric_lengths, precision_cost_bounds


def main():
    p=Path('outputs/geometry-input-fixtures-v22.json');raw=p.read_bytes();doc=json.loads(raw)
    tb=Path('outputs/cost-tables-v17.json').read_bytes();table=json.loads(tb)
    if doc['verified_manifest_files']!=9:raise ValueError('Unverified source')
    results=[]
    for member in doc['members']:
        nodes={n['point_index']:n for n in member['nodes']};edges={e['recordOffset']:e for e in member['edges']}
        for case in member['cases']:
            request=case['request'];ids=case['node_indices'];source,target=edges[request['source']],edges[request['target']]
            def outside(edge,node):return edge['to'] if edge['from']==node else edge['from']
            ordered=[outside(source,ids[0])]+ids+[outside(target,ids[-1])]
            path=[source]+[edges[d] for d in case['path_descriptors']]+[target]
            used=set(case['path_descriptors']+[request['source'],request['target']])
            side_ids=sorted({d for n in ids for d in nodes[n]['incident_descriptors']}-used)
            sides=[edges[d] for d in side_ids]
            values=[e['attributeDecoding']['expandedDictionaryWord']&7 for e in sides]
            minimum=min(values) if values else None
            expected=minimum-1 if minimum is not None else 7
            attrs=[e['attributeDecoding']['expandedDictionaryWord'] for e in path]
            cost=precision_cost_bounds([nodes[n]['point'] for n in ordered],attrs,table)
            lengths,length_bounds=metric_lengths([nodes[n]['point'] for n in ids])
            length_word=request['prefix'][2];length=(length_word&4095)*4**(length_word>>12)
            cost_word=request['prefix'][1];actual=(cost_word&4095)*4**(cost_word>>12)
            raw_nodes=[nodes[n] for n in sorted(set(ordered))]
            interior=[edges[d] for d in case['path_descriptors']]
            histogram=collections.Counter(str(e['attributeWords']) for e in interior)
            results.append({'member':member['member'],'request':request,'reverse_status':case['reverse_status'],
                'path_descriptors':case['path_descriptors'],'side_descriptors':side_ids,'side_values':values,
                'expected_side_code':expected,'stored_side_code':request['prefix'][0]&7,
                'minimum_side_value':minimum,'cost':cost,'stored_cost':actual,'cost_error':actual-cost['fixed_plane_prediction'],
                'stored_length':length,'fixed_plane_length':sum(lengths),'relaxed_length_bounds':length_bounds,
                'interior_payload_histogram':histogram,'node_metadata_records':[n['record']['recordOffset'] for n in raw_nodes if n['metadata_words']],
                'node_records':[n['record']['recordOffset'] for n in raw_nodes],
                'interior_minimum_length':min(lengths),'interior_maximum_length':max(lengths),
                'heading_change_sum':sum(cost['observed_angles_degrees'])})
    out={'iso':doc['iso'],'verified_manifest_files':9,'raw_fixture_sha256':hashlib.sha256(raw).hexdigest(),'cost_table_sha256':hashlib.sha256(tb).hexdigest(),'cases':results,'limitations':'Targeted regressions. Precision bounds assume fixed metric, same path vertices, existing cost factors and independent half-unit coordinate cells; interval overlap is not proof of original coordinates or arithmetic.'}
    Path('outputs/junction-cases-analysis-v22.json').write_text(json.dumps(out,indent=2)+'\n')
    for r in results:print(r['member'],r['request']['source'],'side',r['side_values'],r['stored_side_code'],'cost',r['stored_cost'],r['cost']['fixed_plane_prediction'],r['cost']['cost_bounds'],'length',r['stored_length'],r['fixed_plane_length'],'payloads',r['interior_payload_histogram'])


if __name__=='__main__':main()
