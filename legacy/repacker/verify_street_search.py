"""Independent v27 raw source/key/ordering checks; no candidate import."""
import argparse
import hashlib
import json
from pathlib import Path
from verify_street_catalog import read_raw,safe
from street_trailing_vector_audit_v23 import vector_context
from verify_street_rows import header_inventory
from ntg1.core import Disc

MODES=('scoped','identity_comma','comma_space','collapse_spaces','truncate_input')
PLAN=Path('work/street-search-selection-v27.json')


def check(ok,message):
    if not ok:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()


def raw_fold(text,mode='scoped'):
    check(type(text) is bytes and len(text)>0,'Nonempty byte text required')
    check(mode in MODES,'Unknown search mode')
    invalid=next(((i,v) for i,v in enumerate(text) if v not in (32,44) and not 65<=v<=90),None)
    if invalid:raise ValueError('Unsupported text byte at '+str(invalid[0])+': '+str(invalid[1]))
    weights=[];events=[]
    for i in range(min(len(text),8) if mode=='truncate_input' else len(text)):
        v=text[i];begin=len(weights)
        emitted=[] if v==44 else [v]
        if v==44 and mode=='identity_comma':emitted=[44]
        if v==44 and mode=='comma_space':emitted=[32]
        if mode=='collapse_spaces' and emitted==[32] and weights and weights[-1]==32:emitted=[]
        weights.extend(emitted)
        events.append(dict(position=i,input_byte=v,emitted_hex=bytes(emitted).hex(),output_begin=begin,output_end=len(weights),key_informative=begin<8))
    check(len(weights)>0,'Empty folded text')
    return bytes(weights),events


def raw_key(text,mode='scoped'):
    weights,trace=raw_fold(text,mode)
    return (weights+bytes(8))[:8],trace


def raw_analyze(records,anchors):
    texts=[bytes.fromhex(r['text_bytes']) for r in records];rows=[];folded={}
    for i,text in enumerate(texts):
        try:weights,_=raw_fold(text)
        except ValueError as e:rows.append(dict(index=i,text_bytes=text.hex(),status='unsupported',reason=str(e)))
        else:rows.append(dict(index=i,text_bytes=text.hex(),status='admitted',weights_hex=weights.hex()));folded[i]=weights
    pairs=[]
    for left in range(len(texts)-1):
        right=left+1
        if left in folded and right in folded:pairs.append(dict(left=left,right=right,ordered=not folded[right]<folded[left],reverse_order_control=not folded[left]<folded[right]))
    checked=[];space=0;comma=0;letters=0
    for anchor in anchors:
        i=anchor['record_index'];check(type(i) is int and 0<=i<len(texts),'Anchor ordinal')
        check(type(anchor['key_hex']) is str and len(bytes.fromhex(anchor['key_hex']))==8,'Anchor key width')
        if i not in folded:checked.append(dict(record_index=i,key_hex=anchor['key_hex'],status='unsupported'));continue
        predictions={};trace=None
        for mode in MODES:
            k,events=raw_key(texts[i],mode);predictions[mode]=k.hex()
            if mode=='scoped':trace=events
        for event in trace:
            if event['output_begin']>=8:continue
            b=event['input_byte']
            if b==32:space+=1
            elif b==44:comma+=1
            else:letters+=1
        checked.append(dict(record_index=i,key_hex=anchor['key_hex'],status='admitted',predictions=predictions,matches=predictions['scoped']==anchor['key_hex'],trace=trace))
    admitted=[a for a in checked if a['status']=='admitted']
    informative=len(admitted)>=2 and len(pairs)>0 and space>0 and comma>0 and letters>0
    return dict(records=rows,anchors=checked,pairs=pairs,record_count=len(rows),admitted_records=len(folded),
        anchor_count=len(checked),admitted_anchors=len(admitted),exact_keys=len([a for a in admitted if a['matches']]),
        ordered_pairs=len([p for p in pairs if p['ordered']]),pair_count=len(pairs),
        informative_key_bytes=dict(space=space,comma=comma,letters=letters),informative_gate=informative,
        candidate_storage_passed=not any(not a['matches'] for a in admitted),candidate_order_consistent=not any(not p['ordered'] for p in pairs),
        control_key_mismatches={m:len([a for a in admitted if a['predictions'][m]!=a['key_hex']]) for m in MODES if m!='scoped'},
        reverse_order_mismatches=len([p for p in pairs if not p['reverse_order_control']]),vendor_comparator_proven=False,export_allowed=False)


