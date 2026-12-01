"""Independent raw v24 source/header/model checks; no producer or name decoder."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from verify_street_sections_v23 import read_raw
from street_trailing_vector_audit_v23 import vector_context


def check(ok,message):
    if not ok:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()


def raw_models(inputs):
    records=inputs['records'];b=bytes.fromhex(inputs['dictionary_bytes'])
    feats={'present-tags':[r['tag'] for r in records if r['tag'] is not None],
           'present-trailers-u16':[int(r['trailer']) for r in records if r['trailer'] is not None],
           'area-flags':[(r['area']*256)+32*int(r['b5'])+64*int(r['tag'] is not None)+128*int(r['trailer'] is not None) for r in records],
           'dictionary-first-word-nonzero':[int.from_bytes(b[i:i+2],'big') for i in range(0,len(b),10) if b[i:i+2]!=b'\0\0']}
    pairs=[(r['area'],int(r['trailer'])) for r in records if r['trailer'] is not None]
    feats['area-trailer-u8']=[a*256+t for a,t in pairs] if all(0<=t<256 for a,t in pairs) else None
    actual=inputs['trailing_rows'];result=[]
    for f in ['present-tags','present-trailers-u16','area-trailer-u8','area-flags','dictionary-first-word-nonzero']:
        values=feats[f]
        if values is not None and any(not 0<=v<=65535 for v in values):values=None
        for o in ['first-occurrence','ascending']:
            p=None
            if values is not None:
                p=[]
                for v in values:
                    if v not in p:p.append(v)
                if o=='ascending':p=sorted(p)
            result.append(dict(feature=f,order=o,prediction=p,matches=p==actual,membership_matches=p is not None and sorted(set(p))==sorted(set(actual)),available=p is not None))
    return result


def compare(inputs, claimed, native):
    ours=raw_models(inputs)
    check(ours==claimed==native,'Raw/producer/native model disagreement')
    return ours


def header_inventory(disc):
    result=[]
    for item in sorted((m for m in disc.members if m.name.endswith('_1.xac')),key=lambda m:m.name):
        tables=[s for s in disc.inspect(item).sections if s.name=='ZE-NAMEN']
        if len(tables)!=1:continue
        s=tables[0]
        if s.versionWord!=2 or s.size<100:continue
        h=disc.read(item.offset+s.offset,100);words={at:int.from_bytes(h[at:at+4],'big') for at in (36,80,84,88,92,96)}
        count=words[88];extent=2*count+(-2*count%4)
        if not (1<=words[36]<=500 and 1<=count<=256 and words[92]==words[80]+words[84] and words[96]==extent and words[92]+extent==s.size):continue
        result.append(dict(member=item.name,iso_offset=item.offset,member_size=item.size,street_offset=s.offset,street_size=s.size,names=words[36],rows=count,header_hex=h.hex(),header_sha256=sha(h)))
    return result


def verify(iso,headers_path,report_path,native_path,output):
    check(not output.exists(),'Raw verification output exists')
    plan_path=Path('work/street-row-selection-v24.json');plan=json.loads(plan_path.read_bytes());headers=json.loads(headers_path.read_bytes())
    report=json.loads(report_path.read_bytes());native=json.loads(native_path.read_bytes())
    check(report['stage'] in ('discovery','reserved'),'Raw stage')
    check(headers['selection_sha256']==report['selection_sha256']==sha(plan_path.read_bytes()),'Raw selection binding')
    check(headers['selector_sha256']==sha(Path('work/street_row_select.py').read_bytes()),'Raw selector binding')
    check(report['headers_sha256']==native['headers_sha256']==sha(headers_path.read_bytes()) and native['report_sha256']==sha(report_path.read_bytes()),'Raw native binding')
    for p,h in report['implementation_files'].items():check(sha(Path(p).read_bytes())==h,'Implementation changed: '+p)
    if report['stage']=='reserved':
        freeze=json.loads(Path('work/street-row-freeze-v24.json').read_bytes())
        for p,h in freeze['hashes'].items():check(sha(Path(p).read_bytes())==h,'Freeze changed: '+p)
    disc=Disc(str(iso))
    try:
        check(disc.verifiedMD5Count==report['verified_manifest_files']==native['verified_manifest_files']==9 and disc.expectedMD5==report['vendor_md5']==headers['vendor_md5'],'Raw manifest binding')
        if report['stage']=='discovery':
            inventory=header_inventory(disc);check(inventory==headers['eligible_headers'],'Raw header inventory differs')
            pool=[r for r in inventory if r['member'] not in plan['discovery_members'] and r['rows'] not in (16,31)]
            expected=sorted(pool,key=lambda r:(r['names'],r['street_size'],r['member']))[0]
            check(dict(expected,role='reserved')==headers['reserved'],'Raw reservation ranking')
        requests=headers['discovery'] if report['stage']=='discovery' else [headers['reserved']]
        check(len(requests)==len(report['cases'])==len(native['cases']),'Raw case coverage')
        cases=[]
        for r,c,swift in zip(requests,report['cases'],native['cases']):
            item=next(m for m in disc.members if m.name==r['member']);check((item.offset,item.size)==(r['iso_offset'],r['member_size']),'Raw source location')
            sections=disc.inspect(item).sections;s=next(s for s in sections if s.name=='ZE-NAMEN' and s.offset==r['street_offset'])
            b=disc.read(item.offset+s.offset,s.size);check(s.size==r['street_size'] and b[:100].hex()==r['header_hex'],'Raw source header')
            check(c['member']==swift['member']==item.name and sha(b)==c['source_sha256']==swift['source_sha256'],'Raw source digest binding')
            filename=c['section_file'];check(type(filename) is str and Path(filename).name==filename,'Raw section basename')
            check((report_path.parent/filename).resolve().parent==report_path.parent.resolve(),'Raw path escape')
            check(b==(report_path.parent/filename).read_bytes(),'Raw saved source bytes')
            vectors=[vector_context(disc.read(item.offset+z.offset+20,z.size-20),z.offset) for z in sections if z.name=='VEKTORBLOCK']
            inputs=read_raw(b,vectors)['input'];check(inputs==c['input'],'Raw full logical inputs')
            check(swift['trailing_rows']==inputs['trailing_rows'] and swift['areas']==[r['area'] for r in inputs['records']],'Raw/native rows and area values')
            scores=compare(inputs,c['models'],swift['models']);areas=sorted(set(r['area'] for r in inputs['records']))
            cases.append(dict(member=item.name,source_sha256=sha(b),names=len(inputs['records']),rows=len(inputs['trailing_rows']),trailing_rows=inputs['trailing_rows'],models=scores,
                              distinct_areas=areas,max_area=max(areas),area_range_within_rows=max(areas)<len(inputs['trailing_rows']),row_count_equals_max_area_plus_one=len(inputs['trailing_rows'])==max(areas)+1))
        survivors=[dict(feature=m['feature'],order=m['order']) for m in cases[0]['models'] if all(next(x for x in c['models'] if (x['feature'],x['order'])==(m['feature'],m['order']))['matches'] for c in cases)]
        result=dict(stage=report['stage'],verified_manifest_files=9,headers_sha256=sha(headers_path.read_bytes()),report_sha256=sha(report_path.read_bytes()),native_sha256=sha(native_path.read_bytes()),native_raw_agreement=True,cases=cases,surviving_models=survivors,
                    export_allowed=False,scope='Fixed row generation models; area ranges are descriptive measurements, not a selected semantic rule')
        output.write_bytes(encode(result));print(report['stage'],'independent raw/native agrees;',len(cases),'tables; survivors:',survivors)
    finally:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=Path);p.add_argument('headers',type=Path);p.add_argument('report',type=Path);p.add_argument('native',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();verify(a.iso,a.headers,a.report,a.native,a.output)
