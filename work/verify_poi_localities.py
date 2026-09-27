"""Independent v40 source/name/MMI and FBB membership calculation audit.

No candidate imports. Uses independent Swift physical FBB scans and name/MMI
exports, rechecks original ISO spans, and recalculates every model and control.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path


def sha(b):return hashlib.sha256(b).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def norm(v):
    if isinstance(v,dict):return {k:norm(x) for k,x in v.items() if x is not None and k!='reliable'}
    if isinstance(v,list):return [norm(x) for x in v]
    return v


def verify():
    freeze=json.loads(Path('work/poi-locality-freeze-v40.json').read_text())
    for path,h in freeze['hashes'].items():check(sha(Path(path).read_bytes())==h,'Frozen input '+path)
    root=Path('outputs/poi-locality-fixtures-v40');manifest=json.loads((root/'manifest.json').read_text())
    swift=Path('outputs/poi-locality-swift-v40');fs=Path('outputs/poi-locality-fbb-swift-v40')
    ss=json.loads((swift/'summary.json').read_text());fss=json.loads((fs/'summary.json').read_text())
    check(manifest['verified_manifest_files']==ss['verified_manifest_files']==fss['verified_manifest_files']==9,'Source admission')
    totals=Counter();cohorts=[];edge_evidence=[];resolutions=[];models=('equality','self_or_parent','ancestors','shared_area','adjacent_id','reverse_parent','next_row_parent')
    sort=lambda pairs:[list(x) for x in sorted(pairs,key=lambda x:(-1 if x[0] is None else x[0],x[1]))]
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery','regression','reserved'):
            rp=Path(f'outputs/poi-locality-{cohort}-v40.json');report=json.loads(rp.read_text())
            check(report['algorithm_sha256']==freeze['hashes']['work/poi_locality_probe.py'],'Candidate identity')
            check(report['selection_sha256']==manifest['selection_sha256'],'Selection identity')
            selected=[m for m in manifest['members'] if m['cohort']==cohort];check([m['member'] for m in selected]==[c['member'] for c in report['cases']],'Fixed cohort')
            ct=Counter();scores={k:Counter() for k in models};cases=[]
            for m,c in zip(selected,report['cases']):
                source.seek(m['member_iso_offset']);raw=source.read(m['member_size'])
                check(sha(raw)==m['member_sha256']==c['member_sha256'] and raw==(root/(m['member']+'.bin')).read_bytes(),'Exact source member')
                def payload(name,key):
                    s=next(s for s in m['sections'] if s['name']==name);check(c[key]==s,'Section identity')
                    return raw[s['offset']+20:s['offset']+s['size']],s
                mb,ms=payload('ZE-NAMEN-MMI','mmi_section');nb,ns=payload('ZE-NAMEN','name_section');pb,ps=payload('LOCAL POIS','poi_section')
                def u(b,at,n=4):
                    check(0<=at<=len(b)-n,'Raw read bounds');return int.from_bytes(b[at:at+n],'big')
                names=json.loads((swift/(m['member']+'.names.json')).read_text());table=json.loads((swift/(m['member']+'.mmi.json')).read_text())
                check(norm(names)==norm(c['names']) and table==c['mmi_table'],'Independent names/MMI')
                count=u(mb,4);at=u(mb,8)-20;size=u(mb,12)
                check(count==u(nb,16)==len(names)==c['name_count'] and size==count*3 and table['offset']==at and table['size']==size,'Source name-indexed count/size')
                rows=table['rows'];parents=[];rebuilt=bytearray()
                for i,r in enumerate(rows):
                    p=at+3*i;value=u(mb,p,3);target=value%262144;parent=None if target==262143 else target
                    check(parent is None or parent<count,'Parent name bounds')
                    expected={'name_id':i,'offset':p,'raw_hex':mb[p:p+3].hex(),'metadata':value//262144,'parent_value':target,'parent_id':parent,'iso_offset':m['member_iso_offset']+ms['offset']+20+p}
                    check(r==expected,'Original MMI row and source address');parents.append(parent)
                    rebuilt+=(r['metadata']*262144+r['parent_value']).to_bytes(3,'big')
                check(rebuilt==mb[at:at+size],'All MMI field bytes reconstruct')
                widths={}
                for width in (16,17,18,19):
                    mask=2**width-1;v=[u(mb,at+3*i,3)&mask for i in range(count)]
                    widths[str(width)]={'in_range':sum(x<count for x in v),'terminal':v.count(mask),'out_of_range':sum(x>=count and x!=mask for x in v),'same_links_as_18':all((None if x==mask else x)==p for x,p in zip(v,parents))}
                check(widths==c['width_controls'],'Field-width ambiguity controls')
                fbb=json.loads((fs/(m['member']+'.fbb.json')).read_text());pois=json.loads((fs/(m['member']+'.pois.json')).read_text())
                fo=u(pb,36)-20;flen=u(pb,40)
                check(fbb['fbb_raw_hex']==pb[fo:fo+flen].hex() and fbb['fbb_iso_offset']==m['member_iso_offset']+ps['offset']+20+fo,'Independent FBB source')
                check(len(pois)==u(pb,4),'POI count')
                anchors=fbb['anchors'];anchor_at=u(pb,28)-20
                for i,a in enumerate(anchors):check(a['text_offset']==u(pb,anchor_at+12*i+8)==fbb['text_starts'][16*i],'Exact anchor source text start')
                trees=[e for e in fbb['entries'] if e['kind']=='tree'];roots={e['city_name_id'] for e in trees if e['category'] is None}
                check(sorted(roots)==c['root_ids'],'Declared unfiltered root set')
                # Build all parent chains independently once; membership models use sets.
                chains={}
                for city in {p['cityNameID'] for p in pois}|{e['city_name_id'] for e in trees}:
                    chain=[];p=city
                    while p is not None:
                        check(0<=p<count and p not in chain,'Parent chain bounds/cycle');chain.append(p);p=parents[p]
                    chains[city]=chain
                expected_relevant=[{'name_id':i,'name':c['names'][i],'chain':chains[i]} for i in sorted(chains)]
                check(c['relevant_names']==expected_relevant,'Source-linked relevant chains')
                def included(city,r,model):
                    if model=='ancestors':return r in chains[city]
                    if model=='shared_area':return names[city]['area']==names[r]['area']
                    if model=='adjacent_id':return abs(city-r)<=1
                    if model=='equality':return city==r
                    return city==r or (parents[city]==r if model=='self_or_parent' else parents[r]==city if model=='reverse_parent' else city+1<count and parents[city+1]==r)
                calculated={}
                for model in models:
                    group_set={(None,r) for r in roots};out=[];score=Counter();fail=[]
                    for r in roots:
                        group_set.update((p['category'],r) for p in pois if included(p['cityNameID'],r,model))
                    for tree in trees:
                        r=tree['city_name_id'];cat=tree['category'];group=[i for i,p in enumerate(pois) if (cat is None or p['category']==cat) and included(p['cityNameID'],r,model)];covered=set();leaves=[]
                        for node in tree['nodes']:
                            if not node['leaf']:continue
                            prefix=bytes.fromhex(node['prefix_hex']);hits=[i for i in group if (pois[i]['name'].encode('latin1')+b'\0')[:len(prefix)]==prefix]
                            check(0<=node['value']<len(anchors),'Anchor ordinal bounds');ok=bool(hits) and node['value']==hits[0]//16;covered.update(hits)
                            score['leaves']+=1;score['exact_links' if ok else 'failed_links']+=1
                            leaves.append({'node_offset':node['offset'],'prefix_hex':node['prefix_hex'],'anchor_index':node['value'],'match_ordinals':hits,'exact':ok})
                            if not ok:fail.append({'tree_offset':tree['offset'],'node_offset':node['offset'],'reason':'leaf link'})
                        if set(group)!=covered:fail.append({'tree_offset':tree['offset'],'reason':'coverage','missing':sorted(set(group)-covered)})
                        score['trees']+=1;score['covered_trees']+=set(group)==covered
                        out.append({'tree_offset':tree['offset'],'root_id':r,'category':cat,'member_ordinals':group,'leaves':leaves})
                    stored={(t['category'],t['city_name_id']) for t in trees};extra=sort(stored-group_set);missing=sort(group_set-stored)
                    if extra or missing:fail.append({'reason':'group set','extra':extra,'missing':missing})
                    result={'totals':dict(score),'failures':fail,'trees':out,'extra_groups':extra,'missing_groups':missing}
                    check(result==c['models'][model],'Independent full model '+model);calculated[model]=result;scores[model].update(score)
                old={(e['tree_offset'],n['node_offset']):n for e in calculated['equality']['trees'] for n in e['leaves']};fixed=[]
                for e in calculated['self_or_parent']['trees']:
                    for n in e['leaves']:
                        if not old[e['tree_offset'],n['node_offset']]['exact']:
                            fixed.append({'tree_offset':e['tree_offset'],'root_id':e['root_id'],'category':e['category'],**n,'matched_city_ids':sorted({pois[i]['cityNameID'] for i in n['match_ordinals']})})
                check(fixed==c['previously_failed_leaves'],'All equality failures retained')
                edges=sorted({(p['cityNameID'],e['city_name_id']) for e in trees for p in pois if p['cityNameID']!=e['city_name_id'] and parents[p['cityNameID']]==e['city_name_id'] and (e['category'] is None or p['category']==e['category'])})
                check([list(x) for x in edges]==c['used_parent_edges'],'Used direct source edges')
                for a,b in edges:edge_evidence.append({'member':m['member'],'child_name':names[a],'parent_name':names[b],'row':rows[a]})
                resolutions.extend({'member':m['member'],**x} for x in fixed)
                expected={'records':len(pois),'name_rows':len(names),'mmi_bytes':size,'fbb_bytes':flen,'trees':len(trees),'leaves':sum(n['leaf'] for e in trees for n in e['nodes']),'previously_failed_leaves':len(fixed),'new_exact_links':calculated['self_or_parent']['totals'].get('exact_links',0),'new_failures':len(calculated['self_or_parent']['failures'])}
                check(expected==c['totals'],'Case totals');ct.update(expected)
                cases.append({'member':m['member'],'totals':expected,'used_parent_edges':[list(e) for e in edges],'width_controls':widths})
            check(dict(ct)==report['totals'] and {k:dict(v) for k,v in scores.items()}==report['model_scores'],'Cohort totals')
            totals.update(ct);cohorts.append({'cohort':cohort,'totals':dict(ct),'model_scores':{k:dict(v) for k,v in scores.items()},'cases':cases,'report_sha256':sha(rp.read_bytes())})
    check(ss['name_rows']==totals['name_rows'] and ss['mmi_bytes']==totals['mmi_bytes'] and fss['records']==totals['records'],'Independent source totals')
    return {'status':'pass','totals':dict(totals),'cohorts':cohorts,'used_source_edges':edge_evidence,'resolved_equality_failures':resolutions,
            'limits':'One-hop and ancestry agree in this scope. 16/17/18-bit link splits remain equivalent. Root selection, complete hierarchy/metadata and writer behavior are not resolved.'}


if __name__=='__main__':
    path=Path(sys.argv[1]);check(not path.exists(),'Output exists');result=verify()
    with path.open('x') as out:json.dump(result,out,indent=2,sort_keys=True);out.write('\n')
    print(json.dumps({'status':result['status'],'totals':result['totals'],'source_parent_edges':len(result['used_source_edges'])}))
