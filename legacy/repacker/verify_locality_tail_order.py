"""Independent raw tail/code relationship, model and span verification."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from verify_locality import audit_locality
from verify_locality_keys import check,sha,encode

MODELS=('class4_source','canonical_any_class','skip_invalid_class4','canonical_class13','reverse_source',
        'text_ascending','text_descending','packed_ascending','packed_descending','drop_first','drop_last','duplicate_first','deduplicate')
SELECTED='class4_source'
FIELDS=['source text, class bytes and text-record order; external/code-class meanings remain unassigned']


def raw_generate(records,model=SELECTED):
    from verify_packed_locality_tail import raw_codes
    check(model in MODELS,'Undeclared tail generation model')
    check([r['index'] for r in records]==list(range(len(records))),'Noncanonical decoded record order')
    chosen=[]
    for record in records:
        # Independent v14 fixed-position parser; temporary class enables grammar
        # control for any source class without importing candidate text logic.
        code=raw_codes([dict(record,record_class=4)])
        code=code[0] if code else None
        klass=record['record_class']
        if model==SELECTED and klass!=4 and code:raise ValueError('Unsupported canonical code in another class')
        if model=='canonical_any_class':take=bool(code)
        elif model=='canonical_class13':take=klass==13 and bool(code)
        else:
            if klass==4 and not code and model!='skip_invalid_class4':raise ValueError('Unsupported noncanonical class4 code')
            take=klass==4 and bool(code)
        if take:chosen.append(code)
    if model=='reverse_source':chosen=list(reversed(chosen))
    if model in ('text_ascending','text_descending'):chosen=sorted(chosen,key=lambda c:bytes.fromhex(c['text_bytes']),reverse=model.endswith('descending'))
    if model in ('packed_ascending','packed_descending'):chosen=sorted(chosen,key=lambda c:bytes.fromhex(c['encoded_hex']),reverse=model.endswith('descending'))
    if model=='drop_first':chosen=chosen[1:]
    if model=='drop_last':chosen=chosen[:-1]
    if model=='duplicate_first' and chosen:chosen.insert(0,chosen[0])
    if model=='deduplicate':
        unique=[];seen=[]
        for c in chosen:
            if c['encoded_hex'] not in seen:unique.append(c);seen.append(c['encoded_hex'])
        chosen=unique
    rows=[c['encoded_hex'] for c in chosen]
    check(model!=SELECTED or len(set(rows))==len(rows),'Unsupported duplicate class4 code')
    raw=bytes.fromhex(''.join(rows))
    return dict(record_indices=[c['record_index'] for c in chosen],row_hex=rows,generated_count=len(rows),generated_size=len(raw),generated_hex=raw.hex(),generated_sha256=sha(raw))


def audit_order(b,stats,section_offset=0,spans=None,native=None):
    check(len(b)>=76,'Tail generation header')
    count,at,size=[int.from_bytes(b[p:p+4],'big') for p in (64,68,72)]
    check(count==stats['tail_rows'] and size==4*count and at>=76 and at%4==0 and at+size==len(b),'Tail generation extent')
    raw=b[at:];actual=[raw[p:p+4].hex() for p in range(0,len(raw),4)];predictions={}
    for m in MODELS:
        try:
            generated=raw_generate(stats['decoded_records'],m)
            predictions[m]=dict(status='supported',**generated,count_match=generated['generated_count']==count,
                                bytes_match=generated['generated_hex']==raw.hex(),matching_rows=sum(x==y for x,y in zip(generated['row_hex'],actual)))
        except ValueError as e:predictions[m]=dict(status='unsupported',reason=str(e),count_match=False,bytes_match=False,matching_rows=0)
    from verify_packed_locality_tail import raw_codes
    result=dict(tail_rows=count,tail_offset=at,tail_size=size,source_tail_sha256=sha(raw),predictions=predictions,
                selected_rule_passed=predictions[SELECTED]['status']=='supported' and predictions[SELECTED]['count_match'] and predictions[SELECTED]['bytes_match'],nonempty=count>0,
                class4_records=sum(r['record_class']==4 for r in stats['decoded_records']),
                canonical_other_class_indices=[r['index'] for r in stats['decoded_records'] if r['record_class']!=4 and raw_codes([dict(r,record_class=4)])])
    if native is not None:
        selected=predictions[SELECTED]
        expected={k:v for k,v in selected.items() if k not in ('count_match','bytes_match','matching_rows')}
        expected['source_match']=result['selected_rule_passed']
        check(native['tail_generation']==expected,'Native text-only tail generation differs')
    if spans is not None:
        check(result['selected_rule_passed'],'Raw integrated generated tail fails')
        rows=[s for s in spans if s['section']=='ZF-NAMEN' and s['label']=='generated locality tail code' and section_offset<=s['offset']<section_offset+len(b)]
        check([(s['offset'],s['size']) for s in rows]==[(section_offset+at+4*i,4) for i in range(count)],'Generated tail span map')
        check(all(s['status']=='regenerated' and s.get('source_supplied_fields')==FIELDS and s['sha256']==sha(bytes.fromhex(rawrow)) for s,rawrow in zip(rows,predictions[SELECTED]['row_hex'])),'Generated tail source accounting')
        fields=[s for s in spans if s['section']=='ZF-NAMEN' and s['offset'] in (section_offset+64,section_offset+72)]
        check(len(fields)==2 and all(s['status']=='regenerated' and s['size']==4 and s.get('source_supplied_fields')==FIELDS for s in fields),'Generated tail count/size dependency accounting')
    return result


def storage_spans(spans):
    from verify_packed_locality_tail import storage_spans as v14_storage_spans
    projected=[]
    for original in spans:
        s=dict(original)
        if s['label']=='generated locality tail code':s['label']='structured locality tail code'
        if s['section']=='ZF-NAMEN' and s['label'] in ('locality derived tail row count','locality tail size'):s.pop('source_supplied_fields',None)
        projected.append(s)
    return v14_storage_spans(projected)


def verify(iso,directory,native_file,output,selection_path,freeze_path):
    check(not output.exists(),'Output exists');selection=json.loads(selection_path.read_text());freeze=json.loads(freeze_path.read_text());native=json.loads(native_file.read_text())
    check(sha(selection_path.read_bytes())==freeze['selection_sha256'],'Selection changed')
    for name,digest in freeze['hashes'].items():check(sha(Path(name).read_bytes())==digest,'Frozen input changed: '+name)
    inventory=(directory/'headers.json').read_bytes();check(sha(inventory)==selection['header_inventory_sha256'],'Header inventory changed')
    headers=json.loads(inventory)
    candidates=[r for r in headers if r['member'] not in ('ED722_VA01_1.xac','ED722_MO00_1.xac','ED722_DM0P_1.xac','ED722_EE00_1.xac','ED722_CZ11_1.xac','ED722_DM01_1.xac','ED722_FRDL_1.xac') and int.from_bytes(bytes.fromhex(r['header_hex'])[64:68],'big')>=4]
    reserved=min(candidates,key=lambda r:(r['section_size'],r['member']))
    check([r['member'] for r in selection['members']]==['ED722_MO00_1.xac','ED722_DM01_1.xac','ED722_VA01_1.xac','ED722_FRDL_1.xac',reserved['member']],'Header reservation ranking')
    disc=Disc(str(iso))
    try:
        check(disc.verifiedMD5Count==native['verified_manifest_files']==9 and disc.expectedMD5==selection['vendor_md5'],'Manifest admission')
        item=next(m for m in disc.members if m.name=='ED722.xah');s=next(s for s in disc.inspect(item).sections if s.name=='ZF-TOKEN');dictionary=disc.read(item.offset+s.offset,s.size)
        cohorts=[]
        for stage in ('regression','reserved'):
            report=json.loads((directory/stage/'report.json').read_text())
            check(report['stage']==stage and report['selected_rule']==SELECTED and report['selection_sha256']==freeze['selection_sha256'] and report['verified_manifest_files']==9,'Trial identity')
            check(all(freeze['hashes'].get(name)==digest for name,digest in report['implementation_files'].items()),'Trial code identity')
            check(report['dictionary_sha256']==sha(dictionary)==native['dictionary_section_sha256'] and dictionary==(directory/stage/'ZF-TOKEN.bin').read_bytes(),'Dictionary provenance')
            if stage=='reserved':check(report['freeze_sha256']==sha(freeze_path.read_bytes()),'Reserved freeze')
            requests=[r for r in selection['members'] if (r['role']=='reserved')==(stage=='reserved')]
            check([c['member'] for c in report['cases']]==[r['member'] for r in requests],'Trial cohort')
            cases=[]
            for request,case in zip(requests,report['cases']):
                item=next(m for m in disc.members if m.name==request['member']);s=next(s for s in disc.inspect(item).sections if s.name=='ZF-NAMEN')
                check((item.offset,item.size,s.offset,s.size)==(request['iso_offset'],request['member_size'],request['section_offset'],request['section_size']),'Selected source location')
                b=disc.read(item.offset+s.offset,s.size);check(b[:76].hex()==request['header_hex'] and b==(directory/stage/(item.name+'.zf.bin')).read_bytes() and case['section_iso_offset']==item.offset+s.offset,'Selected source bytes')
                matches=[m for m in native['members'] if m['member']==item.name];check(len(matches)==1,'Native source coverage')
                stats=audit_locality(b,dictionary,native=matches[0]);tail=audit_order(b,stats,native=matches[0])
                check(case['section_sha256']==sha(b) and case['records']==stats['records'] and case['records_sha256']==sha(encode(stats['decoded_records'])) and all(case[k]==v for k,v in tail.items()),'Trial tail/source differs')
                cases.append(dict(member=item.name,records=stats['records'],**tail))
            totals=dict(records=sum(c['records'] for c in cases),tail_rows=sum(c['tail_rows'] for c in cases),selected_rule_passed=all(c['selected_rule_passed'] for c in cases),
                        model_exact_cases={m:sum(c['predictions'][m]['bytes_match'] for c in cases) for m in MODELS},
                        model_matching_rows={m:sum(c['predictions'][m]['matching_rows'] for c in cases) for m in MODELS})
            check(all(report[k]==v for k,v in totals.items()),'Trial totals')
            cohorts.append(dict(stage=stage,cases=cases,**totals))
        output.write_bytes(encode(dict(verified_manifest_files=9,selection_sha256=freeze['selection_sha256'],cohorts=cohorts)))
        print('Independent raw/native text-only tail checks pass;',sum(c['tail_rows'] for c in cohorts),'rows;',all(c['selected_rule_passed'] for c in cohorts))
    finally:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=Path);p.add_argument('directory',type=Path);p.add_argument('native',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--selection',type=Path,default=Path(__file__).with_name('locality-tail-order-selection-v15.json'))
    p.add_argument('--freeze',type=Path,default=Path(__file__).with_name('locality-tail-order-freeze-v15.json'))
    a=p.parse_args();verify(a.iso,a.directory,a.native,a.output,a.selection,a.freeze)
