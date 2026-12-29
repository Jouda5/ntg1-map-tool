"""House numbers from OpenStreetMap for a rebuilt XAC tile (ROADMAP M5).

The disc's own numbers are kept (moved onto the new links by ``osm_xac.build``); OSM adds
the numbers the disc does not have on that street. Steps:

1. Address points: OSM nodes and ways (buildings, centroid) with ``addr:housenumber`` and
   ``addr:street``; the leading digits are the number (the disc stores no letter
   suffixes, docs/archive/HOUSE-NUMBERS.md §5.3). Czech and Slovak addresses carry two
   numbers, ``1234/5``: the conscription number of the building and the orientation
   number on the street. The disc stores the orientation number (``addr:streetnumber``,
   the part after the slash; docs/CZECHIA.md). An address with a place and no street
   (``addr:place``: a village without street names) takes the place name as its street:
   the disc names such a village's roads after the village.
2. Each point goes to the nearest new link carrying its street's name ID, within
   ``MAX_M``, on the left (low nibble) or right (high nibble) of the link's stored
   a -> b direction.
3. Per link and side, the numbers become the runs that show the houses nearest to their
   places (``runs``); one group per link pairs the left and right runs. The unit puts the
   first number of a run at the link's start and the last at its end, the others in
   proportion, and a number alone at the middle. So a run is written from high to low where
   the numbers fall along the link, and can go on over numbers without a house, as the
   disc's do. It is written also when the street lacks only some of its numbers.
4. ``add_groups`` adds the groups at the end of each street's record. Records written by
   ``xac_refs.rebuild_house_numbers`` start with an absolute reference, and the new groups
   use absolute references only, so no front-coded delta changes meaning.
5. The unit shows a number at the first group of the record that has it, and the disc's
   own groups can be a wide run on another link ("8-87"). A run that shows a number more
   than ``NEARER_M`` nearer to its house goes in front of the disc's groups (``in_front``).

Header +36 (the "address-entry count") has no known generation rule; the firmware only
requires it to be positive (docs/archive/REA-HOUSE-HEADER-USES.md). It is raised by the
number of sides added, which keeps it tracking the side count as on the original discs.
"""
from __future__ import annotations

import math
import re
from collections import defaultdict
from struct import pack_into, unpack_from
from typing import Optional

from .core import Section
from .house_numeric_codec import NumberRange, encode_group
from .housenumbers import HouseNumberDecoder
from .model import distance_m, native

MAX_M = 300.0               # as far as destination entry takes a house to a street of its name (``lit_update.JOIN_M``)
NEARER_M = 50.0             # a run of OSM's goes first where it shows a number this much nearer to its house, and none this much farther
RUN_M = 50.0                # one run more on a link must bring its houses this much nearer, all together
GAP, REACH = 20, 5          # a run joins houses up to so many numbers apart, and goes on over so many numbers at either end
NAME_M = 2000.0             # but over no number that a street of its name has within this distance
WIDE = 1 << 16              # nor over this one: the disc has no form for a run from above it to below
ENDS = {-1, 0, WIDE, WIDE + 1, 1 << 31, (1 << 31) + 1}      # where every run ends


TWO_NUMBERS = ("CZ", "SK")             # countries whose "1234/5" is conscription/orientation


def house_numbers(tags: dict) -> list:
    """The numbers an address is found by on its street: the leading digits of each part
    of ``addr:housenumber`` (``;`` or ``,`` between parts), or of ``addr:streetnumber``,
    the orientation number, when the address has one. A ``1234/5`` with a conscription
    number or in a country that writes both numbers gives 5. Elsewhere a slash means
    something else (Poland: building/flat), so the leading number stays."""
    text = tags.get("addr:streetnumber")
    if not text:
        text = tags.get("addr:housenumber", "")
        if "/" in text and ("addr:conscriptionnumber" in tags or tags.get("addr:country") in TWO_NUMBERS):
            text = ";".join(part.split("/", 1)[1] for part in re.split(r"[;,]", text) if "/" in part)
    out = []
    for part in re.split(r"[;,]", text):
        m = re.match(r"\s*(\d+)", part)
        if m and 0 < int(m.group(1)) < 1 << 31:
            out.append(int(m.group(1)))
    return out


