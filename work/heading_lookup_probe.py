"""Bounded, source-only octant slope-lookup arithmetic controls for v27.

These controls are not a vendor decoder. No coefficients, headings, or source
positions are selected using the stored cost. Both orientations are evaluated.
"""
import hashlib
import itertools
import json
import math
from pathlib import Path

BINS = (8, 16, 32, 64, 128, 256, 1024)
ROUNDERS = {'floor': math.floor, 'nearest': lambda x: math.floor(x + .5),
            'ceil': math.ceil}
VECTORS = ('raw', 'nearest', 'ceil')


def vectors(points, kind):
    result = []
    for a, b in zip(points, points[1:]):
        dx, dy = b[0] - a[0], b[1] - a[1]
        scale = (125 / 81) * math.cos(math.radians((a[1] + b[1]) * .5 * 9e-6))
        magnitude = abs(dx) * scale
        if kind != 'raw':
            magnitude = ROUNDERS[kind](magnitude)
        result.append((math.copysign(magnitude, dx), dy))
    return result


def slope_heading(x, y, bins, slope_round, degree_round, degree_stage):
    """East=0, north=90; slope table samples atan(i/bins), i=0..bins.

    The degree stage distinguishes integer-valued octant LUT entries from
    rounding the reconstructed full-circle heading. This is relevant for floor.
    """
    ax, ay = abs(x), abs(y)
    if max(ax, ay) == 0:
        raise ValueError('Zero vectors do not determine a heading')
    index = ROUNDERS[slope_round](min(ax, ay) * bins / max(ax, ay))
    assert 0 <= index <= bins
    angle = math.degrees(math.atan(index / bins))
    if degree_stage == 'octant':
        angle = ROUNDERS[degree_round](angle)
    if ay > ax:
        angle = 90 - angle
    if x < 0:
        angle = 180 - angle
    if y < 0:
        angle = -angle
    angle %= 360
    if degree_stage == 'full_circle':
        angle = ROUNDERS[degree_round](angle)
    return angle % 360


def lengths(vs):
    values = [math.hypot(x, y) for x, y in vs[1:-1]]
    result = {}
    for name, fn in ROUNDERS.items():
        result['edge_' + name] = sum(fn(x) for x in values)
        result['final_' + name] = fn(math.fsum(values))
    return result


def angles(vs):
    result = {}
    for bins, sr, dr, stage in itertools.product(BINS, ('floor', 'nearest'),
                                                ('floor', 'nearest'),
                                                ('octant', 'full_circle')):
        name = 'bins{}/{}/{}/{}'.format(bins, sr, dr, stage)
        hs = [slope_heading(x, y, bins, sr, dr, stage) for x, y in vs]
        result[name] = sum(abs((b - a + 180) % 360 - 180)
                           for a, b in zip(hs, hs[1:]))
    return result


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def load_cases():
    names = ('metric-counterexamples-v26.json', 'integer-geometry-inputs-v25.json')
    blobs = {n: Path('outputs', n).read_bytes() for n in names}
    data = {n: json.loads(b) for n, b in blobs.items()}
    assert all(d['verified_manifest_files'] == 9 for d in data.values())
    assert len(set(d['iso'] for d in data.values())) == 1
    selected = data[names[0]]['cases']
    regressions = [r for r in data[names[1]]['records']
                   if r['cohort'] == 'short_regression']
    assert len(selected) == 6 and len(regressions) == 20
    cases = {}
    for r in selected + regressions:
        if r['source'] > r['target']:
            continue
        key = (r['member'], r['source'], r['target'])
        q = {k: r[k] for k in ('member', 'source', 'target', 'points', 'prefix',
                               'angular_range')}
        assert r['prefix'][2] < 4096
        if key in cases:
            assert cases[key] == q
        cases[key] = q
    assert len(cases) == 14
    return (data[names[0]]['iso'], {n: digest(b) for n, b in blobs.items()},
            [cases[k] for k in sorted(cases)])


