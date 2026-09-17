"""Independent reconstruction of the finite v27 slope LUT control report."""
import hashlib
import json
import math
from pathlib import Path


def rounded(value, mode):
    if mode == 'nearest':
        return int(math.floor(value + .5))
    if mode == 'floor':
        return int(math.floor(value))
    if mode == 'ceil':
        return int(math.ceil(value))
    raise ValueError(mode)


def heading(x, y, n, slope_round, degree_round, stage):
    # Reconstruct using an explicit first-quadrant angle and quadrant cases.
    short, long = sorted((abs(x), abs(y)))
    k = rounded((short / long) * n, slope_round)
    a = math.atan2(k, n) * 180 / math.pi
    if stage == 'octant':
        a = rounded(a, degree_round)
    q1 = a if abs(x) >= abs(y) else 90 - a
    if x >= 0 and y >= 0:
        result = q1
    elif x < 0 and y >= 0:
        result = 180 - q1
    elif x < 0 and y < 0:
        result = 180 + q1
    else:
        result = 360 - q1
    if stage == 'full_circle':
        result = rounded(result, degree_round)
    return result % 360


def main():
    report_bytes = Path('outputs/heading-lookup-v27.json').read_bytes()
    report = json.loads(report_bytes)
    for name, expected in report['input_sha256'].items():
        assert hashlib.sha256(Path('outputs', name).read_bytes()).hexdigest() == expected
    assert hashlib.sha256(Path('work/heading_lookup_probe.py').read_bytes()).hexdigest() == report['script_sha256']
    length_count, angle_count = 0, 0
    scores = {}
    for r in report['cases']:
        for kind, p in r['predictions'].items():
            vs = []
            for a, b in zip(r['points'], r['points'][1:]):
                sx = math.cos((a[1] + b[1]) * (9e-6 * math.pi / 360)) * 125 / 81
                dx = (b[0] - a[0]) * sx
                vx = dx if kind == 'raw' else math.copysign(rounded(abs(dx), kind), dx)
                vs.append((vx, b[1] - a[1]))
            raw_lengths = [math.sqrt(x*x + y*y) for x, y in vs[1:-1]]
            for name, expected in p['lengths'].items():
                stage, mode = name.split('_')
                actual = (sum(rounded(v, mode) for v in raw_lengths) if stage == 'edge'
                          else rounded(math.fsum(raw_lengths), mode))
                assert actual == expected, (r['case'], kind, name, actual, expected)
                length_count += 1
            for name, expected in p['angular'].items():
                ns, sr, dr, stage = name.split('/')
                hs = [heading(x, y, int(ns[4:]), sr, dr, stage) for x, y in vs]
                differences = [abs(b - a) for a, b in zip(hs, hs[1:])]
                actual = sum(min(v, 360-v) for v in differences)
                assert actual == expected, (r['case'], kind, name, actual, expected)
                angle_count += 1
            for ln, l in p['lengths'].items():
                for an, a in p['angular'].items():
                    name = '/'.join((kind, ln, an))
                    q = scores.setdefault(name, dict(length=0, angular=0, joint=0))
                    lm = l == r['prefix'][2]
                    am = r['angular_range'][0] <= a <= r['angular_range'][1]
                    q['length'] += 2 * lm
                    q['angular'] += 2 * am
                    q['joint'] += 2 * (lm and am)
    for n, q in scores.items():
        assert all(v == report['scores'][n][k] for k, v in q.items())
    result = dict(report_sha256=hashlib.sha256(report_bytes).hexdigest(),
                  verifier_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  verified_lengths=length_count, verified_angular_summaries=angle_count,
                  verified_model_scores=len(scores), best_directional_joint=max(q['joint'] for q in scores.values()),
                  universal_models=sum(q['joint'] == report['directional_cases'] for q in scores.values()))
    Path('outputs/heading-lookup-verification-v27.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