def address_points(osm, places: bool = True) -> list:
    """[((x, y) native, street, number)] from OSM nodes and ways with an address. With
    ``places``, an address without a street but with ``addr:place`` comes with the place
    name as its street; ``place_points`` gives those alone."""
    out = []
    for point, tags in _addresses(osm):
        street = tags.get("addr:street") or (places and tags.get("addr:place"))
        if street:
            out += [(point, street, n) for n in house_numbers(tags)]
    return out


def place_points(osm) -> list:
    """[((x, y) native, place, number)]: the addresses with ``addr:place`` and no street."""
    return [(point, tags["addr:place"], n) for point, tags in _addresses(osm)
            if "addr:street" not in tags and tags.get("addr:place") for n in house_numbers(tags)]


def _raw_addresses(osm) -> list:
    """[((lon, lat), tags)] of the nodes and ways with a house number, a way at the centre
    of its nodes."""
    raw = [(osm.nodes[n], t) for n, t in osm.node_tags.items() if n in osm.nodes and "addr:housenumber" in t]
    for tags, refs in osm.ways.values():
        if "addr:housenumber" in tags:
            pts = [osm.nodes[n] for n in refs if n in osm.nodes]
            if pts:
                raw.append(((sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)), tags))
    return raw


def _addresses(osm) -> list:
    return [(native(lon, lat), tags) for (lon, lat), tags in _raw_addresses(osm)]


def _scale(lat_native: float) -> float:
    """Metres per native x unit over metres per native y unit."""
    lat = lat_native * 0.000009
    return (111320 / 72000 * math.cos(math.radians(lat))) / (111320 * 0.000009)


def _along(point: tuple, a: tuple, b: tuple) -> float:
    """Where a house stands along the link from ``a`` to ``b``: 0 at its start, 1 at its end."""
    k = _scale(point[1])
    dx, dy = (b[0] - a[0]) * k, b[1] - a[1]
    size = dx * dx + dy * dy
    return 0.5 if size == 0 else max(0.0, min(1.0, ((point[0] - a[0]) * k * dx + (point[1] - a[1]) * dy) / size))


def place(points: list, nodes: dict, links: dict, street_links: dict, street_ids, piece: Optional[dict] = None,
          along: Optional[dict] = None) -> tuple:
    """Assign points to links. ``nodes``: id -> (x, y); ``links``: id -> (a, b);
    ``street_links``: name ID -> [link ids]; ``street_ids(street)``: the name IDs of the
    streets of that name (one each: ``street_records``), of which the nearest gets the
    number. ``piece``: {(name ID, link id): k} where one name ID has several streets apart;
    a number is placed once on each. Returns ({(name ID, link id): {"L": set, "R": set}},
    unplaced count). ``along`` gets {(name ID, link id): {number: where its house is along
    the link}}."""
    best_of = {}                        # (name ID, its street, number) -> (distance, link, side, the house)
    unplaced = 0
    reach = MAX_M / (111320 * 0.000009)             # south-north, native units
    for (x, y), street, number in points:
        k = _scale(y)
        best = nid = None
        for i, lid in ((i, lid) for i in street_ids(street) for lid in street_links.get(i, ())):
            a, b = links[lid]
            (ax, ay), (bx, by) = nodes[a], nodes[b]
            if min(ay, by) - y > reach or y - max(ay, by) > reach:
                continue                # farther than MAX_M: most roads of a common name
            dx, dy = (bx - ax) * k, by - ay
            px, py = (x - ax) * k, y - ay
            L = dx * dx + dy * dy
            t = 0.0 if L == 0 else max(0.0, min(1.0, (px * dx + py * dy) / L))
            d = math.hypot(px - t * dx, py - t * dy) * 111320 * 0.000009
            if best is None or d < best[0]:
                best, nid = (d, lid, "L" if dx * py - dy * px > 0 else "R", (x, y)), i
        if best is None or best[0] > MAX_M:
            unplaced += 1
            continue
        spot = nid, piece.get((nid, best[1])) if piece else None, number
        if spot not in best_of or best[0] < best_of[spot][0]:
            best_of[spot] = best        # a number tagged twice (entrance and building)
    found = defaultdict(lambda: {"L": set(), "R": set()})
    for (nid, _, number), (_, lid, side, point) in best_of.items():
        found[(nid, lid)][side].add(number)
        if along is not None:
            along.setdefault((nid, lid), {})[number] = _along(point, *(nodes[n] for n in links[lid]))
    return dict(found), unplaced


