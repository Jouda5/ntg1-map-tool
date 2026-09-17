"""v23 discovery: fixed pair-category candidate, without new path selection."""
import collections
import hashlib
import json
from pathlib import Path


def quantity(word):
    if not isinstance(word, int) or not 0 <= word <= 0x7fff:
        raise ValueError('Expected u15 quantity')
    return (word & 4095) * 4 ** (word >> 12)


def pair_factor(base, incoming, target, incident, auxiliary):
    if len(auxiliary) != 8 or min(auxiliary) < 0 or base < 0:
        raise ValueError('Invalid table or base')
    if len({r['descriptor'] for r in incident}) != len(incident) or len({r['local_descriptor'] for r in incident}) != len(incident):
        raise ValueError('Ambiguous incidence')
    if any(not 0 <= r['attribute'] <= 0xffffffff or r['local_descriptor'] < 0 for r in incident):
        raise ValueError('Invalid attribute or physical address')
    by_id = {r['descriptor']: r for r in incident}
    if incoming == target or incoming not in by_id or target not in by_id:
        raise ValueError('Missing distinct incoming and target')
    a, b = by_id[incoming], by_id[target]
    return max([base] + [auxiliary[((a['attribute'] & 7) + (r['attribute'] & 7)) // 2]
                        for r in incident if r['local_descriptor'] > b['local_descriptor']])


def score(value, word):
    actual, step = quantity(word), 4 ** (word >> 12)
    return {'matches': int(abs(actual-value) <= max(64, actual*.05)),
            'floor_interval_matches': int(actual <= value < actual+step),
            'nearest_interval_matches': int(actual-step/2 <= value < actual+step/2),
            'absolute_error_sum': abs(actual-value)}


def main():
    path = Path('outputs/junction-context-discovery-v22.json')
    blob = path.read_bytes(); d = json.loads(blob)
    tb = Path('outputs/cost-tables-v17.json').read_bytes(); aux = json.loads(tb)['auxiliaryValues']
    assert d['verified_manifest_files'] == 9 and aux == sorted(aux)
    # With a monotone auxiliary table, pair means cannot exceed the maximum
    # coefficient of their two inputs. Thus every possible change is within
    # v22's exhaustive destination-max changed set. Incoming is part of base.
    model = dict(d['models']['baseline'])
    model['absolute_error_sum'] = model.pop('mean_absolute_error') * model['records']
    counts = collections.Counter(); rows = []
    for r in d['changed']:
        factor = pair_factor(r['base_factor'], r['path_descriptors'][-1], r['target'], r['incident'], aux)
        incoming = next(i for i in r['incident'] if i['descriptor'] == r['path_descriptors'][-1])
        assert aux[incoming['attribute'] & 7] == r['base_factor']
        predicted = r['baseline'] + (factor-r['base_factor'])*r['last_angle_degrees']
        before, after = score(r['baseline'], r['prefix'][1]), score(predicted, r['prefix'][1])
        for k in before:
            model[k] += after[k]-before[k]
        changed, asymmetric = factor != r['base_factor'], r['reverse_cost_difference'] != 0
        counts['changed'] += changed; counts['asymmetric'] += asymmetric
        counts['asymmetry_selected'] += changed and asymmetric
        counts['changed_equal_reciprocal'] += changed and not asymmetric
        delta = predicted-r['baseline']
        # Conditional diagnostic only: the reciprocal vendor path is unknown.
        # Difference of the two source-exponent intervals under a shared-path
        # assumption, rather than equating two rounded stored values directly.
        f, rev = quantity(r['prefix'][1]), quantity(r['reverse_prefix'][1])
        fs, rs = 4**(r['prefix'][1] >> 12), 4**(r['reverse_prefix'][1] >> 12)
        overlap = f-rev-rs < delta < f-rev+fs
        if changed:
            counts['changed_shared_path_delta_floor_compatible'] += overlap
        rows.append(dict(r, pair_factor=factor, pair_prediction=predicted,
                         shared_path_delta_floor_compatible=overlap))
    model['mean_absolute_error'] = model.pop('absolute_error_sum') / model['records']
    out = {'iso':d['iso'], 'verified_manifest_files':9,
           'input_sha256':hashlib.sha256(blob).hexdigest(), 'table_sha256':hashlib.sha256(tb).hexdigest(),
           'baseline':d['models']['baseline'], 'v21':d['models']['ordered_summary_cap'],
           'pair_model':model, 'context_counts':counts, 'rows':rows,
           'limitations':'Discovery on existing cohorts. Complete change coverage follows from monotone auxiliary values and the prior exhaustive destination-max set. Order and maximum remain hypotheses; reciprocal delta diagnostics assume a shared vendor path that is not independently established.'}
    Path('outputs/junction-pair-discovery-v23.json').write_text(json.dumps(out,indent=2)+'\n')
    print('PAIR',model,'CONTEXT',dict(counts))


if __name__ == '__main__':
    main()
