"""v34 local POI road references: bounded raw framing and exact descriptor checks.

Local references store a u8 vector block and a u8/u16 offset selected by bit 4.
Zero references remain unresolved. Global layouts are outside this experiment.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def records(payload):
    def u(p, n=4):
        if p < 0 or p + n > len(payload):
            raise ValueError('Header bounds')
        return int.from_bytes(payload[p:p+n], 'big')
    if len(payload) < 1160 or u(0, 2) != 9:
        raise ValueError('Unsupported POI header')
    count, base, size, blocks, index, index_size = u(4), u(56)-20, u(60), u(64), u(68)-20, u(72)
    if blocks != (count+15)//16 or index_size != 3*blocks or min(base, index) < 0 or base+size > len(payload) or index+index_size > len(payload):
        raise ValueError('Record regions')
    offsets = [u(index+3*i, 3) for i in range(blocks)] + [size]
    if offsets[0] != 0 or any(a>b for a,b in zip(offsets, offsets[1:])):
        raise ValueError('Block ordering')
    out = []
    for group in range(blocks):
        start, end = base+offsets[group], base+offsets[group+1]
        n = min(16, count-16*group)
        if start+n > end:
            raise ValueError('Category bounds')
        categories = payload[start:start+n]
        p = start+n
        def take(width, signed=False):
            nonlocal p
            if width < 0 or p+width > end:
                raise ValueError('Record bounds')
            raw = payload[p:p+width]
            p += width
            return int.from_bytes(raw, 'big', signed=signed)
        for j in range(n):
            begin = p
            flags, link_flags = take(1), take(1)
            dx, dy = take(1+(flags&3), True), take(1+((flags>>2)&3), True)
            z = take(1+((flags>>4)&1))
            extra = take(1) if flags&128 else None
            city = take(1+(link_flags&1))
            if link_flags & 14:
                raise ValueError('Nonlocal reference flags outside study')
            at = p
            block, width = take(1), 1+((link_flags>>4)&1)
            offset = take(width)
            raw_link = payload[at:p]
            extension = b''
            if link_flags&128:
                extension_start = p
                length = take(2)
                if length < 4 or extension_start+length > end:
                    raise ValueError('Extension bounds')
                p = extension_start+length
                extension = payload[extension_start:p]
            ref = 76+10*((flags>>5)&3)
            x = int.from_bytes(payload[ref:ref+4], 'big', signed=True)+dx
            y = int.from_bytes(payload[ref+4:ref+8], 'big', signed=True)+dy
            out.append({'ordinal': len(out), 'category': categories[j], 'start': begin, 'end': p,
                        'raw_hex': payload[begin:p].hex(), 'flags': flags, 'link_flags': link_flags,
                        'z': z, 'extra': extra, 'city': city, 'x': x, 'y': y,
                        'link_start': at, 'link_hex': raw_link.hex(), 'block': block,
                        'offset': offset, 'offset_width': width, 'extension_hex': extension.hex()})
        if p != end:
            raise ValueError('Block remainder')
    return out


def analyze(member, raw, geometry):
    section = next(s for s in member['sections'] if s['name']=='LOCAL POIS')
    payload = raw[section['offset']+20:section['offset']+section['size']]
    rows = records(payload)
    if len(rows) != member['declared_names']:
        raise ValueError('Selection count')
    bases = [s['offset'] for s in member['sections'] if s['name']=='VEKTORBLOCK']
    edges = {e['offset']: e for e in geometry['edges']}
    previous = None
    for row in rows:
        row['source_iso_offset'] = member['member_iso_offset']+section['offset']+20+row['start']
        row['link_iso_offset'] = member['member_iso_offset']+section['offset']+20+row['link_start']
        target = bases[row['block']]+row['offset'] if row['block'] < len(bases) else None
        row['target_member_offset'] = target
        row['status'] = ('zero_reference' if row['block']==row['offset']==0 else
                         'exact_descriptor' if target in edges else 'unresolved_target')
        row['target'] = edges.get(target) if row['status']=='exact_descriptor' else None
        legacy = int.from_bytes(bytes.fromhex(row['link_hex']), 'big')
        if row['offset_width']==1:
            row['negative_controls'] = {
                'block_zero': {'offset': bases[0]+legacy, 'descriptor': bases[0]+legacy in edges},
                'previous_explicit_block': {'block': previous,
                    'offset': bases[previous]+legacy if previous is not None and previous<len(bases) else None}}
            control = row['negative_controls']['previous_explicit_block']
            control['descriptor'] = control['offset'] in edges
        else:
            previous = row['block']
        # Reconstruct independently parsed reference fields, including source width.
        if bytes([row['block']])+row['offset'].to_bytes(row['offset_width'], 'big') != bytes.fromhex(row['link_hex']):
            raise ValueError('Reference reconstruction')
    return {'member': member['member'], 'cohort': member['cohort'],
            'member_sha256': sha(raw), 'records': rows,
            'counts': dict(Counter(r['status'] for r in rows)),
            'short_counts': dict(Counter(r['status'] for r in rows if r['offset_width']==1)),
            'full_counts': dict(Counter(r['status'] for r in rows if r['offset_width']==2)),
            'reference_bytes': sum(1+r['offset_width'] for r in rows)}


def run(cohort):
    root = Path('outputs/poi-road-fixtures-v34')
    manifest = json.loads((root/'manifest.json').read_text())
    cases = []
    for member in manifest['members']:
        if member['cohort'] != cohort:
            continue
        path = root/(member['member']+'.bin')
        raw = path.read_bytes()
        if sha(raw)!=member['member_sha256']:
            raise ValueError('Fixture changed')
        geometry_path = root/(member['member']+'.geometry.json')
        geometry_raw = geometry_path.read_bytes()
        case = analyze(member, raw, json.loads(geometry_raw))
        case.update(fixture_path=str(path), geometry_path=str(geometry_path), geometry_sha256=sha(geometry_raw))
        cases.append(case)
    return {'analysis': '0.34', 'cohort': cohort, 'cases': cases,
            'algorithm_sha256': sha(Path(__file__).read_bytes()),
            'selection_sha256': sha(Path('work/poi-road-selection-v34.json').read_bytes()),
            'total_records': sum(len(c['records']) for c in cases),
            'counts': dict(sum((Counter(c['counts']) for c in cases), Counter())),
            'short_counts': dict(sum((Counter(c['short_counts']) for c in cases), Counter())),
            'full_counts': dict(sum((Counter(c['full_counts']) for c in cases), Counter()))}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cohort', choices=('discovery', 'regression', 'reserved'))
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists')
    if args.cohort=='reserved':
        freeze = json.loads(Path('work/poi-road-freeze-v34.json').read_text())
        for path,digest in freeze['hashes'].items():
            if sha(Path(path).read_bytes()) != digest:
                raise ValueError('Frozen input changed: '+path)
    result = run(args.cohort)
    with args.output.open('x') as out:
        json.dump(result,out,indent=2,sort_keys=True)
    print(json.dumps({k:result[k] for k in ('cohort','total_records','counts','short_counts','full_counts')}))
