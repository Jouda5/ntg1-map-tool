"""Necessary X-only closed-half-cell screen of frozen v25 mismatch paths.

Independent edge endpoints enlarge the shared-vertex feasible set. A surviving
path is not a coordinate witness. Integer interval arithmetic certifies the
projection enclosure; only a proposed heading comes from floating arithmetic,
then the existing rational half-degree certificate validates it.
"""
import argparse
import collections
import functools
import hashlib
import json
import math
import time
from pathlib import Path

from axis_precision_probe import certified_heading, nearest_norm, pi_interval

ROOT = Path(__file__).resolve().parents[1]
DENOMINATOR = 10 ** 18


def ceil_div(n, d):
    return -((-n) // d)


@functools.lru_cache(None)
def scale_interval(y_sum):
    """Enclose (125/81)*cos(y_sum*pi/40,000,000) as integer/D.

    Taylor terms and sums are outward-rounded on a fixed integer lattice.
    Sixteen terms after the constant end with a positive term. The next
    negative term bounds the omitted alternating remainder. All arguments
    stay in [0, pi/2], so term magnitudes decrease from the quadratic term.
    """
    if type(y_sum) is not int or not 0 <= y_sum <= 20000000:
        raise ValueError('Latitude sum outside certified northern domain')
    p, q = pi_interval()
    d = DENOMINATOR
    lo = y_sum * p.numerator * d // (40000000 * p.denominator)
    hi = ceil_div(y_sum * q.numerator * d, 40000000 * q.denominator)
    square = lo * lo // d, ceil_div(hi * hi, d)
    term_lo = term_hi = d
    total_lo = total_hi = d
    for k in range(1, 17):
        divisor = d * (2 * k - 1) * (2 * k)
        term_lo = term_lo * square[0] // divisor
        term_hi = ceil_div(term_hi * square[1], divisor)
        if k % 2:
            total_lo -= term_hi
            total_hi -= term_lo
        else:
            total_lo += term_lo
            total_hi += term_hi
    remainder_hi = ceil_div(term_hi * square[1], d * 33 * 34)
    return (125 * (total_lo - remainder_hi) // 81,
            ceil_div(125 * total_hi, 81))


def nearest_fixed(n):
    d = DENOMINATOR
    return (2 * n + d) // (2 * d) if n >= 0 else -((2 * -n + d) // (2 * d))


@functools.lru_cache(None)
def vector_info(x, y):
    if x == y == 0:
        return None
    return certified_heading(x, y), nearest_norm(x, y)


def edge_enclosure(a, b):
    if len(a) != 2 or len(b) != 2 or any(type(v) is not int for v in a + b):
        raise ValueError('Integer source coordinates required')
    dx, dy = b[0] - a[0], b[1] - a[1]
    scale = scale_interval(a[1] + b[1])
    products = [(dx + delta) * coefficient for delta in (-1, 1) for coefficient in scale]
    lower, upper = nearest_fixed(min(products)), nearest_fixed(max(products))
    vectors = []
    for x in range(lower, upper + 1):
        info = vector_info(x, dy)
        if info is not None:
            vectors.append((info[0], info[1], x, dy))
    return dict(rounded_x_interval=[lower, upper], y=dy, vectors=vectors,
                zero_vector_enclosed=(dy == 0 and lower <= 0 <= upper))


def circular_turn(a, b):
    value = abs(a - b)
    return min(value, 360 - value)


def reachable(edges, length_target, angular_range, state_limit=1000000):
    """Exact reachability within relaxed vectors, length keys and angular bits.

    Every surviving state retains its heading and length. Bit k means angular
    sum k. Bounds on remaining lengths prune without throwing away a valid
    target. All angular increments are nonnegative, so high bits can be cut.
    """
    if type(length_target) is not int or length_target < 0:
        raise ValueError('Nonnegative integer length required')
    if len(angular_range) != 2 or any(type(a) is not int for a in angular_range) or not 0 <= angular_range[0] <= angular_range[1]:
        raise ValueError('Ordered nonnegative angular interval required')
    if len(edges) < 3:
        raise ValueError('Two boundary edges and an interior required')
    if any(not e['vectors'] for e in edges):
        return dict(outcome='rejected', reason='no_nonzero_vector_for_edge', state_counts=[], target_angular_values=[])
    # Last edge is a boundary and adds no length.
    contributions = [[0] if i in (0, len(edges) - 1) else [v[1] for v in e['vectors']]
                     for i, e in enumerate(edges)]
    suffix_low, suffix_high = [0] * (len(edges) + 1), [0] * (len(edges) + 1)
    for i in range(len(edges) - 1, -1, -1):
        suffix_low[i] = suffix_low[i + 1] + min(contributions[i])
        suffix_high[i] = suffix_high[i + 1] + max(contributions[i])
    length_bounds = [suffix_low[1], suffix_high[1]]
    if not length_bounds[0] <= length_target <= length_bounds[1]:
        return dict(outcome='rejected', reason='length_outside_edge_sum_envelope', length_bounds=length_bounds,
                    state_counts=[], target_angular_values=[])
    # A path has len(edges)-1 turns, each at most 180. This prevents huge bitsets
    # from a malformed or irrelevant source target.
    angular_high = min(angular_range[1], 180 * (len(edges) - 1))
    if angular_range[0] > angular_high:
        return dict(outcome='rejected', reason='angle_outside_universal_envelope', length_bounds=length_bounds,
                    state_counts=[], target_angular_values=[])
    mask = (1 << (angular_high + 1)) - 1
    states = {(v[0], 0): 1 for v in edges[0]['vectors']}
    counts = [len(states)]
    for i, edge in enumerate(edges[1:], 1):
        following = {}
        boundary = i == len(edges) - 1
        for (previous_heading, length), angular_bits in states.items():
            for heading, edge_length, _, _ in edge['vectors']:
                new_length = length if boundary else length + edge_length
                if not new_length + suffix_low[i + 1] <= length_target <= new_length + suffix_high[i + 1]:
                    continue
                new_bits = (angular_bits << circular_turn(previous_heading, heading)) & mask
                if not new_bits:
                    continue
                key = heading, new_length
                following[key] = following.get(key, 0) | new_bits
        states = following
        counts.append(len(states))
        if len(states) > state_limit:
            return dict(outcome='unsupported', reason='state_limit', state_limit=state_limit,
                        length_bounds=length_bounds, state_counts=counts, target_angular_values=None)
        if not states:
            break
    combined = 0
    if len(counts) == len(edges):
        for (heading, length), bits in states.items():
            if length == length_target:
                combined |= bits
    values = [a for a in range(angular_high + 1) if (combined >> a) & 1]
    feasible = any(angular_range[0] <= a <= angular_range[1] for a in values)
    return dict(outcome='relaxed_feasible' if feasible else 'rejected',
                reason='target_present_in_relaxation' if feasible else 'target_absent_from_relaxed_reachability',
                length_bounds=length_bounds, state_counts=counts, target_angular_values=values,
                angular_values_truncated_above=angular_high)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def paired_failures(data):
    cohorts = {m['member']: m['cohort'] for m in data['members']}
    records = {(r['member'], r['source'], r['target']): r for r in data['records']}
    assert len(records) == len(data['records'])
    selected = []
    for row in data['records']:
        if row['joint_match'] or row['source'] >= row['target']:
            continue
        reverse = records[row['member'], row['target'], row['source']]
        assert not reverse['joint_match']
        assert reverse['points'] == list(reversed(row['points']))
        assert reverse['descriptors'] == list(reversed(row['descriptors']))
        for key in ('angular_range', 'factor', 'interior_links', 'weight'):
            assert row[key] == reverse[key], key
        assert row['prefix'][1:] == reverse['prefix'][1:]
        assert row['prefix'][2] < 4096
        assert len(row['points']) == row['interior_links'] + 3
        selected.append((cohorts[row['member']], row))
    assert sum(2 for _, r in selected) == sum(not r['joint_match'] for r in data['records'])
    return sorted(selected, key=lambda p: (p[1]['interior_links'], p[1]['member'], p[1]['source'], p[1]['target']))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--limit', type=int)
    parser.add_argument('--output', default=str(ROOT / 'outputs/x-precision-screen-v28.json'))
    args = parser.parse_args()
    source = ROOT / 'outputs/integer-geometry-validation-v25.json'
    began = time.monotonic()
    rows = paired_failures(json.loads(source.read_text()))
    all_rows = len(rows)
    if args.limit is not None:
        rows = rows[:args.limit]
    results = []
    counts = collections.Counter()
    first_rejections = {}
    for i, (cohort, row) in enumerate(rows):
        points = row['points']
        try:
            edges = [edge_enclosure(a, b) for a, b in zip(points, points[1:])]
            result = reachable(edges, row['prefix'][2], row['angular_range'])
            result['zero_vector_edges'] = [i for i, e in enumerate(edges) if e['zero_vector_enclosed']]
            result['vector_option_counts'] = [len(e['vectors']) for e in edges]
        except (ValueError, AssertionError) as exc:
            result = dict(outcome='unsupported', reason='domain_or_certificate_failure', error=repr(exc))
        result.update(member=row['member'], source=row['source'], target=row['target'], cohort=cohort,
                      interior_links=row['interior_links'], target_length=row['prefix'][2], angular_range=row['angular_range'])
        counts[cohort + ':' + result['outcome']] += 1
        results.append(result)
        if result['outcome'] == 'rejected' and cohort not in first_rejections:
            first_rejections[cohort] = dict(source_record=row, screen_result=result, edge_enclosures=edges)
            print('FIRST_REJECTION ' + json.dumps(first_rejections[cohort]), flush=True)
        if (i + 1) % 1000 == 0:
            print('PROGRESS ' + json.dumps(dict(physical_paths=i + 1, counts=dict(counts), elapsed_seconds=time.monotonic() - began)), flush=True)
    scripts = [Path(__file__).resolve(), ROOT / 'work/axis_precision_probe.py', ROOT / 'work/joint_integer_geometry.py']
    report = dict(version='0.28', hypothesis='Frozen v25 native integer kernel; X alone in closed +/-0.5 cells; Y unchanged.',
                  limitation='Independent per-edge endpoint relaxation. Rejection excludes the shared-vertex continuous model within the certified northern domain and defined nonzero headings. Feasibility is necessary only, never a geometry witness or vendor-input recovery.',
                  scale_enclosure=dict(denominator=DENOMINATOR, taylor_degree=32, omitted_remainder_bound_degree=34,
                                       angle='sumY*pi/40000000', scale='125*cos(angle)/81'),
                  input=dict(path=str(source.relative_to(ROOT)), sha256=digest(source)),
                  scripts={str(p.relative_to(ROOT)): digest(p) for p in scripts},
                  physical_failures_available=all_rows, physical_failures_screened=len(rows),
                  directional_failures_screened=2 * len(rows), counts=dict(counts),
                  order='interior_links, member, source, target; canonical source<target after full reciprocal validation',
                  first_rejections=first_rejections, records=results,
                  elapsed_seconds=time.monotonic() - began,
                  cache_counts=dict(scale=scale_interval.cache_info()._asdict(), vector=vector_info.cache_info()._asdict()))
    Path(args.output).write_text(json.dumps(report, indent=2) + '\n')
    print('COMPLETE ' + json.dumps(dict(counts=dict(counts), physical_paths=len(rows), elapsed_seconds=report['elapsed_seconds'], output=args.output)), flush=True)


if __name__ == '__main__':
    main()
