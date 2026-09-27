"""v40 source-indexed MMI parent links and bounded FBB membership candidate.

The minimal promoted membership candidate is self or one stored parent edge.
Transitive ancestry and 16/17/18-bit field splits remain separate controls.
"""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from poi_fbb_probe import analyze as fbb_analyze,sha,need
from ntg.core import Section
from ntg.names import NameDecoder
from ntg.pois import PoiDecoder


MODELS=('equality','self_or_parent','ancestors','shared_area','adjacent_id','reverse_parent','next_row_parent')


def mmi_rows(b,name_count):
    need(len(b)>=40 and int.from_bytes(b[:2],'big')==2,'MMI header/version')
    count=int.from_bytes(b[4:8],'big');offset=int.from_bytes(b[8:12],'big')-20;size=int.from_bytes(b[12:16],'big')
    need(count==name_count and size==3*count,'MMI/name count')
    need(offset>=40 and size<=len(b)-offset,'MMI table bounds')
    rows=[]
    for i in range(count):
        at=offset+3*i;word=int.from_bytes(b[at:at+3],'big');target=word&0x3ffff
        need(target==0x3ffff or target<count,'MMI parent outside name table')
        rows.append({'name_id':i,'offset':at,'raw_hex':b[at:at+3].hex(),'metadata':word>>18,
                     'parent_value':target,'parent_id':None if target==0x3ffff else target})
    return {'offset':offset,'size':size,'rows':rows}


def inverse(rows):
    out=bytearray()
    for row in rows:
        need(0<=row['metadata']<64 and 0<=row['parent_value']<0x40000,'Packed field range')
        out.extend(((row['metadata']<<18)|row['parent_value']).to_bytes(3,'big'))
    return bytes(out)


def membership(city,root,rows,names,model):
    need(0<=city<len(rows) and 0<=root<len(rows),'Locality ID bounds')
    if model=='equality':return city==root
    if model=='self_or_parent':return city==root or rows[city]['parent_id']==root
    if model=='shared_area':return names[city]['area']==names[root]['area']
    if model=='adjacent_id':return abs(city-root)<=1
    if model=='reverse_parent':return city==root or rows[root]['parent_id']==city
    if model=='next_row_parent':return city==root or (city+1<len(rows) and rows[city+1]['parent_id']==root)
    need(model=='ancestors','Unknown membership model')
    visited=set()
    while city is not None:
        need(city not in visited,'Parent cycle');visited.add(city)
        if city==root:return True
        city=rows[city]['parent_id']
    return False


