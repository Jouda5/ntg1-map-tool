"""Independent v34 raw-source, Swift geometry and Python reader verification.

Does not import the candidate parser. Checks source framing by a separate walk,
then compares targets to independently decoded Swift descriptors and both readers.
"""
import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.pois import PoiDecoder
from ntg.core import Disc
from ntg.geometry import GeometryDecoder


def check(condition, message):
    if not condition:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_case(case, member, source):
    source.seek(member['member_iso_offset'])
    raw = source.read(member['member_size'])
    check(sha(raw)==case['member_sha256']==member['member_sha256'], 'Source member')
    check(raw==Path(case['fixture_path']).read_bytes(), 'Fixture bytes')
    geometry_raw = Path(case['geometry_path']).read_bytes()
    check(sha(geometry_raw)==case['geometry_sha256'], 'Geometry provenance')
    geometry = json.loads(geometry_raw)
    swift_path = Path('outputs/poi-road-swift-v34', member['member']+'.json')
    swift = json.loads(swift_path.read_text())
    check(swift['edges']==geometry['edges'], 'Independent Swift descriptor/coordinate mismatch')
    edges = {e['offset']:e for e in swift['edges']}
    bases = [s['offset'] for s in member['sections'] if s['name']=='VEKTORBLOCK']
    section = next(s for s in member['sections'] if s['name']=='LOCAL POIS')
    b = raw[section['offset']+20:section['offset']+section['size']]
    u = lambda at, n=4: int.from_bytes(b[at:at+n], 'big')
    python = PoiDecoder.decode(b)
    check(len(python)==len(swift['pois'])==len(case['records'])==u(4), 'Record counts')
    starts = [u(u(68)-20+3*i, 3) for i in range(u(64))]+[u(60)]
    base, ordinal, previous, reference_bytes = u(56)-20, 0, None, 0
    zero_flags = Counter()
    for group in range(u(64)):
        n = min(16, u(4)-16*group)
        categories_at = base+starts[group]
        cursor, end = categories_at+n, base+starts[group+1]
        for j in range(n):
            start = cursor
            flags, lf = b[cursor:cursor+2]
            wx, wy, wz = (flags&3)+1, ((flags>>2)&3)+1, ((flags>>4)&1)+1
            cursor += 2
            dx = int.from_bytes(b[cursor:cursor+wx], 'big', signed=True)
            dy = int.from_bytes(b[cursor+wx:cursor+wx+wy], 'big', signed=True)
            cursor += wx+wy
            z = u(cursor,wz); cursor += wz
            extra = u(cursor,1) if flags&128 else None
            cursor += bool(flags&128)
            city = u(cursor,1+(lf&1)); cursor += 1+(lf&1)
            check(lf&14==0, 'Outside local reference subset')
            link_start = cursor
            width = 2 if lf&16 else 1
            block, offset = b[cursor], u(cursor+1,width)
            cursor += 1+width
            extension = b''
            if lf&128:
                length = u(cursor,2)
                check(length>=4 and cursor+length<=end, 'Extension bounds')
                extension = b[cursor:cursor+length]; cursor += length
            check(cursor<=end, 'Record bounds')
            ref = 76+10*((flags>>5)&3)
            x = int.from_bytes(b[ref:ref+4], 'big', signed=True)+dx
            y = int.from_bytes(b[ref+4:ref+8], 'big', signed=True)+dy
            expected = {'ordinal':ordinal,'category':b[categories_at+j], 'start':start,'end':cursor,
                        'raw_hex':b[start:cursor].hex(),'flags':flags,'link_flags':lf,'z':z,'extra':extra,
                        'city':city,'x':x,'y':y,'link_start':link_start,
                        'link_hex':b[link_start:link_start+1+width].hex(),'block':block,'offset':offset,
                        'offset_width':width,'extension_hex':extension.hex()}
            row = case['records'][ordinal]
            for key,value in expected.items():
                check(row[key]==value, 'Raw field: '+key)
            origin = member['member_iso_offset']+section['offset']+20
            check(row['source_iso_offset']==origin+start and row['link_iso_offset']==origin+link_start, 'Source addresses')
            target = bases[block]+offset if block<len(bases) else None
            status = ('zero_reference' if block==offset==0 else 'exact_descriptor' if target in edges else 'unresolved_target')
            check(row['target_member_offset']==target and row['status']==status, 'Target status')
            check(row['target']==(edges.get(target) if status=='exact_descriptor' else None), 'Target descriptor')
            if width==1:
                legacy = u(link_start,2)
                previous_target = bases[previous]+legacy if previous is not None and previous<len(bases) else None
                controls = {'block_zero':{'offset':bases[0]+legacy,'descriptor':bases[0]+legacy in edges},
                            'previous_explicit_block':{'block':previous,'offset':previous_target,'descriptor':previous_target in edges}}
                check(row['negative_controls']==controls, 'Negative controls')
            else:
                previous = block
            decoded = {'linkBlock':block,'linkPrefix':block,'linkPrefixBytes':1,'linkOffset':offset,
                       'x':x,'y':y,'flags':flags,'linkFlags':lf,'cityNameID':city,'z':z,'extensionBytes':len(extension)}
            for key,value in decoded.items():
                check(python[ordinal][key]==value and swift['pois'][ordinal].get(key)==value, 'Reader field: '+key)
            check(swift['pois'][ordinal].get('linkRecordOffset')==(target if status=='exact_descriptor' else None), 'Swift POI association')
            if status=='zero_reference':
                zero_flags[f'{flags:02x}/{lf:02x}/extra={extra}'] += 1
            reference_bytes += 1+width
            ordinal += 1
        check(cursor==end, 'Block consumption')
    for key,width in [('counts',None),('short_counts',1),('full_counts',2)]:
        check(case[key]==dict(Counter(r['status'] for r in case['records'] if width is None or r['offset_width']==width)), key)
    check(reference_bytes==case['reference_bytes'], 'Reference byte count')
    return {'member':member['member'],'records':ordinal,'reference_bytes':reference_bytes,
            'counts':case['counts'],'short_counts':case['short_counts'],'full_counts':case['full_counts'],
            'zero_flags':dict(zero_flags),'source_reread':True,'swift_snapshot_sha256':sha(swift_path.read_bytes())}


