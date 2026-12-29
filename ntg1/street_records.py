"""Which street record of a tile a road belongs to (``osm_xac.build``).

A tile's name table (``ZE-NAMEN``) has a street once for each place it runs through: a
record is a text and a place (its parent in ``ZE-NAMEN-MMI``). V19's 21 Lithuanian tiles have
19,436 street records for 7,934 texts, up to 30 of one text in a tile, each with links,
house numbers and a place of its own. Few of a tile have the same text and the same place:
none in Lithuania, Latvia and Estonia, 1,166 pairs with roads on the whole disc, of which 999
touch and 57 are more than 300 m apart. A name on a link is a street (class 11) or, on one
link each, the centre of a place (class 10); the places (8 a town, 9 a village or district of
one, below 8 the areas above) have no links.

A road on a link of the disc keeps that link's records. ``Records.assign`` finds the record
of the other roads that have a name:

1. **Street.** Roads of one text within ``JOIN_M`` of each other are one street, as in
   destination entry (``lit_update``). 90 % of V19's records have no wider gap between
   their links; of the records that share a text with another street of the tile without
   touching it, 95 % are farther from it (Lithuania; both are clearer in the other countries).
2. **Place.** Each road of the street votes, with its length, for the place of the street of
   the disc nearest to it. A village counts only within ``VILLAGE_M`` of one of its
   streets, beyond that the town above it: in Lithuania the nearest street's village is a
   street's own in 6,397 of 7,502 cases up to 200 m, in 52 of 301 beyond (else mostly the town).
3. **Record.** The one of the street's name and place; else the one of its name whose own links
   come nearest, within ``JOIN_M``; else a new one, of that name and place.
4. **Two streets of one name in one place**, in two villages for which the disc has only the
   town: they share the record unless both have a house of the same number. The unit shows a
   number at the first group of the record that has it, for both villages. Then the second
   street gets the nearest record of its name within ``JOIN_M``, else one of its own, tied to
   the first one in the auxiliary table (``twins``; the disc ties 52 of its pairs): the unit
   takes the record of the road nearest to the street's address, and asks those tied to it
   only for a number that it lacks. (A run of the one can go over a number that only the
   other has: keeping them clear put more houses off their place than it saved.)

Test on V19 itself: a piece of a street taken out of the tile and assigned again gets its own
record, or a new one of the right place, in 83 % of 28,072 cases in Lithuania (87 % in
Latvia, 83 % in Czechia); in 13 % the record of the same street next to it, across the edge
of a place; in 0.7 % a street more than 300 m away.

Records of one text whose roads meet are pieces of one street and name each other in the
auxiliary table of ``ZE-NAMEN-MMI`` (``Records.meeting``, ``name_order.with_pieces``).

Used for the tiles of every country. Measured with the disc's software in an emulator on
Lithuania and Luxembourg.
"""
from __future__ import annotations

import collections
import functools
import math

from .latin import fold
from .lit_update import JOIN_M
from .name_order import NO_PARENT, NameRecord

STREET, VILLAGE = 11, 9                 # low byte of a name's class
VILLAGE_M = 200.0


def _metres(y: float) -> tuple:
    """Metres per native unit, west-east and south-north, at the native latitude ``y``."""
    return 111320 / 72000 * math.cos(math.radians(y * 0.000009)), 111320 * 0.000009


def _off(a, b, x, y, mx, my) -> float:
    """Metres from the point (x, y) to the link a-b."""
    ax, ay, dx, dy = (a[0] - x) * mx, (a[1] - y) * my, (b[0] - a[0]) * mx, (b[1] - a[1]) * my
    ll = dx * dx + dy * dy
    t = 0.0 if ll == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / ll))
    return math.hypot(ax + t * dx, ay + t * dy)


def metres_off(road: tuple, point: tuple) -> float:
    """Metres from ``point`` to the ``road`` (a, b), native units."""
    return _off(*road, *point, *_metres(point[1]))


