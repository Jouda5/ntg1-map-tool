"""Built-up areas on the map from OpenStreetMap land use (docs/AREAS.md).

The map's dark fill of built-up land is polygon type ``0x13`` on layers 0 and 1. The
original's fill is NAVTEQ's of 2017, so streets built since lie outside it. Here the
fill of a map tile gets what OSM's residential land use adds to it, and nothing else
changes: every original element stays as it is.

Per map tile and layer, on a raster (bit rows, one Python int per row of cells):

1. OSM's residential land use (ways and multipolygon relations) and the original
   ``0x13`` polygons of the tile are burnt in (even-odd, cell centres);
2. what OSM adds is OSM minus the original, opened by one cell (slivers along the
   original's edge go), then grown by one cell inside OSM's land use so that it
   overlaps the original fill instead of leaving a hairline gap;
3. the outlines are traced along cell edges (outer outlines only: holes are filled,
   as in the original's coarse outlines; anything drawn on them, parks or water, is
   drawn after the fill) and simplified (Douglas-Peucker, points on the tile's border
   kept), so they are not stepped;
4. each outline becomes an unnamed polygon with attribute ``0x13``, placed right after
   the tile's background (``0x1f``) so that every other area paints over it. Points on
   the tile border carry flag 2, as the original's do.
"""
from __future__ import annotations

import math
from collections import defaultdict
from typing import Optional

from .gdb import FORM_POLYGON, NO_NAME, Element

BUILT_UP = 0x13
BACKGROUND = (0x1F, 0x1D)
LAND_USE = ("residential",)
AREA_LAYERS = (0, 1)
CELL = {0: 16, 1: 32}            # raster cell in native units (about 15 m and 30 m; 60 m on layer 1
                                 # opened away the strips a new estate adds, Dec 7)
MAX_CELLS = 1 << 21              # larger windows take coarser cells
MIN_CELLS = 6                    # smaller pieces are left out
TOLERANCE = 1.0                  # outline simplification, in cells
PAD = 3                          # window margin around the land use, in cells
BORDER_FLAG = 2


def wanted(tags: dict) -> bool:
    return tags.get("landuse") in LAND_USE


def wanted_relation(tags: dict) -> bool:
    return tags.get("type") == "multipolygon" and tags.get("landuse") in LAND_USE


def native(p) -> tuple:
    return p[0] * 72000.0, p[1] / 0.000009


def _item(lines: list) -> tuple:
    xs = [x for l in lines for x, _ in l]
    ys = [y for l in lines for _, y in l]
    return (min(xs), min(ys), max(xs), max(ys)), lines


def land_use(osm) -> list:
    """The residential land use of an extract (``OsmData`` with the ways and relations
    ``wanted`` and ``wanted_relation`` select): [(box, lines)], native coordinates; an
    item is filled even-odd over all its lines. A relation whose member ways do not close
    (a member outside the extract) is left out."""
    out = []
    for tags, members in osm.relations.values():
        if not wanted_relation(tags):
            continue
        lines, ends = [], defaultdict(int)
        for kind, ref, _ in members:
            if kind != "way" or ref not in osm.ways:
                continue
            refs = [n for n in osm.ways[ref][1] if n in osm.nodes]
            if len(refs) < 2:
                continue
            lines.append([native(osm.nodes[n]) for n in refs])
            if refs[0] != refs[-1]:
                ends[refs[0]] += 1
                ends[refs[-1]] += 1
        if lines and all(n % 2 == 0 for n in ends.values()):
            out.append(_item(lines))
    for tags, refs in osm.ways.values():
        if wanted(tags) and len(refs) >= 4 and refs[0] == refs[-1] and all(n in osm.nodes for n in refs):
            out.append(_item([[native(osm.nodes[n]) for n in refs]]))
    return out


