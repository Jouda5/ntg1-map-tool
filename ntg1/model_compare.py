"""Compare two road models geometrically (ROADMAP M5): coverage and attribute agreement.

    report = compare(xac_model, osm_model)

Both networks are sampled every ``step`` metres; a sample is covered when a
link of the other model passes within ``tol`` metres. Samples of ``b`` count
only where ``a`` has a node within ``area`` metres (so an extract larger than
the tile doesn't count as missing roads). For covered samples of ``a``, the
nearest ``b`` link's functional class and travel direction are compared.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict

from .model import RoadModel


class _Grid:
    def __init__(self, cell: float):
        self.cell = cell
        self.cells = defaultdict(list)

    def add(self, key, item, x0, y0, x1, y1):
        c = self.cell
        for cx in range(int(min(x0, x1) // c) - 1, int(max(x0, x1) // c) + 2):
            for cy in range(int(min(y0, y1) // c) - 1, int(max(y0, y1) // c) + 2):
                self.cells[(cx, cy)].append(item)

    def near(self, x, y):
        return self.cells.get((int(x // self.cell), int(y // self.cell)), ())


def _frame(models):
    ys = [p[1] for m in models for p in m.nodes.values()]
    lat0 = (sum(ys) / len(ys)) * 0.000009 if ys else 0
    kx = 111320 * math.cos(math.radians(lat0)) / 72000
    ky = 111320 * 0.000009
    return lambda p: (p[0] * kx, p[1] * ky)


def _segments(model: RoadModel, to_m):
    for link in model.links.values():
        pts = [model.nodes[link.start]] + list(link.shape) + [model.nodes[link.end]]
        mp = [to_m(p) for p in pts]
        for a, b in zip(mp, mp[1:]):
            yield link, a, b


def _dist(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    ll = dx * dx + dy * dy
    t = 0 if ll == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy), (dx, dy)


def compare(a: RoadModel, b: RoadModel, step: float = 10.0, tol: float = 15.0, area: float = 150.0) -> dict:
    to_m = _frame([a, b])
    grid_b, grid_a_nodes = _Grid(tol * 2), _Grid(area)
    for link, p, q in _segments(b, to_m):
        grid_b.add(None, (link, p, q), p[0], p[1], q[0], q[1])
    for n in a.nodes.values():
        x, y = to_m(n)
        grid_a_nodes.add(None, (x, y), x, y, x, y)
    grid_a = _Grid(tol * 2)
    for link, p, q in _segments(a, to_m):
        grid_a.add(None, (link, p, q), p[0], p[1], q[0], q[1])

    def sample(model):
        for link, p, q in _segments(model, to_m):
            seg = math.hypot(q[0] - p[0], q[1] - p[1])
            n = max(1, int(seg // step))
            for i in range(n):
                f = (i + 0.5) / n
                yield link, (p[0] + f * (q[0] - p[0]), p[1] + f * (q[1] - p[1])), seg / n, (q[0] - p[0], q[1] - p[1])

    def nearest(grid, pt):
        best = None
        for link, p, q in grid.near(*pt):
            d, v = _dist(pt, p, q)
            if d <= tol and (best is None or d < best[0]):
                best = (d, link, v)
        return best

    cov_a, len_a = Counter(), Counter()
    classes, directions = Counter(), Counter()
    for link, pt, length, v in sample(a):
        len_a[link.functional_class] += length
        hit = nearest(grid_b, pt)
        if hit:
            cov_a[link.functional_class] += length
            other = hit[1]
            classes[(link.functional_class, other.functional_class)] += length
            same = (v[0] * hit[2][0] + v[1] * hit[2][1]) >= 0
            d_other = other.direction if same else {"forward": "backward", "backward": "forward"}.get(
                other.direction, other.direction)
            directions[(link.direction, d_other)] += length

    cov_b, len_b = Counter(), Counter()
    for link, pt, length, v in sample(b):
        if not any(math.hypot(pt[0] - x, pt[1] - y) <= area for x, y in grid_a_nodes.near(*pt)):
            continue
        len_b[link.functional_class] += length
        if nearest(grid_a, pt):
            cov_b[link.functional_class] += length

    def share(c, n):
        return {k: round(c[k] / n[k], 3) for k in sorted(n) if n[k] > 0}

    agree = sum(v for (x, y), v in classes.items() if x == y)
    near = sum(v for (x, y), v in classes.items() if abs(x - y) <= 1)
    dir_ok = sum(v for (x, y), v in directions.items() if x == y)
    return {
        "a_km": round(sum(len_a.values()) / 1000, 1), "b_km_in_area": round(sum(len_b.values()) / 1000, 1),
        "a_covered_by_b": round(sum(cov_a.values()) / max(sum(len_a.values()), 1), 3),
        "a_covered_by_class": share(cov_a, len_a),
        "b_covered_by_a": round(sum(cov_b.values()) / max(sum(len_b.values()), 1), 3),
        "b_covered_by_class": share(cov_b, len_b),
        "class_agreement": round(agree / max(sum(classes.values()), 1), 3),
        "class_within_one": round(near / max(sum(classes.values()), 1), 3),
        "direction_agreement": round(dir_ok / max(sum(directions.values()), 1), 3),
        "direction_table_km": {f"{x}->{y}": round(v / 1000, 1) for (x, y), v in sorted(directions.items())},
    }
