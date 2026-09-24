"""Independent v33 source verification; imports no candidate code.

Frozen v32 verification checks raw ISO fields, record digests and anchor names.
This layer independently checks all punctuation policies and coverage, including
terminal-only deletion as a rival to unconditional closing-parenthesis deletion.
"""
import argparse
import json
from collections import Counter
from pathlib import Path

from verify_poi_punctuation import verify_case
from verify_poi_text import check, sha


POLICIES = ('v32', 'closing_delete', 'closing_space', 'closing_terminal_delete',
            'opening_after_space', 'opening_space', 'slash_identity', 'slash_delete')


def independent(name, policy):
    table = {value: bytes([value]) for value in range(32, 127)}
    table.update({39: b'', 40: b'', 44: b'', 46: b'', 38: b' ', 45: b' ', 47: b' ',
                  196: b'AE', 197: b'[', 214: b'OE', 220: b'UE'})
    table.update({value: bytes([value + 176]) for value in range(48, 58)})
    if policy == 'closing_delete':
        table[41] = b''
    if policy == 'closing_space':
        table[41] = b' '
    if policy == 'opening_space':
        table[40] = b' '
    if policy == 'slash_identity':
        table[47] = b'/'
    if policy == 'slash_delete':
        table[47] = b''
    result, observations, all_positions = b'', [], []
    for i, value in enumerate(name):
        context = None
        if value == 40:
            context = 'opening_start' if i == 0 else ('opening_after_space' if name[i - 1] == 32 else 'opening_other')
        elif value in (41, 47):
            context = 'closing' if value == 41 else 'slash'
        if context:
            all_positions.append({'position': i, 'byte': value, 'context': context})
    prediction = None
    for i, value in enumerate(name):
        if len(result) >= 8:
            break
        target = next((p for p in all_positions if p['position'] == i), None)
        if target:
            observations.append(dict(target, output_position=len(result)))
        if value not in table:
            prediction = {'status': 'unknown_input_byte', 'position': i, 'byte': value}
            break
        piece = table[value]
        if policy == 'opening_after_space' and value == 40 and (i == 0 or name[i - 1] != 32):
            piece = b'('
        if policy == 'closing_terminal_delete' and value == 41 and all(v == 32 for v in name[i + 1:]):
            piece = b''
        result += piece
    if prediction is None:
        prediction = {'key_hex': result[:8].ljust(8, b'\0').hex()}
    return prediction, observations, all_positions


def verify_study(anchors):
    counts = {p: Counter() for p in POLICIES}
    coverage = {p: {'traversed': Counter(), 'exact': Counter()} for p in POLICIES}
    for anchor in anchors:
        row = anchor['prefix_study']
        check(set(row['predictions']) == set(POLICIES) == set(row['observations']), 'Policy set')
        name = bytes.fromhex(anchor['name_hex'])
        for policy in POLICIES:
            prediction, observations, all_positions = independent(name, policy)
            if 'key_hex' in prediction:
                prediction['status'] = 'exact' if prediction['key_hex'] == anchor['key_hex'] else 'key_mismatch'
            check(row['predictions'][policy] == prediction, 'Policy prediction: ' + policy)
            check(row['observations'][policy] == observations, 'Policy observations: ' + policy)
            check(row['all_target_positions'] == all_positions, 'Target inventory')
            counts[policy][prediction['status']] += 1
            for observation in observations:
                context = observation['context']
                coverage[policy]['traversed'][context] += 1
                if prediction['status'] == 'exact':
                    coverage[policy]['exact'][context] += 1
    return {'policy_counts': counts, 'coverage': coverage}


def verify():
    freeze = json.loads(Path('work/poi-prefix-freeze-v33.json').read_text())
    for path, digest in freeze['hashes'].items():
        check(sha(Path(path).read_bytes()) == digest, 'Frozen input changed: ' + path)
    manifest = json.loads(Path('outputs/name-key-fixtures-v33/manifest.json').read_text())
    check(manifest['verified_manifest_files'] == 9, 'Source admission')
    check(manifest['selection_sha256'] == freeze['hashes']['work/name-selection-v33.json'], 'Manifest selection')
    selection = json.loads(Path('work/name-selection-v33.json').read_text())
    cohorts = []
    with Path(manifest['iso']).open('rb') as source:
        for cohort in ('discovery', 'regression', 'reserved'):
            path = Path(f'outputs/poi-prefix-{cohort}-v33.json')
            report = json.loads(path.read_text())
            check(report['cohort'] == cohort and report['analysis'] == '0.33', 'Report identity')
            check(report['algorithm_sha256'] == freeze['hashes']['work/poi_prefix_coverage.py'], 'Algorithm')
            check(report['selection_sha256'] == freeze['hashes']['work/name-selection-v33.json'], 'Selection')
            for name, digest in report['dependencies_sha256'].items():
                check(digest == freeze['hashes']['work/' + name], 'Dependency')
            if cohort == 'regression':
                expected = []
                for old in ('discovery', 'regression', 'reserved'):
                    previous = json.loads(Path(f'outputs/poi-punctuation-{old}-v32.json').read_text())
                    expected.extend(c['fixture_path'] for c in previous['cases'])
            else:
                expected = ['outputs/name-key-fixtures-v33/' + r['member'] + '.json'
                            for r in selection['members'] if r['cohort'] == cohort]
            check([c['fixture_path'] for c in report['cases']] == expected, 'Cohort membership/order')
            cases = []
            for case in report['cases']:
                checked = verify_case(case, source)
                study = verify_study(case['anchors'])
                for key, value in study.items():
                    check(case[key] == value, 'Case ' + key)
                failures = [{'ordinal': a['ordinal'], 'name_hex': a['name_hex'], 'key_hex': a['key_hex'],
                             'source_iso_offset': a['source_iso_offset'],
                             'prediction': a['prefix_study']['predictions'][freeze['selected_policy']]}
                            for a in case['anchors']
                            if a['prefix_study']['predictions'][freeze['selected_policy']]['status'] != 'exact']
                cases.append(dict(checked, **study, selected_policy_failures=failures))
            totals = {key: sum(c[key] for c in cases) for key in report['totals']}
            check(report['totals'] == totals, 'Totals')
            study = verify_study(a for c in report['cases'] for a in c['anchors'])
            for key, value in study.items():
                check(report[key] == value, 'Cohort ' + key)
            cohorts.append(dict(cohort=cohort, cases=cases, totals=totals, **study,
                                report_sha256=sha(path.read_bytes())))
    return {'status': 'pass', 'selected_policy': freeze['selected_policy'], 'cohorts': cohorts,
            'totals': {key: sum(c['totals'][key] for c in cohorts) for key in cohorts[0]['totals']},
            'limitations': 'Checks source and calculations; a candidate match without contributing target bytes is not character validation.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Output exists')
    result = verify()
    with args.output.open('x') as out:
        json.dump(result, out, indent=2, sort_keys=True)
    print(json.dumps({k: result[k] for k in ('status', 'selected_policy', 'totals')}))
