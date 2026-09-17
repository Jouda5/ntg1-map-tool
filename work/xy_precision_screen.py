"""Necessary two-axis half-cell relaxation for the 56 X-only rejections.

This is the same frozen candidate with both latent coordinates admitted in
closed +/-0.5 cells. X differences, Y differences and latitude are bounded
independently, deliberately enlarging the possible set. No feasible result is
a shared-vertex witness and no source precision is recovered.
"""
import collections
import json
import time
from pathlib import Path

from x_precision_screen import (ROOT, DENOMINATOR, digest, edge_enclosure,
                                nearest_fixed, reachable, scale_interval, vector_info)


def xy_edge_enclosure(a, b):
    if len(a) != 2 or len(b) != 2 or any(type(v) is not int for v in a + b):
        raise ValueError('Integer source coordinates required')
    dx, dy = b[0] - a[0], b[1] - a[1]
    y_sum = a[1] + b[1]
    # Both vertices can move by +/-0.5 in Y. The cosine decreases over the
    # admitted northern domain; its lower bound is at the larger sum.
    scale = scale_interval(y_sum + 1)[0], scale_interval(y_sum - 1)[1]
    products = [(dx + delta) * coefficient for delta in (-1, 1) for coefficient in scale]
    lower, upper = nearest_fixed(min(products)), nearest_fixed(max(products))
    vectors = []
    for x in range(lower, upper + 1):
        for y in range(dy - 1, dy + 2):
            info = vector_info(x, y)
            if info is not None:
                vectors.append((info[0], info[1], x, y))
    return dict(rounded_x_interval=[lower, upper], rounded_y_interval=[dy - 1, dy + 1],
                scale_interval_numerator=list(scale), scale_interval_denominator=DENOMINATOR,
                vectors=vectors, zero_vector_enclosed=(dy - 1 <= 0 <= dy + 1 and lower <= 0 <= upper))


def main():
    began = time.monotonic()
    x_path = ROOT / 'outputs/x-precision-screen-v28.json'
    source_path = ROOT / 'outputs/integer-geometry-validation-v25.json'
    x_report = json.loads(x_path.read_text())
    assert digest(source_path) == x_report['input']['sha256']
    for path, expected in x_report['scripts'].items():
        assert digest(ROOT / path) == expected
    source = json.loads(source_path.read_text())
    source_rows = {(r['member'], r['source'], r['target']): r for r in source['records']}
    x_rejected = [r for r in x_report['records'] if r['outcome'] == 'rejected']
    assert len(x_rejected) == 56
    results, counts = [], collections.Counter()
    for x_result in x_rejected:
        key = x_result['member'], x_result['source'], x_result['target']
        row = source_rows[key]
        try:
            edges = [xy_edge_enclosure(a, b) for a, b in zip(row['points'], row['points'][1:])]
            # The two-axis relaxation must include each nonzero X-only vector.
            x_edges = [edge_enclosure(a, b) for a, b in zip(row['points'], row['points'][1:])]
            assert all(set(a['vectors']).issubset(set(b['vectors'])) for a, b in zip(x_edges, edges))
            result = reachable(edges, x_result['target_length'], x_result['angular_range'])
            result['edge_enclosures'] = edges
            result['zero_vector_edges'] = [i for i, e in enumerate(edges) if e['zero_vector_enclosed']]
        except (ValueError, AssertionError) as exc:
            result = dict(outcome='unsupported', reason='domain_or_certificate_failure', error=repr(exc))
        result.update(member=key[0], source=key[1], target=key[2], cohort=x_result['cohort'],
                      interior_links=row['interior_links'], target_length=x_result['target_length'],
                      angular_range=x_result['angular_range'], source_record=row)
        results.append(result)
        counts[result['cohort'] + ':' + result['outcome']] += 1
        if result['outcome'] != 'relaxed_feasible':
            print('NONFEASIBLE ' + json.dumps(result), flush=True)
    scripts = [Path(__file__).resolve(), ROOT / 'work/x_precision_screen.py', ROOT / 'work/axis_precision_probe.py',
               ROOT / 'work/joint_integer_geometry.py']
    report = dict(version='0.28',
                  hypothesis='Frozen v25 native integer kernel; both X and Y in closed +/-0.5 cells.',
                  limitation='Independent per-edge endpoints, X/Y differences and latitude are relaxed. Feasibility is necessary only, not a shared-vertex witness or recovered vendor coordinates. Nonzero headings required by frozen kernel.',
                  inputs={str(p.relative_to(ROOT)): digest(p) for p in (source_path, x_path)},
                  scripts={str(p.relative_to(ROOT)): digest(p) for p in scripts},
                  physical_paths=len(results), directional_paths=2 * len(results), counts=dict(counts), records=results,
                  elapsed_seconds=time.monotonic() - began)
    target = ROOT / 'outputs/xy-precision-screen-v28.json'
    target.write_text(json.dumps(report, indent=2) + '\n')
    print('COMPLETE ' + json.dumps(dict(counts=dict(counts), physical_paths=len(results), elapsed_seconds=report['elapsed_seconds'], output=str(target))), flush=True)


if __name__ == '__main__':
    main()
