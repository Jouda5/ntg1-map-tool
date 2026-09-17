"""Independent XY half-cell relaxation check on v28 X-only rejections.

Uses the independent Decimal enclosure and backward traversal rather than the
generating XY screen. Membership is checked against both the X screen and its
completed independent verification. No new validation cohort is selected.
"""
import collections
import json
import math
from fractions import Fraction as F
from pathlib import Path

from verify_x_precision_screen import (D, LOW, HIGH, verify_pi_bracket, scale_interval,
                                      nearest_decimal, norm_heading, backward_reachable,
                                      direct_reachable, sha)
from axis_precision_probe import certified_heading


def xy_options(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ysum = a[1] + b[1]
    # Cosine decreases on the northern latitude interval. Latent Y endpoints
    # each move by at most half a unit, so sumY varies by one whole unit.
    scale = scale_interval(ysum + 1)[0], scale_interval(ysum - 1)[1]
    lower, upper = [], []
    for delta in (dx - 1, dx + 1):
        for coefficient in scale:
            lower.append(LOW.multiply(D(delta), coefficient))
            upper.append(HIGH.multiply(D(delta), coefficient))
    xmin, xmax = nearest_decimal(min(lower)), nearest_decimal(max(upper))
    vectors, zero = [], False
    for x in range(xmin, xmax + 1):
        for y in range(dy - 1, dy + 2):
            if x == y == 0:
                zero = True
                continue
            length, heading = norm_heading(x, y)
            assert heading == certified_heading(x, y)
            vectors.append((x, y, length, heading))
    return vectors, zero


def main():
    verify_pi_bracket()
    paths = dict(source=Path('outputs/integer-geometry-validation-v25.json'),
                 x=Path('outputs/x-precision-screen-v28.json'),
                 x_verified=Path('outputs/x-precision-verification-v28.json'),
                 xy=Path('outputs/xy-precision-screen-v28.json'))
    blobs = {key: path.read_bytes() for key, path in paths.items()}
    reports = {key: json.loads(blob) for key, blob in blobs.items()}
    assert reports['x_verified']['verified'] is True
    assert reports['x']['input']['sha256'] == sha(blobs['source'])
    assert reports['x_verified']['input_sha256'][paths['x'].name] == sha(blobs['x'])
    identity = lambda row: (row['member'], row['source'], row['target'])
    selected = {identity(row) for row in reports['x']['records'] if row['outcome'] == 'rejected'}
    independently_selected = {identity(row) for row in reports['x_verified']['results']
                              if not row['feasible_in_relaxation']}
    assert selected == independently_selected and len(selected) == 56
    source = {identity(row): row for row in reports['source']['records'] if row['source'] < row['target']}
    for generated_row in reports['xy']['records']:
        assert generated_row['source_record'] == source[identity(generated_row)]
    fresh_members = set(reports['source']['selection']['fresh_members'])
    results, direct_checks = [], 0
    for key in sorted(selected):
        row = source[key]
        assert not row['joint_match']
        edge_results = [xy_options(a, b) for a, b in zip(row['points'], row['points'][1:])]
        edges = [value[0] for value in edge_results]
        bits = backward_reachable(edges, row['prefix'][2], (0, row['angular_range'][1]))
        product = math.prod(map(len, edges))
        if product <= 100000:
            assert bits == direct_reachable(edges, row['prefix'][2], (0, row['angular_range'][1]))
            direct_checks += 1
        results.append(dict(member=key[0], source=key[1], target=key[2],
                            cohort='fresh' if key[0] in fresh_members else 'regression',
                            target_length=row['prefix'][2], angular_range=row['angular_range'],
                            interior_links=row['interior_links'],
                            feasible_in_relaxation=bool(bits >> row['angular_range'][0]),
                            target_angular_values=[a for a in range(row['angular_range'][1] + 1) if bits & (1 << a)],
                            vectors=[[list(v) for v in edge] for edge in edges],
                            zero_vector_edges=[i for i, result in enumerate(edge_results) if result[1]],
                            length_bounds=[sum(min(v[2] for v in edge) for edge in edges[1:-1]),
                                           sum(max(v[2] for v in edge) for edge in edges[1:-1])],
                            cartesian_sequences=product))
        if not results[-1]['feasible_in_relaxation']:
            full = backward_reachable(edges, row['prefix'][2], (0, 180 * (len(edges) - 1)))
            results[-1]['all_angular_values_at_target_length'] = [a for a in range(full.bit_length()) if full & (1 << a)]
    output = dict(verified=False, iso=reports['source']['iso'], verified_manifest_files=reports['source']['verified_manifest_files'],
                  input_sha256={paths[key].name: sha(blob) for key, blob in blobs.items()},
                  method='Select the identical 56 X rejections by two independently verified reports; cosine intervals at sumY plus/minus one from directed 60-digit Decimal and certified pi; full integer dx/dy product enclosures; rational angular-bin checks; backward angular-bitset traversal; Cartesian checks whenever <=100000 sequences.',
                  selected_physical_paths=len(results), direct_cartesian_checks=direct_checks,
                  results=results,
                  limitation='The v25 cohort is reused. Per-edge endpoints and latitude/displacement dependencies are relaxed. A surviving target proves neither shared-vertex feasibility nor original vendor inputs. Empty target sets exclude the stated frozen candidate within closed half-unit cells and defined nonzero headings.')
    compare_report(reports['xy'], output)
    output['verified'] = True
    output['input_sha256'][Path(__file__).name] = sha(Path(__file__).read_bytes())
    output['input_sha256']['verify_x_precision_screen.py'] = sha(Path('work/verify_x_precision_screen.py').read_bytes())
    output['input_sha256']['axis_precision_probe.py'] = sha(Path('work/axis_precision_probe.py').read_bytes())
    Path('outputs/xy-precision-verification-v28.json').write_text(json.dumps(output, indent=2) + '\n')
    print('PASS independent XY cases:', len(results), 'counts:', output['verified_counts'], 'Cartesian checks:', direct_checks)


def compare_report(report, independent):
    for path, digest in report['inputs'].items():
        assert digest == independent['input_sha256'][Path(path).name], path
    for path, digest in report['scripts'].items():
        assert sha(Path(path).read_bytes()) == digest, path
    assert report['physical_paths'] == len(independent['results'])
    assert report['directional_paths'] == 2 * len(independent['results'])
    identity = lambda row: (row['member'], row['source'], row['target'])
    generated = {identity(row): row for row in report['records']}
    assert len(generated) == len(report['records']) == len(independent['results'])
    counts = collections.Counter()
    enclosure_count = 0
    for row in independent['results']:
        other = generated[identity(row)]
        assert other['outcome'] in ('relaxed_feasible', 'rejected')
        assert row['feasible_in_relaxation'] == (other['outcome'] == 'relaxed_feasible')
        for field in ('target_angular_values', 'length_bounds', 'interior_links',
                      'cohort', 'target_length', 'angular_range', 'zero_vector_edges'):
            assert row[field] == other[field], (identity(row), field)
        points = other['source_record']['points']
        assert len(row['vectors']) == len(other['edge_enclosures']) == len(points) - 1
        for i, (independent_edge, generated_edge) in enumerate(zip(row['vectors'], other['edge_enclosures'])):
            # The exporter uses (heading,length,x,y); convert explicitly.
            converted = sorted([v[2], v[3], v[1], v[0]] for v in generated_edge['vectors'])
            assert sorted(independent_edge) == converted
            ysum = points[i][1] + points[i + 1][1]
            exact_lo = F(scale_interval(ysum + 1)[0])
            exact_hi = F(scale_interval(ysum - 1)[1])
            divisor = generated_edge['scale_interval_denominator']
            lo, hi = generated_edge['scale_interval_numerator']
            # This independent interval has about 20 additional guard digits.
            assert F(lo, divisor) <= exact_lo <= exact_hi <= F(hi, divisor)
            enclosure_count += 1
        counts[other['cohort'] + ':' + other['outcome']] += 1
    assert dict(counts) == report['counts']
    independent['verified_counts'] = dict(counts)
    independent['independently_enclosed_edges'] = enclosure_count
    independent['rejected_paths_with_zero_vector_enclosed'] = sum(
        bool(r['zero_vector_edges']) and not r['feasible_in_relaxation'] for r in independent['results'])


if __name__ == '__main__':
    main()
