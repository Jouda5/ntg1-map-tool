"""v24 raw junction context and shared-vertex precision rejection tests."""
import collections
import hashlib
import json
import math
from pathlib import Path
from shared_vertex_bounds import shared_bounds,disjoint_intervals,quantity_intervals
from junction_pair_probe import pair_factor,quantity
from node_incidence_probe import decode as metadata_pairs


def raw_links(node):
    """Walk raw node words independently of the Swift edge array order."""
    record=node['record'];words=record['words'];n=record['coordinateWords']
    if n not in (2,3):raise ValueError('Unknown coordinate width')
    if n==3:
        prefix=words[0];count=(prefix>>8)&15
        extra=((prefix>>12)&1)+((prefix>>13)&1)
        if prefix&0xc000!=0x8000:raise ValueError('Unknown metadata mode')
        if count==15 and extra:raise ValueError('Unsupported extended metadata count')
        count=count+extra if count!=15 else 1+words[n]
    else:count=0
    if words[n:n+count]!=node['metadata_words']:raise ValueError('Metadata framing mismatch')
    i=n+count;out=[]
    while i<len(words) and words[i]!=0:
        start=i;word=words[i];tag=word&0xc000;i+=1
        if tag==0xc000:
            while i<len(words) and words[i]&0x8000:i+=1
            if i==len(words):raise ValueError('Unterminated forward payload')
            i+=1
        elif tag==0x8000:
            i+=1
            if i>len(words):raise ValueError('Truncated cross-block reverse')
        elif tag!=0x4000:raise ValueError('Unknown descriptor tag')
        out.append({'local_descriptor':record['recordOffset']+2*start,
                    'words':words[start:i],'tag':tag})
    if words[i:]!=node['tail_words']:raise ValueError('Node tail mismatch')
    return out


def simple_path_certificate(ids,path,source,target,nodes,edges):
    """Unique SIMPLE undirected path after removing both boundary links.

    Removing source leaves a leaf. Every internal node has just the two chain
    links. Any simple path reaching the leaf must use the entire chain, even
    when a greedy walk from the other endpoint initially sees a branch.
    This is a graph theorem, not a claim about the vendor's allowed walks.
    """
    if len(ids)!=len(path)+1 or not path or len(set(ids))!=len(ids) or len(set(path))!=len(path):
        raise ValueError('Not a simple nonempty chain')
    if source==target or source in path or target in path:raise ValueError('Boundary is inside path')
    if ids[0] not in (edges[source]['from'],edges[source]['to']) or ids[-1] not in (edges[target]['from'],edges[target]['to']):
        raise ValueError('Boundary is not incident to the selected endpoint')
    for i,d in enumerate(path):
        if {edges[d]['from'],edges[d]['to']}!={ids[i],ids[i+1]}:raise ValueError('Disconnected path')
    if set(nodes[ids[0]]['incident_descriptors'])!={source,path[0]}:raise ValueError('Source is not a leaf after boundary exclusion')
    for i in range(1,len(ids)-1):
        if set(nodes[ids[i]]['incident_descriptors'])!={path[i-1],path[i]}:raise ValueError('Internal branch prevents certificate')
    if not {path[-1],target}<=set(nodes[ids[-1]]['incident_descriptors']):raise ValueError('Wrong destination boundary')
    return {'unique_simple_boundary_excluding_path':True,
            'leaf_node_record':nodes[ids[0]]['record']['recordOffset'],
            'internal_degree_two_nodes':len(ids)-2,
            'destination_degree':len(nodes[ids[-1]]['incident_descriptors'])}


def last_turn_bounds(points,radius=.5):
    if len(points)!=3:raise ValueError('Need final three points')
    lat=sum(p['y'] for p in points)/3*9e-6
    sx=111195/72000*math.cos(math.radians(lat));sy=111195*9e-6
    metric=shared_bounds(points,radius)
    uncertainty=max(abs(sx-metric['x_scale_interval'][0]),abs(sx-metric['x_scale_interval'][1]))
    vec=[];errors=[]
    for a,b in zip(points,points[1:]):
        dx,dy=b['x']-a['x'],b['y']-a['y'];v=(dx*sx,dy*sy);length=math.hypot(*v)
        bound=math.hypot(2*radius*max(sx,metric['x_scale_interval'][1])+abs(dx)*uncertainty,2*radius*sy)
        errors.append(math.degrees(math.asin(bound/length)) if length>bound else 180.)
        vec.append(v)
    a,b=vec;angle=abs(math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0],a[0]*b[0]+a[1]*b[1])))
    return {'observed':angle,'lower':max(0,angle-sum(errors)-1e-7),
            'upper':min(180,angle+sum(errors)+1e-7),'individual_heading_error_bounds':errors}


