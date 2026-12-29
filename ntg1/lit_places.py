"""Settlements that destination entry lacks, added from OpenStreetMap (docs/LIT.md, "New
places").

V19 names 1,771 places in Lithuania; OpenStreetMap has 21,000 settlements there, and a third
of the country's addresses name one that cannot be entered. ``enter`` adds them with their
streets and house numbers, in the records and lists that the original has:

* a settlement is a **locality** (type 3 with field 57 = 0) of the commune around it, with
  a position and a name page that leads to its centre (type 36). A locality without
  streets is common in the original: 17 in V19's Lithuania, 4,259 of Romania's 5,957 places;
* the country's **town list** has every name once. A name of several places leads to a list
  of its own, in which each place is told apart by its commune (a commune by the area above
  it, as ``KAUNO RAJONO SAVIVALDYBE``);
* the commune's list of **centres** (54.6) names every locality;
* the streets of a settlement are its **street set**. A street record is one place's, so a
  street through two villages has one in each; a street name of several places leads to a
  set of those places (``street_faults`` has the rules);
* the addresses of a village without street names are the house numbers of a **street named
  like the village**.

The lists are laid out by the original's own rule (``layout``). The country's records are then
cut into blocks again (``Book.pack``), over new blocks at the end of the file.

Which commune a settlement belongs to is read from the boundaries in the extract: NAVTEQ's
communes in Lithuania are the *seniūnijos* (admin level 6). Of the 799 localities with a
position 788 have the commune of the nearest other place in the same area.
"""
from __future__ import annotations

import bisect
import itertools
import math
import os
import re
from array import array
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Optional

from .latin import fold
from .lit import LitError, TokenTable
from .lit_country import _TYPE_WORDS, MOST_ITEMS, _number_runs, add_house_numbers, house_struct
from .lit_records import Block, Field, Record, Ref
from .lit_update import (_TEXT_FIELDS, _X, _Y, END, GROUP, INDEX, KEEP_M, MARGIN, MATCH_M, PAGE, PAGE_ITEMS, PLACE_M, SET,
                         STREET, TOWN, Commune, PagedList, Points, Roads, Session, _byte_fields, _coords, _in_order, _link_side,
                         _nearest_on, _numbers, _RecordGrid, _To, _write_names, communes)
from .model import distance_m, native
from .model_osm import normalize_name
from .osm_house_numbers import MAX_M
from .street_names import disc_text, writable

CENTRE = 36                     # a named point: a POI, or the centre of a place
BIG = 11                        # a letter with this many names has a page of its own
KINDS = {"city": 5, "town": 4, "village": 3, "hamlet": 2, "isolated_dwelling": 1}
# the countries whose settlements are entered: the admin levels of the areas that the disc's
# communes stand for, and of the areas above them
LEVELS = {"LT": ("6", "5"),     # seniūnija, savivaldybė
          "LV": ("7/8", "5")}   # pilsēta (town) or pagasts, novads
# not entered: there it is a farm whose name stands for a house number (Latvia has 67,000), and
# 30 of Latvia's 354,000 addresses with a number are in one
FARMS = {"LV": ("isolated_dwelling",)}
SAME_M = 2500.0                 # a place of the same name this near is the settlement (V19: up to 2,310 m, then 5,015)
FAST = ("motorway", "motorway_link", "trunk", "trunk_link")      # no place stands on these roads
ROAD_M = 2000.0                 # a place stands on the nearest road, as the original's do, if one is this near
REACH_M = {5: 25000.0, 4: 12000.0}      # an address this near a settlement of the name it gives belongs to it
VILLAGE_M = 8000.0              # ... where the settlement is no city or town
CROSS_M = 1500.0                # the record of a street that crosses a new one is this near
STREET_M = 25.0                 # a record farther from the roads of its street is put on them
BESIDE_M = (150.0, 500.0)       # a road without houses of its name is the settlement's whose houses are this near
ALONE_M = 300.0                 # houses without a road of their street are no farther than this from their record
NO_REF = Ref(-1, -1)
IDS = 600_000_000               # ids of new places (field 533); the original's end at 522 million
STEP = 32                       # native units of a block's coarsest grid (shift 5)
NEW = -1                        # the "block" of a record that has none yet: native positions, plain names


# -- the original's lists --------------------------------------------------------------------

def _by_letter(names: list, n: int, lo: int, hi: int):
    """(letter, from, to) of the names ``lo`` ... ``hi`` of a sorted list by their letter ``n``."""
    while lo < hi:
        end = lo + 1
        while end < hi and names[end][n:n + 1] == names[lo][n:n + 1]:
            end += 1
        yield names[lo][n:n + 1], lo, end
        lo = end


def layout(names: list) -> list:
    """How the original lays out a sorted list: [("index", prefix, from, to) or ("page",
    from, to)] in file order. Up to ``PAGE_ITEMS`` names are one page. More have a letter
    index and pages of the names under each letter: a letter with more than ``PAGE_ITEMS``
    names has an index of its own (its prefix is all that the names have in common), one
    with ``BIG`` or more has a page of its own, and the letters between those share pages. So
    the names under a letter are never on two pages, and no page has names of two indexes.
    Every list of Lithuania's and Latvia's places and streets in V19 comes out so, and the
    town lists of Ireland (39,947 names), Poland, Czechia, Slovenia and Romania. Not for
    lists with Ä, Ö or Ü."""
    out = []

    def index(prefix: str, lo: int, hi: int) -> None:
        out.append(("index", prefix, lo, hi))
        held = None                         # where the open page starts
        for _, a, b in _by_letter(names, len(prefix), lo, hi):
            if held is not None and (b - a >= BIG or b - held > PAGE_ITEMS):
                out.append(("page", held, a))
                held = None
            if b - a > PAGE_ITEMS:
                index(os.path.commonprefix([names[a], names[b - 1]]), a, b)
            elif b - a >= BIG:
                out.append(("page", a, b))
            elif held is None:
                held = a
        if held is not None:
            out.append(("page", held, hi))
    if len(names) <= PAGE_ITEMS:
        return [("page", 0, len(names))]
    index("", 0, len(names))
    return out


# -- what the extract says -------------------------------------------------------------------

