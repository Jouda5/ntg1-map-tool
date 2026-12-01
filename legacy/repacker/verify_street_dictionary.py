"""Independent v30 opcode, dictionary, full section and source audit."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from verify_street_catalog import sha,encode,check,read_raw,safe
from verify_street_record_count import audit as count_audit,raw_from_source as count_source
from verify_street_key_sections import raw_derive
from street_trailing_vector_audit_v23 import vector_context
from ntg1.core import Disc

CONTRACT=Path('work/street-dictionary-contract-v30.json')
TOP={'records','anchor_ordinals','reserved_word','groups','vectors'}


def raw_lower(value):
    check(type(value) is dict and set(value)==TOP,'Raw dictionary public schema')
    out=deepcopy(value);out['dictionary_bytes']='00'*2500;return out


def raw_from_source(legacy):
    out=count_source(legacy);del out['dictionary_bytes'];return out


def walk(words,stream):
    check(type(stream) is bytes and all(type(w) is int and 0<=w<=65535 for w in words),'Raw opcode input')
    cursor=0;previous=b'';events=[];counts=dict(literal_escape=0,literal_run=0,terminator=0);literal=0;metadata=0
    for i,w in enumerate(words):
        begin=cursor;prefix=w&31;check(prefix<=len(previous),'Raw opcode prefix bounds')
        text=bytearray(previous[:prefix]);local=0;ops=0
        while not text or text[-1]!=2:
            check(cursor<len(stream),'Raw opcode truncated text');op=stream[cursor];cursor+=1;ops+=1
            if op>=6:raise ValueError('Raw dictionary token reference at '+str(cursor-1))
            if op==2:text.append(2);counts['terminator']+=1
            elif op==1:
                check(cursor<len(stream),'Raw opcode truncated literal');text.append(stream[cursor]);cursor+=1;local+=1;counts['literal_escape']+=1
            elif op==3:
                check(cursor<len(stream),'Raw opcode truncated run length');length=stream[cursor];cursor+=1
                check(length<=len(stream)-cursor,'Raw opcode truncated run body');text.extend(stream[cursor:cursor+length]);cursor+=length;local+=length;counts['literal_run']+=1
            else:raise ValueError('Raw unsupported text opcode at '+str(cursor-1))
        check(2 not in text[:-1],'Raw opcode embedded terminator')
        tag=2 if w&64 else 0;check(tag<=len(stream)-cursor,'Raw opcode truncated tag');cursor+=tag
        width=0
        if w&128:
            while True:
                check(cursor<len(stream) and width<256,'Raw opcode truncated/overwide trailer');v=stream[cursor];cursor+=1;width+=1
                if v<128:break
        literal+=local;metadata+=tag+width
        events.append(dict(index=i,begin=begin,end=cursor,prefix_length=prefix,text_opcode_count=ops,literal_bytes=local,tag_bytes=tag,trailer_bytes=width));previous=bytes(text)
    check(cursor==len(stream),'Raw opcode trailing stream bytes')
    return dict(stream_size=len(stream),records=events,opcode_counts=counts,literal_bytes=literal,metadata_bytes=metadata,token_references=0,full_stream_consumed=True)


def dictionary_audit(b):
    check(type(b) is bytes and len(b)>=100 and b[:16]==b'ZE-NAMEN        ' and int.from_bytes(b[16:20],'big')+20==len(b),'Raw dictionary frame')
    n=lambda at:int.from_bytes(b[at:at+4],'big')
    at=n(52);check(n(48)==250 and n(56)==2500 and at>=100 and 2500<=len(b)-at,'Raw dictionary region/slots')
    check(b[at:at+2500]==bytes(2500),'Raw generated dictionary is not zero')
    word=n(40);count=n(36);start=n(64);size=n(68)
    check(word>=100 and word<=len(b) and count<=(len(b)-word)//2 and n(44)==2*count and start>=100 and start<=len(b) and size<=len(b)-start,'Raw opcode word/stream bounds')
    words=[int.from_bytes(b[word+2*i:word+2*i+2],'big') for i in range(count)]
    return dict(dictionary=dict(offset=at,size=2500,slots=250,zero_generated=True,sha256=sha(bytes(2500))),walk=walk(words,b[start:start+size]))


def audit(b,public,native=None):
    lowered=raw_lower(public);proof=dictionary_audit(b)
    a=count_audit(b,lowered,native)
    if native is not None:check(native['dictionary_audit']==proof,'Raw/native dictionary opcode proof')
    slots=[s for s in a['spans'] if s['label']=='dictionary']
    check(len(slots)==1 and slots[0]['size']==2500 and slots[0]['status']=='supplied' and slots[0]['offset']==proof['dictionary']['offset'],'Raw dictionary ledger slot')
    slots[0].update(status='generated',label='generated empty dictionary')
    a.update(generated_bytes=a['generated_bytes']+2500,supplied_bytes=a['supplied_bytes']-2500,derived_dictionary_bytes=2500,dictionary_audit=proof)
    return a


def verify(iso,headers_path,report_path,native_path,output):
    check(not output.exists(),'Dictionary verification output exists');headers=json.loads(headers_path.read_bytes());report=json.loads(report_path.read_bytes());native=json.loads(native_path.read_bytes())
    check(report['stage'] in ('synthetic','source'),'Dictionary stage')
    check(report['contract_sha256']==headers['v30_contract_sha256']==sha(CONTRACT.read_bytes()),'Dictionary contract binding')
    check(report['headers_sha256']==native['headers_sha256']==sha(headers_path.read_bytes()) and native['report_sha256']==sha(report_path.read_bytes()),'Dictionary report/native binding')
    for p,h in report['implementation_files'].items():check(sha(Path(p).read_bytes())==h,'Dictionary implementation changed: '+p)
    if report['stage']=='source':
        freeze=json.loads(Path('work/street-dictionary-freeze-v30.json').read_bytes())
        for p,h in freeze['hashes'].items():check(sha(Path(p).read_bytes())==h,'Dictionary freeze changed: '+p)
    disc=Disc(str(iso)) if report['stage']=='source' else None
    try:
        expected=[];sources=[]
        if disc:
            check(disc.verifiedMD5Count==report['verified_manifest_files']==native['verified_manifest_files']==9 and disc.expectedMD5==headers['vendor_md5']==report['vendor_md5'],'Dictionary source manifest')
            check([s['id'] for s in report['sources']]==[r['member'] for r in headers['sources']] and len(native['sources'])==len(report['sources']),'Dictionary whole-source inventory')
            for r,s,n in zip(headers['sources'],report['sources'],native['sources']):
                item=next(m for m in disc.members if m.name==r['member']);check((item.offset,item.size)==(r['iso_offset'],r['member_size']),'Dictionary source member location')
                sections=disc.inspect(item).sections;z=next(z for z in sections if z.name=='ZE-NAMEN' and z.offset==r['street_offset']);b=disc.read(item.offset+z.offset,z.size)
                check(z.size==r['street_size'] and b[:100].hex()==r['header_hex'] and sha(b)==s['source_sha256']==n['source_sha256'] and b==safe(report_path.parent,s['source_file']).read_bytes(),'Dictionary source bytes/header/digest')
                vectors=[vector_context(disc.read(item.offset+v.offset+20,v.size-20),v.offset) for v in sections if v.name=='VEKTORBLOCK']
                legacy=read_raw(b,vectors)['input'];check(legacy==s['logical_input'],'Dictionary complete source logical input')
                try:public=raw_from_source(legacy)
                except ValueError as e:
                    result=dict(id=item.name,source_sha256=sha(b),status='refused',reason=str(e))
                    check(s['status']=='refused' and s['reason']==str(e) and result==n and item.name!='ED722_VA01_1.xac','Dictionary expected whole-key-source refusal')
                else:
                    result=dict(id=item.name,source_sha256=sha(b),status='generated',key_derivation=raw_derive(dict(raw_lower(public),stream_record_word=len(public['records'])))[1])
                    check(result==n and s['status']=='generated' and item.name=='ED722_VA01_1.xac','Dictionary expected positive source')
                    expected.append(dict(id=item.name+'-baseline',input=public));edit=deepcopy(public)
                    edit['records'][1]['text_bytes']=(bytes.fromhex(edit['records'][1]['text_bytes'])+b' EXTENSION').hex();expected.append(dict(id=item.name+'-edited',input=edit))
                sources.append(result)
            check([dict(id=c['id'],input=c['input']) for c in report['cases']]==expected,'Dictionary fixed source baseline/edit inventory')
        check(len(report['cases'])==len(native['cases']),'Dictionary native case coverage');cases=[]
        prior_root=Path('outputs/street-record-count-v29')/('generation-source' if disc else 'generation-synthetic')
        prior=json.loads((prior_root/'report.json').read_bytes())
        for c,n in zip(report['cases'],native['cases']):
            check(c['id']==n['id'],'Dictionary native case ID');b=safe(report_path.parent,c['section_file']).read_bytes()
            check(sha(b)==c['section_sha256'] and len(b)==c['size'],'Dictionary generated digest/size')
            a=audit(b,c['input'],n);check(a['dictionary_audit']==c['dictionary_audit'],'Dictionary producer/raw opcode proof')
            old=next((x for x in prior['cases'] if x['id']==c['id']),None)
            if old:
                old_input=deepcopy(old['input']);old_input.pop('dictionary_bytes');check(old_input==c['input'],'Dictionary prior logical baseline differs')
                before=safe(prior_root,old['section_file']).read_bytes();at=a['dictionary_audit']['dictionary']['offset']
                check(len(before)==len(b) and before[:at]==b[:at] and before[at+2500:]==b[at+2500:],'Dictionary prior bytes outside region differ')
            cases.append(dict(id=c['id'],audit=a))
        result=dict(stage=report['stage'],cases=cases,sources=sources,native_raw_agreement=True,
            report_sha256=sha(report_path.read_bytes()),native_sha256=sha(native_path.read_bytes()),export_allowed=False,
            records=sum(c['audit']['records'] for c in cases),anchors=sum(c['audit']['anchors'] for c in cases),rows=sum(c['audit']['trailing_count'] for c in cases),links=sum(len(c['audit']['associations']['links']) for c in cases),
            generated_bytes=sum(c['audit']['generated_bytes'] for c in cases),supplied_bytes=sum(c['audit']['supplied_bytes'] for c in cases),derived_dictionary_bytes=2500*len(cases),
            literal_bytes=sum(c['audit']['dictionary_audit']['walk']['literal_bytes'] for c in cases),metadata_bytes=sum(c['audit']['dictionary_audit']['walk']['metadata_bytes'] for c in cases),token_references=0)
        output.write_bytes(encode(result));print(report['stage'],'dictionary raw/native:',len(cases),'sections',result['records'],'records;',result['supplied_bytes'],'supplied bytes')
    finally:
        if disc:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('iso','headers','report','native','output'):p.add_argument(name,type=Path)
    a=p.parse_args();verify(a.iso,a.headers,a.report,a.native,a.output)
