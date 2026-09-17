"""Axis-specific v27 precision witnesses and necessary vector enclosures.

The frozen native-integer candidate is assumed, not inferred. Grid positions
are target-conditioned witnesses. Relaxed vector feasibility is inconclusive;
an empty target set excludes even continuous shared-vertex positions because
the exact rational enclosure deliberately forgets endpoint consistency.
"""
import functools
import hashlib
import itertools
import json
import math
from fractions import Fraction as F
from pathlib import Path

from joint_integer_geometry import edge_vector, measure


def floor(v):
    return v.numerator // v.denominator


def ceil(v):
    return -floor(-v)


def pack(v):
    if isinstance(v, F):
        return [v.numerator, v.denominator]
    if isinstance(v, (tuple, list)):
        return [pack(x) for x in v]
    return v


def outward(lo, hi, denominator=10 ** 15):
    return F(floor(lo * denominator), denominator), F(ceil(hi * denominator), denominator)


def atan_small_interval(x, terms=24):
    total = sum((-1) ** k * x ** (2 * k + 1) / (2 * k + 1) for k in range(terms))
    next_term = (-1) ** terms * x ** (2 * terms + 1) / (2 * terms + 1)
    return min(total, total + next_term), max(total, total + next_term)


@functools.lru_cache(None)
def pi_interval():
    # Machin's identity, alternating arctangent bounds, then outward rounding.
    a, b = atan_small_interval(F(1, 5)), atan_small_interval(F(1, 239))
    return outward(16 * a[0] - 4 * b[1], 16 * a[1] - 4 * b[0], 10 ** 30)


def series_interval(x, sine=False, terms=16):
    # The omitted alternating tail decreases for 0 <= x <= pi/2.
    assert 0 <= x <= F(8, 5)
    start = 1 if sine else 0
    total = sum((-1) ** k * x ** (2 * k + start) / math.factorial(2 * k + start)
                for k in range(terms))
    next_term = (-1) ** terms * x ** (2 * terms + start) / math.factorial(2 * terms + start)
    return min(total, total + next_term), max(total, total + next_term)


@functools.lru_cache(None)
def first_quadrant_trig(degrees):
    assert 0 <= degrees <= 90
    if degrees == 0:
        return (F(1), F(1)), (F(0), F(0))
    if degrees == 90:
        return (F(0), F(0)), (F(1), F(1))
    p, q = pi_interval()
    lo, hi = degrees * p / 180, degrees * q / 180
    cosine = (series_interval(hi)[0], series_interval(lo)[1])
    sine = (series_interval(lo, True)[0], series_interval(hi, True)[1])
    return outward(*cosine), outward(*sine)


@functools.lru_cache(None)
def trig_degrees(degrees):
    degrees %= 360
    quadrant = floor(degrees / 90)
    reduced = degrees - 90 * quadrant
    c, s = first_quadrant_trig(reduced)
    negate = lambda interval: (-interval[1], -interval[0])
    return ((c, s), (negate(s), c), (negate(c), negate(s)), (s, negate(c)))[quadrant]


def product_interval(a, b):
    products = [x * y for x in a for y in b]
    return min(products), max(products)


def subtract_interval(a, b):
    return a[0] - b[1], a[1] - b[0]


def symmetric_nearest(v):
    return floor(v + F(1, 2)) if v >= 0 else -floor(-v + F(1, 2))


def nearest_norm(x, y):
    n = x * x + y * y
    r = math.isqrt(n)
    return r + (4 * n >= (2 * r + 1) ** 2)


@functools.lru_cache(None)
def certified_heading(x, y):
    if x == y == 0:
        raise ValueError('Zero vector has no heading')
    proposed = math.floor(math.degrees(math.atan2(y, x)) % 360 + .5) % 360
    lower_c, lower_s = trig_degrees(F(proposed) - F(1, 2))
    upper_c, upper_s = trig_degrees(F(proposed) + F(1, 2))
    # Cross(lower direction, vector)>0 and cross(vector, upper direction)>0.
    lower = subtract_interval(product_interval(lower_c, (F(y), F(y))),
                              product_interval(lower_s, (F(x), F(x))))
    upper = subtract_interval(product_interval(upper_s, (F(x), F(x))),
                              product_interval(upper_c, (F(y), F(y))))
    assert lower[0] > 0 and upper[0] > 0, (x, y, proposed, lower, upper)
    return proposed


def turn(a, b):
    return abs((b - a + 180) % 360 - 180)


def node_boxes(points, radius, axes):
    rx = radius if 'x' in axes else F(0)
    ry = radius if 'y' in axes else F(0)
    return [(F(x) - rx, F(x) + rx, F(y) - ry, F(y) + ry) for x, y in points]


