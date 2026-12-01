"""Independent raw tail/code relationship, model and span verification."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from verify_locality import audit_locality
from verify_locality_keys import check,sha,encode

MODELS=('packed','reverse_sign','zero_tag','swap_N_P','swap_plus_minus','little_endian_number',
        'first_number_plus_one','second_number_plus_one')
SELECTED='packed'
FIELDS=['canonical code target selected from source text','tail row order; external/code-class meanings remain unassigned']


def raw_codes(records):
    result=[]
    for r in records:
        b=bytes.fromhex(r['text_bytes'])
        if r['record_class']!=4 or len(b)!=10 or b[0] not in (43,45) or b[1] not in b'0123456789ABCDEF' or b[4] not in (43,45,78,80):continue
        if any(not 48<=b[i]<=57 for i in (2,3,5,6,7,8,9)):continue
        first=10*(b[2]-48)+b[3]-48
        second=sum((b[i]-48)*10**(9-i) for i in range(5,10))
        if second>65535:continue
        tag=b'0123456789ABCDEF'.index(b[1]);separator={78:2,80:1,43:3,45:4}[b[4]]
        encoded=bytes([first,16*tag+(8 if b[0]==43 else 0)+separator,second//256,second%256])
        result.append(dict(record_index=r['index'],record_class=4,text_bytes=r['text_bytes'],stream_offset=r['stream_offset'],
                           positive=b[0]==43,tag=tag,first=first,separator=b[4],second=second,encoded_hex=encoded.hex()))
    return result


def raw_matches(raw,codes):
    matches={m:[] for m in MODELS}
    for c in codes:
        f,t,p=c['first'],c['tag'],c['second'];positive=c['positive'];s={78:2,80:1,43:3,45:4}[c['separator']]
        for m in MODELS:
            ff=f+(m=='first_number_plus_one');pp=p+(m=='second_number_plus_one')
            if pp>65535:continue
            ss=3-s if m=='swap_N_P' and s in (1,2) else 7-s if m=='swap_plus_minus' and s in (3,4) else s
            flag=8 if (not positive if m=='reverse_sign' else positive) else 0
            value=bytes([ff,(0 if m=='zero_tag' else t*16)+flag+ss])+pp.to_bytes(2,'little' if m=='little_endian_number' else 'big')
            if value==raw:matches[m].append(c['record_index'])
    return matches


def audit_tail(b,stats,section_offset=0,spans=None,native=None):
    check(len(b)>=76,'Raw tail header')
    count,at,size=[int.from_bytes(b[p:p+4],'big') for p in (64,68,72)]
    check(count==stats['tail_rows'] and size==4*count and at>=76 and at%4==0 and at+size==len(b),'Raw tail region')
    codes=raw_codes(stats['decoded_records']);rows=[]
    for i in range(count):
        raw=b[at+4*i:at+4*i+4]
        rows.append(dict(row_index=i,section_offset=at+4*i,raw_hex=raw.hex(),matches=raw_matches(raw,codes)))
    result=dict(tail_rows=count,tail_offset=at,tail_size=size,rows=rows,coded_records=codes,
                selected_rule_passed=all(len(r['matches'][SELECTED])==1 for r in rows),nonempty=count>0,
                model_covered_rows={m:sum(bool(r['matches'][m]) for r in rows) for m in MODELS},
                model_unique_rows={m:sum(len(r['matches'][m])==1 for r in rows) for m in MODELS},
                unused_code_record_indices=[c['record_index'] for c in codes if not any(c['record_index'] in r['matches'][SELECTED] for r in rows)])
    if native is not None:
        expected=[dict(row_index=r['row_index'],section_offset=r['section_offset'],raw_hex=r['raw_hex'],matching_record_indices=r['matches'][SELECTED],inverse_match=len(r['matches'][SELECTED])==1) for r in rows]
        check(native['tail_records']==expected and native['tail_rule_passed']==result['selected_rule_passed'],'Native packed tail inverse differs')
    if spans is not None:
        check(result['selected_rule_passed'],'Raw integrated tail has ambiguous/unknown target')
        actual=[s for s in spans if s['section']=='ZF-NAMEN' and s['label']=='structured locality tail code' and section_offset<=s['offset']<section_offset+len(b)]
        check([(s['offset'],s['size']) for s in actual]==[(section_offset+r['section_offset'],4) for r in rows],'Raw tail span coverage')
        check(all(s['status']=='regenerated' and s.get('source_supplied_fields')==FIELDS and s['sha256']==sha(bytes.fromhex(r['raw_hex'])) for s,r in zip(actual,rows)),'Raw tail retained-field accounting')
    return result


def storage_spans(spans):
    result=[]
    for original in spans:
        row=dict(original)
        if row['section']=='ZF-NAMEN' and row['label']=='structured locality tail code':
            row.update(label='ZF-NAMEN: preserved bytes',status='preserved');row.pop('source_supplied_fields',None)
        if result and row['section']=='ZF-NAMEN' and row['status']=='preserved' and result[-1]['status']=='preserved' and row['label']==result[-1]['label'] and row['offset']==result[-1]['offset']+result[-1]['size']:
            result[-1]['size']+=row['size']
        else:result.append(row)
    return result


def verify(iso,directory,native_file,output,selection_path,freeze_path):
    check(not output.exists(),'Output exists');selection=json.loads(selection_path.read_text());freeze=json.loads(freeze_path.read_text());native=json.loads(native_file.read_text())
    check(sha(selection_path.read_bytes())==freeze['selection_sha256'],'Selection changed')
    for name,digest in freeze['hashes'].items():check(sha(Path(name).read_bytes())==digest,'Frozen input changed: '+name)
    inventory=(directory/'headers.json').read_bytes();check(sha(inventory)==selection['header_inventory_sha256'],'Header inventory changed')
    headers=json.loads(inventory)
    candidates=[r for r in headers if r['member'] not in ('ED722_VA01_1.xac','ED722_MO00_1.xac','ED722_DM0P_1.xac','ED722_EE00_1.xac','ED722_CZ11_1.xac','ED722_DM01_1.xac') and int.from_bytes(bytes.fromhex(r['header_hex'])[64:68],'big')>=4]
    reserved=min(candidates,key=lambda r:(r['section_size'],r['member']))
    check([r['member'] for r in selection['members']]==['ED722_MO00_1.xac','ED722_DM01_1.xac','ED722_VA01_1.xac',reserved['member']],'Header reservation ranking')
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
                stats=audit_locality(b,dictionary,native=matches[0]);tail=audit_tail(b,stats,native=matches[0])
                check(case['section_sha256']==sha(b) and case['records']==stats['records'] and case['records_sha256']==sha(encode(stats['decoded_records'])) and all(case[k]==v for k,v in tail.items()),'Trial tail/source differs')
                cases.append(dict(member=item.name,records=stats['records'],**tail))
            totals=dict(records=sum(c['records'] for c in cases),tail_rows=sum(c['tail_rows'] for c in cases),selected_rule_passed=all(c['selected_rule_passed'] for c in cases),
                        model_covered_rows={model:sum(c['model_covered_rows'][model] for c in cases) for model in MODELS},
                        model_unique_rows={model:sum(c['model_unique_rows'][model] for c in cases) for model in MODELS})
            check(all(report[k]==v for k,v in totals.items()),'Trial totals')
            cohorts.append(dict(stage=stage,cases=cases,**totals))
        output.write_bytes(encode(dict(verified_manifest_files=9,selection_sha256=freeze['selection_sha256'],cohorts=cohorts)))
        print('Independent raw/native tail checks pass;',sum(c['tail_rows'] for c in cohorts),'rows;',all(c['selected_rule_passed'] for c in cohorts))
    finally:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=Path);p.add_argument('directory',type=Path);p.add_argument('native',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--selection',type=Path,default=Path(__file__).with_name('packed-locality-tail-selection-v14.json'))
    p.add_argument('--freeze',type=Path,default=Path(__file__).with_name('packed-locality-tail-freeze-v14.json'))
    a=p.parse_args();verify(a.iso,a.directory,a.native,a.output,a.selection,a.freeze)
