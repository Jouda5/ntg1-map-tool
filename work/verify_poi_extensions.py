"""Independent v37 source framing, field inverse, Swift targets and reader parity.

No candidate parser is imported. The raw POI walk locates extension boundaries;
an independent reference-at-a-time walk checks nibble order and target addresses.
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


def layout(raw,fixed=None,reverse=False):
    check(len(raw)>=4 and int.from_bytes(raw[:2],'big')==len(raw),'size')
    count=int.from_bytes(raw[2:4],'big');cursor=4;controls=[];refs=[]
    for ordinal in range(count):
        if ordinal%2==0:
            check(cursor<len(raw),'control bounds')
            control_at=cursor;control=raw[cursor];cursor+=1
            controls.append({'offset':control_at,'value':control})
            check(ordinal!=count-1 or control<16,'unused nibble')
        which=(ordinal%2)^int(reverse);code=(control//(16**which))%16
        check(code<8,'control bit')
        prefix_width,offset_width=fixed or ((code%4)+1,2 if code>=4 else 1)
        check(cursor+prefix_width+offset_width<=len(raw),'reference bounds')
        link=raw[cursor:cursor+prefix_width+offset_width]
        refs.append({'ordinal':ordinal,'offset_in_extension':cursor,'control_offset':control_at,
                     'prefix':int.from_bytes(link[:prefix_width],'big'),'prefix_width':prefix_width,
                     'offset':int.from_bytes(link[prefix_width:],'big'),'offset_width':offset_width,'raw_hex':link.hex()})
        cursor+=len(link)
    check(cursor==len(raw),'remainder')
    return {'count':count,'controls':controls,'references':refs}


def verify():
    freeze=json.loads(Path('work/poi-extension-freeze-v37.json').read_text())
    for path,h in freeze['hashes'].items():check(sha(Path(path).read_bytes())==h,'Frozen input: '+path)
    root=Path('outputs/poi-extension-fixtures-v37');manifest=json.loads((root/'manifest.json').read_text())
    catalog=json.loads(Path('outputs/global-poi-fixtures-v35/vectors.json').read_text())
    swift_root=Path('outputs/poi-extension-swift-v37');swift_fields=json.loads((swift_root/'descriptors.json').read_text())
    swift_summary=json.loads((swift_root/'summary.json').read_text())
    check(manifest['verified_manifest_files']==swift_summary['verified_manifest_files']==9,'Manifest admission')
    seen=set();cohorts=[];legacy_records=0;all_totals=Counter()
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery','reserved'):
            path=Path(f'outputs/poi-extension-{cohort}-v37.json');report=json.loads(path.read_text())
            check(report['algorithm_sha256']==freeze['hashes']['work/poi_extension_probe.py'],'Algorithm identity')
            check(report['selection_sha256']==manifest['selection_sha256'],'Selection identity')
            check(report['vectors_sha256']==freeze['hashes']['outputs/global-poi-fixtures-v35/vectors.json'],'Catalog identity')
            for gid,entry in report['used_vectors'].items():
                check(entry==catalog[gid],'Catalog entry')
                check(report['descriptor_inventories'][gid]==swift_fields[gid],'Independent descriptor inventories')
                if gid in seen:continue
                seen.add(gid)
                for copy in entry['copies']:
                    source.seek(copy['iso_offset']);raw=source.read(copy['size'])
                    check(sha(raw)==entry['sha256'] and int.from_bytes(raw[52:54],'big')==int(gid),'Vector source identity')
                    for f in swift_fields[gid].values():check(int.from_bytes(raw[f['offset']:f['offset']+2],'big')==f['word'],'Descriptor source word')
            members=[m for m in manifest['members'] if m['cohort']==cohort]
            check([c['member'] for c in report['cases']]==[m['member'] for m in members],'Fixed membership')
            totals=Counter();widths=Counter();controls=Counter();targets=Counter();negative={k:Counter() for k in ('fixed_widths','high_nibble_first','count_as_control_items')};cases=[]
            for case,member in zip(report['cases'],members):
                source.seek(member['member_iso_offset']);raw=source.read(member['member_size'])
                check(sha(raw)==member['member_sha256']==case['member_sha256'],'Member source hash')
                check(raw==(root/(member['member']+'.bin')).read_bytes(),'Fixture bytes')
                global_mode=member['member'].endswith('.poi');section=case['section']
                check(section in member['sections'] and section['name']==('GLOBAL POIS' if global_mode else 'LOCAL POIS'),'Section identity')
                vectors=[s for s in member['sections'] if s['name']=='VEKTORBLOCK']
                b=raw[section['offset']+20:section['offset']+section['size']]
                def u(at,n=4):
                    check(0<=at<=len(b)-n,'Raw bounds')
                    return int.from_bytes(b[at:at+n],'big')
                python=PoiDecoder.decode(b,global_references=global_mode)
                swift=json.loads((swift_root/(member['member']+'.json')).read_text())
                check(normalize(python)==normalize(swift),'Complete reader parity')
                check(len(python)==case['records']==u(4),'POI counts')
                if cohort=='discovery':
                    old=json.loads(Path('outputs/poi-zero-swift-v36',member['member']+'.json').read_text())['pois']
                    check(normalize([{k:v for k,v in p.items() if k!='referenceExtension'} for p in python])==normalize(old),'Legacy reader fields')
                    legacy_records+=len(old)
                starts=[u(u(68)-20+3*i,3) for i in range(u(64))]+[u(60)]
                extensions=iter(case['extensions']);extension_count=ref_count=byte_count=0
                for group in range(u(64)):
                    n=min(16,u(4)-16*group);cursor=u(56)-20+starts[group]+n;end=u(56)-20+starts[group+1]
                    for j in range(n):
                        ordinal=16*group+j;flags,lf=u(cursor,1),u(cursor+1,1)
                        cursor+=2+(1+(flags&3))+(1+((flags>>2)&3))+(1+((flags>>4)&1))+bool(flags&128)
                        cursor+=1+bool(lf&1)+2*bool(lf&2)
                        pw=1+((lf>>2)&3) if global_mode else 1;ow=1+bool(lf&16)
                        main_prefix,main_offset=u(cursor,pw),u(cursor+pw,ow);cursor+=pw+ow
                        if not lf&128:
                            check(python[ordinal]['referenceExtension'] is None,'Absent extension')
                            check(cursor<=end,'Record bounds');continue
                        size=u(cursor,2);check(size>=4 and cursor+size<=end,'Extension outer bounds')
                        ext=b[cursor:cursor+size];entry=next(extensions)
                        check(entry['poi_ordinal']==ordinal and entry['extension_offset']==cursor,'Extension location')
                        check(entry['extension_iso_offset']==member['member_iso_offset']+section['offset']+20+cursor,'Extension source address')
                        check(entry['raw_hex']==ext.hex() and entry['main_prefix']==main_prefix and entry['main_offset']==main_offset,'Raw extension/main fields')
                        parsed=layout(ext);check(entry['status']=='decoded','Supported trial')
                        expected=entry['parsed'];check(parsed['count']==expected['count'] and parsed['controls']==expected['controls'],'Count and controls')
                        check(len(parsed['references'])==len(expected['references']),'Reference count')
                        inverse=bytearray(size.to_bytes(2,'big')+len(parsed['references']).to_bytes(2,'big'));public=[]
                        for ref,witness in zip(parsed['references'],expected['references']):
                            check(ref=={k:v for k,v in witness.items() if k!='target'},'Independent extension fields')
                            if ref['ordinal']%2==0:inverse.append(ext[ref['control_offset']])
                            check(len(inverse)==ref['offset_in_extension'],'Inverse reference offset')
                            inverse+=ref['prefix'].to_bytes(ref['prefix_width'],'big')+ref['offset'].to_bytes(ref['offset_width'],'big')
                            if global_mode:
                                gid=ref['prefix'];copies=catalog[str(gid)]['copies']
                            else:
                                check(ref['prefix']<len(vectors),'Local ordinal')
                                v=vectors[ref['prefix']];gid=int.from_bytes(raw[v['offset']+52:v['offset']+54],'big')
                                copies=[dict(member=member['member'],member_iso_offset=member['member_iso_offset'],section_offset=v['offset'],iso_offset=member['member_iso_offset']+v['offset'],size=v['size'])]
                                check(copies[0] in catalog[str(gid)]['copies'],'Local vector address')
                            descriptor=swift_fields[str(gid)].get(str(ref['offset']))
                            check(descriptor is not None,'Exact parsed forward descriptor')
                            target={'status':'exact_descriptor','global_id':gid,'descriptor':descriptor,
                                    'copies':[dict(c,target_iso_offset=c['iso_offset']+ref['offset'],target_member_offset=c['section_offset']+ref['offset']) for c in copies]}
                            check(witness['target']==target,'Target identity')
                            public.append(dict(byteOffset=ref['offset_in_extension'],linkBlock=None if global_mode else ref['prefix'],linkPrefix=ref['prefix'],linkPrefixBytes=ref['prefix_width'],linkOffset=ref['offset'],linkOffsetBytes=ref['offset_width']))
                            widths[f"{ref['prefix_width']}+{ref['offset_width']}"]+=1;targets['exact_descriptor']+=1
                        check(bytes(inverse)==ext,'Whole extension inverse')
                        check(python[ordinal]['referenceExtension']==dict(rawHex=ext.hex(),referenceCount=parsed['count'],status='decoded',references=public),'Integrated extension')
                        for key,kwargs in [('fixed_widths',{'fixed':(3 if global_mode and pw==3 else 2 if global_mode else 1,2)}),('high_nibble_first',{'reverse':True})]:
                            try:control=layout(ext,**kwargs);outcome='same_fields' if control==parsed else 'different_fields'
                            except ValueError:outcome='error'
                            recorded=entry['negative_controls'][key]
                            check(outcome==(recorded if recorded in ('same_fields','different_fields') else 'error'),'Negative control')
                            negative[key][recorded]+=1
                        count_control='same_count' if parsed['count']==len(parsed['controls']) else 'wrong_count'
                        check(entry['negative_controls']['count_as_control_items']==count_control,'Count control')
                        negative['count_as_control_items'][count_control]+=1
                        controls.update(f"{c['value']:02x}" for c in parsed['controls'])
                        extension_count+=1;ref_count+=parsed['count'];byte_count+=size;cursor+=size
                    check(cursor==end,'Exact record block boundary')
                check(next(extensions,None) is None,'No skipped extension')
                totals.update(records=len(python),extensions=extension_count,extension_bytes=byte_count,references=ref_count)
                cases.append({'member':member['member'],'records':len(python),'extensions':extension_count,'references':ref_count,'extension_bytes':byte_count})
            combined=dict(totals,statuses={'decoded':totals['extensions']},targets=dict(targets),controls=dict(controls),widths=dict(widths),negative_controls={k:dict(v) for k,v in negative.items()})
            check(combined==report['totals'],'Verified totals')
            all_totals.update(totals);cohorts.append({'cohort':cohort,'cases':cases,'totals':combined,'report_sha256':sha(path.read_bytes())})
    check(set(swift_fields)==seen and len(seen)==swift_summary['target_blocks'],'Independent target coverage')
    check(sum(map(len,swift_fields.values()))==swift_summary['descriptors'],'Descriptor count')
    check((all_totals['records'],all_totals['extensions'],all_totals['references'])==(swift_summary['pois'],swift_summary['extensions'],swift_summary['references']),'Swift totals')
    return {'status':'pass','totals':dict(all_totals),'unchanged_legacy_records':legacy_records,'cohorts':cohorts,'swift_summary':swift_summary,
            'swift_descriptors_sha256':sha((swift_root/'descriptors.json').read_bytes()),
            'scope':'Fixed eight-member source trial; exact forward fields do not establish access, ordering, new-POI choice or complete reciprocal topology.'}


if __name__=='__main__':
    result=verify()
    with Path(sys.argv[1]).open('x') as out:json.dump(result,out,indent=2,sort_keys=True)
    print(json.dumps({k:result[k] for k in ('status','totals','unchanged_legacy_records','swift_summary')}))
