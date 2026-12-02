"""A detailed XAC tile's road graph from OpenStreetMap (ROADMAP M5).

Steps, for one tile that is replaced as a whole (Monaco):

1. Roads: OSM ways with a vehicle ``highway`` type plus pedestrian streets (footways,
   paths and steps are left out, as NAVTEQ mostly did), shapes simplified to
   ``SIMPLIFY_M`` (the disc stores straight links between nodes, so every remaining
   shape point becomes a node).
2. Clip to the tile's area: a point belongs to the tile when the nearest road node of
   the old disc is one of the tile's rather than a neighbour's (``Sides``), which follows
   the old tile boundary; a road leaving the area ends where it crosses it.
3. Border nodes: where a clipped road ends within ``BORDER_SNAP_M`` of a border node of
   the old tile, it ends exactly on it and the node keeps its border tail (the slots that
   name the same node in the neighbouring tiles, whose own slots point back at us).
   A border node no road reaches is joined to the nearest node within ``CONNECT_M``
   by a connector link (attributes from the old link at that node), else kept alone.
4. Links: one per straight piece, stored in the way's direction.

``tile_graph_from_osm`` returns the nodes, links (with OSM tags) and border nodes; the
attributes and the layout come from ``attribute_encode`` and ``xac_tile``.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .model import native

SIMPLIFY_M = 2.0
BORDER_SNAP_M = 25.0
CONNECT_M = 60.0
VEHICLE = {"motorway", "motorway_link", "trunk", "trunk_link", "primary", "primary_link", "secondary",
           "secondary_link", "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
           "service", "track", "road", "pedestrian"}


@dataclass
class OsmTileGraph:
    nodes: dict = field(default_factory=dict)       # id -> (x, y) native
    links: list = field(default_factory=list)       # (id, a, b, tags, way id); way id None: connector
    border: dict = field(default_factory=dict)      # node id -> old border node key
    unmatched_border: list = field(default_factory=list)   # old border nodes no road reaches


def _metres(lat: float):
    kx = 111320 / 72000 * math.cos(math.radians(lat))
    ky = 111320 * 0.000009
    return kx, ky


def _simplify(points: list, keep: set, tol: float, k: tuple) -> list:
    """Douglas-Peucker on native points, never dropping indices in ``keep``."""
    kx, ky = k

    def dist(p, a, b):
        ax, ay = (p[0] - a[0]) * kx, (p[1] - a[1]) * ky
        dx, dy = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0.0, min(1.0, (ax * dx + ay * dy) / L))
        return math.hypot(ax - t * dx, ay - t * dy)
    out = {0, len(points) - 1} | set(keep)
    stack = []
    marks = sorted(out)
    for i, j in zip(marks, marks[1:]):
        stack.append((i, j))
    while stack:
        i, j = stack.pop()
        if j - i < 2:
            continue
        best, bi = -1.0, None
        for m in range(i + 1, j):
            d = dist(points[m], points[i], points[j])
            if d > best:
                best, bi = d, m
        if best > tol:
            out.add(bi)
            stack += [(i, bi), (bi, j)]
    return sorted(out)


def boundary_polygon(osm, relation_id: int) -> list:
    """Outer rings of a boundary relation as lists of (lon, lat)."""
    tags, members = osm.relations[relation_id]
    segs = []
    for m in members:
        kind, ref, role = m
        if kind == "way" and role in ("outer", "") and ref in osm.ways:
            refs = [n for n in osm.ways[ref][1] if n in osm.nodes]
            if len(refs) >= 2:
                segs.append(refs)
    rings = []
    while segs:
        ring = segs.pop()
        changed = True
        while ring[0] != ring[-1] and changed:
            changed = False
            for i, s in enumerate(segs):
                if s[0] == ring[-1]:
                    ring += s[1:]
                elif s[-1] == ring[-1]:
                    ring += s[::-1][1:]
                elif s[-1] == ring[0]:
                    ring = s[:-1] + ring
                elif s[0] == ring[0]:
                    ring = s[::-1][:-1] + ring
                else:
                    continue
                segs.pop(i)
                changed = True
                break
        rings.append([osm.nodes[n] for n in ring])
    return rings


def _inside(p, rings) -> bool:
    x, y = p
    c = False
    for ring in rings:
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                c = not c
    return c


def _crossing(a, b, rings):
    """First point where segment a-b crosses a ring, as a fraction along a-b."""
    best = None
    for ring in rings:
        for p, q in zip(ring, ring[1:] + ring[:1]):
            d = (b[0] - a[0]) * (q[1] - p[1]) - (b[1] - a[1]) * (q[0] - p[0])
            if d == 0:
                continue
            t = ((p[0] - a[0]) * (q[1] - p[1]) - (p[1] - a[1]) * (q[0] - p[0])) / d
            u = ((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) / d
            if 0 <= t <= 1 and 0 <= u <= 1 and (best is None or t < best):
                best = t
    return best


class Sides:
    """Which tile a point belongs to: nearest non-border node of the old tile against the
    nearest node of its neighbours (a Voronoi split that follows the old tile boundary)."""

    def __init__(self, inside_nodes: list, outside_nodes: list, cell: int = 2000):
        self.cell = cell
        self.grid = {}
        for side, pts in ((True, inside_nodes), (False, outside_nodes)):
            for x, y in pts:
                self.grid.setdefault((x // cell, y // cell), []).append((x, y, side))

    def inside(self, p) -> bool:
        x, y = p
        cx, cy = int(x // self.cell), int(y // self.cell)
        best, found_at = None, None
        for r in range(0, 30):
            for gx in range(cx - r, cx + r + 1):
                for gy in range(cy - r, cy + r + 1):
                    if r and max(abs(gx - cx), abs(gy - cy)) != r:
                        continue
                    for qx, qy, side in self.grid.get((gx, gy), ()):
                        d = ((qx - x) * 1.117) ** 2 + (qy - y) ** 2
                        if best is None or d < best[0]:
                            best = (d, side)
            if best is not None and found_at is None:
                found_at = r
            if found_at is not None and r >= found_at + 1:
                break
        return bool(best and best[1])


def tile_graph_from_osm(osm, sides: Sides, old_border: dict,
                        include=VEHICLE, simplify_m: float = SIMPLIFY_M) -> OsmTileGraph:
    """``sides`` says which points belong to the tile; ``old_border``: key -> (x, y) native
    of the old tile's border nodes."""
    roads = {wid: (t, [n for n in refs if n in osm.nodes]) for wid, (t, refs) in osm.ways.items()
             if t.get("highway") in include and t.get("area") != "yes"}
    uses = {}
    for t, refs in roads.values():
        for i, n in enumerate(refs):
            uses[n] = uses.get(n, 0) + (2 if i in (0, len(refs) - 1) else 1)
    lat0 = sum(osm.nodes[r[0]][1] for _, r in roads.values() if r) / max(1, len(roads))
    k = _metres(lat0)
    g = OsmTileGraph()
    cut_id = [0]
    side = {}

    def node_xy(n):
        return native(*osm.nodes[n])

    def inside(n):
        if n not in side:
            side[n] = sides.inside(node_xy(n))
        return side[n]

    def add_cut(a, b, a_in):
        """Bisect a-b (native) for the point where the side changes."""
        lo, hi = 0.0, 1.0
        for _ in range(20):
            mid = (lo + hi) / 2
            p = (a[0] + mid * (b[0] - a[0]), a[1] + mid * (b[1] - a[1]))
            if sides.inside(p) == a_in:
                lo = mid
            else:
                hi = mid
        cut_id[0] += 1
        nid = ("cut", cut_id[0])
        g.nodes[nid] = (round(a[0] + lo * (b[0] - a[0])), round(a[1] + lo * (b[1] - a[1])))
        return nid

    for wid, (tags, refs) in roads.items():
        if len(refs) < 2:
            continue
        pts = [node_xy(n) for n in refs]
        keep = {i for i, n in enumerate(refs) if uses[n] > 1}
        idx = _simplify(pts, keep, simplify_m, k)
        chain = [refs[i] for i in idx]
        for a, b in zip(chain, chain[1:]):
            ia, ib = inside(a), inside(b)
            if ia and ib:
                g.nodes.setdefault(a, node_xy(a))
                g.nodes.setdefault(b, node_xy(b))
                g.links.append((len(g.links), a, b, tags, wid))
            elif ia != ib:
                c = add_cut(node_xy(a), node_xy(b), ia)
                n = a if ia else b
                g.nodes.setdefault(n, node_xy(n))
                g.links.append((len(g.links), a, c, tags, wid) if ia else (len(g.links), c, b, tags, wid))
    kx, ky = k

    def dist(p, q):
        return math.hypot((p[0] - q[0]) * kx, (p[1] - q[1]) * ky)
    cuts = [n for n in g.nodes if isinstance(n, tuple) and n[0] == "cut"]
    pairs = sorted((dist(g.nodes[c], xy), c, key) for key, xy in old_border.items() for c in cuts
                   if dist(g.nodes[c], xy) <= BORDER_SNAP_M)
    used_c, used_k = set(), set()
    for _, c, key in pairs:
        if c in used_c or key in used_k:
            continue
        used_c.add(c)
        used_k.add(key)
        g.nodes[c] = old_border[key]
        g.border[c] = key
    # a border node no clipped road reaches still has to exist (the neighbour points at it):
    # join it to the nearest node of the new graph, or keep it on its own
    for key in old_border:
        if key in used_k:
            continue
        xy = old_border[key]
        nid = ("border", key)
        g.nodes[nid] = xy
        g.border[nid] = key
        near = min(((dist(v, xy), n) for n, v in g.nodes.items() if n != nid and n not in g.border),
                   default=None)
        if near and near[0] <= CONNECT_M:
            g.links.append((len(g.links), nid, near[1], None, None))
        else:
            g.unmatched_border.append(key)
    return g
