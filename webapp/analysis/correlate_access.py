"""Search for NAVSTREETS Access Characteristics (Trucks, Private/Public Access)
in the ED722 attribute dictionary word, using OSM hgv/access tags as ground
truth."""
import json
import math
import sys
from collections import Counter, defaultdict

geom_file = sys.argv[1] if len(sys.argv) > 1 else "/tmp/de4l1_geom.json"
osm_file = sys.argv[2] if len(sys.argv) > 2 else "/tmp/overpass_result_de.json"
GEOM = json.load(open(geom_file))
OSM = json.load(open(osm_file))

points = GEOM["points"]
edges = GEOM["edges"]
bbox = GEOM["bbox"]
lat0 = (bbox["minLat"] + bbox["maxLat"]) / 2

CLAIMED_BITS = {5, 6, 7, 12, 25, 29}  # speedCategory, laneHint, roadTier
STRUCTURAL_BITS = {15, 30, 31}
SKIP_BITS = CLAIMED_BITS | STRUCTURAL_BITS


def to_xy(lat, lon):
    x = (lon - bbox["minLon"]) * math.cos(math.radians(lat0)) * 111320
    y = (lat - lat0) * 111320
    return x, y


def tags_for(t):
    hgv = t.get("hgv")
    trucks_no = 1 if hgv in ("no", "private") else (0 if hgv in ("yes", "designated", "permissive") else None)
    access = t.get("access")
    restricted = 1 if access in ("no", "private") else (0 if access in ("yes", "permissive", "public") else None)
    return {"trucks_no": trucks_no, "restricted": restricted}


CELL = 60.0
grid = defaultdict(list)
for el in OSM["elements"]:
    if el.get("type") != "way" or "tags" not in el or "highway" not in el["tags"]:
        continue
    tg = tags_for(el["tags"])
    if tg["trucks_no"] is None and tg["restricted"] is None:
        continue
    geom = el.get("geometry")
    if not geom:
        continue
    pts = [to_xy(g["lat"], g["lon"]) for g in geom]
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        for cx in {int(ax // CELL), int(bx // CELL)}:
            for cy in {int(ay // CELL), int(by // CELL)}:
                grid[(cx, cy)].append((ax, ay, bx, by, tg))


def dist_point_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def nearest(px, py, radius=20.0):
    cx0, cy0 = int(px // CELL), int(py // CELL)
    best = radius
    best_tg = None
    for cx in range(cx0 - 1, cx0 + 2):
        for cy in range(cy0 - 1, cy0 + 2):
            for ax, ay, bx, by, tg in grid.get((cx, cy), []):
                d = dist_point_seg(px, py, ax, ay, bx, by)
                if d < best:
                    best = d
                    best_tg = tg
    return best_tg


def ed722_geo(x, y):
    return x / 72000, y * 0.000009


matched = []
for e in edges:
    p_from = points[e["from"]]
    p_to = points[e["to"]]
    mx = (p_from["x"] + p_to["x"]) / 2
    my = (p_from["y"] + p_to["y"]) / 2
    lon, lat = ed722_geo(mx, my)
    px, py = to_xy(lat, lon)
    tg = nearest(px, py)
    if tg is None:
        continue
    ad = e["attributeDecoding"]
    row = dict(tg)
    row["word"] = ad["expandedDictionaryWord"]
    matched.append(row)

print(f"matched {len(matched)} / {len(edges)} edges")
for k in ("trucks_no", "restricted"):
    vals = [m[k] for m in matched if m[k] is not None]
    print(f"{k}: {len(vals)} labeled, positives={sum(1 for v in vals if v==1)}")


def phi(xs, ys):
    n = len(xs)
    if n < 5:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    denx = sum((a - mx) ** 2 for a in xs) ** 0.5
    deny = sum((b - my) ** 2 for b in ys) ** 0.5
    return num / (denx * deny) if denx and deny else 0.0


for target in ("trucks_no", "restricted"):
    rows = [m for m in matched if m[target] is not None]
    ys = [m[target] for m in rows]
    n_pos = sum(ys)
    print(f"\n=== {target}: n={len(rows)} positives={n_pos} ===")
    if n_pos < 8 or len(rows) - n_pos < 8:
        print("  too few examples")
        continue
    results = []
    for bit in range(32):
        if bit in SKIP_BITS:
            continue
        xs = [(m["word"] >> bit) & 1 for m in rows]
        if len(set(xs)) < 2:
            continue
        r = phi(xs, ys)
        results.append((abs(r), bit, r))
    results.sort(reverse=True)
    for absr, bit, r in results[:8]:
        xs = [(m["word"] >> bit) & 1 for m in rows]
        print(f"  bit {bit:2d}: r={r:+.3f}  (1-count={sum(xs)}/{len(xs)})")
    if results:
        _, bit, _ = results[0]
        by = defaultdict(lambda: [0, 0])
        for m in rows:
            v = (m["word"] >> bit) & 1
            by[v][0] += 1
            by[v][1] += m[target]
        print(f"  breakdown of best bit ({bit}):")
        for k in sorted(by):
            n, pos = by[k]
            print(f"    bit{bit}={k}: n={n:4d} {target}_rate={pos/n:.2f}")
