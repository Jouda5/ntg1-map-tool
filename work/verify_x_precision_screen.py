"""Independent v28 X-only necessary-condition verifier.

The generator is deliberately not imported. Directed Decimal interval
arithmetic bounds cosine, and a backward angular-bitset traversal decides the
relaxed target pair. Reusing the v25 cohort is not fresh model validation.
"""
import argparse
import collections
import functools
import hashlib
import itertools
import json
import math
from decimal import Context, Decimal as D, ROUND_CEILING, ROUND_FLOOR
from fractions import Fraction as F
from pathlib import Path


LOW = Context(prec=60, rounding=ROUND_FLOOR)
HIGH = Context(prec=60, rounding=ROUND_CEILING)
PI_LO = D('3.14159265358979323846264338327950288419716939937510')
PI_HI = D('3.14159265358979323846264338327950288419716939937511')


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def verify_pi_bracket():
    def arctangent(q):
        x = F(1, q)
        # Even partial sum ends on a negative term, hence bounds from below.
        partial = sum((-1) ** k * x ** (2 * k + 1) / (2 * k + 1)
                      for k in range(40))
        return partial, partial + x ** 81 / 81
    a, b = arctangent(5), arctangent(239)
    assert F(PI_LO) < 16 * a[0] - 4 * b[1]
    assert 16 * a[1] - 4 * b[0] < F(PI_HI)


def cosine_at_interval(x):
    """Alternating cosine polynomial in positive x, with interval operations.

    Twenty terms end negative; the next term is positive and bounds the tail.
    Every operation rounds outward at 60 significant decimal digits.
    """
    lo, hi = x
    assert 0 <= lo <= hi <= D('1.571')
    square = LOW.multiply(lo, lo), HIGH.multiply(hi, hi)
    term_lo = term_hi = D(1)
    sum_lo = sum_hi = D(1)
    for k in range(1, 20):
        denominator = D((2 * k - 1) * (2 * k))
        term_lo = LOW.divide(LOW.multiply(term_lo, square[0]), denominator)
        term_hi = HIGH.divide(HIGH.multiply(term_hi, square[1]), denominator)
        if k % 2:
            sum_lo = LOW.subtract(sum_lo, term_hi)
            sum_hi = HIGH.subtract(sum_hi, term_lo)
        else:
            sum_lo = LOW.add(sum_lo, term_lo)
            sum_hi = HIGH.add(sum_hi, term_hi)
    next_hi = HIGH.divide(HIGH.multiply(term_hi, square[1]), D(39 * 40))
    return sum_lo, HIGH.add(sum_hi, next_hi)


@functools.lru_cache(None)
def scale_interval(ysum):
    assert isinstance(ysum, int) and 0 <= ysum <= 20000000
    # ((y0+y1)/2) * 9e-6 degrees * pi/180 = ysum*pi/40e6.
    angle = (LOW.divide(LOW.multiply(D(ysum), PI_LO), D(40000000)),
             HIGH.divide(HIGH.multiply(D(ysum), PI_HI), D(40000000)))
    c = cosine_at_interval(angle)
    return (LOW.divide(LOW.multiply(c[0], D(125)), D(81)),
            HIGH.divide(HIGH.multiply(c[1], D(125)), D(81)))


def nearest_decimal(x):
    # Do not use the process-wide Decimal context: it has only 28 digits.
    if x >= 0:
        return int(LOW.add(x, D('.5')).to_integral_value(rounding=ROUND_FLOOR))
    return -int(LOW.add(x.copy_negate(), D('.5')).to_integral_value(rounding=ROUND_FLOOR))


@functools.lru_cache(None)
def norm_heading(x, y):
    assert x or y
    n = x * x + y * y
    r = math.isqrt(n)
    length = r + (n - r * r > r)
    # A north-origin atan2 gives an expression different from the generator's
    # usual east-origin expression. Half-degree bins are certified separately.
    heading = int(math.floor((90 - math.degrees(math.atan2(x, y))) % 360 + .5)) % 360
    return length, heading


