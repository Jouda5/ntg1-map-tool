"""Continuous shared-vertex X cells for the *assumed* v25 geometry kernel.

Y is fixed.  Each edge therefore has a fixed positive cosine coefficient.
Exact rational enclosures of that coefficient yield two difference-constraint
problems: outer admits every real-coefficient solution; inner only admits
solutions valid for every coefficient in the enclosure.  A union-of-intervals
DP retains the current vertex offset, heading, length, and total turn.  Unlike
independent-edge relaxations, adjacent edges must share their endpoint.

This is a diagnostic feasibility solver, not a precision decoder: targets are
inputs and witnesses must never be treated as recovered vendor coordinates.
"""
import argparse
from dataclasses import dataclass
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

from axis_precision_probe import (
    certified_heading, first_quadrant_trig, nearest_norm, pack,
    product_interval, symmetric_nearest, turn,
)


@dataclass(frozen=True)
class Interval:
    lo: F
    hi: F
    lc: bool = True
    hc: bool = True

    @property
    def empty(self):
        return self.lo > self.hi or (self.lo == self.hi and not (self.lc and self.hc))

    def contains(self, value):
        return (self.lo < value or (self.lc and self.lo == value)) and (value < self.hi or (self.hc and value == self.hi))

    def intersect(self, other):
        lo, hi = max(self.lo, other.lo), min(self.hi, other.hi)
        return Interval(lo, hi, self.contains(lo) and other.contains(lo),
                        self.contains(hi) and other.contains(hi))

    def add(self, other):
        return Interval(self.lo + other.lo, self.hi + other.hi,
                        self.lc and other.lc, self.hc and other.hc)

    def negate(self):
        return Interval(-self.hi, -self.lo, self.hc, self.lc)

    def shift(self, value):
        return Interval(self.lo + value, self.hi + value, self.lc, self.hc)

    def point(self):
        if self.empty:
            raise ValueError('An empty interval has no witness')
        return (self.lo + self.hi) / 2

    def encoded(self):
        return dict(lower=pack(self.lo), upper=pack(self.hi),
                    lower_closed=self.lc, upper_closed=self.hc)


def union(intervals):
    """Canonical disjoint union; touching open endpoints remain separate."""
    ordered = sorted((v for v in intervals if not v.empty), key=lambda v: (v.lo, not v.lc, v.hi))
    result = []
    for current in ordered:
        if not result:
            result.append(current)
            continue
        previous = result[-1]
        if current.lo < previous.hi or (current.lo == previous.hi and (current.lc or previous.hc)):
            hi = max(previous.hi, current.hi)
            hc = ((previous.hi == hi and previous.hc) or (current.hi == hi and current.hc))
            result[-1] = Interval(previous.lo, hi, previous.lc, hc)
        else:
            result.append(current)
    return result


def rounding_bin(value):
    """Symmetric nearest, with exact half ties away from zero."""
    return Interval(F(value) - F(1, 2), F(value) + F(1, 2), value > 0, value < 0)


def cell(x, radius, closed_cells=False):
    if radius == F(1, 2) and not closed_cells:
        return rounding_bin(x).shift(-x)
    return Interval(-radius, radius)


def scale_interval(a, b):
    latitude = F(a[1] + b[1]) * F(9, 2000000)
    if not 0 <= latitude < 90:
        raise ValueError('Only northern positive-cosine coefficients are admitted')
    lo, hi = first_quadrant_trig(latitude)[0]
    return lo * F(125, 81), hi * F(125, 81)


def preimage(value, scale, mode):
    """X difference interval mapping to one rounded component.

    For positive scale, division preserves bin endpoint inclusion. The union
    (outer) or intersection (inner) over a connected positive scale interval
    has endpoints at its extrema, also when a bin crosses zero.
    """
    if mode not in ('inner', 'outer') or not 0 < scale[0] <= scale[1]:
        raise ValueError('Invalid coefficient interval or enclosure mode')
    target = rounding_bin(value)
    lower = [target.lo / s for s in scale]
    upper = [target.hi / s for s in scale]
    return Interval((min if mode == 'outer' else max)(lower),
                    (max if mode == 'outer' else min)(upper), target.lc, target.hc)


