"""Re-investigation prompted by cross-checking against github.com/geofabrik/morituri
(comm2osm), which decodes real NAVTEQ shapefiles and confirms exact field semantics:
DIR_TRAVEL is 3-valued (F/T/B), PHYS_LANES is a raw lane count, and BRIDGE/TUNNEL/
ROUNDABOUT/TOLLWAY are simple separate booleans in the source data. Re-tests our
existing bit16 "potential one-way" hint as possibly only half of a 2-bit direction
field, looks for a lane-count-correlated multi-bit field, and re-searches for
bridge/tunnel/roundabout/tollway bits now that we know for certain they exist upstream.
"""
import json
import math
import sys
from collections import defaultdict

geom_file = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-1000/-home-milos-Documents-git-ntg1-map-tool/scratch/cs0y1_geom.json"
osm_file = sys.argv[2] if len(sys.argv) > 2 else "/tmp/claude-1000/-home-milos-Documents-git-ntg1-map-tool/scratch/overpass_belgrade.json"
GEOM = json.load(open(geom_file))
OSM = json.load(open(osm_file))

points = GEOM["points"]
edges = GEOM["edges"]
tb = GEOM["tileBounds"]


def ed722_geo(x, y):
    return x / 72000, y * 0.000009

lon0, lat0 = ed722_geo(tb["minX"], tb["minY"])
lon1, lat1 = ed722_geo(tb["maxX"], tb["maxY"])
minLon, minLat = lon0, lat0
lat_mid = (lat0 + lat1) / 2


def to_xy(lat, lon):
    x = (lon - minLon) * math.cos(math.radians(lat_mid)) * 111320
    y = (lat - lat_mid) * 111320
    return x, y


CLAIMED_BITS = {5, 6, 7, 12, 13, 16, 25, 29}  # speedCategory, laneHint, multiplyDigitisedHint, bit16, roadTier
STRUCTURAL_BITS = {15, 30, 31}
SKIP_BITS = CLAIMED_BITS | STRUCTURAL_BITS

LOCAL_CLASSES = {"residential", "unclassified", "living_street", "tertiary", "tertiary_link",
                 "secondary", "secondary_link", "primary", "primary_link"}

CELL = 60.0


