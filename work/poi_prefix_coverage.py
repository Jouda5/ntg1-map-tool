"""v33 bounded prefix study; v32 parsing and evidence remain frozen.

Policies vary one unresolved punctuation rule at a time. No Unicode display
mapping is inferred. Output retains every baseline record digest and anchor,
plus alternative predictions and original-offset punctuation observations.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from name_stream_probe import sha
from poi_punctuation_probe import probe as baseline_probe, search_key as baseline_key
from poi_text_probe import UnknownSearchByte


POLICIES = ('v32', 'closing_delete', 'closing_space', 'closing_terminal_delete', 'opening_after_space',
            'opening_space', 'slash_identity', 'slash_delete')
DEPENDENCIES = ('name_stream_probe.py', 'poi_metadata_probe.py', 'poi_text_probe.py',
                'poi_punctuation_probe.py')


def classify(raw, position):
    value = raw[position]
    if value == 40:
        return ('opening_start' if position == 0 else
                'opening_after_space' if raw[position - 1] == 32 else 'opening_other')
    return {41: 'closing', 47: 'slash'}.get(value)


def predict(raw, policy='v32'):
    if policy not in POLICIES:
        raise ValueError('Unknown policy: ' + policy)
    output, observations = bytearray(), []
    for position, value in enumerate(raw):
        if len(output) >= 8:
            break
        context = classify(raw, position)
        if context:
            observations.append({'position': position, 'byte': value, 'context': context,
                                 'output_position': len(output)})
        if value == 41 and policy in ('closing_delete', 'closing_space'):
            emitted = b'' if policy == 'closing_delete' else b' '
        elif value == 41 and policy == 'closing_terminal_delete' and not raw[position + 1:].strip(b' '):
            emitted = b''
        elif value == 40 and policy == 'opening_space':
            emitted = b' '
        elif value == 40 and policy == 'opening_after_space' and (position == 0 or raw[position - 1] != 32):
            emitted = b'('
        elif value == 47 and policy in ('slash_identity', 'slash_delete'):
            emitted = b'/' if policy == 'slash_identity' else b''
        else:
            try:
                _, trace = baseline_key(bytes([value]))
            except UnknownSearchByte:
                return {'status': 'unknown_input_byte', 'position': position, 'byte': value}, observations
            emitted = bytes.fromhex(trace[0]['emitted_hex'])
        output.extend(emitted)
    return {'key_hex': bytes(output[:8]).ljust(8, b'\0').hex()}, observations


def analyze_anchor(anchor):
    raw = bytes.fromhex(anchor['name_hex'])
    predictions, observations = {}, {}
    for policy in POLICIES:
        prediction, observed = predict(raw, policy)
        if 'key_hex' in prediction:
            prediction['status'] = 'exact' if prediction['key_hex'] == anchor['key_hex'] else 'key_mismatch'
        predictions[policy], observations[policy] = prediction, observed
    return {'predictions': predictions, 'observations': observations,
            'all_target_positions': [{'position': i, 'byte': value, 'context': classify(raw, i)}
                                     for i, value in enumerate(raw) if value in (40, 41, 47)]}


def summarize(anchors):
    counts = {p: Counter() for p in POLICIES}
    coverage = {p: {'traversed': Counter(), 'exact': Counter()} for p in POLICIES}
    for anchor in anchors:
        row = anchor['prefix_study']
        for policy in POLICIES:
            status = row['predictions'][policy]['status']
            counts[policy][status] += 1
            for item in row['observations'][policy]:
                coverage[policy]['traversed'][item['context']] += 1
                if status == 'exact':
                    coverage[policy]['exact'][item['context']] += 1
    return {'policy_counts': counts, 'coverage': coverage}


def paths(cohort):
    if cohort == 'regression':
        for old in ('discovery', 'regression', 'reserved'):
            report = json.loads(Path(f'outputs/poi-punctuation-{old}-v32.json').read_text())
            yield from (Path(c['fixture_path']) for c in report['cases'])
    else:
        selection = json.loads(Path('work/name-selection-v33.json').read_text())
        yield from (Path('outputs/name-key-fixtures-v33', r['member'] + '.json')
                    for r in selection['members'] if r['cohort'] == cohort)


def run(cohort):
    cases = []
    for path in paths(cohort):
        raw = path.read_bytes()
        case = baseline_probe(json.loads(raw))
        case.update(fixture_path=str(path), fixture_sha256=sha(raw))
        for anchor in case['anchors']:
            anchor['prefix_study'] = analyze_anchor(anchor)
        case.update(summarize(case['anchors']))
        cases.append(case)
    return {'analysis': '0.33', 'cohort': cohort, 'cases': cases,
            'algorithm_sha256': sha(Path(__file__).read_bytes()),
            'selection_sha256': sha(Path('work/name-selection-v33.json').read_bytes()),
            'dependencies_sha256': {p: sha(Path('work', p).read_bytes()) for p in DEPENDENCIES},
            'totals': {k: sum(c[k] for c in cases) for k in
                       ('records', 'fields', 'compressed_bytes', 'stream_size', 'anchor_count', 'unknown_display_fields')},
            **summarize(a for c in cases for a in c['anchors'])}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cohort', choices=('discovery', 'reserved', 'regression'))
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists')
    if args.cohort == 'reserved':
        freeze = json.loads(Path('work/poi-prefix-freeze-v33.json').read_text())
        for path, digest in freeze['hashes'].items():
            if sha(Path(path).read_bytes()) != digest:
                raise ValueError('Frozen input changed: ' + path)
    result = run(args.cohort)
    with args.output.open('x') as out:
        json.dump(result, out, indent=2, sort_keys=True)
    print(json.dumps({k: result[k] for k in ('cohort', 'totals', 'policy_counts', 'coverage')}))
