"""Independent v25 raw catalog and generated section verification."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from verify_street_sections_v23 import read_raw,audit_generated,validate_contract
from street_trailing_vector_audit_v23 import vector_context
from verify_street_rows import header_inventory


def check(ok,message):
    if not ok:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def encode(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()


def raw_lower(inputs):
    check(type(inputs) is dict and set(inputs)=={'records','anchors','dictionary_bytes','reserved_word','groups','vectors','stream_record_word'},'Raw catalog public schema')
    check(type(inputs['records']) is list,'Raw class records')
    codes=[]
    for r in inputs['records']:
        check(type(r) is dict and set(r)=={'text_bytes','class_code','b5','tag','trailer','trailer_width'} and type(r['class_code']) is int and 0<=r['class_code']<=65535,'Raw class record contract')
        codes.append(r['class_code'])
    rows=[]
    for code in codes:
        if code not in rows:rows.append(code)
    check(len(rows)<=256,'Raw class catalog capacity')
    indices=[rows.index(c) for c in codes]
    lowered=dict(inputs,trailing_rows=rows,records=[dict({k:v for k,v in r.items() if k!='class_code'},area=i) for r,i in zip(inputs['records'],indices)])
    validate_contract(lowered)
    return lowered


def raw_source_facts(legacy):
    rows=legacy['trailing_rows'];indices=[r['area'] for r in legacy['records']]
    check(len(set(rows))==len(rows) and all(0<=i<len(rows) for i in indices),'Raw source catalog uniqueness/indices')
    codes=[rows[i] for i in indices];first=[]
    for c in codes:
        if c not in first:first.append(c)
    check(first==rows and [first.index(c) for c in codes]==indices,'Raw source first-use catalog/dense indices')
    controls=[]
    for label in ('one-based ordinal','byte address','one-based word address'):
        address=[i-1 if label!='byte address' else i//2 if i%2==0 else -1 for i in indices]
        valid=all(0<=a<len(rows) for a in address)
        controls.append(dict(model=label,valid=valid,matches=valid and [rows[a] for a in address]==codes))
    for label,alternative in [('ascending class-code catalog',sorted(set(codes))),('reverse first-use class-code catalog',list(reversed(first)))]:
        controls.append(dict(model=label,valid=True,matches=alternative==rows and [alternative.index(c) for c in codes]==indices))
    return dict(rows=rows,ordinals=indices,class_codes=codes,catalog_unique=True,dense_use=True,first_use_order=True,controls=controls,
                equivalent_units='Zero-based catalog-relative word address is numerically identical to row ordinal; source storage cannot distinguish those descriptions.')


def safe(root,name):
    check(type(name) is str and name not in ('','.','..') and Path(name).name==name,'Catalog filename')
    target=root/name;check(target.resolve().parent==root.resolve(),'Catalog file escape')
    return target


def audit(raw,inputs,native=None):
    legacy=raw_lower(inputs);a=audit_generated(raw,legacy,native)
    a['catalog_facts']=raw_source_facts(read_raw(raw,legacy['vectors'])['input'])
    if native is not None:check(native['catalog_facts']==a['catalog_facts'],'Native/raw generated catalog facts')
    return a


def verify(iso,headers_path,report_path,native_path,output):
    check(not output.exists(),'Catalog verification output exists')
    path=Path('work/street-catalog-selection-v25.json');plan=json.loads(path.read_bytes());headers=json.loads(headers_path.read_bytes())
    report=json.loads(report_path.read_bytes());native=json.loads(native_path.read_bytes())
    check(report['stage'] in ('synthetic','discovery','reserved'),'Catalog stage')
    check(headers['selection_sha256']==report['selection_sha256']==sha(path.read_bytes()),'Catalog selection binding')
    check(report['headers_sha256']==native['headers_sha256']==sha(headers_path.read_bytes()) and native['report_sha256']==sha(report_path.read_bytes()),'Catalog report binding')
    for p,h in report['implementation_files'].items():check(sha(Path(p).read_bytes())==h,'Catalog implementation changed: '+p)
    if report['stage']=='reserved':
        f=json.loads(Path('work/street-catalog-freeze-v25.json').read_bytes())
        for p,h in f['hashes'].items():check(sha(Path(p).read_bytes())==h,'Catalog frozen input changed: '+p)
    source=report['stage']!='synthetic';disc=Disc(str(iso)) if source else None
    try:
        if disc:
            check(disc.verifiedMD5Count==report['verified_manifest_files']==native['verified_manifest_files']==9 and disc.expectedMD5==headers['vendor_md5']==report['vendor_md5'],'Catalog source manifest')
            requests=headers['discovery'] if report['stage']=='discovery' else [headers['reserved']]
            check([c['id'] for c in report['cases']]==[r['member'] for r in requests],'Catalog source requests')
            if report['stage']=='discovery':
                inventory=json.loads(Path(plan['header_inventory']['path']).read_bytes())
                check(sha(Path(plan['header_inventory']['path']).read_bytes())==headers['header_inventory_sha256'],'Catalog inventory binding')
                check(header_inventory(disc)==inventory['eligible_headers'],'Catalog raw header inventory')
                pool=[r for r in inventory['eligible_headers'] if r['member'] not in plan['discovery_members'] and r['rows']>=32]
                chosen=sorted(pool,key=lambda r:(r['names'],r['street_size'],r['member']))[0]
                check(dict(chosen,role='reserved')==headers['reserved'],'Catalog raw reservation')
        check(len(native['cases'])==len(report['cases']),'Native catalog coverage')
        cases=[]
        for c,n in zip(report['cases'],native['cases']):
            check(c['id']==n['id'],'Native catalog ID')
            b=safe(report_path.parent,c['section_file']).read_bytes();check(sha(b)==c['section_sha256'],'Generated catalog digest')
            a=audit(b,c['input'],n)
            if disc:
                r=next(r for r in requests if r['member']==c['id']);item=next(m for m in disc.members if m.name==c['id'])
                check((item.offset,item.size)==(r['iso_offset'],r['member_size']),'Catalog original member location')
                sections=disc.inspect(item).sections;s=next(s for s in sections if s.name=='ZE-NAMEN' and s.offset==r['street_offset'])
                original=disc.read(item.offset+s.offset,s.size)
                check(s.size==r['street_size'] and original[:100].hex()==r['header_hex'] and sha(original)==c['source_sha256']==n['source_sha256'] and original==safe(report_path.parent,c['source_file']).read_bytes(),'Catalog original source bytes')
                vectors=[vector_context(disc.read(item.offset+z.offset+20,z.size-20),z.offset) for z in sections if z.name=='VEKTORBLOCK']
                legacy=read_raw(original,vectors)['input'];facts=raw_source_facts(legacy)
                check(facts==c['source_facts']==n['source_facts']==a['catalog_facts'],'Catalog source facts/controls')
                check(legacy==raw_lower(c['input']),'Catalog source logical input')
                a.update(source_size=len(original),source_sha256=sha(original),source_trailing_locator=int.from_bytes(original[92:96],'big'),source_facts=facts)
            cases.append(dict(id=c['id'],input=c['input'],audit=a))
        result=dict(stage=report['stage'],verified_manifest_files=9 if disc else None,cases=cases,native_raw_agreement=True,report_sha256=sha(report_path.read_bytes()),native_sha256=sha(native_path.read_bytes()),
                    records=sum(c['audit']['records'] for c in cases),anchors=sum(c['audit']['anchors'] for c in cases),links=sum(len(c['audit']['associations']['links']) for c in cases),rows=sum(c['audit']['trailing_count'] for c in cases),export_allowed=False)
        output.write_bytes(encode(result));print(report['stage'],'independent catalog/raw/native:',len(cases),'sections',result['records'],'names',result['rows'],'catalog rows')
    finally:
        if disc:disc.close()


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('iso',type=Path);p.add_argument('headers',type=Path);p.add_argument('report',type=Path);p.add_argument('native',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();verify(a.iso,a.headers,a.report,a.native,a.output)