def edge_options(a, b, radius, mode, scale=None):
    dx, dy = b[0] - a[0], b[1] - a[1]
    scale = scale_interval(a, b) if scale is None else scale
    projected = product_interval((F(dx) - 2 * radius, F(dx) + 2 * radius), scale)
    low, high = map(symmetric_nearest, projected)
    result = []
    for x in range(low, high + 1):
        if x == dy == 0:
            continue  # The frozen kernel has no zero-vector heading.
        difference = preimage(x, scale, mode).shift(-dx)
        if difference.intersect(Interval(-2 * radius, 2 * radius)).empty:
            continue
        result.append(dict(x=x, y=dy, heading=certified_heading(x, dy),
                           length=nearest_norm(x, dy), difference=difference))
    return result


def check_inputs(points, radius, target_length, angular_range):
    if (len(points) < 4 or not isinstance(radius, F) or not 0 <= radius <= F(1, 2)
            or not isinstance(target_length, int) or target_length < 0
            or len(angular_range) != 2 or not all(isinstance(v, int) for v in angular_range)
            or not 0 <= angular_range[0] <= angular_range[1]
            or any(len(p) != 2 or any(type(v) is not int for v in p) for p in points)):
        raise ValueError('Expected integer points/targets, >=4 vertices, and rational radius in [0,1/2]')


def feasible(points, radius, target_length, angular_range, mode, max_states=500000,
             max_intervals=1000000, scales=None, closed_cells=False):
    """Complete DP for one rational interval constraint problem.

    Optional exact rational scales make this an exact solver for that explicit
    model.  With cosine bounds, outer failure proves exclusion; inner success
    proves a witness. Resource exhaustion is always reported as inconclusive.
    """
    check_inputs(points, radius, target_length, angular_range)
    if scales is not None and len(scales) != len(points) - 1:
        raise ValueError('One scale enclosure per edge is required')
    options = [edge_options(a, b, radius, mode, None if scales is None else scales[i])
               for i, (a, b) in enumerate(zip(points, points[1:]))]
    cells = [cell(p[0], radius, closed_cells) for p in points]
    count = len(options)
    suffix_min, suffix_max = [0] * (count + 1), [0] * (count + 1)
    for i in range(count - 1, -1, -1):
        contributions = [v['length'] if 0 < i < count - 1 else 0 for v in options[i]]
        if not contributions:
            return dict(mode=mode, complete=True, feasible=False, reason='No supported vector for an edge',
                        state_counts=[], interval_counts=[])
        suffix_min[i] = suffix_min[i + 1] + min(contributions)
        suffix_max[i] = suffix_max[i + 1] + max(contributions)

    history = []
    states = {}
    for v in options[0]:
        interval = cells[0].add(v['difference']).intersect(cells[1])
        if not interval.empty:
            states.setdefault((v['heading'], 0, 0), []).append(interval)
    states = {key: union(values) for key, values in states.items()}
    state_counts, interval_counts = [], []
    for stage in range(count):
        if stage:
            following = {}
            for (previous, length, angular), intervals in states.items():
                for v in options[stage]:
                    nl = length + (v['length'] if stage < count - 1 else 0)
                    na = angular + turn(previous, v['heading'])
                    if (na > angular_range[1] or nl + suffix_min[stage + 1] > target_length
                            or nl + suffix_max[stage + 1] < target_length):
                        continue
                    transitioned = [value.add(v['difference']).intersect(cells[stage + 1]) for value in intervals]
                    transitioned = [value for value in transitioned if not value.empty]
                    if transitioned:
                        following.setdefault((v['heading'], nl, na), []).extend(transitioned)
            states = {key: union(values) for key, values in following.items()}
        state_counts.append(len(states))
        interval_counts.append(sum(map(len, states.values())))
        if len(states) > max_states or interval_counts[-1] > max_intervals:
            return dict(mode=mode, complete=False, feasible=None, reason='Resource limit',
                        state_counts=state_counts, interval_counts=interval_counts)
        history.append(states)
        if not states:
            break
    matches = [key for key in states if key[1] == target_length and angular_range[0] <= key[2] <= angular_range[1]] if len(history) == count else []
    result = dict(mode=mode, complete=True, feasible=bool(matches),
                  state_counts=state_counts, interval_counts=interval_counts,
                  matching_final_states=len(matches),
                  matching_final_offsets=[dict(heading=key[0], length=key[1], angular=key[2],
                                               intervals=[v.encoded() for v in states[key]]) for key in matches])
    if not matches:
        return result

    # Backtrack from a rational point in the exact reachable interval union.
    key = matches[0]
    offsets = [None] * len(points)
    offsets[-1] = states[key][0].point()
    vectors = [None] * count
    for stage in range(count - 1, 0, -1):
        found = False
        for v in options[stage]:
            if v['heading'] != key[0]:
                continue
            prior_length = key[1] - (v['length'] if stage < count - 1 else 0)
            constraint = v['difference'].negate().shift(offsets[stage + 1])
            for prior_key, intervals in history[stage - 1].items():
                if prior_key[1] != prior_length or prior_key[2] + turn(prior_key[0], key[0]) != key[2]:
                    continue
                candidates = [interval.intersect(constraint) for interval in intervals]
                candidates = [interval for interval in candidates if not interval.empty]
                if candidates:
                    offsets[stage] = candidates[0].point()
                    vectors[stage] = [v['x'], v['y']]
                    key = prior_key
                    found = True
                    break
            if found:
                break
        if not found:
            raise AssertionError('Missing shared-vertex predecessor')
    for v in options[0]:
        if v['heading'] == key[0]:
            candidate = cells[0].intersect(v['difference'].negate().shift(offsets[1]))
            if not candidate.empty:
                offsets[0] = candidate.point()
                vectors[0] = [v['x'], v['y']]
                break
    assert all(v is not None for v in offsets) and all(v is not None for v in vectors)
    witness = [[F(p[0]) + offset, F(p[1])] for p, offset in zip(points, offsets)]
    result.update(vertex_offsets=pack(offsets), exact_rational_witness=pack(witness),
                  integer_vectors=vectors,
                  resnaps_to_source=all([symmetric_nearest(v) for v in p] == q for p, q in zip(witness, points)))
    return result


