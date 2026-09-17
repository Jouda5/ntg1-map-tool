"""Analysis 0.19: fixed rounding controls and independently checked reciprocal paths.

Reads existing verified-source fixtures, never writes a source image. Reports are
exploratory: the previously audited cohorts are not new held-out validation.
"""
import collections
import hashlib
import json
import math
from pathlib import Path

OUTPUT = Path('outputs')
INPUTS = ['local-summary-fixtures-v17.json', 'local-turn-fixtures-v18.json',
          'local-cost-formula-v18.json', 'local-cost-validation-v18.json',
          'local-path-validation-v16.json', 'cost-tables-v17.json',
          'reference-context-fixtures-v11.json']


def quantity(word):
    if not 0 <= word <= 0x7fff:
        raise ValueError('Quantity is not a u15')
    return (word & 0xfff) * 4 ** (word >> 12)


def interval(word, policy):
    value, step = quantity(word), 4 ** (word >> 12)
    if policy == 'floor':
        return value, value + step
    if policy == 'nearest':
        return value - step / 2, value + step / 2
    raise ValueError('Unsupported quantization policy')


def interval_match(value, word, policy):
    lo, hi = interval(word, policy)
    return lo <= value < hi


def disjoint(a, b, policy):
    alo, ahi = interval(a, policy)
    blo, bhi = interval(b, policy)
    return max(alo, blo) >= min(ahi, bhi)


def key(r):
    return r['member'], r['source'], r['target'], r['source_end'], r['target_end']


def reverse_key(r):
    return r['member'], r['target'], r['source'], r['target_end'], r['source_end']


def trace(start, end, source, target, incidence):
    """Topology only. Boundary exclusions match the prior local path tracer."""
    node, previous, visited, path = start, source, {start}, []
    while node != end:
        options = [(d, n) for d, n in incidence[node] if d != previous]
        if len(options) != 1:
            return {'status': 'branch' if options else 'dead_end', 'node': node,
                    'path': path, 'options': options}
        descriptor, following = options[0]
        if descriptor == target:
            return {'status': 'excluded_boundary', 'node': node, 'path': path}
        if following in visited:
            return {'status': 'cycle', 'node': node, 'path': path}
        path.append(descriptor)
        visited.add(following)
        previous, node = descriptor, following
    return {'status': 'forced', 'node': node, 'path': path}


def fingerprint(path):
    h = hashlib.sha256()
    with path.open('rb') as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b''):
            h.update(block)
    return {'path': str(path), 'bytes': path.stat().st_size, 'sha256': h.hexdigest()}


