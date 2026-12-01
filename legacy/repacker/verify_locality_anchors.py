"""Independent raw positional anchor generation, controls and span verification."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from verify_locality import audit_locality
from verify_locality_keys import check,sha,encode

MODELS=('stride8','stride15','stride16','stride17','stride32','phase1','phase15','floor16','terminal16','all_resets',
        'stream_words','section_bytes','payload_bytes','reverse16')
SELECTED='stride16'
FIELDS=['source text-record order and compression choices; eight-byte keys remain preserved']


def raw_generate(records,stream_bytes,model=SELECTED,stream_base=0):
    check(model in MODELS,'Undeclared anchor model')
    check([r['index'] for r in records]==list(range(len(records))),'Noncanonical anchor record order')
    if not records:check(stream_bytes==0,'Empty anchor stream extent')
    starts=[r['stream_offset'] for r in records]
    check(not starts or starts[0]==0,'Raw anchor stream origin')
    sizes=[(starts[i+1] if i+1<len(starts) else stream_bytes)-p for i,p in enumerate(starts)]
    check(all(size>=0 for size in sizes),'Raw anchor record extents')
    n=len(records)
    if model in ('stride8','stride15','stride16','stride17','stride32'):indices=[i for i in range(n) if i%int(model[6:])==0]
    elif model=='phase1':indices=[i for i in range(n) if i%16==1]
    elif model=='phase15':indices=[i for i in range(n) if i%16==15]
    elif model=='floor16':indices=[i*16 for i in range(n//16)]
    elif model=='terminal16':indices=list(range(0,n+1,16)) if n else []
    elif model=='all_resets':indices=[i for i,r in enumerate(records) if r['prefix_length']==0 and sizes[i]>0]
    else:indices=[i for i in range(n) if i%16==0]
    if model=='reverse16':indices=indices[::-1]
    check(all(i<n for i in indices),'Anchor ordinal outside record table')
    resets=[records[i]['prefix_length']==0 and sizes[i]>0 for i in indices]
    check(model!=SELECTED or all(resets),'Generated anchor misses prefix-reset record bytes')
    # Summed independent raw decoder record widths, not source anchor addresses.
    accumulated=[];cursor=0
    for size in sizes:accumulated.append(cursor);cursor+=size
    pointers=[accumulated[i] for i in indices]
    if model=='stream_words':
        check(all(p%2==0 for p in pointers),'Unsupported odd stream word address')
        pointers=[p//2 for p in pointers]
    if model=='section_bytes':pointers=[stream_base+p for p in pointers]
    if model=='payload_bytes':pointers=[stream_base-20+p for p in pointers]
    check(all(0<=p<=0xffffffff for p in pointers),'Anchor pointer range')
    raw=b''.join(p.to_bytes(4,'big') for p in pointers)
    return dict(record_indices=indices,stream_offsets=pointers,prefix_resets=resets,generated_count=len(indices),generated_size=12*len(indices),pointer_hex=raw.hex(),pointer_sha256=sha(raw),stream_bytes=cursor)


def audit_anchors(b,stats,section_offset=0,spans=None,native=None):
    check(len(b)>=76,'Anchor header')
    count,at,size=[int.from_bytes(b[p:p+4],'big') for p in (24,28,32)];stream_base=int.from_bytes(b[52:56],'big')
    check(count==stats['anchors'] and size==12*count and at>=76 and at%4==0 and at+size<=len(b),'Anchor extent/count')
    actual=b''.join(b[p+8:p+12] for p in range(at,at+size,12));source=[int.from_bytes(actual[p:p+4],'big') for p in range(0,len(actual),4)]
    predictions={}
    for model in MODELS:
        try:
            generated=raw_generate(stats['decoded_records'],stats['stream_bytes'],model,stream_base)
            predictions[model]=dict(status='supported',**generated,count_match=generated['generated_count']==count,
                                    pointers_match=bytes.fromhex(generated['pointer_hex'])==actual,resets_match=all(generated['prefix_resets']),
                                    matching_pointers=sum(a==b for a,b in zip(generated['stream_offsets'],source)))
        except ValueError as e:predictions[model]=dict(status='unsupported',reason=str(e),count_match=False,pointers_match=False,resets_match=False,matching_pointers=0)
    selected=predictions[SELECTED]
    result=dict(anchors=count,anchor_offset=at,anchor_size=size,pointer_sha256=sha(actual),predictions=predictions,
                selected_rule_passed=selected['status']=='supported' and selected['count_match'] and selected['pointers_match'],
                exact_multiple16=stats['records']>0 and stats['records']%16==0,nonempty=count>0)
    if native is not None:
        expected={k:v for k,v in selected.items() if k not in ('count_match','pointers_match','resets_match','matching_pointers')}
        expected['source_match']=result['selected_rule_passed']
        check(native['anchor_generation']==expected,'Native generated anchors differ')
    if spans is not None:
        check(result['selected_rule_passed'],'Raw integrated anchor generation fails')
        pointers=[s for s in spans if s['section']=='ZF-NAMEN' and s['label']=='generated locality anchor stream byte offset' and section_offset<=s['offset']<section_offset+len(b)]
        check([(s['offset'],s['size']) for s in pointers]==[(section_offset+at+12*i+8,4) for i in range(count)],'Generated anchor span map')
        check(all(s['status']=='regenerated' and s.get('source_supplied_fields')==FIELDS and s['sha256']==sha(value.to_bytes(4,'big')) for s,value in zip(pointers,selected['stream_offsets'])),'Generated anchor source accounting')
        fields=[s for s in spans if s['section']=='ZF-NAMEN' and s['offset'] in (section_offset+24,section_offset+32)]
        check(len(fields)==2 and all(s['size']==4 and s['status']=='regenerated' and s.get('source_supplied_fields')==FIELDS for s in fields),'Generated anchor count/size accounting')
        for i in range(count):
            start=section_offset+at+12*i
            check(sum(max(0,min(start+8,s['offset']+s['size'])-max(start,s['offset'])) for s in spans if s['section']=='ZF-NAMEN' and s['status']=='preserved')==8,'Anchor key preservation')
    return result


def storage_spans(spans):
    from verify_locality_tail_order import storage_spans as prior_storage_spans
    result=[]
    for original in spans:
        s=dict(original)
        if s['section']=='ZF-NAMEN':
            if s['label']=='generated locality anchor stream byte offset':s['label']='locality anchor stream byte offset';s.pop('source_supplied_fields',None)
            if s['label'] in ('locality derived anchor count','locality anchors size'):s.pop('source_supplied_fields',None)
        result.append(s)
    return prior_storage_spans(result)


def verify(iso,directory,native_file,output,selection_path,freeze_path):
    check(not output.exists(),'Output exists');selection=json.loads(selection_path.read_text());freeze=json.loads(freeze_path.read_text());native=json.loads(native_file.read_text())
    check(sha(selection_path.read_bytes())==freeze['selection_sha256'],'Selection changed')
    for name,digest in freeze['hashes'].items():check(sha(Path(name).read_bytes())==digest,'Frozen input changed: '+name)
    inventory=(directory/'headers.json').read_bytes();check(sha(inventory)==selection['header_inventory_sha256'],'Header inventory changed')
    headers=json.loads(inventory)
    candidates=[r for r in headers if r['member'] not in ('ED722_VA01_1.xac','ED722_MO00_1.xac','ED722_DM0P_1.xac','ED722_EE00_1.xac','ED722_CZ11_1.xac','ED722_DM01_1.xac','ED722_FRDL_1.xac','ED722_AU1R_1.xac') and int.from_bytes(bytes.fromhex(r['header_hex'])[24:28],'big')>=4]
    reserved=min(candidates,key=lambda r:(r['section_size'],r['member']))
    check([r['member'] for r in selection['members']]==['ED722_VA01_1.xac','ED722_MO00_1.xac','ED722_DM0P_1.xac','ED722_DM01_1.xac','ED722_FRDL_1.xac','ED722_AU1R_1.xac',reserved['member']],'Header reservation ranking')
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
                stats=audit_locality(b,dictionary,native=matches[0]);anchors=audit_anchors(b,stats,native=matches[0])
                check(case['section_sha256']==sha(b) and case['records']==stats['records'] and case['records_sha256']==sha(encode(stats['decoded_records'])) and all(case[k]==v for k,v in anchors.items()),'Trial anchors/source differs')
                cases.append(dict(member=item.name,records=stats['records'],**anchors))
            totals=dict(records=sum(c['records'] for c in cases),anchors=sum(c['anchors'] for c in cases),selected_rule_passed=all(c['selected_rule_passed'] for c in cases),
                        model_exact_cases={m:sum(c['predictions'][m]['pointers_match'] and c['predictions'][m]['count_match'] and c['predictions'][m]['resets_match'] for c in cases) for m in MODELS},
                        model_matching_pointers={m:sum(c['predictions'][m]['matching_pointers'] for c in cases) for m in MODELS})
            check(all(report[k]==v for k,v in totals.items()),'Trial totals')
            cohorts.append(dict(stage=stage,cases=cases,**totals))
        output.write_bytes(encode(dict(verified_manifest_files=9,selection_sha256=freeze['selection_sha256'],cohorts=cohorts)))
        print('Independent raw/native anchor generation checks pass;',sum(c['anchors'] for c in cohorts),'anchors;',all(c['selected_rule_passed'] for c in cohorts))
    finally:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=Path);p.add_argument('directory',type=Path);p.add_argument('native',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--selection',type=Path,default=Path(__file__).with_name('locality-anchor-selection-v16.json'))
    p.add_argument('--freeze',type=Path,default=Path(__file__).with_name('locality-anchor-freeze-v16.json'))
    a=p.parse_args();verify(a.iso,a.directory,a.native,a.output,a.selection,a.freeze)
