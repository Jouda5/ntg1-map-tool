"""Test source-only turn angles formed with separately rounded vector norms.

acos(dot/(rounded_norm_a*rounded_norm_b)) is distinct from heading differences:
the norm errors do not cancel. Values outside [-1,1] are explicitly clamped and
counted. These are fixed mathematical controls, not asserted vendor arithmetic.
"""
import hashlib
import json
import math
from pathlib import Path
from heading_lookup_probe import load_cases, vectors, lengths, VECTORS, ROUNDERS


def norm_angles(vs, mode):
    ns = [ROUNDERS[mode](math.hypot(x, y)) for x, y in vs]
    if any(n <= 0 for n in ns):
        return dict(unsupported='Rounded norm is nonpositive', norms=ns)
    raw_angles, clamps, verified = [], [], 0
    for i, ((ax, ay), (bx, by), an, bn) in enumerate(zip(vs, vs[1:], ns, ns[1:])):
        dot, denominator = ax * bx + ay * by, an * bn
        ratio = dot / denominator
        bounded = max(-1., min(1., ratio))
        if ratio != bounded:
            clamps.append(dict(turn_index=i, original_ratio=ratio, clamped_ratio=bounded))
        angle = math.degrees(math.acos(bounded))
        raw_angles.append(angle)
        # Independent reconstruction avoids acos and normalized division.
        if dot >= denominator:
            independent = 0.
        elif dot <= -denominator:
            independent = 180.
        else:
            independent = math.degrees(math.atan2(math.sqrt(denominator*denominator - dot*dot), dot))
        assert abs(angle - independent) <= 1e-9, (angle, independent)
        verified += 1
    quantities = {}
    for name, fn in ROUNDERS.items():
        quantities['turn_' + name] = sum(fn(a) for a in raw_angles)
        quantities['final_' + name] = fn(math.fsum(raw_angles))
    return dict(norms=ns, raw_angles=raw_angles, clamping=clamps,
                angular=quantities, independent_angle_checks=verified)


def main():
    iso, sources, cases = load_cases()
    predictions, scores = [], {}
    independent_checks = 0
    for r in cases:
        key = '{}:{}:{}'.format(r['member'], r['source'], r['target'])
        pred = {}
        for kind in VECTORS:
            vs = vectors(r['points'], kind)
            reverse_vs = vectors(list(reversed(r['points'])), kind)
            ls = lengths(vs)
            assert ls == lengths(reverse_vs)
            angle_results = {}
            for mode in ROUNDERS:
                q = norm_angles(vs, mode)
                rev = norm_angles(reverse_vs, mode)
                assert ('unsupported' in q) == ('unsupported' in rev)
                if 'unsupported' in q:
                    angle_results[mode] = q
                    continue
                assert q['angular'] == rev['angular']
                assert len(q['clamping']) == len(rev['clamping'])
                assert q['raw_angles'] == list(reversed(rev['raw_angles']))
                independent_checks += q['independent_angle_checks'] + rev['independent_angle_checks']
                angle_results[mode] = q
                for ln, l in ls.items():
                    for an, a in q['angular'].items():
                        model = '/'.join((kind, ln, 'norm_' + mode, an))
                        score = scores.setdefault(model, dict(length=0, angular=0, joint=0,
                                                              clamped_turns=0, clamped_cases=0,
                                                              failed_cases=[]))
                        lm = l == r['prefix'][2]
                        am = r['angular_range'][0] <= a <= r['angular_range'][1]
                        score['length'] += 2 * lm
                        score['angular'] += 2 * am
                        score['joint'] += 2 * (lm and am)
                        score['clamped_turns'] += 2 * len(q['clamping'])
                        score['clamped_cases'] += 2 * bool(q['clamping'])
                        if not (lm and am):
                            score['failed_cases'].append(key)
            pred[kind] = dict(lengths=ls, angle_controls=angle_results)
        predictions.append(dict(case=key, **r, predictions=pred))
    assert len(scores) == 324
    ranked = sorted(scores, key=lambda n: (-scores[n]['joint'], -scores[n]['angular'], n))
    sp3a = []
    for r in predictions:
        if r['member'] != 'ED722_SP3A_1.xac':
            continue
        controls = {}
        for kind, pred in r['predictions'].items():
            controls[kind] = {}
            for mode, q in pred['angle_controls'].items():
                if 'unsupported' in q:
                    controls[kind][mode] = q
                else:
                    controls[kind][mode] = dict(values=sorted(set(q['angular'].values())),
                        clamped_turns=len(q['clamping']),
                        matching_models=[n for n, a in q['angular'].items()
                                         if r['angular_range'][0] <= a <= r['angular_range'][1]])
        sp3a.append(dict(case=r['case'], target_length=r['prefix'][2],
                        target_angular=r['angular_range'], controls=controls))
    out = dict(iso=iso, verified_manifest_files=9, input_sha256=sources,
        script_sha256={n: hashlib.sha256(Path('work', n).read_bytes()).hexdigest()
                       for n in ('norm_angle_probe.py', 'heading_lookup_probe.py')},
        description='acos of dot divided by independently floor/nearest/ceil rounded Euclidean '
        'vector norms, with explicit ratio clamping; native-Y metric, raw/nearest/ceil X; '
        'floor/nearest/ceil rounding of each turn or total, and each edge length or total.',
        physical_cases=len(cases), directional_cases=2 * len(cases), model_count=len(scores),
        independent_angle_checks=independent_checks,
        universal_models=[n for n in ranked if scores[n]['joint'] == 2 * len(cases)],
        best_models=ranked[:12], scores=scores, sp3a_screen=sp3a, cases=predictions,
        limitations='Reused fixed diagnostic cases, not fresh validation. Norm values serve as '
        'angle denominators independently of length aggregation; this screen does not assert '
        'a vendor relationship between them. Angular targets are inferred from source costs; '
        'other norm formulas, precision, and angle rules remain possible.')
    Path('outputs/norm-angle-v27.json').write_text(json.dumps(out, indent=2) + '\n')
    print(json.dumps({k: out[k] for k in ('physical_cases', 'directional_cases', 'model_count',
        'independent_angle_checks', 'universal_models', 'best_models', 'sp3a_screen')}, indent=2))
    print('BEST:', scores[ranked[0]])


if __name__ == '__main__':
    main()
