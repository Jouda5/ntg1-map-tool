"""Deeper pass on node metadata: associate each extended-coordinate node with
the SINGLE nearest OSM road (not independent bridge/tunnel searches), pull its
bridge/tunnel/layer tags, and search metadata bit-fields for a numeric
correlation with OSM's `layer` value (a real signed integer: negative for
tunnels/underpasses, positive for bridges/viaducts, 0/absent at grade)."""
import json
import math
from collections import Counter, defaultdict

recs = json.load(open("/tmp/fr9e1_records.json"))
OSM = json.load(open("/tmp/overpass_result_fr.json"))
GEOM = json.load(open("/tmp/fr9e1_geom.json"))
bbox = GEOM["bbox"]
lat0 = (bbox["minLat"] + bbox["maxLat"]) / 2


def to_xy(lat, lon):
    x = (lon - bbox["minLon"]) * math.cos(math.radians(lat0)) * 111320
    y = (lat - lat0) * 111320
    return x, y


def ed722_geo(x, y):
    return x / 72000, y * 0.000009


def parse_layer(v):
    if v is None:
        return None
    try:
        return int(v)
    except ValueError:
        return None


CELL = 60.0
grid = defaultdict(list)
for el in OSM["elements"]:
    if el.get("type") != "way" or "tags" not in el or "highway" not in el["tags"]:
        continue
    t = el["tags"]
    bridge = 1 if "bridge" in t else 0
    tunnel = 1 if t.get("tunnel") in ("yes", "passage") else 0
    layer = parse_layer(t.get("layer"))
    geom = el.get("geometry")
    if not geom:
        continue
    pts = [to_xy(g["lat"], g["lon"]) for g in geom]
    for i in range(len(pts) - 1):
        ax, ay = pts[i]
        bx, by = pts[i + 1]
        for cx in {int(ax // CELL), int(bx // CELL)}:
            for cy in {int(ay // CELL), int(by // CELL)}:
                grid[(cx, cy)].append((ax, ay, bx, by, bridge, tunnel, layer))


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
    best_row = None
    for cx in range(cx0 - 1, cx0 + 2):
        for cy in range(cy0 - 1, cy0 + 2):
            for ax, ay, bx, by, bridge, tunnel, layer in grid.get((cx, cy), []):
                d = dist_point_seg(px, py, ax, ay, bx, by)
                if d < best:
                    best = d
                    best_row = (bridge, tunnel, layer)
    return best_row


ext = [r for r in recs if r["coordinateWords"] == 3 and r["x"] is not None and r["metadata"]]
rows = []
for r in ext:
    lon, lat = ed722_geo(r["x"], r["y"])
    px, py = to_xy(lat, lon)
    hit = nearest(px, py)
    if hit is None:
        continue
    bridge, tunnel, layer = hit
    rows.append({"md0": r["metadata"][0], "mdlen": len(r["metadata"]),
                 "bridge": bridge, "tunnel": tunnel, "layer": layer})

print(f"extended nodes with a nearby (<=20m) OSM road match: {len(rows)} / {len(ext)}")
have_layer = [r for r in rows if r["layer"] is not None]
print(f"...of those, with an explicit OSM layer tag: {len(have_layer)}")
print("layer value distribution among matched:", Counter(r["layer"] for r in have_layer).most_common())

# --- candidate field extraction functions ---
def nib(v, i):
    return (v >> (4 * i)) & 0xf


def sign4(n):
    return n - 16 if n >= 8 else n


candidates = {
    "nibble0 (bits0-3)": lambda v: nib(v, 0),
    "nibble1 (bits4-7)": lambda v: nib(v, 1),
    "nibble2 (bits8-11)": lambda v: nib(v, 2),
    "nibble3 (bits12-15)": lambda v: nib(v, 3),
    "nibble2 signed": lambda v: sign4(nib(v, 2)),
    "nibble3 signed": lambda v: sign4(nib(v, 3)),
    "low byte": lambda v: v & 0xff,
    "high byte": lambda v: (v >> 8) & 0xff,
    "byte1 as signed8": lambda v: ((v & 0xff) - 256) if (v & 0xff) >= 128 else (v & 0xff),
}


def pearson(xs, ys):
    n = len(xs)
    if n < 5:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in zip(xs, ys))
    denx = sum((a - mx) ** 2 for a in xs) ** 0.5
    deny = sum((b - my) ** 2 for b in ys) ** 0.5
    return num / (denx * deny) if denx and deny else 0.0


print("\n=== correlation of candidate fields (metadata[0]) with OSM layer (signed, n={}) ===".format(len(have_layer)))
ys = [r["layer"] for r in have_layer]
for name, fn in candidates.items():
    xs = [fn(r["md0"]) for r in have_layer]
    r = pearson(xs, ys)
    print(f"  {name:22s} pearson r={r:+.3f}")

print("\n=== breakdown: nibble2 (bits8-11) vs layer sign ===")
by_nib2 = defaultdict(list)
for r in have_layer:
    by_nib2[nib(r["md0"], 2)].append(r["layer"])
for k in sorted(by_nib2):
    vs = by_nib2[k]
    print(f"  nibble2={k:2d} (0x{k:x}): n={len(vs):3d} mean_layer={sum(vs)/len(vs):+.2f} values={Counter(vs).most_common(6)}")

print("\n=== breakdown: nibble3 (bits12-15) vs layer sign ===")
by_nib3 = defaultdict(list)
for r in have_layer:
    by_nib3[nib(r["md0"], 3)].append(r["layer"])
for k in sorted(by_nib3):
    vs = by_nib3[k]
    print(f"  nibble3={k:2d} (0x{k:x}): n={len(vs):3d} mean_layer={sum(vs)/len(vs):+.2f} values={Counter(vs).most_common(6)}")

print("\n=== breakdown: (nibble3,nibble2) pair vs layer ===")
by_pair = defaultdict(list)
for r in have_layer:
    by_pair[(nib(r["md0"], 3), nib(r["md0"], 2))].append(r["layer"])
for k in sorted(by_pair, key=lambda k: -len(by_pair[k])):
    vs = by_pair[k]
    print(f"  (n3,n2)={k} n={len(vs):3d} mean_layer={sum(vs)/len(vs):+.2f} bridge_rate={sum(1 for r in have_layer if (nib(r['md0'],3),nib(r['md0'],2))==k and r['bridge'])/len(vs):.2f} tunnel_rate={sum(1 for r in have_layer if (nib(r['md0'],3),nib(r['md0'],2))==k and r['tunnel'])/len(vs):.2f}")

# also test using bridge/tunnel booleans directly (bigger n than layer)
print(f"\n=== nibble2/nibble3 vs bridge/tunnel booleans (n={len(rows)}) ===")
for k in sorted(set((nib(r["md0"],3), nib(r["md0"],2)) for r in rows), key=lambda k: -sum(1 for r in rows if (nib(r['md0'],3),nib(r['md0'],2))==k)):
    sub = [r for r in rows if (nib(r["md0"],3), nib(r["md0"],2)) == k]
    if len(sub) < 5:
        continue
    br = sum(r["bridge"] for r in sub)/len(sub)
    tu = sum(r["tunnel"] for r in sub)/len(sub)
    print(f"  (n3,n2)={k}: n={len(sub):3d} bridge_rate={br:.2f} tunnel_rate={tu:.2f}")