def verify():
    freeze = json.loads(Path('work/poi-road-freeze-v34.json').read_text())
    for path,digest in freeze['hashes'].items():
        check(sha(Path(path).read_bytes())==digest, 'Frozen input: '+path)
    manifest = json.loads(Path('outputs/poi-road-fixtures-v34/manifest.json').read_text())
    structural = json.loads(Path('outputs/poi-road-swift-v34/structural-check.json').read_text())
    check(manifest['verified_manifest_files']==structural['verified_manifest_files']==9, 'Source admission')
    check(manifest['selection_sha256']==freeze['hashes']['work/poi-road-selection-v34.json'], 'Selection')
    cohorts=[]
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery','regression','reserved'):
            path=Path(f'outputs/poi-road-{cohort}-v34.json');report=json.loads(path.read_text())
            members=[m for m in manifest['members'] if m['cohort']==cohort]
            check([c['member'] for c in report['cases']]==[m['member'] for m in members], 'Cohort membership')
            check(report['algorithm_sha256']==freeze['hashes']['work/poi_road_probe.py'], 'Algorithm hash')
            cases=[verify_case(c,m,source) for c,m in zip(report['cases'],members)]
            check(report['total_records']==sum(c['records'] for c in cases), 'Total records')
            for key in ('counts','short_counts','full_counts'):
                check(report[key]==dict(sum((Counter(c[key]) for c in cases),Counter())), 'Total '+key)
            cohorts.append({'cohort':cohort,'cases':cases,'report_sha256':sha(path.read_bytes())})
    before=json.loads(Path('outputs/reader-parity-20260922-complete/global-pois.json').read_text())
    after=json.loads(Path('outputs/poi-road-swift-v34/global-pois.json').read_text())
    check(before==after, 'Global POIs changed outside scope')
    def normalized(value):
        if isinstance(value,dict):
            return {key:normalized(item) for key,item in value.items() if item is not None}
        if isinstance(value,list):
            return [normalized(item) for item in value]
        return value
    parity=[]
    disc=Disc(manifest['iso'])
    try:
        for member in manifest['members']:
            item=next(m for m in disc.members if m.name==member['member'])
            decoded=GeometryDecoder.decode(disc,item)
            swift=json.loads(Path('outputs/poi-road-swift-v34',member['member']+'.json').read_text())
            check(normalized(decoded.pois)==normalized(swift['pois']), 'Python/Swift integrated POI parity')
            parity.append({'member':member['member'],'pois':len(decoded.pois),
                           'resolved':sum(p['linkRecordOffset'] is not None for p in decoded.pois)})
    finally:
        disc.close()
    return {'status':'pass','cohorts':cohorts,'structural_check':structural,'unchanged_global_pois':len(after),
            'integrated_reader_parity':parity,
            'records':sum(c['records'] for cohort in cohorts for c in cohort['cases']),
            'reference_bytes':sum(c['reference_bytes'] for cohort in cohorts for c in cohort['cases'])}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path);args=parser.parse_args()
    if args.output.exists():parser.error('Output exists')
    result=verify()
    with args.output.open('x') as out:json.dump(result,out,indent=2,sort_keys=True)
    print(json.dumps({k:result[k] for k in ('status','records','reference_bytes','unchanged_global_pois','structural_check')}))
