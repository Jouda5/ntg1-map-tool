"""Bounded v27 native-unit arithmetic controls on retained physical cases.

No constants, coordinates or policies are selected per case. This is a reused
regression screen, not a recovered vendor algorithm or fresh validation.
"""
import hashlib
import itertools
import json
import math
from pathlib import Path


VECTORS = ('raw', 'magnitude_floor', 'magnitude_nearest', 'magnitude_ceil')
ROUNDS = {'floor': math.floor, 'nearest': lambda x: math.floor(x + .5), 'ceil': math.ceil}
SIGNED_ROUNDS = dict(ROUNDS, trunc=math.trunc, biased_trunc=lambda x: math.trunc(x + .5))


def circular(a, b):
    return abs((b - a + 180) % 360 - 180)


def native_vectors(points):
    return [((b[0] - a[0]) * (125 / 81) * math.cos(math.radians((a[1] + b[1]) / 2 * 9e-6)),
             b[1] - a[1]) for a, b in zip(points, points[1:])]


def convert(vectors, mode):
    if mode == 'raw':
        return vectors
    fn = ROUNDS[mode[len('magnitude_'):]]
    return [(math.copysign(fn(abs(x)), x), y) for x, y in vectors]


def lengths(vectors):
    ns = [math.hypot(x, y) for x, y in vectors[1:-1]]
    return {stage + '_' + name: (sum(fn(v) for v in ns) if stage == 'edge' else fn(math.fsum(ns)))
            for stage in ('edge', 'final') for name, fn in ROUNDS.items()}


def discrete_headings(vectors, origin, signed, rule):
    angles = [math.degrees(math.atan2(y, x) if origin == 'east' else math.atan2(x, y))
              for x, y in vectors]
    if not signed:
        angles = [a % 360 for a in angles]
    return [SIGNED_ROUNDS[rule](a) % 360 for a in angles]


def angles(vectors):
    if any(x == y == 0 for x, y in vectors):
        return {}, 'Zero vector has no heading'
    base = [math.degrees(math.atan2(y, x)) % 360 for x, y in vectors]
    turns = [circular(a, b) for a, b in zip(base, base[1:])]
    out = {'continuous/' + stage + '_' + name:
           (sum(fn(v) for v in turns) if stage == 'turn' else fn(math.fsum(turns)))
           for stage in ('turn', 'final') for name, fn in ROUNDS.items()}
    for origin in ('east', 'north'):
        for signed in (False, True):
            for rule in (SIGNED_ROUNDS if signed else ROUNDS):
                hs = discrete_headings(vectors, origin, signed, rule)
                key = origin + '/' + ('signed_' if signed else 'unsigned_') + rule
                out[key] = sum(circular(a, b) for a, b in zip(hs, hs[1:]))
    return out, None


