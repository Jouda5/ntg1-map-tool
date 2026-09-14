"""Search for Direction of Travel / Bridge / Tunnel / Ramp / Roundabout in the
ED722 attribute dictionary word, using OSM's own oneway/bridge/tunnel/highway_link/
junction=roundabout tags as ground truth."""
import json
import math
import sys
from collections import Counter, defaultdict

geom_file = sys.argv[1] if len(sys.argv) > 1 else "/tmp/cs0y1_geom.json"
osm_file = sys.argv[2] if len(sys.argv) > 2 else "/tmp/overpass_result.json"
GEOM = json.load(open(geom_file))
OSM = json.load(open(osm_file))

points = GEOM["points"]
edges = GEOM["edges"]
bbox = GEOM["bbox"]
lat0 = (bbox["minLat"] + bbox["maxLat"]) / 2

CLAIMED_BITS = {5, 6, 7, 25, 29}          # speedCategory, roadTier
STRUCTURAL_BITS = {15, 30, 31}            # escape flags (mostly, not always, meaningful here)
SKIP_BITS = CLAIMED_BITS | STRUCTURAL_BITS


def to_xy(lat, lon):
    x = (lon - bbox["minLon"]) * math.cos(math.radians(lat0)) * 111320
    y = (lat - lat0) * 111320
    return x, y


def tags_for(el):
    t = el["tags"]
    oneway = t.get("oneway")
    is_oneway = 1 if oneway in ("yes", "-1", "1", "true") else (0 if oneway in ("no", "0", "false") else None)
    bridge = 1 if "bridge" in t else 0
    tv = t.get("tunnel")
    tunnel = 1 if tv in ("yes", "passage") else (0 if tv is None else None)  # exclude building_passage
    ramp = 1 if t.get("highway", "").endswith("_link") else 0
    roundabout = 1 if t.get("junction") in ("roundabout", "circular") else 0
    return {"oneway": is_oneway, "bridge": bridge, "tunnel": tunnel, "ramp": ramp, "roundabout": roundabout}


CELL = 60.0
grid = defaultdict(list)
for el in OSM["elements"]:
    if el.get("type") != "way" or "tags" not in el or "highway" not in el["tags"]:
        continue
    geom = el.get("geometry")
    if not geom:
        continue
    tg = tags_for(el)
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


def nearest(px, py, radius=25.0):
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
    row["crossBlock"] = e["crossBlock"]
    row["fromLower"] = e["from"] < e["to"]  # cheap proxy for storage direction, not meaningful a priori
    matched.append(row)

print(f"matched {len(matched)} / {len(edges)} edges")
for k in ("oneway", "bridge", "tunnel", "ramp", "roundabout"):
    vals = [m[k] for m in matched if m[k] is not None]
    print(f"{k}: {len(vals)} labeled, positives={sum(1 for v in vals if v==1)}")


def phi(xs, ys):
    # point-biserial / phi coefficient for two binary variables
    n = len(xs)
    if n < 5:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    denx = sum((a - mx) ** 2 for a in xs) ** 0.5
    deny = sum((b - my) ** 2 for b in ys) ** 0.5
    return num / (denx * deny) if denx and deny else 0.0


for target in ("oneway", "bridge", "tunnel", "ramp", "roundabout"):
    rows = [m for m in matched if m[target] is not None]
    ys = [m[target] for m in rows]
    n_pos = sum(ys)
    print(f"\n=== {target}: n={len(rows)} positives={n_pos} ===")
    if n_pos < 8 or len(rows) - n_pos < 8:
        print("  (too few positive/negative examples to correlate meaningfully)")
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