def nearby(points: list, roads: dict, street_links: dict, street_ids) -> dict:
    """{name ID: the numbers that OSM has on streets of its name within ``NAME_M`` of the box
    around its roads}: its own houses, those too far from the road to be placed, and those of
    the next piece of the street, in another record or tile, where the unit looks for a
    number that the record lacks. ``points``, ``street_links``, ``street_ids``: as for
    ``place``; ``roads``: link id -> its two ends."""
    boxes, out = {}, defaultdict(set)
    for nid, lids in street_links.items():
        xs, ys = zip(*(p for lid in lids for p in roads[lid]))
        dy = NAME_M / (111320 * 0.000009)
        dx = dy / _scale(max(map(abs, ys)))
        boxes[nid] = min(xs) - dx, min(ys) - dy, max(xs) + dx, max(ys) + dy
    for (x, y), street, number in points:
        for nid in street_ids(street):
            x0, y0, x1, y1 = boxes.get(nid, (0, 0, -1, -1))
            if x0 <= x <= x1 and y0 <= y <= y1:
                out[nid].add(number)
    return out


def fitted(houses: list, step: int, taken) -> tuple:
    """The run of every ``step``-th number that shows the ``houses`` [(number, how far along
    the link, 0 to 1)] nearest to their places: (how far off they are, all together, in
    links; the run), from low to high or from high to low. It can go on at either end over
    up to ``REACH`` numbers that are not ``taken``: 1, 3 and 5 in the first third of a link
    are 1-13."""
    before, behind = [houses[0][0]], [houses[-1][0]]
    for ends, way in ((before, -step), (behind, step)):
        while len(ends) <= REACH and ends[-1] + way not in taken:
            ends.append(ends[-1] + way)
    best = None
    for a, b in sorted(((a, b) for a in before for b in behind), key=lambda e: e[1] - e[0]):    # of equally good ones the shortest
        for first, last in ((a, b), (b, a)):
            off = sum(abs(t - ((n - first) / (last - first) if a < b else 0.5)) for n, t in houses)
            if best is None or off < best[0] - 1e-9:
                best = off, NumberRange(first, last, step if a < b else 1)
    return best


def runs(houses: dict, metres: float, taken=()) -> list:
    """The ``houses`` {number: how far along the link, 0 to 1} of one side of a link ``metres``
    long as NumberRanges, of every number or of every second one: those that show the houses
    nearest to their places, all together, where each run counts as ``RUN_M``. ``taken``:
    numbers that the street has here or elsewhere (``nearby``): no run goes over one that is
    not its own, as the unit takes the first group with a number."""
    taken = ENDS.union(taken)

    def split(some: list, step: int) -> tuple:
        best = [(0.0, [])]                              # of the first k houses: (metres off and RUN_M for each run, the runs)
        for k in range(1, len(some) + 1):
            options = []
            for i in range(k - 1, -1, -1):
                if i + 1 < k:
                    (low, _), (high, _) = some[i:i + 2]
                    if high - low > GAP or low < WIDE <= high or any(n in taken for n in range(low + step, high, step)):
                        break                           # houses farther back cannot be in one run with this one
                off, run = fitted(some[i:k], step, taken)
                options.append((best[i][0] + off * metres + RUN_M, best[i][1] + [run]))
            best.append(min(options, key=lambda o: o[0]))
        return best[-1]
    some = sorted(houses.items())
    odd, even = [h for h in some if h[0] & 1], [h for h in some if not h[0] & 1]
    (metres_odd, best), (metres_even, more) = split(odd, 2), split(even, 2)
    if odd and even:
        every = split(some, 1)
        if every[0] < metres_odd + metres_even:
            return every[1]
    return best + more


