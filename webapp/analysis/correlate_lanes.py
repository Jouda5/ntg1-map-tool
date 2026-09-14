"""Search for NAVSTREETS-style Lane Category (1 lane / 2-3 / 4+, per direction)
in the ED722 attribute dictionary word, using OSM's lanes/lanes:forward/
lanes:backward/oneway tags as ground truth."""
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

CLAIMED_BITS = {5, 6, 7, 25, 29}


def to_xy(lat, lon):
    x = (lon - bbox["minLon"]) * math.cos(math.radians(lat0)) * 111320
    y = (lat - lat0) * 111320
    return x, y


def to_int(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return None


def lane_category(tags):
    lanes = to_int(tags.get("lanes"))
    if lanes is None:
        return None
    oneway = tags.get("oneway") in ("yes", "-1", "1", "true")
    fwd = to_int(tags.get("lanes:forward"))
    bwd = to_int(tags.get("lanes:backward"))
    if oneway:
        per_dir = lanes
    elif fwd or bwd:
        per_dir = max(fwd or 0, bwd or 0)
    else:
        per_dir = math.ceil(lanes / 2)
    if per_dir <= 0:
        return None
    if per_dir == 1:
        return 1
    if per_dir <= 3:
        return 2
    return 3


CELL = 60.0
grid = defaultdict(list)
for el in OSM["elements"]:
    if el.get("type") != "way" or "tags" not in el or "highway" not in el["tags"]:
        continue
    lc = lane_category(el["tags"])
    if lc is None:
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
                grid[(cx, cy)].append((ax, ay, bx, by, lc))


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
    best_lc = None
    for cx in range(cx0 - 1, cx0 + 2):
        for cy in range(cy0 - 1, cy0 + 2):
            for ax, ay, bx, by, lc in grid.get((cx, cy), []):
                d = dist_point_seg(px, py, ax, ay, bx, by)
                if d < best:
                    best = d
                    best_lc = lc
    return best_lc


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
    lc = nearest(px, py)
    if lc is None:
        continue
    ad = e["attributeDecoding"]
    matched.append({"lc": lc, "word": ad["expandedDictionaryWord"]})

print(f"matched {len(matched)} / {len(edges)} edges to a lanes-tagged OSM road")
print("lane-category distribution:", Counter(m["lc"] for m in matched).most_common())


def spearman(xs, ys):
    n = len(xs)
    if n < 5:
        return 0.0

    def rank(vals):
        order = sorted(range(len(vals)), key=lambda i: vals[i])
        ranks = [0.0] * len(vals)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg = (i + j) / 2 + 1
            for k in range(i, j + 1):
                ranks[order[k]] = avg
            i = j + 1
        return ranks

    rx, ry = rank(xs), rank(ys)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    denx = sum((a - mx) ** 2 for a in rx) ** 0.5
    deny = sum((b - my) ** 2 for b in ry) ** 0.5
    return num / (denx * deny) if denx and deny else 0.0


ys = [m["lc"] for m in matched]
words = [m["word"] for m in matched]

print("\n=== single-bit correlation with lane category (excluding claimed bits) ===")
results = []
for bit in range(32):
    if bit in CLAIMED_BITS:
        continue
    xs = [(w >> bit) & 1 for w in words]
    if len(set(xs)) < 2:
        continue
    r = spearman(xs, ys)
    results.append((abs(r), bit, r))
results.sort(reverse=True)
for absr, bit, r in results[:10]:
    print(f"  bit {bit:2d}: r={r:+.3f}")

print("\n=== multi-bit field correlation (width 2-4) with lane category ===")
field_results = []
for width in range(2, 5):
    for offset in range(0, 32 - width + 1):
        if set(range(offset, offset + width)) & CLAIMED_BITS:
            continue
        mask = (1 << width) - 1
        xs = [(w >> offset) & mask for w in words]
        if len(set(xs)) < 3:
            continue
        r = spearman(xs, ys)
        field_results.append((abs(r), width, offset, r))
field_results.sort(reverse=True)
for absr, width, offset, r in field_results[:10]:
    print(f"  width {width} @ bit {offset:2d}: r={r:+.3f}")

if field_results:
    _, width, offset, r = field_results[0]
    mask = (1 << width) - 1
    by_val = defaultdict(list)
    for m in matched:
        v = (m["word"] >> offset) & mask
        by_val[v].append(m["lc"])
    print(f"\n=== breakdown of best field (width {width} @ bit {offset}) ===")
    for v in sorted(by_val):
        vv = by_val[v]
        print(f"  value {v:3d}: n={len(vv):4d} mean_lc={sum(vv)/len(vv):.2f} dist={Counter(vv).most_common()}")