def heading_envelope(vectors):
    """Exact DP extremum over independent floor-or-ceil heading choices.

    Cardinal axis changes, signed wrapping, truncation and ordinary nearest
    rounding convert back into these choices. Biased truncation of a negative
    angle (int(angle + 0.5)) is deliberately excluded: it can exceed ceil.
    """
    if any(x == y == 0 for x, y in vectors):
        return {'unsupported': 'Zero vector has no heading'}
    base = [math.degrees(math.atan2(y, x)) % 360 for x, y in vectors]
    options = [sorted(set((math.floor(h), math.ceil(h)))) for h in base]
    states = {h: ((0, [h]), (0, [h])) for h in options[0]}
    for possible in options[1:]:
        nxt = {}
        for h in possible:
            lower = [(v[0][0] + circular(p, h), v[0][1] + [h]) for p, v in states.items()]
            upper = [(v[1][0] + circular(p, h), v[1][1] + [h]) for p, v in states.items()]
            nxt[h] = (min(lower), max(upper))
        states = nxt
    minimum, min_witness = min(v[0] for v in states.values())
    maximum, max_witness = max(v[1] for v in states.values())
    # Independent exhaustive enumeration for the two five-vector SP3A cases.
    if len(vectors) <= 5:
        totals = [sum(circular(a, b) for a, b in zip(hs, hs[1:]))
                  for hs in itertools.product(*options)]
        assert (minimum, maximum) == (min(totals), max(totals))
    result = dict(continuous_headings=base, floor_ceil_options=options,
                  minimum=minimum, maximum=maximum,
                  minimum_witness=min_witness, maximum_witness=max_witness)
    # When each possible turn keeps its sign and stays below 180 degrees,
    # the sum telescopes into a linear form in absolute headings. Retain this
    # simpler exact certificate in addition to the dynamic-programming result.
    unwrapped = [base[0] if base[0] < 180 else base[0] - 360]
    for a, b in zip(base, base[1:]):
        unwrapped.append(unwrapped[-1] + (b - a + 180) % 360 - 180)
    unwrapped_options = [[math.floor(h), math.ceil(h)] for h in unwrapped]
    signs = []
    for a, b in zip(unwrapped_options, unwrapped_options[1:]):
        lo, hi = b[0] - a[1], b[1] - a[0]
        if 0 < lo <= hi < 180:
            signs.append(1)
        elif -180 < lo <= hi < 0:
            signs.append(-1)
        else:
            break
    if len(signs) == len(vectors) - 1:
        coefficients = [-signs[0]] + [a - b for a, b in zip(signs, signs[1:])] + [signs[-1]]
        lower = sum(c * (p[0] if c >= 0 else p[1]) for c, p in zip(coefficients, unwrapped_options))
        upper = sum(c * (p[1] if c >= 0 else p[0]) for c, p in zip(coefficients, unwrapped_options))
        assert (lower, upper) == (minimum, maximum)
        result['linear_certificate'] = dict(unwrapped_headings=unwrapped,
                                             floor_ceil_options=unwrapped_options,
                                             turn_signs=signs, coefficients=coefficients,
                                             minimum=lower, maximum=upper)
    return result


def evaluate(points):
    original = native_vectors(points)
    out = {'lengths': {}, 'angles': {}, 'heading_envelopes': {}, 'vectors': {}, 'unsupported': {}}
    for mode in VECTORS:
        vs = convert(original, mode)
        ls = lengths(vs)
        ars, unsupported = angles(vs)
        out['vectors'][mode] = vs
        out['lengths'].update({mode + '/' + k: v for k, v in ls.items()})
        out['angles'].update({mode + '/' + k: v for k, v in ars.items()})
        out['heading_envelopes'][mode] = heading_envelope(vs)
        if unsupported:
            out['unsupported'][mode] = unsupported
    return out


def stored_orientation_controls(cases, raw):
    """A separate six-case screen using the true forward descriptor direction.

    C-style int(component + .5) is applied in physical stored orientation, then
    reversed back to the path. Fixed-point arithmetic-shift rounding is a
    separate mode. Neither policy is allowed to depend on the target values.
    """
    result = []
    for member in raw['members']:
        ns = {n['point_index']: n['point'] for n in member['nodes']}
        es = {e['recordOffset']: e for e in member['edges']}
        for c in member['cases']:
            req = c['request']
            if req['source'] > req['target']:
                continue
            key = member['member'], req['source'], req['target']
            row = cases[key]
            ids = c['node_indices']
            def other(e, n):
                assert n in (e['from'], e['to'])
                return e['to'] if e['from'] == n else e['from']
            ids = [other(es[req['source']], ids[0])] + ids + [other(es[req['target']], ids[-1])]
            descriptors = [req['source']] + c['path_descriptors'] + [req['target']]
            ps = [[ns[n]['x'], ns[n]['y']] for n in ids]
            assert ps == row['points']
            signs = []
            for d, a, b in zip(descriptors, ids, ids[1:]):
                e = es[d]
                assert {a, b} == {e['from'], e['to']}
                signs.append(1 if (a, b) == (e['from'], e['to']) else -1)
            native = native_vectors(ps)
            models = {}
            for vector_mode in ('raw', 'nearest', 'biased_trunc_x', 'biased_trunc_xy', 'floor_bias_x'):
                physical = []
                for (x, y), sign in zip(native, signs):
                    x, y = x * sign, y * sign
                    if vector_mode == 'nearest':
                        x = math.copysign(math.floor(abs(x) + .5), x)
                    elif vector_mode.startswith('biased_trunc'):
                        x = math.trunc(x + .5)
                        if vector_mode.endswith('_xy'):
                            y = math.trunc(y + .5)
                    elif vector_mode == 'floor_bias_x':
                        x = math.floor(x + .5)
                    physical.append((x, y))
                oriented = [(x * sign, y * sign) for (x, y), sign in zip(physical, signs)]
                ls = lengths(oriented)
                ars = {}
                if not any(x == y == 0 for x, y in physical):
                    for origin in ('east', 'north'):
                        for rule in ('nearest', 'floor', 'ceil', 'trunc', 'biased_trunc'):
                            hs = discrete_headings(physical, origin, True, rule)
                            hs = [(h + (180 if sign < 0 else 0)) % 360 for h, sign in zip(hs, signs)]
                            ars[origin + '/signed_' + rule] = sum(circular(a, b) for a, b in zip(hs, hs[1:]))
                models[vector_mode] = dict(physical_vectors=physical, oriented_vectors=oriented,
                                          lengths=ls, angles=ars)
            result.append(dict(case_id=row['case_id'], descriptors=descriptors,
                               stored_orientation_signs=signs, models=models))
    return result


