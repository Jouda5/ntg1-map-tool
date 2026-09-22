"""Extend correlate_osm.py: match ED722_CS0Y_1.xac decoded links against real
OSM maxspeed tags (Belgrade) and search the attribute dictionary word /
pairWords / listWords for a field that tracks it -- looking for a NAVSTREETS
"Speed Category"-like value."""
import json
import math
from collections import Counter, defaultdict

GEOM = json.load(open("/tmp/cs0y1_geom.json"))
OSM = json.load(open("/tmp/overpass_result.json"))

points = GEOM["points"]
edges = GEOM["edges"]
bbox = GEOM["bbox"]
lat0 = (bbox["minLat"] + bbox["maxLat"]) / 2

SPEED_MAP = {
    "RS:urban": 50, "RS:rural": 80, "RS:living_street": 20,
}


def parse_speed(v):
    if v is None:
        return None
    if v in SPEED_MAP:
        return SPEED_MAP[v]
    try:
        return float(v)
    except ValueError:
        return None


def to_xy(lat, lon):
    x = (lon - bbox["minLon"]) * math.cos(math.radians(lat0)) * 111320
    y = (lat - lat0) * 111320
    return x, y


CELL = 60.0
grid = defaultdict(list)
for el in OSM["elements"]:
    if el.get("type") != "way" or "tags" not in el:
        continue
    if "highway" not in el["tags"]:
        continue
    spd = parse_speed(el["tags"].get("maxspeed"))
    if spd is None:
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
                grid[(cx, cy)].append((ax, ay, bx, by, spd))
print(f"OSM segments with maxspeed indexed: {sum(len(v) for v in grid.values())}")


def dist_point_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def nearest_speed(px, py, radius=25.0):
    cx0, cy0 = int(px // CELL), int(py // CELL)
    best = radius
    best_spd = None
    for cx in range(cx0 - 1, cx0 + 2):
        for cy in range(cy0 - 1, cy0 + 2):
            for ax, ay, bx, by, spd in grid.get((cx, cy), []):
                d = dist_point_seg(px, py, ax, ay, bx, by)
                if d < best:
                    best = d
                    best_spd = spd
    return best_spd, best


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
    spd, d = nearest_speed(px, py)
    if spd is None:
        continue
    ad = e["attributeDecoding"]
    matched.append({
        "speed": spd,
        "dictionaryIndex": ad["dictionaryIndex"],
        "expandedDictionaryWord": ad["expandedDictionaryWord"],
        "pairWords": tuple(ad["pairWords"]),
        "listWords": tuple(ad["listWords"]),
        "localScalarWord": ad["localScalarWord"],
        "localTail": tuple(ad["localTail"]),
        "roadTier": ((ad["expandedDictionaryWord"] >> 29) & 1) * 2 + ((ad["expandedDictionaryWord"] >> 25) & 1),
    })

print(f"edges matched to an OSM maxspeed-tagged road within 25m: {len(matched)} / {len(edges)}")
print("speed value distribution:", Counter(m["speed"] for m in matched).most_common())
json.dump(matched, open("/tmp/matched_speed.json", "w"))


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


speeds = [m["speed"] for m in matched]
words = [m["expandedDictionaryWord"] for m in matched]

print("\n=== roadTier vs speed (does our existing tier already track speed?) ===")
by_tier = defaultdict(list)
for m in matched:
    by_tier[m["roadTier"]].append(m["speed"])
for t in sorted(by_tier):
    v = by_tier[t]
    print(f"  tier {t}: n={len(v):4d} mean_speed={sum(v)/len(v):.1f}")

print("\n=== single-bit correlation with speed (|r| > 0.12), excluding tier bits 29/25 ===")
results = []
for bit in range(32):
    if bit in (25, 29):
        continue
    vals = [(w >> bit) & 1 for w in words]
    if len(set(vals)) < 2:
        continue
    r = spearman(vals, speeds)
    if abs(r) > 0.12:
        results.append((abs(r), bit, r))
results.sort(reverse=True)
for absr, bit, r in results[:15]:
    print(f"bit {bit:2d}: r={r:+.3f} (1-count={sum((w>>bit)&1 for w in words)}/{len(words)})")

print("\n=== multi-bit field correlation (width 2-6) with speed ===")
field_results = []
for width in range(2, 7):
    for offset in range(0, 32 - width + 1):
        mask = (1 << width) - 1
        vals = [(w >> offset) & mask for w in words]
        if len(set(vals)) < 3:
            continue
        r = spearman(vals, speeds)
        field_results.append((abs(r), width, offset, r))
field_results.sort(reverse=True)
for absr, width, offset, r in field_results[:15]:
    print(f"width {width} @ bit {offset:2d}: r={r:+.3f}")

if field_results:
    _, width, offset, r = field_results[0]
    mask = (1 << width) - 1
    by_val = defaultdict(list)
    for m in matched:
        v = (m["expandedDictionaryWord"] >> offset) & mask
        by_val[v].append(m["speed"])
    print(f"\n=== breakdown of best field (width {width} @ bit {offset}) ===")
    for v in sorted(by_val):
        vv = by_val[v]
        print(f"  value {v:3d}: n={len(vv):4d} mean_speed={sum(vv)/len(vv):.1f} speeds={Counter(vv).most_common(5)}")

# Also check pairWords / listWords lengths & first element for correlation
print("\n=== pairWords/listWords length vs speed ===")
pw_len = defaultdict(list)
lw_len = defaultdict(list)
for m in matched:
    pw_len[len(m["pairWords"])].append(m["speed"])
    lw_len[len(m["listWords"])].append(m["speed"])
for k in sorted(pw_len):
    v = pw_len[k]
    print(f"  len(pairWords)={k}: n={len(v)} mean_speed={sum(v)/len(v):.1f}")
for k in sorted(lw_len):
    v = lw_len[k]
    print(f"  len(listWords)={k}: n={len(v)} mean_speed={sum(v)/len(v):.1f}")