def enclosed_edge(a, b):
    dx = b[0] - a[1], b[1] - a[0]
    dy = b[2] - a[3], b[3] - a[2]
    latitude = (a[2] + b[2]) * F(9, 1000000) / 2, (a[3] + b[3]) * F(9, 1000000) / 2
    assert 0 <= latitude[0] <= latitude[1] <= 90
    # Cosine is decreasing throughout this admitted northern latitude domain.
    lo = first_quadrant_trig(latitude[1])[0][0] * F(125, 81)
    hi = first_quadrant_trig(latitude[0])[0][1] * F(125, 81)
    scale = outward(lo, hi)
    projected_x = product_interval(dx, scale)
    integer_x = symmetric_nearest(projected_x[0]), symmetric_nearest(projected_x[1])
    integer_y = symmetric_nearest(dy[0]), symmetric_nearest(dy[1])
    vectors = []
    zero_enclosed = False
    for x in range(integer_x[0], integer_x[1] + 1):
        for y in range(integer_y[0], integer_y[1] + 1):
            if x == y == 0:
                zero_enclosed = True
            else:
                vectors.append(dict(vector=[x, y], heading=certified_heading(x, y), length=nearest_norm(x, y)))
    return dict(dx_interval=pack(dx), dy_interval=pack(dy), latitude_interval_degrees=pack(latitude),
                horizontal_scale_interval=pack(scale), projected_x_interval=pack(projected_x),
                rounded_x_interval=integer_x, rounded_y_interval=integer_y,
                vectors=vectors, zero_vector_enclosed=zero_enclosed)


def relaxed(points, radius, axes, target_length, angular_range):
    boxes = node_boxes(points, radius, axes)
    edges = [enclosed_edge(a, b) for a, b in zip(boxes, boxes[1:])]
    states = {(v['heading'], 0, 0) for v in edges[0]['vectors']}
    counts = [len(states)]
    for i, edge in enumerate(edges[1:], 1):
        following = set()
        for previous, length, angular in states:
            for v in edge['vectors']:
                contribution = v['length'] if i < len(edges) - 1 else 0
                following.add((v['heading'], length + contribution, angular + turn(previous, v['heading'])))
        states = following
        counts.append(len(states))
    pairs = {(l, a) for _, l, a in states}
    angular_by_length = {l: sorted(a for ll, a in pairs if ll == l) for l in sorted({l for l, _ in pairs})}
    product_size = math.prod(len(edge['vectors']) for edge in edges)
    directly_verified = False
    if product_size <= 1000000:
        direct = set()
        for sequence in itertools.product(*(edge['vectors'] for edge in edges)):
            length = sum(v['length'] for v in sequence[1:-1])
            angular = sum(min((b['heading'] - a['heading']) % 360, (a['heading'] - b['heading']) % 360)
                          for a, b in zip(sequence, sequence[1:]))
            direct.add((length, angular))
        assert direct == pairs
        directly_verified = True
    target_angular = angular_by_length.get(target_length, [])
    first_heads = sorted({v['heading'] for v in edges[0]['vectors']})
    last_heads = sorted({v['heading'] for v in edges[-1]['vectors']})
    parity = sorted({(b - a) % 2 for a in first_heads for b in last_heads})
    assert all(a % 2 in parity for _, a in pairs)
    return dict(axes=axes, radius=pack(radius), node_boxes=pack(boxes), edge_enclosures=edges,
                feasible_in_relaxation=any(angular_range[0] <= a <= angular_range[1] for a in target_angular),
                state_counts=counts, angular_values_by_length=angular_by_length,
                target_length_angular_values=target_angular,
                angular_minimum=min(a for _, a in pairs), angular_maximum=max(a for _, a in pairs),
                endpoint_headings=[first_heads, last_heads], permitted_angular_parities=parity,
                cartesian_vector_sequences=product_size, direct_enumeration_verified=directly_verified,
                limitation='Independent per-edge integer vector enclosure; adjacent endpoints need not agree. Feasibility is only necessary, not a geometry witness. Zero headings are unsupported by the frozen kernel and are excluded.')


