"""Correlate ED722_CS0Y_1.xac decoded link attributes against real OSM road
classifications for the same area (Belgrade), to find which bits/fields in
the ED722 attribute dictionary encode NAVTEQ-style Functional Class / access
characteristics documented in the NAVSTREETS reference manual.
"""
import json
import math
from collections import Counter, defaultdict

GEOM = json.load(open("/tmp/cs0y1_geom.json"))
OSM = json.load(open("/tmp/overpass_result.json"))

points = GEOM["points"]
edges = GEOM["edges"]
bbox = GEOM["bbox"]
lat0 = (bbox["minLat"] + bbox["maxLat"]) / 2

# NAVTEQ-style functional-class ordinal guess for OSM highway tags (1=highest).
CLASS_ORDINAL = {
    "motorway": 1, "motorway_link": 1,
    "trunk": 2, "trunk_link": 2,
    "primary": 2, "primary_link": 2,
    "secondary": 3, "secondary_link": 3,
    "tertiary": 3, "tertiary_link": 3,
    "unclassified": 4,
    "residential": 4, "living_street": 4,
    "service": 5, "track": 5,
}
DRIVABLE = set(CLASS_ORDINAL)


def to_xy(lat, lon):
    # equirectangular, metres, centred on tile
    x = (lon - bbox["minLon"]) * math.cos(math.radians(lat0)) * 111320
    y = (lat - lat0) * 111320
    return x, y


# --- Build OSM segment index (grid hash) ---
CELL = 60.0  # metres
grid = defaultdict(list)  # (cx,cy) -> list of (ax,ay,bx,by,class)
seg_count = 0
for el in OSM["elements"]:
    if el.get("type") != "way" or "tags" not in el:
        continue
    hcls = el["tags"].get("highway")
    if hcls not in DRIVABLE:
        continue
    geom = el.get("geometry")
    if not geom:
        continue
    pts = [to_xy(g["lat"], g["lon"]) for g in geom]
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        seg_count += 1
        for cx in {int(ax // CELL), int(bx // CELL)}:
            for cy in {int(ay // CELL), int(by // CELL)}:
                grid[(cx, cy)].append((ax, ay, bx, by, hcls))
print(f"OSM drivable segments indexed: {seg_count}")


def dist_point_seg(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def nearest_class(px, py, radius=25.0):
    cx0, cy0 = int(px // CELL), int(py // CELL)
    best = radius
    best_cls = None
    for cx in range(cx0 - 1, cx0 + 2):
        for cy in range(cy0 - 1, cy0 + 2):
            for ax, ay, bx, by, cls in grid.get((cx, cy), []):
                d = dist_point_seg(px, py, ax, ay, bx, by)
                if d < best:
                    best = d
                    best_cls = cls
    return best_cls, best


# ED722 native -> geographic
def ed722_geo(x, y):
    return x / 72000, y * 0.000009  # (lon, lat)


matched = []
unmatched = 0
for e in edges:
    p_from = points[e["from"]]
    p_to = points[e["to"]]
    mx = (p_from["x"] + p_to["x"]) / 2
    my = (p_from["y"] + p_to["y"]) / 2
    lon, lat = ed722_geo(mx, my)
    px, py = to_xy(lat, lon)
    cls, d = nearest_class(px, py)
    if cls is None:
        unmatched += 1
        continue
    ad = e["attributeDecoding"]
    matched.append({
        "cls": cls, "ordinal": CLASS_ORDINAL[cls], "dist": d,
        "dictionaryIndex": ad["dictionaryIndex"],
        "expandedDictionaryWord": ad["expandedDictionaryWord"],
        "pairWords": tuple(ad["pairWords"]),
        "listWords": tuple(ad["listWords"]),
        "localTail": tuple(ad["localTail"]),
        "localMode": ad["localMode"],
        "crossBlock": e["crossBlock"],
    })

print(f"edges matched to an OSM road within 25m: {len(matched)} / {len(edges)} (unmatched {unmatched})")
print()
print("=== OSM class distribution among matched edges ===")
print(Counter(m["cls"] for m in matched).most_common())

with open("/tmp/matched.json", "w") as f:
    json.dump(matched, f)
