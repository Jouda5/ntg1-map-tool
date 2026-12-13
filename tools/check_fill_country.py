"""Built-up fill over a country's box, the checkout's gdb_areas against another version
(docs/AREAS.md): time, polygons, points, and what the tile cap leaves out, per layer.
Read-only, prints text. Every layer-0/1 tile in the box is rebuilt with no road change
(``rebuild_tile`` with an empty road index), so the cap is the real one.

usage (from a checkout, no -I):
  python3 tools/check_fill_country.py ISO LANDUSE.pkl OTHER_GDB_AREAS.py|- [lon0 lat0 lon1 lat1]
"""
import importlib.util
import pickle
import sys
import time
from collections import Counter
from types import SimpleNamespace

from ntg1.core import Disc
from ntg1.gdb import GdbFile
from ntg1 import gdb_areas as mine, gdb_country as gc

iso, lu, other_path = sys.argv[1:4]
lon0, lat0, lon1, lat1 = map(float, sys.argv[4:8]) if len(sys.argv) > 7 else (12.09, 48.55, 18.86, 51.06)
variants = [("checkout", mine)]
if other_path != "-":                      # "-": the checkout alone
    spec = importlib.util.spec_from_file_location("ntg1.gdb_areas_other", other_path)
    other = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(other)
    variants.append(("other", other))
items = pickle.load(open(lu, "rb"))
g = GdbFile.from_disc(Disc(iso, require_full_integrity=False))
box = (round(lon0 * 72000), round(lat0 / 0.000009), round(lon1 * 72000), round(lat1 / 0.000009))
area = SimpleNamespace(inside=lambda p: False)
for label, mod in variants:
    index = mod.LandUseIndex(items)
    gc.gdb_areas = mod
    for layer in (0, 1):
        L = g.layer(layer)
        stats, t, n, grown, worst = Counter(), time.time(), 0, 0, 0
        for ci in g.clusters_in(L, *box):
            entries, d = g.cluster(L, ci)
            for e in entries:
                b = g.tile_bounds(L, e)
                if b[2] < box[0] or b[0] > box[2] or b[3] < box[1] or b[1] > box[3]:
                    continue
                new = gc.rebuild_tile(g, layer, e, d, gc._Index([], 4096), area, stats, index)
                if isinstance(new, list):
                    stats["divided"] += 1
                    size = sum(len(x) for _, x in new)
                else:
                    size = len(new)
                grown += size - e.size
                worst = max(worst, size - e.size)
                n += 1
        print(f"{label} layer {layer}: {n} tiles, {time.time() - t:.0f} s; fill {stats['fill_polygons']} polygons, "
              f"{stats['fill_points']} points, {stats['fill_specks']} specks, tiles simplified again {stats['fill_coarser']}, "
              f"left out for room "
              f"{stats['fill_left_out']}, tiles divided {stats['divided']}; bytes added {grown}, most in a tile {worst}",
              flush=True)
gc.gdb_areas = mine
