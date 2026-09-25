"""Independent v36 raw ISO walk, extra-byte inverse, context and reader checks.

Imports no study parser or summarizer. Swift independently decodes source POIs
and ZE-NAMEN IDs. Old snapshots are compared after removing the new raw field.
"""
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.pois import PoiDecoder
from ntg.core import Disc
from ntg.geometry import GeometryDecoder


def check(value,message):
    if not value:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def normalize(value):
    if isinstance(value,dict):return {k:normalize(v) for k,v in value.items() if v is not None}
    if isinstance(value,list):return [normalize(v) for v in value]
    return value


def verify():
    freeze=json.loads(Path('work/poi-zero-freeze-v36.json').read_text())
    for path,h in freeze['hashes'].items():check(sha(Path(path).read_bytes())==h,'Frozen input: '+path)
    root=Path('outputs/poi-zero-fixtures-v36');manifest=json.loads((root/'manifest.json').read_text())
    swift_root=Path('outputs/poi-zero-swift-v36');swift_summary=json.loads((swift_root/'summary.json').read_text())
    check(manifest['verified_manifest_files']==swift_summary['verified_manifest_files']==9,'Manifest admission')
    results=[];total_extras=0;total_zeros=0;total_records=0;legacy_count=0
    old_global=json.loads(Path('outputs/global-poi-swift-v35/global-pois.json').read_text())
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery','reserved'):
            report_path=Path(f'outputs/poi-zero-{cohort}-v36.json');report=json.loads(report_path.read_text())
            check(report['algorithm_sha256']==freeze['hashes']['work/poi_zero_probe.py'],'Algorithm identity')
            check(report['selection_sha256']==manifest['selection_sha256'],'Selection identity')
            members=[m for m in manifest['members'] if m['cohort']==cohort]
            check([c['member'] for c in report['cases']]==[m['member'] for m in members],'Cohort membership')
            cases=[]
            for case,member in zip(report['cases'],members):
                source.seek(member['member_iso_offset']);raw=source.read(member['member_size'])
                check(sha(raw)==member['member_sha256']==case['member_sha256'],'Source hash')
                check(raw==(root/(member['member']+'.bin')).read_bytes(),'Fixture bytes')
                global_mode=member['member'].endswith('.poi')
                s=next(s for s in member['sections'] if s['name']==('GLOBAL POIS' if global_mode else 'LOCAL POIS'))
                check(case['section']==s,'Section metadata')
                b=raw[s['offset']+20:s['offset']+s['size']]
                def u(at,n=4,signed=False):
                    check(0<=at<=len(b)-n,'Read bounds')
                    return int.from_bytes(b[at:at+n],'big',signed=signed)
                snapshot_path=swift_root/(member['member']+'.json');swift=json.loads(snapshot_path.read_text())
                check(swift['member_iso_offset']==member['member_iso_offset'] and swift['section_offset']==s['offset'],'Independent directory address')
                python=PoiDecoder.decode(b,global_references=global_mode)
                check(normalize(python)==normalize(swift['pois']),'Reader parity')
                check(len(python)==len(case['records'])==u(4),'Counts')
                starts=[u(u(68)-20+3*i,3) for i in range(u(64))]+[u(60)]
                check(starts[0]==0 and u(64)==(u(4)+15)//16,'Record groups')
                decoded=[];ordinal=0;extra_bytes=0
                for group in range(u(64)):
                    n=min(16,u(4)-16*group);start=u(56)-20+starts[group]
                    p,end=start+n,u(56)-20+starts[group+1]
                    for j in range(n):
                        begin=p;flags,lf=u(p,1),u(p+1,1);p+=2
                        wx,wy,wz=(flags&3)+1,((flags>>2)&3)+1,2 if flags&16 else 1
                        dx=u(p,wx,True);p+=wx;dy=u(p,wy,True);p+=wy;z=u(p,wz);p+=wz
                        extra_at=p if flags&128 else None;extra=u(p,1) if flags&128 else None;p+=bool(flags&128)
                        city=u(p,1+bool(lf&1));p+=1+bool(lf&1)
                        city_extra=u(p,2) if lf&2 else None;p+=2*bool(lf&2)
                        link_at=p;pw=1+((lf>>2)&3) if global_mode else 1;ow=2 if lf&16 else 1
                        block=u(p,pw);p+=pw;offset=u(p,ow);p+=ow
                        link=b[link_at:p];extension=b''
                        if lf&128:
                            size=u(p,2);check(size>=4 and p+size<=end,'Extension bounds')
                            extension=b[p:p+size];p+=size
                        check(p<=end,'Record bounds')
                        ref=76+10*((flags>>5)&3);x=u(ref,4,True)+dx;y=u(ref+4,4,True)+dy
                        row=case['records'][ordinal];origin=member['member_iso_offset']+s['offset']+20
                        fields={'ordinal':ordinal,'start':begin,'end':p,'raw_hex':b[begin:p].hex(),'category':b[start+j],
                                'flags':flags,'link_flags':lf,'x':x,'y':y,'z':z,'extra':extra,'extra_offset':extra_at,
                                'city':city,'link_start':link_at,'link_hex':link.hex(),'offset':offset,'offset_width':ow,
                                'extension_hex':extension.hex(),'zero_pair':block==offset==0,
                                'source_iso_offset':origin+begin,'extra_iso_offset':origin+extra_at if extra_at is not None else None}
                        fields['global_block_id' if global_mode else 'block']=block
                        for key,value in fields.items():check(row[key]==value,'Raw field: '+key)
                        if global_mode:check(row['city_extra']==city_extra and row['prefix_width']==pw,'Global context')
                        check(row['name']==swift['pois'][ordinal]['name'] and row['fields']==swift['pois'][ordinal]['fields'],'Independent entity text')
                        check(row['area_name']==swift['area_names'].get(str(city)),'Independent area name ID')
                        for key,value in {'recordExtra':extra,'flags':flags,'linkFlags':lf,'cityNameID':city,'z':z,'x':x,'y':y,'linkOffset':offset,'linkPrefix':block}.items():
                            check(python[ordinal].get(key)==value,'Reader raw field: '+key)
                        if extra is not None:
                            check(bytes([extra])==b[extra_at:extra_at+1],'Extra-byte inverse');extra_bytes+=1
                        decoded.append(dict(fields,name=row['name']))
                        ordinal+=1
                    check(p==end,'Block consumption')
                positions=defaultdict(list);flag_categories=defaultdict(list)
                for r in decoded:
                    if not r['zero_pair']:
                        positions[(r['x'],r['y'])].append(r)
                        flag_categories[(r['flags'],r['category'])].append(r['ordinal'])
                zeros=[r for r in decoded if r['zero_pair']]
                position_count=entity_count=city_count=flag_count=0
                for r in zeros:
                    matches=[dict(ordinal=o['ordinal'],same_name=o['name']==r['name'],same_category=o['category']==r['category'],same_city=o['city']==r['city'],same_z=o['z']==r['z']) for o in positions[(r['x'],r['y'])]]
                    controls=flag_categories[(r['flags'],r['category'])]
                    expected=case['records'][r['ordinal']]
                    check(expected['same_position_nonzero']==matches and expected['same_flags_category_nonzero']==controls,'Diagnostic controls')
                    position_count+=bool(matches);flag_count+=bool(controls)
                    entity_count+=any(m['same_name'] and m['same_category'] for m in matches)
                    city_count+=any(m['same_name'] and m['same_category'] and m['same_city'] for m in matches)
                summary={'records':len(decoded),'zero_pairs':len(zeros),
                         'extra_values':dict(Counter('absent' if r['extra'] is None else f'{r["extra"]:02x}' for r in decoded)),
                         'states':dict(Counter(f"{'zero' if r['zero_pair'] else 'nonzero'}/extra={r['extra']}/extension={bool(r['extension_hex'])}" for r in decoded)),
                         'marker_mismatches':[r['ordinal'] for r in decoded if (r['extra']==6)!=r['zero_pair']],
                         'zero_extensions':[r['ordinal'] for r in zeros if r['extension_hex']],
                         'zero_shared_flags_category':flag_count,'zero_same_position_nonzero':position_count,
                         'zero_same_entity_nonzero':entity_count,'zero_same_entity_city_nonzero':city_count,'extra_bytes':extra_bytes}
                check(summary==case['summary'],'Summary calculations')
                if cohort=='discovery':
                    if global_mode:old=[p for p in old_global if p['source']==member['member']]
                    else:old=json.loads(Path('outputs/poi-road-swift-v34',member['member']+'.json').read_text())['pois']
                    check(len(old)==len(python),'Legacy count')
                    for current,previous in zip(python,old):
                        check(all(normalize(value)==normalize(previous.get(key)) for key,value in current.items() if key!='recordExtra'),'Legacy reader fields')
                    legacy_count+=len(old)
                total_records+=len(decoded);total_extras+=extra_bytes;total_zeros+=len(zeros)
                cases.append({'member':member['member'],'summary':summary,'swift_sha256':sha(snapshot_path.read_bytes())})
            for key in ('records','zero_pairs','extra_bytes'):check(report[key]==sum(c['summary'][key] for c in cases),'Cohort totals')
            results.append({'cohort':cohort,'cases':cases,'report_sha256':sha(report_path.read_bytes())})
    check((total_records,total_extras,total_zeros)==(swift_summary['records'],swift_summary['extra_bytes'],swift_summary['zero_pairs']),'Swift totals')
    # New metadata must not turn a zero pair into an inferred graph link.
    graph=[];disc=Disc(manifest['iso'])
    try:
        for member in manifest['members']:
            if member['member'].endswith('.poi'):continue
            item=next(m for m in disc.members if m.name==member['member'])
            pois=GeometryDecoder.decode(disc,item).pois
            zeros=[p for p in pois if p['linkPrefix']==p['linkOffset']==0]
            check(all(p['linkRecordOffset'] is None and p['recordExtra']==6 for p in zeros),'Zero target remains unresolved')
            if member['cohort']=='discovery':
                old=json.loads(Path('outputs/poi-road-swift-v34',member['member']+'.json').read_text())['pois']
                check(normalize([{k:v for k,v in p.items() if k!='recordExtra'} for p in pois])==normalize(old),'Integrated local graph regression')
            graph.append({'member':member['member'],'pois':len(pois),'unresolved_zero_pairs':len(zeros)})
    finally:disc.close()
    return {'status':'pass','records':total_records,'zero_pairs':total_zeros,'extra_bytes':total_extras,
            'unchanged_legacy_records':legacy_count,'cohorts':results,'graph_checks':graph,
            'scope':'Fixed seven-member source study; no whole-disc extra-byte semantic claim.'}


if __name__=='__main__':
    result=verify()
    with Path(sys.argv[1]).open('x') as out:json.dump(result,out,indent=2,sort_keys=True)
    print(json.dumps({k:result[k] for k in ('status','records','zero_pairs','extra_bytes','unchanged_legacy_records')}))