def raw_rename(value,index,text):
    check(type(index) is int and 0<=index<len(value['records']),'Rename ordinal')
    ids=[a['record_index'] for a in value['anchors']];check(index not in ids,'Anchor rename unsupported')
    check(type(text) is bytes and bool(text),'Rename text bytes')
    before=sorted(i for i in ids if i<index);after=sorted(i for i in ids if i>index)
    left=before[-1] if before else None;right=after[0] if after else None
    relevant=[]
    for n in [index-1,index+1,left,right]:
        if n is not None and 0<=n<len(value['records']) and n not in relevant:relevant.append(n)
    relevant.sort();old=raw_fold(bytes.fromhex(value['records'][index]['text_bytes']))[0];new=raw_fold(text)[0]
    for n in relevant:
        weight=raw_fold(bytes.fromhex(value['records'][n]['text_bytes']))[0]
        check(weight<=old if n<index else old<=weight,'Original candidate search bounds')
        check(weight<=new if n<index else new<=weight,'Edited candidate search bounds')
    keys=[]
    for a in value['anchors']:
        if a['record_index'] in (left,right):
            key=raw_key(bytes.fromhex(value['records'][a['record_index']]['text_bytes']))[0].hex()
            check(key==a['key_hex'],'Unsupported bracketing anchor key')
            keys.append(dict(record_index=a['record_index'],key_hex=key))
    return dict(index=index,original_weights_hex=old.hex(),edited_weights_hex=new.hex(),bracketing_keys=keys,
        relevant_indices=relevant,candidate_bounds_passed=True,vendor_search_proven=False,export_allowed=False)


def aggregate(cases):
    r=dict(admitted_anchors=sum(c['admitted_anchors'] for c in cases),exact_keys=sum(c['exact_keys'] for c in cases),
        pair_count=sum(c['pair_count'] for c in cases),ordered_pairs=sum(c['ordered_pairs'] for c in cases),
        informative_key_bytes={k:sum(c['informative_key_bytes'][k] for c in cases) for k in ('space','comma','letters')})
    r['informative_gate']=r['admitted_anchors']>=2 and r['pair_count']>0 and all(r['informative_key_bytes'].values())
    r['candidate_storage_passed']=all(c['candidate_storage_passed'] for c in cases)
    r['candidate_order_consistent']=all(c['candidate_order_consistent'] for c in cases)
    r['admitted']=r['informative_gate'] and r['candidate_storage_passed'] and r['candidate_order_consistent']
    return r


def compare_analysis(records,anchors,claimed,native):
    result=raw_analyze(records,anchors)
    check(result==claimed==native,'Raw/producer/native search analysis')
    return result


