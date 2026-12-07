#!/usr/bin/env python3
"""Read-only check for the car-test faults "position and destination snap to 2017
roads" (czechia-osm v5, Dec 7): what the routing tiles hold around one position.

Run from the repository root (nothing is written):

    PYTHONPATH=. python3 tools/snap_check.py ISO LON LAT [--radius M] [--osm PBF] [--original ISO]

For the position: the tile that owns its 1 km cell (``ED722.ras``), then for every
detailed tile whose box comes near it, the links within ``--radius`` metres: distance,
length, street names, house-number groups, the attribute word (class bits 2-0,
direction, speed category, pair words), and the link's connected part in the tile
(its size, its border nodes, whether it is the tile's largest part, and the same for
the networks of class <= 4 and <= 5). ``--original``: the same for the original disc,
to tell 2017 roads from new ones. ``--osm``: the OSM highways within the radius with
their tags, and their end nodes that no other highway shares (a street that ends
next to a road without a junction).
"""
import argparse
import collections
import math
import sys
from struct import unpack_from

from ntg1.core import Disc
from ntg1.geometry import GeometryDecoder
from ntg1.link_attributes import decode as decode_word
from ntg1.model import native
from ntg1.tile_add import NO_TILE, raster_tile

PAD = 3000          # native units: a tile box this near the position is looked at


def metres(lat):
    return 111320 / 72000 * math.cos(math.radians(lat)), 111320 * 0.000009


def seg_dist(p, a, b, k):
    kx, ky = k
    ax, ay = (p[0] - a[0]) * kx, (p[1] - a[1]) * ky
    dx, dy = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, (ax * dx + ay * dy) / L))
    return math.hypot(ax - t * dx, ay - t * dy), math.sqrt(L)


def open_disc(path):
    disc = Disc(path, require_full_integrity=False)
    disc.verifiedMD5Count = len(disc.expectedMD5)       # decoders only, as the CLI does
    return disc


def parts(edges, keep):
    """Connected parts of the links ``keep`` accepts: node -> part, part -> node count."""
    near = collections.defaultdict(set)
    for e in edges:
        if keep(e):
            near[e.from_].add(e.to)
            near[e.to].add(e.from_)
    part, sizes = {}, []
    for s in near:
        if s in part:
            continue
        k, stack, n = len(sizes), [s], 0
        part[s] = k
        while stack:
            u = stack.pop()
            n += 1
            for v in near[u]:
                if v not in part:
                    part[v] = k
                    stack.append(v)
        sizes.append(n)
    return part, sizes


def word_of(e):
    ad = e.attributeDecoding or {}
    return ad.get("expandedDictionaryWord"), tuple(ad.get("pairWords") or ())


def report_disc(label, path, x, y, lat, radius):
    disc = open_disc(path)
    k = metres(lat)
    members = {m.name: m for m in disc.members}
    ras = members["ED722.ras"]
    owner = raster_tile(disc.read(ras.offset, ras.size), x, y)
    tiles = {}
    for m in disc.members:
        if m.name.endswith("_1.xac") and m.size >= 100:
            h = disc.read(m.offset, 100)
            tiles[m.name] = (unpack_from(">H", h, 76)[0], unpack_from(">4i", h, 84))
    owner_name = next((n for n, (num, _) in tiles.items() if num == owner), None)
    print(f"== {label}: {path}")
    print(f"position native ({x}, {y}); ED722.ras cell owner: tile {owner if owner != NO_TILE else 'none'}"
          f" = {owner_name}")
    near = [n for n, (num, b) in sorted(tiles.items())
            if num == owner or (b[0] - PAD <= x <= b[2] + PAD and b[1] - PAD <= y <= b[3] + PAD)]
    for name in near:
        g = GeometryDecoder.decode(disc, members[name])
        pts = g.points
        idx = {p.recordOffset: i for i, p in enumerate(pts)}
        border = {idx[b.recordOffset] for b in g.boundaryNodes if b.recordOffset in idx}
        all_part, all_sizes = parts(g.edges, lambda e: True)
        largest = max(range(len(all_sizes)), key=all_sizes.__getitem__) if all_sizes else None
        border_in = collections.Counter(all_part[i] for i in border if i in all_part)
        cls_parts = {}
        for top in (4, 5):
            def keep(e, top=top):
                w, _ = word_of(e)
                return w is not None and (w & 7) <= top and (w & 0x18) != 0x18
            cp, cs = parts(g.edges, keep)
            cls_parts[top] = (cp, cs, max(range(len(cs)), key=cs.__getitem__) if cs else None)
        rows = []
        for e in g.edges:
            a, b = pts[e.from_], pts[e.to]
            d, length = seg_dist((x, y), (a.x, a.y), (b.x, b.y), k)
            if d <= radius:
                rows.append((d, length, e))
        print(f"-- {name} (tile {tiles[name][0]}, box {tiles[name][1]}): {len(g.points)} nodes, "
              f"{len(g.edges)} links, {len(all_sizes)} connected parts (largest {max(all_sizes) if all_sizes else 0} "
              f"nodes), {len(border)} border nodes; {len(rows)} links within {radius:.0f} m")
        for d, length, e in sorted(rows, key=lambda r: r[0]):
            w, pair = word_of(e)
            names = ",".join((n.get("text") or f"#{n.get('nameID')}") for n in (e.streetNames or [])) or "-"
            p = all_part.get(e.from_)
            where = "largest" if p == largest else f"part of {all_sizes[p]} nodes, {border_in.get(p, 0)} border nodes"
            cl = []
            for top, (cp, cs, big) in cls_parts.items():
                q = cp.get(e.from_)
                cl.append(f"<={top}:" + ("-" if q is None else ("main" if q == big else f"piece{cs[q]}")))
            if w is None:
                attr = "no word"
            else:
                la = decode_word(w, pair)
                attr = (f"word {w:#010x} class {w & 7} ({la.class_code:03b}.{la.local_code:03b}) {la.direction} "
                        f"speed {la.speed_category}" + (f" pair {' '.join(f'{v:#06x}' for v in pair)}" if pair else ""))
            hn = len(g.houseNumbers.get(e.recordOffset, ()))
            a, b = pts[e.from_], pts[e.to]
            print(f"  {d:6.1f} m  len {length:6.1f}  {names[:40]:40}  {attr}  [{where}; {' '.join(cl)}]"
                  f"{'  hn groups ' + str(hn) if hn else ''}  ({a.x},{a.y})-({b.x},{b.y})")
    disc.close()


