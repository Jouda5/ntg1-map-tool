"""v38 independent source framing, raw inverse, directory and reader audit.

Imports no candidate parser or control functions. A passing calculation does
not resolve global city semantics; all name-association hypotheses stay bounded.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.pois import PoiDecoder


def check(value,message):
    if not value:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def normalize(v):
    if isinstance(v,dict):return {k:normalize(x) for k,x in v.items() if x is not None}
    if isinstance(v,list):return [normalize(x) for x in v]
    return v


def verify():
    freeze=json.loads(Path('work/poi-city-freeze-v38.json').read_text())
    for path,h in freeze['hashes'].items():check(sha(Path(path).read_bytes())==h,'Frozen input: '+path)
    root=Path('outputs/poi-city-fixtures-v38');manifest=json.loads((root/'manifest.json').read_text())
    directory=json.loads(Path('outputs/poi-city-directory-v38.json').read_text());members=directory['members']
    catalog=json.loads(Path('outputs/global-poi-fixtures-v35/vectors.json').read_text())
    swift_root=Path('outputs/poi-city-swift-v38');sd=json.loads((swift_root/'directory.json').read_text())
    summary=json.loads((swift_root/'summary.json').read_text());sw=json.loads((swift_root/'name-witnesses.json').read_text())
    check(sd=={k:directory[k] for k in ('members','neighbors')},'Independent Swift tile/name directory')
    check(manifest['verified_manifest_files']==directory['verified_manifest_files']==summary['verified_manifest_files']==9,'Source admission')
    tile_members={}
    for name,m in members.items():tile_members.setdefault(str(m['tile_id']),[]).append(name)
    def bound(name,index):
        if index is None:return 'no_value'
        if name not in members:return 'not_xac'
        tables=members[name]['name_tables']
        if not tables:return 'no_name_table'
        return 'in_range' if any(index in range(t['declared_names']) for t in tables) else 'out_of_range'
    def tile(value,index):
        names=tile_members.get(str(value),[])
        return {'status':'known_tile' if names else 'unknown_tile','members':{name:bound(name,index) for name in names}}
    def vector(value,index):
        entry=catalog.get(str(value));names=sorted({c['member'] for c in entry['copies']}) if entry else []
        return {'status':'known_vector' if entry else 'unknown_vector','members':{name:bound(name,index) for name in names}}
    totals=Counter();cohorts=[];witness_count=0;seen_vectors=set();cities=set()
    old_global=json.loads(Path('outputs/global-poi-swift-v35/global-pois.json').read_text())
    with Path(manifest['iso']).open('rb') as source:
        for name,m in members.items():
            source.seek(m['member_iso_offset']);h=source.read(100)
            check(h.hex()==m['member_header_hex'] and int.from_bytes(h[76:78],'big')==m['tile_id'],'Source tile header')
            for t in m['name_tables']:
                source.seek(t['header_iso_offset']);h=source.read(68)
                check(h.hex()==t['header_hex'] and int.from_bytes(h[16:20],'big')==t['declared_names'],'Source name count')
        def verify_vector(gid):
            key=str(gid)
            if key in seen_vectors or key not in catalog:return
            seen_vectors.add(key)
            for c in catalog[key]['copies']:
                source.seek(c['iso_offset']);raw=source.read(c['size'])
                check(sha(raw)==catalog[key]['sha256'] and int.from_bytes(raw[52:54],'big')==gid,'Source vector-ID control')
        for cohort in ('discovery','reserved'):
            path=Path(f'outputs/poi-city-{cohort}-v38.json');r=json.loads(path.read_text())
            check(r['algorithm_sha256']==freeze['hashes']['work/poi_city_probe.py'],'Frozen algorithm')
            check(r['selection_sha256']==manifest['selection_sha256'],'Selection')
            check(r['directory_sha256']==freeze['hashes']['outputs/poi-city-directory-v38.json'] and r['vectors_sha256']==freeze['hashes']['outputs/global-poi-fixtures-v35/vectors.json'],'Control identity')
            selected=[m for m in manifest['members'] if m['cohort']==cohort]
            check([c['member'] for c in r['cases']]==[m['member'] for m in selected],'Fixed cohort')
            patterns=Counter();road_controls=Counter();city_texts=set();case_results=[];bytes_count=count=0;counterexamples=[]
            for case,m in zip(r['cases'],selected):
                source.seek(m['member_iso_offset']);raw=source.read(m['member_size'])
                check(sha(raw)==m['member_sha256']==case['member_sha256'],'POI source hash')
                check(raw==(root/(m['member']+'.bin')).read_bytes(),'Fixture bytes')
                s=next(s for s in m['sections'] if s['name']=='GLOBAL POIS');check(case['section']==s,'Section')
                b=raw[s['offset']+20:s['offset']+s['size']]
                def u(at,n=4):
                    check(0<=at<=len(b)-n,'Raw read bounds');return int.from_bytes(b[at:at+n],'big')
                py=PoiDecoder.decode(b,global_references=True);sp=json.loads((swift_root/(m['member']+'.json')).read_text())
                check(normalize(py)==normalize(sp),'Complete reader parity')
                check(len(py)==len(case['records'])==u(4),'Record count')
                if cohort=='discovery':
                    old=json.loads(Path('outputs/poi-extension-swift-v37',m['member']+'.json').read_text())
                    check(normalize([{k:v for k,v in p.items() if k!='cityReferenceExtra'} for p in py])==normalize(old),'Prior v37 fields')
                else:
                    old=[p for p in old_global if p['source']==m['member']]
                    check(len(old)==len(py),'Prior global count')
                    for now,before in zip(py,old):check(all(normalize(now.get(k))==normalize(v) for k,v in before.items() if k!='source'),'Prior v35 fields')
                starts=[u(u(68)-20+3*i,3) for i in range(u(64))]+[u(60)]
                for group in range(u(64)):
                    n=min(16,u(4)-16*group);p=u(56)-20+starts[group]+n;end=u(56)-20+starts[group+1]
                    for j in range(n):
                        ordinal=16*group+j;begin=p;flags,lf=u(p,1),u(p+1,1)
                        p+=2+(flags&3)+1+((flags>>2)&3)+1+((flags>>4)&1)+1+bool(flags&128)
                        at=p;fw=2 if lf&1 else 1;a=u(p,fw);p+=fw
                        extra=u(p,2) if lf&2 else None;p+=2*bool(lf&2)
                        field=b[at:p];combined=int.from_bytes(field,'big')
                        inverse=a.to_bytes(fw,'big')+(extra.to_bytes(2,'big') if extra is not None else b'')
                        check(inverse==field,'City-associated byte inverse')
                        pw=(lf>>2&3)+1;ow=2 if lf&16 else 1;gid=u(p,pw);off=u(p+pw,ow);p+=pw+ow
                        if lf&128:
                            length=u(p,2);check(length>=4 and p+length<=end,'Extension bounds');p+=length
                        check(p<=end,'Record bounds')
                        row=case['records'][ordinal]
                        f={'offset':at,'raw_hex':field.hex(),'first_width':fw,'first':a,'following_u16':extra,'combined_value':combined,'matches_03ffff':field.hex()=='03ffff'}
                        check(row['city_fields']==f,'Independent raw city fields')
                        check(row['record_start']==begin and row['record_end']==p and row['record_hex']==b[begin:p].hex(),'Record source span')
                        check(row['flags']==flags and row['link_flags']==lf and row['main_global_id']==gid and row['main_offset']==off,'Flags/reference')
                        check(row['city_iso_offset']==m['member_iso_offset']+s['offset']+20+at,'Source field address')
                        check(py[ordinal]['cityNameID']==a and py[ordinal]['cityReferenceExtra']==extra,'Reader raw values')
                        check(row['name']==sp[ordinal]['name'] and row['text_city']==sp[ordinal]['fields'].get('city'),'Independent text context')
                        controls={'first_tile_following_name':tile(a,extra),'following_tile_first_name':tile(extra,a),
                                  'first_vector_following_name':vector(a,extra),'following_vector_first_name':vector(extra,a),
                                  'combined_is_tile':str(combined) in tile_members,'combined_is_vector':str(combined) in catalog}
                        main=[]
                        if gid!=0 or off!=0:
                            verify_vector(gid)
                            if str(gid) in catalog:
                                for name in sorted({c['member'] for c in catalog[str(gid)]['copies']}):
                                    if name in members:main.append({'member':name,'first_name':bound(name,a),'following_name':bound(name,extra),'combined_name':bound(name,combined)})
                        controls['main_road_tables']=main
                        check(row['controls']==controls,'Address-space controls')
                        verify_vector(a)
                        if extra is not None:verify_vector(extra)
                        for table in main:
                            for key in ('first_name','following_name','combined_name'):road_controls[f'{key}:{table[key]}']+=1
                        count+=1;bytes_count+=len(field);patterns[field.hex()]+=1
                        if row['text_city'] is not None:city_texts.add(row['text_city']);cities.add(row['text_city'])
                        if field.hex()!='03ffff':counterexamples.append({'member':m['member'],'ordinal':ordinal})
                    check(p==end,'Exact record block consumption')
                case_results.append({'member':m['member'],'records':len(py)})
            for witness in r['name_witnesses']:
                counterpart=sw[witness_count];witness_count+=1
                check(counterpart=={k:witness[k] for k in ('poi_member','poi_ordinal','target_member','name_id','decoded')},'Independent name witness')
                table=witness['table'];check(table in members[witness['target_member']]['name_tables'],'Witness table identity')
                source.seek(table['header_iso_offset']);nb=source.read(table['section_size']-20)
                check(sha(nb)==witness['table_sha256'],'Witness table source hash')
                check(witness['text_equal']==(witness['decoded']['text']==witness['poi_city_text']),'Text control comparison')
                case=next(c for c in r['cases'] if c['member']==witness['poi_member']);row=case['records'][witness['poi_ordinal']]
                check(witness['poi_ordinal']<2 and witness['name_id']==row['city_fields']['first'] and witness['poi_city_text']==row['text_city'],'Fixed witness selection')
            expected={'records':count,'city_field_bytes':bytes_count,'patterns':dict(patterns),'distinct_city_texts':len(city_texts),'pattern_counterexamples':counterexamples,'road_table_controls':dict(road_controls)}
            check(r['totals']==expected,'Independent totals')
            totals.update(records=count,city_field_bytes=bytes_count);cohorts.append({'cohort':cohort,'totals':expected,'cases':case_results,'report_sha256':sha(path.read_bytes())})
    check(summary['records']==totals['records'] and summary['name_witnesses']==witness_count==len(sw),'Swift counts')
    # Local field semantics and complete previous POI output must stay unchanged.
    local_count=0
    local_manifest=json.loads(Path('outputs/poi-road-fixtures-v34/manifest.json').read_text())
    for m in local_manifest['members']:
        raw=Path('outputs/poi-road-fixtures-v34',m['member']+'.bin').read_bytes()
        check(sha(raw)==m['member_sha256'],'Local regression source hash')
        s=next(s for s in m['sections'] if s['name']=='LOCAL POIS');pois=PoiDecoder.decode(raw[s['offset']+20:s['offset']+s['size']])
        check(all(p['cityReferenceExtra'] is None for p in pois),'Local extra remains absent')
        old=json.loads(Path('outputs/poi-extension-swift-v37',m['member']+'.json').read_text())
        check(normalize([{k:v for k,v in p.items() if k!='cityReferenceExtra'} for p in pois])==normalize(old),'Local regression fields')
        local_count+=len(pois)
    return {'status':'pass','totals':dict(totals),'distinct_city_texts':len(cities),'cohorts':cohorts,'swift_summary':summary,
            'source_checked_vector_controls':len(seen_vectors),'unchanged_local_pois':local_count,
            'directory_sha256':sha((swift_root/'directory.json').read_bytes()),
            'conclusion':'Raw fields and failed address controls verified; no semantic sentinel or global city-name association established.'}


if __name__=='__main__':
    result=verify()
    with Path(sys.argv[1]).open('x') as out:json.dump(result,out,indent=2,sort_keys=True)
    print(json.dumps({k:result[k] for k in ('status','totals','distinct_city_texts','source_checked_vector_controls','unchanged_local_pois')}))
