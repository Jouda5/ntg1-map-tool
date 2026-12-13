"""Read-only probe of the built-up fill's outline around a point (docs/AREAS.md, v6 car test
fault 3). Prints text only; writes nothing. Coordinates are printed relative to the point,
so the output does not give the place away, but keep it out of the repository anyway: the
original's polygons are NAVTEQ data.

usage (from a checkout, no -I):
  python3 tools/probe_fill_outline.py ORIGINAL.iso BUILT.iso LANDUSE.pkl LON LAT [RADIUS_M]

Sections:
- MAP: an ASCII picture per layer (north up, east right): '#' the original's 0x13 fill,
  '+' fill the built image adds, '*' both; OSM residential outline 'o'; roads of the built
  image '.' (drawn last only where nothing else is).
- POLY: every 0x13 polygon within the radius, original and new, as points in metres
  (east, north) from the point with their flags.
- LU: OSM residential land use within the radius, metres.
- DUMP: the inputs of gdb_areas.tile_fill for the tile holding the point on layers 0 and 1
  (relative native units), so that the fill can be recomputed elsewhere.
"""
import math
import pickle
import sys

from ntg1.core import Disc
from ntg1.gdb import FORM_POLYGON, FORM_POLYLINE, GdbFile
from ntg1 import gdb_areas as ga
from ntg1.gdb_country import is_road

orig_iso, built_iso, lu_pkl, lon, lat = sys.argv[1:6]
lon, lat = float(lon), float(lat)
R = float(sys.argv[6]) if len(sys.argv) > 6 else 300.0
X, Y = lon * 72000, lat / 0.000009
MX = 111320 * math.cos(math.radians(lat)) / 72000      # metres per native unit, east
MY = 0.000009 * 111320                                   # metres per native unit, north
RX, RY = R / MX, R / MY


def m(p):
    return round((p[0] - X) * MX, 1), round((p[1] - Y) * MY, 1)


def inside(px, py, ring):
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > py) != (y2 > py) and px < x1 + (py - y1) * (x2 - x1) / (y2 - y1):
            c = not c
    return c


def near(ring):
    return any(abs(x - X) <= RX and abs(y - Y) <= RY for x, y in ring)


g0 = GdbFile.from_disc(Disc(orig_iso, require_full_integrity=False))
g1 = GdbFile.from_disc(Disc(built_iso, require_full_integrity=False))
items = pickle.load(open(lu_pkl, "rb"))
index = ga.LandUseIndex(items)
box = (X - RX, Y - RY, X + RX, Y + RY)
lu = index.in_box(box)
print(f"point; radius {R:.0f} m; layers' shift and cells follow; {len(lu)} land-use items in the box")

W, H = 100, 50
SX, SY = 2 * R / W, 2 * R / H


def raster(rings):
    out = [[False] * W for _ in range(H)]
    for ring in rings:
        mr = [m(p) for p in ring]
        for j in range(H):
            yc = R - (j + 0.5) * SY
            for i in range(W):
                xc = -R + (i + 0.5) * SX
                if inside(xc, yc, mr):
                    out[j][i] = True
    return out


def lines_raster(lines, closed):
    out = [[False] * W for _ in range(H)]
    for line in lines:
        mr = [m(p) for p in line]
        if closed and mr[0] != mr[-1]:
            mr = mr + mr[:1]
        for a, b in zip(mr, mr[1:]):
            n = int(max(abs(b[0] - a[0]) / SX, abs(b[1] - a[1]) / SY) * 2) + 1
            for k in range(n + 1):
                x = a[0] + (b[0] - a[0]) * k / n
                y = a[1] + (b[1] - a[1]) * k / n
                i, j = int((x + R) / SX), int((R - y) / SY)
                if 0 <= i < W and 0 <= j < H:
                    out[j][i] = True
    return out


