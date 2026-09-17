"""v0.22: side-minimum field discovery and retained junction-cost controls."""
import collections
import hashlib
import json
from pathlib import Path


def q(w):
    return (w & 4095)*4**(w >> 12)


def main():
    names=['local-summary-fixtures-v17.json','local-turn-fixtures-v18.json','reference-context-fixtures-v11.json','cost-tables-v17.json']
    provenance=[];docs=[]
    for name in names:
        p=Path('outputs')/name;b=p.read_bytes();provenance.append({'file':str(p),'sha256':hashlib.sha256(b).hexdigest()});docs.append(json.loads(b))
    summaries,turns,graph,table=docs
    if any(d['verified_manifest_files']!=9 or d['iso']!=summaries['iso'] for d in [turns,graph]):raise ValueError('Source mismatch')
    ti={(r['member'],r['source'],r['target']):r for r in turns['records']}
    grouped=collections.defaultdict(list)
    for r in summaries['records']:grouped[r['member']].append(r)
    models=collections.defaultdict(collections.Counter);changes=[];failures=[];members=[];field_counts=collections.Counter();field_failures=[]
    for f in graph['fixtures']:
        es={e['recordOffset']:e for e in f['lower']['edges']};inc=collections.defaultdict(list)
        for d,e in es.items():inc[e['from']].append(d);inc[e['to']].append(d)
        for r in grouped[f['member']]:
            t=ti[r['member'],r['source'],r['target']]
            attrs=[r['source_fields']['attribute']]+t['attributes']+[r['target_fields']['attribute']]
            factors={table['auxiliaryValues'][a&7] for a in attrs}
            if len(factors)!=1:raise ValueError('Mixed path factors')
            factor=next(iter(factors));dest=es[r['target']]['to' if r['target_end'] else 'from']
            incident=[{'descriptor':d,'attribute':es[d]['attributeDecoding']['expandedDictionaryWord'],'factor':table['auxiliaryValues'][es[d]['attributeDecoding']['expandedDictionaryWord']&7], 'local_descriptor':es[d]['recordOffset'] if es[d]['from']==dest else es[d]['reverseRecordOffset'], 'stored_outgoing':es[d]['from']==dest} for d in inc[dest]]
            side=[e for e in incident if e['descriptor'] not in (r['target'],t['path_descriptors'][-1])]
            side_rows=[e['attribute']&7 for e in side]
            expected=min(side_rows)-1 if side_rows else 7
            field_counts['records']+=1;field_counts['side_junctions']+=bool(side)
            field_counts['matches']+=(r['prefix'][0]&7)==expected
            if (r['prefix'][0]&7)!=expected:field_failures.append({'member':r['member'],'source':r['source'],'target':r['target'],'stored':r['prefix'][0]&7,'expected':expected,'side':side})
            junction=max(e['factor'] for e in incident)
            indices=[64*((a>>10)&7)+8*(a&7)+((a>>5)&7) for a in t['attributes']]
            linear=sum(d*table['primaryValues'][i] for d,i in zip(t['path_lengths'],indices))
            base=linear+factor*sum(abs(a) for a in t['angles'])
            correction=(junction-factor)*abs(t['angles'][-1]);pred=base+correction;actual=q(r['prefix'][1]);tol=max(64,actual*.05)
            order=sorted(incident,key=lambda e:e['local_descriptor'])
            target_index=next(i for i,e in enumerate(order) if e['descriptor']==r['target'])
            after=max([factor]+[e['factor'] for e in order[target_index+1:]])
            capped=min(after,table['auxiliaryValues'][r['prefix'][0]&7])
            capped=max(factor,capped)
            ordered_prediction=base+(capped-factor)*abs(t['angles'][-1])
            decoded_cap=table['auxiliaryValues'][(r['prefix'][0]&7)+1] if (r['prefix'][0]&7)!=7 else factor
            revised=max(factor,min(after,decoded_cap))
            revised_prediction=base+(revised-factor)*abs(t['angles'][-1])
            for label,v in [('baseline',base),('destination_max',pred),('all_angles_destination_max',linear+junction*sum(abs(a) for a in t['angles'])),('max_after',base+(after-factor)*abs(t['angles'][-1])),('ordered_summary_cap',ordered_prediction),('decoded_side_category_cap',revised_prediction)]:
                c=models[label];c['records']+=1;c['matches']+=abs(actual-v)<=tol;c['absolute_error_sum']+=abs(actual-v)
                step=4**(r['prefix'][1]>>12)
                c['floor_interval_matches']+=actual<=v<actual+step
                c['nearest_interval_matches']+=actual-step/2<=v<actual+step/2
            ex={'member':r['member'],'source':r['source'],'target':r['target'],'prefix':r['prefix'],'reverse_prefix':r['reverse_prefix'],'actual':actual,'baseline':base,'predicted':pred,'correction':correction,'error':actual-pred,'base_factor':factor,'destination_factor':junction,'last_angle_degrees':abs(t['angles'][-1]),'incident':incident,'path_descriptors':t['path_descriptors'],'reverse_cost_difference':actual-q(r['reverse_prefix'][1]), 'side_category':expected,'revised_prediction':revised_prediction,'revised_factor':revised,'ordered_prediction':ordered_prediction,'ordered_factor':capped,'source_end':r['source_end'], 'target_end':r['target_end'], 'last_signed_angle':t['angles'][-1]}
            if correction:changes.append(ex)
            if abs(actual-pred)>tol:failures.append(ex)
        members.append(f['member']);print(f['member'],dict(models['destination_max']),flush=True)
    for c in models.values():c['mean_absolute_error']=c.pop('absolute_error_sum')/c['records']
    out={'iso':summaries['iso'],'verified_manifest_files':9,'inputs':provenance,'side_field_counts':field_counts,'side_field_failures':field_failures,'models':models,'changed':changes,'failures':failures,'members':members,'limitations':'Discovery only; fixed candidate uses maximum incident auxiliary coefficient at final arrival turn. Vendor direction/selection on general branched or mixed-factor paths remains unestablished.'}
    Path('outputs/junction-context-discovery-v22.json').write_text(json.dumps(out,indent=2)+'\n')
    print('MODELS',dict(models),'changed',len(changes),'failures',len(failures));print('CHANGES',changes[:3])


if __name__=='__main__':main()
