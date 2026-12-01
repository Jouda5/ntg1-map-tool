"""V28 independent key, whole-section and source-refusal audit; no producer imports."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from verify_street_catalog import audit as catalog_audit, raw_lower, raw_source_facts, read_raw, safe, check, sha, encode
from verify_street_search import raw_key
from street_trailing_vector_audit_v23 import vector_context
from ntg1.core import Disc

CONTRACT=Path('work/street-key-section-contract-v28.json')
TOP={'records','anchor_ordinals','dictionary_bytes','reserved_word','groups','vectors','stream_record_word'}
RECORD={'text_bytes','class_code','b5','tag','trailer','trailer_width'}


def raw_derive(value):
    check(type(value) is dict and set(value)==TOP,'Raw key public schema')
    records=value['records'];ids=value['anchor_ordinals']
    check(type(records) is list and all(type(r) is dict and set(r)==RECORD for r in records),'Raw key record schema')
    check(type(ids) is list and all(type(i) is int and 0<=i<len(records) for i in ids),'Raw anchor ordinal integer/range')
    check(all(ids[i-1]<ids[i] for i in range(1,len(ids))),'Raw anchor ordinal order/uniqueness')
    anchors=[];derivation=[]
    for i in ids:
        check(type(records[i]['text_bytes']) is str,'Raw anchor hex string')
        text=bytes.fromhex(records[i]['text_bytes'])
        try:k,trace=raw_key(text)
        except ValueError as e:raise ValueError('Anchor '+str(i)+': '+str(e)) from e
        anchors.append(dict(record_index=i,key_hex=k.hex()))
        derivation.append(dict(record_index=i,key_hex=k.hex(),trace=trace))
    lowered=deepcopy({k:v for k,v in value.items() if k!='anchor_ordinals'});lowered['anchors']=anchors
    return lowered,derivation


def raw_from_source(legacy):
    # Independent text/key refusal precedes any class-catalog claims.
    public=deepcopy({k:v for k,v in legacy.items() if k not in ('anchors','trailing_rows')})
    public['records']=[dict({k:v for k,v in r.items() if k!='area'},class_code=0) for r in legacy['records']]
    public['anchor_ordinals']=[a['record_index'] for a in legacy['anchors']]
    lowered,_=raw_derive(public)
    check(lowered['anchors']==legacy['anchors'],'Source keys differ from restricted generation')
    facts=raw_source_facts(legacy)
    for r,c in zip(public['records'],facts['class_codes']):r['class_code']=c
    return public


def audit(raw,public,native=None):
    lowered,derivation=raw_derive(public)
    a=catalog_audit(raw,lowered,native)
    if native is not None:check(native['key_derivation']==derivation,'Native/raw derived keys/trace')
    promoted=0
    for s in a['spans']:
        if s['label']=='anchor key':
            check(s['status']=='supplied' and s['size']==8,'Raw anchor ledger')
            s.update(status='generated',label='generated restricted anchor key');promoted+=8
    check(promoted==8*len(public['anchor_ordinals']),'Raw key promotion coverage')
    a.update(key_derivation=derivation,derived_key_bytes=promoted,
             supplied_bytes=a['supplied_bytes']-promoted,generated_bytes=a['generated_bytes']+promoted)
    return a


def bindings(headers_path,report_path,native_path):
    headers=json.loads(headers_path.read_bytes());report=json.loads(report_path.read_bytes());native=json.loads(native_path.read_bytes())
    check(report['stage'] in ('synthetic','source'),'Key section stage')
    check(report['contract_sha256']==headers['v28_contract_sha256']==sha(CONTRACT.read_bytes()),'Key contract binding')
    check(report['headers_sha256']==native['headers_sha256']==sha(headers_path.read_bytes()) and native['report_sha256']==sha(report_path.read_bytes()),'Key report/native binding')
    for p,h in report['implementation_files'].items():check(sha(Path(p).read_bytes())==h,'Key implementation changed: '+p)
    if report['stage']=='source':
        freeze=json.loads(Path('work/street-key-section-freeze-v28.json').read_bytes())
        for p,h in freeze['hashes'].items():check(sha(Path(p).read_bytes())==h,'Key frozen input changed: '+p)
    return headers,report,native


def verify(iso,headers_path,report_path,native_path,output):
    check(not output.exists(),'Key verification output exists')
    headers,report,native=bindings(headers_path,report_path,native_path)
    disc=Disc(str(iso)) if report['stage']=='source' else None
    try:
        sources=[];expected=[]
        if disc:
            check(disc.verifiedMD5Count==report['verified_manifest_files']==native['verified_manifest_files']==9 and disc.expectedMD5==headers['vendor_md5']==report['vendor_md5'],'Key source manifest')
            check([s['id'] for s in report['sources']]==[r['member'] for r in headers['sources']] and len(native['sources'])==len(report['sources']),'Key whole source inventory')
            for r,s,n in zip(headers['sources'],report['sources'],native['sources']):
                item=next(m for m in disc.members if m.name==r['member'])
                check((item.offset,item.size)==(r['iso_offset'],r['member_size']),'Key source member location')
                sections=disc.inspect(item).sections;z=next(z for z in sections if z.name=='ZE-NAMEN' and z.offset==r['street_offset'])
                original=disc.read(item.offset+z.offset,z.size)
                check(z.size==r['street_size'] and original[:100].hex()==r['header_hex'] and original==safe(report_path.parent,s['source_file']).read_bytes() and sha(original)==s['source_sha256']==n['source_sha256'],'Key original bytes/header/digest')
                vectors=[vector_context(disc.read(item.offset+v.offset+20,v.size-20),v.offset) for v in sections if v.name=='VEKTORBLOCK']
                legacy=read_raw(original,vectors)['input'];check(legacy==s['logical_input'],'Key original complete logical input')
                try:public=raw_from_source(legacy)
                except ValueError as e:
                    result=dict(id=item.name,source_sha256=sha(original),status='refused',reason=str(e))
                    check(s['status']=='refused' and s['reason']==str(e) and result==n,'Key expected whole-source refusal')
                    check(item.name!='ED722_VA01_1.xac','Unexpected positive source refusal')
                else:
                    result=dict(id=item.name,source_sha256=sha(original),status='generated',key_derivation=raw_derive(public)[1])
                    check(s['status']=='generated' and result==n and item.name=='ED722_VA01_1.xac','Key expected positive source')
                    expected.append(dict(id=item.name+'-baseline',input=public))
                    edit=deepcopy(public);edit['records'][1]['text_bytes']=(bytes.fromhex(edit['records'][1]['text_bytes'])+b' EXTENSION').hex()
                    expected.append(dict(id=item.name+'-edited',input=edit))
                sources.append(result)
            check([dict(id=c['id'],input=c['input']) for c in report['cases']]==expected,'Key source baseline/fixed edit inventory')
        check(len(report['cases'])==len(native['cases']),'Key native case coverage')
        cases=[]
        for c,n in zip(report['cases'],native['cases']):
            check(c['id']==n['id'],'Key native case ID');b=safe(report_path.parent,c['section_file']).read_bytes()
            check(sha(b)==c['section_sha256'] and len(b)==c['size'],'Key generated digest/size')
            cases.append(dict(id=c['id'],audit=audit(b,c['input'],n)))
        result=dict(stage=report['stage'],sources=sources,cases=cases,native_raw_agreement=True,
            report_sha256=sha(report_path.read_bytes()),native_sha256=sha(native_path.read_bytes()),
            records=sum(c['audit']['records'] for c in cases),anchors=sum(c['audit']['anchors'] for c in cases),
            links=sum(len(c['audit']['associations']['links']) for c in cases),rows=sum(c['audit']['trailing_count'] for c in cases),
            generated_bytes=sum(c['audit']['generated_bytes'] for c in cases),supplied_bytes=sum(c['audit']['supplied_bytes'] for c in cases),export_allowed=False)
        output.write_bytes(encode(result));print(report['stage'],'independent key/raw/native:',len(cases),'sections',result['records'],'names',result['anchors'],'anchors')
    finally:
        if disc:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('iso','headers','report','native','output'):p.add_argument(name,type=Path)
    a=p.parse_args();verify(a.iso,a.headers,a.report,a.native,a.output)
