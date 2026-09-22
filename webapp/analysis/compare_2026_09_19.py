import json
import math
import sys
from collections import defaultdict, Counter

sys.path.insert(0, "analysis")
import importlib.util
spec = importlib.util.spec_from_file_location("c", "analysis/correlate_2026_09_19.py")
# don't execute the module top-level analysis, just borrow its helpers by re-defining minimal versions
GEOM = json.load(open("/tmp/claude-1000/-home-milos-Documents-git-ntg1-map-tool/scratch/cs0y1_geom.json"))
OSM = json.load(open("/tmp/claude-1000/-home-milos-Documents-git-ntg1-map-tool/scratch/overpass_belgrade.json"))
points, edges, tb = GEOM["points"], GEOM["edges"], GEOM["tileBounds"]


def ed722_geo(x, y):
    return x / 72000, y * 0.000009


lon0, lat0 = ed722_geo(tb["minX"], tb["minY"])
lon1, lat1 = ed722_geo(tb["maxX"], tb["maxY"])
lat_mid = (lat0 + lat1) / 2


def to_xy(lat, lon):
    return (lon - lon0) * math.cos(math.radians(lat_mid)) * 111320, (lat - lat_mid) * 111320


LOCAL_CLASSES = {"residential", "unclassified", "living_street", "tertiary", "tertiary_link",
                 "secondary", "secondary_link", "primary", "primary_link"}
CELL = 60.0


def build_grid(extractor):
    grid = defaultdict(list)
    for el in OSM["elements"]:
        if el.get("type") != "way" or "tags" not in el:
            continue
        v = extractor(el["tags"])
        if v is None:
            continue
        geom = el.get("geometry")
        if not geom:
            continue
        pts = [to_xy(g["lat"], g["lon"]) for g in geom]
        for i in range(len(pts) - 1):
            ax, ay = pts[i]; bx, by = pts[i + 1]
            for cx in {int(ax // CELL), int(bx // CELL)}:
                for cy in {int(ay // CELL), int(by // CELL)}:
                    grid[(cx, cy)].append((ax, ay, bx, by, v))
    return grid


def dist_point_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def nearest(grid, px, py, radius=20.0):
    cx0, cy0 = int(px // CELL), int(py // CELL)
    best, best_v = radius, None
    for cx in range(cx0 - 1, cx0 + 2):
        for cy in range(cy0 - 1, cy0 + 2):
            for ax, ay, bx, by, v in grid.get((cx, cy), []):
                d = dist_point_seg(px, py, ax, ay, bx, by)
                if d < best:
                    best, best_v = d, v
    return best_v


def match_edges(grid):
    matched = []
    for e in edges:
        ad = e.get("attributeDecoding")
        if not ad or ad.get("expandedDictionaryWord") is None:
            continue
        p_from, p_to = points[e["from"]], points[e["to"]]
        mx, my = (p_from["x"] + p_to["x"]) / 2, (p_from["y"] + p_to["y"]) / 2
        lon, lat = ed722_geo(mx, my)
        px, py = to_xy(lat, lon)
        v = nearest(grid, px, py)
        if v is None:
            continue
        matched.append({"value": v, "word": ad["expandedDictionaryWord"]})
    return matched


def lanes_value(tags):
    lanes = tags.get("lanes")
    if lanes is None:
        return None
    try:
        v = int(lanes)
    except ValueError:
        return None
    return v if 1 <= v <= 8 else None


def phi(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    denx = sum((a - mx) ** 2 for a in xs) ** 0.5
    deny = sum((b - my) ** 2 for b in ys) ** 0.5
    return num / (denx * deny) if denx and deny else 0.0


def spearman(xs, ys):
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
    return phi(rank(xs), rank(ys))


# --- oneway: bit16 vs bit10 ---
grid = build_grid(lambda t: (1 if t.get("oneway") in ("yes", "1", "true", "-1")
                              else (0 if "oneway" not in t else None)) if t.get("highway") in LOCAL_CLASSES else None)
m = match_edges(grid)
ys = [x["value"] for x in m]
print("oneway: n=", len(m), "positive=", sum(ys))
for bit in (16, 10):
    xs = [(x["word"] >> bit) & 1 for x in m]
    r = phi(xs, ys)
    by = defaultdict(lambda: [0, 0])
    for x, y in zip(xs, ys):
        by[x][0] += 1; by[x][1] += y
    print(f"  bit{bit}: r={r:+.3f}", {k: (v[0], round(v[1] / v[0], 2)) for k, v in sorted(by.items())})
xs10 = [(x["word"] >> 10) & 1 for x in m]
xs16 = [(x["word"] >> 16) & 1 for x in m]
print("  bit10 vs bit16 agreement:", round(sum(1 for a, b in zip(xs10, xs16) if a == b) / len(xs10), 3))
# combined 2-bit view
combo = defaultdict(lambda: [0, 0])
for x10, x16, y in zip(xs10, xs16, ys):
    combo[(x10, x16)][0] += 1
    combo[(x10, x16)][1] += y
print("  combined (bit10,bit16) -> n, oneway_rate:")
for k, v in sorted(combo.items()):
    print(f"    {k}: n={v[0]} rate={round(v[1]/v[0],2)}")

# --- lanes: bit12 vs bit17 ---
grid2 = build_grid(lambda t: lanes_value(t) if t.get("highway") in LOCAL_CLASSES else None)
m2 = match_edges(grid2)
ys2 = [x["value"] for x in m2]
print("\nlanes: n=", len(m2), Counter(ys2))
for bit in (12, 17):
    xs = [(x["word"] >> bit) & 1 for x in m2]
    r = spearman(xs, ys2)
    by = defaultdict(list)
    for x, y in zip(xs, ys2):
        by[x].append(y)
    print(f"  bit{bit} vs lanes: r={r:+.3f}",
          {k: (len(v), round(sum(v) / len(v), 2)) for k, v in sorted(by.items())})
xs12 = [(x["word"] >> 12) & 1 for x in m2]
xs17 = [(x["word"] >> 17) & 1 for x in m2]
print("  bit12 vs bit17 agreement:", round(sum(1 for a, b in zip(xs12, xs17) if a == b) / len(xs12), 3))
combo2 = defaultdict(list)
for x12, x17, y in zip(xs12, xs17, ys2):
    combo2[(x12, x17)].append(y)
print("  combined (bit12,bit17) -> n, mean_lanes:")
for k, v in sorted(combo2.items()):
    print(f"    {k}: n={len(v)} mean_lanes={round(sum(v)/len(v),2)} dist={Counter(v)}")
