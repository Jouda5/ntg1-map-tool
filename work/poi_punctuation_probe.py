"""Analysis 0.32: scoped POI search punctuation, separate from display text.

Preserves the frozen v31 decoder. Only '(' deletion and '&'/'/' spacing
are new candidate rules; ')' and other punctuation retain the old hypothesis,
not an assertion of validated coverage. This is not a complete search writer.
"""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

from name_stream_probe import layout, sha
from poi_text_probe import SEARCH, UnknownSearchByte, probe as text_probe


MODES = ('v31', 'open_only', 'scoped', 'delete_selected', 'space_selected',
         'collapse_spaces', 'delete_both_parentheses')
DEPENDENCIES = ('name_stream_probe.py', 'poi_metadata_probe.py', 'poi_text_probe.py')


def search_key(raw, mode='scoped'):
    """Return the eight-byte candidate and a trace in original name offsets.

    Negative controls remain executable. Unknown contributing bytes fail;
    bytes after eight output bytes cannot supply character-rule evidence.
    """
    if mode not in MODES:
        raise ValueError('Unknown punctuation mode: ' + mode)
    out, trace = bytearray(), []
    for i, value in enumerate(raw):
        if len(out) >= 8:
            break
        if value in b".,'":
            emitted, rule = b'', 'deleted_punctuation_v31'
        elif value == 40 and mode != 'v31':
            emitted = b' ' if mode == 'space_selected' else b''
            rule = 'opening_parenthesis'
        elif value in (38, 47) and mode not in ('v31', 'open_only'):
            emitted = b'' if mode == 'delete_selected' else b' '
            rule = 'ampersand_or_slash'
        elif value == 41 and mode == 'delete_both_parentheses':
            emitted, rule = b'', 'closing_parenthesis_control'
        elif value == 45:
            emitted, rule = b' ', 'hyphen_to_space_v31'
        elif 48 <= value <= 57:
            emitted, rule = bytes([value + 0xB0]), 'digit_weight_v31'
        elif value in SEARCH:
            emitted, rule = SEARCH[value], 'letter_weight_v31'
        elif 32 <= value < 127:
            emitted, rule = bytes([value]), 'ascii_identity_candidate'
        else:
            raise UnknownSearchByte(i, value)
        if mode == 'collapse_spaces' and emitted == b' ' and out.endswith(b' '):
            emitted, rule = b'', 'collapsed_space_control'
        begin = len(out)
        out.extend(emitted)
        trace.append({'name_byte_index': i, 'input_byte': value, 'rule': rule,
                      'emitted_hex': emitted.hex(), 'key_begin': begin,
                      'key_end': min(8, len(out))})
    return bytes(out[:8]).ljust(8, b'\0'), trace


def record_digest(records):
    """Bind every logical byte field and boundary without retaining token events."""
    digest = hashlib.sha256()
    for record in records:
        row = [record['ordinal'], record['start'], record['end'], record['metadata_hex'],
               [[f['raw_hex'], f['start'], f['end']] for f in record['fields']]]
        digest.update(json.dumps(row, separators=(',', ':')).encode() + b'\n')
    return digest.hexdigest()


