"""Independent whole-stream expansion of the v29 Vatican POI evidence.

Does not import name_stream_probe. Re-reads the source section, then expands the
whole stream before grouping by the metadata bitmap (rather than parsing fields
on demand). This verifies a calculation, not general text or entity semantics.
"""
import hashlib
import json
from pathlib import Path


def check(condition, message):
    if not condition:
        raise ValueError(message)


def verify():
    freeze = json.loads(Path('work/name-grammar-freeze-v29.json').read_text())
    for path, expected in freeze['hashes'].items():
        check(hashlib.sha256(Path(path).read_bytes()).hexdigest() == expected, f'Frozen hash changed: {path}')
    root = Path('outputs/name-fixtures-v29')
    manifest = json.loads((root/'manifest.json').read_text())
    fixture_raw = (root/'ED722_VA01_1.xac.pois.json').read_bytes()
    fixture = json.loads(fixture_raw)
    report = json.loads(Path('outputs/name-discovery-v29.json').read_text())
    check(hashlib.sha256(fixture_raw).hexdigest() == report['fixture_sha256'], 'Fixture provenance mismatch')
    with Path(manifest['iso']).open('rb') as source:
        source.seek(fixture['section_iso_offset'])
        section = source.read(fixture['section_size'])
    check(section.hex() == fixture['section_hex'], 'Source section changed')
    check(hashlib.sha256(section).hexdigest() == fixture['section_sha256'], 'Source hash mismatch')
    def word(at):
        return int.from_bytes(section[at:at+4], 'big')
    count = word(24)
    stream = section[word(28):word(28)+word(32)]
    metadata = section[word(36):word(36)+word(40)]
    dictionary = section[word(66):word(66)+word(70)]
    expanded, origins, ends = bytearray(), [], []
    i = 0
    while i < len(stream):
        begin, code = i, stream[i]
        i += 1
        if code > 5:
            slot = dictionary[(code-6)*10:(code-5)*10]
            check(0 in slot, 'No dictionary terminator')
            data = slot[:slot.index(0)]
        elif code == 1:
            check(i < len(stream), 'Truncated literal')
            data = stream[i:i+1]
            i += 1
        elif code == 3:
            check(i < len(stream), 'Missing run length')
            n = stream[i]
            i += 1
            check(0 < n <= len(stream)-i, 'Invalid run length')
            data = stream[i:i+n]
            i += n
        else:
            check(code == 2, 'Unknown control')
            data = bytes([2])
        expanded.extend(data)
        origins.extend([begin]*len(data))
        ends.extend([i]*len(data))
    check(expanded[-1:] == b'\x02', 'No final terminator')
    fields = bytes(expanded).split(b'\x02')[:-1]
    check(len(metadata) == 2*count and len(report['records']) == count, 'Count mismatch')
    current, expanded_offset, record_starts = 0, 0, []
    for ordinal in range(count):
        flags, extra = metadata[2*ordinal:2*ordinal+2]
        check(extra == 0 and flags & ~0x17 == 0, 'Unknown metadata')
        n = 1+sum(bool(flags & (1 << bit)) for bit in range(8))
        group = fields[current:current+n]
        expected = report['records'][ordinal]
        check([x.decode('ascii') for x in group] == [f['text'] for f in expected['fields']], 'Text mismatch')
        record_starts.append(origins[expanded_offset])
        check(expected['start'] == origins[expanded_offset], 'Start mismatch')
        expanded_offset += sum(len(x)+1 for x in group)
        check(expected['end'] == ends[expanded_offset-1], 'End mismatch')
        current += n
    check(current == len(fields) and expanded_offset == len(expanded), 'Field grouping mismatch')
    for p in range(word(48), word(48)+word(52), 12):
        key = section[p:p+8].split(b'\0')[0]
        at = int.from_bytes(section[p+8:p+12], 'big')
        ordinal = record_starts.index(at)
        check(report['records'][ordinal]['fields'][0]['text'].encode('ascii').startswith(key), 'Anchor mismatch')
    # An intentionally naive decoder must not accidentally pass the literal-run case.
    naive = b''.join(dictionary[(c-6)*10:(c-5)*10].split(b'\0')[0] if c >= 6 else bytes([c]) for c in stream)
    check(naive != expanded and b'CORTILE DEL BELVEDERE' not in naive, 'Negative control did not discriminate')
    return {'status': 'pass', 'source_section_sha256': fixture['section_sha256'],
            'records': count, 'fields': len(fields), 'compressed_bytes': len(stream),
            'expanded_bytes': len(expanded), 'record_starts': record_starts,
            'source_reread': True, 'naive_expansion_rejected': True,
            'limitations': 'Independent implementation of the same bounded candidate. No reserved-table success or POI entity-ID verification.'}


if __name__ == '__main__':
    result = verify()
    with Path('outputs/name-verification-v29.json').open('x') as output:
        json.dump(result, output, indent=2, sort_keys=True)
    print(json.dumps(result))