def verify_witness(points, result, target_length, angular_range, radius, scales=None):
    """Independent forward check of an inner witness using interval products."""
    witness = [[F(*v) for v in p] for p in result['exact_rational_witness']]
    vectors, margins = [], []
    for i, (a, b) in enumerate(zip(witness, witness[1:])):
        dx = b[0] - a[0]
        scale = scale_interval(points[i], points[i + 1]) if scales is None else scales[i]
        projected = product_interval((dx, dx), scale)
        xlo, xhi = map(symmetric_nearest, projected)
        assert xlo == xhi, (i, projected, xlo, xhi)
        y = b[1] - a[1]
        assert y.denominator == 1
        vectors.append([xlo, int(y)])
        bin_ = rounding_bin(xlo)
        margins.append(min(projected[0] - bin_.lo, bin_.hi - projected[1]))
    assert vectors == result['integer_vectors']
    length = sum(nearest_norm(*v) for v in vectors[1:-1])
    headings = [certified_heading(*v) for v in vectors]
    angular = sum(turn(a, b) for a, b in zip(headings, headings[1:]))
    assert length == target_length and angular_range[0] <= angular <= angular_range[1]
    assert all(abs(a[0] - b[0]) <= radius and a[1] == b[1] for a, b in zip(witness, points))
    return dict(length=length, angular=angular, headings=headings,
                minimum_projected_component_margin=pack(min(margins)),
                independently_certified=True)