def pieces(roads: dict, join: float = JOIN_M) -> list:
    """``roads`` ({road: (a, b)} in native units) of one name as streets, [[road, ...], ...]:
    the roads that touch, or have ends within ``join`` metres of each other."""
    if not roads:
        return []
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for a, b in roads.values():
        parent[find(a)] = find(b)
    if len({find(p) for p in list(parent)}) > 1:
        ys = [p[1] for p in parent]
        mx, my = min(_metres(min(ys))[0], _metres(max(ys))[0]), _metres(0)[1]
        cx, cy = int(join / mx) + 1, int(join / my) + 1
        cells = collections.defaultdict(list)
        for p in list(parent):
            cells[(p[0] // cx, p[1] // cy)].append(p)
        for (gx, gy), here in cells.items():
            for near in ((gx, gy), (gx + 1, gy), (gx - 1, gy + 1), (gx, gy + 1), (gx + 1, gy + 1)):
                for q in cells.get(near, ()):
                    for p in here:
                        if find(p) != find(q):
                            m = _metres((p[1] + q[1]) / 2)
                            if math.hypot((p[0] - q[0]) * m[0], (p[1] - q[1]) * m[1]) <= join:
                                parent[find(q)] = find(p)
    out = collections.OrderedDict()
    for road, (a, _) in roads.items():
        out.setdefault(find(a), []).append(road)
    return list(out.values())


def _pairs(at: dict) -> set:
    """{(i, j)}, i < j: the records that share a node; ``at``: {node: {records}}."""
    return {(i, j) for ids in at.values() if len(ids) > 1 for i in ids for j in ids if i < j}


class Records:
    """The street records of an old tile, and those that its new roads add.

    ``records``: ``name_order.NameRecord`` of every name with its parent; ``classes``: the class
    code of each catalog row; ``links``: [(a, b, name IDs)] of the old tile, the ends in
    native units; ``key``, ``text``: a name's key and its spelling on the disc
    (``model_osm.normalize_name``, ``street_names.disc_text``)."""

    def __init__(self, records: list, classes: list, links: list, key, text):
        from .osm_xac import _LinkGrid, _Spot

        class Grid(_LinkGrid):
            CELL = 256                  # one search for each road, in towns too: small cells
        self.records, self.key, self.text = records, key, text
        self.kind = [classes[r.row] & 255 for r in records]
        self.of_key, self.of_text = collections.defaultdict(list), collections.defaultdict(list)
        for i, r in enumerate(records):
            if self.kind[i] == STREET:
                self._add(i, key(r.text), r.text)
        at = collections.defaultdict(set)
        self.links = collections.defaultdict(list)      # street record -> its links on the disc
        self.near = []                                  # the disc's links with a street: (a, b, its first record)
        for a, b, ids in links:
            streets = [i for i in ids if self.kind[i] == STREET]
            for i in streets:
                self.links[i].append((a, b))
                at[a].add(i)
                at[b].add(i)
            if streets:
                self.near.append((a, b, streets[0]))
        self.boxes = {i: (min(p[0] for l in ls for p in l), min(p[1] for l in ls for p in l),
                          max(p[0] for l in ls for p in l), max(p[1] for l in ls for p in l)) for i, ls in self.links.items()}
        ends = {(k, e): self.near[k][e] for k in range(len(self.near)) for e in (0, 1)}
        self.grid = Grid({k: _Spot((k, 0), (k, 1)) for k in range(len(self.near))}, ends)
        self.met = _pairs(at)                   # the records whose roads meet on the disc
        self.counts = collections.Counter()     # streets by what they got: "place", "near", "new", "own", "not writable"
        self.twins = []                         # the records of one name and place, where there are several: [IDs]
        self._ids = {}

    def _add(self, i: int, key: str, text: str) -> None:
        if key:
            self.of_key[key].append(i)
        self.of_text[text].append(i)

    def is_street(self, i: int) -> bool:
        return self.kind[i] == STREET

    def meeting(self, names: dict, ends: dict, texts: list, stays=lambda i: True) -> list:
        """[(i, j)]: the street records of one text whose roads meet, by what ``names``
        ({road: [name IDs]}) and ``ends`` ({road: (node, node)}) say, and did not on the
        disc: pieces of one street, which the disc ties to each other (3,767 of 3,777 in
        Lithuania; ``name_order.with_pieces``); and the ``twins``. ``texts``: of all records,
        the new ones included; ``stays(i)``: is record ``i`` still in the tile (a half of a
        split tile leaves out the names it has no road for)."""
        at = collections.defaultdict(set)
        for road, ids in names.items():
            for i in ids:
                if i >= len(self.records) or self.is_street(i):
                    for node in ends[road]:
                        at[node].add(i)
        twins = [[i for i in ids if stays(i)] for ids in self.twins]
        return sorted({(i, j) for i, j in _pairs(at) - self.met if texts[i] == texts[j]}
                      | {(ids[0], j) for ids in twins for j in ids[1:]})

    def ids(self, name: str) -> list:
        """Every record that a street of this name can have (in all places): those of its key,
        or of its text where the key is empty."""
        if name not in self._ids:
            key = self.key(name)
            self._ids[name] = self.of_key.get(key, []) if key else self.of_text.get(self.text(name), [])
        return self._ids[name]

    def place(self, roads: list) -> tuple:
        """(the place of a street with these ``roads`` [(a, b)], the record of the disc's
        street it was taken from); (``NO_PARENT``, None) in a tile without streets."""
        votes = {}                              # place -> [metres of road, metres to its nearest street, that record]
        for a, b in roads if self.near else ():
            x, y = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            mx, my = _metres(y)
            unit = min(mx, my)                  # the grid's rings are bounded by the distance in native units
            k = self.grid.nearest(x, y, lambda k, x, y: (_off(*self.near[k][:2], x, y, mx, my) / unit) ** 2)
            i = self.near[k][2]
            off = _off(*self.near[k][:2], x, y, mx, my)
            vote = votes.setdefault(self.records[i].parent & NO_PARENT, [0.0, off, i])
            vote[0] += max(1.0, math.hypot((a[0] - b[0]) * mx, (a[1] - b[1]) * my))
            if off < vote[1]:
                vote[1:] = off, i
        if not votes:
            return NO_PARENT, None
        place = max(votes, key=lambda p: (votes[p][0], -votes[p][1], -p))
        _, off, i = votes[place]
        while off > VILLAGE_M and place != NO_PARENT and self.kind[place] == VILLAGE \
                and self.records[place].parent & NO_PARENT != NO_PARENT:
            place = self.records[place].parent & NO_PARENT
        return place, i

    def _nearest(self, candidates: list, roads: list):
        """The record among ``candidates`` whose links on the disc come nearest to ``roads``,
        within ``JOIN_M``; None without one."""
        best = None
        spots = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2) for a, b in roads] + [p for l in roads for p in l]
        mx, my = _metres(spots[0][1])
        rx, ry = JOIN_M / mx + 1, JOIN_M / my + 1
        for i in candidates:
            if i not in self.boxes:
                continue
            x0, y0, x1, y1 = self.boxes[i]
            for x, y in spots:
                if x0 - rx <= x <= x1 + rx and y0 - ry <= y <= y1 + ry:
                    off = min(_off(a, b, x, y, mx, my) for a, b in self.links[i])
                    if off <= JOIN_M and (best is None or off < best[0]):
                        best = (off, i)
        return best and best[1]

    def _parts(self, i: int, known: list) -> list:
        """The records among ``known`` of the street of record ``i``: itself, and those whose
        links on the disc come within ``JOIN_M`` of its own (a street through two places has
        a record in each)."""
        return [k for k in known if k == i or i in self.boxes and self._nearest([k], self.links[i]) is not None]

    @staticmethod
    def _lived(streets: list, houses: list) -> list:
        """The numbers of the ``houses`` [(point, number)] at each of the ``streets`` [[(a, b),
        ...], ...], each house at the one nearest to it, within ``JOIN_M``."""
        out = [set() for _ in streets]
        boxes = [(min(p[0] for l in ls for p in l), min(p[1] for l in ls for p in l),
                  max(p[0] for l in ls for p in l), max(p[1] for l in ls for p in l)) if ls else None for ls in streets]
        for (x, y), number in houses:
            mx, my = _metres(y)
            rx, ry = JOIN_M / mx + 1, JOIN_M / my + 1
            near = [(min(_off(a, b, x, y, mx, my) for a, b in streets[k]), k) for k, box in enumerate(boxes)
                    if box and box[0] - rx <= x <= box[2] + rx and box[1] - ry <= y <= box[3] + ry]
            if near and min(near)[0] <= JOIN_M:
                out[min(near)[1]].add(number)
        return out

    def assign(self, roads: dict, houses=()) -> tuple:
        """({road: [name IDs]}, [the new records]). ``roads``: {road: (a, b, the name OSM has
        for it or None, the name IDs of the disc's link under it)}; ``houses``: OSM's addresses
        [(point, the name of the street, number)], which tell two streets of one name and place
        apart. The new records follow the old ones in the numbering, by text and place."""
        from .street_names import writable
        names = {road: list(had) for road, (_, _, _, had) in roads.items()}
        spelled, wanted = {}, collections.defaultdict(list)
        for road, (a, b, name, had) in roads.items():
            if name and not any(self.is_street(i) for i in had):
                if name not in spelled:
                    spelled[name] = self.text(name)
                wanted[spelled[name]].append(road)
        spell = functools.lru_cache(None)(lambda name: self.key(name) or self.text(name))
        homes = collections.defaultdict(list)   # a street's key, or its text without one -> [(point, number)]
        for point, name, number in houses:
            homes[spell(name)].append((point, number))
        has = collections.defaultdict(set)      # a record of the disc -> the numbers on its streets
        new = collections.defaultdict(list)     # (text, place) -> [[the record its class is copied from, roads, the numbers there]]
        for text in sorted(wanted):
            name = roads[wanted[text][0]][2]
            key = self.key(name)
            known = self.of_text.get(text) or (self.of_key.get(key) if key else None) or []
            streets = pieces({road: roads[road][:2] for road in wanted[text]})
            ends = [[roads[road][:2] for road in street] for street in streets]
            some = homes[spell(name)] if len(streets) + len(known) > 1 else ()
            lived = self._lived(ends + [self.links.get(i, ()) for i in known], some)
            for i, numbers in zip(known, lived[len(streets):]):
                has[i] |= numbers
            found = []                          # (is it apart from the roads of its record, roads, numbers, place, record like it, record)
            for street, at, numbers in zip(streets, ends, lived):
                place, like = self.place(at)
                i = next((i for i in known if self.records[i].parent & NO_PARENT == place), None)
                near = self._nearest(known if i is None else [i], at)
                found.append((near is None, street, at, numbers, place, like, i if near is None else near))
            for apart, street, at, numbers, place, like, i in sorted(found, key=lambda f: f[0]):    # those at the record's roads first
                how = "place" if i is not None and self.records[i].parent & NO_PARENT == place else "near"
                spelling, twin = text, None
                if apart and i is not None and any(not has[k].isdisjoint(numbers) for k in self._parts(i, known)):
                    # that is another street; its name as the disc spells it ("DÜRRENLOHER"), but "Im Bach" is not AM BACH
                    spelling, twin = self.records[i].text if fold(self.records[i].text) == text else text, i
                    how, i = "near", self._nearest(known, at)
                if i is not None:
                    has[i] |= numbers
                    for road in street:
                        names[road].append(i)
                elif writable(text):            # not a name with nothing the disc can spell ("µ")
                    how = "new"
                    others = new[spelling, place]
                    one = next((o for o in others if o[2].isdisjoint(numbers)), None)
                    if one is None:
                        how = "own" if others or twin is not None else "new"
                        one = [like if twin is None else twin, [], set()]
                        others.append(one)
                    one[1].extend(street)
                    one[2] |= numbers
                else:
                    how = "not writable"
                self.counts[how] += 1
        added = []
        for text, place in sorted(new):
            twins = [i for i in self.of_text.get(text, ()) if i < len(self.records) and self.records[i].parent & NO_PARENT == place][:1]
            for like, street, _ in new[text, place]:
                model = self.records[like if like is not None else 0]
                i = len(self.records) + len(added)
                added.append(NameRecord(text, model.row, False, None, None, (model.parent & ~NO_PARENT) | place))
                self._add(i, self.key(roads[street[0]][2]), text)
                twins.append(i)
                for road in street:
                    names[road].append(i)
            if len(twins) > 1:
                self.twins.append(twins)
        self._ids.clear()
        return names, added