def analyze(raw,member):
    def payload(name):
        s=next(s for s in member['sections'] if s['name']==name)
        return raw[s['offset']+20:s['offset']+s['size']],s
    nb,ns=payload('ZE-NAMEN');names=NameDecoder.decode_all(nb,Section(**ns))
    mb,ms=payload('ZE-NAMEN-MMI');table=mmi_rows(mb,len(names));rows=table['rows']
    need(inverse(rows)==mb[table['offset']:table['offset']+table['size']],'MMI inverse')
    pb,ps=payload('LOCAL POIS');pois=PoiDecoder.decode(pb);fbb=fbb_analyze(pb)
    trees=[e for e in fbb['entries'] if e['kind']=='tree'];root_ids={e['city_name_id'] for e in trees if e['category'] is None}
    stored_groups={(e['category'],e['city_name_id']) for e in trees};models={};used_names={p['cityNameID'] for p in pois}|{e['city_name_id'] for e in trees}
    for row in rows:
        row['iso_offset']=member['member_iso_offset']+ms['offset']+20+row['offset']
    for model in MODELS:
        output=[];score=Counter();expected_groups={(None,r) for r in root_ids};failures=[]
        for r in root_ids:
            for p in pois:
                if membership(p['cityNameID'],r,rows,names,model):expected_groups.add((p['category'],r))
        for e in trees:
            r=e['city_name_id'];category=e['category']
            group=[i for i,p in enumerate(pois) if (category is None or p['category']==category) and membership(p['cityNameID'],r,rows,names,model)]
            covered=set();leaf_results=[]
            for n in e['nodes']:
                if not n['leaf']:continue
                prefix=bytes.fromhex(n['prefix_hex']);hits=[i for i in group if (pois[i]['name'].encode('latin1')+b'\0').startswith(prefix)]
                covered.update(hits);exact=bool(hits) and hits[0]//16==n['value']
                score['leaves']+=1;score['exact_links' if exact else 'failed_links']+=1
                leaf_results.append({'node_offset':n['offset'],'prefix_hex':n['prefix_hex'],'anchor_index':n['value'],'match_ordinals':hits,'exact':exact})
                if not exact:failures.append({'tree_offset':e['offset'],'node_offset':n['offset'],'reason':'leaf link'})
            if set(group)!=covered:failures.append({'tree_offset':e['offset'],'reason':'coverage','missing':sorted(set(group)-covered)})
            score['trees']+=1;score['covered_trees']+=set(group)==covered
            output.append({'tree_offset':e['offset'],'root_id':r,'category':category,'member_ordinals':group,'leaves':leaf_results})
        sort=lambda pairs:sorted(pairs,key=lambda x:(-1 if x[0] is None else x[0],x[1]))
        extra=sort(stored_groups-expected_groups);missing=sort(expected_groups-stored_groups)
        if extra or missing:failures.append({'reason':'group set','extra':extra,'missing':missing})
        models[model]={'totals':dict(score),'failures':failures,'trees':output,'extra_groups':extra,'missing_groups':missing}
    # These masks are diagnostics, not alternative rules selected from validation.
    widths={}
    for width in (16,17,18,19):
        mask=(1<<width)-1;values=[int(r['raw_hex'],16)&mask for r in rows]
        widths[str(width)]={'in_range':sum(v<len(rows) for v in values),'terminal':values.count(mask),
                            'out_of_range':sum(v>=len(rows) and v!=mask for v in values),
                            'same_links_as_18':all((None if v==mask else v)==r['parent_id'] for v,r in zip(values,rows))}
    relevant=[]
    for i in sorted(used_names):
        chain=[];cursor=i
        while cursor is not None:
            need(cursor not in chain,'Relevant parent cycle');chain.append(cursor);cursor=rows[cursor]['parent_id']
        relevant.append({'name_id':i,'name':names[i],'chain':chain})
    # Explicitly retain each formerly rejected v39 leaf, and its new source-linked hits.
    repaired=[]
    baseline={(e['offset'],n['offset']):n for e in trees for n in e['nodes'] if n['leaf']}
    for e in models['self_or_parent']['trees']:
        for leaf in e['leaves']:
            old=baseline[e['tree_offset'],leaf['node_offset']]
            if old['exact_anchor_link']:continue
            repaired.append({'tree_offset':e['tree_offset'],'root_id':e['root_id'],'category':e['category'],**leaf,
                             'matched_city_ids':sorted({pois[i]['cityNameID'] for i in leaf['match_ordinals']})})
    used_edges=sorted({(p['cityNameID'],e['city_name_id']) for e in trees for p in pois if p['cityNameID']!=e['city_name_id'] and rows[p['cityNameID']]['parent_id']==e['city_name_id'] and (e['category'] is None or p['category']==e['category'])})
    return {'member':member['member'],'member_sha256':sha(raw),'name_section':ns,'mmi_section':ms,'poi_section':ps,
            'name_count':len(names),'names':names,'mmi_table':table,'relevant_names':relevant,'root_ids':sorted(root_ids),
            'width_controls':widths,'models':models,'previously_failed_leaves':repaired,'used_parent_edges':used_edges,
            'totals':{'records':len(pois),'name_rows':len(names),'mmi_bytes':table['size'],'fbb_bytes':fbb['totals']['fbb_bytes'],
                      'trees':len(trees),'leaves':fbb['totals']['leaves'],'previously_failed_leaves':len(repaired),
                      'new_exact_links':models['self_or_parent']['totals'].get('exact_links',0),
                      'new_failures':len(models['self_or_parent']['failures'])}}


def run(cohort):
    root=Path('outputs/poi-locality-fixtures-v40');manifest=json.loads((root/'manifest.json').read_text());cases=[]
    for m in manifest['members']:
        if m['cohort']!=cohort:continue
        raw=(root/(m['member']+'.bin')).read_bytes();need(sha(raw)==m['member_sha256'],'Fixture hash');cases.append(analyze(raw,m))
    totals=Counter();scores={model:Counter() for model in MODELS}
    for case in cases:
        totals.update(case['totals'])
        for model in MODELS:scores[model].update(case['models'][model]['totals'])
    return {'analysis':'0.40','cohort':cohort,'algorithm_sha256':sha(Path(__file__).read_bytes()),'selection_sha256':manifest['selection_sha256'],
            'cases':cases,'totals':dict(totals),'model_scores':{k:dict(v) for k,v in scores.items()}}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('cohort',choices=('discovery','regression','reserved'));p.add_argument('output',type=Path);a=p.parse_args()
    need(not a.output.exists(),'Output exists')
    if a.cohort=='reserved':
        for path,h in json.loads(Path('work/poi-locality-freeze-v40.json').read_text())['hashes'].items():need(sha(Path(path).read_bytes())==h,'Frozen input '+path)
    result=run(a.cohort)
    with a.output.open('x') as out:json.dump(result,out,sort_keys=True)
    print(json.dumps({k:result[k] for k in ('cohort','totals','model_scores')}))