def main():
    blobs={name:Path('outputs',name).read_bytes() for name in ['geometry-input-fixtures-v24.json','geometry-input-fixtures-v20.json','junction-pair-validation-v23.json','cost-tables-v17.json']}
    raw,old,junction,table=[json.loads(blobs[k]) for k in blobs]
    assert all(d['verified_manifest_files']==9 and d['iso']==raw['iso'] for d in [old,junction])
    selection=Path('work/geometry-input-selection-v24.json').read_bytes()
    assert hashlib.sha256(selection).hexdigest()==raw['selection_sha256']
    ji={(r['member'],r['source'],r['target']):r for r in junction['retained']+junction['short_controls']}
    counts=collections.Counter();cases=[];length_cases=[];difference_failures=[]
    for member in raw['members']:
        nodes={n['point_index']:n for n in member['nodes']};edges={e['recordOffset']:e for e in member['edges']}
        for case in member['cases']:
            r=case['request'];ids=case['node_indices'];path=case['path_descriptors'];node=nodes[ids[-1]]
            for n in ids:
                physical=[]
                for d in nodes[n]['incident_descriptors']:
                    e=edges[d]
                    if n not in (e['from'],e['to']):raise ValueError('Incorrect incident edge owner')
                    physical.append(d if e['from']==n else e['reverseRecordOffset'])
                if sorted(physical)!=[row['local_descriptor'] for row in raw_links(nodes[n])]:
                    raise ValueError('Raw node descriptors differ from full incidence list')
            certificate=simple_path_certificate(ids,path,r['source'],r['target'],nodes,edges)
            counts['cases']+=1;counts['unique_simple_path_certificates']+=1
            counts['reverse_greedy_branch']+=case['reverse_status']=='branch'
            rows=[]
            for d in node['incident_descriptors']:
                e=edges[d];a=e['attributeDecoding'];local=d if e['from']==ids[-1] else e['reverseRecordOffset']
                # Complete one-hop reference targets are exported for these
                # incidences. Check their reciprocal endpoint tags separately.
                references=[]
                for ref in a.get('localReferences',[]):
                    at=ref['resolvedTargetByteOffset'];peer=edges[at];end=ref['endpointSelection']
                    candidates=[p for p in peer['attributeDecoding'].get('localReferences',[]) if p['resolvedTargetByteOffset']==d and bool(p['prefixValues'])==bool(ref['prefixValues']) and p['endpointSelection']['source']==end['target'] and p['endpointSelection']['target']==end['source']]
                    if not candidates:raise ValueError('Missing endpoint-compatible reciprocal')
                    references.append(dict(ref,compatible_reciprocal_payloads=candidates))
                    counts['incident_relationships_checked']+=1
                rows.append({'descriptor':d,'local_descriptor':local,'attribute':a['expandedDictionaryWord'],
                             'local_mode':a['localMode'],'payload_words':e['attributeWords'],
                             'at_destination_end':'from' if e['from']==ids[-1] else 'to',
                             'references':references})
            rows.sort(key=lambda e:e['local_descriptor']);parsed=raw_links(node)
            assert [e['local_descriptor'] for e in rows]==[e['local_descriptor'] for e in parsed]
            for a,b in zip(rows,parsed):a['raw_descriptor_words']=b['words']
            pairs=[];optional=[];unsupported=None
            if node['metadata_words']:
                try:pairs,optional=metadata_pairs(node['record']['words'][0],node['metadata_words'],len(rows))
                except ValueError as error:unsupported=str(error)
            counts['destination_metadata_cases']+=bool(node['metadata_words'])
            counts['metadata_candidate_unsupported']+=unsupported is not None
            counts['path_metadata_cases']+=any(nodes[n]['metadata_words'] for n in ids)
            previous=ji[r['member'],r['source'],r['target']]
            actual,rev=quantity(r['prefix'][1]),quantity(previous['reverse_prefix'][1])
            counts['asymmetric_cases']+=actual!=rev
            factor=pair_factor(previous['base_factor'],path[-1],r['target'],rows,table['auxiliaryValues'])
            assert factor==previous['pair_factor']
            target=edges[r['target']];outside=target['to'] if target['from']==ids[-1] else target['from']
            angle=last_turn_bounds([nodes[n]['point'] for n in [ids[-2],ids[-1],outside]])
            change=factor-previous['base_factor'];dlo,dhi=change*angle['lower'],change*angle['upper']
            delta_reject={}
            for policy,(flo,fhi) in quantity_intervals(r['prefix'][1]).items():
                rlo,rhi=quantity_intervals(previous['reverse_prefix'][1])[policy]
                delta_reject[policy]=dhi<flo-rhi or dlo>fhi-rlo
            out={'request':r,'node_record':node['record'],'iso_byte_offset':node['iso_byte_offset'],
                 'metadata_words':node['metadata_words'],'metadata_candidate_pairs':pairs,
                 'opaque_optional_metadata':optional,'unsupported_metadata':unsupported,
                 'physical_incidence_order':rows,'path_certificate':certificate,'reverse_greedy_status':case['reverse_status'],
                 'path_descriptors':path,'actual_cost':actual,'reverse_cost':rev,'pair_factor':factor,
                 'last_turn_cell_bounds':angle,'shared_simple_path_cost_difference_bounds':[dlo,dhi],
                 'cost_difference_interval_disjoint':delta_reject}
            cases.append(out)
            if change and all(delta_reject.values()):difference_failures.append(out)
            if 'short_uniform_attribute_path' in r['reason']:
                pts=[nodes[n]['point'] for n in ids]
                result=length_record(r,pts)
                result['interior_payload_words']=[edges[d]['attributeWords'] for d in path]
                result['path_metadata_records']=[nodes[n]['record']['recordOffset'] for n in ids if nodes[n]['metadata_words']]
                length_cases.append(result)
    # Retain the earlier four physical length-failure pairs as regressions too.
    for member in old['members']:
        nodes={n['point_index']:n for n in member['nodes']}
        for c in member['cases']:
            if c['request']['reason']=='length_failure':
                length_cases.append(length_record(c['request'],[nodes[n]['point'] for n in c['node_indices']]))
    for r in length_cases:
        for policy,rejected in r['half_cell_disjoint'].items():counts['length_half_cell_'+policy+'_rejected']+=rejected
    out={'iso':raw['iso'],'verified_manifest_files':9,'input_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in blobs.items()},
         'selection_sha256':hashlib.sha256(selection).hexdigest(),'counts':counts,'cases':cases,
         'length_cases':length_cases,'cost_difference_counterexamples':difference_failures,
         'limitations':'Existing targeted regressions. Bounds assume shared cells, the established candidate metric and stated final quantization; no original positions are recovered. Simple-path certificates exclude both boundary edges and do not assert legal travel or vendor walk rules. Metadata ordinal-to-descriptor meaning remains unproven. Cost-difference bounds additionally assume a shared simple path, symmetric baseline and only the v23 final-turn coefficient change.'}
    Path('outputs/precision-ordering-v24.json').write_text(json.dumps(out,indent=2)+'\n')
    print('COUNTS',dict(counts),'length cases',len(length_cases),'cost difference counterexamples',len(difference_failures))
    for r in length_cases:
        if any(r['half_cell_disjoint'].values()):print('LENGTH',r['request']['member'],r['request']['source'],r['request']['prefix'][2],r['half_cell']['lower'],r['half_cell']['upper'],r['half_cell_disjoint'])
    for r in difference_failures:print('DELTA',r['request']['member'],r['request']['source'],r['actual_cost']-r['reverse_cost'],r['shared_simple_path_cost_difference_bounds'])


def length_record(request,points):
    half=shared_bounds(points,.5);wide=shared_bounds(points,1)
    lengths=[]
    for a,b in zip(points,points[1:]):
        sx=111195/72000*math.cos(math.radians((a['y']+b['y'])/2*9e-6))
        lengths.append(math.hypot((b['x']-a['x'])*sx,(b['y']-a['y'])*111195*9e-6))
    return {'request':request,'points':points,'half_cell':half,'one_unit_cell':wide,
            'half_cell_disjoint':disjoint_intervals(half,request['prefix'][2]),
            'one_unit_cell_disjoint':disjoint_intervals(wide,request['prefix'][2]),
            'per_edge_rounding_on_observed_chords':{'floor':sum(math.floor(x) for x in lengths),'nearest':sum(math.floor(x+.5) for x in lengths),'ceil':sum(math.ceil(x) for x in lengths)},
            'scope':'Unrounded chord sum with one final quantity packing. Per-edge rounding controls are separate, not included in the cell bounds.'}


if __name__=='__main__':main()