class Area:
    """The inside of closed lines, by the number of crossings west of a point."""

    ROW = 1000                  # native units

    def __init__(self, segments: list):
        self.rows = defaultdict(list)
        xs = [p[0] for sg in segments for p in sg]
        ys = [p[1] for sg in segments for p in sg]
        self.box = (min(xs), min(ys), max(xs), max(ys))
        for (x0, y0), (x1, y1) in segments:
            if y0 != y1:
                for row in range(min(y0, y1) // self.ROW, max(y0, y1) // self.ROW + 1):
                    self.rows[row].append((x0, y0, x1, y1))

    def __contains__(self, p) -> bool:
        x, y = p
        if not (self.box[0] <= x <= self.box[2] and self.box[1] <= y <= self.box[3]):
            return False
        inside = False
        for x0, y0, x1, y1 in self.rows.get(int(y // self.ROW), ()):
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
                inside = not inside
        return inside


@dataclass(slots=True)
class Settlement:
    name: str                   # as the disc spells it
    point: tuple                # of its node, native
    rank: int                   # ``KINDS``
    people: int = 0
    zones: tuple = ()           # the areas it lies in, by ``Atlas.levels`` (None: in none)
    codes: Counter = field(default_factory=Counter)     # postcode -> its addresses
    numbers: list = field(default_factory=list)         # (point, number) of its addresses without a street


class Atlas:
    """A country's settlements and the administrative areas they lie in. ``levels``: for
    each admin level the areas [(name, ``Area``)], the finest level first."""

    CELL = 8000                 # native units: both are found by cells of the map

    def __init__(self, settlements: list, levels: list):
        self.settlements, self.levels = settlements, levels
        self.areas_at = [defaultdict(list) for _ in levels]     # cell -> the areas whose box reaches into it
        for at, level in zip(self.areas_at, levels):
            for k, (_, area) in enumerate(level):
                x0, y0, x1, y1 = (int(v // self.CELL) for v in area.box)
                for cell in ((x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)):
                    at[cell].append(k)
        self.by_name, self.at, self.within = defaultdict(list), defaultdict(list), defaultdict(list)
        for i, st in enumerate(settlements):
            st.zones = self.zones(st.point)
            self.by_name[st.name].append(i)
            self.at[self.cell(st.point)].append(i)
            for zone in enumerate(st.zones):
                self.within[zone].append(i)

    def cell(self, point) -> tuple:
        return int(point[0] // self.CELL), int(point[1] // self.CELL)

    def zones(self, point) -> tuple:
        cell = self.cell(point)
        return tuple(next((k for k in at.get(cell, ()) if point in level[k][1]), None)
                     for at, level in zip(self.areas_at, self.levels))

    def around(self, point, zones: tuple) -> list:
        """The settlements in the cells around a point's, and those in one of its ``zones``."""
        x, y = self.cell(point)
        some = {i for zone in enumerate(zones) if zone[1] is not None for i in self.within.get(zone, ())}
        some.update(i for a in (x - 1, x, x + 1) for b in (y - 1, y, y + 1) for i in self.at.get((a, b), ()))
        return sorted(some)

    def nearest(self, point, wanted):
        """The settlements that ``wanted`` says yes to, the nearest to ``point`` first."""
        x, y = self.cell(point)
        most = max((max(abs(a - x), abs(b - y)) for a, b in self.at), default=0)
        done, reach = -1.0, 1
        while done < math.inf:              # all of the cells ``reach`` around are known, so all that are nearer than its edge
            top = math.radians(min(89.0, (abs(point[1]) + (reach + 1) * self.CELL) * 0.000009))
            edge = reach * self.CELL * min(0.000009 * 111000, 111000 / 72000 * math.cos(top)) if reach < most else math.inf
            cells = self.at if reach >= most else [(a, b) for a in range(x - reach, x + reach + 1) for b in range(y - reach, y + reach + 1)]
            found = [(distance_m(self.settlements[i].point, point), i) for c in cells for i in self.at.get(c, ())
                     if wanted(self.settlements[i])]
            for d, i in sorted(found):
                if done < d <= edge:
                    yield self.settlements[i]
            done, reach = edge, reach * 2

    def settlement_of(self, name: str, point) -> Optional[int]:
        """The settlement called ``name`` (disc spelling) that an address at ``point`` means:
        the nearest, but one in the same area as the address before others. Between the city
        of Alytus and the village of that name, 4 km apart in two municipalities, 433 houses of
        the city are nearer to the village. A town reaches as far as its municipality:
        Palanga 17 km, Neringa 40."""
        near = [(distance_m(self.settlements[i].point, point), i) for i in self.by_name.get(name, ())]
        within = [(d, i) for d, i in near if d <= REACH_M.get(self.settlements[i].rank, VILLAGE_M)]
        if len(within) == 1:
            return within[0][1]
        zones = self.zones(point) if near else ()

        def level(i: int) -> int:           # the finest one that has both in one area
            return next((k for k, z in enumerate(zones) if z is not None and self.settlements[i].zones[k] == z), len(zones))
        if not within:
            within = [(d, i) for d, i in near if self.settlements[i].rank >= 4 and level(i) < len(zones)]
        return min(within, key=lambda n: (level(n[1]), n), default=(0, None))[1]


def disc_name(name: str) -> str:
    """A settlement's name as the disc spells it: capitals without accents, with only the
    space, the full stop and the hyphen of V19's place names between the letters."""
    text = "".join(c if c.isalnum() or c in ".-" else " " for c in fold(name).upper())
    return " ".join(text.split())


def _boundary(relation: tuple, ways: dict, nodes: dict) -> Optional[Area]:
    """The area of an administrative relation; None when a line is missing or open (a
    neighbour's, cut off by the extract)."""
    segments, ends = [], Counter()
    for kind, ref, _ in relation[1]:
        if kind != "way":
            continue
        if ref not in ways or any(n not in nodes for n in ways[ref][1]):
            return None
        refs = ways[ref][1]
        ends.update((refs[0], refs[-1]))
        points = [native(*nodes[n]) for n in refs]
        segments += zip(points, points[1:])
    return Area(segments) if segments and all(n % 2 == 0 for n in ends.values()) else None


def read_atlas(paths: list, code: str, iso: str, workers: int = 1) -> Atlas:
    """The settlements of the country (``place`` = ``KINDS``, with a name, inside its
    border) from its extracts. A Geofabrik extract holds a strip of the neighbours too: 509
    of the 21,434 settlements in Lithuania's are Latvian, Belarusian or Polish."""
    from .osm_pbf import read_osm
    levels = [level.split("/") for level in LEVELS[code]]
    kinds = [kind for kind in KINDS if kind not in FARMS.get(code, ())]

    def area(t: dict) -> bool:
        return t.get("boundary") == "administrative" and (any(t.get("admin_level") in level for level in levels) or (
            t.get("admin_level") == "2" and iso in (t.get("ISO3166-1"), t.get("ISO3166-1:alpha2"))))
    found, relations, ways, nodes = {}, {}, {}, {}
    for path in paths:
        got = read_osm(path, relations=area, workers=workers).relations
        lines = {ref for _, members in got.values() for kind, ref, _ in members if kind == "way"}
        osm = read_osm(path, ways=lambda t: False, way_ids=lines, workers=workers,
                       node_tags=lambda t: t.get("place") in kinds and bool(t.get("name")))
        relations.update(got)
        ways.update(osm.ways)
        nodes.update(osm.nodes)
        found.update({n: (osm.nodes[n], t) for n, t in osm.node_tags.items()})
    by_level = defaultdict(list)
    for rid in sorted(relations):
        inside = _boundary(relations[rid], ways, nodes)
        if inside is not None:
            by_level[relations[rid][0]["admin_level"]].append((disc_name(relations[rid][0].get("name", "")), inside))
    if not by_level["2"]:
        raise LitError("the extracts of %s have no closed border of the country" % code)
    settlements = []
    for n in sorted(found):
        place, t = found[n]
        point, name = native(*place), disc_name(t["name"])
        if name and any(point in inside for _, inside in by_level["2"]):
            people = re.match(r"\d+", t.get("population", ""))
            settlements.append(Settlement(name, point, KINDS[t["place"]], int(people.group()) if people else 0))
    return Atlas(settlements, [[named for level in some for named in by_level[level]] for some in levels])


class Homes:
    """The addresses of the country with the settlement each is in. ``points``: those with a
    street, as ``lit_update.entry_points`` has them, with the address's place in ``number``
    and ``home`` for its number; ``home``: its settlement, or -1 where ``unknown`` has the name
    that it gives. An address without a street is among its settlement's ``numbers``, or in
    ``lone``: [(point, that name, numbers)].

    OpenStreetMap's Lithuanian addresses name their settlement in ``addr:city`` (1,085,118 of
    1,085,313), and in ``addr:place`` where it has no street names. In Latvia a place that is
    no settlement (``addr:place``, a garden colony of the village in ``addr:city``) is a street
    of it. A house whose address names none belongs to the settlement around it (``unknown``
    without a name). The numbers with letters come last: 12A counts as 12, but a house 12 of
    the street goes before it."""

    def __init__(self, atlas: Atlas, raw=()):
        from .osm_house_numbers import house_numbers
        self.points, self.number, self.home = Points(), array("i"), array("i")
        self.unknown, self.lone = {}, []
        names = {}                      # as an address has it -> as the disc spells it

        def settlement(told: str, point) -> tuple:
            if told not in names:
                names[told] = disc_name(told)
            return names[told], atlas.settlement_of(names[told], point)
        lettered = []

        def in_turn():
            for (lon, lat), tags in raw:
                if any(tags.get("addr:" + key) for key in ("street", "place", "city")):
                    if re.search(r"[^\d;,\s]", tags.get("addr:streetnumber") or tags.get("addr:housenumber", "")):
                        lettered.append((native(lon, lat), tags))
                    else:
                        yield native(lon, lat), tags
            yield from lettered
        for point, tags in in_turn():
            street, place, town = (tags.get("addr:" + key) for key in ("street", "place", "city"))
            numbers = [n for n in house_numbers(tags) if n < 1 << 20]
            if not street and place and town and place != town and settlement(place, point)[1] is None:
                street, place = place, None
            name, i = settlement((town or place or "") if street else place or town, point)
            if i is not None and tags.get("addr:postcode") and numbers:
                atlas.settlements[i].codes[tags["addr:postcode"].strip()] += 1
            if street:
                for n in numbers:
                    if i is None:
                        self.unknown[len(self.home)] = name
                    self.points.add(point, street, len(self.number))
                    self.number.append(n)
                    self.home.append(-1 if i is None else i)
            elif i is None and numbers:
                self.lone.append((point, name, numbers))
            elif numbers:
                atlas.settlements[i].numbers += [(point, n) for n in numbers]


def read(paths: list, code: str, iso: str, raw, workers: int = 1) -> tuple:
    """(``Atlas``, ``Homes``) of a country: its settlements from the extracts ``paths`` and
    its addresses ``raw`` (((lon, lat), tags) of each, ``osm_house_numbers._raw_addresses``)."""
    from .latin import style_for
    with style_for(code):
        atlas = read_atlas(paths, code, iso, workers)
        return atlas, Homes(atlas, raw)


class _Houses:
    """Whose houses stand beside a road: the country's addresses by place, in arrays."""

    CELL = 256                  # native units

    def __init__(self, homes: Homes, settlements: list):
        self.xs, self.ys, self.home = homes.points.xs[:], homes.points.ys[:], homes.home[:]
        for i, st in enumerate(settlements):
            for (x, y), _ in st.numbers:
                self.xs.append(x)
                self.ys.append(y)
                self.home.append(i)
        cells = array("q", (x // self.CELL * _X + y // self.CELL + _Y for x, y in zip(self.xs, self.ys)))
        self.cells, self.which = _in_order(cells, range(len(cells)), 32)

    def beside(self, segments: list, metres: float) -> Counter:
        """{settlement: its houses within ``metres`` of the segments}"""
        cell, near, out = self.CELL, defaultdict(set), Counter()
        for a, b in segments:                   # cell -> the segments that can be so near to a house in it
            dy = int(metres / (0.000009 * 111320)) + 1
            dx = int(metres / (111320 / 72000 * math.cos(math.radians(max(abs(a[1]), abs(b[1])) * 0.000009)))) + 1
            for gx in range((min(a[0], b[0]) - dx) // cell, (max(a[0], b[0]) + dx) // cell + 1):
                for gy in range((min(a[1], b[1]) - dy) // cell, (max(a[1], b[1]) + dy) // cell + 1):
                    near[gx * _X + gy + _Y].add((a, b))
        for at, some in near.items():
            lo = bisect.bisect_left(self.cells, at)
            for k in self.which[lo:bisect.bisect_right(self.cells, at, lo)]:
                if self.home[k] >= 0 and _nearest_on(some, (self.xs[k], self.ys[k]))[0] <= metres:
                    out[self.home[k]] += 1
        return out


# -- the country's records while they change ----------------------------------------------------

class Book:
    """The records of a country as one run, open for new ones. A record that is new or
    ``lift``-ed has no block: its positions are native and its names plain until
    ``pack`` cuts the run into blocks."""

    def __init__(self, lit, first: int, last: int):
        s = self.s = Session(lit, first, last)
        self.run = [r for b in s.blocks.values() for r in b.records if r.type != END]
        self.at = {id(r): k for k, r in enumerate(self.run)}
        self.size, self.home = {}, {}           # id(record) -> its bytes as decoded, its (block, entry)
        for bi, b in s.blocks.items():
            for r, n in zip(b.records, b.records[1:]):
                self.size[id(r)] = n.offset - r.offset
                self.home[id(r)] = (bi, r.entry)
        self.before, self.after, self.gone = defaultdict(list), defaultdict(list), set()
        self.end = {}                           # id(the last of replaced records) -> the last in their place
        s.blocks[NEW] = Block(NEW, 0, 0, 24, 0, 0, TokenTable({}, 0), [])   # reads what has no block yet

    def make(self, rtype: int, fields: list, items: list = (), names: Optional[list] = None) -> Record:
        r = Record(rtype, [Field(*f) for f in fields], [[Field(*f) for f in it] for it in items])
        self.s.where[id(r)] = NEW
        self.s.changed[id(r)] = r
        if names is not None:
            self.s.raws[id(r)] = names
        return r

    def lift(self, r) -> Record:
        s, b = self.s, self.s.where[id(r)]
        if b != NEW:
            block = s.blocks[b]
            for f in _coords(r):
                f.value = s.exact.get(id(f)) or block.native(f.value)
            if r.type == PAGE:
                s.raws[id(r)] = [block.tokens.expand(raw) for raw in s.page_raws(r)]
            s.where[id(r)] = NEW
        s.changed[id(r)] = r
        return r

    def native(self, r, value) -> tuple:
        return self.s.native(r, value)

    def set(self, r, fid: int, sub: int, value) -> None:
        for f in r.fields:
            if f.id == fid and f.sub == sub:
                f.value = value
                return
        raise LitError("a type-%d record has no field %d.%d" % (r.type, fid, sub))

    def put(self, r, fid: int, sub: int, value, order: tuple) -> None:
        """``set``, or the field added at its place in ``order`` (the schema's)."""
        if r.get(fid, sub) is not None:
            return self.set(r, fid, sub, value)
        rank = {key: k for k, key in enumerate(order)}
        at = next((k for k, f in enumerate(r.fields) if rank[(f.id, f.sub)] > rank[(fid, sub)]), len(r.fields))
        r.fields.insert(at, Field(fid, sub, value))

    def widen(self, r, points: list) -> None:
        """The box of a place (fields 62 and 61) holds ``points``."""
        low, high = self.native(r, r.get(62)), self.native(r, r.get(61))
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        new = ((min(xs + [low[0]]), min(ys + [low[1]])), (max(xs + [high[0]]), max(ys + [high[1]])))
        if new != (low, high):
            self.lift(r)
            self.set(r, 62, 0, new[0])
            self.set(r, 61, 0, new[1])

    def replace(self, old: list, new: list) -> None:
        """``new`` in place of the records ``old`` of the run, where the first of them was;
        a record may be in both."""
        old = sorted(old, key=lambda r: self.at[id(r)])
        self.gone.update(id(r) for r in old)
        self.before[id(old[0])] += new
        self.end[id(old[-1])] = new[-1]

    def follow(self, r, records: list) -> None:
        """``records`` after the record ``r`` of the run; after what is in its place, where it
        was the last of records that were replaced."""
        self.after[id(self.end.get(id(r), r))] += records

    def stands_for(self, old, new) -> None:
        """Whatever pointed at the record ``old`` points at ``new``."""
        b, e = self.home[id(old)]
        self.s.old._records[b][e] = new

    def merge(self, page, k: int, item) -> None:
        """Whatever pointed at the ``k``-th item of the list record ``page``, as it was decoded,
        points at ``item``, whose record is ``Session.holder``'s."""
        b, e = self.home[id(page)]
        self.s.old._items[b][e + 1 + k] = item

    # -- lists --
    def loose(self, r) -> Record:
        """A record without positions, about to be written anew, has no block any more."""
        self.s.where[id(r)] = NEW
        self.s.changed[id(r)] = r
        return r

    def relist(self, kind: int, owner, entries: list, old: Optional[PagedList] = None) -> list:
        """The records of a list laid out by the original's rule (``layout``), in file order.
        ``entries``: [(text, item, member)] in the list's order; ``old``: the list as it
        was, whose records are used again. ``kind``: ``PAGE``, or ``SET`` for a list whose
        names are those of another list (``member``: the reference to the name).
        ``owner``: whose list it is (field 102)."""
        s, texts, items = self.s, [e[0] for e in entries], [e[1] for e in entries]
        if not all(map(str.isascii, texts)):
            raise LitError("the layout of a list with accented letters is not known here")
        still = {id(it) for it in items}
        firsts = [(p, next(it for it in p.items if id(it) in still)) for p in old.pages] if old else []
        pages = {id(it): p for p, it in firsts}
        indexes = {old._prefix(ix): ix for ix in old.indexes} if old else {}
        records, top, index_of = [], None, {}
        for kind_of, *part in layout(texts):
            if kind_of == "index":
                prefix, lo, hi = part
                ix = self.loose(indexes.pop(prefix, None) or self.make(INDEX, []))
                ix.fields = [Field(56, 0, 0 if top else 1), Field(102, 0, _To(top) if top else owner),
                             Field(101, 0, hi - lo)] + ([Field(81, 0, prefix.encode("latin-1"))] if prefix else []) \
                    + [Field(45, 0, _To(None, items[lo]))]
                top = top or ix
                index_of[prefix] = ix, lo, hi
                records.append(ix)
                continue
            lo, hi = part
            page = next((pages.pop(id(it)) for it in items[lo:hi] if id(it) in pages), None) or self.make(kind, [])
            self.loose(page)
            page.fields = [Field(56, 0, 0 if top else 1), Field(102, 0, _To(top) if top else owner)]
            if kind == SET:
                page.fields += [Field(86, 0, e[2]) for e in entries[lo:hi]]
            page.items = items[lo:hi]
            if kind == PAGE:
                page.controls = [0xD0 if top else 0xD1]     # bit 0 is field 56; the rest is computed
                s.raws[id(page)] = [t.encode("latin-1") for t in texts[lo:hi]]
            for it in page.items:
                s.holder[id(it)] = page
            records.append(page)
        for page, item in firsts:               # an old page that no new one took over
            if id(item) in pages:
                self.stands_for(page, s.holder[id(item)])
        if indexes:
            raise LitError("a letter index of a list has no names any more")
        if top and old is not None and not old.indexes:
            s.heads[id(old.head)] = top         # a postcode can lead to a commune's list too
        self._letters(texts, items, index_of)
        return records

    def _letters(self, texts: list, items: list, index_of: dict) -> None:
        """The items of a list's letter indexes: a letter leads to its own index, to the
        page that its first name starts, or to that name; the empty letter, of a name that
        is the prefix itself, to the name."""
        for prefix, (ix, lo, hi) in index_of.items():
            was, out = {ix.get(83, item=k): it for k, it in enumerate(ix.items)}, []
            for c, a, b in _by_letter(texts, len(prefix), lo, hi):
                page = self.s.holder[id(items[a])]
                if b - a > PAGE_ITEMS:
                    target = _To(index_of[os.path.commonprefix([texts[a], texts[b - 1]])][0])
                else:
                    target = _To(page) if c and page.items[0] is items[a] else _To(None, items[a])
                letter = ord(c) if c else b""
                item = was.pop(letter, None) or [Field(83, 0, letter), Field(60, 0, None)]
                item[1].value = target
                out.append(item)
            if was:
                raise LitError("a letter left its index")
            ix.items = out

    def laid_out(self, lst: PagedList) -> bool:
        """Whether a list as it is follows ``layout``."""
        plan, at = [], 0
        for r in self.list_records(lst):
            if r.type == INDEX:
                plan.append(("index", lst._prefix(r), at, at + r.get(101)))
            else:
                plan.append(("page", at, at + len(r.items)))
                at += len(r.items)
        return plan == layout([e[0] for e in lst.entries()])

    def list_records(self, lst: PagedList) -> list:
        """The records of a list as it is, in file order."""
        return sorted(lst.indexes + lst.pages, key=lambda r: self.at[id(r)])

    # -- blocks --
    def order(self) -> list:
        """The run with what was added and without what went."""
        out = []

        def add(r) -> None:
            stack = [r]
            while stack:                    # what follows a new record follows it wherever it is put
                x = stack.pop()
                out.append(x)
                stack.extend(reversed(self.after.pop(id(x), ())))
        for r in self.run:
            for x in self.before.pop(id(r), ()):
                add(x)
            if id(r) not in self.gone:
                add(r)
            else:
                for x in self.after.pop(id(r), ()):
                    add(x)
        if self.before or self.after:
            raise LitError("new records without a place in the run")
        return out

    def estimate(self, r) -> int:
        """The bytes of a record, about: a new one's from its parts, as they came out in
        Lithuania (a name takes 5 bytes and a sixth of its own letters, the others are in
        tokens): all together 3 % more than they are."""
        if self.s.where[id(r)] != NEW:
            return self.size[id(r)]
        n = len(r.items)
        if r.type == PAGE:
            size, prev = 6 + 5 * n, b""
            for raw in self.s.page_raws(r):
                k = 0
                while k < min(len(prev), len(raw), 7) and prev[k] == raw[k]:
                    k += 1
                size, prev = size + 0.18 * (len(raw) - k), raw
            return round(size)
        if r.type == STREET:
            numbers = r.get(52, 10)
            return round(6 + 1.4 * n + (1.4 * len(numbers.items) if numbers is not None else 0))
        return {TOWN: 38 + 3 * n, CENTRE: 10, INDEX: 11 + 2 * n, SET: round(9 + 2.5 * n), GROUP: 4 + n if n else 2}.get(
            r.type, self.size.get(id(r), 40))

    def pack(self, run: list) -> int:
        """Cut the run (``order``) into the country's blocks, each filled up to three
        kilobytes below the largest block of the file (a token table takes up to one; what
        comes out larger than that is handed on by ``Session.finish``): Lithuania takes 126
        blocks so and Latvia 41. The 174 directories of V19's file have room for 143 more,
        then another one follows (docs/LIT.md). A block takes the grid (the step stays, the
        origin and the width follow the positions) and the tokens of the old block that most
        of it comes from. Returns the blocks used."""
        s, cap = self.s, self.s.limit - 2 * MARGIN - 1000
        parts, part, size = [], [], 0
        for r in run:
            n = self.estimate(r)
            if part and size + n > cap:
                parts.append(part)
                part, size = [], 0
            part.append(r)
            size += n
        parts.append(part)
        if len(parts) > s.last - s.first + 1:
            raise LitError("the country needs %d blocks and has %d" % (len(parts), s.last - s.first + 1))
        old, base = s.blocks, s.first
        del old[NEW]
        s.blocks, fresh = {}, {}
        s._match.clear()
        for k, bi in enumerate(old):
            part = parts[k] if k < len(parts) else []
            weight = Counter()
            for r in part:
                if s.where[id(r)] != NEW:
                    weight[s.where[id(r)]] += self.size[id(r)]
            base = weight.most_common(1)[0][0] if weight else base
            fresh[bi] = self._fill(bi, part, old, base)
            fresh[bi].records.append(old[bi].records[-1])
        s.blocks = fresh
        for bi, b in fresh.items():
            for r in b.records:
                s.where[id(r)] = bi
        return len(parts)

    def _fill(self, bi: int, part: list, old: dict, base: int) -> Block:
        """The block ``bi`` with the records ``part``, on the grid and in the tokens of ``base``."""
        s, like = self.s, old[base]
        b = Block(bi, 0, like.shift, like.coord_bits, like.x0, like.y0, TokenTable(dict(like.tokens.codes), 0), [])
        s.blocks = {bi: b}
        s._match.pop(bi, None)
        mine = [r for r in part if s.where[id(r)] == base]
        rest = [r for r in part if s.where[id(r)] != base]
        # positions: the block's own keep their values, but for whole steps of the origin
        moving = [(f, f.value if s.where[id(r)] == NEW else s.exact.get(id(f)) or old[s.where[id(r)]].native(f.value))
                  for r in rest for f in _coords(r)]
        own = [f for r in mine for f in _coords(r)]
        if moving:
            step = 1 << b.shift
            kx = max(0, -((min(p[0] for _, p in moving) - b.x0) // step))
            ky = max(0, -((min(p[1] for _, p in moving) - b.y0) // step))
            b.x0, b.y0 = b.x0 - kx * step, b.y0 - ky * step
            for f in own:
                f.value = (f.value[0] + kx, f.value[1] + ky)
            for f, p in moving:
                x, y = (p[0] - b.x0) / step, (p[1] - b.y0) / step
                if f.id == 62:                  # a box keeps what it holds
                    f.value = (math.floor(x), math.floor(y))
                elif f.id == 61:
                    f.value = (math.ceil(x), math.ceil(y))
                else:
                    f.value = (round(x), round(y))
                s.exact[id(f)] = p
        top = max((v for f in own + [f for f, _ in moving] for v in f.value), default=0)
        b.coord_bits = next((bits for bits in (8, 12, 16, 24) if top < 1 << bits), None)
        if b.coord_bits is None:
            raise LitError("block %d: positions too far apart" % bi)
        # names: in the block's tokens; a character that is a token code is freed first
        plain, need = {}, set()
        for r in rest:
            src = s.where[id(r)]
            if r.type == PAGE:
                raws = s.page_raws(r)
                plain[id(r)] = raws if src == NEW else [old[src].tokens.expand(raw) for raw in raws]
                need.update(c for text in plain[id(r)] for c in text)
            else:
                for f in _byte_fields(r):
                    if f.id in _TEXT_FIELDS:
                        raise LitError("a text of a type-%d record cannot change its block" % r.type)
                    need.update(f.value)
        b.records = mine
        for c in sorted(need):
            if c in b.tokens.codes:
                s._free(bi, c, need)
        for r in rest:
            if r.type == PAGE:
                raws = s.raws[id(r)] = [s._tokenize(bi, text) for text in plain[id(r)]]
                _write_names(r, raws)
        b.records = part[:]
        return b


# -- the update --------------------------------------------------------------------------------

# the fields of a place (type 3) in the schema's order
TOWN_FIELDS = tuple((f, s) for f, s in (
    (57, 0), (513, 0), (102, 0), (54, 7), (43, 7), (42, 7), (34, 0), (62, 0), (61, 0), (533, 0), (54, 6), (54, 3),
    (54, 16), (520, 0), (521, 0), (522, 0)))
MOST_RECORDS = 40               # of a street in one place: V19 has up to 42


def _middle(points: list) -> tuple:
    """Of some points the one nearest to the middle of all."""
    x, y = (sum(p[k] for p in points) / len(points) for k in (0, 1))
    return min(points, key=lambda p: (distance_m(p, (x, y)), p))


def _groups(houses: list, cell: int = 1500) -> list:
    """Houses [(point, ...)] in groups that stand apart: those in cells that touch are one."""
    at, out = defaultdict(list), []
    for h in houses:
        at[(h[0][0] // cell, h[0][1] // cell)].append(h)
    while at:
        todo, group = [min(at)], []
        while todo:
            x, y = todo.pop()
            group += at.pop((x, y), ())
            todo += [(gx, gy) for gx in (x - 1, x, x + 1) for gy in (y - 1, y, y + 1) if (gx, gy) in at]
        out.append(group)
    return out


def _squares(houses: list, cell: int = 400) -> list:
    """Houses [(point, ...)] by squares of the map, no more than ``MOST_RECORDS``."""
    at = defaultdict(list)
    for h in houses:
        at[(h[0][0] // cell, h[0][1] // cell)].append(h)
    return [at[square] for square in sorted(at)] if len(at) <= MOST_RECORDS else _squares(houses, 2 * cell)


def _items(sides: dict) -> int:
    """The items of a street record (``lit_country.add_house_numbers``) for {number: side}."""
    of = defaultdict(list)
    for n, side in sides.items():
        of[side].append(n)
    return sum(1 if a == b else 2 for some in of.values() for a, b in _number_runs(some))


class _Town:
    """A place of the disc: ``name`` of the town list that its record names (field 102),
    ``texts`` all its names there, ``commune`` the commune's ``_Town`` (its own for a
    commune), ``locals`` a commune's localities in order, ``spot`` where it is (native, None:
    the original does not say), ``node`` the settlement it is, ``new`` its records but the
    first, for a place that is added."""
    __slots__ = ("record", "name", "texts", "commune", "locals", "spot", "zones", "node", "new", "centres", "streets")

    def __init__(self, record, name: str):
        self.record, self.name, self.texts = record, name, [name]
        self.commune, self.locals, self.spot, self.zones, self.node, self.new = self, [], None, (), None, None
        self.centres, self.streets = {}, None


class _Name:
    """A name of the town list: its item, its places [[``_Town``, text in the list of the
    name's places or None, item there]], and that list as it was (None: one place)."""
    __slots__ = ("item", "places", "list")

    def __init__(self, item, places: list, lst):
        self.item, self.places, self.list = item, places, lst


class _Known:
    """The street records of a country, (commune, name, record, position), by what their
    names are compared by and by cells of the map: a common name has thousands of records
    and as many streets."""

    CELL = 4096                 # native units

    def __init__(self):
        self.cells = defaultdict(list)

    def _cell(self, key: tuple, position: tuple) -> tuple:
        return key, int(position[0] // self.CELL), int(position[1] // self.CELL)

    def add(self, key: tuple, commune, name: str, record, position: tuple) -> None:
        self.cells[self._cell(key, position)].append((commune, name, record, position))

    def move(self, key: tuple, record, old: tuple, new: tuple) -> None:
        """The rows of a record under ``key`` have the position ``new`` in place of ``old``."""
        rows = self.cells[self._cell(key, old)]
        mine = [row for row in rows if row[2] is record]
        rows[:] = [row for row in rows if row[2] is not record]
        for commune, name, _, _ in mine:
            self.add(key, commune, name, record, new)

    def near(self, key: tuple, points: list, metres: float) -> list:
        """The rows of ``key`` within ``metres`` of the box of the ``points``, and some more."""
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        top = math.radians(min(89.0, max(map(abs, ys)) * 0.000009 + 0.1))
        dx, dy = metres / (111000 / 72000 * math.cos(top)), metres / (0.000009 * 111000)
        (_, x0, y0), (_, x1, y1) = self._cell(key, (min(xs) - dx, min(ys) - dy)), self._cell(key, (max(xs) + dx, max(ys) + dy))
        return [row for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for row in self.cells.get((key, x, y), ())]


class _NoStreets(Commune):
    """The streets of a commune that has no list of them on the disc (10 of the 571 of V19's
    Latvia): its first street makes one."""

    def __init__(self, session: Session, record, localities: list):
        self.s, self.record, self.streets, self.usable = session, record, None, True
        self.names, self.localities, self.sets_of = [], [(r, None) for r in localities], defaultdict(list)


class Stage:
    """The settlements of ``atlas`` entered in the country of the blocks ``first`` ...
    ``last`` of ``lit``. ``roads``: the built roads (``lit_update.Roads``), ``ordinary``: those
    that a place may stand on; ``count``: a ``Counter`` that gets the counts."""

    def __init__(self, lit, first: int, last: int, atlas: Atlas, roads: Roads, ordinary: Roads, count: Counter):
        self.book, self.atlas, self.count = Book(lit, first, last), atlas, count
        s = self.s = self.book.s
        self.roads, self.grid, self.ordinary = roads, roads.grid(), ordinary.grid()
        self.country = s.blocks[first].records[0]
        if self.country.type != 2:
            raise LitError("block %d does not start with a country" % first)
        self.next_id = IDS + 1_000_000 * self.country.get(513, default=0)
        found = communes(s)
        self.town_list = PagedList(s, self.country.get(54, 4), self.country)
        if not self.town_list.simple():
            raise LitError("the country's town list has names of a form this module does not write")
        self.names, self.towns = {}, {}         # text -> _Name; id(record) -> _Town
        for text, _, item in self.town_list.entries():
            record, _ = s.hit(item[-1].value)
            if record.type == TOWN:
                self.names[text] = _Name(item, [[self._town(record, text), None, item]], None)
            else:
                lst, places = PagedList(s, item[-1].value), []
                for sub, page, it in lst.entries():
                    s.holder[id(it)] = page
                    places.append([self._town(s.hit(it[-1].value)[0], text), sub, it])
                self.names[text] = _Name(item, places, lst)
        for r in self.book.run:                 # its own name is the one its record names
            if r.type == TOWN:
                t = self.towns[id(r)]
                own = s.hit(r.get(102))
                t.name = next((x for x in t.texts for _, _, it in self.names[x].places if it is own[1]), t.name)
        for r in self.book.run:
            if r.type != TOWN or r.get(57) != 1:
                continue
            c, ref, seen = self.towns[id(r)], r.get(521), set()
            while ref and ref not in seen:
                seen.add(ref)
                t = self.towns[id(s.hit(ref)[0])]
                t.commune = c
                c.locals.append(t)
                ref = t.record.get(520)
        for c in found:
            self.towns[id(c.record)].streets = c
        self.faults = len(street_faults(s, found, {rid: t.texts for rid, t in self.towns.items()}))    # the original's own
        self.communes = [t for t in self.towns.values() if t.record.get(57) == 1]
        for t in self.communes:
            if t.record.get(54, 7) is None:
                t.streets = _NoStreets(s, t.record, [x.record for x in t.locals])
        for t in self.towns.values():
            t.centres = self._centres_of(t)
            t.spot = next((t.centres[x] for x in t.texts if x in t.centres), None)
            if t.spot is None and t is not t.commune and t.record.get(34) is not None:
                t.spot = self.book.native(t.record, t.record.get(34))
            t.zones = atlas.zones(self._place(t))
        for t in self.communes:                 # the middle of a box can lie in another area: SAMYLAI's in Kaunas
            if t.spot is None:
                streets = [r for *_, records in (t.streets.names if t.streets else ()) for r in records]
                of = Counter(x.zones for x in t.locals if x.spot is not None) \
                    or Counter(atlas.zones(self.book.native(r, r.get(34))) for r in streets)
                t.zones = of.most_common(1)[0][0] if of else t.zones
        # where each commune's data ends: the record after it stays the next one
        self.beyond = {}
        for t in self.communes:
            k = self.book.at[id(s.hit(t.record.get(522))[0])] + 1
            while k < len(self.book.run) and self.book.run[k].type in (STREET, GROUP):
                k += 1
            self.beyond[id(t)] = self.book.run[k] if k < len(self.book.run) else None
        # where each place's street lists are, before anything points elsewhere; the last
        # record of those that are written again
        self.part, self.tail = {id(t): self._part(t) for t in self.towns.values()}, {}
        count["places_before"] = len(self.towns)

    # -- reading --
    def _town(self, record, text: str) -> _Town:
        t = self.towns.get(id(record))
        if t is None:
            t = self.towns[id(record)] = _Town(record, text)
        elif text not in t.texts:
            t.texts.append(text)
        return t

    def _centres_of(self, t: _Town) -> dict:
        """{name: native position} of a place's list of centres (54.6)."""
        ref, out = t.record.get(54, 6), {}
        if ref:
            for text, _, item in PagedList(self.s, ref).entries():
                r, _ = self.s.hit(item[-1].value)
                if r.type == CENTRE:
                    out[text] = self.book.native(r, r.get(34))
        return out

    def _box(self, t: _Town) -> tuple:
        return self.book.native(t.record, t.record.get(62)), self.book.native(t.record, t.record.get(61))

    def _place(self, t: _Town) -> tuple:
        """Where a place is: the middle of its box where the original does not say."""
        (x0, y0), (x1, y1) = self._box(t)
        return t.spot or ((x0 + x1) // 2, (y0 + y1) // 2)

    def _apart(self, t: _Town, point) -> float:
        """Metres from a settlement's node to a place of the disc: to its centre, or to its
        box where it has none."""
        if t.spot is not None:
            return distance_m(t.spot, point)
        (x0, y0), (x1, y1) = self._box(t)
        return distance_m((min(max(point[0], x0), x1), min(max(point[1], y0), y1)), point)

    def _id(self) -> int:
        self.next_id += 1
        return self.next_id

    def on_road(self, point) -> tuple:
        """The nearest point of a road, as the original's places stand on one (99 % of its
        2,497 centres in Lithuania within 20 m); the point itself where there is none near."""
        for metres in (100.0, 400.0, ROAD_M):
            some = self.ordinary.around(point, metres)
            if some:
                off, spot = _nearest_on(some, point)
                if off <= metres:
                    return spot
        return point

    # -- which settlements the disc has --
    def match(self) -> None:
        """Give each settlement the place of the disc that it is: of the same name, within
        ``SAME_M`` and not in another municipality (PASILAICIAI is a part of Vilnius, and a
        village 1.9 km from its middle has the name); the nearest pairs first, but before
        them the towns that are communes: PANDELYS is the town 648 m from the disc's centre
        and not the village of that name 423 m from it."""
        pairs = []
        for i, st in enumerate(self.atlas.settlements):
            name = self.names.get(st.name)
            for k, (t, _, _) in enumerate(name.places if name else ()):
                d = self._apart(t, st.point)
                above = [zones[-1] if zones else None for zones in (st.zones, t.zones)]
                if d <= SAME_M and (None in above or above[0] == above[1]):
                    pairs.append((t is not t.commune or st.rank < KINDS["town"], round(d), -st.rank, -st.people, i, k, t))
        taken = set()
        for *_, i, _, t in sorted(pairs, key=lambda p: p[:6]):
            if t.node is None and i not in taken:
                t.node = i
                taken.add(i)
        for *_, i, _, t in sorted(self._farther(taken), key=lambda p: p[:4]):
            if t.node is None and i not in taken:
                t.node = i
                taken.add(i)
                self._move_centre(t, self.on_road(self.atlas.settlements[i].point))
        self.count["settlements"] = len(self.atlas.settlements)
        self.count["on_the_disc"] = len(taken)
        self.missing = [i for i in range(len(self.atlas.settlements)) if i not in taken]

    def _farther(self, taken: set):
        """(-rank, metres, settlement, place in the list of its name, place) of the communes
        still without a settlement, for those of their name in the same area: the finest one
        that both have for a town, the commune's own for a village. The disc has the middle
        of the place elsewhere (Jurmala 4,185 m off, Lithuania's Bezdonys 6,223, the village
        of Pakrazantis 7,172). Entered a second time, it would be a locality of itself, with
        its streets and addresses (Jurmala's 716 streets), and its name would ask."""
        for i, st in enumerate(self.atlas.settlements):
            name, town = self.names.get(st.name) if i not in taken else None, st.rank >= KINDS["town"]
            for k, (t, _, _) in enumerate(name.places if name else ()):
                if t is t.commune and t.node is None and next(
                        (a == b and (town or not level) for level, (a, b) in enumerate(zip(st.zones, t.zones))
                         if a is not None and b is not None), False):
                    d = self._apart(t, st.point)
                    if d <= REACH_M.get(st.rank, REACH_M[KINDS["town"]]):
                        yield -st.rank, d, i, k, t

    def _move_centre(self, t: _Town, spot: tuple) -> None:
        """The centre of a commune's town at ``spot``: that is where a route to the town without a
        street ends."""
        b, ref = self.book, t.record.get(54, 6)
        for text, _, item in PagedList(self.s, ref).entries() if ref else ():
            r, _ = self.s.hit(item[-1].value)
            if r.type == CENTRE and text in t.texts:
                b.lift(r)
                b.set(r, 34, 0, spot)
                t.centres[text] = spot
        if t.record.get(34) is not None:
            b.lift(t.record)
            b.set(t.record, 34, 0, spot)
        b.widen(t.record, [spot])
        t.spot = spot
        self.count["centres_of_towns_moved"] += 1

    # -- the commune of a new place --
    def choose_communes(self) -> dict:
        """{settlement: the ``_Town`` of its commune}: the commune of the nearest place of the
        disc in the same area of the finest level, else in the next one, else of all."""
        by_zone = defaultdict(list)
        for t in self.towns.values():
            for key in [None] + [zone for zone in enumerate(t.zones) if zone[1] is not None]:
                by_zone[key].append((self._place(t), t.commune))
        out = {}
        for i in self.missing:
            st = self.atlas.settlements[i]
            for level, key in enumerate([*enumerate(st.zones), None]):
                near = by_zone.get(key) if key is None or key[1] is not None else None
                if near:
                    out[i] = min(near, key=lambda n: distance_m(n[0], st.point))[1]
                    self.count["commune_by_level_%d" % level] += 1
                    break
        return out

    # -- records --
    def _centre(self, owner, name: str, spot: tuple, ident: int) -> list:
        """A place's own list of centres with the one name: [name page, centre]."""
        b, item = self.book, self._item(None)
        page = b.make(PAGE, [(56, 0, 1), (102, 0, _To(owner))], names=[name.encode("latin-1")])
        page.controls, page.items = [0xD1], [item]
        self.s.holder[id(item)] = page
        centre = b.make(CENTRE, [(102, 0, _To(page, item)), (34, 0, spot), (533, 0, ident)])
        item[-1].value = _To(centre)
        return [page, centre]

    def add(self) -> None:
        """The places the disc lacks, and a centre for those it has without one."""
        b = self.book
        self.new_centres = defaultdict(list)            # id(commune) -> [(name, spot, id of the centre, settlement)]
        self.own_centre = {}                            # id(town) -> its new list of centres, for one that had none
        for i, commune in sorted(self.choose_communes().items()):
            st = self.atlas.settlements[i]
            spot, ident = self.on_road(st.point), self._id()
            r = b.make(TOWN, [(57, 0, 0), (102, 0, None), (34, 0, spot), (62, 0, spot), (61, 0, spot),
                              (533, 0, self._id()), (54, 6, None), (54, 16, NO_REF), (520, 0, NO_REF),
                              (521, 0, _To(commune.record)), (522, 0, None)])
            text = self._beside_its_namesake(st, commune)
            t = self.towns[id(r)] = _Town(r, text)
            t.commune, t.spot, t.zones, t.node = commune, spot, st.zones, i
            t.new = self._centre(r, st.name, spot, ident)
            b.set(r, 54, 6, _To(t.new[0]))
            commune.locals.append(t)
            self.names.setdefault(text, _Name(None, [], None)).places.append([t, None, None])
            self.new_centres[id(commune)].append((st.name, spot, ident, i))
            self.count["places_added"] += 1
        for t in list(self.towns.values()):             # places of the disc without a centre of their own
            if t.new is not None or t.node is None or any(x in t.centres for x in t.texts):
                continue
            spot, ident = self.on_road(self.atlas.settlements[t.node].point), self._id()
            if t is not t.commune:
                if t.record.get(54, 6):
                    continue
                self.own_centre[id(t)] = self._centre(t.record, t.name, spot, ident)
                b.lift(t.record)
                b.put(t.record, 54, 6, _To(self.own_centre[id(t)][0]), TOWN_FIELDS)
            b.lift(t.record)                    # the original's place is where its centre is (1,086 places, 24 m at most)
            b.put(t.record, 34, 0, spot, TOWN_FIELDS)
            t.spot = spot
            b.widen(t.record, [spot])
            b.widen(t.commune.record, [spot])
            self.new_centres[id(t.commune)].append((t.name, spot, ident, t.node))
            self.count["centres_added_to_places_of_the_disc"] += 1

    def _beside_its_namesake(self, st: Settlement, commune: _Town) -> str:
        """The name under which a new place stands in the town list: its own, or with its
        commune in brackets (``TRAKAI (KUPISKIS)``) where the original has one place of the
        name and that is the larger, or none of OpenStreetMap's settlements, such as a part
        of a city (``SESKINE``: 529 house numbers, and 6 in the hamlet). So the name still
        leads straight to the town, as on the original; with two places under it the unit
        asks which one is meant, every time the capital is entered. The original tells towns
        apart in this way too (``FRANKFURT (ODER)``, ``NEUSTADT (HESSEN)``)."""
        name = self.names.get(st.name)
        if name is None or name.item is None or name.list is not None:      # new, or the original has several
            return st.name
        t = name.places[0][0]
        first = self.atlas.settlements[t.node] if t.node is not None else None
        if first is not None and (first.rank, first.people) < (st.rank, st.people):
            return st.name
        where = commune.name
        if where == st.name:
            where = next(self._neighbours(st.point, st.people, [st.name]))
        self.count["named_with_their_commune"] += 1
        return "%s (%s)" % (st.name, where)

    def _own_name(self, t: _Town) -> str:
        """A place's name without the commune in brackets (``_beside_its_namesake``)."""
        return self.atlas.settlements[t.node].name if t.new is not None else t.name

    def _streets_end(self, t: _Town):
        """The last record of a place's own streets part: its list, the sets of its names, the
        groups and, for a commune, its street records."""
        b = self.book
        lo, hi = self.part.get(id(t)) or self._part(t)
        while hi < len(b.run) and b.run[hi].type in (STREET, GROUP):
            hi += 1
        return self.tail.get(id(t), b.run[hi - 1]) if b.run[hi - 1].type in (PAGE, SET, INDEX, TOWN) else b.run[hi - 1]

    def _part(self, t: _Town) -> tuple:
        """Where a place's street list and the sets of its names are in the run: from, to."""
        b = self.book
        if not t.record.get(54, 7):
            k = b.at[id(t.record)] + 1
            return k, k
        return b.at[id(self.s.hit(t.record.get(54, 7))[0])], b.at[id(self.s.hit(t.record.get(42, 7))[0])] + 1

    # -- the lists --
    def _told_apart(self, places: list, base) -> dict:
        """{index in ``places``: text} for places of one name that have no text yet, each
        text once: ``base(town)``, its commune; where two have the same, with the postcode
        or, when that does not tell them apart either, with the nearest larger place."""
        taken = {sub for _, sub, _ in places if sub}
        same = defaultdict(list)
        for k, (t, sub, _) in enumerate(places):
            if not sub:
                same[base(t)].append(k)
        out = {}
        for text, ks in same.items():
            alone, codes = len(ks) == 1 and text not in taken, [self._code(places[k][0]) for k in ks]
            for k, code in zip(ks, codes):
                told = text if alone else "%s (%s)" % (text, code)
                if not alone and (code is None or codes.count(code) > 1 or told in taken):
                    t = places[k][0]
                    st = self.atlas.settlements[t.node] if t.node is not None else Settlement(t.name, self._place(t), 0)
                    near = self._neighbours(st.point, st.people, t.texts + [st.name])
                    told = next(x for x in ("%s (%s)" % (text, n) for n in near) if x not in taken)
                    self.count["told_apart_by_a_neighbour"] += 1
                out[k] = told
                taken.add(told)
        return out

    def _code(self, t: _Town) -> Optional[str]:
        """The postcode that most of a settlement's addresses have."""
        codes = self.atlas.settlements[t.node].codes if t.node is not None else None
        code = codes.most_common(1)[0][0] if codes else ""
        return code if re.fullmatch(r"[0-9A-Z][0-9A-Z -]{2,9}", code) else None

    def _neighbours(self, point, people: int, but: list):
        """Names of the settlements around a point, but for some: the nearest first, those
        with more ``people`` before the rest."""
        for larger in (True, False):
            for st in self.atlas.nearest(point, lambda st: (st.people > people) == larger and st.name not in but):
                yield st.name
        for n in range(1, 1000):
            yield str(n)

    def _sorted(self, entries: list) -> list:
        return sorted(entries, key=lambda e: (self.s.key(e[0]), e[0]))

    @staticmethod
    def _item(target) -> list:
        return [Field(53, 0, 0), Field(59, 0, b""), Field(60, 0, target)]

    def town_names(self) -> None:
        """The country's town list with the new names, and the lists of the names that several
        places have, in the order of the names; every place names its item (field 102)."""
        b, s = self.book, self.s
        entries, lists = [], []
        old = b.list_records(self.town_list)
        for name in self.names.values():
            if name.list is not None:
                old += b.list_records(name.list)

        def told_by(t: _Town) -> str:
            if t is not t.commune:
                return t.commune.name
            zone = t.zones[-1] if t.zones else None
            return self.atlas.levels[-1][zone][0] if zone is not None else t.name
        for text, name in sorted(self.names.items(), key=lambda n: (s.key(n[0]), n[0])):
            if name.item is None:
                name.item = self._item(None)
            entries.append((text, name.item, None))
            if len(name.places) == 1:
                t = name.places[0][0]
                name.places[0][2] = name.item
                name.item[-1].value = _To(t.record)
            elif name.list is None or any(item is None for _, _, item in name.places):
                for k, sub in self._told_apart(name.places, told_by).items():
                    t = name.places[k][0]
                    name.places[k][1:] = [sub, self._item(_To(t.record))]
                subs = self._sorted([(sub, item, None) for _, sub, item in name.places])
                subs = b.relist(PAGE, _To(None, name.item), subs, name.list)
                name.item[-1].value = _To(subs[0])
                lists += subs
            else:
                lists += b.list_records(name.list)
            for t, _, item in name.places:
                if text == t.name:
                    b.set(t.record, 102, 0, _To(None, item))
            self.count["largest_list_of_one_name"] = max(self.count["largest_list_of_one_name"], len(name.places))
        records = b.relist(PAGE, _To(self.country), entries, self.town_list)
        b.replace(old, records + lists)
        last = records[-1].items[-1]
        b.set(self.country, 54, 4, _To(records[0]))
        b.set(self.country, 43, 4, _To(None, last))
        b.set(self.country, 42, 4, _To(None, lists[-1].items[-1]) if lists else _To(None, last))
        self.count["town_names"] = len(entries)
        self.count["names_of_several_places"] = sum(1 for n in self.names.values() if len(n.places) > 1)

    # -- streets --
    def streets(self, homes: Homes, tell=None) -> None:
        """The streets of every settlement in its commune's street list and, for a locality,
        in its street set, with the house numbers that the settlement has there. The
        addresses of a village without street names are a street named like the village.

        **A record is one place's** (``owner``): in the original no record is in the sets of
        two localities (13,140 are in one in Lithuania, none in more). So a street of two
        settlements has a record in each, with its own numbers: villages along one road
        number their houses alike. A record of the disc that no locality has goes to the
        settlement whose house on the street is nearest to it."""
        b, count = self.book, self.count
        self.owner = {}                         # id(record) -> its ``_Town``; of the disc's own none: no locality has it
        self.known = _Known()                   # by ``_street_key``: (commune, name in its list, record, position)
        for c in self.communes:
            for text, _, _, records in c.streets.names if c.streets is not None and c.streets.usable else ():
                for r in records:
                    self.known.add(self._street_key(text), c, text, r, b.native(r, r.get(34)))
            for rid, at in c.streets.sets_of.items() if c.streets is not None else ():
                self.owner[rid] = self.towns[id(c.streets.localities[at[0]][0])]
        self.place_of = {t.node: t for t in self.towns.values() if t.node is not None}
        self.new_streets = defaultdict(lambda: defaultdict(list))   # id(commune) -> {name: [new record]}
        self.members = defaultdict(lambda: defaultdict(list))       # id(place) -> {name: [record that it did not have]}
        self.crosses = defaultdict(list)        # id(commune) -> [(new record, its name, position, names that cross it)]
        self.crossed = {}                       # id(record) -> the names that cross its street where it stands
        self.houses, self.disc_records = _Houses(homes, self.atlas.settlements), {}
        home = self._homes(homes)
        self.lived = set(home) | {i for i, st in enumerate(self.atlas.settlements) if st.numbers}
        self.placed = {}                        # id(record) -> (its numbers on the disc, {number of a house: its side of a link})
        done = bytearray(len(home))             # the addresses on a road of their street's name
        # id(record of the disc) -> (whether its street is another place's, metres to it, its
        # position there if it moves, its name, it, what crosses the street)
        self.stands = {}
        for _, same in itertools.groupby(self.roads.streets(homes.points), key=lambda st: st["key"]):
            streets = []                        # of one name: [(name, street, [(place, its houses)])]
            for st in same:
                parts, links = defaultdict(list), set(st["segments"])       # settlement -> its houses on the street
                for point, k in st["numbers"]:
                    side = self._side(point, links)
                    if side is not None:
                        parts[home[k]].append((point, homes.number[k], side))
                        done[k] = 1
                text = disc_text(st["name"])
                plain = text.replace(",", " ").split()
                if not writable(text) or not plain or all(w in _TYPE_WORDS for w in plain):
                    count["streets_without_a_name_to_write"] += 1
                    continue
                if not parts:
                    parts[self._settlement_at(st["segments"])] = []
                theirs = [(t, parts[i]) for i in sorted(parts) for t in [self.place_of.get(i)] if self._usable(t)]
                streets.append((text, st, theirs))
            for (text, st, theirs), near in zip(streets, self._shared_out(streets)):
                on = lambda p, segments=st["segments"]: _nearest_on(segments, p)[1]
                for (t, houses), records in zip(theirs, near):
                    self._enter_street(t, text, on, houses, records, st["points"], st["crossing"])
                    count["streets_of_settlements"] += 1
                    if tell is not None and count["streets_of_settlements"] % 2000 == 0:
                        tell(self.roads.done + (0,))
        # houses far from any road of their street's name: the settlement's own street of the
        # name near them takes them, else they are a street on the roads beside them
        rest = defaultdict(list)
        for k, i in enumerate(home):
            if not done[k] and i != -1:
                point = homes.points.xs[k], homes.points.ys[k]
                rest[(i, homes.points.which[k])].append((point, homes.number[k], self._side(point)))
        for _, _, spot, name, r, names in self.stands.values():
            self.crossed[id(r)] = names
            if spot is not None:                # houses beside its old place get a record there, in front of it (``_ahead``)
                self._put(name, r, spot)
        for (i, w), houses in sorted(rest.items()):
            text, t = disc_text(homes.points.names[w]), self.place_of.get(i)
            if writable(text) and self._usable(t):
                self._enter_alone(t, text, houses)
                count["streets_of_houses_far_from_their_road"] += 1
        self._villages(homes)
        for c in self.communes:
            if self.new_streets.get(id(c)) or any(self.members.get(id(t)) for t in [c] + c.locals) or self._ambiguous(c):
                self._street_lists(c)

    @staticmethod
    def _street_key(text: str) -> tuple:
        """What a street is compared by: its name's key and the numbers in it, which
        ``normalize_name`` leaves out in most countries (Riga's ``DARZINU 12. LINIJA``,
        ``VERSLO I GATVE`` in Liudyne beside ``VERSLO GATVE``)."""
        return normalize_name(text), tuple(sorted(re.findall(r"\d+|\b[IVX]+\b(?!\.)", text)))

    def _usable(self, t: Optional[_Town]) -> bool:
        if t is None:
            self.count["streets_of_no_settlement"] += 1
        elif t.commune.streets is None or not t.commune.streets.usable:
            self.count["streets_of_communes_without_a_usable_list"] += 1
        else:
            return True
        return False

    def _side(self, point: tuple, links: Optional[set] = None) -> Optional[tuple]:
        """The link that a house is beside, and on which side, of its street's ``links`` or of
        all; None where the nearest is farther than the routing tile takes a house (``MAX_M``)."""
        side = _link_side(self.grid, point, links)
        return side if side is not None and _nearest_on([side[0]], point)[0] <= MAX_M else None

    # whose houses, whose streets
    def _homes(self, homes: Homes) -> array:
        """``homes.home`` with a place for the addresses of no settlement (-1): the place of the
        disc called what they say that no settlement is (``place_of`` has it under a number
        below -1), else the settlement whose houses stand around them. Those outside the
        country's areas stay without."""
        home, places = homes.home[:], {}
        for k, name in homes.unknown.items():
            point = (homes.points.xs[k], homes.points.ys[k])
            t = self._place_called(name, point)
            if t is not None:
                home[k] = places.setdefault(id(t), -2 - len(places))
                self.place_of[home[k]] = t
            elif any(z is not None for z in self.atlas.zones(point)):
                home[k] = self._settlement_at([(point, point)])
            self.count["addresses_of_a_place_of_the_disc" if t is not None else "addresses_of_the_settlement_around"
                       if home[k] != -1 else "addresses_of_no_settlement"] += 1
        return home

    def _place_called(self, name: str, point) -> Optional[_Town]:
        """The place of the disc of this name that no settlement is, near a point."""
        name = self.names.get(name)
        near = [(self._apart(t, point), k, t) for k, (t, _, _) in enumerate(name.places if name else ()) if t.node is None]
        d, _, t = min(near, key=lambda n: n[:2], default=(math.inf, 0, None))
        return t if d <= VILLAGE_M else None

    def _settlement_at(self, segments: list) -> int:
        """The settlement of a road without houses of its name: the one with the most houses
        beside it; without any near, the nearest in the same area (the finest level first)."""
        for metres in BESIDE_M:
            beside = self.houses.beside(segments, metres)
            if beside:
                return min(beside, key=lambda i: (-beside[i], i))
        middle = _middle([p for sg in segments for p in sg])
        zones, best = self.atlas.zones(middle), None
        for i in self.atlas.around(middle, zones):
            st = self.atlas.settlements[i]
            level = next((k for k, z in enumerate(zones) if z is not None and st.zones[k] == z), len(zones))
            d = distance_m(st.point, middle)
            if (level == 0 or d <= (SAME_M if level == len(zones) else REACH_M.get(st.rank, SAME_M))) \
                    and (best is None or (level, d) < best[0]):
                best = ((level, d), i)
        return best[1] if best else -1

    def _is_part(self, t: _Town) -> bool:
        """Whether a locality is a part of its commune's town and no settlement of its own: one
        of the disc that OpenStreetMap does not have, or where no address names it (the
        parts of Vilnius and Kaunas have all but 62 of the cities' 9,000 street records)."""
        return t is not t.commune and t.new is None and (t.node is None or t.node not in self.lived)

    def _may_use(self, t: _Town, r, others=()) -> bool:
        """Whether a record can stand for a street of ``t``: it is ``t``'s or nobody's yet, or
        ``t`` is a commune's town and the record that of a part of it; not one of ``others``."""
        o = self.owner.get(id(r))
        return o is None or o is t or t is o.commune and self._is_part(o) and not any(o is x for x in others)

    def _shared_out(self, streets: list) -> list:
        """For each of the ``streets`` of one name, [(name, street, [(place, its houses)])], and
        each of its places: [(name, record, position)] of the records that stand for it.
        A record stands for one street, the nearest that has a place which may use it, and
        there for the place that has it, else for the one with the house nearest to it. So of
        two villages with a street of one name each keeps its own, and one record in the
        lists of two communes is not given to a place in each. ``stands`` gets where a record
        of the disc is to be: on its street, but on one that is another place's only where no
        road at all is near it, as in ``lit_update``."""
        rows, out = {}, [[[] for _ in theirs] for _, _, theirs in streets]
        for n, (text, st, _) in enumerate(streets):
            for c, name, r, pos in self.known.near(self._street_key(text), st["points"], MATCH_M):
                _, _, names, at = rows.setdefault(id(r), (r, pos, {}, {}))
                names[id(c)] = name
                if n not in at:
                    at[n] = _nearest_on(st["segments"], pos)
        for r, pos, names, at in rows.values():
            best = None                         # (another place's?, metres, street, place there, position on it)
            for n, (off, spot) in at.items():
                theirs = streets[n][2]
                if off > MATCH_M or not theirs:
                    continue
                places = [t for t, _ in theirs]
                able = [k for k, t in enumerate(places) if id(t.commune) in names and self._may_use(t, r, places)]
                mine = [k for k in able if self.owner.get(id(r)) is theirs[k][0]] or able
                k = min(mine, key=lambda k: (min((distance_m(h[0], pos) for h in theirs[k][1]), default=0.0), k), default=-1)
                best = min(best or (True, math.inf), (not able, off, n, k, spot))
            if best is None:
                continue
            other, off, n, k, spot = best
            if not other:
                out[n][k].append((names[id(streets[n][2][k][0].commune)], r, pos))
            was = self.stands.get(id(r))
            if id(r) in self.book.at and (was is None or (other, off) < was[:2]):       # not a record made just now
                moves, name = not self.grid.near(pos, KEEP_M) if other else off > STREET_M, next(iter(names.values()))
                self.stands[id(r)] = other, off, spot if moves else None, name, r, streets[n][1]["crossing"]
        return out

    # entering them
    def _enter_street(self, t: _Town, text: str, on, houses: list, near: list, points: list, crossing) -> None:
        """The street of place ``t`` with its ``houses`` [(point, number, side of a link)].
        ``near``: the records that stand for it, [(name, record, position)]. Without one there is
        a new record in the middle of the houses (of the street's ``points``, where it has none),
        and one more for houses farther than ``PLACE_M`` from all (a street of the original has
        several records too), where ``on(point)`` puts it on the road. ``crossing``: the names
        that cross it, as ``normalize_name`` has them."""
        for name, r, pos in near:
            self._take(t, name, r, pos)
        near = near or [self._new_street(t, text, on(_middle([h[0] for h in houses] or points)), crossing)]
        near = near + [self._new_street(t, text, on(_middle([h[0] for h in some])), crossing)
                       for some in _groups(self._far(houses, near, PLACE_M))]
        self._add_numbers(text, houses, near, on, crossing)

    def _enter_alone(self, t: _Town, text: str, houses: list) -> None:
        """A street of place ``t`` that has no road near its ``houses``: the unit finds none
        there either and shows a number where its record stands. So a house has a record
        within ``ALONE_M``, or one at the road point nearest to it and its neighbours: a fourth
        of Lithuania's houses without a street name is farther than that from any built road."""
        near = [(name, r, pos) for c, name, r, pos in self.known.near(self._street_key(text), [h[0] for h in houses], ALONE_M)
                if c is t.commune and self._may_use(t, r) and any(distance_m(h[0], pos) <= ALONE_M for h in houses)]
        for name, r, pos in near:
            self._take(t, name, r, pos)
        some = _squares(self._far(houses, near, ALONE_M))
        # one record where the same point of a road is the nearest to several
        near += [self._new_street(t, text, spot) for spot in dict.fromkeys(self.on_road(_middle([h[0] for h in x])) for x in some)]
        self._add_numbers(text, houses, near, self.on_road)

    @staticmethod
    def _far(houses: list, near: list, metres: float) -> list:
        """The houses with a number that the records ``near`` have not, farther than ``metres`` from each."""
        have = set().union(*(_numbers(r) or () for _, r, _ in near))
        return [h for h in houses if h[1] not in have and all(distance_m(h[0], pos) > metres for _, _, pos in near)]

    def _add_numbers(self, text: str, houses: list, near: list, on, crossing=()) -> None:
        """The numbers of ``houses``, each to the record nearest to its house, of those that have
        it. The unit takes any number of a range to where the routing tile has the first one,
        so the houses on one side of a link are a range (``lit_country.add_house_numbers``), also
        those that the disc has in a longer one. Where a record gets more items than
        ``MOST_ITEMS``, the farther half of the numbers new to it has a record more."""
        have = {id(r): _numbers(r) for _, r, _ in near}
        known, mine = set(), defaultdict(dict)
        for point, n, side in houses:
            if n not in known:
                known.add(n)
                there = [x for x in near if n in (have[id(x[1])] or ())] or near
                mine[id(min(there, key=lambda x: distance_m(x[2], point))[1])][n] = point, side
        for _, r, pos in near:
            some = mine.get(id(r))
            if not some:
                continue
            if have[id(r)] is None:             # explicit ranges, which nothing here writes
                self.count["house_numbers_not_added"] += len(some)
                continue
            had, sides = self.placed.setdefault(id(r), (have[id(r)], {}))
            new = {n: point for n, (point, _) in some.items() if n not in had and n not in sides}
            sides.update((n, side) for n, (_, side) in some.items() if n not in sides)
            rest = house_struct(had - sides.keys())         # numbers that no house has
            left = MOST_ITEMS - (len(rest.items) if rest is not None else 0)
            while len(new) > 1 and _items(sides) > left:
                axis = max((0, 1), key=lambda k: max(p[k] for p in new.values()) - min(p[k] for p in new.values()))
                order = sorted(new, key=lambda n: (new[n][axis], n))
                halves = sorted((order[:len(order) // 2], order[len(order) // 2:]),
                                key=lambda half: distance_m(_middle([new[n] for n in half]), pos))
                more = self._new_street(self.owner[id(r)], text, on(_middle([new[n] for n in halves[1]])), crossing, whole=True)
                self._add_numbers(text, [(new[n], n, sides.pop(n)) for n in halves[1]], [more], on, crossing)
                new = {n: new[n] for n in halves[0]}
                self.count["records_for_more_numbers"] += 1
            was, now = r.get(52, 10), add_house_numbers(rest, sides)
            r.fields = [f for f in r.fields if (f.id, f.sub) != (52, 10)] + [Field(52, 10, self.s.shared(now))]
            self.s.changed[id(r)] = r
            if id(r) in self.book.size:         # as ``Book.estimate`` has a new one's
                self.book.size[id(r)] += round(1.4 * (len(now.items) - (len(was.items) if was is not None else -2)))
            self.count["house_numbers_added"] += len(new)

    def _new_street(self, t: _Town, text: str, spot: tuple, crossing=(), whole: bool = False) -> tuple:
        """(name, record, position) of a new record of place ``t``'s street, without numbers
        yet; in a city that of the part it lies in, unless ``t`` is to have it (``whole``)."""
        c, r = t.commune, self.book.make(STREET, [(34, 0, spot), (85, 0, 0)])
        self.new_streets[id(c)][text].append(r)
        self.crossed[id(r)] = crossing
        if crossing:
            self.crosses[id(c)].append((r, text, spot, tuple(sorted(crossing))))
        self.known.add(self._street_key(text), c, text, r, spot)
        self.count["street_records_added"] += 1
        self._take((self._part_at(c, spot) if t is c and not whole else None) or t, text, r, spot)
        return text, r, spot

    def _take(self, t: _Town, name: str, r, pos) -> None:
        """A record that is nobody's is ``t``'s from now on; the boxes hold it."""
        if self.owner.setdefault(id(r), t) is t:
            if not t.commune.streets.sets_of.get(id(r)) and not any(x is r for x in self.members[id(t)][name]):
                self.members[id(t)][name].append(r)
            self.book.widen(t.record, [pos])
        self.book.widen(t.commune.record, [pos])

    def _put(self, name: str, r, spot: tuple) -> None:
        """A street record of the disc at ``spot``, on the roads of its street: the unit looks
        for the street in the routing tile around the record, and finds none more than 100 m
        away."""
        self.known.move(self._street_key(name), r, self.book.native(r, r.get(34)), spot)
        self.book.lift(r)
        self.book.set(r, 34, 0, spot)
        t = self.owner.get(id(r))
        for place in (t, t.commune) if t is not None else ():
            self.book.widen(place.record, [spot])
        self.count["records_put_on_their_road"] += 1

    def _part_at(self, c: _Town, spot: tuple) -> Optional[_Town]:
        """The part of a city that a new street of it lies in: that of the disc's street
        record nearest to it, as in ``lit_update`` (None: the city has no parts). A record in the
        lists of two communes can be that of a part of the other one: no part of this city."""
        if c.node is None or not any(self._is_part(t) for t in c.locals):
            return None
        grid = self.disc_records.get(id(c))
        if grid is None:
            grid = self.disc_records[id(c)] = _RecordGrid()
            for _, _, _, records in c.streets.names:
                for r in records:
                    grid.add(self.book.native(r, r.get(34)), c, r)
        near = grid.nearest([spot], spot)
        o = self.owner.get(id(near[2])) if near else None
        return o if o is not None and o.commune is c and self._is_part(o) else None

    def _villages(self, homes: Homes) -> None:
        """The villages whose houses have no street: a street named like the village."""
        houses, places = defaultdict(list), {}
        for i, st in enumerate(self.atlas.settlements):
            t = self.place_of.get(i)
            if st.numbers and self._usable(t):
                houses[id(t)] += [(point, n, self._side(point)) for point, n in st.numbers]
                places[id(t)] = t
        for point, name, found in homes.lone:   # a place of the disc that no settlement is
            t = self._place_called(name, point)
            if t is not None and self._usable(t):
                houses[id(t)] += [(point, n, self._side(point)) for n in found]
                places[id(t)] = t
        for key, t in places.items():
            self._enter_alone(t, self._own_name(t), houses[key])
            self.count["villages_without_street_names"] += 1

    # -- the lists of a commune's streets --
    def _group(self, records: list, groups: list) -> _To:
        """A reference to one record, or to a new group (type 6) that names several: what a
        set's entry leads to."""
        if len(records) == 1:
            return _To(records[0])
        front = self._ahead(records)
        records = front + [r for r in records if not any(r is x for x in front)]
        g = self.book.make(GROUP, [(69, 0, len(records))], [[(87, 0, _To(r))] for r in records])
        groups.append(g)
        return _To(g)

    def _ahead(self, records: list) -> list:
        """The records of a street that go in front of the others: the new ones with a number that
        one of the disc's has too. Of two the unit takes the first (2,300 answers of the
        original's program), and a new record gets such a number only for a house beside it
        that the disc's is far from (``_enter_alone``)."""
        new = [r for r in records if id(r) not in self.book.at]
        had = set().union(*(_numbers(r) or () for r in records if id(r) in self.book.at)) if new else set()
        return [r for r in new if not had.isdisjoint(_numbers(r) or ())]

    def _entries(self, lst: PagedList) -> list:
        """[(name, item, member)] of a list of sets."""
        return [(lst.text(page, k), item, f.value) for page in lst.pages
                for k, (f, item) in enumerate(zip(lst.members(page), page.items))]

    def _set_at(self, ref) -> Optional[PagedList]:
        """The list of sets a name or a member leads to; None: a street or a group."""
        r, sub = self.s.hit(ref) if ref and self.s.inside(ref) else (None, None)
        return PagedList(self.s, ref) if sub is None and r is not None and r.type in (SET, INDEX) else None

    def _street_lists(self, c: _Town) -> None:
        """A commune's street list with the new names, the sets of the names that stand for
        streets of several places, the new records among the old ones, and the street sets
        of its localities. As in the original:

        * a name's set has an entry for every locality with a street of the name, and what
          stands there under the commune's name is in no locality's set (the driver picks the
          place there: V19's Lithuania has 1,110 of 1,110 localities in such sets);
        * a street of a city that runs through several of its parts has no such set: ``LAISVES
          PROSPEKTAS`` in Vilnius leads to all its 42 records in eight parts at once. Nor has
          another name that leads to all its records on the disc, while the house numbers say
          the place (``_ambiguous``);
        * a name with several records in one place leads to a group **in front of** its
          records, never to one that names them (0 of 7.2 million names of 29 countries):
          only the entries of sets lead to those."""
        b, s, com, new = self.book, self.s, c.streets, self.new_streets.get(id(c), {})
        lo, hi = self.part[id(c)]               # its list and the sets of the names; its street records follow
        end = hi
        while end < len(b.run) and b.run[end].type in (STREET, GROUP):
            end += 1
        self.records = range(hi, end)
        items, old, sets, leads, first, groups = {}, {}, {}, {}, {}, []
        for text, _, item, records in com.names:
            items[text], old[text] = item, records
            lst = self._set_at(item[-1].value)
            if lst is not None:                 # name -> the records of its set
                sets[text] = b.list_records(lst)
            elif s.inside(item[-1].value):
                leads[text] = s.hit(item[-1].value)[0]
            at = [r for r in [leads.get(text)] + records if r is not None and hi <= b.at.get(id(r), -1) < end
                  and id(r) not in s.group_members]
            if at:                              # where its records start
                first[text] = min(at, key=lambda r: b.at[id(r)])
        given = {id(r) for t in c.locals for records in self.members.get(id(t), {}).values() for r in records}
        heads = {}                              # name -> the new group in front of its new records
        self.front, self.behind = {}, defaultdict(list)     # id(old record) -> a new group and new records in front, those behind
        self.longer = {}                        # id(group of the disc) -> (it, new records behind its own)
        self.runs = {}                          # ids of the records of a name's group -> the group
        idle = []                               # the records of sets that no name leads to any more
        ambiguous = self._ambiguous(c)
        # and what the commune's own place has now that the set of the name has by a postcode alone (POSTAVU
        # GATVE of ADUTISKIS)
        places = {x for t in [c] + c.locals for x in t.texts}
        for x in sets:
            mine = {id(r) for r in old[x] if self.owner.get(id(r)) is c}
            if mine:
                given |= mine - {id(r) for name, it, _ in self._entries(self._set_at(items[x][-1].value)) if name in places
                                 for r in com._records(it[-1].value)}
        for text in dict.fromkeys(list(new) + [x for x in old if x in ambiguous or any(id(r) in given for r in old[x])]):
            of, added = defaultdict(list), new.get(text, [])        # name of a place -> its records
            for r in old.get(text, []) + added:
                of[self._stands_for(c, r).name].append(r)
            if text not in sets and not added and text not in ambiguous:
                continue                        # one place, or a street of the disc through several
            one = len({self._town_of(c, r).name for some in of.values() for r in some}) == 1 \
                or text in leads and leads[text].type == GROUP and text not in ambiguous
            if text not in items:
                items[text] = self._item(None)
            item, lead, lst = items[text], None, None
            if one and text not in old:
                if len(added) > 1:
                    heads[text] = self._in_front_of(added)
                item[-1].value = _To(heads.get(text, added[0]))
                continue
            if text in sets:
                lst = self._set_at(item[-1].value)
                if len(of) == 1 and all(name in c.texts or name in of for name, _, _ in self._entries(lst)):
                    lead = self._in_a_row(None, old[text], added)
            elif one:
                lead = self._in_a_row(leads.get(text), old[text], added)
            if lead is not None:
                item[-1].value = _To(lead)
                idle += sets.pop(text, [])
                continue
            entries = self._set_entries(c, lst, of, groups)
            if entries is not None:
                sets[text] = b.relist(SET, _To(None, item), self._sorted(entries), lst)
                item[-1].value = _To(sets[text][0])
                self.count["names_of_streets_in_several_places"] += 1
        # the list, the sets of its names and the new groups, in place of the old ones
        entries = self._sorted([(text, item, None) for text, item in items.items()])
        records = b.relist(PAGE, _To(c.record), entries, com.streets)
        for text, _, _ in entries:
            records += sets.get(text, [])
        groups = idle + groups                  # behind the last set, which field 42.7 names
        self._written(c, records, groups, entries[-1][1])
        if hi > lo:
            b.replace(b.run[lo:hi], records + groups)
        else:                                   # the commune had no list
            b.after[id(c.record)] += records + groups
        # the new street records: each in front of the records of the next name
        placed = {id(r) for of in (self.front, self.behind) for rs in of.values() for r in rs}
        anchor, ahead = None, defaultdict(list)
        for text, _, _ in reversed(entries):
            mine = ([heads[text]] if text in heads else []) + [r for r in new.get(text, ()) if id(r) not in placed]
            ahead[id(anchor) if anchor is not None else None] += reversed(mine)
            anchor = first.get(text, anchor)
        for r in b.run[hi:end]:
            if ahead.get(id(r)):
                b.before[id(r)] += reversed(ahead[id(r)])
            if id(r) in self.front:
                b.before[id(r)] += self.front[id(r)]
            if id(r) in self.behind:
                b.after[id(r)] += self.behind[id(r)]
        if ahead.get(None):
            b.after[id(b.run[end - 1] if end > hi else (records + groups)[-1])] += reversed(ahead[None])
        for t in c.locals:
            self._street_set(c, t, items)
        for g, more in self.longer.values():
            b.set(g, 69, 0, g.get(69) + len(more))
            s.changed[id(g)] = g
        self._crossings(c, {text: rs + new.get(text, []) for text, rs in old.items()}, new, items,
                        {id(item): k for k, (_, item, _) in enumerate(entries)})

    def _stands_for(self, c: _Town, r) -> _Town:
        """Whose a record is in the lists of the commune ``c``: its owner's, but its own locality's
        where a locality of another commune has it too (V19: MEZA IELA in the lists of Madona
        and of Lazdona is one record)."""
        o = self.owner.get(id(r))
        at = c.streets.sets_of.get(id(r)) if o is not None and o.commune is not c else None
        return self.towns[id(c.streets.localities[at[0]][0])] if at else o or c

    def _town_of(self, c: _Town, r) -> _Town:
        """``_stands_for``, but the commune's town for a part of it."""
        t = self._stands_for(c, r)
        return c if t.commune is c and self._is_part(t) else t

    def _ambiguous(self, c: _Town) -> set:
        """The names of a commune's list that the disc has for all their records in several
        places at once (a group), and of which two places have a house of the same number now."""
        out, new = set(), self.new_streets.get(id(c), {})
        for text, _, item, records in c.streets.names if c.streets is not None and c.streets.usable else ():
            head = self.s.hit(item[-1].value)[0] if self.s.inside(item[-1].value) else None
            if head is None or head.type != GROUP or head.items:
                continue
            numbers = defaultdict(set)          # id(place) -> the numbers of its houses
            for r in records + new.get(text, []):
                numbers[id(self._town_of(c, r))].update(self.placed[id(r)][1] if id(r) in self.placed else ())
            if sum(map(len, numbers.values())) > len(set().union(*numbers.values())):
                out.add(text)
        return out

    def _in_front_of(self, records: list) -> Record:
        """A new group for records that stand one after the other behind it."""
        g = self.book.make(GROUP, [(69, 0, len(records)), (87, 0, _To(records[0]))])
        self.runs[frozenset(map(id, records))] = g
        return g

    def _in_a_row(self, lead, old: list, added: list):
        """What a name leads to whose records are all one place's: its one record, or the group
        in front of the ``old`` ones, which the ``added`` ones follow (those of ``_ahead`` go
        before them). ``lead``: the disc's record or group that the name led to. None: the
        old ones do not stand in a row, or not among the commune's."""
        b, s, first = self.book, self.s, self._ahead(old + added)
        last = [r for r in added if not any(r is x for x in first)]
        ours = all(b.at.get(id(r)) in self.records for r in old)
        if lead is not None and lead.type == GROUP and not lead.items:
            if not ours:
                return None
            more = self.longer.setdefault(id(lead), (lead, []))[1]    # counted once the sets are read
            if more:                            # another name of the same street put some there
                self.runs = {key: g for key, g in self.runs.items() if g is not lead}
            more += added
            if first and not self.behind.get(id(lead)):
                b.set(lead, 87, 0, _To(first[0]))
            self.behind[id(lead)] += first
            self.behind[id(s.following(lead, lead.get(69))[-1])] += last
            self.runs[frozenset(map(id, old + more))] = lead
            return lead
        row = sorted(old, key=lambda r: b.at.get(id(r), -1))
        at = b.at.get(id(row[0]), -1) if row else -1
        if at < 0 or any(b.at.get(id(r)) != at + k or id(r) in s.group_members for k, r in enumerate(row)):
            return None
        if len(row + added) == 1:
            return row[0]
        if not ours or id(row[0]) in self.front:        # another name of the same street has its group there
            return None
        g = self._in_front_of(first + row + last)
        self.front[id(row[0])] = [g] + first
        self.behind[id(row[-1])] += last
        return g

    def _set_entries(self, c: _Town, lst: Optional[PagedList], of: dict, groups: list) -> Optional[list]:
        """The entries of a name's set with the records ``of`` the places; None: as they were."""
        com, one = c.streets, {x: t.name for t in [c] + c.locals for x in t.texts}      # a place of several names is one
        was = [(one.get(name, name), name, it, member) for name, it, member in (self._entries(lst) if lst is not None else ())]
        has, want = defaultdict(list), {}
        for name, _, it, _ in was:
            has[name] += com._records(it[-1].value)
        others = {id(r) for name in {t.name for t in c.locals} for r in has.get(name, ())}
        for name, records in of.items():        # what a place has and its entry lacks
            if name == c.name and lst is not None:      # (not what is nobody's, or stands there under the name of a part)
                records = [r for r in records if id(r) in self.owner and id(r) not in others]
            more = [r for r in records if not any(r is x for x in has.get(name, ()))]
            if more:
                want[name] = more
        left = [r for r in has.get(c.name, ()) if self.owner.get(id(r), c).name != c.name]
        if not want and not left:
            return None
        out, gone = [], []
        for name, text, it, member in was:
            if name == c.name and left:         # records of the main place that are a locality's now
                stay = [r for r in has[name] if not any(r is x for x in left)] + want.pop(name, [])
                if stay:
                    it[-1].value = self._group(stay, groups)
                else:                           # the entry is that of such a locality, or part of it
                    to = next((self.owner[id(r)].name for r in left if self.owner[id(r)].name not in has), None)
                    if to is None:
                        gone.append(it)
                        continue
                    name = text = to
                    member = self._member(to)
                    it[-1].value = self._group(want.pop(to), groups)
                    has[to] = []
            elif name in want:
                it[-1].value = self._group(com._records(it[-1].value) + want.pop(name), groups)
            out.append((text, it, member))
        out += [(name, [Field(60, 0, self._group(records, groups))], self._member(name)) for name, records in want.items()]
        if gone:
            into = next(it for name, it, _ in out if one.get(name) == self.owner[id(left[0])].name)
            for page in lst.pages:
                for k, it in enumerate(page.items):
                    if it is gone[0]:
                        self.book.merge(page, k, into)
        return out

    def _crossings(self, c: _Town, records_of: dict, new: dict, items: dict, order: dict) -> None:
        """The crossing streets of a commune's new records, both ways: names of its list that
        have a record near, each in the list's order (``order``). The other way it is the
        nearest record that stands on the part of its street with the crossing (``crossed``)."""
        if not self.crosses.get(id(c)):
            return
        by_key = defaultdict(list)              # name as the roads have it -> [(name, record, position)]
        for text in items:
            for r in records_of.get(text) or new.get(text, ()):
                by_key[normalize_name(text)].append((text, r, self.book.native(r, r.get(34))))

        def put(r, item) -> None:
            have = [self.s.hit(it[0].value)[1] if len(it) == 1 and it[0].id == 86 else None for it in r.items]
            places = [order.get(id(x)) for x in have]
            if any(k is None for k in places) or order[id(item)] in places:
                return
            r.items.insert(sum(1 for k in places if k < order[id(item)]), [Field(86, 0, _To(None, item))])
            self.s.changed[id(r)] = r
            if id(r) in self.book.size:
                self.book.size[id(r)] += 3
            self.count["crossings_added"] += 1
        for r, text, spot, names in self.crosses[id(c)]:
            own = normalize_name(text)
            for name in names:
                near = sorted(((distance_m(pos, spot), other, x) for other, x, pos in by_key.get(name, ()) if x is not r),
                              key=lambda n: n[0])
                if near and near[0][0] <= CROSS_M and near[0][1] != text:
                    put(r, items[near[0][1]])
                    there = next((x for d, other, x in near if d <= CROSS_M and other == near[0][1]
                                  and own in self.crossed.get(id(x), (own,))), None)
                    if there is not None:
                        put(there, items[text])

    def _member(self, name: str) -> _To:
        """The name of a place in the town list, as the sets of the streets' names have it."""
        return _To(None, self.names[name].item)

    def _written(self, t: _Town, records: list, groups: list, last: list) -> None:
        """A place's street list is ``records``, its sets included, with ``last`` for its last
        name: fields 54.7, 43.7 and 42.7 (the last entry of the list and its sets)."""
        b = self.book
        self.tail[id(t)] = (records + groups)[-1]
        if t.record.get(54, 7) is None:
            b.lift(t.record)
        b.put(t.record, 54, 7, _To(records[0]), TOWN_FIELDS)
        b.put(t.record, 43, 7, _To(None, last), TOWN_FIELDS)
        b.put(t.record, 42, 7, _To(records[-1], records[-1].items[-1]), TOWN_FIELDS)

    def _street_set(self, c: _Town, t: _Town, items: dict) -> None:
        """A locality's street set (54.7) with the streets of ``members``."""
        b, com, groups, new = self.book, c.streets, [], self.members.get(id(t), {})
        lst = next((x for loc, x in com.localities if loc is t.record), None)
        entries = self._entries(lst) if lst is not None else []
        # a group of the disc that this set leads to and that got records of a namesake in the commune
        shared = [it for _, it, _ in (entries if self.longer else ())
                  for _, more in [self.longer.get(id(self.s.hit(it[-1].value)[0]), (None, ()))]
                  if any(self.owner.get(id(r)) is not t for r in more)]
        if not new and not shared:
            return
        if lst is None and t.record.get(54, 7) is not None:
            self.count["street_sets_not_usable"] += 1
            return
        have, sets = {e[0]: e[1] for e in entries}, {}
        for name, it, _ in entries:
            of = self._set_at(it[-1].value)     # streets of one name in one locality, told apart by postcodes
            if of is not None:
                sets[name] = b.list_records(of)
            elif any(it is x for x in shared) and name not in new:
                it[-1].value = self._group(com._records(it[-1].value), groups)
        for text, records in new.items():
            it = have.get(text)
            if it is None:
                entries.append((text, [Field(60, 0, self._target(records, groups))], _To(None, items[text])))
            elif text in sets:                  # beside them an entry of the locality's own name, as PADAINUPYS has in V19
                of = self._set_at(it[-1].value)
                inner = self._entries(of)
                mine = next((e[1] for e in inner if e[0] in t.texts), None)
                if mine is None:
                    inner.append((t.name, [Field(60, 0, self._group(records, groups))], self._member(t.name)))
                else:
                    mine[-1].value = self._group(com._records(mine[-1].value) + records, groups)
                sets[text] = b.relist(SET, of.head.get(102), self._sorted(inner), of)
                it[-1].value = _To(sets[text][0])
            else:
                it[-1].value = self._target(com._records(it[-1].value) + records, groups)
            self.count["streets_put_in_sets"] += 1
        entries = self._sorted(entries)
        records = b.relist(SET, _To(t.record), entries, lst)
        for name, _, _ in entries:
            records += sets.get(name, [])
        self._written(t, records, groups, entries[-1][1])
        self.count["largest_street_set"] = max(self.count["largest_street_set"], len(entries))
        if lst is not None:
            lo, hi = self.part[id(t)]
            b.replace(b.run[lo:hi], records + groups)
        elif t.new is not None:
            t.new = records + groups + t.new
        else:
            b.after[id(t.record)] += records + groups

    def _target(self, records: list, groups: list) -> _To:
        """What a locality's street leads to: where a name's own group has the same records, to
        that group, as in the original; else ``_group``."""
        g = self.runs.get(frozenset(map(id, records)))
        return _To(g) if g is not None else self._group(records, groups)

    def centres(self) -> None:
        """The centres of the new places in their communes' lists (54.6)."""
        b, s = self.book, self.s
        for commune in self.communes:
            new = self.new_centres.get(id(commune))
            if not new:
                continue
            ref = commune.record.get(54, 6)
            old = PagedList(s, ref) if ref else None
            entries = [(text, item, None) for text, _, item in old.entries()] if old else []
            taken, centre_of = {e[0] for e in entries}, {id(e[1]): s.hit(e[1][-1].value)[0] for e in entries}
            fresh = set()
            for text, spot, ident, i in sorted(new, key=lambda n: (-self.atlas.settlements[n[3]].people, n[2])):
                if text in taken:               # twins of one commune: the smaller one with its neighbour's name
                    st = self.atlas.settlements[i]
                    text = next(x for x in ("%s (%s)" % (text, n) for n in self._neighbours(st.point, st.people, [text, st.name]))
                                if x not in taken)
                taken.add(text)
                item = self._item(None)
                centre = b.make(CENTRE, [(102, 0, _To(None, item)), (34, 0, spot), (533, 0, ident)])
                centre_of[id(item)] = centre
                item[-1].value = _To(centre)
                fresh.add(id(item))
                entries.append((text, item, None))
            entries = self._sorted(entries)
            records = b.relist(PAGE, _To(commune.record), entries, old)
            if old is not None:
                b.replace(b.list_records(old), records)
                b.set(commune.record, 54, 6, _To(records[0]))
            else:
                b.lift(commune.record)
                b.put(commune.record, 54, 6, _To(records[0]), TOWN_FIELDS)
                b.after[id(self._streets_end(commune))] += records
            at = records[-1]
            for _, item, _ in entries:
                if id(item) in fresh:
                    b.after[id(at)].append(centre_of[id(item)])
                else:
                    at = centre_of[id(item)]

    def families(self) -> None:
        """The new places among their commune's localities, in the order of the names, with
        their records after them; the boxes that hold them, and the ring of localities."""
        b, s = self.book, self.s
        for t in self.towns.values():
            if id(t) in self.own_centre:
                b.after[id(self._streets_end(t))] += self.own_centre[id(t)]
        for commune in self.communes:
            b.widen(commune.record, [p for t in commune.locals for p in self._box(t)])
            new = [t for t in commune.locals if t.new is not None]
            if not new:
                continue
            old = [t for t in commune.locals if t.new is None]
            ring = sorted(new, key=lambda t: (s.key(t.name), t.name, t.node))
            keys, places = [s.key(t.name) for t in old], defaultdict(list)
            for t in ring:
                places[bisect.bisect_right(keys, s.key(t.name))].append(t)
            commune.locals = []
            for k in range(len(old) + 1):
                commune.locals += places[k]
                family = [r for t in places[k] for r in [t.record] + t.new]
                if k < len(old):
                    b.before[id(old[k].record)] += family
                    commune.locals.append(old[k])
                else:
                    b.follow(self._last(commune), family)
            self.count["most_places_in_a_commune"] = max(self.count["most_places_in_a_commune"], len(commune.locals))
            b.set(commune.record, 521, 0, _To(commune.locals[0].record))
            for t, after in zip(commune.locals, commune.locals[1:] + commune.locals[:1]):
                b.set(t.record, 520, 0, _To(after.record) if after is not t else NO_REF)
        points = [t.spot for t in self.towns.values() if t.new is not None]
        if points:
            b.widen(self.country, points)

    def _last(self, commune: _Town):
        """The last record of a commune's data as it was (field 522)."""
        k = self.book.at[id(self.beyond[id(commune)])] if self.beyond[id(commune)] is not None else len(self.book.run)
        return self.book.run[k - 1]

    def ends(self, run: list) -> None:
        """Field 522 of a commune and its localities: the last entry of the commune's data."""
        b, at = self.book, {id(r): k for k, r in enumerate(run)}
        for commune in self.communes:
            beyond = self.beyond[id(commune)]
            last = run[at[id(beyond)] - 1 if beyond is not None else -1]
            to = _To(last, last.items[-1] if last.items else None)
            for t in [commune] + commune.locals:
                b.set(t.record, 522, 0, to)

    def finish(self) -> tuple:
        """({block: bytes} that changed, ``Session.finish``'s map of the old entries)."""
        run = self.book.order()
        self.ends(run)
        self.count["blocks_used"] = self.book.pack(run)
        self.count["records"] = len(run)
        return self.s.finish()


# -- checking a result -------------------------------------------------------------------------

def street_faults(s: Session, found: list, called: dict) -> list:
    """[(what, record)] where a country's streets break the rules that the original's follow
    (V19's Lithuania, Latvia, Luxembourg and Slovakia without exception; Estonia has 4 and
    Slovenia 88 records in two sets):

    * a street record is in one locality's set at most;
    * where a street name leads to a set of places, a record that a locality has stands
      there under the locality's name, and not under the commune's;
    * a street name never leads to a group with items.

    ``found``: the country's communes (``lit_update.communes``), ``called``: {id(place): its names}."""
    out = []
    for c in found:
        if not c.usable:
            continue
        town = called.get(id(c.record), ())
        whose = {rid: called.get(id(c.localities[at[0]][0]), ()) for rid, at in c.sets_of.items() if at}
        for _, _, item, records in c.names:
            for r in records:
                if len(c.sets_of.get(id(r), ())) > 1:
                    out.append(("a street record in the sets of two localities", r))
            head = s.hit(item[-1].value)[0] if s.inside(item[-1].value) else None
            if head is None or head.type not in (GROUP, SET, INDEX):
                continue
            if head.type == GROUP:
                if head.items:
                    out.append(("a street name that leads to a group with items", head))
                continue
            under = defaultdict(set)            # id(record) -> the names it stands under
            lst = PagedList(s, item[-1].value)
            for text, _, it in lst.entries():
                for r in c._records(it[-1].value):
                    under[id(r)].add(text)
            for r in records:
                names = whose.get(id(r))
                if names is not None and not under[id(r)] & set(names):
                    out.append(("a locality's street that the set of its name does not have there", r))
                elif names is not None and under[id(r)] & set(town) - set(names):
                    out.append(("a locality's street under the commune's name", r))
    return out


def check_places(lit, first: int, last: int, atlas: Atlas, faults: int = 0) -> dict:
    """Read a result back: every list of the country's places, centres and streets is laid
    out by ``layout`` and in order without a name twice; a place's record names the item of
    the town list, or of the list of its name, that leads to it; a commune's localities
    are a ring in the order of their names, each inside the commune's box and with its
    centre in the commune's list, and field 522 is the last entry of their records; the
    streets of the localities follow ``street_faults``, but for as many ``faults`` as the
    original has; every settlement is found by its name. Raises ``LitError``; returns counts."""
    b = Book(lit, first, last)
    s, count, found = b.s, Counter(), communes(b.s)
    country = b.run[0]

    def need(ok: bool, what: str, r) -> None:
        if not ok:
            raise LitError("%s (entry %d:%d)" % ((what,) + b.home.get(id(r), (first, 0))))

    def read_list(ref, owner, kind: int = PAGE) -> list:
        """[(name, item)] of a list that must follow the rules."""
        lst = PagedList(s, ref)
        entries = lst.entries()
        keys = [s.key(e[0]) for e in entries]
        need(lst.kind == kind and lst.simple(), "a list of another form", lst.head)
        need(all(x < y for x, y in zip(keys, keys[1:])), "a list out of order", lst.head)
        need(b.laid_out(lst) and lst.index_matches(), "a list not laid out by the rule", lst.head)
        need(s.hit(lst.head.get(102)) == owner and lst.head.get(56) == 1, "a list with another owner", lst.head)
        count["largest_list"] = max(count["largest_list"], len(entries))
        count["lists"] += 1
        return [(text, item) for text, _, item in entries]
    # the town list: every place by its names
    names, item_of, places = defaultdict(list), {}, set()
    for text, item in read_list(country.get(54, 4), (country, None)):
        r, _ = s.hit(item[-1].value)
        if r.type == TOWN:
            these = [(item, r)]
        else:
            top = s.hit(PagedList(s, item[-1].value).head.get(102))
            need(top[1] is item, "the list of a name does not belong to it", r)
            these = [(it, s.hit(it[-1].value)[0]) for _, it in read_list(item[-1].value, top)]
        for it, r in these:
            need(r.type == TOWN, "a name of the town list leads to no place", r)
            names[text].append(r)
            item_of[id(it)] = r
            places.add(id(r))
    count["town_names"], count["places"] = len(names), len(places)
    called = defaultdict(set)
    for text, towns in names.items():
        for r in towns:
            called[id(r)].add(text)
    broken = street_faults(s, found, called)
    if len(broken) > faults:
        need(False, "%d of the original's rules for streets are broken, the first by %s"
             % (len(broken), broken[0][0]), broken[0][1])
    grid = lambda r: 1 << s.blocks[s.where[id(r)]].shift

    def box(r) -> tuple:
        return b.native(r, r.get(62)) + b.native(r, r.get(61))
    starts = [k for k, r in enumerate(b.run) if r.type == TOWN] + [len(b.run)]
    for n, k in enumerate(starts[:-1]):
        r = b.run[k]
        for sub in (7, 6, 3):                   # its lists stand between it and the next place
            ref = r.get(54, sub)
            need(not ref or k < b.at[id(s.hit(ref)[0])] < starts[n + 1], "a place's list among another's records", r)
        need(item_of.get(id(s.hit(r.get(102))[1])) is r, "a place that its own name does not lead to", r)
        x0, y0, x1, y1 = box(r)
        if r.get(34) is not None:
            x, y = b.native(r, r.get(34))
            need(x0 <= x <= x1 and y0 <= y <= y1, "a place outside its box", r)
        if r.get(54, 7):                        # (so for all places of five countries of V19)
            ends = PagedList(s, r.get(54, 7)).pages
            ends = ends[-1:] + [PagedList(s, it[-1].value).pages[-1] for p in ends for it in p.items
                                if s.inside(it[-1].value) and s.hit(it[-1].value)[0].type in (SET, INDEX)]
            end = max(ends, key=lambda p: b.at[id(p)])
            need(s.hit(r.get(42, 7)) == (end, end.items[-1]), "field 42.7 is not the end of a place's last set", r)
        if r.get(57) != 1:
            continue
        # the commune's localities, its centres, its last entry
        end = b.at[id(s.hit(r.get(522))[0])]
        last_one = b.run[end]
        need(s.hit(r.get(522)) == (last_one, last_one.items[-1] if last_one.items else None), "field 522 is not an entry's end", r)
        after = b.run[end + 1] if end + 1 < len(b.run) else None
        need(after is None or after.type != TOWN or after.get(57) == 1, "a commune's data go on", r)
        ring, ref = [], r.get(521)
        while ref and not any(s.hit(ref)[0] is x for x in ring[:1]):
            ring.append(s.hit(ref)[0])
            ref = ring[-1].get(520)
        need(ring == [x for x in b.run[k + 1:end + 1] if x.type == TOWN], "a commune's localities are not its ring", r)
        centres = set()
        if r.get(54, 6):
            centres = {s.hit(it[-1].value)[0].get(533) for _, it in read_list(r.get(54, 6), (r, None))}
        if r.get(54, 7) and s.hit(r.get(54, 7))[0].type in (PAGE, INDEX):
            lst = PagedList(s, r.get(54, 7))
            need(not lst.simple() or b.laid_out(lst), "a street list not laid out by the rule", r)
        for x in ring:
            need(s.hit(x.get(521))[0] is r and x.get(522) == r.get(522), "a locality of another commune", x)
            a, step = box(x), max(grid(r), grid(x))
            need(x0 - step <= a[0] and y0 - step <= a[1] and a[2] <= x1 + step and a[3] <= y1 + step,
                 "a locality outside its commune's box", x)
            if x.get(54, 6):
                own = [s.hit(it[-1].value)[0] for _, it in read_list(x.get(54, 6), (x, None))]
                need(all(c.get(533) in centres for c in own), "a centre that the commune does not list", x)
                count["localities_with_a_centre"] += 1
            if x.get(54, 7):
                read_list(x.get(54, 7), (x, None), SET)
            else:
                count["localities_without_streets"] += 1
    # the settlements, as the unit finds them
    metres, aside = [], defaultdict(list)       # name -> the places that have it with their commune in brackets
    for text, towns in names.items():
        if text.endswith(")") and " (" in text:
            aside[text[:text.index(" (")]] += towns
    for st in atlas.settlements:
        near = []
        for r in names.get(st.name, []) + aside.get(st.name, []):
            if r.get(54, 6):
                for text, _, it in PagedList(s, r.get(54, 6)).entries():
                    if r.get(57) != 1 or text == st.name or text.startswith(st.name + " ("):
                        c = s.hit(it[-1].value)[0]
                        near.append(distance_m(b.native(c, c.get(34)), st.point))
        if not near or min(near) > SAME_M:
            raise LitError("the settlement %s at %s is not found" % (st.name, st.point))
        metres.append(min(near))
    count["settlements_found"] = len(metres)
    for limit in (100, 300, 1000):
        count["settlements_within_%d_m" % limit] = sum(1 for d in metres if d <= limit)
    return dict(count)


def enter(lit, first: int, last: int, settled: tuple, incoming: dict, report: dict, tell=None) -> tuple:
    """The country in blocks ``first`` ... ``last`` of ``lit`` with the settlements and the
    addresses ``settled`` (``read``) in it: ({block: bytes} of all that differs from ``lit``,
    counts). ``report``: a ``build_group`` report with the built roads; ``incoming``:
    ``lit_country.incoming_index``, brought up to a new numbering in place; ``tell``: as for
    ``lit_update.lit_for_tiles``."""
    from .lit_move import block_count, check_relocated, empty_block, relocate, trim, without_blocks
    from .lit_update import Patched, check_update, patch_outside
    from .lit_writer import encode_block
    atlas, homes = settled
    roads, ordinary = Roads(), Roads()
    for v in report.values():
        if isinstance(v, dict) and "roads" in v:
            roads.extend(v["roads"])
            ordinary.extend(road for road in v["roads"] if not (road[4] and road[4].get("highway") in FAST))
    sizes = [size for _, size in lit.blocks()]
    # generous: what stays empty is cut off at the end (``trim``)
    need = sum(sizes[first:last + 1]) + 250 * len(atlas.settlements) + 5 * len(homes.points)
    extra = max(0, need // (max(sizes) - 4 * MARGIN) + 8 - (last - first + 1))
    if last == block_count(lit) - 1:            # it is at the end of the file: more empty blocks follow
        tail, schema = lit.decode_block(last), lit.schema()
        moved = {last + 1 + k: encode_block(schema, empty_block(tail, last + 1 + k)) for k in range(extra)}
        last += extra
    else:
        moved, (at, end), now = relocate(lit, first, last, extra, incoming)
        check_relocated(lit, first, last, at, moved)
        first, last = at, end
        incoming.clear()
        incoming.update(now)
    there, count = Patched(lit, moved), Counter()
    stage = Stage(there, first, last, atlas, roads, ordinary, count)
    stage.match()
    stage.add()
    stage.town_names()
    stage.streets(homes, tell)
    stage.centres()
    stage.families()
    new, remap = stage.finish()
    faults = stage.faults
    del stage
    sources = set()
    for b in remap:
        sources |= set(incoming.get(b, ()))
    new.update(patch_outside(there, remap, {b for b in sources if not first <= b <= last}))
    stats = dict(count, check=check_update(there, first, last, new, remap))
    last = trim(lit, first, last, moved, new)
    without_blocks(incoming, last + 1)
    there = Patched(Patched(lit, moved), new)
    stats.update(places=check_places(there, first, last, atlas, faults), blocks=[first, last], renumbered=remap,
                 country_bytes=sum(size for _, size in there.blocks()[first:last + 1]),
                 largest_block=max(len(data) for data in new.values()))
    return {**moved, **new}, stats