def solve(points, radius, target_length, angular_range, **kwargs):
    outer = feasible(points, radius, target_length, angular_range, 'outer', **kwargs)
    result = dict(radius=pack(radius),
                  cell_boundaries=('closed symmetric cells; includes both storage-boundary ties'
                                   if kwargs.get('closed_cells') else 'nearest storage cells; exact half ties away from zero'),
                  outer=outer)
    if not outer['complete']:
        result['status'] = 'resource_inconclusive'
        return result
    if not outer['feasible']:
        result['status'] = 'continuous_x_rejected'
        return result
    inner = feasible(points, radius, target_length, angular_range, 'inner', **kwargs)
    result['inner'] = inner
    if not inner['complete']:
        result['status'] = 'resource_inconclusive'
    elif not inner['feasible']:
        result['status'] = 'coefficient_boundary_inconclusive'
    else:
        result['status'] = 'continuous_x_witness'
        result['witness_verification'] = verify_witness(points, inner, target_length, angular_range, radius,
                                                        scales=kwargs.get('scales'))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', default='outputs/metric-counterexamples-v26.json')
    parser.add_argument('--output', default='outputs/shared-x-precision-v28.json')
    parser.add_argument('--all', action='store_true', help='Include all input cases; default selects SP3A')
    parser.add_argument('--radius', default='1/2')
    parser.add_argument('--closed-cells', action='store_true', help='Admit both storage-boundary ties; stronger exclusion scope')
    parser.add_argument('--screen-input', help='Completed broad screen report; append shortest fresh relaxed-feasible N=3 cases')
    parser.add_argument('--screen-limit', type=int, default=1000)
    parser.add_argument('--geometry-input', default='outputs/integer-geometry-validation-v25.json')
    parser.add_argument('--stop-first-shared-rejection', action='store_true')
    args = parser.parse_args()
    source_path = Path(args.input)
    blob = source_path.read_bytes()
    source = json.loads(blob)
    selected = [row for row in source['cases'] if args.all or 'SP3A' in row['member']]
    input_hashes = {str(source_path): hashlib.sha256(blob).hexdigest()}
    if args.screen_input:
        screen_path, geometry_path = Path(args.screen_input), Path(args.geometry_input)
        screen_blob, geometry_blob = screen_path.read_bytes(), geometry_path.read_bytes()
        input_hashes.update({str(screen_path): hashlib.sha256(screen_blob).hexdigest(),
                             str(geometry_path): hashlib.sha256(geometry_blob).hexdigest()})
        screen, geometry = json.loads(screen_blob), json.loads(geometry_blob)
        key = lambda row: (row['member'], row['source'], row['target'])
        lookup = {key(row): row for row in geometry['records']}
        control = lookup[('ED722_DE3X_1.xac', 92434, 92466)]
        selected.append(dict(control, role='independent_edge_rejection_control'))
        candidates = sorted((row for row in screen['records'] if row['cohort'] == 'fresh'
                            and row['outcome'] == 'relaxed_feasible' and row['interior_links'] == 3),
                            key=key)[:args.screen_limit]
        selected.extend(dict(lookup[key(row)], role='shared_endpoint_screen') for row in candidates)
    cases = []
    for row in selected:
        target_length = row.get('target_length', row.get('prefix', [None, None, None])[2])
        result = solve(row['points'], F(args.radius), target_length, row['angular_range'], closed_cells=args.closed_cells)
        record = {key: row[key] for key in ('member', 'source', 'target', 'points', 'angular_range')}
        record.update(target_length=target_length, analysis=result)
        if 'role' in row:
            record['role'] = row['role']
        cases.append(record)
        print(row['member'], row['source'], row['target'], result['status'],
              'peak states', max(result['outer']['state_counts'], default=0), flush=True)
        if (args.stop_first_shared_rejection and row.get('role') == 'shared_endpoint_screen'
                and result['status'] == 'continuous_x_rejected'):
            break
    paths = [Path(__file__), Path('work/axis_precision_probe.py')]
    output = dict(input_sha256=input_hashes,
                  code_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},
                  selection=dict(screen_limit=args.screen_limit if args.screen_input else None,
                                 stop_first_shared_rejection=args.stop_first_shared_rejection,
                                 closed_cells=args.closed_cells,
                                 ordering='Fresh cohort, source<target screen records with 3 interior links and relaxed_feasible; sort(member,source,target)',
                                 cases_processed=len(cases)),
                  method='Exact rational interval unions retain shared X offsets per vertex and heading/L/A state. Outer scale preimages admit every cosine coefficient within rigorously enclosed bounds; inner preimages guarantee chosen integer vectors for every enclosed coefficient. Exact half-open rounding bins are retained.',
                  limitations='Conditional on the unproven v25 real-arithmetic geometry kernel and stated coordinate cells. Cosine is enclosed as a real function; witnesses are independently checked with rational interval products, not binary64 coordinate subtraction. Target-conditioned witnesses are not recovered source precision. Source images and maps are never opened or modified. Zero-vector headings remain unsupported.',
                  cases=cases)
    Path(args.output).write_text(json.dumps(output, indent=2) + '\n')


if __name__ == '__main__':
    main()
