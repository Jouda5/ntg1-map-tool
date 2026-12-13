"""Context for tools/probe_fill_outline.py: the roads of a built image and OSM's buildings
around a point, in the DUMP's relative native units (relative to the layer-0 tile holding
the point, rounded down to 4096). Read-only, prints text.

usage (from a checkout, no -I):
  python3 tools/probe_fill_context.py BUILT.iso OSM_BOX.pickle LON LAT [RADIUS_M]
OSM_BOX.pickle: a read_osm_box cache around the point that holds buildings (the Dec 7
probe's), or a new path: it is then read from PBF (give PBF=path in the environment).
"""
import math
import os
import sys

from ntg1.core import Disc
from ntg1.gdb import FORM_POLYLINE, GdbFile
from ntg1.gdb_country import is_road

built, cache, lon, lat = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
R = float(sys.argv[5]) if len(sys.argv) > 5 else 300.0
X, Y = lon * 72000, lat / 0.000009
RX, RY = R / (111320 * math.cos(math.radians(lat)) / 72000), R / (0.000009 * 111320)
g = GdbFile.from_disc(Disc(built, require_full_integrity=False))
L = g.layer(0)
ref = None
for ci in g.clusters_in(L, int(X), int(Y), int(X), int(Y)):
    for e in g.cluster(L, ci)[0]:
        bx0, by0, bx1, by1 = g.tile_bounds(L, e)
        if bx0 <= X < bx1 and by0 <= Y < by1:
            ref = (bx0 - bx0 % 4096, by0 - by0 % 4096)
rx, ry = ref
print(f"CTX point {X - rx:.1f},{Y - ry:.1f}")
for t in g.tiles_in(0, int(X - RX), int(Y - RY), int(X + RX), int(Y + RY)):
    for e in t.elements:
        if e.form != FORM_POLYLINE or not is_road(e):
            continue
        pts = [t.native(x, y) for x, y, _ in e.points]
        if any(abs(x - X) <= RX and abs(y - Y) <= RY for x, y in pts):
            print(f"CTX road {e.attribute:#x} " + " ".join(f"{x - rx},{y - ry}" for x, y in pts))
from ntg1.osm_pbf import read_osm_box
d = R / 111320
box = (lon - d / math.cos(math.radians(lat)), lat - d, lon + d / math.cos(math.radians(lat)), lat + d)
want = lambda t: "building" in t or "landuse" in t
osm = read_osm_box(os.environ.get("PBF", ""), box, ways=want, relations=want, cache=cache)
for wid, (tags, refs) in osm.ways.items():
    if not all(r in osm.nodes for r in refs):
        continue
    pts = [(osm.nodes[r][0] * 72000 - rx, osm.nodes[r][1] / 0.000009 - ry) for r in refs]
    if not any(abs(x + rx - X) <= RX and abs(y + ry - Y) <= RY for x, y in pts):
        continue
    kind = "building" if "building" in tags else "landuse=" + tags.get("landuse", "")
    print(f"CTX {kind} " + " ".join(f"{x:.0f},{y:.0f}" for x, y in pts))