def link_groups(left: list, right: list) -> list:
    """[(left run or None, right run or None)] for the runs of one link."""
    return [(left[i] if i < len(left) else None, right[i] if i < len(right) else None)
            for i in range(max(len(left), len(right)))]


def covered(groups: list) -> set:
    """Numbers a decoded street record already holds (both sides)."""
    out = set()
    for g in groups:
        out.update(g.left.numbers() or ())
        out.update(g.right.numbers() or ())
    return out


def shown_along(run) -> dict:
    """{number: how far along its links the unit shows it, 0 to 1} for a run (``NumberRange``
    or a decoded side): the first number at their start and the last at their end, the others
    in proportion, a number alone in the middle."""
    if run.first is None:
        return {}
    step = run.step if run.last >= run.first else -run.step
    numbers = range(run.first, run.last + step, step)
    return {n: k / (len(numbers) - 1) if len(numbers) > 1 else 0.5 for k, n in enumerate(numbers)}


def joined(links: list) -> list:
    """The links [(chain element, start, end)] of a group as the unit runs its numbers along
    them: the first one, then whichever starts where the path ends or ends where it starts,
    in any order (the disc lists more chains from the last link to the first than the other
    way, and a fifth in another order). A link that does not join is left out."""
    path, rest = links[:1], links[1:]
    while True:
        for link in rest:
            if link[1] == path[-1][2]:
                path.append(link)
            elif link[2] == path[0][1]:
                path.insert(0, link)
            else:
                continue
            rest.remove(link)
            break
        else:
            return path


def shown_at(groups: list, road_of) -> dict:
    """{number: (where the unit shows it, the chain element of the link there)} for a decoded
    street record: by the first group that has it, ``shown_along`` the group's links as
    ``joined``. ``road_of(ref)``: the ends of the link of a chain element, None where there is
    none. A group without links shows nothing: its numbers are left out."""
    out = {}
    for g in groups:
        roads = joined([(ref, *road_of(ref)) for ref in g.chain if road_of(ref) is not None])
        sizes = [distance_m(a, b) for _, a, b in roads]
        for side in (g.left, g.right):
            for n, part in shown_along(side).items():
                if n in out:
                    continue
                left = sum(sizes) * part
                for (ref, a, b), size in zip(roads, sizes):
                    if left <= size or ref == roads[-1][0]:
                        t = min(1.0, left / size) if size else 0.0
                        out[n] = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), ref
                        break
                    left -= size
    return out


def in_front(houses: dict, metres: float, off: dict, taken=()) -> list:
    """The runs of one side of a link that go in front of the disc's groups: those that show
    a number more than ``NEARER_M`` nearer to its house than the disc does. A number that
    would be shown more than ``NEARER_M`` farther is taken out of its run. ``houses``,
    ``metres``, ``taken``: as for ``runs``. ``off``: {number: metres from its house to where
    the disc shows it}."""
    out, todo = [], [houses]
    while todo:
        some = todo.pop()
        for run in runs(some, metres, taken):
            here = {n: abs(part - some[n]) * metres for n, part in shown_along(run).items() if n in some}
            farther = {n for n, m in here.items() if m > off.get(n, math.inf) + NEARER_M}
            if farther:
                todo.append({n: some[n] for n in here.keys() - farther})
            elif any(m + NEARER_M < off.get(n, 0.0) for n, m in here.items()):
                out.append(run)
    return out


def encode_street(items: list) -> tuple:
    """``items``: [(left runs, right runs, (block, word))] -> (record bytes, sides added)."""
    body, sides = bytearray(), 0
    for left, right, ref in items:
        for lg, rg in link_groups(left, right):
            body += encode_group(lg, rg, [ref])
            sides += (lg is not None) + (rg is not None)
    return bytes(body), sides


