"""Bounded v29 LOCAL POIS text candidate. Not a production street/name decoder.

All offsets are section-relative unless explicitly labelled stream-relative.
Unsupported controls, flags and character sets fail closed. Source bytes are
retained, including the unconsumed suffix on a failed reserved-table trial.
"""
import argparse
import hashlib
import json
from pathlib import Path


class Unsupported(ValueError):
    def __init__(self, message, offset=0):
        super().__init__(message)
        self.offset = offset


def require(condition, message, offset=0):
    if not condition:
        raise Unsupported(message, offset)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def layout(fixture):
    b = bytes.fromhex(fixture['section_hex'])
    require(sha(b) == fixture['section_sha256'], 'Fixture hash mismatch')
    require(len(b) == fixture['section_size'] and len(b) >= 88, 'Section size mismatch')
    require(int.from_bytes(b[16:20], 'big') + 20 == len(b), 'Section framing mismatch')
    street = fixture['section'] == 'ZE-NAMEN'
    require(street or fixture['section'] == 'LOCAL POIS', 'Unsupported section')

    def u(p, n=4):
        require(p >= 0 and p+n <= len(b), 'Header read out of bounds', p)
        return int.from_bytes(b[p:p+n], 'big')

    require(u(20, 2) == (2 if street else 9), 'Unsupported version')

    def region(offset_field, size_field):
        start, size = u(offset_field+20), u(size_field+20)
        require(20 <= start <= len(b) and size <= len(b)-start, 'Region out of bounds', start)
        return start, b[start:start+size]

    dictionary_offset, dictionary = region(32 if street else 46, 36 if street else 50)
    encoded_offset, stream = region(44 if street else 8, 48 if street else 12)
    anchor_offset, raw_anchors = region(8 if street else 28, 12 if street else 32)
    metadata_offset, metadata = region(20 if street else 16, 24 if street else 20)
    count = u(36 if street else 24)
    require(count == fixture['declared_names'], 'Declared count mismatch')
    require(u(48 if street else 64, 4 if street else 2) == 250 and len(dictionary) == 2500, 'Unsupported dictionary')
    require(len(raw_anchors) == 12*u(24 if street else 44), 'Anchor count mismatch')
    require(len(metadata) == count*2, 'Unsupported metadata stride')
    spans = sorted((p, p+len(v)) for p, v in [(dictionary_offset, dictionary), (encoded_offset, stream), (anchor_offset, raw_anchors), (metadata_offset, metadata)])
    require(all(a[1] <= c[0] for a, c in zip(spans, spans[1:])), 'Overlapping regions')
    tokens = []
    for i in range(250):
        slot = dictionary[i*10:(i+1)*10]
        require(0 in slot, 'Unterminated dictionary slot', dictionary_offset+i*10)
        tokens.append(slot.split(b'\0', 1)[0])
    anchors = []
    for i in range(0, len(raw_anchors), 12):
        offset = int.from_bytes(raw_anchors[i+8:i+12], 'big')
        require(offset < len(stream), 'Anchor outside stream', anchor_offset+i)
        anchors.append({'source_offset': anchor_offset+i, 'key_hex': raw_anchors[i:i+8].hex(), 'stream_offset': offset})
    return {'count': count, 'dictionary_offset': dictionary_offset,
            'dictionary_slots_hex': [dictionary[i:i+10].hex() for i in range(0, 2500, 10)],
            'tokens': tokens, 'encoded_offset': encoded_offset, 'stream': stream,
            'metadata_offset': metadata_offset, 'metadata_hex': metadata.hex(), 'anchors': anchors}