def verify(iso,headers_path,report_path,native_path,output):
    check(not output.exists(),'Verifier output exists')
    plan=json.loads(PLAN.read_bytes());headers=json.loads(headers_path.read_bytes());report=json.loads(report_path.read_bytes());native=json.loads(native_path.read_bytes())
    check(report['stage'] in ('discovery','reserved'),'Raw stage')
    check(report['selection_sha256']==headers['selection_sha256']==sha(PLAN.read_bytes()),'Raw selection binding')
    check(report['headers_sha256']==native['headers_sha256']==sha(headers_path.read_bytes()) and native['report_sha256']==sha(report_path.read_bytes()),'Raw native binding')
    for p,h in report['implementation_files'].items():check(sha(Path(p).read_bytes())==h,'Raw implementation changed: '+p)
    if report['stage']=='reserved':
        frozen=json.loads(Path('work/street-search-freeze-v27.json').read_bytes());check(frozen['discovery_admitted'],'Raw discovery gate')
        for p,h in frozen['hashes'].items():check(sha(Path(p).read_bytes())==h,'Raw frozen input changed: '+p)
    requests=headers['discovery'] if report['stage']=='discovery' else [headers['reserved']]
    check([c['member'] for c in report['cases']]==[c['member'] for c in native['cases']]==[r['member'] for r in requests],'Raw source coverage')
    check(report['export_allowed'] is False and report['export_refusal'].startswith('Street member export refused:'),'Raw export gate')
    disc=Disc(str(iso));results=[];edit=None
    try:
        check(disc.verifiedMD5Count==report['verified_manifest_files']==native['verified_manifest_files']==9 and disc.expectedMD5==headers['vendor_md5']==report['vendor_md5'],'Raw manifest')
        if report['stage']=='discovery':
            inventory_path=Path(plan['header_inventory']['path']);inventory=json.loads(inventory_path.read_bytes())
            check(sha(inventory_path.read_bytes())==plan['header_inventory']['sha256']==headers['header_inventory_sha256'],'Raw inventory binding')
            check(header_inventory(disc)==inventory['eligible_headers'],'Raw header inventory')
            pool=[h for h in inventory['eligible_headers'] if h['member'].startswith('ED722_FR') and h['member'] not in plan['excluded_reservation_members'] and 64<=h['names']<=500 and int.from_bytes(bytes.fromhex(h['header_hex'])[24:28],'big')>=4]
            check(dict(min(pool,key=lambda h:(-h['names'],h['street_size'],h['member'])),role='reserved')==headers['reserved'] and len(pool)==headers['reservation_candidates'],'Raw reserve ranking')
        for request,c,n in zip(requests,report['cases'],native['cases']):
            item=next(m for m in disc.members if m.name==request['member']);check((item.offset,item.size)==(request['iso_offset'],request['member_size']),'Raw source location')
            sections=disc.inspect(item).sections;s=next(z for z in sections if z.name=='ZE-NAMEN' and z.offset==request['street_offset'])
            b=disc.read(item.offset+s.offset,s.size)
            check(s.size==request['street_size'] and b[:100].hex()==request['header_hex'] and sha(b)==c['source_sha256']==n['source_sha256'] and b==safe(report_path.parent,c['source_file']).read_bytes(),'Raw source bytes/header')
            vectors=[vector_context(disc.read(item.offset+z.offset+20,z.size-20),z.offset) for z in sections if z.name=='VEKTORBLOCK']
            value=read_raw(b,vectors)['input'];check(value==c['input'],'Raw full source input')
            check([r['text_bytes'] for r in value['records']]==n['texts'] and value['anchors']==n['anchors'],'Raw/native decoded text and anchor targets')
            a=compare_analysis(value['records'],value['anchors'],c['analysis'],n['analysis'])
            results.append(dict(member=item.name,source_sha256=sha(b),analysis=a))
            if report['stage']=='discovery' and item.name=='ED722_VA01_1.xac':
                edit=raw_rename(value,1,bytes.fromhex(value['records'][1]['text_bytes'])+b' EXTENSION')
        totals=aggregate([r['analysis'] for r in results]);check(totals==report['aggregate'] and edit==report['edit'],'Raw aggregate/edit constraints')
        output.write_bytes(encode(dict(stage=report['stage'],verified_manifest_files=9,native_raw_agreement=True,report_sha256=sha(report_path.read_bytes()),native_sha256=sha(native_path.read_bytes()),cases=results,aggregate=totals,edit=edit,export_allowed=False)))
        print(report['stage'],'independent raw/native:',totals)
    finally:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('iso','headers','report','native','output'):p.add_argument(name,type=Path)
    a=p.parse_args();verify(a.iso,a.headers,a.report,a.native,a.output)