def grid_solve(points, radius, axes, target_length, angular_range):
    offsets = list(itertools.product((-radius, F(0), radius) if 'x' in axes else (F(0),),
                                     (-radius, F(0), radius) if 'y' in axes else (F(0),)))
    exact_cells = [[(F(x) + dx, F(y) + dy) for dx, dy in offsets] for x, y in points]
    cells = [[tuple(map(float, p)) for p in options] for options in exact_cells]
    n, k = len(points), len(offsets)
    vectors = [[[tuple(map(int, edge_vector(a, b, 'native_integer'))) for b in cells[i + 1]]
                for a in cells[i]] for i in range(n - 1)]
    headings = [[[certified_heading(*v) if v != (0, 0) else None for v in row] for row in edge]
                for edge in vectors]
    length_values = [[[nearest_norm(*v) if 0 < i < n - 2 else 0 for v in row] for row in edge]
                     for i, edge in enumerate(vectors)]
    states = {(a, b, 0, 0): None for a, b in itertools.product(range(k), repeat=2)
              if headings[0][a][b] is not None}
    history = [states]
    for i in range(2, n):
        following = {}
        for key in states:
            a, b, length, angular = key
            for c in range(k):
                current = headings[i - 1][b][c]
                if current is None:
                    continue
                new_length = length + length_values[i - 1][b][c]
                new_angle = angular + turn(headings[i - 2][a][b], current)
                if new_length > target_length or new_angle > angular_range[1]:
                    continue
                successor = b, c, new_length, new_angle
                following.setdefault(successor, key)
        states = following
        history.append(states)
    matches = [key for key in states if key[2] == target_length and angular_range[0] <= key[3] <= angular_range[1]]
    result = dict(axes=axes, radius=pack(radius), offsets=pack(offsets), state_counts=[len(s) for s in history],
                  feasible_on_grid=bool(matches), limitation='Target-conditioned shared-vertex grid witness only; grid failure does not exclude continuous cells.')
    if not matches:
        return result
    key = matches[0]
    choices = [None] * n
    choices[-2], choices[-1] = key[:2]
    for stage in range(n - 2, 0, -1):
        key = history[stage][key]
        choices[stage - 1] = key[0]
    witness = [cells[i][choice] for i, choice in enumerate(choices)]
    exact_witness = [exact_cells[i][choice] for i, choice in enumerate(choices)]
    observed = measure(witness, 'nearest', 'nearest', 'native_integer')
    assert observed['length'] == target_length and angular_range[0] <= observed['angular'] <= angular_range[1]
    assert [[symmetric_nearest(v) for v in p] for p in exact_witness] == points
    # An independent rational interval check verifies each chosen integer vector
    # at the exact rational grid coordinates, not just their floating copies.
    exact_boxes = [(x, x, y, y) for x, y in exact_witness]
    certified = [enclosed_edge(a, b) for a, b in zip(exact_boxes, exact_boxes[1:])]
    assert all(len(e['vectors']) == 1 for e in certified)
    certified_vectors = [e['vectors'][0] for e in certified]
    independent_length = sum(v['length'] for v in certified_vectors[1:-1])
    independent_angular = sum(turn(a['heading'], b['heading']) for a, b in zip(certified_vectors, certified_vectors[1:]))
    assert (independent_length, independent_angular) == (observed['length'], observed['angular'])
    result.update(witness=witness, exact_rational_witness=pack(exact_witness), choices=choices,
                  vertex_offsets=pack([offsets[i] for i in choices]), measurement=observed,
                  rationally_certified_vectors=certified_vectors, resnaps_to_source=True)
    return result


def main():
    source_path = Path('outputs/metric-counterexamples-v26.json')
    blob = source_path.read_bytes()
    source = json.loads(blob)
    assert source['verified_manifest_files'] == 9
    cases = []
    for r in source['cases']:
        if 'SP3A' not in r['member']:
            continue
        row = {key: r[key] for key in ('member', 'source', 'target', 'points', 'prefix', 'angular_range')}
        trials = []
        for axes in ('x', 'y', 'xy'):
            radius = F(49, 100)
            enclosure = relaxed(r['points'], radius, axes, r['prefix'][2], r['angular_range'])
            grid = grid_solve(r['points'], radius, axes, r['prefix'][2], r['angular_range'])
            assert not grid['feasible_on_grid'] or enclosure['feasible_in_relaxation']
            trials.append(dict(axes=axes, radius=pack(radius), necessary_relaxation=enclosure, finite_grid=grid))
            print(r['source'], axes, 'relaxation:', enclosure['feasible_in_relaxation'], 'grid:', grid['feasible_on_grid'], flush=True)
        closed_y = relaxed(r['points'], F(1, 2), 'y', r['prefix'][2], r['angular_range'])
        row.update(trials=trials, closed_half_unit_y_relaxation=closed_y)
        cases.append(row)
    assert len(cases) == 2
    dependency_paths = [Path(__file__), Path('work/joint_integer_geometry.py'), Path('work/rounded_length_bounds.py')]
    out = dict(iso=source['iso'], verified_manifest_files=source['verified_manifest_files'],
               input_sha256={str(source_path): hashlib.sha256(blob).hexdigest()},
               code_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in dependency_paths},
               enclosure_method=dict(pi='Machin identity 16*atan(1/5)-4*atan(1/239), 24 alternating terms each; outward rational denominator 10^30',
                                     trig='16 alternating terms; monotonic latitude endpoint bounds; outward rational denominator 10^15',
                                     components='Exact rational interval products and symmetric nearest rounding of closed endpoints',
                                     headings='Floating atan2 proposes a degree; exact rational sine/cosine cross-products verify its open half-degree bin',
                                     norms='Integer square root and exact squared midpoint comparison',
                                     proof_scope='Every continuous position in the axis cells maps into an enumerated edge vector. Endpoint dependence is relaxed, so absence is a necessary exclusion. All relaxed DP pairs independently checked by Cartesian vector enumeration.'),
               cases=cases,
               limitations='Assumes the unproven frozen v25 geometry kernel and nearest coordinate-storage cells. X-only witnesses are constructed from target values, not recovered precision or evidence about vendor axes. A Y-only exclusion does not prove the vendor used extra X precision; another kernel or input can still explain the quantities. No source image or recovery map is modified.')
    Path('outputs/axis-precision-v27.json').write_text(json.dumps(out, indent=2) + '\n')


if __name__ == '__main__':
    main()
