"""Independent raw/source locality key and candidate/control verification.

Imports neither the candidate/probe nor the inverse/Python text decoder. The
existing independent raw storage audit supplies records and native parity.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from verify_locality import audit_locality

MODES=('shared_v33','scoped','plus_identity','plus_delete','extra_identity','extra_space',
       'lowercase_identity','ascii_digits','collapse_spaces')


def check(ok,message):
    if not ok:raise ValueError(message)

def sha(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return (json.dumps(value,indent=2,sort_keys=True)+'\n').encode()


def independent_key(raw,mode='scoped'):
    check(mode in MODES,'Raw locality key mode')
    table={value:bytes([value]) for value in range(32,127)}
    table.update({39:b'',40:b'',41:b'',44:b'',46:b'',38:b' ',45:b' ',47:b' ',196:b'AE',197:b'[',214:b'OE',220:b'UE'})
    table.update({v:bytes([v+176]) for v in range(48,58)})
    if mode!='shared_v33':
        table.update({43:b' ',61:b'',91:b'',95:b''})
        table.update({v:bytes([v-32]) for v in range(97,123)})
    if mode=='plus_identity':table[43]=b'+'
    if mode=='plus_delete':table[43]=b''
    if mode in ('extra_identity','extra_space'):
        table.update({v:bytes([v]) if mode=='extra_identity' else b' ' for v in (61,91,95)})
    if mode=='lowercase_identity':table.update({v:bytes([v]) for v in range(97,123)})
    if mode=='ascii_digits':table.update({v:bytes([v]) for v in range(48,58)})
    output=b'';trace=[]
    for position,value in enumerate(raw):
        if len(output)>=8:break
        if value not in table:return dict(status='unknown_input_byte',position=position,byte=value),[]
        piece=table[value]
        if mode=='collapse_spaces' and piece==b' ' and output.endswith(b' '):piece=b''
        start=len(output);output+=piece
        trace.append((position,value,piece.hex(),start,min(len(output),8)))
    return dict(key_hex=output[:8].ljust(8,b'\0').hex()),trace


def audit_key_case(case,b,dictionary,native=None):
    stats=audit_locality(b,dictionary,native=native)
    check(case['section_sha256']==sha(b) and case['records']==stats['records'] and case['records_sha256']==sha(encode(stats['decoded_records'])),'Raw locality key case/source differs')
    check(case['anchor_count']==len(case['anchors'])==stats['anchors'],'Raw locality key anchor coverage')
    counts={mode:Counter() for mode in MODES};coverage=Counter();exact=True;base=int.from_bytes(b[28:32],'big')
    for index,(anchor,target) in enumerate(zip(case['anchors'],stats['anchor_targets'])):
        records=[r for r in stats['decoded_records'] if r['stream_offset']==target['stream_offset'] and r['prefix_length']==0]
        check(len(records)==1,'Raw locality key target ambiguity');record=records[0]
        raw=bytes.fromhex(record['text_bytes'])
        check((anchor['anchor_index'],anchor['record_index'],anchor['stream_offset'],anchor['key_hex'],anchor['name_hex'],anchor['display_latin1'],anchor['source_iso_offset'])==
              (index,record['index'],target['stream_offset'],target['key_hex'],record['text_bytes'],record['display_latin1'],case['section_iso_offset']+base+12*index),'Raw locality key anchor/source differs')
        check(set(anchor['predictions'])==set(anchor['traces'])==set(MODES),'Raw locality key candidate/control coverage')
        for mode in MODES:
            prediction,trace=independent_key(raw,mode)
            if 'key_hex' in prediction:prediction['status']='exact' if prediction['key_hex']==target['key_hex'] else 'key_mismatch'
            check(anchor['predictions'][mode]==prediction,'Raw locality key prediction differs: '+mode)
            saved=[(e['name_byte_index'],e['input_byte'],e['emitted_hex'],e['key_begin'],e['key_end']) for e in anchor['traces'][mode]]
            check(saved==trace,'Raw locality key contribution trace differs: '+mode)
            counts[mode][prediction['status']]+=1
            if mode=='scoped':
                exact=exact and prediction['status']=='exact'
                coverage.update(f'{e[1]:02x}' for e in trace)
    result=dict(mode_counts={mode:dict(count) for mode,count in counts.items()},informative_input_counts=dict(sorted(coverage.items())),candidate_passed=exact)
    check(all(case[k]==value for k,value in result.items()),'Raw locality key summary differs')
    return dict(member=case['member'],records=stats['records'],anchors=stats['anchors'],record_classes=stats['record_classes'],**result)


def audit_generated_keys(b,stats,section_offset,spans):
    """Verify generated source keys and explicit source anchor-inventory accounting."""
    at=int.from_bytes(b[28:32],'big')
    expected=[]
    for index,target in enumerate(stats['anchor_targets']):
        records=[r for r in stats['decoded_records'] if r['stream_offset']==target['stream_offset'] and r['prefix_length']==0]
        check(len(records)==1,'Raw generated locality key target')
        prediction,_=independent_key(bytes.fromhex(records[0]['text_bytes']))
        check(prediction.get('key_hex')==target['key_hex'],'Raw generated locality key mismatch')
        expected.append((section_offset+at+12*index,8))
    actual=[s for s in spans if s['section']=='ZF-NAMEN' and s['label']=='generated locality anchor key' and section_offset<=s['offset']<section_offset+len(b)]
    check([(s['offset'],s['size']) for s in actual]==expected,'Raw generated locality key spans differ')
    check(all(s['status']=='regenerated' and s.get('source_supplied_fields')==['anchor inventory and target record selection','decoded source text; scoped collation rules'] for s in actual),'Raw generated locality key accounting differs')


def storage_spans(spans):
    """Project independently checked generated-key spans onto v10 storage coverage."""
    result=[]
    for source in spans:
        row=dict(source)
        if row['section']=='ZF-NAMEN' and row['label']=='generated locality anchor key':
            row.update(label='ZF-NAMEN: preserved bytes',status='preserved')
            row.pop('source_supplied_fields',None)
        if result and row['status']=='preserved' and result[-1]['status']=='preserved' and row['section']=='ZF-NAMEN' and row['label']==result[-1]['label'] and row['offset']==result[-1]['offset']+result[-1]['size']:
            result[-1]['size']+=row['size']
        else:
            result.append(row)
    return result


def verify(iso,directory,native_file,output,selection_path,freeze_path):
    check(not output.exists(),'Output exists')
    selection=json.loads(selection_path.read_text());freeze=json.loads(freeze_path.read_text());native=json.loads(native_file.read_text())
    check(sha(selection_path.read_bytes())==freeze['selection_sha256'],'Selection changed')
    for name,digest in freeze['hashes'].items():check(sha(Path(name).read_bytes())==digest,'Frozen code/evidence changed: '+name)
    inventory=(directory/'headers.json').read_bytes();check(sha(inventory)==selection['header_inventory_sha256'],'Header inventory changed')
    headers=json.loads(inventory)
    candidates=[r for r in headers if r['member'] not in ('ED722_VA01_1.xac','ED722_MO00_1.xac','ED722_DM0P_1.xac') and r['anchors']>=16]
    reserved=min(candidates,key=lambda r:(r['section_size'],r['member']))
    check([r['member'] for r in selection['members']]==['ED722_VA01_1.xac','ED722_MO00_1.xac',reserved['member']],'Reservation ranking differs')
    disc=Disc(str(iso))
    try:
        check(disc.verifiedMD5Count==native['verified_manifest_files']==9 and disc.expectedMD5==selection['vendor_md5'],'Manifest admission')
        item=next(m for m in disc.members if m.name=='ED722.xah');section=next(s for s in disc.inspect(item).sections if s.name=='ZF-TOKEN')
        dictionary=disc.read(item.offset+section.offset,section.size);checked=[]
        for stage in ('regression','reserved'):
            report=json.loads((directory/stage/'report.json').read_text())
            check(report['stage']==stage and report['selection_sha256']==freeze['selection_sha256'] and report['verified_manifest_files']==9,'Trial identity')
            check(all(freeze['hashes'].get(name)==digest for name,digest in report['implementation_files'].items()),'Trial implementation identity')
            check(report['dictionary_sha256']==sha(dictionary)==native['dictionary_section_sha256'] and dictionary==(directory/stage/'ZF-TOKEN.bin').read_bytes(),'Dictionary provenance')
            if stage=='reserved':check(report['freeze_sha256']==sha(freeze_path.read_bytes()),'Reserved freeze')
            expected=[r for r in selection['members'] if (r['role']=='reserved')==(stage=='reserved')]
            check([c['member'] for c in report['cases']]==[r['member'] for r in expected],'Trial cohort')
            results=[]
            for request,case in zip(expected,report['cases']):
                item=next(m for m in disc.members if m.name==request['member']);s=next(s for s in disc.inspect(item).sections if s.name=='ZF-NAMEN')
                check((item.offset,item.size,s.offset,s.size)==(request['iso_offset'],request['member_size'],request['section_offset'],request['section_size']),'Selected location')
                b=disc.read(item.offset+s.offset,s.size)
                check(b[:76].hex()==request['header_hex'] and b==(directory/stage/(item.name+'.zf.bin')).read_bytes() and case['section_iso_offset']==item.offset+s.offset,'Selected source')
                matches=[r for r in native['members'] if r['member']==item.name];check(len(matches)==1,'Native locality member coverage')
                results.append(audit_key_case(case,b,dictionary,matches[0]))
            totals=dict(records=sum(c['records'] for c in results),anchors=sum(c['anchors'] for c in results),candidate_passed=all(c['candidate_passed'] for c in results),
                        mode_counts={mode:dict(sum((Counter(c['mode_counts'][mode]) for c in results),Counter())) for mode in MODES})
            check(all(report[k]==value for k,value in totals.items()),'Trial totals')
            checked.append(dict(stage=stage,cases=results,**totals))
        output.write_bytes(encode(dict(verified_manifest_files=9,selection_sha256=freeze['selection_sha256'],cohorts=checked)))
        print('Independent raw/native locality keys:',sum(c['anchors'] for c in checked),'anchors;',all(c['candidate_passed'] for c in checked))
    finally:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=Path);p.add_argument('directory',type=Path);p.add_argument('native',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--selection',type=Path,default=Path(__file__).with_name('locality-key-selection-v11.json'))
    p.add_argument('--freeze',type=Path,default=Path(__file__).with_name('locality-key-freeze-v11.json'))
    a=p.parse_args();verify(a.iso,a.directory,a.native,a.output,a.selection,a.freeze)