def report_osm(pbf, lon, lat, radius):
    from ntg1.osm_pbf import read_osm_box
    d = radius / 111320 * 3
    osm = read_osm_box(pbf, (lon - d * 1.6, lat - d, lon + d * 1.6, lat + d), ways=lambda t: "highway" in t)
    use = collections.Counter(n for _, refs in osm.ways.values() for n in set(refs))
    x, y = native(lon, lat)
    k = metres(lat)
    print(f"== OSM {pbf}: {len(osm.ways)} highways touch the box")
    rows = []
    for wid, (tags, refs) in osm.ways.items():
        pts = [native(*osm.nodes[n]) for n in refs if n in osm.nodes]
        if len(pts) < 2:
            continue
        dist = min(seg_dist((x, y), a, b, k)[0] for a, b in zip(pts, pts[1:]))
        if dist <= radius:
            rows.append((dist, wid, tags, refs))
    keys = ("highway", "name", "service", "access", "motor_vehicle", "vehicle", "oneway", "junction",
            "layer", "surface", "construction", "area")
    for dist, wid, tags, refs in sorted(rows, key=lambda r: r[0]):
        t = " ".join(f"{k}={tags[k]}" for k in keys if k in tags)
        ends = [("start", refs[0]), ("end", refs[-1])]
        loose = [w for w, n in ends if use[n] <= 1]
        joints = sum(1 for n in set(refs) if use[n] > 1)
        print(f"  {dist:6.1f} m  way {wid}  {t}  nodes {len(refs)}, junction nodes {joints}"
              + (f", free ends: {' '.join(loose)}" if loose else ""))
        for w, n in ends:
            if use[n] <= 1 and n in osm.nodes:
                p = native(*osm.nodes[n])
                gap = min((seg_dist(p, native(*osm.nodes[a]), native(*osm.nodes[b]), k)[0], ow)
                          for ow, (_, rr) in osm.ways.items() if ow != wid
                          for a, b in zip(rr, rr[1:]) if a in osm.nodes and b in osm.nodes)
                print(f"           {w} node {n}: nearest other highway {gap[0]:.1f} m (way {gap[1]})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso")
    ap.add_argument("lon", type=float)
    ap.add_argument("lat", type=float)
    ap.add_argument("--radius", type=float, default=150.0)
    ap.add_argument("--osm")
    ap.add_argument("--original")
    a = ap.parse_args()
    x, y = native(a.lon, a.lat)
    report_disc("built image", a.iso, x, y, a.lat, a.radius)
    if a.original:
        report_disc("original", a.original, x, y, a.lat, a.radius)
    if a.osm:
        report_osm(a.osm, a.lon, a.lat, a.radius)


if __name__ == "__main__":
    sys.exit(main())