def build_grid(extractor):
    """extractor(tags) -> value or None. Builds a spatial index of tagged OSM segments."""
    grid = defaultdict(list)
    n = 0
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
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            for cx in {int(ax // CELL), int(bx // CELL)}:
                for cy in {int(ay // CELL), int(by // CELL)}:
                    grid[(cx, cy)].append((ax, ay, bx, by, v))
            n += 1
    return grid, n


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
        matched.append({"value": v, "word": ad["expandedDictionaryWord"], "edge": e})
    return matched


def phi(xs, ys):
    n = len(xs)
    if n < 5:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    denx = sum((a - mx) ** 2 for a in xs) ** 0.5
    deny = sum((b - my) ** 2 for b in ys) ** 0.5
    return num / (denx * deny) if denx and deny else 0.0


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
    return phi(rx, ry)  # Pearson on ranks == Spearman


def search_single_bits(matched, label, min_n=8):
    ys = [m["value"] for m in matched]
    n_pos = sum(ys)
    print(f"\n=== {label}: n={len(matched)} positive={n_pos} negative={len(matched)-n_pos} ===")
    if n_pos < min_n or len(matched) - n_pos < min_n:
        print("too few positive/negative examples to correlate meaningfully")
        return
    results = []
    for bit in range(32):
        if bit in SKIP_BITS:
            continue
        xs = [(m["word"] >> bit) & 1 for m in matched]
        if len(set(xs)) < 2:
            continue
        r = phi(xs, ys)
        results.append((abs(r), bit, r))
    results.sort(reverse=True)
    for absr, bit, r in results[:8]:
        xs = [(m["word"] >> bit) & 1 for m in matched]
        by = defaultdict(lambda: [0, 0])
        for x, y in zip(xs, ys):
            by[x][0] += 1
            by[x][1] += y
        parts = "  ".join(f"bit{bit}={k}: n={v[0]} rate={v[1]/v[0]:.2f}" for k, v in sorted(by.items()))
        print(f"  bit {bit:2d}: r={r:+.3f}  {parts}")


# ---------------------------------------------------------------------------
# 1. DIR_TRAVEL (3-valued: F/T/B). Test whether bit16 combined with an
#    adjacent bit forms a cleaner 2-bit field distinguishing all three states,
#    not just a binary lean.
# ---------------------------------------------------------------------------
def dir_travel_value(tags):
    ow = tags.get("oneway")
    if ow in ("yes", "1", "true"):
        return "F"
    if ow in ("-1",):
        return "T"
    if ow in ("no", "0", "false") or (tags.get("highway") in LOCAL_CLASSES and "oneway" not in tags):
        return "B"
    return None


grid, n = build_grid(lambda t: dir_travel_value(t) if t.get("highway") in LOCAL_CLASSES else None)
print(f"[dir_travel] indexed segments: {n}")
matched = match_edges(grid)
print(f"[dir_travel] matched {len(matched)} / {len(edges)} edges")
from collections import Counter
print("[dir_travel] value counts:", Counter(m["value"] for m in matched))

# Test every 2-bit pair (not already claimed) against the 3-way F/T/B label,
# scoring by how well a simple lookup table reproduces it.
FTB = [m for m in matched]
best = []
for bit_a in range(32):
    if bit_a in SKIP_BITS:
        continue
    for bit_b in range(32):
        if bit_b in SKIP_BITS or bit_b <= bit_a:
            continue
        table = defaultdict(lambda: Counter())
        for m in FTB:
            key = ((m["word"] >> bit_a) & 1, (m["word"] >> bit_b) & 1)
            table[key][m["value"]] += 1
        # score: how many of the 3 F/T/B labels get their own majority 2-bit combo
        majorities = {}
        for key, counts in table.items():
            majorities[key] = counts.most_common(1)[0][0]
        distinct_majority_labels = len(set(majorities.values()))
        total = len(FTB)
        correct = sum(table[key][majorities[key]] for key in table)
        if distinct_majority_labels >= 2:
            best.append((correct / total, distinct_majority_labels, bit_a, bit_b, dict(table)))
best.sort(reverse=True)
print("\n[dir_travel] best 2-bit combos (accuracy, distinct labels covered):")
for acc, dl, a, b, table in best[:8]:
    print(f"  bits ({a},{b}): accuracy={acc:.2f} distinct_labels={dl}")
    for key, counts in sorted(table.items()):
        print(f"    {key}: {dict(counts)}")

search_single_bits([{"value": 1 if m["value"] in ("F", "T") else 0, "word": m["word"]} for m in matched],
                    "dir_travel as binary (any oneway vs both)")


# ---------------------------------------------------------------------------
# 2. PHYS_LANES: look for a multi-bit field ordinally correlated with the
#    real lane count (not just laneHint's single bit12).
# ---------------------------------------------------------------------------
def lanes_value(tags):
    lanes = tags.get("lanes")
    if lanes is None:
        return None
    try:
        v = int(lanes)
    except ValueError:
        return None
    return v if 1 <= v <= 8 else None


grid, n = build_grid(lambda t: lanes_value(t) if t.get("highway") in LOCAL_CLASSES else None)
print(f"\n[lanes] indexed segments: {n}")
matched_lanes = match_edges(grid)
print(f"[lanes] matched {len(matched_lanes)} / {len(edges)} edges")
print("[lanes] value counts:", Counter(m["value"] for m in matched_lanes))

if len(matched_lanes) >= 15:
    ys = [m["value"] for m in matched_lanes]
    results = []
    # single bits (ordinal correlation, not just presence/absence)
    for bit in range(32):
        if bit in SKIP_BITS:
            continue
        xs = [(m["word"] >> bit) & 1 for m in matched_lanes]
        if len(set(xs)) < 2:
            continue
        r = spearman(xs, ys)
        results.append((abs(r), "bit", bit, r))
    # 2/3-bit windows read as small integers (e.g. bits 5-7 already used for
    # speed; try other adjacent windows for a lane-count-like field)
    for width in (2, 3):
        for start in range(0, 32 - width + 1):
            field_bits = set(range(start, start + width))
            if field_bits & SKIP_BITS:
                continue
            xs = [(m["word"] >> start) & ((1 << width) - 1) for m in matched_lanes]
            if len(set(xs)) < 2:
                continue
            r = spearman(xs, ys)
            results.append((abs(r), f"{width}bit@", start, r))
    results.sort(reverse=True)
    print("[lanes] top ordinal correlations (Spearman) with real lane count:")
    for absr, kind, pos, r in results[:12]:
        print(f"  {kind}{pos}: r={r:+.3f}")
else:
    print("[lanes] too few matched examples")


# ---------------------------------------------------------------------------
# 3. BRIDGE / TUNNEL / ROUNDABOUT / TOLLWAY: simple booleans upstream per
#    morituri -- re-search all unclaimed bits for each, now on a fresh,
#    larger OSM pull.
# ---------------------------------------------------------------------------
def bool_extractor(key, true_vals):
    def f(tags):
        return 1 if tags.get(key) in true_vals else (0 if key in tags or key == "junction" else None)
    return f


grid, n = build_grid(lambda t: 1 if t.get("bridge") not in (None, "no") else (0 if "highway" in t else None))
print(f"\n[bridge] indexed segments: {n}")
m_bridge = match_edges(grid)
search_single_bits(m_bridge, "bridge")

grid, n = build_grid(lambda t: 1 if t.get("tunnel") not in (None, "no") else (0 if "highway" in t else None))
print(f"\n[tunnel] indexed segments: {n}")
m_tunnel = match_edges(grid)
search_single_bits(m_tunnel, "tunnel")

grid, n = build_grid(lambda t: 1 if t.get("junction") == "roundabout" else (0 if "highway" in t else None))
print(f"\n[roundabout] indexed segments: {n}")
m_round = match_edges(grid)
search_single_bits(m_round, "roundabout")

grid, n = build_grid(lambda t: 1 if t.get("toll") == "yes" else (0 if "highway" in t else None))
print(f"\n[tollway] indexed segments: {n}")
m_toll = match_edges(grid)
search_single_bits(m_toll, "tollway")
