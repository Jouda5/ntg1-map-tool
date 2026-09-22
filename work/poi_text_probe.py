"""v31 scoped POI text display and search-key rules, separate from byte decoding.

Only four non-ASCII display characters have independent spelling evidence.
Unknown bytes remain explicit. Digit weights are search bytes, never display
characters. V29/v30 implementations remain frozen and unmodified.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from name_stream_probe import layout, sha
from poi_metadata_probe import probe as byte_probe


DISPLAY = {0xC4: '\u00c4', 0xC5: '\u00c5', 0xD6: '\u00d6', 0xDC: '\u00dc'}
SEARCH = {0xC4: b'AE', 0xC5: b'[', 0xD6: b'OE', 0xDC: b'UE'}


class UnknownSearchByte(ValueError):
    def __init__(self, position, value):
        super().__init__(f'Unsupported search input byte {value:02X}')
        self.position, self.value = position, value


def render(raw):
    unknown = [{'position': i, 'byte': value} for i,value in enumerate(raw)
               if not (32 <= value < 127 or value in DISPLAY)]
    text = ''.join(chr(value) if 32 <= value < 127 else DISPLAY.get(value,f'<{value:02X}>') for value in raw)
    return {'text': None if unknown else text, 'escaped_display': text, 'unknown_bytes': unknown}


def search_key(raw):
    out, trace = bytearray(), []
    for i,value in enumerate(raw):
        if len(out) >= 8:
            break
        if value in b".,'":
            emitted, rule = b'', 'deleted_punctuation'
        elif value == 45:
            emitted, rule = b' ', 'hyphen_to_space'
        elif 48 <= value <= 57:
            emitted, rule = bytes([value+0xB0]), 'digit_weight'
        elif value in SEARCH:
            emitted, rule = SEARCH[value], 'letter_weight'
        elif 32 <= value < 127:
            emitted, rule = bytes([value]), 'ascii_identity'
        else:
            raise UnknownSearchByte(i,value)
        begin = len(out)
        out.extend(emitted)
        trace.append({'name_byte_index': i, 'input_byte': value, 'rule': rule,
                      'emitted_hex': emitted.hex(), 'key_begin': begin, 'key_end': min(8,len(out))})
    return bytes(out[:8]).ljust(8,b'\0'), trace


def probe(fixture):
    byte_result = byte_probe(fixture)
    l = layout(fixture)
    result = {'member': fixture['member'], 'section_sha256': fixture['section_sha256'],
              'declared_records': l['count'], 'byte_status': byte_result['status'],
              'complete_records': byte_result['complete_records'], 'stream_size': len(l['stream']),
              'consumed_bytes': byte_result['consumed_bytes'], 'records': byte_result['records'],
              'anchors': [], 'status': 'unsupported_byte_grammar',
              'limitations': 'Display maps only ASCII and C4/C5/D6/DC. Search weights are independent of displayed Unicode. No complete code-page or external POI-ID claim.'}
    # V30 validates its older key hypothesis after complete byte enumeration.
    # Only an anchor-phase failure may be reconsidered by this new key layer.
    if byte_result['status'] != 'exact_byte_enumeration' and byte_result.get('failure',{}).get('phase') != 'anchor':
        result['failure'] = byte_result.get('failure',{'message':'Byte parser incomplete'})
        return result
    if len(result['records']) != l['count'] or result['consumed_bytes'] != len(l['stream']):
        result['failure'] = {'message':'Incomplete byte enumeration'}
        return result
    unknown_fields, fields, high = [], 0, Counter()
    for record in result['records']:
        for index, field in enumerate(record['fields']):
            raw = bytes.fromhex(field['raw_hex'])
            field['rendering'] = render(raw)
            fields += 1
            high.update(value for value in raw if value >= 127)
            if field['rendering']['unknown_bytes']:
                unknown_fields.append({'ordinal': record['ordinal'], 'field_index': index,
                                       'role': field['role'], 'raw_hex': raw.hex(),
                                       'stream_range': [field['start'],field['end']],
                                       'section_range': [l['encoded_offset']+field['start'],l['encoded_offset']+field['end']],
                                       'unknown_bytes': field['rendering']['unknown_bytes']})
    for i,anchor in enumerate(l['anchors']):
        record = result['records'][i*16]
        raw = bytes.fromhex(record['fields'][0]['raw_hex'])
        row = dict(anchor,ordinal=i*16,name_hex=raw.hex(),
                   source_iso_offset=fixture['section_iso_offset']+anchor['source_offset'],
                   record_stream_range=[record['start'],record['end']])
        if record['start'] != anchor['stream_offset'] or record['prefix_bytes'] != 0:
            row.update(status='boundary_mismatch')
        else:
            try:
                candidate,trace = search_key(raw)
                row.update(candidate_key_hex=candidate.hex(),trace=trace,
                           status='exact' if candidate.hex()==anchor['key_hex'] else 'key_mismatch')
            except UnknownSearchByte as e:
                row.update(status='unknown_input_byte',unknown_name_byte_index=e.position,unknown_byte=e.value)
        result['anchors'].append(row)
    result.update(field_count=fields,unknown_text_fields=unknown_fields,
                  non_ascii_byte_counts={f'{k:02x}':v for k,v in sorted(high.items())},
                  exact_keys=sum(a['status']=='exact' for a in result['anchors']),
                  anchor_count=len(result['anchors']))
    result['status'] = 'exact_scoped_text_and_keys' if not unknown_fields and result['exact_keys']==result['anchor_count'] else 'partial_text_or_keys'
    return result


def run(cohort):
    selection = json.loads(Path('work/name-selection-v31.json').read_text())
    paths = [(Path('outputs/name-key-fixtures-v31')/(r['member']+'.json'),r['cohort'])
             for r in selection['members'] if r['cohort']==cohort]
    if cohort == 'regression':
        paths = [(Path(p),'regression') for p in [
            'outputs/name-fixtures-v29/ED722_VA01_1.xac.pois.json',
            'outputs/name-fixtures-v29/ED722_MO00_1.xac.pois.json',
            'outputs/name-reservation-v30/reserved.json']]
    cases = []
    for path,kind in paths:
        raw = path.read_bytes()
        case = probe(json.loads(raw))
        case.update(fixture_path=str(path),fixture_sha256=sha(raw),cohort=kind)
        cases.append(case)
    return {'cohort':cohort,'algorithm_sha256':sha(Path(__file__).read_bytes()),
            'dependencies_sha256':{name:sha(Path('work',name).read_bytes()) for name in ['name_stream_probe.py','poi_metadata_probe.py']},
            'cases':cases,'totals':{k:sum(c.get(k,0) for c in cases) for k in ['complete_records','field_count','consumed_bytes','stream_size','exact_keys','anchor_count']},
            'unknown_field_count':sum(len(c.get('unknown_text_fields',[])) for c in cases)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cohort',choices=['discovery','reserved','regression'])
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    report = run(args.cohort)
    with args.output.open('x') as out:
        json.dump(report,out,indent=2,sort_keys=True,ensure_ascii=False)
    print(json.dumps({'cohort':args.cohort,'totals':report['totals'],'unknown_field_count':report['unknown_field_count'],
                      'cases':[(c['member'],c['status']) for c in report['cases']]}))