def main():
    provenance = [fingerprint(OUTPUT / name) for name in INPUTS]
    docs = {name: json.loads((OUTPUT / name).read_text()) for name in INPUTS[:-1]}
    source = docs[INPUTS[0]]['iso']
    for name, doc in docs.items():
        if name == 'cost-tables-v17.json':
            continue  # Table binding is independently checked below against v18 predictions.
        if doc.get('iso') != source or doc.get('verified_manifest_files') != 9:
            raise ValueError('Unverified or differing source: ' + name)
    rows = docs[INPUTS[0]]['records']
    turns = docs[INPUTS[1]]['records']
    by_key = {key(r): r for r in rows}
    if len(by_key) != len(rows):
        raise ValueError('Duplicate endpoint-specific fixture identity')
    turn_index = {(r['member'], r['source'], r['target']): r for r in turns}
    if len(turn_index) != len(turns) or len(turns) != len(rows):
        raise ValueError('Missing or ambiguous turn fixtures')
    tables = docs['cost-tables-v17.json']
    counts = collections.Counter()
    asymmetries, unpaired = [], []
    symmetric_examples = []
    for r in rows:
        reverse = by_key.get(reverse_key(r))
        if reverse is None:
            counts['directional_records_without_forced_reverse'] += 1
            unpaired.append(r)
            if r['prefix'][1] != r['reverse_prefix'][1]:
                counts['asymmetric_records_without_forced_reverse'] += 1
                asymmetries.append(r)
            continue
        if reverse['prefix'] != r['reverse_prefix']:
            raise ValueError('Reciprocal prefix disagreement')
        if key(r) >= key(reverse):
            continue
        a = [(e['descriptor'], e['forward']) for e in r['path']]
        b = [(e['descriptor'], not e['forward']) for e in reverse['path'][::-1]]
        if a != b:
            raise ValueError('Independently forced reciprocal geometry differs')
        counts['independently_forced_reciprocal_pairs'] += 1
        counts['paired_equal_cost'] += r['prefix'][1] == reverse['prefix'][1]
        counts['paired_equal_length'] += r['prefix'][2] == reverse['prefix'][2]
        if len(symmetric_examples) < 6:
            symmetric_examples.append(r)
    rounds = {'raw': lambda x: x, 'floor': math.floor,
              'nearest': lambda x: math.floor(x + 0.5), 'ceil': math.ceil}
    models = collections.defaultdict(collections.Counter)
    length_models = collections.defaultdict(collections.Counter)
    scalar_hist = collections.Counter()
    scalar_edges = {}
    baseline_failures = []
    for r in rows:
        t = turn_index[r['member'], r['source'], r['target']]
        if t['prefix'] != r['prefix'] or t['path_descriptors'] != [e['descriptor'] for e in r['path']]:
            raise ValueError('Turn fixture path mismatch')
        attrs = [r['source_fields']['attribute']] + t['attributes'] + [r['target_fields']['attribute']]
        factors = {tables['auxiliaryValues'][a & 7] for a in attrs}
        if len(factors) != 1:
            raise ValueError('Unsupported mixed auxiliary factors')
        factor = next(iter(factors))
        weights = [tables['primaryValues'][64*((a >> 10) & 7)+8*(a & 7)+((a >> 5) & 7)] for a in t['attributes']]
        length_sets = {name: [fn(x) for x in t['path_lengths']] for name, fn in rounds.items()}
        angle_sets = {name: [fn(abs(x)) for x in t['angles']] for name, fn in rounds.items()}
        actual = quantity(r['prefix'][1])
        for ln, lengths in length_sets.items():
            total_length = sum(lengths)
            lm = length_models[ln]
            lm['records'] += 1
            lm['floor_interval_matches'] += interval_match(total_length, r['prefix'][2], 'floor')
            lm['nearest_interval_matches'] += interval_match(total_length, r['prefix'][2], 'nearest')
            lm['absolute_error_sum'] += abs(quantity(r['prefix'][2])-total_length)
            for an, angles in angle_sets.items():
                components = [d*w for d, w in zip(lengths, weights)] + [angle*factor for angle in angles]
                for stage in ('raw', 'floor_components'):
                    prediction = sum(components) if stage == 'raw' else sum(math.floor(x) for x in components)
                    m = models[ln + '/' + an + '/' + stage]
                    m['records'] += 1
                    m['floor_interval_matches'] += interval_match(prediction, r['prefix'][1], 'floor')
                    m['nearest_interval_matches'] += interval_match(prediction, r['prefix'][1], 'nearest')
                    m['within_v18_tolerance'] += abs(actual-prediction) <= max(64, actual*.05)
                    m['absolute_error_sum'] += abs(actual-prediction)
                    if ln == an == stage == 'raw' and abs(actual-prediction) > max(64, actual*.05):
                        baseline_failures.append((r['member'], r['source'], r['target']))
        fields = r['path']
        present = [e for e in fields if e['payload'][0] & 0x4000]
        scalar_hist['paths'] += 1
        scalar_hist['paths_with_optional_scalar'] += bool(present)
        scalar_hist['interior_edge_traversals'] += len(fields)
        scalar_hist['scalar_present_traversals'] += len(present)
        scalar_hist['scalar_nonzero_traversals'] += sum(bool(e['payload'][1] & 0x7fff) for e in present)
        for e in present:
            scalar_edges[r['member'], e['descriptor']] = e
    scalar_values = collections.Counter(e['payload'][1] & 0x7fff for e in scalar_edges.values())
    scalar_hist['distinct_scalar_links'] = len(scalar_edges)
    scalar_hist['distinct_links_matching_raw_scalar_metres_within_2m_or_5pct'] = sum(
        abs((e['payload'][1] & 0x7fff)-e['chord_m']) <= max(2, e['chord_m']*.05)
        for e in scalar_edges.values())
    expected = {(r['member'], r['source'], r['target']) for r in docs['local-cost-formula-v18.json']['failures']}
    if set(baseline_failures) != expected:
        raise ValueError('Baseline fails to reproduce all v18 discrepancy identities')
    for model in list(models.values()) + list(length_models.values()):
        model['mean_absolute_error'] = model.pop('absolute_error_sum') / model['records']
    # Re-open the graph fixtures to establish reverse ambiguity independently.
    graph = json.loads((OUTPUT / INPUTS[-1]).read_text())
    if graph['iso'] != source or graph['verified_manifest_files'] != 9:
        raise ValueError('Graph provenance mismatch')
    grouped = collections.defaultdict(list)
    for r in unpaired:
        grouped[r['member']].append(r)
    asym_keys = {key(r) for r in asymmetries}
    reverse_details = []
    for f in graph['fixtures']:
        edges = {e['recordOffset']: e for e in f['lower']['edges']}
        points = f['lower']['points']
        incidence = collections.defaultdict(list)
        for descriptor, e in edges.items():
            incidence[e['from']].append((descriptor, e['to']))
            incidence[e['to']].append((descriptor, e['from']))
        for r in grouped[f['member']]:
            source_edge, target_edge = edges[r['source']], edges[r['target']]
            start = target_edge['to' if r['target_end'] else 'from']
            end = source_edge['to' if r['source_end'] else 'from']
            result = trace(start, end, r['target'], r['source'], incidence)
            counts['unpaired_reverse_' + result['status']] += 1
            if result['status'] == 'forced':
                raise ValueError('Missing forced reverse in input exporter')
            if key(r) not in asym_keys:
                continue
            counts['asymmetric_reverse_' + result['status']] += 1
            counts['asymmetric_reverse_branch_at_start'] += result['status'] == 'branch' and not result['path']
            a, b = r['prefix'][1], r['reverse_prefix'][1]
            counts['asymmetric_disjoint_floor_intervals'] += disjoint(a, b, 'floor')
            counts['asymmetric_disjoint_nearest_intervals'] += disjoint(a, b, 'nearest')
            descriptors = [r['source']] + [e['descriptor'] for e in r['path']] + [r['target']]
            option_descriptors = [d for d, _ in result.get('options', [])]
            selected = list(dict.fromkeys(descriptors + option_descriptors))
            node_ids = sorted({n for d in selected for n in (edges[d]['from'], edges[d]['to'])})
            reverse_details.append({'record': r, 'reverse_trace': result,
                'cost_difference': quantity(a)-quantity(b),
                'floor_intervals': [interval(a, 'floor'), interval(b, 'floor')],
                'edges': [edges[d] for d in selected],
                'points': {str(n): points[n] for n in node_ids}})
        print('Reverse graph check:', f['member'], flush=True)
    if len(reverse_details) != len(asymmetries):
        raise ValueError('Not every asymmetric record received graph context')
    freeze = {'iso': source, 'verified_manifest_files': 9, 'inputs': provenance,
        'asymmetric_records_with_reverse_branch_context': reverse_details,
        'symmetric_pair_examples': symmetric_examples,
        'discovery_cost_failures': docs['local-cost-formula-v18.json']['failures'],
        'fresh_regression_cost_failures': docs['local-cost-validation-v18.json']['failures'],
        'fresh_regression_length_failures': docs['local-path-validation-v16.json']['distance_outliers']}
    report = {'iso': source, 'verified_manifest_files': 9, 'inputs': provenance,
        'cohort': 'Previously used discovery/regression fixtures; no untouched validation in this analysis.',
        'counts': counts, 'rounding_controls': models, 'length_rounding_controls': length_models,
        'optional_scalar_inventory': scalar_hist,
        'optional_scalar_distinct_link_value_histogram': scalar_values,
        'baseline_discrepancies_reproduced': len(baseline_failures),
        'limitations': 'Controls compare existing node chords, not decoded vendor shapes. Source-exponent intervals do not select an exponent for new quantities. Reverse branches prevent claiming identical vendor paths. No cost semantics or production writer added.'}
    (OUTPUT / 'local-precision-fixtures-v19.json').write_text(json.dumps(freeze, separators=(',', ':'))+'\n')
    (OUTPUT / 'local-precision-validation-v19.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({'counts': counts, 'scalars': scalar_hist, 'baseline': models['raw/raw/raw'],
        'best_floor_control': max(models, key=lambda k: models[k]['floor_interval_matches']),
        'length_controls': length_models}, indent=2))


if __name__ == '__main__':
    main()
