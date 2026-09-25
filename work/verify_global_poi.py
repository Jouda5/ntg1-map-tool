"""v35 independent raw-source walk, Swift descriptor audit and reader parity.

Does not import global_poi_probe. Verifies the fixed study, without extending its
target cohort. All-disc POI parity is only implementation/structural coverage.
"""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.core import Disc
from ntg.pois import PoiDecoder


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def normalized(value):
    if isinstance(value, dict):
        return {k: normalized(v) for k, v in value.items() if v is not None}
    if isinstance(value, list):
        return [normalized(v) for v in value]
    return value


def verify():
    freeze=json.loads(Path('work/global-poi-freeze-v35.json').read_text())
    for path,digest in freeze['hashes'].items():
        check(sha(Path(path).read_bytes())==digest, 'Frozen input: '+path)
    root=Path('outputs/global-poi-fixtures-v35')
    manifest=json.loads((root/'manifest.json').read_text())
    catalog=json.loads((root/'vectors.json').read_text())
    swift_root=Path('outputs/global-poi-swift-v35')
    swift=json.loads((swift_root/'descriptors.json').read_text())
    swift_pois=json.loads((swift_root/'global-pois.json').read_text())
    structural=json.loads((swift_root/'summary.json').read_text())
    check(manifest['verified_manifest_files']==structural['verified_manifest_files']==9, 'Source admission')
    used,targets,results=set(),set(),[]
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery','reserved'):
            report_path=Path(f'outputs/global-poi-{cohort}-v35.json')
            report=json.loads(report_path.read_text())
            check(report['algorithm_sha256']==freeze['hashes']['work/global_poi_probe.py'], 'Frozen algorithm')
            check(report['selection_sha256']==manifest['selection_sha256'] and report['vectors_sha256']==manifest['vectors_sha256'], 'Input identity')
            members=[m for m in manifest['members'] if m['cohort']==cohort]
            check([c['member'] for c in report['cases']]==[m['member'] for m in members], 'Cohort membership')
            for key,entry in report['used_vectors'].items():
                check(entry==catalog[key], 'Catalog entry')
                check(report['descriptor_inventories'][key]==swift[key], 'Independent Swift node fields')
                if key in used:
                    continue
                used.add(key)
                for copy in entry['copies']:
                    source.seek(copy['iso_offset']);raw=source.read(copy['size'])
                    check(sha(raw)==entry['sha256'], 'Vector source hash')
                    check(int.from_bytes(raw[52:54],'big')==int(key), 'Global header ID')
                    for field in swift[key].values():
                        check(int.from_bytes(raw[field['offset']:field['offset']+2],'big')==field['word'], 'Source descriptor word')
            cases=[]
            for case,member in zip(report['cases'],members):
                source.seek(member['member_iso_offset']);raw=source.read(member['member_size'])
                check(sha(raw)==case['member_sha256']==member['member_sha256'], 'Source member hash')
                check(raw==Path(case['fixture_path']).read_bytes(), 'Fixture bytes')
                s=next(s for s in member['sections'] if s['name']=='GLOBAL POIS')
                b=raw[s['offset']+20:s['offset']+s['size']]
                def u(at,n=4):
                    check(0<=at<=len(b)-n, 'Raw read bounds')
                    return int.from_bytes(b[at:at+n],'big')
                py=PoiDecoder.decode(b,global_references=True)
                sp=[p for p in swift_pois if p['source']==member['member']]
                check(len(py)==len(sp)==len(case['records'])==u(4), 'Record counts')
                starts=[u(u(68)-20+3*i,3) for i in range(u(64))]+[u(60)]
                ordinal,byte_count=0,0
                for group in range(u(64)):
                    n=min(16,u(4)-group*16);start=u(56)-20+starts[group]
                    p,end=start+n,u(56)-20+starts[group+1]
                    for j in range(n):
                        begin=p;f,lf=b[p:p+2];p+=2
                        wx,wy,wz=(f&3)+1,((f>>2)&3)+1,1+bool(f&16)
                        dx=int.from_bytes(b[p:p+wx],'big',signed=True);p+=wx
                        dy=int.from_bytes(b[p:p+wy],'big',signed=True);p+=wy
                        z=u(p,wz);p+=wz
                        extra=u(p,1) if f&128 else None;p+=bool(f&128)
                        city=u(p,1+bool(lf&1));p+=1+bool(lf&1)
                        city_extra=u(p,2) if lf&2 else None;p+=2*bool(lf&2)
                        link_start=p
                        pw=(1,2,3,4)[(lf&12)//4];ow=2 if lf&16 else 1
                        block=u(p,pw);p+=pw;offset=u(p,ow);p+=ow
                        link=b[link_start:p];extension=b''
                        if lf&128:
                            length=u(p,2)
                            check(length>=4 and p+length<=end, 'Extension bounds')
                            extension=b[p:p+length];p+=length
                        check(p<=end, 'Record bounds')
                        ref=76+10*((f>>5)&3)
                        x=int.from_bytes(b[ref:ref+4],'big',signed=True)+dx
                        y=int.from_bytes(b[ref+4:ref+8],'big',signed=True)+dy
                        oldpw=pw+ow-2
                        oldblock=int.from_bytes(link[:oldpw],'big') if oldpw else None
                        oldoffset=int.from_bytes(link[oldpw:],'big')
                        row=case['records'][ordinal]
                        fields={'ordinal':ordinal,'start':begin,'end':p,'raw_hex':b[begin:p].hex(),
                                'category':b[start+j],'flags':f,'link_flags':lf,'city':city,'city_extra':city_extra,
                                'z':z,'extra':extra,'x':x,'y':y,'link_start':link_start,'link_hex':link.hex(),
                                'prefix_width':pw,'offset_width':ow,'global_block_id':block,'offset':offset,
                                'legacy_prefix':oldblock,'legacy_offset':oldoffset,'extension_hex':extension.hex()}
                        for key,value in fields.items():
                            check(row[key]==value, 'Raw field: '+key)
                        origin=member['member_iso_offset']+s['offset']+20
                        check(row['source_iso_offset']==origin+begin and row['link_iso_offset']==origin+link_start, 'Source addresses')
                        check(block.to_bytes(pw,'big')+offset.to_bytes(ow,'big')==link, 'Reference reconstruction')
                        for label,gid,off in [('candidate',block,offset),('legacy',oldblock,oldoffset)]:
                            key=str(gid);field=swift.get(key,{}).get(str(off))
                            status=('missing_prefix' if gid is None else 'zero_reference' if gid==off==0 else
                                    'unknown_global_id' if key not in catalog else 'exact_descriptor' if field else 'not_forward_descriptor')
                            check(row[label]['status']==status, 'Reference status: '+label)
                            if status=='exact_descriptor':
                                check(row[label]['descriptor']==field, 'Descriptor identity')
                                copies=[dict(c,target_iso_offset=c['iso_offset']+off,target_member_offset=c['section_offset']+off) for c in catalog[key]['copies']]
                                check(row[label]['copies']==copies, 'Target address space')
                                if label=='candidate':targets.add(key)
                        expected={'linkBlock':None,'linkPrefix':block,'linkPrefixBytes':pw,'linkOffset':offset,
                                  'category':b[start+j],'x':x,'y':y,'flags':f,'linkFlags':lf,'cityNameID':city,
                                  'z':z,'extensionBytes':len(extension)}
                        for key,value in expected.items():
                            check(py[ordinal].get(key)==sp[ordinal].get(key)==value, 'Reader field: '+key)
                        check(sp[ordinal].get('linkRecordOffset') is None, 'No accidental member-local target')
                        byte_count+=len(link);ordinal+=1
                    check(p==end, 'Record block consumption')
                cases.append({'member':member['member'],'records':ordinal,'reference_bytes':byte_count})
            rows=[r for c in report['cases'] for r in c['records']]
            totals={'records':len(rows),'reference_bytes':sum(c['reference_bytes'] for c in cases),
                    'candidate':dict(Counter(r['candidate']['status'] for r in rows)),
                    'legacy':dict(Counter(r['legacy']['status'] for r in rows)),
                    'widths':dict(Counter(f"{r['prefix_width']}+{r['offset_width']}" for r in rows))}
            check(report['totals']==totals, 'Totals')
            results.append({'cohort':cohort,'cases':cases,'totals':totals,'report_sha256':sha(report_path.read_bytes())})
    check(set(swift)==used and len(used)==structural['target_blocks'], 'Target inventory coverage')
    check(sum(map(len,swift.values()))==structural['descriptors'], 'Descriptor count')
    disc=Disc(manifest['iso'])
    try:
        python_pois=PoiDecoder.decode_global(disc)
    finally:
        disc.close()
    check(normalized(python_pois)==normalized(swift_pois), 'Whole-disc reader parity')
    check(len(python_pois)==structural['global_pois']==15383, 'Whole-disc POI counts')
    before=json.loads(Path('outputs/poi-road-swift-v34/global-pois.json').read_text())
    changed_keys={'linkBlock','linkPrefix','linkPrefixBytes','linkOffset'}
    check([{k:v for k,v in p.items() if k not in changed_keys} for p in before]==
          [{k:v for k,v in p.items() if k not in changed_keys} for p in swift_pois], 'Unrelated global fields changed')
    return {'status':'pass','cohorts':results,'structural_check':structural,
            'candidate_target_blocks':len(targets),'candidate_target_member_kinds':dict(Counter(c['member'].rsplit('.',1)[1] for k in targets for c in catalog[k]['copies'])),
            'swift_descriptors_sha256':sha((swift_root/'descriptors.json').read_bytes()),
            'swift_pois_sha256':sha((swift_root/'global-pois.json').read_bytes()),
            'source_scope':'Four fixed country members; whole-disc parity adds implementation coverage only.'}


if __name__=='__main__':
    result=verify()
    with Path(sys.argv[1]).open('x') as out:
        json.dump(result,out,indent=2,sort_keys=True)
    print(json.dumps(result))
