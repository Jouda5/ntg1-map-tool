"""Independent v29 count, source reservation and reduced-input storage audit."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from verify_street_catalog import sha,encode,check,read_raw,safe
from verify_street_key_sections import audit as key_audit,raw_from_source as key_source,verify as key_verify
from verify_street_rows import header_inventory
from street_trailing_vector_audit_v23 import vector_context
from ntg1.core import Disc

PLAN=Path('work/street-record-count-selection-v29.json')
TOP={'records','anchor_ordinals','dictionary_bytes','reserved_word','groups','vectors'}


def raw_lower(value):
    check(type(value) is dict and set(value)==TOP and type(value['records']) is list,'Raw count public schema')
    n=len(value['records']);check(n<=0xffffffff,'Raw count u32 capacity')
    out=deepcopy(value);out['stream_record_word']=n;return out


def raw_from_source(legacy):
    check(type(legacy['stream_record_word']) is int and legacy['stream_record_word']==len(legacy['records']),'Source+60 differs from record count')
    public=key_source(legacy);del public['stream_record_word'];return public


def raw_analysis(b,decoded):
    n=len(decoded);check(int.from_bytes(b[36:40],'big')==n and int.from_bytes(b[44:48],'big')==2*n,'Raw count word/record framing')
    target=int.from_bytes(b[60:64],'big');texts=[r['text_bytes'] for r in decoded];offsets=[r['stream_offset'] for r in decoded];prefixes=[r['prefix_length'] for r in decoded]
    predictions={'record-count':n,'record-count-minus-one':n-1,'record-count-plus-one':n+1,
        'nonempty-text-count':len([t for t in texts if t!='']),'unique-text-count':len(set(texts)),
        'unique-stream-start-count':len(set(offsets)),'prefix-reset-count':len([p for p in prefixes if p==0]),
        'little-endian-record-count':sum(((n>>(8*i))&255)<<(24-8*i) for i in range(4))}
    models=[dict(model=m,prediction=p,matches=p==target) for m,p in predictions.items()]
    return dict(stored_word=target,record_count=n,word_table_count=n,stream_size=int.from_bytes(b[68:72],'big'),texts=texts,stream_offsets=offsets,prefix_lengths=prefixes,
        models=models,candidate_passed=models[0]['matches'],full_stream_consumed=True)


def audit(b,public,storage_native=None,count_native=None):
    lowered=raw_lower(public);a=key_audit(b,lowered,storage_native);analysis=raw_analysis(b,a['decoded_records'])
    check(analysis['candidate_passed'],'Generated+60 is not record count')
    if count_native is not None:check(count_native['analysis']==analysis,'Raw/native count analysis')
    spans=[s for s in a['spans'] if s['offset']==60]
    check(len(spans)==1 and spans[0]['size']==4 and spans[0]['status']=='supplied','Raw count ledger slot')
    spans[0].update(status='generated',label='generated street record count')
    a.update(generated_bytes=a['generated_bytes']+4,supplied_bytes=a['supplied_bytes']-4,derived_record_count_bytes=4,count_analysis=analysis)
    return a


def bindings(headers_path,report_path,native_path):
    headers=json.loads(headers_path.read_bytes());report=json.loads(report_path.read_bytes());native=json.loads(native_path.read_bytes());plan=json.loads(PLAN.read_bytes())
    check(report['stage'] in ('discovery','reserved','generation-synthetic','generation-source'),'Raw count stage')
    check(headers['selection_sha256']==report['selection_sha256']==sha(PLAN.read_bytes()) and headers['selector_sha256']==sha(Path('work/street_record_count_select.py').read_bytes()),'Raw count selection binding')
    check(report['headers_sha256']==native['headers_sha256']==sha(headers_path.read_bytes()) and native['report_sha256']==sha(report_path.read_bytes()),'Raw count report/native binding')
    for p,h in report['implementation_files'].items():check(sha(Path(p).read_bytes())==h,'Count implementation changed: '+p)
    if report['stage']=='reserved':
        freeze=json.loads(Path('work/street-record-count-freeze-v29.json').read_bytes())
        for p,h in freeze['hashes'].items():check(sha(Path(p).read_bytes())==h,'Count freeze changed: '+p)
    return plan,headers,report,native


def verify(iso,headers_path,report_path,native_path,output,storage_native_path=None):
    check(not output.exists(),'Raw count output exists');plan,headers,report,native=bindings(headers_path,report_path,native_path)
    generation=report['stage'].startswith('generation-');disc=None if generation else Disc(str(iso));cases=[]
    try:
        if disc:
            check(disc.verifiedMD5Count==report['verified_manifest_files']==native['verified_manifest_files']==9 and disc.expectedMD5==headers['vendor_md5']==report['vendor_md5'],'Count source manifest')
            if report['stage']=='discovery':
                inventory=json.loads(Path(plan['header_inventory']['path']).read_bytes())
                check(sha(Path(plan['header_inventory']['path']).read_bytes())==headers['header_inventory_sha256']==plan['header_inventory']['sha256'],'Count inventory binding')
                rows=header_inventory(disc);check(rows==inventory['eligible_headers'],'Count independent header inventory')
                pool=sorted([r for r in rows if r['member'] not in plan['excluded_body_cohorts'] and r['names']>=2],key=lambda r:(r['names'],r['street_size'],r['member']))
                expected=[dict(pool[0],role='reserved-small'),dict(pool[-1],role='reserved-large')]
                check(expected==headers['reserved'] and len(pool)==headers['reservation_candidates'],'Count independent reservation ranking')
            requests=headers['discovery'] if report['stage']=='discovery' else headers['reserved']
            check([c['id'] for c in report['cases']]==[r['member'] for r in requests],'Count source requests')
        else:
            check(storage_native_path is not None,'Native storage audit required')
            storage_path=safe(report_path.parent,report['storage_report_file']);storage=json.loads(storage_path.read_bytes());storage_native=json.loads(storage_native_path.read_bytes())
            check(sha(storage_path.read_bytes())==report['storage_report_sha256']==native['storage_report_sha256']==storage_native['report_sha256'],'Count native storage report binding')
            check(sha(Path(report['storage_headers_path']).read_bytes())==report['storage_headers_sha256']==storage_native['headers_sha256'],'Count storage headers binding')
            check([raw_lower(c['input']) for c in report['cases']]==[c['input'] for c in storage['cases']] and [c['id'] for c in report['cases']]==[c['id'] for c in storage['cases']],'Count public/native storage lowering')
            check(len(storage_native['cases'])==len(report['cases']),'Count native storage coverage')
        check(len(native['cases'])==len(report['cases']),'Count native coverage')
        for index,(c,n) in enumerate(zip(report['cases'],native['cases'])):
            check(c['id']==n['id'],'Count native ID');b=safe(report_path.parent,c['section_file']).read_bytes()
            check(sha(b)==c['section_sha256']==n['section_sha256'] and len(b)==c['size'],'Count section digest/size')
            if disc:
                r=requests[index];item=next(m for m in disc.members if m.name==r['member']);check((item.offset,item.size)==(r['iso_offset'],r['member_size']),'Count source member location')
                sections=disc.inspect(item).sections;z=next(z for z in sections if z.name=='ZE-NAMEN' and z.offset==r['street_offset'])
                original=disc.read(item.offset+z.offset,z.size);check(original==b and z.size==r['street_size'] and original[:100].hex()==r['header_hex'],'Count original source bytes/header')
                vectors=[vector_context(disc.read(item.offset+v.offset+20,v.size-20),v.offset) for v in sections if v.name=='VEKTORBLOCK']
                raw=read_raw(b,vectors);check(raw['input']==c['input'],'Count complete source logical input')
                analysis=raw_analysis(b,raw['decoded_records']);a=None
            else:
                a=audit(b,c['input'],storage_native['cases'][index],n);analysis=a['count_analysis']
            check(analysis==c['analysis']==n['analysis'],'Count raw/producer/native analysis')
            cases.append(dict(id=c['id'],analysis=analysis,**(dict(audit=a) if a else {})))
        admitted=all(c['analysis']['candidate_passed'] for c in cases)
        check(report['candidate_passed']==native['candidate_passed']==admitted,'Count aggregate admission')
        if generation:
            # Frozen full-source/layout verifier also reopens the ISO for reused source generation.
            key_verify(iso,Path(report['storage_headers_path']),storage_path,storage_native_path,output.with_name('storage-independent.json'))
        distinguished={m['model']:sum(not next(x for x in c['analysis']['models'] if x['model']==m['model'])['matches'] for c in cases) for m in cases[0]['analysis']['models'][1:]}
        informative=all(distinguished[m]>0 for m in ('record-count-minus-one','record-count-plus-one','prefix-reset-count','little-endian-record-count'))
        result=dict(stage=report['stage'],cases=cases,records=sum(c['analysis']['record_count'] for c in cases),native_raw_agreement=True,candidate_passed=admitted,
            informative_gate=informative,control_mismatches=distinguished,verified_manifest_files=9 if disc else None,
            report_sha256=sha(report_path.read_bytes()),native_sha256=sha(native_path.read_bytes()),export_allowed=False)
        if generation:result.update(generated_bytes=sum(c['audit']['generated_bytes'] for c in cases),supplied_bytes=sum(c['audit']['supplied_bytes'] for c in cases))
        output.write_bytes(encode(result));print(report['stage'],'raw/native:',len(cases),'tables',result['records'],'records; candidate',admitted,'informative',informative)
    finally:
        if disc:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('iso','headers','report','native','output'):p.add_argument(name,type=Path)
    p.add_argument('--storage-native',type=Path);a=p.parse_args();verify(a.iso,a.headers,a.report,a.native,a.output,a.storage_native)
