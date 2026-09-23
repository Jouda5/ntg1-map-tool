"""Independent v32 raw-source verifier. Imports no candidate parser/key code.

Reuses only the frozen independent v31 whole-stream token expander, then
reconstructs all records and keys directly from source sections.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from verify_poi_text import check, expand_fields, sha


MODES = ('v31', 'open_only', 'scoped', 'delete_selected', 'space_selected',
         'collapse_spaces', 'delete_both_parentheses')


def predict(name, mode):
    weights = {n: bytes([n]) for n in range(32, 127)}
    weights.update({n: b'' for n in (39, 44, 46)})
    weights[45] = b' '
    weights.update({n: bytes([224 + n - 48]) for n in range(48, 58)})
    weights.update({196: b'AE', 197: b'[', 214: b'OE', 220: b'UE'})
    if mode != 'v31':
        weights[40] = b' ' if mode == 'space_selected' else b''
    if mode not in ('v31', 'open_only'):
        weights.update({n: b'' if mode == 'delete_selected' else b' ' for n in (38, 47)})
    if mode == 'delete_both_parentheses':
        weights[41] = b''
    result, trace = b'', []
    for position, value in enumerate(name):
        if len(result) >= 8:
            break
        if value not in weights:
            return {'status': 'unknown_input_byte', 'position': position, 'byte': value}, []
        piece = weights[value]
        if mode == 'collapse_spaces' and piece == b' ' and result[-1:] == b' ':
            piece = b''
        trace.append((position, value, piece.hex(), len(result), min(8, len(result) + len(piece))))
        result += piece
    return {'key_hex': result[:8].ljust(8, b'\0').hex()}, trace


def rendering(raw):
    unknown = [{'position': i, 'byte': value} for i, value in enumerate(raw)
               if not (32 <= value < 127 or value in (196, 197, 214, 220))]
    text = ''.join(chr(value) if 32 <= value < 127 or value in (196, 197, 214, 220)
                   else '<%02X>' % value for value in raw)
    return {'text': None if unknown else text, 'escaped_display': text, 'unknown_bytes': unknown}


def verify_case(case, source):
    fixture_raw = Path(case['fixture_path']).read_bytes()
    check(sha(fixture_raw) == case['fixture_sha256'], 'Fixture changed')
    fixture = json.loads(fixture_raw)
    check(fixture['member'] == case['member'], 'Fixture identity')
    source.seek(fixture['section_iso_offset'])
    b = source.read(fixture['section_size'])
    check(b.hex() == fixture['section_hex'] and sha(b) == case['section_sha256'] ==
          fixture['section_sha256'], 'Source section changed')
    u = lambda p, n=4: int.from_bytes(b[p:p + n], 'big')
    check(u(16) + 20 == len(b) and u(20, 2) == 9, 'Section framing')
    count = u(24)
    check(u(40) == 2 * count and u(64, 2) == 250 and u(70) == 2500, 'Table counts')
    for p, n in ((u(28), u(32)), (u(36), u(40)), (u(48), u(52)), (u(66), u(70))):
        check(0 <= p <= len(b) and n <= len(b) - p, 'Table bounds')
    stream = b[u(28):u(28) + u(32)]
    fields = expand_fields(stream, b[u(66):u(66) + 2500])
    metadata = b[u(36):u(36) + u(40)]
    names, starts, ends, unknown_fields = [], [], [], []
    index, cursor, previous, logical, unknown = 0, 0, b'', 0, 0
    digest = hashlib.sha256()
    for ordinal in range(count):
        flags, prefix = metadata[2 * ordinal:2 * ordinal + 2]
        check(not flags & 32 and prefix <= len(previous) + 1, 'Metadata')
        check(ordinal % 16 != 0 or prefix == 0, 'Restart')
        start = cursor
        if prefix == len(previous) + 1:
            name, end = previous, cursor
        else:
            raw, at, end = fields[index]
            check(at == cursor, 'Name boundary')
            name = previous[:prefix] + raw
            index += 1
            cursor = end
        row_fields = [(name, start, end)]
        for bit in range(8):
            if flags & (1 << bit):
                raw, at, end = fields[index]
                check(at == cursor, 'Field boundary')
                row_fields.append((raw, at, end))
                index += 1
                cursor = end
        row = [ordinal, start, cursor, metadata[2 * ordinal:2 * ordinal + 2].hex(),
               [[raw.hex(), at, end] for raw, at, end in row_fields]]
        digest.update(json.dumps(row, separators=(',', ':')).encode() + b'\n')
        logical += len(row_fields)
        unknown += sum(bool(rendering(raw)['unknown_bytes']) for raw, _, _ in row_fields)
        for field_index, (raw, at, end) in enumerate(row_fields):
            unknown_bytes = rendering(raw)['unknown_bytes']
            if unknown_bytes:
                unknown_fields.append({'ordinal': ordinal, 'field_index': field_index,
                                       'raw_hex': raw.hex(), 'stream_range': [at, end],
                                       'unknown_bytes': unknown_bytes})
        names.append(name)
        starts.append(start)
        ends.append(cursor)
        previous = name
    check(index == len(fields) and cursor == len(stream), 'Stream remainder')
    check(case['records_sha256'] == digest.hexdigest(), 'Decoded fields/boundaries differ')
    check(case['unknown_fields'] == unknown_fields, 'Unknown display bytes differ')
    totals = {'records': count, 'fields': logical, 'compressed_bytes': cursor,
              'stream_size': len(stream), 'anchor_count': u(44), 'unknown_display_fields': unknown}
    for key, value in totals.items():
        check(case[key] == value, 'Reported count: ' + key)
    check(u(44) == (count + 15) // 16 and u(52) == 12 * u(44), 'Anchor counts')
    check(len(case['anchors']) == u(44), 'Report anchor count')
    counts, hits, failures = {mode: Counter() for mode in MODES}, Counter(), []
    for i, reported in enumerate(case['anchors']):
        at, ordinal = u(48) + 12 * i, 16 * i
        name, key, offset = names[ordinal], b[at:at + 8], u(at + 8)
        check(offset == starts[ordinal], 'Anchor stream offset')
        check(reported['source_offset'] == at and reported['stream_offset'] == offset and
              reported['source_iso_offset'] == fixture['section_iso_offset'] + at, 'Anchor address')
        check(reported['ordinal'] == ordinal and reported['name_hex'] == name.hex() and
              reported['key_hex'] == key.hex(), 'Anchor raw values')
        check(reported['record_stream_range'] == [starts[ordinal], ends[ordinal]], 'Record range')
        check(reported['display'] == rendering(name), 'Displayed name')
        for mode in MODES:
            prediction, trace = predict(name, mode)
            if 'key_hex' in prediction:
                prediction['status'] = 'exact' if prediction['key_hex'] == key.hex() else 'key_mismatch'
            check(reported['predictions'][mode] == prediction, 'Prediction: ' + mode)
            counts[mode][prediction['status']] += 1
            if mode == 'scoped':
                actual_trace = [(t['name_byte_index'], t['input_byte'], t['emitted_hex'],
                                 t['key_begin'], t['key_end']) for t in reported['trace']]
                check(actual_trace == trace, 'Contribution trace')
                hits.update('%02x' % t[1] for t in trace)
                if prediction['status'] != 'exact':
                    failures.append({'ordinal': ordinal, 'name_hex': name.hex(),
                                     'source_key_hex': key.hex(), 'prediction': prediction})
    check(case['informative_input_counts'] == dict(hits), 'Prefix coverage')
    check(case['mode_counts'] == counts, 'Mode totals')
    return dict(totals, member=case['member'], mode_counts=counts, failures=failures,
                informative_input_counts=dict(hits), source_reread=True)


def verify():
    freeze = json.loads(Path('work/poi-punctuation-freeze-v32.json').read_text())
    for path, expected in freeze['hashes'].items():
        check(sha(Path(path).read_bytes()) == expected, 'Frozen input changed: ' + path)
    manifest = json.loads(Path('outputs/name-key-fixtures-v32/manifest.json').read_text())
    check(manifest['verified_manifest_files'] == 9, 'Verified source admission')
    check(manifest['selection_sha256'] == freeze['hashes']['work/name-selection-v32.json'], 'Manifest selection')
    selection = json.loads(Path('work/name-selection-v32.json').read_text())
    cohorts = []
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery', 'regression', 'reserved'):
            path = Path(f'outputs/poi-punctuation-{cohort}-v32.json')
            report = json.loads(path.read_text())
            check(report['cohort'] == cohort and report['analysis'] == '0.32', 'Report identity')
            check(report['algorithm_sha256'] == freeze['hashes']['work/poi_punctuation_probe.py'], 'Algorithm hash')
            check(report['selection_sha256'] == freeze['hashes']['work/name-selection-v32.json'], 'Selection hash')
            for name, digest in report['dependencies_sha256'].items():
                check(digest == freeze['hashes']['work/' + name], 'Dependency hash')
            if cohort == 'regression':
                expected_paths = []
                for previous in ('discovery', 'reserved', 'regression'):
                    old = json.loads(Path(f'outputs/poi-text-{previous}-v31.json').read_text())
                    expected_paths.extend(c['fixture_path'] for c in old['cases'])
            else:
                expected_paths = ['outputs/name-key-fixtures-v32/' + r['member'] + '.json'
                                  for r in selection['members'] if r['cohort'] == cohort]
            check([c['fixture_path'] for c in report['cases']] == expected_paths, 'Cohort membership/order')
            cases = [verify_case(case, source) for case in report['cases']]
            totals = {k: sum(c[k] for c in cases) for k in report['totals']}
            modes = {mode: dict(sum((Counter(c['mode_counts'][mode]) for c in cases), Counter()))
                     for mode in MODES}
            check(report['totals'] == totals and report['mode_counts'] == modes, 'Cohort totals')
            cohorts.append(dict(cohort=cohort, cases=cases, totals=totals, mode_counts=modes,
                                report_sha256=sha(path.read_bytes())))
    return {'status': 'pass', 'cohorts': cohorts,
            'totals': {k: sum(c['totals'][k] for c in cohorts) for k in cohorts[0]['totals']},
            'limitations': 'Independent source/report verification, not complete collation or device validation.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists')
    result = verify()
    with args.output.open('x') as output:
        json.dump(result, output, indent=2, sort_keys=True)
    print(json.dumps({'status': result['status'], 'totals': result['totals']}))
