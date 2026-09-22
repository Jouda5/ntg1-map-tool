"""v30 POI byte-stream/metadata candidate; does not assign a character set.

Frozen v29 framing is reused, not edited. New evidence supports a field bitmap,
previous-name byte prefixes (including the terminator), and 16-record anchors.
Text above ASCII is preserved as bytes and visibly escaped. Bit 5 is unsupported.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from name_stream_probe import Unsupported, layout, require, sha


FIELD_BITS = [(0, 'postcode_candidate'), (1, 'locality_candidate'),
              (2, 'street_candidate'), (3, 'house_number_candidate'),
              (4, 'phone_candidate'), (6, 'brand_candidate'), (7, 'opaque_bit7')]


def display(raw):
    return ''.join(chr(v) if 32 <= v < 127 else f'<{v:02X}>' for v in raw)


def search_prefix(raw):
    # Only the source-observed ASCII punctuation rule, not a Unicode collation.
    return raw.translate(None, b".,'").replace(b'-', b' ')[:8]


def read_field(stream, tokens, start):
    cursor, data, events = start, bytearray(), []
    while cursor < len(stream):
        at, code = cursor, stream[cursor]
        cursor += 1
        if code >= 6:
            fragment, kind = tokens[code-6], 'dictionary'
            require(bool(fragment), 'Empty dictionary expansion', at)
        elif code == 2:
            fragment, kind = b'\x02', 'field_end'
        elif code == 1:
            require(cursor < len(stream), 'Truncated literal', at)
            fragment, kind = stream[cursor:cursor+1], 'literal'
            cursor += 1
        elif code == 3:
            require(cursor < len(stream), 'Truncated run length', at)
            length = stream[cursor]
            cursor += 1
            require(0 < length <= len(stream)-cursor, 'Invalid literal run', at)
            fragment, kind = stream[cursor:cursor+length], 'literal_run'
            cursor += length
        else:
            raise Unsupported(f'Unknown compressed control {code:02x}', at)
        require(2 not in fragment[:-1], 'Interior field terminator', at)
        ended = fragment.endswith(b'\x02')
        visible = fragment[:-1] if ended else fragment
        require(all(v >= 32 for v in visible), 'Unknown expanded control', at)
        data.extend(visible)
        events.append({'start': at, 'end': cursor, 'kind': kind, 'expanded_hex': fragment.hex()})
        if ended:
            return bytes(data), cursor, events
    raise Unsupported('Unterminated field', start)


def probe(fixture):
    l = layout(fixture)
    stream, metadata = l['stream'], bytes.fromhex(l['metadata_hex'])
    report = {'member': fixture['member'], 'section': fixture['section'],
              'section_sha256': fixture['section_sha256'], 'declared_records': l['count'],
              'encoded_offset': l['encoded_offset'], 'metadata_offset': l['metadata_offset'],
              'stream_size': len(stream), 'records': [], 'anchors': [],
              'metadata_histogram': dict(Counter(metadata[i:i+2].hex() for i in range(0,len(metadata),2))),
              'status': 'unsupported', 'limitations': 'Byte enumeration only. Character set, bit-7 meaning and external entity IDs are not decoded. Field labels are hypotheses.'}
    cursor, previous, ordinal, phase = 0, b'', 0, 'metadata'
    try:
        require(fixture['section'] == 'LOCAL POIS', 'Only LOCAL POIS supported')
        for ordinal in range(l['count']):
            flags, prefix = metadata[2*ordinal:2*ordinal+2]
            phase = 'metadata'
            require(flags & 0x20 == 0, 'Unsupported metadata bit 5', cursor)
            require((ordinal > 0 or prefix == 0) and prefix <= len(previous)+1,
                    'Prefix outside previous terminated name', cursor)
            require(ordinal % 16 != 0 or prefix == 0, 'Anchor record must reset prefix', cursor)
            start, fields = cursor, []
            repeat = prefix == len(previous)+1
            phase = 'name'
            if repeat:
                name, events = previous, []
            else:
                suffix, cursor, events = read_field(stream, l['tokens'], cursor)
                name = previous[:prefix]+suffix
            fields.append({'role': 'name', 'raw_hex': name.hex(), 'display': display(name),
                           'start': start, 'end': cursor, 'events': events})
            for bit, label in FIELD_BITS:
                if flags & (1 << bit):
                    phase, at = f'field_bit{bit}', cursor
                    raw, cursor, events = read_field(stream, l['tokens'], cursor)
                    fields.append({'role': label, 'raw_hex': raw.hex(), 'display': display(raw),
                                   'start': at, 'end': cursor, 'events': events})
            previous = name
            report['records'].append({'ordinal': ordinal, 'start': start, 'end': cursor,
                                      'metadata_hex': metadata[2*ordinal:2*ordinal+2].hex(),
                                      'metadata_section_offset': l['metadata_offset']+2*ordinal,
                                      'prefix_bytes': prefix, 'reuses_complete_name': repeat, 'fields': fields})
        phase = 'stream_end'
        require(cursor == len(stream), 'Trailing bytes after declared records', cursor)
        require(len(l['anchors']) == (l['count']+15)//16, 'Anchor count mismatch', cursor)
        for index, anchor in enumerate(l['anchors']):
            phase = 'anchor'
            record = report['records'][index*16]
            require(record['start'] == anchor['stream_offset'], 'Anchor misses sixteenth record', anchor['stream_offset'])
            key_slot = bytes.fromhex(anchor['key_hex'])
            key = key_slot.split(b'\0', 1)[0]
            require(key_slot == key.ljust(8, b'\0'), 'Unsupported anchor key padding', anchor['stream_offset'])
            name = bytes.fromhex(record['fields'][0]['raw_hex'])
            normalized = search_prefix(name)
            if normalized == key:
                key_status = 'exact_byte_key'
            elif any(v >= 127 for v in name[:16]+key):
                key_status = 'unresolved_character_mapping'
            else:
                raise Unsupported('ASCII anchor key mismatch', anchor['stream_offset'])
            report['anchors'].append(dict(anchor, ordinal=index*16, key_status=key_status,
                                          candidate_key_hex=normalized.hex()))
        report['status'] = 'exact_byte_enumeration'
    except Unsupported as error:
        at = l['metadata_offset']+2*ordinal if phase == 'metadata' else l['encoded_offset']+error.offset
        # Anchor failures retain their independent index address as well as cursor.
        report['failure'] = {'message': str(error), 'phase': phase, 'ordinal': ordinal,
                             'stream_cursor': error.offset, 'source_section_offset': at,
                             'source_iso_offset': fixture['section_iso_offset']+at,
                             'context_hex': stream[max(0,error.offset-8):error.offset+24].hex()}
    report['consumed_bytes'] = cursor
    report['complete_records'] = len(report['records'])
    report['field_count'] = sum(len(r['fields']) for r in report['records'])
    report['reused_names'] = sum(r['reuses_complete_name'] for r in report['records'])
    report['non_ascii_fields'] = sum(any(v >= 127 for v in bytes.fromhex(f['raw_hex'])) for r in report['records'] for f in r['fields'])
    report['unresolved_character_anchors'] = sum(a['key_status'] != 'exact_byte_key' for a in report['anchors'])
    report['unresolved_stream'] = None if report['status'] == 'exact_byte_enumeration' else {
        'start': report['records'][-1]['end'] if report['records'] else 0,
        'end': len(stream),
        'hex': stream[report['records'][-1]['end'] if report['records'] else 0:].hex()}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    raw = args.fixture.read_bytes()
    result = probe(json.loads(raw))
    result.update({'fixture_path': str(args.fixture), 'fixture_sha256': sha(raw),
                   'algorithm_sha256': sha(Path(__file__).read_bytes()),
                   'framing_sha256': sha(Path(__file__).with_name('name_stream_probe.py').read_bytes())})
    with args.output.open('x') as out:
        json.dump(result, out, indent=2, sort_keys=True)
    print(json.dumps({k: result[k] for k in ['member','status','complete_records','consumed_bytes','stream_size','field_count','reused_names','non_ascii_fields','unresolved_character_anchors']}))
    if 'failure' in result:
        print(json.dumps(result['failure']))


if __name__ == '__main__':
    main()