def options(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    scale = scale_interval(a[1] + b[1])
    lows, highs = [], []
    for delta in (dx - 1, dx + 1):
        for coefficient in scale:
            lows.append(LOW.multiply(D(delta), coefficient))
            highs.append(HIGH.multiply(D(delta), coefficient))
    xmin, xmax = nearest_decimal(min(lows)), nearest_decimal(max(highs))
    result = []
    zero = False
    for x in range(xmin, xmax + 1):
        if x == dy == 0:
            zero = True
            continue
        length, heading = norm_heading(x, dy)
        result.append((x, dy, length, heading))
    return result, zero


def distance(a, b):
    delta = abs(a - b)
    return min(delta, 360 - delta)


def backward_reachable(edges, target_length, angular_range):
    """Reachable angles at target length, backwards with exact integer sets.

    Map (current heading, accumulated interior length) to an angular bitset.
    This permits distinct endpoints on adjacent links and is only necessary.
    """
    n = len(edges)
    if not all(edges):
        return 0
    amin, amax = angular_range
    mask = (1 << (amax + 1)) - 1
    prefix_min, prefix_max = [0], [0]
    for i, edge in enumerate(edges):
        lengths = [v[2] for v in edge] if 0 < i < n - 1 else [0]
        prefix_min.append(prefix_min[-1] + min(lengths))
        prefix_max.append(prefix_max[-1] + max(lengths))
    states = {(v[3], 0): 1 for v in edges[-1]}
    for i in range(n - 2, -1, -1):
        following = {}
        for x, y, length, heading in edges[i]:
            contribution = length if 0 < i < n - 1 else 0
            for (next_heading, done_length), bits in states.items():
                new_length = done_length + contribution
                remaining = target_length - new_length
                if not prefix_min[i] <= remaining <= prefix_max[i]:
                    continue
                shifted = (bits << distance(heading, next_heading)) & mask
                if shifted:
                    key = (heading, new_length)
                    following[key] = following.get(key, 0) | shifted
        states = following
        if not states:
            break
    reachable = 0
    for (heading, length), bits in states.items():
        if length == target_length:
            reachable |= bits
    return reachable & ~((1 << amin) - 1)


def direct_reachable(edges, target_length, angular_range):
    amin, amax = angular_range
    bits = 0
    for sequence in itertools.product(*edges):
        if sum(v[2] for v in sequence[1:-1]) != target_length:
            continue
        angular = sum(distance(a[3], b[3]) for a, b in zip(sequence, sequence[1:]))
        if amin <= angular <= amax:
            bits |= 1 << angular
    return bits


def group_source(source):
    groups = collections.defaultdict(list)
    fresh = set(source['selection']['fresh_members'])
    regression = set(source['selection']['regression_members'])
    assert not fresh & regression
    for row in source['records']:
        key = row['member'], frozenset((row['source'], row['target']))
        assert len(key[1]) == 2
        groups[key].append(row)
    selected = []
    counts = collections.Counter()
    for key, pair in groups.items():
        assert len(pair) == 2
        a, b = pair
        assert (a['source'], a['target']) == (b['target'], b['source'])
        assert a['points'] == b['points'][::-1]
        assert a['descriptors'] == b['descriptors'][::-1]
        assert a['prefix'][1:] == b['prefix'][1:]
        for field in ('angular_range', 'weight', 'factor', 'joint_match', 'interior_links'):
            assert a[field] == b[field]
        assert len(a['points']) == a['interior_links'] + 3
        assert a['member'] in fresh | regression
        cohort = 'reused_v25_fresh' if a['member'] in fresh else 'reused_regression'
        counts[cohort + '_physical'] += 1
        if not a['joint_match']:
            counts[cohort + '_failures_physical'] += 1
            # Independently select by point sequence rather than addresses.
            selected.append(min(pair, key=lambda r: tuple(map(tuple, r['points']))))
    return selected, dict(counts), len(groups)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--report', default='outputs/x-precision-screen-v28.json')
    parser.add_argument('--prepare', action='store_true', help='Calculate independent results before screen is complete.')
    args = parser.parse_args()
    verify_pi_bracket()
    source_path = Path('outputs/integer-geometry-validation-v25.json')
    source_blob = source_path.read_bytes()
    source = json.loads(source_blob)
    selected, counts, physical = group_source(source)
    fresh_members = set(source['selection']['fresh_members'])
    assert source['verified_manifest_files'] == 9
    print('Independent selection:', counts, flush=True)
    results = []
    direct_checks = 0
    zero_rows = 0
    for index, row in enumerate(selected):
        edge_results = [options(a, b) for a, b in zip(row['points'], row['points'][1:])]
        edges = [result[0] for result in edge_results]
        zero_rows += any(result[1] for result in edge_results)
        full_range = (0, row['angular_range'][1])
        bits = backward_reachable(edges, row['prefix'][2], full_range)
        product_size = math.prod(map(len, edges))
        if product_size <= 1024:
            assert bits == direct_reachable(edges, row['prefix'][2], full_range)
            direct_checks += 1
        entry = dict(member=row['member'], source=min(row['source'], row['target']),
                     target=max(row['source'], row['target']),
                     cohort='fresh' if row['member'] in fresh_members else 'regression',
                     feasible_in_relaxation=bool(bits >> row['angular_range'][0]),
                     zero_vector_enclosed=any(result[1] for result in edge_results),
                     reachable_target_angular=[a for a in range(row['angular_range'][1] + 1) if bits & (1 << a)],
                     interior_links=row['interior_links'], target_length=row['prefix'][2], angular_range=row['angular_range'])
        # Source-address orientation makes this stable for comparison only.
        if row['source'] > row['target']:
            edges = [[(-v[0], -v[1], v[2], (v[3] + 180) % 360) for v in edge][::-1] for edge in edges[::-1]]
        entry['vectors'] = [sorted([list(v) for v in edge]) for edge in edges]
        entry['length_bounds'] = [sum(min(v[2] for v in edge) for edge in edges[1:-1]),
                                  sum(max(v[2] for v in edge) for edge in edges[1:-1])]
        results.append(entry)
        if (index + 1) % 2000 == 0:
            print('Verified traversal', index + 1, '/', len(selected), flush=True)
    # The v27 exact rational helper certifies every distinct angular bin used
    # by the independent traversal; it is not imported by the v28 generator.
    from axis_precision_probe import certified_heading
    heading_checks = 0
    for x, y in set((v[0], v[1]) for r in results for edge in r['vectors'] for v in edge):
        assert norm_heading(x, y)[1] == certified_heading(x, y)
        heading_checks += 1
    output = dict(verified=False, iso=source['iso'], verified_manifest_files=9,
                  input_sha256={source_path.name:sha(source_blob)},
                  method='Unordered reciprocal grouping and point-sequence orientation; directed 60-digit Decimal cosine intervals certified by rational Machin pi bounds and alternating-series remainder; north-origin headings with exact rational half-degree-bin certification; backward suffix traversal with angular bitsets; Cartesian enumeration on all products <=1024.',
                  counts=counts, reciprocal_pairs=physical,
                  checked_physical_failures=len(results), direct_cartesian_checks=direct_checks,
                  rational_heading_checks=heading_checks, unique_latitude_sums=scale_interval.cache_info().currsize,
                  zero_vector_enclosed_paths=zero_rows, results=results,
                  limitation='This reuses the existing v25 cohort. Feasible relaxed sequences need not share endpoint positions; they are neither recovered coordinates nor validation of a production quantity generator. Zero-vector positions are excluded because the frozen candidate has no heading for them.')
    if not args.prepare:
        report_path = Path(args.report)
        report_blob = report_path.read_bytes()
        report = json.loads(report_blob)
        # Schema adapter is completed after the sibling publishes its report.
        compare_report(report, output)
        output['input_sha256'][report_path.name] = sha(report_blob)
        output['verified'] = True
    output['input_sha256'][Path(__file__).name] = sha(Path(__file__).read_bytes())
    Path('outputs/x-precision-verification-v28.json').write_text(json.dumps(output, indent=2) + '\n')
    print('Independent result:', len(results), 'failures;', sum(r['feasible_in_relaxation'] for r in results), 'relaxed feasible; direct checks:', direct_checks, flush=True)


def compare_report(report, independent):
    assert report['input']['sha256'] == independent['input_sha256']['integer-geometry-validation-v25.json']
    assert report['physical_failures_available'] == report['physical_failures_screened'] == len(independent['results'])
    assert report['directional_failures_screened'] == 2 * len(independent['results'])
    for path, expected in report['scripts'].items():
        assert sha(Path(path).read_bytes()) == expected, ('script changed', path)
    original = {(r['member'], r['source'], r['target']): r for r in report['records']}
    assert len(original) == len(report['records']) == len(independent['results'])
    counts = collections.Counter()
    for row in independent['results']:
        key = row['member'], row['source'], row['target']
        other = original[key]
        assert row['feasible_in_relaxation'] == (other['outcome'] == 'relaxed_feasible'), key
        assert other['outcome'] in ('relaxed_feasible', 'rejected'), (key, other['outcome'])
        assert row['reachable_target_angular'] == other['target_angular_values'], key
        assert row['length_bounds'] == other['length_bounds'], key
        for field in ('interior_links', 'target_length', 'angular_range', 'cohort'):
            assert row[field] == other[field], (key, field)
        assert [len(edge) for edge in row['vectors']] == other['vector_option_counts'], key
        assert row['zero_vector_enclosed'] == bool(other['zero_vector_edges']), key
        counts[other['cohort'] + ':' + other['outcome']] += 1
    assert dict(counts) == report['counts']
    independent['verified_screen_counts'] = dict(counts)
    order_key = lambda r: (r['interior_links'], r['member'], r['source'], r['target'])
    assert report['records'] == sorted(report['records'], key=order_key)
    minima = {}
    for cohort in ('fresh', 'regression'):
        first_independent = min((r for r in independent['results']
                                 if r['cohort'] == cohort and not r['feasible_in_relaxation']), key=order_key)
        first_reported = report['first_rejections'][cohort]['source_record']
        assert order_key(first_independent) == order_key(first_reported)
        minima[cohort] = dict(zip(('interior_links', 'member', 'source', 'target'), order_key(first_independent)))
    independent['verified_first_rejections_in_stated_order'] = minima
    independent['rejected_paths_with_zero_vector_enclosed'] = sum(
        r['zero_vector_enclosed'] and not r['feasible_in_relaxation'] for r in independent['results'])
    # Store a full angular certificate for the first failure, independent of
    # the source target's upper bound used to prune the main traversal.
    first = report['first_rejections']['fresh']
    record = first['source_record']
    edges = [options(a, b)[0] for a, b in zip(record['points'], record['points'][1:])]
    full = backward_reachable(edges, record['prefix'][2], (0, 180 * (len(edges) - 1)))
    direct = direct_reachable(edges, record['prefix'][2], (0, 180 * (len(edges) - 1)))
    assert full == direct
    independent['first_fresh_rejection_full_certificate'] = dict(
        member=record['member'], source=record['source'], target=record['target'],
        target_length=record['prefix'][2], target_angular=record['angular_range'],
        all_angular_values_at_target_length=[a for a in range(full.bit_length()) if full & (1 << a)],
        cartesian_sequences=math.prod(map(len, edges)),
        vectors=[[list(v) for v in edge] for edge in edges])


if __name__ == '__main__':
    main()
