"""House numbers from OpenStreetMap for a rebuilt XAC tile (ROADMAP M5).

The disc's own numbers are kept (moved onto the new links by ``osm_xac.build``); OSM adds
the numbers the disc does not have on that street. Steps:

1. Address points: OSM nodes and ways (buildings, centroid) with ``addr:housenumber`` and
   ``addr:street``; the leading digits are the number (the disc stores no letter
   suffixes, docs/archive/HOUSE-NUMBERS.md §5.3).
2. Each point goes to the nearest new link carrying its street's name ID, within
   ``MAX_M``, on the left (low nibble) or right (high nibble) of the link's stored
   a -> b direction.
3. Per link and side, the numbers become runs of every second number (nibble 3) where
   they step by 2, else single numbers; one group per link pairs the left and right runs.
4. ``append_groups`` adds the groups at the end of each street's record. Records written by
   ``xac_refs.rebuild_house_numbers`` start with an absolute reference, and the new groups
   use absolute references only, so no front-coded delta changes meaning.

Header +36 (the "address-entry count") has no known generation rule; the firmware only
requires it to be positive (docs/archive/REA-HOUSE-HEADER-USES.md). It is raised by the
number of sides added, which keeps it tracking the side count as on the original discs.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from struct import pack_into, unpack_from

from .house_numeric_codec import NumberRange, encode_group
from .model import native

MAX_M = 80.0


def address_points(osm) -> list:
    """[((x, y) native, street, number)] from OSM nodes and ways with an address."""
    out = []
    raw = [(osm.nodes[n], t) for n, t in osm.node_tags.items() if n in osm.nodes]
    for tags, refs in osm.ways.values():
        if "addr:housenumber" in tags:
            pts = [osm.nodes[n] for n in refs if n in osm.nodes]
            if pts:
                raw.append(((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)), tags))
    for (lon, lat), tags in raw:
        if "addr:street" not in tags or "addr:housenumber" not in tags:
            continue
        for part in re.split(r"[;,]", tags["addr:housenumber"]):
            m = re.match(r"\s*(\d+)", part)
            if m and 0 < int(m.group(1)) < 1 << 31:
                out.append((native(lon, lat), tags["addr:street"], int(m.group(1))))
    return out


def _scale(lat_native: float) -> float:
    """Metres per native x unit over metres per native y unit."""
    lat = lat_native * 0.000009
    return (111320 / 72000 * math.cos(math.radians(lat))) / (111320 * 0.000009)


def place(points: list, nodes: dict, links: dict, street_links: dict, street_id) -> tuple:
    """Assign points to links. ``nodes``: id -> (x, y); ``links``: id -> (a, b);
    ``street_links``: name ID -> [link ids]; ``street_id(street) -> name ID or None``.
    Returns ({(name ID, link id): {"L": set, "R": set}}, unplaced count)."""
    best_of = {}                        # (name ID, number) -> (distance, link, side)
    unplaced = 0
    for (x, y), street, number in points:
        nid = street_id(street)
        if nid is None or nid not in street_links:
            unplaced += 1
            continue
        k = _scale(y)
        best = None
        for lid in street_links[nid]:
            a, b = links[lid]
            (ax, ay), (bx, by) = nodes[a], nodes[b]
            dx, dy = (bx - ax) * k, by - ay
            px, py = (x - ax) * k, y - ay
            L = dx * dx + dy * dy
            t = 0.0 if L == 0 else max(0.0, min(1.0, (px * dx + py * dy) / L))
            d = math.hypot(px - t * dx, py - t * dy) * 111320 * 0.000009
            if best is None or d < best[0]:
                best = (d, lid, "L" if dx * py - dy * px > 0 else "R")
        if best is None or best[0] > MAX_M:
            unplaced += 1
            continue
        if (nid, number) not in best_of or best[0] < best_of[(nid, number)][0]:
            best_of[(nid, number)] = best      # a number tagged twice (entrance and building)
    found = defaultdict(lambda: {"L": set(), "R": set()})
    for (nid, number), (_, lid, side) in best_of.items():
        found[(nid, lid)][side].add(number)
    return dict(found), unplaced


def runs(numbers) -> list:
    """Sorted numbers -> NumberRanges: steps of 2 join into a run, others stay single."""
    out = []
    for n in sorted(numbers):
        if out and n - out[-1][1] == 2:
            out[-1][1] = n
        else:
            out.append([n, n])
    return [NumberRange(a, b, 2 if a != b else 1) for a, b in out]


def link_groups(left: set, right: set) -> list:
    """[(left range or None, right range or None)] for one link."""
    lr, rr = runs(left), runs(right)
    return [(lr[i] if i < len(lr) else None, rr[i] if i < len(rr) else None)
            for i in range(max(len(lr), len(rr)))]


def covered(groups: list) -> set:
    """Numbers a decoded street record already holds (both sides)."""
    out = set()
    for g in groups:
        out.update(g.left.numbers() or ())
        out.update(g.right.numbers() or ())
    return out


def encode_street(items: list) -> tuple:
    """``items``: [(left set, right set, (block, word))] -> (record bytes, sides added)."""
    body, sides = bytearray(), 0
    for left, right, ref in items:
        for lg, rg in link_groups(left, right):
            body += encode_group(lg, rg, [ref])
            sides += (lg is not None) + (rg is not None)
    return bytes(body), sides


def append_groups(section: bytes, extra: dict, sides: int) -> bytes:
    """HAUSNUMMERN section (with frame) with ``extra[name ID]`` bytes appended to each
    street's record; header +36 raised by ``sides``."""
    if not extra:
        return section
    count, t_off, t_size, entries, p_off, p_size = unpack_from(">6I", section, 24)
    bounds = [int.from_bytes(section[t_off + 3 * i:t_off + 3 * i + 3], "big") for i in range(count)]
    records = [section[p_off + bounds[i]:p_off + bounds[i + 1]] for i in range(count - 1)]
    for nid, data in extra.items():
        records[nid] = records[nid] + data
    new_bounds = [0]
    for r in records:
        new_bounds.append(new_bounds[-1] + len(r))
    if new_bounds[-1] > 0xFFFFFF:
        raise ValueError("House-number payload exceeds its 24-bit index")
    head = bytearray(section[:p_off])
    for i, b in enumerate(new_bounds):
        head[t_off + 3 * i:t_off + 3 * i + 3] = b.to_bytes(3, "big")
    pack_into(">I", head, 36, entries + sides)
    pack_into(">I", head, 44, new_bounds[-1])
    body = bytes(head) + b"".join(records)
    out = bytearray(body + bytes(-len(body) % 4))
    pack_into(">I", out, 16, len(out) - 20)
    return bytes(out)