class LandUseIndex:
    """Land-use items by grid cell of their boxes."""

    def __init__(self, items: list, cell: int = 16384):
        self.items, self.cell = items, cell
        self.grid = defaultdict(list)
        for i, ((x0, y0, x1, y1), _) in enumerate(items):
            for gx in range(int(x0 // cell), int(x1 // cell) + 1):
                for gy in range(int(y0 // cell), int(y1 // cell) + 1):
                    self.grid[(gx, gy)].append(i)

    def in_box(self, box) -> list:
        found = set()
        for gx in range(int(box[0] // self.cell), int(box[2] // self.cell) + 1):
            for gy in range(int(box[1] // self.cell), int(box[3] // self.cell) + 1):
                found.update(self.grid.get((gx, gy), ()))
        out = []
        for i in sorted(found):
            b = self.items[i][0]
            if b[2] >= box[0] and b[0] <= box[2] and b[3] >= box[1] and b[1] <= box[3]:
                out.append(self.items[i])
        return out


# -- the raster: one int per row, bit i = cell column i ----------------------------------------

def burn(items: list, x0: float, y0: float, c: float, w: int, h: int) -> list:
    """Rows of the cells whose centres lie inside the items (even-odd per item, union of items)."""
    rows = [0] * h
    for _, lines in items:
        cross = defaultdict(list)
        for line in lines:
            for (ax, ay), (bx, by) in zip(line, line[1:]):
                if ay == by:
                    continue
                lo, hi = (ay, by) if ay < by else (by, ay)
                j0 = max(0, math.ceil((lo - y0) / c - 0.5))
                j1 = min(h - 1, math.ceil((hi - y0) / c - 0.5) - 1)
                for j in range(j0, j1 + 1):
                    yc = y0 + (j + 0.5) * c
                    cross[j].append(ax + (yc - ay) * (bx - ax) / (by - ay))
        for j, xs in cross.items():
            xs.sort()
            bits = 0
            for a, b in zip(xs[0::2], xs[1::2]):
                i0 = max(0, math.ceil((a - x0) / c - 0.5))
                i1 = min(w, math.ceil((b - x0) / c - 0.5))
                if i1 > i0:
                    bits |= ((1 << i1) - 1) ^ ((1 << i0) - 1)
            rows[j] |= bits
    return rows


def erode(rows: list, w: int) -> list:
    """Cells set with their four neighbours set; outside the window counts as set."""
    full, h = (1 << w) - 1, len(rows)
    out = []
    for j, r in enumerate(rows):
        up = rows[j + 1] if j + 1 < h else full
        down = rows[j - 1] if j > 0 else full
        out.append(r & up & down & (((r << 1) & full) | 1) & ((r >> 1) | (1 << (w - 1))))
    return out


def dilate(rows: list, w: int) -> list:
    full, h = (1 << w) - 1, len(rows)
    return [r | (rows[j + 1] if j + 1 < h else 0) | (rows[j - 1] if j > 0 else 0) | ((r << 1) & full) | (r >> 1)
            for j, r in enumerate(rows)]


def _bits(v: int):
    while v:
        low = v & -v
        yield low.bit_length() - 1
        v ^= low


def outlines(rows: list) -> list:
    """Outer outlines of the set cells, counter-clockwise, as corner points (column, row);
    cells that touch only at a corner are apart. Holes are left out (filled)."""
    h = len(rows)
    nxt = defaultdict(list)
    for j, r in enumerate(rows):
        if not r:
            continue
        below = rows[j - 1] if j > 0 else 0
        above = rows[j + 1] if j + 1 < h else 0
        for i in _bits(r & ~below):
            nxt[(i, j)].append((i + 1, j))
        for i in _bits(r & ~above):
            nxt[(i + 1, j + 1)].append((i, j + 1))
        for i in _bits(r & ~(r >> 1)):
            nxt[(i + 1, j)].append((i + 1, j + 1))
        for i in _bits(r & ~(r << 1)):
            nxt[(i, j + 1)].append((i, j))
    rings = []
    while nxt:
        cur = next(iter(nxt))
        ring, d = [], None
        while cur in nxt:
            outs = nxt[cur]
            k = 0
            if len(outs) > 1 and d is not None:
                left = (-d[1], d[0])
                k = next((n for n, e in enumerate(outs) if (e[0] - cur[0], e[1] - cur[1]) == left), 0)
            e = outs.pop(k)
            if not outs:
                del nxt[cur]
            ring.append(cur)
            d = (e[0] - cur[0], e[1] - cur[1])
            cur = e
        area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
        if area > 0:
            rings.append(_corners(ring))
    return rings


def _corners(ring: list) -> list:
    """The ring without points in the middle of a straight run."""
    n = len(ring)
    out = []
    for k in range(n):
        a, b, c = ring[k - 1], ring[k], ring[(k + 1) % n]
        if (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]) != 0:
            out.append(b)
    return out


def _dp(pts: list, tol: float) -> list:
    """Douglas-Peucker on an open line; both ends kept."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        s, e = stack.pop()
        (ax, ay), (bx, by) = pts[s], pts[e]
        dx, dy = bx - ax, by - ay
        length = math.hypot(dx, dy)
        best, at = -1.0, -1
        for k in range(s + 1, e):
            px, py = pts[k]
            dist = abs(dx * (ay - py) - dy * (ax - px)) / length if length else math.hypot(px - ax, py - ay)
            if dist > best:
                best, at = dist, k
        if at >= 0 and best > tol:
            keep[at] = True
            stack += [(s, at), (at, e)]
    return [p for p, k in zip(pts, keep) if k]


def simplify(ring: list, tol: float, fixed) -> list:
    """A closed ring simplified, with the points ``fixed`` says kept."""
    n = len(ring)
    if n <= 4:
        return ring
    anchors = [k for k, p in enumerate(ring) if fixed(p)]
    if len(anchors) < 2:
        far = max(range(n), key=lambda k: (ring[k][0] - ring[0][0]) ** 2 + (ring[k][1] - ring[0][1]) ** 2)
        anchors = sorted(set(anchors) | {0, far})
    out = []
    for s, e in zip(anchors, anchors[1:] + [anchors[0] + n]):
        piece = [ring[k % n] for k in range(s, e + 1)]
        out += _dp(piece, tol)[:-1]
    return out


# -- a tile's new fill --------------------------------------------------------------------------

def tile_fill(layer: int, shift: int, bits: int, origin: tuple, bounds: tuple, elements: list,
              index: LandUseIndex, stats: Optional[dict] = None) -> list:
    """New ``0x13`` polygons (``Element``) for one map tile: what OSM's land use adds to
    the tile's own fill. ``bounds``: the tile's native box; ``elements``: its elements."""
    if layer not in CELL:
        return []
    tx0, ty0, tx1, ty1 = bounds
    items = index.in_box(bounds)
    if not items:
        return []
    c = CELL[layer]
    bx0 = max(tx0, min(b[0] for b, _ in items))
    by0 = max(ty0, min(b[1] for b, _ in items))
    bx1 = min(tx1, max(b[2] for b, _ in items))
    by1 = min(ty1, max(b[3] for b, _ in items))
    if bx0 >= bx1 or by0 >= by1:
        return []
    while True:
        x0 = max(tx0, tx0 + (int((bx0 - tx0) // c) - PAD) * c)
        y0 = max(ty0, ty0 + (int((by0 - ty0) // c) - PAD) * c)
        x1 = min(tx1, tx0 + (int((bx1 - tx0) // c) + PAD + 1) * c)
        y1 = min(ty1, ty0 + (int((by1 - ty0) // c) + PAD + 1) * c)
        w, h = math.ceil((x1 - x0) / c), math.ceil((y1 - y0) / c)
        if w * h <= MAX_CELLS:
            break
        c *= 2
    osm = burn(items, x0, y0, c, w, h)
    if not any(osm):
        return []
    own = []
    for e in elements:
        if e.form == FORM_POLYGON and e.attribute & 0xFF == BUILT_UP and len(e.points) >= 3:
            ring = [(origin[0] + (x << shift), origin[1] + (y << shift)) for x, y, _ in e.points]
            own.append((None, [ring + [ring[0]]]))
    old = burn(own, x0, y0, c, w, h)
    full = (1 << w) - 1
    add = [o & ~d & full for o, d in zip(osm, old)]
    add = dilate(erode(add, w), w)
    add = [a & o for a, o in zip(dilate(add, w), osm)]
    limit = (1 << bits) - 1
    edge_x = (min(limit, (tx0 - origin[0]) >> shift), min(limit, (tx1 - origin[0]) >> shift))
    edge_y = (min(limit, (ty0 - origin[1]) >> shift), min(limit, (ty1 - origin[1]) >> shift))

    def local(p) -> tuple:
        X, Y = x0 + p[0] * c, y0 + p[1] * c
        lx = min(limit, max(0, (min(X, tx1) - origin[0]) >> shift))
        ly = min(limit, max(0, (min(Y, ty1) - origin[1]) >> shift))
        on = X <= tx0 or X >= tx1 or Y <= ty0 or Y >= ty1
        return lx, ly, on

    out = []
    for ring in outlines(add):
        cells = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1])) / 2
        if cells < MIN_CELLS:
            if stats is not None:
                stats["fill_specks"] = stats.get("fill_specks", 0) + 1
            continue
        ring = simplify(ring, TOLERANCE, lambda p: local(p)[2])
        pts = []
        for p in ring:
            lx, ly, on = local(p)
            q = (lx, ly, BORDER_FLAG if on else 0)
            if not pts or pts[-1][:2] != q[:2]:
                pts.append(q)
        if len(pts) > 1 and pts[0][:2] == pts[-1][:2]:
            pts.pop()
        if len(pts) < 3:
            continue
        # a point's flag is its edge's, the one to the next point: only an edge along the
        # tile's border is not outlined
        pts = [(a[0], a[1], BORDER_FLAG if a[2] and b[2] and (
            (a[0] == b[0] and a[0] in edge_x) or (a[1] == b[1] and a[1] in edge_y)) else 0)
            for a, b in zip(pts, pts[1:] + pts[:1])]
        out.append(Element(0, FORM_POLYGON, 0xFFFF, 0, NO_NAME, BUILT_UP, pts, 0, b"",
                           any(f for _, _, f in pts), -1))
        if stats is not None:
            stats["fill_polygons"] = stats.get("fill_polygons", 0) + 1
            stats["fill_points"] = stats.get("fill_points", 0) + len(pts)
            stats["fill_cells"] = stats.get("fill_cells", 0) + int(cells)
    return out


def insert_at(polygons: list) -> int:
    """Where new fill goes among a tile's polygons: after the leading background."""
    k = 0
    while k < len(polygons) and polygons[k].attribute & 0xFF in BACKGROUND:
        k += 1
    return k
