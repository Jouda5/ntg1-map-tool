"""Investigate per-node 'metadata' words (currently parsed-and-skipped in
node_layout()) as a candidate home for Z-level / bridge / tunnel data.
Only extended-coordinate (3-word / 6-byte) node records carry metadata at all;
normal 2-word nodes never do. Correlate presence/value against real OSM
bridge/tunnel ways for ED722_FR9E_1.xac (Nice/Monaco coast)."""
import sys
sys.path.insert(0, "/home/milos/Documents/git/ntg1-map-tool/webapp")
import json
import math
from collections import Counter, defaultdict

from ntg.core import Disc
from ntg.geometry import GeometryDecoder, ED722Projection

ISO = "/home/milos/Desktop/Mercedes.Benz.Navigations.DVD.COMMAND.APS.2018-2019.Europe.NTG1.V19.ML-NAViGON/mbndvdca-entg1v19.iso"
d = Disc(ISO)
item = next(m for m in d.members if m.name == "ED722_FR9E_1.xac")
m = GeometryDecoder.decode(d, item)
print(f"records: {len(m.records)}  points: {len(m.points)}")

extended = [r for r in m.records if r.coordinateWords == 3]
normal = [r for r in m.records if r.coordinateWords == 2]
print(f"extended (3-word) node records: {len(extended)}  normal (2-word): {len(normal)}")

layouts = {}
metadata_lengths = Counter()
errors = 0
for r in extended:
    try:
        layout = GeometryDecoder.node_layout(r)
        layouts[r.recordOffset] = layout
        metadata_lengths[len(layout.metadata)] += 1
    except Exception:
        errors += 1
print("metadata length distribution:", metadata_lengths.most_common())
print("node_layout errors:", errors)

nonempty = [r for r in extended if r.recordOffset in layouts and layouts[r.recordOffset].metadata]
print(f"extended nodes with non-empty metadata: {len(nonempty)}")
print("sample metadata values (first 20):")
for r in nonempty[:20]:
    print(" ", [hex(v) for v in layouts[r.recordOffset].metadata], "point?" , r.pointIndex is not None)

with open("/tmp/fr9e1_records.json", "w") as f:
    out = []
    for r in m.records:
        p = m.points[r.pointIndex] if r.pointIndex is not None else None
        md = layouts[r.recordOffset].metadata if r.recordOffset in layouts else []
        out.append({
            "recordOffset": r.recordOffset, "coordinateWords": r.coordinateWords,
            "metadata": md, "x": p.x if p else None, "y": p.y if p else None,
        })
    json.dump(out, f)
print("saved /tmp/fr9e1_records.json")
