"""Independent v39 source/inverse, Swift framing and frozen-result verifier.

Does not import the candidate. Verifies retained failures, not universal city
filter semantics. Byte positions and numeric anchor targets are separate facts.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.pois import PoiDecoder


def sha(raw):return hashlib.sha256(raw).hexdigest()
def check(ok,msg):
    if not ok:raise ValueError(msg)
def norm(v):
    if isinstance(v,dict):return {k:norm(x) for k,x in v.items() if x is not None}
    if isinstance(v,list):return [norm(x) for x in v]
    return v


def verify():
    frozen=json.loads(Path('work/poi-fbb-freeze-v39.json').read_text())
    for p,h in frozen['hashes'].items():check(sha(Path(p).read_bytes())==h,'Frozen input '+p)
    root=Path('outputs/poi-fbb-fixtures-v39');manifest=json.loads((root/'manifest.json').read_text())
    swift=Path('outputs/poi-fbb-swift-v39');summary=json.loads((swift/'summary.json').read_text())
    check(manifest['verified_manifest_files']==summary['verified_manifest_files']==9,'Verified admission')
    results=[];all_totals=Counter();failed_leaves=[];stored_targets=0
    node_keys=('offset','size','byte','control','value','leaf','child_offset','prefix_hex')
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery','reserved'):
            report_path=Path(f'outputs/poi-fbb-{cohort}-v39.json');report=json.loads(report_path.read_text())
            check(report['algorithm_sha256']==frozen['hashes']['work/poi_fbb_probe.py'],'Frozen algorithm')
            check(report['selection_sha256']==manifest['selection_sha256'],'Selected bytes')
            selected=[m for m in manifest['members'] if m['cohort']==cohort]
            check([c['member'] for c in report['cases']]==[m['member'] for m in selected],'Fixed cohort')
            aggregate=Counter();aggregate_controls=Counter();failcount=0;case_summaries=[]
            for m,c in zip(selected,report['cases']):
                source.seek(m['member_iso_offset']);raw=source.read(m['member_size'])
                check(sha(raw)==m['member_sha256']==c['member_sha256'],'Source member hash')
                check(raw==(root/(m['member']+'.bin')).read_bytes(),'Fixture equals ISO')
                s=next(s for s in m['sections'] if s['name']=='LOCAL POIS');check(c['section']==s,'Section identity')
                b=raw[s['offset']+20:s['offset']+s['size']]
                def u(at,n=4):
                    check(at>=0 and at+n<=len(b),'Source bounds');return int.from_bytes(b[at:at+n],'big')
                offset=u(36)-20;size=u(40);fbb=b[offset:offset+size]
                sw=json.loads((swift/(m['member']+'.fbb.json')).read_text());sp=json.loads((swift/(m['member']+'.pois.json')).read_text())
                check(norm(PoiDecoder.decode(b))==norm(sp),'Independent reader parity')
                check(sw['fbb_raw_hex']==c['fbb_raw_hex']==fbb.hex(),'Whole FBB source bytes')
                check(c['fbb_offset']==offset and sw['fbb_iso_offset']==c['fbb_iso_offset']==m['member_iso_offset']+s['offset']+20+offset,'FBB source address')
                check(len(sw['entries'])==len(c['entries']),'Independent envelope count')
                anchors=c['anchors'];check(anchors==sw['anchors'],'Independent anchors')
                ac=u(24);ao=u(28)-20;check(len(anchors)==ac and u(32)==12*ac,'Raw anchor count')
                for i,a in enumerate(anchors):
                    p=ao+12*i
                    check(a=={'index':i,'offset':p,'key_hex':b[p:p+8].hex(),'text_offset':u(p+8),'poi_ordinal':16*i},'Raw anchor')
                    check(u(p+8)==sw['text_starts'][16*i],'Independent anchor text start')
                rebuilt=bytearray();counts=Counter(records=len(sp),fbb_bytes=size,anchors=ac);controls=Counter(sw['address_controls']);failures=[];groups=[];markers=[]
                expected_groups={(None,p['cityNameID']) for p in sp}|{(p['category'],p['cityNameID']) for p in sp}
                for e,se in zip(c['entries'],sw['entries']):
                    check(e['offset']==len(rebuilt),'Entry byte position')
                    base={k:v for k,v in e.items() if k not in ('matching_pois','covered_pois','nodes')}
                    check(base=={k:v for k,v in se.items() if k!='nodes'},'Independent outer framing')
                    if e['kind']=='category':
                        markers.append(e['category']);rebuilt+=b'FBBT'+e['category'].to_bytes(2,'big');continue
                    if e['kind']=='end':rebuilt+=b'FBBx'+bytes.fromhex(e['padding_hex']);continue
                    counts['trees']+=1;groups.append((e['category'],e['city_name_id']));nodes=e['nodes'];counts['nodes']+=len(nodes)
                    check([{k:n[k] for k in node_keys} for n in nodes]==se['nodes'],'Independent node scan/graph/prefixes')
                    body=bytearray();expected={i for i,p in enumerate(sp) if p['cityNameID']==e['city_name_id'] and (e['category'] is None or p['category']==e['category'])};covered=set()
                    for n in nodes:
                        check(n['offset']==len(body),'Physical node position')
                        value=n['value'];ctrl=n['control'];encoded=bytearray([n['byte'],(ctrl&0xe0)|(16|(value>>7) if ctrl&16 else value)])
                        if ctrl&16:encoded.append(value&127)
                        check(len(encoded)==n['size'],'Node inverse width');body+=encoded;counts['extended_nodes']+=bool(ctrl&16)
                        if not n['leaf']:counts['branches']+=1;continue
                        counts['leaves']+=1;check(0<=value<ac,'Stored leaf anchor bounds');stored_targets+=1
                        prefix=bytes.fromhex(n['prefix_hex'])
                        hits=[i for i in sorted(expected) if (sp[i]['name'].encode('latin1')+b'\0')[:len(prefix)]==prefix];covered.update(hits)
                        exact=bool(hits) and value==hits[0]//16
                        check(n['match_ordinals']==hits and n['anchor_index']==value and n['anchor']==anchors[value] and n['exact_anchor_link']==exact,'Frozen semantic trial')
                        if not exact:
                            failures.append({'tree':e['offset'],'node':n['offset'],'reason':'leaf link','hits':hits,'value':value})
                            failed_leaves.append({'member':m['member'],'tree_offset':e['offset'],'node_offset':n['offset'],
                                'node_iso_offset':c['fbb_iso_offset']+e['offset']+8+n['offset'],'category':e['category'],'city_value':e['city_name_id'],
                                'prefix_hex':n['prefix_hex'],'anchor':anchors[value],'match_ordinals':hits})
                        else:
                            counts['exact_links']+=1;counts['multi_block_leaves']+=len({i//16 for i in hits})>1
                            controls['leaf_as_poi_ordinal:exact' if value==hits[0] else 'leaf_as_poi_ordinal:rejected']+=1
                            controls['leaf_as_text_offset:exact' if value==anchors[value]['text_offset'] else 'leaf_as_text_offset:rejected']+=1
                    check(e['body_size']==len(body),'Body inverse length')
                    rebuilt+=b'FBB1'+e['city_name_id'].to_bytes(2,'big')+len(body).to_bytes(2,'big')+body
                    check(e['matching_pois']==len(expected) and e['covered_pois']==len(covered),'Group coverage')
                    if covered!=expected:failures.append({'tree':e['offset'],'reason':'coverage','missing':sorted(expected-covered)})
                    wrong_end=e['offset']+len(body)
                    controls['length_includes_header:next_marker_match' if fbb[wrong_end:wrong_end+4] in (b'FBB1',b'FBBT',b'FBBx') else 'length_includes_header:rejected']+=1
                check(rebuilt==fbb,'Complete source byte inverse')
                if set(groups)!=expected_groups or len(groups)!=len(set(groups)):failures.append({'reason':'category/city group set'})
                if markers!=sorted({p['category'] for p in sp}):failures.append({'reason':'category markers'})
                counts['categories']=len(markers)
                check(failures==c['failures'],'Every retained failure')
                check(dict(counts)==c['totals'] and dict(controls)==c['controls'],'Independent totals/controls')
                aggregate.update(counts);aggregate_controls.update(controls);failcount+=len(failures)
                def sorted_groups(g):return sorted(g,key=lambda x:(-1 if x[0] is None else x[0],x[1]))
                case_summaries.append({'member':m['member'],'totals':dict(counts),'failure_reasons':dict(Counter(f['reason'] for f in failures)),
                    'extra_groups_under_equality':sorted_groups(set(groups)-expected_groups),'missing_groups_under_equality':sorted_groups(expected_groups-set(groups))})
            check(dict(aggregate)==report['totals'] and dict(aggregate_controls)==report['controls'] and failcount==report['failure_count'],'Cohort results')
            all_totals.update(aggregate);results.append({'cohort':cohort,'totals':dict(aggregate),'controls':dict(aggregate_controls),'failure_count':failcount,'cases':case_summaries,'report_sha256':sha(report_path.read_bytes())})
    check(summary['records']==all_totals['records'],'Swift total')
    return {'status':'pass','interpretation':'Framing/inverse and all numeric anchor targets verified. Exact city-ID equality fails the reserved trial; retain all 44 failed leaves and one group-set failure.',
            'totals':dict(all_totals),'stored_anchor_targets':stored_targets,'failed_leaves':failed_leaves,'cohorts':results,'swift_summary':summary}


if __name__=='__main__':
    destination=Path(sys.argv[1]);check(not destination.exists(),'Output exists');result=verify()
    with destination.open('x') as out:json.dump(result,out,indent=2,sort_keys=True);out.write('\n')
    print(json.dumps({k:result[k] for k in ('status','totals','stored_anchor_targets','interpretation')}))