def self_check():
    anchors = [(1, 0, 0), (1, 1, 45), (0, 1, 90), (-1, 1, 135),
               (-1, 0, 180), (-1, -1, 225), (0, -1, 270), (1, -1, 315)]
    count = 0
    for bins, sr, dr, stage in itertools.product(BINS, ('floor', 'nearest'),
                                                ('floor', 'nearest'),
                                                ('octant', 'full_circle')):
        for x, y, expected in anchors:
            assert slope_heading(x, y, bins, sr, dr, stage) == expected
            count += 1
        for x, y in ((3, 7), (2, -9), (-5, 2), (-8, -7)):
            a = slope_heading(x, y, bins, sr, dr, stage)
            b = slope_heading(-x, -y, bins, sr, dr, stage)
            assert (b - a) % 360 == 180
            count += 1
    # Exact slope-bin boundary and nearest tie, with no source-cost dependency.
    assert slope_heading(16, 1, 8, 'nearest', 'nearest', 'octant') == 7
    assert slope_heading(16, 1, 8, 'floor', 'nearest', 'octant') == 0
    return count + 2


def main():
    checks = self_check()
    iso, sources, cases = load_cases()
    predictions = []
    scores = {}
    for r in cases:
        case_key = '{}:{}:{}'.format(r['member'], r['source'], r['target'])
        orientations = {}
        for direction, points in [('forward', r['points']),
                                  ('reverse', list(reversed(r['points'])))]:
            directions = {}
            for kind in VECTORS:
                vs = vectors(points, kind)
                ls, aa = lengths(vs), angles(vs)
                directions[kind] = dict(lengths=ls, angular=aa)
                for ln, l in ls.items():
                    for an, a in aa.items():
                        model = '/'.join((kind, ln, an))
                        score = scores.setdefault(model, dict(length=0, angular=0, joint=0,
                                                               failed_cases=[]))
                        lm = l == r['prefix'][2]
                        am = r['angular_range'][0] <= a <= r['angular_range'][1]
                        score['length'] += lm
                        score['angular'] += am
                        score['joint'] += lm and am
                        if not (lm and am):
                            score['failed_cases'].append(case_key + '/' + direction)
            orientations[direction] = directions
        # Every control is centrally symmetric: reciprocal equality is required.
        assert orientations['forward'] == orientations['reverse']
        predictions.append(dict(case=case_key, **r, predictions=orientations['forward']))
    model_count = len(scores)
    assert model_count == 1008
    ranked = sorted(scores, key=lambda n: (-scores[n]['joint'], -scores[n]['angular'], n))
    sp3a = [r for r in predictions if r['member'] == 'ED722_SP3A_1.xac']
    sp3a_screen = []
    for r in sp3a:
        attainable = {}
        for kind in VECTORS:
            p = r['predictions'][kind]
            attainable[kind] = dict(length_values=sorted(set(p['lengths'].values())),
                angular_values=sorted(set(p['angular'].values())),
                length_matching_models=[n for n, v in p['lengths'].items() if v == r['prefix'][2]],
                angular_matching_models=[n for n, v in p['angular'].items()
                    if r['angular_range'][0] <= v <= r['angular_range'][1]])
        sp3a_screen.append(dict(case=r['case'], target_length=r['prefix'][2],
                                target_angular=r['angular_range'], controls=attainable))
    report = dict(iso=iso, verified_manifest_files=9, input_sha256=sources,
                  script_sha256=digest(Path(__file__).read_bytes()),
                  description='Source-only octant atan slope LUT controls at 7 fixed resolutions; '
                  'floor/nearest slope bins, floor/nearest degrees before or after octant reconstruction; '
                  'native-Y metric with raw/nearest/ceil X magnitude, Euclidean norm, edge/final length rounding.',
                  self_checks=checks, physical_cases=len(cases), directional_cases=2 * len(cases),
                  model_count=model_count, universal_models=[n for n in ranked if scores[n]['joint'] == 2 * len(cases)],
                  best_models=ranked[:20], scores=scores, sp3a_screen=sp3a_screen, cases=predictions,
                  limitations='Fixed reused diagnostic cases, not fresh validation. Angular targets are inferred '
                  'from stored costs. This finite screen cannot rule out other lookup tables, source precision, '
                  'projection or norm rules. No production decoder changes.')
    Path('outputs/heading-lookup-v27.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('self_checks', 'physical_cases', 'directional_cases',
                                            'model_count', 'universal_models', 'best_models',
                                            'sp3a_screen')}, indent=2))
    print('BEST:', scores[ranked[0]])


if __name__ == '__main__':
    main()