def main():
    paths = ['metric-counterexamples-v26.json', 'integer-geometry-inputs-v25.json', 'geometry-input-fixtures-v26.json']
    blobs = {name: Path('outputs', name).read_bytes() for name in paths}
    counter, old, raw = [json.loads(blobs[name]) for name in paths]
    assert all(d['iso'] == counter['iso'] and d['verified_manifest_files'] == 9 for d in (old, raw))
    selected = {}
    for r in counter['cases']:
        key = r['member'], r['source'], r['target']
        selected[key] = {k: r[k] for k in ('member', 'source', 'target', 'points', 'prefix', 'angular_range')}
        selected[key]['source_cohorts'] = ['raw_counterexample_v26']
    short = [r for r in old['records'] if r['cohort'] == 'short_regression']
    short_index = {(r['member'], r['source'], r['target']): r for r in short}
    for r in short:
        reciprocal = short_index[(r['member'], r['target'], r['source'])]
        assert r['points'] == reciprocal['points'][::-1] and r['prefix'] == reciprocal['prefix']
        if r['source'] > r['target']:
            continue
        key = r['member'], r['source'], r['target']
        if key in selected:
            assert selected[key]['points'] == r['points'] and selected[key]['prefix'] == r['prefix']
            selected[key]['source_cohorts'].append('short_regression_v25')
        else:
            selected[key] = {k: r[k] for k in ('member', 'source', 'target', 'points', 'prefix', 'angular_range')}
            selected[key]['source_cohorts'] = ['short_regression_v25']
    rows = []
    for key, r in sorted(selected.items()):
        r['case_id'] = r['member'] + ':' + str(r['source']) + ':' + str(r['target'])
        r['forward'] = evaluate(r['points'])
        r['reverse'] = evaluate(r['points'][::-1])
        for direction in ('forward', 'reverse'):
            for env in r[direction]['heading_envelopes'].values():
                if 'minimum' in env:
                    env['target_disjoint'] = (r['angular_range'][1] < env['minimum'] or r['angular_range'][0] > env['maximum'])
        rows.append(r)
    length_keys = sorted(rows[0]['forward']['lengths'])
    angle_keys = sorted(rows[0]['forward']['angles'])
    models = []
    for lkey, akey in itertools.product(length_keys, angle_keys):
        matched, bidirectional, reversal_difference = [], [], []
        for r in rows:
            pred = []
            for direction in ('forward', 'reverse'):
                l = r[direction]['lengths'][lkey]
                a = r[direction]['angles'].get(akey)
                pred.append((l, a))
            checks = [l == r['prefix'][2] and a is not None and r['angular_range'][0] <= a <= r['angular_range'][1]
                      for l, a in pred]
            if checks[0]:
                matched.append(r['case_id'])
            if all(checks):
                bidirectional.append(r['case_id'])
            if pred[0] != pred[1]:
                reversal_difference.append(r['case_id'])
        models.append(dict(length_model=lkey, angle_model=akey,
                           shared_vector=lkey.split('/')[0] == akey.split('/')[0],
                           matches=len(matched), bidirectional_matches=len(bidirectional),
                           matching_case_ids=matched, bidirectional_matching_case_ids=bidirectional,
                           reversal_disagreement_case_ids=reversal_difference))
    stored = stored_orientation_controls(selected, raw)
    stored_models = []
    for vname in sorted(stored[0]['models']):
        for lkey in sorted(stored[0]['models'][vname]['lengths']):
            for akey in sorted(stored[0]['models'][vname]['angles']):
                matches = []
                for r in stored:
                    target = next(x for x in rows if x['case_id'] == r['case_id'])
                    p = r['models'][vname]
                    a = p['angles'].get(akey)
                    if p['lengths'][lkey] == target['prefix'][2] and a is not None and target['angular_range'][0] <= a <= target['angular_range'][1]:
                        matches.append(r['case_id'])
                stored_models.append(dict(vector_model=vname, length_model=lkey, angle_model=akey,
                                          matches=len(matches), matching_case_ids=matches))
    baseline_l = 'magnitude_nearest/edge_nearest'
    baseline_a = 'magnitude_nearest/east/unsigned_nearest'
    baseline = next(m for m in models if m['length_model'] == baseline_l and m['angle_model'] == baseline_a)
    short_ids = {r['case_id'] for r in rows if 'short_regression_v25' in r['source_cohorts']}
    assert len(short_ids) == 10 and len(short_ids.intersection(baseline['bidirectional_matching_case_ids'])) == 9
    sp_ids = {r['case_id'] for r in rows if 'SP3A' in r['member']}
    assert len(sp_ids) == 2
    summary = dict(physical_cases=len(rows), original_short_controls=len(short_ids),
                   length_models=len(length_keys), angle_models=len(angle_keys),
                   combined_models=len(models), shared_vector_models=sum(m['shared_vector'] for m in models),
                   full_sample_exact_models=sum(m['bidirectional_matches'] == len(rows) for m in models),
                   two_sp3a_exact_models=sum(sp_ids.issubset(m['bidirectional_matching_case_ids']) for m in models),
                   stored_orientation_cases=len(stored), stored_orientation_models=len(stored_models),
                   stored_two_sp3a_exact_models=sum(sp_ids.issubset(m['matching_case_ids']) for m in stored_models),
                   stored_full_sample_exact_models=sum(m['matches'] == len(stored) for m in stored_models))
    out = dict(iso=counter['iso'], verified_manifest_files=9,
               input_sha256={name: hashlib.sha256(blob).hexdigest() for name, blob in blobs.items()},
               script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), summary=summary,
               baseline=baseline, cases=rows, combined_models=models,
               stored_orientation_cases=stored, stored_orientation_models=stored_models,
               limitations='Reused selected physical cases, not fresh validation. Angular targets come from the conditional source-cost lattice. Every labelled model and factorized prediction is retained, including duplicate models. Normal native vectors use edge-mean latitude, no fitted scale or latent coordinates. Length and heading vectors may differ as an explicit enlarged control family; shared_vector marks the narrower family. Signed biased truncation is outside the floor/ceil heading envelope. Stored-direction controls use the six raw cases only and are intrinsically reversal symmetric after restoring orientation. The script does not infer a vendor algorithm or alter source files.')
    Path('outputs/arithmetic-extension-v27.json').write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps(summary, indent=2))
    print('Best bidirectional:', max(m['bidirectional_matches'] for m in models), '/', len(rows))
    print('Best stored-direction:', max(m['matches'] for m in stored_models), '/', len(stored))


if __name__ == '__main__':
    main()