def field(stream, tokens, start):
    """Return printable ASCII field, exclusive compressed end, and token events."""
    p, text, events = start, bytearray(), []
    while p < len(stream):
        at, code = p, stream[p]
        p += 1
        if code == 1:
            require(p < len(stream), 'Truncated literal byte', at)
            fragment = stream[p:p+1]
            p += 1
            kind = 'literal_byte'
        elif code == 3:
            require(p < len(stream), 'Truncated literal length', at)
            length = stream[p]
            p += 1
            require(length > 0 and length <= len(stream)-p, 'Invalid literal run length', at)
            fragment = stream[p:p+length]
            p += length
            kind = 'literal_run'
        elif code == 2:
            fragment, kind = b'\x02', 'field_end'
        elif code >= 6:
            fragment, kind = tokens[code-6], 'dictionary'
            require(bool(fragment), 'Empty dictionary expansion', at)
        else:
            raise Unsupported(f'Unknown compressed control 0x{code:02x}', at)
        require(2 not in fragment[:-1], 'Field end inside fragment', at)
        ended = fragment.endswith(b'\x02')
        visible = fragment[:-1] if ended else fragment
        require(all(32 <= v < 127 for v in visible), 'Unsupported text/control byte', at)
        text.extend(visible)
        events.append({'start': at, 'end': p, 'kind': kind, 'expanded_hex': fragment.hex()})
        if ended:
            return text.decode('ascii'), p, events
    raise Unsupported('Unterminated field', start)


def probe(fixture):
    l = layout(fixture)
    report = {k: v for k, v in l.items() if k not in ('tokens', 'stream')}
    report.update({'member': fixture['member'], 'section': fixture['section'],
                   'section_sha256': fixture['section_sha256'], 'records': [], 'status': 'unsupported',
                   'stream_hex': l['stream'].hex(), 'stream_size': len(l['stream']),
                   'limitations': 'ASCII LOCAL POIS candidate only. Record ordinals are not yet verified entity IDs; field labels are hypotheses. No street prefix or general character-set rule.'})
    p = 0
    try:
        require(fixture['section'] == 'LOCAL POIS', 'Street grammar not established')
        metadata = bytes.fromhex(l['metadata_hex'])
        for ordinal in range(l['count']):
            flags, extra = metadata[ordinal*2:ordinal*2+2]
            require(extra == 0 and flags & ~0x17 == 0, f'Unknown record metadata {flags:02x}{extra:02x}', p)
            start, fields = p, []
            for label in ['name'] + [label for bit, label in [(0, 'postcode'), (1, 'locality'), (2, 'street'), (4, 'phone')] if flags & (1 << bit)]:
                at = p
                value, p, events = field(l['stream'], l['tokens'], p)
                fields.append({'label_hypothesis': label, 'text': value, 'start': at, 'end': p, 'events': events})
            report['records'].append({'ordinal': ordinal, 'metadata_hex': metadata[ordinal*2:ordinal*2+2].hex(), 'start': start, 'end': p, 'fields': fields})
        require(p == len(l['stream']), 'Unconsumed stream after declared records', p)
        starts = {r['start']: r for r in report['records']}
        for anchor in l['anchors']:
            require(anchor['stream_offset'] in starts, 'Anchor misses record start', anchor['stream_offset'])
            record = starts[anchor['stream_offset']]
            key = bytes.fromhex(anchor['key_hex']).split(b'\0', 1)[0]
            require(record['fields'][0]['text'].encode('ascii').startswith(key), 'Anchor text mismatch', anchor['stream_offset'])
            anchor['record_ordinal'] = record['ordinal']
        report['status'] = 'candidate_exact'
    except Unsupported as error:
        report['failure'] = {'message': str(error), 'stream_offset': error.offset,
                             'section_offset': l['encoded_offset']+error.offset,
                             'iso_offset': fixture['section_iso_offset']+l['encoded_offset']+error.offset,
                             'context_hex': l['stream'][max(0,error.offset-8):error.offset+24].hex()}
    report['consumed_bytes'] = p
    report['unresolved_range'] = None if report['status'] == 'candidate_exact' else {
        'stream_start': p, 'stream_end': len(l['stream']), 'hex': l['stream'][p:].hex()}
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    raw = args.fixture.read_bytes()
    report = probe(json.loads(raw))
    report.update({'fixture_sha256': sha(raw), 'algorithm_sha256': sha(Path(__file__).read_bytes())})
    with args.output.open('x') as output:
        json.dump(report, output, indent=2, sort_keys=True)
    print(json.dumps({k: report[k] for k in ['member', 'status', 'count', 'consumed_bytes', 'stream_size']}))
    if 'failure' in report:
        print(json.dumps(report['failure']))


if __name__ == '__main__':
    main()