for layer in (0, 1):
    L0, L1 = g0.layer(layer), g1.layer(layer)
    print(f"\n===== layer {layer}: shift {L1.shift}, cell {L1.cell_w}x{L1.cell_h}")
    own, new, roads, tiles = [], [], [], []
    old_keys = {}
    for t in g0.tiles_in(layer, *map(int, box)):
        old_keys[t.entry.key] = {tuple(e.points) for e in t.elements if e.form == FORM_POLYGON}
    for t in g1.tiles_in(layer, *map(int, box)):
        b = g1.tile_bounds(L1, t.entry)
        tiles.append((t.entry.key, m(b[:2]), m(b[2:]), t.entry.bits))
        olds = old_keys.get(t.entry.key, set())
        for e in t.elements:
            ring = [t.native(x, y) for x, y, _ in e.points]
            if e.form == FORM_POLYGON and e.attribute & 0xFF == ga.BUILT_UP and near(ring):
                (own if tuple(e.points) in olds else new).append((t.entry.key, e, ring))
            elif e.form == FORM_POLYLINE and is_road(e) and near(ring):
                roads.append(ring)
    for key, a, b, bits in tiles:
        print(f"tile {key:08x} bits {bits}: from {a} to {b} m")
    ro = raster([r for _, _, r in own])
    rn = raster([r for _, _, r in new])
    rl = lines_raster([ln for _, lines in lu for ln in lines], True)
    rr = lines_raster(roads, False)
    print(f"MAP layer {layer} ({SX:.0f} m x {SY:.0f} m per character, north up)")
    for j in range(H):
        row = ""
        for i in range(W):
            if rl[j][i]:
                ch = "o"
            elif ro[j][i] and rn[j][i]:
                ch = "*"
            elif ro[j][i]:
                ch = "#"
            elif rn[j][i]:
                ch = "+"
            elif rr[j][i]:
                ch = "."
            else:
                ch = " "
            if i == W // 2 and j == H // 2:
                ch = "H"
            row += ch
        print("|" + row + "|")
    for label, polys in (("original", own), ("new", new)):
        for key, e, ring in polys:
            pts = " ".join(f"{x:g},{y:g},{f}" for (x, y), (_, _, f) in zip(map(m, ring), e.points))
            print(f"POLY layer {layer} {label} tile {key:08x} {len(ring)} pts: {pts}")

for k, (b, lines) in enumerate(lu):
    for line in lines:
        print(f"LU item {k} line of {len(line)}: " + " ".join("%g,%g" % m(p) for p in line))

# the inputs of tile_fill for the tile holding the point, relative to that tile's origin on layer 0
ref = None
for layer in (0, 1):
    L = g0.layer(layer)
    for ci in g0.clusters_in(L, int(X), int(Y), int(X), int(Y)):
        entries, d = g0.cluster(L, ci)
        for e in entries:
            bx0, by0, bx1, by1 = g0.tile_bounds(L, e)
            if not (bx0 <= X < bx1 and by0 <= Y < by1):
                continue
            t = g0.tile(L, e, d)
            if ref is None:
                ref = (bx0 - bx0 % 4096, by0 - by0 % 4096)
            rx, ry = ref
            print(f"DUMP tile layer {layer} shift {L.shift} bits {e.bits} origin {t.origin[0] - rx},{t.origin[1] - ry} "
                  f"bounds {bx0 - rx},{by0 - ry},{bx1 - rx},{by1 - ry}")
            print(f"DUMP point {X - rx:.1f},{Y - ry:.1f}")
            for el in t.elements:
                if el.form == FORM_POLYGON:
                    print(f"DUMP own attr {el.attribute:#x} " + " ".join(f"{x},{y},{f}" for x, y, f in el.points))
            for k, (b, lines) in enumerate(index.in_box((bx0, by0, bx1, by1))):
                if b[2] < X - 2 * RX or b[0] > X + 2 * RX or b[3] < Y - 2 * RY or b[1] > Y + 2 * RY:
                    continue
                for line in lines:
                    print(f"DUMP lu {k} " + " ".join(f"{x - rx:.0f},{y - ry:.0f}" for x, y in line))