def add_groups(section: bytes, extra: dict, sides: int, front: Optional[dict] = None) -> bytes:
    """HAUSNUMMERN section (with frame) with ``extra[name ID]`` bytes at the end of each
    street's record and ``front[name ID]`` before it; header +36 raised by ``sides``."""
    if not extra and not front:
        return section
    count, t_off, t_size, entries, p_off, p_size = unpack_from(">6I", section, 24)
    bounds = [int.from_bytes(section[t_off + 3 * i:t_off + 3 * i + 3], "big") for i in range(count)]
    records = [section[p_off + bounds[i]:p_off + bounds[i + 1]] for i in range(count - 1)]
    for nid, data in extra.items():
        records[nid] = records[nid] + data
    for nid, data in (front or {}).items():
        records[nid] = data + records[nid]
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


def add_numbers(section: bytes, placed: dict, along: dict, roads: dict, link_of: dict, piece: dict,
                near: Optional[dict] = None) -> tuple:
    """HAUSNUMMERN section (with frame) with OSM's numbers. ``placed``, ``along``: as ``place``
    gives them, an alias' numbers with those of the record it shares; ``roads``: link id ->
    its ends; ``link_of``: link id -> (block, word); ``piece``: as for ``place``; ``near``: as
    ``nearby`` gives it. Returns (section, numbers their street did not have, numbers in
    front of the disc's)."""
    have = HouseNumberDecoder.decode(section, Section("HAUSNUMMERN", 0, len(section), 5, 0))["streets"]
    link_at = {ref: lid for lid, ref in link_of.items()}

    def there(nid, street) -> set:      # the numbers of the record on this street, an alias': of the whole record
        return covered(g for g in have.get(nid, ()) if street is None or not g.chain
                       or any(piece.get((nid, link_at.get(ref)), street) == street for ref in g.chain))

    def encoded(streets: dict) -> tuple:
        records = {nid: encode_street(items) for nid, items in streets.items()}
        return {nid: data for nid, (data, _) in records.items()}, sum(sides for _, sides in records.values())
    # how far from its house (the nearest, if two have it) the disc shows a number. One that it
    # shows on another street of the record (in the next village, or an alias') stays where that
    # one has such a house: never nearer, always farther
    shown = {nid: shown_at(have.get(nid, ()), lambda ref: roads.get(link_at.get(ref))) for nid in {n for n, _ in placed}}
    off = defaultdict(dict)                             # (name ID, its street) -> {number: metres}
    houses = {(nid, piece.get((nid, lid)), n) for (nid, lid), sides in placed.items() for n in sides["L"] | sides["R"]}
    taken = {nid: covered(have.get(nid, ())) | (near or {}).get(nid, set()) for nid in shown}
    for nid, _, n in houses:
        taken[nid].add(n)
    for (nid, lid), sides in placed.items():
        street, ((ax, ay), (bx, by)) = piece.get((nid, lid)), roads[lid]
        for n in shown[nid].keys() & (sides["L"] | sides["R"]):
            (at, ref), t = shown[nid][n], along[nid, lid][n]
            other = piece.get((nid, link_at.get(ref)))
            stays = other != street and (street is None or (nid, other, n) in houses)
            metres = -math.inf if stays else distance_m(at, (ax + t * (bx - ax), ay + t * (by - ay)))
            off[nid, street][n] = min(metres, off[nid, street].get(n, math.inf))
    behind, front, added, moved = defaultdict(list), defaultdict(list), 0, 0
    for (nid, lid), sides in sorted(placed.items(), key=lambda kv: (kv[0][0], link_of[kv[0][1]])):
        street, metres, first, rest = piece.get((nid, lid)), distance_m(*roads[lid]), [], []
        known = there(nid, street)
        for numbers in (sides["L"], sides["R"]):
            some = {n: along[nid, lid][n] for n in numbers}
            first.append(in_front(some, metres, off[nid, street], taken[nid]))
            ahead = {n for run in first[-1] for n in shown_along(run)} & numbers
            lacks = numbers - known
            rest.append([run for run in runs(some, metres, taken[nid]) if not (lacks - ahead).isdisjoint(shown_along(run))])
            added += len(lacks)
            moved += len(ahead)
        for items, (left, right) in ((front, first), (behind, rest)):
            if left or right:
                items[nid].append((left, right, link_of[lid]))
    (last, sides), (ahead, more) = encoded(behind), encoded(front)
    return add_groups(section, last, sides + more, ahead), added, moved
