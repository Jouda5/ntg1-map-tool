"""Independent v30 source/whole-stream verifier; imports no candidate parser."""
import hashlib
import json
from pathlib import Path


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def verify_case(report_path, iso):
    raw_report = Path(report_path).read_bytes()
    report = json.loads(raw_report)
    fixture_raw = Path(report['fixture_path']).read_bytes()
    fixture = json.loads(fixture_raw)
    check(digest(fixture_raw) == report['fixture_sha256'], 'Fixture hash mismatch')
    with Path(iso).open('rb') as source:
        source.seek(fixture['section_iso_offset'])
        b = source.read(fixture['section_size'])
    check(b.hex() == fixture['section_hex'] and digest(b) == fixture['section_sha256'], 'Source section mismatch')
    u = lambda at, width=4: int.from_bytes(b[at:at+width], 'big')
    count, start, size = u(24), u(28), u(32)
    check(u(20,2) == 9 and u(16)+20 == len(b), 'Section framing')
    check(u(40) == 2*count and u(64,2) == 250 and u(70) == 2500, 'Table sizes')
    stream = b[start:start+size]
    dictionary = b[u(66):u(66)+u(70)]
    fields, accum, cursor, field_start = [], bytearray(), 0, 0
    while cursor < len(stream):
        code = stream[cursor]
        cursor += 1
        if code > 5:
            slot = dictionary[(code-6)*10:(code-5)*10]
            check(0 in slot, 'Unterminated dictionary')
            emitted = slot[:slot.index(0)]
        elif code == 2:
            emitted = bytes([2])
        elif code == 1:
            check(cursor < size, 'Truncated literal')
            emitted = stream[cursor:cursor+1]
            cursor += 1
        elif code == 3:
            check(cursor < size, 'Truncated length')
            n = stream[cursor]
            cursor += 1
            check(0 < n <= size-cursor, 'Bad literal run')
            emitted = stream[cursor:cursor+n]
            cursor += n
        else:
            raise ValueError('Unknown compressed control')
        check(bool(emitted), 'Empty token')
        for position, value in enumerate(emitted):
            if value == 2:
                check(position == len(emitted)-1, 'Interior terminator')
                fields.append((bytes(accum), field_start, cursor))
                accum.clear()
                field_start = cursor
            else:
                check(value >= 32, 'Unknown text control')
                accum.append(value)
    check(not accum and field_start == size, 'Trailing unterminated field')
    metadata = b[u(36):u(36)+u(40)]
    check(count == len(report['records']), 'Record count')
    index, cursor, previous = 0, 0, b''
    decoded, reused = [], 0
    for ordinal in range(count):
        flags, prefix = metadata[2*ordinal:2*ordinal+2]
        check(flags & 32 == 0, 'Unknown flag')
        check(prefix <= len(previous)+1 and (ordinal != 0 or prefix == 0), 'Prefix bounds')
        check(ordinal % 16 != 0 or prefix == 0, 'Anchor reset')
        begin = cursor
        if prefix == len(previous)+1:
            name, name_end = previous, cursor
            reused += 1
        else:
            suffix, field_begin, name_end = fields[index]
            check(field_begin == cursor, 'Name boundary')
            name = previous[:prefix]+suffix
            cursor = name_end
            index += 1
        record_fields = [(name, begin, name_end)]
        for bit in range(8):
            if flags & (1 << bit):
                value, field_begin, field_end = fields[index]
                check(field_begin == cursor, 'Field boundary')
                record_fields.append((value, field_begin, field_end))
                cursor = field_end
                index += 1
        expected = report['records'][ordinal]
        check(expected['start'] == begin and expected['end'] == cursor, 'Record bounds')
        check(expected['metadata_hex'] == metadata[2*ordinal:2*ordinal+2].hex(), 'Metadata report')
        check(expected['prefix_bytes'] == prefix and expected['reuses_complete_name'] == (prefix == len(previous)+1), 'Prefix report')
        check([(f['raw_hex'],f['start'],f['end']) for f in expected['fields']] == [(v.hex(),p,q) for v,p,q in record_fields], 'Decoded fields differ')
        decoded.append((name,begin))
        previous = name
    check(index == len(fields) and cursor == size, 'Not all fields/bytes consumed')
    anchor_checks = []
    check(u(44) == (count+15)//16 and u(52) == u(44)*12, 'Anchor count')
    for i in range(u(44)):
        at = u(48)+12*i
        key = b[at:at+8].split(b'\0',1)[0]
        name, begin = decoded[i*16]
        check(u(at+8) == begin, 'Anchor byte offset')
        normalized = bytearray()
        for value in name:
            if value in (46,44,39):
                continue
            normalized.append(32 if value == 45 else value)
        key_matches = bytes(normalized[:8]) == key
        check(key_matches or any(x >= 127 for x in name[:16]+key), 'ASCII key mismatch')
        check(report['anchors'][i]['key_status'] == ('exact_byte_key' if key_matches else 'unresolved_character_mapping'), 'Anchor status differs')
        anchor_checks.append(key_matches)
    check(report['status'] == 'exact_byte_enumeration', 'Candidate did not complete')
    return {'member': fixture['member'], 'report_sha256': digest(raw_report), 'source_section_sha256': digest(b),
            'records': count, 'logical_fields': index+reused, 'encoded_fields': len(fields),
            'compressed_bytes': size, 'reused_names': reused, 'anchors': len(anchor_checks),
            'exact_key_anchors': sum(anchor_checks), 'unresolved_key_anchors': len(anchor_checks)-sum(anchor_checks),
            'source_reread': True}


def verify():
    freeze = json.loads(Path('work/poi-metadata-freeze-v30.json').read_text())
    for path, expected in freeze['hashes'].items():
        check(digest(Path(path).read_bytes()) == expected, 'Frozen hash changed: '+path)
    iso = json.loads(Path('outputs/name-reservation-v30/manifest.json').read_text())['iso']
    reports = ['outputs/poi-metadata-discovery-v30.json', 'outputs/poi-metadata-regression-v30.json', 'outputs/poi-metadata-reserved-v30.json']
    cases = [verify_case(path,iso) for path in reports]
    return {'status': 'pass', 'cases': cases, 'totals': {k:sum(c[k] for c in cases) for k in ['records','logical_fields','compressed_bytes','anchors','exact_key_anchors','unresolved_key_anchors','reused_names']},
            'limitations': 'Independent calculation and source check. Character-set interpretation, bit-7 meaning and external POI entity IDs are not established.'}


if __name__ == '__main__':
    result = verify()
    with Path('outputs/poi-metadata-verification-v30.json').open('x') as output:
        json.dump(result, output, indent=2, sort_keys=True)
    print(json.dumps(result))
