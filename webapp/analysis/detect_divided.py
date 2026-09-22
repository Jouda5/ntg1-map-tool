"""Geometric test for NAVSTREETS 'Multiply Digitised': a >3m physical median
means opposing carriageways are digitized as two separate, parallel, nearby
links rather than one link with a Divider flag. Detect candidate parallel-edge
pairs directly in our own decoded geometry (no OSM needed), then check whether
any unclaimed bit in the attribute dictionary word cleanly marks them."""
import json
import math
import sys
from collections import defaultdict

geom_file = sys.argv[1] if len(sys.argv) > 1 else "/tmp/cs0y1_geom.json"
GEOM = json.load(open(geom_file))
points = GEOM["points"]
edges = GEOM["edges"]
bbox = GEOM["bbox"]
lat0 = (bbox["minLat"] + bbox["maxLat"]) / 2


def to_xy(lat, lon):
    x = (lon - bbox["minLon"]) * math.cos(math.radians(lat0)) * 111320
    y = (lat - lat0) * 111320
    return x, y


def ed722_geo(x, y):
    return x / 72000, y * 0.000009


# Precompute each edge's endpoints in local metres + midpoint + unit direction.
info = []
for e in edges:
    pf, pt = points[e["from"]], points[e["to"]]
    lon1, lat1 = ed722_geo(pf["x"], pf["y"])
    lon2, lat2 = ed722_geo(pt["x"], pt["y"])
    ax, ay = to_xy(lat1, lon1)
    bx, by = to_xy(lat2, lon2)
    length = math.hypot(bx - ax, by - ay)
    if length < 3:  # skip degenerate/very short links
        info.append(None)
        continue
    ux, uy = (bx - ax) / length, (by - ay) / length
    mx, my = (ax + bx) / 2, (ay + by) / 2
    info.append({"ax": ax, "ay": ay, "bx": bx, "by": by, "mx": mx, "my": my,
                 "ux": ux, "uy": uy, "len": length,
                 "from": e["from"], "to": e["to"],
                 "word": e["attributeDecoding"]["expandedDictionaryWord"]})

CELL = 25.0
grid = defaultdict(list)
for i, inf in enumerate(info):
    if inf is None:
        continue
    grid[(int(inf["mx"] // CELL), int(inf["my"] // CELL))].append(i)

PERP_MAX = 14.0   # candidate carriageway separation, metres
ALIGN_MIN = 0.94  # |cos angle| between directions (parallel or antiparallel)
MIN_LEN_RATIO = 0.4

paired = [False] * len(info)
pair_count = 0
for i, a in enumerate(info):
    if a is None:
        continue
    cx0, cy0 = int(a["mx"] // CELL), int(a["my"] // CELL)
    best = None
    for cx in range(cx0 - 1, cx0 + 2):
        for cy in range(cy0 - 1, cy0 + 2):
            for j in grid.get((cx, cy), []):
                if j == i:
                    continue
                b = info[j]
                if b is None:
                    continue
                if a["from"] == b["from"] or a["from"] == b["to"] or a["to"] == b["from"] or a["to"] == b["to"]:
                    continue  # shares a node -- not a separate parallel carriageway
                align = abs(a["ux"] * b["ux"] + a["uy"] * b["uy"])
                if align < ALIGN_MIN:
                    continue
                if min(a["len"], b["len"]) / max(a["len"], b["len"]) < MIN_LEN_RATIO:
                    continue
                # perpendicular distance from b's midpoint to a's infinite line
                dx, dy = b["mx"] - a["mx"], b["my"] - a["my"]
                perp = abs(dx * (-a["uy"]) + dy * a["ux"])
                along = abs(dx * a["ux"] + dy * a["uy"])
                if perp > PERP_MAX or perp < 1.0:
                    continue
                if along > a["len"] * 0.6 + 10:
                    continue
                best = (j, perp)
                break
            if best:
                break
        if best:
            break
    if best:
        paired[i] = True
        pair_count += 1

print(f"edges with a candidate parallel-carriageway partner: {pair_count} / {sum(1 for x in info if x)}")

CLAIMED = {5, 6, 7, 12, 15, 25, 29, 30, 31}


def phi(xs, ys):
    n = len(xs)
    if n < 5:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    denx = sum((a - mx) ** 2 for a in xs) ** 0.5
    deny = sum((b - my) ** 2 for b in ys) ** 0.5
    return num / (denx * deny) if denx and deny else 0.0


rows = [(info[i]["word"], paired[i]) for i in range(len(info)) if info[i] is not None]
ys = [1 if p else 0 for _, p in rows]
words = [w for w, _ in rows]
n_pos = sum(ys)
print(f"n={len(rows)} paired={n_pos} unpaired={len(rows)-n_pos}")

if n_pos >= 8:
    results = []
    for bit in range(32):
        if bit in CLAIMED:
            continue
        xs = [(w >> bit) & 1 for w in words]
        if len(set(xs)) < 2:
            continue
        r = phi(xs, ys)
        results.append((abs(r), bit, r))
    results.sort(reverse=True)
    print("\ntop bit correlations with 'has parallel partner':")
    for absr, bit, r in results[:10]:
        xs = [(w >> bit) & 1 for w in words]
        print(f"  bit {bit:2d}: r={r:+.3f}  (1-count={sum(xs)}/{len(xs)})")