def probe(fixture):
    parsed = text_probe(fixture)
    if (parsed['complete_records'] != parsed['declared_records'] or
            parsed['consumed_bytes'] != parsed['stream_size'] or
            (parsed['byte_status'] != 'exact_byte_enumeration' and
             parsed.get('failure', {}).get('phase') not in (None, 'anchor'))):
        raise ValueError('Incomplete byte grammar: ' + repr(parsed.get('failure')))
    table = layout(fixture)
    anchors, informative = [], Counter()
    for source in table['anchors']:
        ordinal = len(anchors) * 16
        record = parsed['records'][ordinal]
        if record['start'] != source['stream_offset'] or record['prefix_bytes'] != 0:
            raise ValueError('Anchor boundary mismatch')
        name = bytes.fromhex(record['fields'][0]['raw_hex'])
        predictions, trace = {}, []
        for mode in MODES:
            try:
                key, events = search_key(name, mode)
                predictions[mode] = {'key_hex': key.hex(),
                                     'status': 'exact' if key.hex() == source['key_hex'] else 'key_mismatch'}
                if mode == 'scoped':
                    trace = events
            except UnknownSearchByte as error:
                predictions[mode] = {'status': 'unknown_input_byte',
                                     'position': error.position, 'byte': error.value}
        for event in trace:
            informative[f"{event['input_byte']:02x}"] += 1
        anchors.append(dict(source, ordinal=ordinal, name_hex=name.hex(),
                            display=record['fields'][0]['rendering'],
                            source_iso_offset=fixture['section_iso_offset'] + source['source_offset'],
                            record_stream_range=[record['start'], record['end']],
                            predictions=predictions, trace=trace))
    return {'member': fixture['member'], 'section_sha256': fixture['section_sha256'],
            'records': parsed['complete_records'], 'fields': parsed['field_count'],
            'compressed_bytes': parsed['consumed_bytes'], 'stream_size': parsed['stream_size'],
            'records_sha256': record_digest(parsed['records']),
            'unknown_display_fields': len(parsed['unknown_text_fields']),
            'unknown_fields': [{k: f[k] for k in ('ordinal', 'field_index', 'raw_hex',
                                                 'stream_range', 'unknown_bytes')}
                               for f in parsed['unknown_text_fields']],
            'anchors': anchors, 'anchor_count': len(anchors),
            'informative_input_counts': dict(sorted(informative.items())),
            'mode_counts': {mode: dict(Counter(a['predictions'][mode]['status'] for a in anchors))
                            for mode in MODES}}


def fixture_paths(cohort):
    if cohort == 'regression':
        # All previous cohorts are reused data in this experiment.
        for old_cohort in ('discovery', 'reserved', 'regression'):
            report = json.loads(Path(f'outputs/poi-text-{old_cohort}-v31.json').read_text())
            yield from (Path(c['fixture_path']) for c in report['cases'])
    else:
        selection = json.loads(Path('work/name-selection-v32.json').read_text())
        yield from (Path('outputs/name-key-fixtures-v32', r['member'] + '.json')
                    for r in selection['members'] if r['cohort'] == cohort)


def run(cohort):
    cases = []
    for path in fixture_paths(cohort):
        raw = path.read_bytes()
        cases.append(dict(probe(json.loads(raw)), fixture_path=str(path), fixture_sha256=sha(raw)))
    return {'analysis': '0.32', 'cohort': cohort,
            'algorithm_sha256': sha(Path(__file__).read_bytes()),
            'dependencies_sha256': {name: sha(Path('work', name).read_bytes()) for name in DEPENDENCIES},
            'selection_sha256': sha(Path('work/name-selection-v32.json').read_bytes()),
            'cases': cases,
            'totals': {k: sum(c[k] for c in cases) for k in
                       ('records', 'fields', 'compressed_bytes', 'stream_size', 'anchor_count', 'unknown_display_fields')},
            'mode_counts': {mode: dict(sum((Counter(c['mode_counts'][mode]) for c in cases), Counter()))
                            for mode in MODES},
            'limitations': "POI anchors only. Closing parenthesis and complete collation remain unresolved. "
                           "Coverage counts refer to contributing prefixes, not synthetic or suffix coverage."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cohort', choices=('discovery', 'regression', 'reserved'))
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists')
    if args.cohort == 'reserved':
        freeze = json.loads(Path('work/poi-punctuation-freeze-v32.json').read_text())
        for path, digest in freeze['hashes'].items():
            if sha(Path(path).read_bytes()) != digest:
                raise ValueError('Frozen input changed: ' + path)
    report = run(args.cohort)
    with args.output.open('x') as output:
        json.dump(report, output, indent=2, sort_keys=True)
    print(json.dumps({k: report[k] for k in ('cohort', 'totals', 'mode_counts')}))


if __name__ == '__main__':
    main()
