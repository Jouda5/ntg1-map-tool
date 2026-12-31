"""Attribute words for links from OpenStreetMap (ROADMAP M5).

The inverse of ``link_attributes.decode``: from a model link (``model.Link``) and its OSM
tags, the expanded attribute word and pair words a disc link would carry
(docs/ATTRIBUTES.md, docs/XAC-ROUTING.md):

| Bits | From |
|---|---|
| 2-0 routing class | OSM road type and access (``routing_class``); 0 most important .. 7 |
| 4-3 direction | the link's direction (relative to its stored from -> to) |
| 7-5 speed category - 1 | the link's speed category (``maxspeed`` or the class default) |
| 10 ramp, 12 not controlled access, 13 dual carriageway | link fields |
| 16 carries both directions | two-way, or one carriageway of a dual road |
| 17 multi-lane | ``lanes`` >= 3 (both directions) |
| 19 high-speed | ``maxspeed`` >= 110 |
| 30 pair words | roundabout (word 0 bit 8), tunnel (11), bridge (10), unpaved (1), ramp (word 1 bit 7) |
| 29 list | road numbers; only when the caller supplies list words |
| 25, 24, 11, 9, 8 and the rest | the most common value on disc links of the same kind (``Templates``) |

Two ways to use it:

* ``Templates.learn(rows)`` from links of the disc matched to OSM (``osm_match``), then
  ``encode(link, tags, templates)`` for a new road;
* ``inherit(word, pair, link, tags)`` for an OSM road that matches a road of the disc:
  keep the disc's word and change only what OSM states explicitly (one-way, maxspeed),
  and make a main road OSM leaves two-way two-way (``two_way_main_road``).

The routing class drives the router (docs/XAC-ROUTING.md), so ``routing_class`` follows
the measured distribution per OSM road type (motorway 0, trunk 1, primary 2, secondary 3,
tertiary and local roads 4, restricted 6, steps and pedestrian 7).
"""
from __future__ import annotations

import collections
import math
import re
from dataclasses import dataclass, field
from typing import Optional

from .model import PEDESTRIAN

DIRECTION_BITS = {"both": 0, "forward": 0x08, "backward": 0x10, "closed": 0x18}
SET_BY_FIELDS = 0x7 | 0x18 | 0xE0 | 0x400 | 0x1000 | 0x2000 | 0x10000 | 0x20000 | 0x80000 | 0x40000000 | 0x20000000

ROUTING_CLASS = {
    "motorway": 0, "motorway_link": 1, "trunk": 1, "trunk_link": 1,
    "primary": 2, "primary_link": 2, "secondary": 3, "secondary_link": 3,
    "tertiary": 4, "tertiary_link": 4, "unclassified": 4, "residential": 4, "living_street": 4,
    "service": 6, "track": 6, "road": 4,
    "pedestrian": 6, "footway": 6, "path": 6, "cycleway": 6, "bridleway": 6, "steps": 7,
}
RESTRICTED = ("private", "no", "destination")
CLOSED_CLASS = 6            # the disc's classes 6 and 7: restricted roads, roads being built
# A service road or a track that the disc does not have: a restricted local road, slow.
# The disc's own (57 % of its links under paved tracks are class 4 at 71-90 km/h) keep
# their word through ``inherit``; a new one must not become a short cut through fields
# and yards, for the router or for the long-distance levels.
MINOR, MINOR_CLASS, MINOR_SPEED = ("service", "track"), 6, 7


def _kmh(tags: dict) -> Optional[int]:
    m = re.match(r"(\d+)", (tags or {}).get("maxspeed", ""))
    return int(m.group(1)) if m else None


def _lanes(tags: dict) -> Optional[int]:
    try:
        return int((tags or {}).get("lanes", ""))
    except ValueError:
        return None


def restricted(tags: dict) -> bool:
    tags = tags or {}
    return tags.get("access") in RESTRICTED or tags.get("motor_vehicle") in RESTRICTED


def open_to_cars(tags: dict) -> bool:
    """Whether OSM lets cars use the road: not a footway, path, pedestrian street or the
    like (``model_osm`` makes those closed links), and no access restriction."""
    from .model_osm import FUNCTIONAL_CLASS
    return FUNCTIONAL_CLASS.get((tags or {}).get("highway")) not in (None, PEDESTRIAN) and not restricted(tags)


def routing_class(tags: dict) -> int:
    hw = (tags or {}).get("highway", "road")
    cls = ROUTING_CLASS.get(hw, 4)
    if restricted(tags):                # also a motorway OSM closes: a section not yet opened
        cls = max(cls, CLOSED_CLASS)
    return cls


def _kind(link, tags: dict) -> tuple:
    """What a template is chosen by."""
    direction = "closed" if link.direction == "closed" else ("both" if link.direction == "both" else "oneway")
    return (routing_class(tags), direction, bool(link.ramp), bool(link.roundabout), bool(link.tunnel),
            bool(link.bridge), bool(link.unpaved), bool(link.controlled_access), bool(link.dual_carriageway))


def field_bits(link, tags: dict, cls: Optional[int] = None) -> int:
    """The bits set from the link's fields (all of ``SET_BY_FIELDS`` except 29 and 30)."""
    cls = routing_class(tags) if cls is None else cls
    w = cls | DIRECTION_BITS[link.direction] | ((max(1, min(8, link.speed_category)) - 1) << 5)
    if link.ramp:
        w |= 0x400
    if not link.controlled_access:
        w |= 0x1000
    if link.dual_carriageway:
        w |= 0x2000
    if link.direction == "both" or link.dual_carriageway:
        w |= 0x10000
    lanes = _lanes(tags)
    if lanes is not None and lanes >= 3:
        w |= 0x20000
    kmh = _kmh(tags)
    if kmh is not None and kmh >= 110:
        w |= 0x80000
    return w


def pair_words(link, template: Optional[tuple] = None, cls: int = CLOSED_CLASS) -> tuple:
    """Pair words (without continuation bits) for a link that needs them, else ().
    ``cls``: the link's routing class. Bit 1 of word 0 (unpaved) is on links of class 6
    alone on V19 (Czechia: 20,118 of 20,118; harkis123 counted 342,611 of 342,611 in every
    14th tile): an unpaved public road has no mark of its own. Bit 2 of word 0 (pedestrian
    zone) is on links closed to cars alone (Czechia 7,846 of 7,846)."""
    unpaved = link.unpaved and cls == CLOSED_CLASS
    if not (link.roundabout or link.tunnel or link.bridge or unpaved or link.ramp):
        return ()
    w0, w1 = (template or (0, 0))
    w0 &= ~(0x100 | 0x800 | 0x400 | 0x2 | (0 if link.direction == "closed" else 0x4)) & 0x7FFF
    w1 &= ~0x80 & 0x7FFF
    w0 |= (0x100 if link.roundabout else 0) | (0x800 if link.tunnel else 0) | \
        (0x400 if link.bridge else 0) | (0x2 if unpaved else 0)
    w1 |= 0x80 if link.ramp else 0
    return (w0, w1)


def _road(tags: dict) -> tuple:
    tags = tags or {}
    return (tags.get("highway", "road"), restricted(tags), "ref" in tags)


@dataclass
class Templates:
    """Learned from disc links matched to OSM: the most common routing class and speed
    category per OSM road type (with access and route number), and the most common
    remaining bits and pair words per kind of link.

    Class and speed are not learned from a link ``far_below`` the OSM road. In a tile
    whose only motorway in OSM was opened after 2017, the disc links under it are the
    class-6 roads of the building site, and every new motorway piece there was coded
    class 6 (Czechia v6: D11 north of Hradec Kralove, D55 at Otrokovice, 19 km, and the
    motorways around them cut off; docs/LONG-ROUTES.md)."""
    classes: dict = field(default_factory=dict)     # (highway, restricted, has ref) -> class
    speeds: dict = field(default_factory=dict)      # (highway, restricted, has ref, oneway) -> category
    words: dict = field(default_factory=dict)       # kind -> bits outside SET_BY_FIELDS
    pairs: dict = field(default_factory=dict)       # kind -> pair words
    by_class: dict = field(default_factory=dict)    # routing class -> bits (fallback)

    @staticmethod
    def learn(rows) -> "Templates":
        """``rows``: (model link from the OSM tags, tags, disc word, disc pair words)."""
        classes, speeds, words, pairs, by_class = (collections.defaultdict(collections.Counter)
                                                   for _ in range(5))
        for link, tags, word, pair in rows:
            road = _road(tags)
            # a disc link far below OSM's main road is not that road in 2017 (the track
            # along a motorway being built): it says nothing of the road type
            if not far_below(tags, word & 7):
                classes[road][word & 7] += 1
                if _kmh(tags) is None:
                    speeds[road + (link.direction,)][((word >> 5) & 7) + 1] += 1
            k = (word & 7,) + _kind(link, tags)[1:]
            rest = word & ~SET_BY_FIELDS
            words[k][rest] += 1
            by_class[word & 7][rest] += 1
            # a link without pair words counts as well: else the few that have them speak for
            # all (harkis123, #10: in Lithuania 25,000 new unpaved roads were marked as roads
            # of rest areas, bit 13 of word 1, and 17,000 tracks as pedestrian, bit 2 of word 0)
            pairs[k][tuple([w & 0x7FFF for w in pair]) if pair else (0, 0)] += 1
        t = Templates()
        top = lambda d: {k: c.most_common(1)[0][0] for k, c in d.items()}
        t.classes, t.speeds, t.words, t.pairs, t.by_class = map(top, (classes, speeds, words, pairs, by_class))
        return t

    def routing_class(self, tags: dict) -> int:
        if (tags or {}).get("highway") in MINOR:
            return MINOR_CLASS
        return self.classes.get(_road(tags), routing_class(tags))

    def speed_category(self, link, tags: dict) -> int:
        if _kmh(tags) is not None:
            return link.speed_category
        if (tags or {}).get("highway") in MINOR:
            return MINOR_SPEED
        return self.speeds.get(_road(tags) + (link.direction,), link.speed_category)


def encode(link, tags: dict, templates: Optional[Templates] = None, lst: tuple = (), cls: Optional[int] = None) -> tuple:
    """(attribute word, pair words, list words) for a new road. ``cls``: its routing class,
    when the caller knows better than the tags (``even_classes``)."""
    k = _kind(link, tags)
    if cls is not None:
        k = (cls,) + k[1:]
    rest = 0
    if templates:
        k = (templates.routing_class(tags) if cls is None else cls,) + k[1:]
        rest = templates.words.get(k, templates.by_class.get(k[0], 0))
        speed = templates.speed_category(link, tags)
        if speed != link.speed_category:
            import copy
            link = copy.copy(link)
            link.speed_category = speed
    # bit 11 with 12 makes a car park's road (kind 6): V19 has it on classes 5 and 6 alone, and
    # never kind 7 (Czechia: 1,145 links of kind 6, none of them above class 5; harkis123, #10)
    car_park = 0x800 if k[0] < CLOSED_CLASS - 1 or link.ramp else 0       # bit 11 not taken
    word = field_bits(link, tags, k[0]) | (rest & ~(SET_BY_FIELDS | car_park))
    pair = pair_words(link, templates.pairs.get(k) if templates else None, k[0])
    if pair:
        word |= 0x40000000
    if lst:
        word |= 0x20000000
    return word, pair, tuple(lst)


def main_road_class(tags: dict) -> Optional[int]:
    """The routing class OSM's road type stands for, for the main roads (motorway to
    tertiary and their links); None for streets, service roads and tracks."""
    kind = (tags or {}).get("highway", "")
    if kind.split("_")[0] in ("motorway", "trunk", "primary", "secondary", "tertiary"):
        return ROUTING_CLASS.get(kind)
    return None


def far_below(tags: dict, cls: int) -> bool:
    """Whether a disc link of routing class ``cls`` is far below the main road OSM has
    (motorway to tertiary and their slip roads): a restricted link (class 6 or 7) where
    OSM restricts nothing, or, slip roads apart, a link two or more classes below a
    motorway, trunk or primary road. A road OSM restricts is never far below."""
    main = main_road_class(tags)
    if main is None or restricted(tags):
        return False
    if cls >= CLOSED_CLASS:
        return True
    return not str(tags.get("highway", "")).endswith("_link") and main <= 2 and cls >= main + 2


def road_numbers(tags: dict) -> tuple:
    """The road numbers of a way ("N 7;E 421" -> ("N7", "E421")); none for a ramp, whose
    class is its own."""
    tags = tags or {}
    if str(tags.get("highway", "")).endswith("_link"):
        return ()
    return tuple(p.replace(" ", "").upper() for p in (tags.get("ref") or "").split(";") if p.strip())


def even_classes(pieces: dict) -> dict:
    """The routing class of the pieces of numbered roads that have no class from the disc.

    ``pieces``: {id: (node a, node b, length, class or None, road numbers)}; the class is
    None for a piece whose class would come from a template (no disc road under it, none
    on its OSM way). Such a piece takes the class of the nearest piece of the same road
    number that has one, measured along that road (of two equally near, the more
    important class); a piece that no such piece is joined
    to takes the class most of the road's length has in the tile; a road number without
    any classed piece is left out of the result (the template stands). A piece with
    several numbers takes the most important class they give.

    Without this the class changes back and forth along a road wherever OSM has a piece
    the disc lacks (a new roundabout, a rebuilt junction, a bypass), and a level of the
    router that leaves the lower class out loses the road there."""
    import heapq
    import itertools
    by_number = collections.defaultdict(list)
    for i, (a, b, length, cls, numbers) in pieces.items():
        for r in numbers:
            by_number[r].append(i)
    found = collections.defaultdict(list)           # piece -> classes, one per road number
    for r, ids in by_number.items():
        if all(pieces[i][3] is not None for i in ids) or all(pieces[i][3] is None for i in ids):
            continue
        at = collections.defaultdict(list)
        usual = collections.Counter()
        for i in ids:
            at[pieces[i][0]].append(i)
            at[pieces[i][1]].append(i)
            if pieces[i][3] is not None:
                usual[pieces[i][3]] += pieces[i][2]
        best = {}                                   # unclassed piece -> class of the nearest classed one
        order = itertools.count()                   # equally near: the more important class
        heap = [(0.0, pieces[i][3], next(order), i) for i in ids if pieces[i][3] is not None]
        heapq.heapify(heap)
        done = set()
        while heap:
            dist, cls, _, i = heapq.heappop(heap)
            if i in done:
                continue
            done.add(i)
            if pieces[i][3] is None:
                best[i] = cls
            for n in pieces[i][:2]:
                for j in at[n]:
                    if j not in done and pieces[j][3] is None:
                        heapq.heappush(heap, (dist + pieces[j][2], cls, next(order), j))
        common = usual.most_common(1)[0][0]
        for i in ids:
            if pieces[i][3] is None:
                found[i].append(best.get(i, common))
    return {i: min(classes) for i, classes in found.items()}


BRIDGE_M = 2000.0           # the longest gap in a class network that is closed over pieces without a disc class
SHORT_GAP_M = 300.0         # ... and over any pieces (a piece that took a wrong disc road's class)
LEVELS = (0, 1, 2, 3)       # the classes whose networks the router's levels use


def connect_classes(pieces: dict, anchors=(), bridge: float = BRIDGE_M, short_gap: float = SHORT_GAP_M) -> dict:
    """Routing classes that make the network of every class one piece again.

    On the disc the links of class <= k form one connected network for every k (Luxembourg:
    1, 2, 1 and 1 pieces for k = 0..3): the router's level k uses only those links. Tiles
    from OSM break that wherever a piece gets another class than the road it belongs to:
    from its tags, where it has no disc road under it, or from a wrong disc road (a
    crossing street, a parallel service road).

    ``pieces``: {id: (node a, node b, length, class, fixed[, main])}; ``fixed``: the class
    is that of the disc road under the piece; ``main``: the class the piece's OSM tags
    give a main road (``main_road_class``), else None. ``anchors``: nodes where the
    network goes on outside (border nodes). For k = 0..3 in turn, every part of the class
    <= k network that neither holds an anchor nor is the largest

    * is joined to the rest of that network over the shortest way of lower pieces, which
      rise to k: a way of pieces that are not fixed, up to ``bridge`` long (length units),
      else any way up to ``short_gap``;
    * else sinks by one class, and is looked at again one level down: a road is as
      important as the network it joins.

    A part that does hold an anchor may be the network coming in from another tile, so it
    never sinks; it is joined to the rest only over a way up to ``short_gap`` whose pieces
    OSM itself has as main roads of at most one class below k (the same road with a piece
    of another class in it, not two roads with a side street between them).

    Returns {id: new class} for the pieces that change."""
    import heapq
    import itertools
    cls = {i: p[3] for i, p in pieces.items()}
    at = collections.defaultdict(list)
    for i, piece in pieces.items():
        at[piece[0]].append(i)
        at[piece[1]].append(i)
    anchors = set(anchors)

    def components(k):
        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for i, c in cls.items():
            if c <= k:
                parent[find(pieces[i][0])] = find(pieces[i][1])
        groups = collections.defaultdict(list)
        for i, c in cls.items():
            if c <= k:
                groups[find(pieces[i][0])].append(i)
        return list(groups.values())

    def loose(groups):
        """The groups that are not the network: without an anchor, and not the largest."""
        size = [sum(pieces[i][2] for i in g) for g in groups]
        keep = {n for n, g in enumerate(groups) if any(x in anchors for i in g for x in pieces[i][:2])}
        if groups:
            keep.add(max(range(len(groups)), key=lambda n: size[n]))
        return sorted((n for n in range(len(groups)) if n not in keep), key=lambda n: size[n])

    def way_out(k, g, others, limit, any_piece, main_only=False):
        """The pieces of the shortest way from group ``g`` to another part of the network."""
        own = {x for i in g for x in pieces[i][:2]}
        order = itertools.count()
        heap = [(0.0, next(order), x, None) for x in own]
        came = {}
        while heap:
            dist, _, node, by = heapq.heappop(heap)
            if node in came:
                continue
            came[node] = by
            if node in others:
                path = []
                while came[node] is not None:
                    i, node = came[node]
                    path.append(i)
                return path
            for i in at[node]:
                if cls[i] <= k or (pieces[i][4] and not any_piece):
                    continue
                if main_only and (len(pieces[i]) < 6 or pieces[i][5] is None or pieces[i][5] > k + 1):
                    continue
                nxt = pieces[i][1] if pieces[i][0] == node else pieces[i][0]
                if nxt not in came and dist + pieces[i][2] <= limit:
                    heapq.heappush(heap, (dist + pieces[i][2], next(order), nxt, (i, node)))
        return None

    for k in LEVELS:
        tried = set()
        while True:                     # close gaps, the smallest part first; then look again
            groups = components(k)
            todo = [n for n in loose(groups) if min(groups[n], key=str) not in tried]
            if not todo:
                break
            g = groups[todo[0]]
            tried.add(min(g, key=str))
            others = {x for n, h in enumerate(groups) if n != todo[0] for i in h for x in pieces[i][:2]}
            path = way_out(k, g, others, bridge, False) or way_out(k, g, others, short_gap, True)
            for i in path or ():
                cls[i] = k
        groups = components(k)
        for n in loose(groups):         # what is still apart sinks a class
            for i in groups[n]:
                cls[i] = k + 1
        tried = set()
        while True:                     # parts that go on outside: a short gap in a main road
            groups = components(k)
            size = [sum(pieces[i][2] for i in g) for g in groups]
            todo = sorted((n for n in range(len(groups)) if min(groups[n], key=str) not in tried), key=lambda n: size[n])[:-1]
            if not todo:
                break
            g = groups[todo[0]]
            tried.add(min(g, key=str))
            others = {x for n, h in enumerate(groups) if n != todo[0] for i in h for x in pieces[i][:2]}
            for i in way_out(k, g, others, short_gap, True, True) or ():
                cls[i] = k
    return {i: c for i, c in cls.items() if c != pieces[i][3]}


RISE_SHARE = 0.5            # a part of a class network may raise a way to the rest up to this share of its own length
RISE_FLOOR_M = 300.0        # ... or this much, whichever is more
RISE_MOST_M = 40000.0       # ... and never more than this
SINK_SHARE = 0.1            # a part that cannot be joined sinks when it is at most this share of the core's length
RISE_OWN = 0.05             # what a metre costs on a road that is of the level's class by OSM's type
RISE_ROUNDS = 400
SHORT_JOIN_M = 3000.0      # a way of lower main roads up to this long between two places of a class network ...
DETOUR_TIMES = 10.0         # ... rises to its class where the network's own way is this many times longer ...
DETOUR_FLOOR_M = 30000.0    # ... and longer by at least this much, one-way rules aside and ...
DETOUR_HOP_M = 150.0        # ... places of the network this near each other joined (two carriageways)
THROUGH = "through"         # connect_directed(directed=): one-direction short joins of one-way pieces only ...
THROUGH_TURN = math.radians(30)     # ... where the roads of the network come in and go on within this of their heading


class _Reached:
    """What ``connect_directed``'s ``reach`` gives, over the arrays of the compiled one:
    as the cost of a node (``get``; infinity where no way is) or as the link and the node
    it was reached from (``in``, ``[]``)."""
    __slots__ = ("cost", "piece", "node")

    def __init__(self, cost, piece, node):
        self.cost, self.piece, self.node = cost, piece, node

    def get(self, x, default):
        return self.cost[x]

    def __contains__(self, x):
        return self.piece[x] >= 0

    def __getitem__(self, x):
        return self.piece[x], self.node[x]


def connect_directed(pieces: dict, anchors=(), levels=LEVELS, report: Optional[dict] = None, share: float = RISE_SHARE,
                     floor: float = RISE_FLOOR_M, most: float = RISE_MOST_M, sink_share: float = SINK_SHARE,
                     own: float = RISE_OWN, compiled: Optional[bool] = None, landings=(), short: float = SHORT_JOIN_M,
                     detour: float = DETOUR_TIMES, detour_floor: float = DETOUR_FLOOR_M,
                     hop: float = DETOUR_HOP_M, directed=THROUGH) -> dict:
    """Routing classes that make the network of every class one piece **in the direction
    of travel**: from any link of class <= k every other is reached over links of class
    <= k, one-ways respected.

    The disc has this (Czechia's class-0 links of level 1: one strongly connected piece),
    and the router's level k drives only those links: a motorway whose slip roads have a
    lower class cannot be entered or left at level 0 although ``connect_classes`` finds
    its network in one piece (docs/LONG-ROUTES.md, the Brno route of ``czechia-osm`` v6).
    Meant for all the tiles of a build together, their nodes joined at the border pairs.

    ``pieces``: {id: (node a, node b, length, class, travel, main[, place a, place b[, a ferry]])}; ``travel``: 0 both
    ways, 1 a -> b, -1 b -> a, 2 closed; ``main``: the class OSM's tags give a main road
    (``main_road_class``), else None. ``anchors``: nodes where the network goes on
    outside, {node: outside place} (or just the nodes, each with a place of its own). The
    anchors of one place lead to and from it: the two carriageways of a motorway at a
    border crossing turn into each other abroad. Two places are not joined: a road that
    can only be left through one crossing and re-entered through another is not driven
    (the D3 on the first build with this rule; on a disc of one region the other side is
    not there at all). ``landings``: [(class, nodes)], the places where a ferry of that
    routing class landed on the old disc, each with the nodes of the roads near it.

    For k = 0..3 in turn: the core is the largest strongly connected part of the class
    <= k links. A link outside it is stranded. Each part of stranded links (joined to each
    other, not through the core) looks for the cheapest way from the core to one of its
    links and back, over pieces of lower classes, which rise to k; length counts
    ``own`` times for a road that is of class k or better by OSM's type (a motorway at
    k = 0: it belongs to that network, and a stretch of it with a lower class is a gap
    in it, however short the part beyond), once for a main road one class below k, twice
    for other main roads, four times for the rest. The way may cost up to ``share`` of
    the part's own length (at least ``floor``, at most ``most``). That repeats until
    nothing more is joined. A part
    still stranded then sinks by one class and is looked at again one level down (a road
    is as important as the network it joins), unless it leads outside or is longer than
    ``sink_share`` of the core (a core that small is not the network). The network of an
    island leads outside by its ferry, which is not among the pieces: at each level from the
    ferry's class on, the longest stranded part with a node at a landing counts as leading
    outside, unless the core itself has a node there (the mainland's side of the ferry).
    Where the ferries are among the pieces (a seventh entry of a piece, true for a
    ferry), the core may be at an island's landing by sea alone, with a stub of road at
    the quay: then the core has a node there only as far as its roads go without the
    ferries, and the stranded part stays where it has more road than that. A ferry's
    length is not a part's.

    Joined is not near: a network that is one piece may still go round the world between
    two of its places that a short main road joins. Last at each level, a way of main roads
    of lower classes up to ``short`` long from a place of the core to another rises to k
    where the core's own way between them is more than ``detour`` times as long and longer
    by ``detour_floor`` (``short_joins``). That way is measured with the one-way rules aside
    and places of one-way pieces up to ``hop`` apart joined (where pieces give their ends'
    places: ``pieces`` values (..., main, place a, place b)): the two carriageways of a
    motorway are not far apart because a U-turn is, but a two-way road beside a motorway
    is (the old road at Preseka runs along the A2). V19's level 3 has 14 such short ways at
    class 0 in its whole region of eastern Europe, the western Balkans of an OSM build 90. At Preseka 0.3 km of road R2246 between the old
    road from Kicevo and the A2's north end was class 3, and class 0 alone went 532 km
    round through Albania; in Bacau 500 m of the town's main road left a class-0 loop of
    1,059 km (docs/LONG-ROUTES.md, Dec 28). ``short`` 0 leaves this out.

    The network that is near both ways may still be far one way: in Bacau DN2 runs as two
    one-way streets, and 51 m and 69 m of the northbound one were class 2, so class 0 went
    878 km round for 1 km north and 1 km back. ``directed`` "through" (THROUGH) raises too
    a way of one-way pieces that the core goes over the bound as driven but comes back
    within it, where roads of the core come into the way and go on from it within
    THROUGH_TURN of its heading: a few metres of one carriageway or one-way street at a
    lower class, not a junction's slip road that turns off. ``directed`` True raises every
    such way, slip roads too: in Czechia 182 ways, 105 at class 0, where V19's level 3 of
    eastern Europe has 78 (junctions it lives with); "through" raised 9 in Czechia, 5 in
    Lithuania and Latvia and 25 in Romania. False leaves it out.

    Returns {id: new class} for the pieces that change; ``report`` gets per level the
    pieces raised and sunk, those raised as short joins (``short``) and the stranded parts left (``left``: (length, a piece's id,
    leads outside) each).

    The three passes over the whole network (``core_of``, ``reach``, ``stranded_parts``)
    run in the compiled library when it has them (``native.class_network``,
    ``class_network.c``), with the same result link for link; ``compiled`` False keeps
    them in Python (the reference; tests), True demands the library."""
    import heapq
    index = {}                                      # node or outside place -> number
    anchors = anchors if isinstance(anchors, dict) else {x: x for x in anchors}
    ids = list(pieces)
    ends, length, cls, main, place, ferry = [], [], [], [], {}, []
    for i in ids:
        p = pieces[i]
        ends.append(tuple(index.setdefault(("outside", anchors[x]) if x in anchors else ("node", x), len(index))
                          for x in p[:2]))
        length.append(float(p[2]))
        cls.append(p[3])
        main.append(p[5] if len(p) > 5 else None)
        if len(p) > 7:
            for x, xy in zip(ends[-1], p[6:8]):
                if xy is not None:
                    place.setdefault(x, xy)
        ferry.append(len(p) > 8 and bool(p[8]))
    n = len(index)
    outside = {x for key, x in index.items() if key[0] == "outside"}
    landed = [(first, sorted({index[key] for key in ((("outside", anchors[x]) if x in anchors else ("node", x))
                                                     for x in near) if key in index}))
              for first, near in landings]
    fwd, bwd = [[] for _ in range(n)], [[] for _ in range(n)]     # node -> [(next node, piece)] with / against travel
    for p, i in enumerate(ids):
        travel, (a, b) = pieces[i][4], ends[p]
        if travel in (0, 1):
            fwd[a].append((b, p))
            bwd[b].append((a, p))
        if travel in (0, -1):
            fwd[b].append((a, p))
            bwd[a].append((b, p))
    drivable = [pieces[i][4] != 2 for i in ids]

    def core_of(k) -> tuple:
        """(the nodes of the largest strongly connected part of the class <= k links, its length)."""
        number, low, comp = [0] * n, [0] * n, [-1] * n
        on, stack, count, parts = [False] * n, [], 0, 0
        for root in range(n):
            if number[root] or not any(cls[p] <= k for _, p in fwd[root]):
                continue
            count += 1
            number[root] = low[root] = count
            stack.append(root)
            on[root] = True
            work = [(root, 0)]
            while work:
                u, j = work[-1]
                adj, deeper = fwd[u], False
                while j < len(adj):
                    v, p = adj[j]
                    j += 1
                    if cls[p] > k:
                        continue
                    if not number[v]:
                        work[-1] = (u, j)
                        count += 1
                        number[v] = low[v] = count
                        stack.append(v)
                        on[v] = True
                        work.append((v, 0))
                        deeper = True
                        break
                    if on[v] and number[v] < low[u]:
                        low[u] = number[v]
                if deeper:
                    continue
                work.pop()
                if work and low[u] < low[work[-1][0]]:
                    low[work[-1][0]] = low[u]
                if low[u] == number[u]:
                    while True:
                        x = stack.pop()
                        on[x] = False
                        comp[x] = parts
                        if x == u:
                            break
                    parts += 1
        size, first = collections.Counter(), {}
        for p in range(len(ids)):
            if cls[p] <= k and drivable[p]:
                a, b = ends[p]
                if comp[a] == comp[b] and comp[a] >= 0:
                    size[comp[a]] += length[p]
                    first.setdefault(comp[a], p)
        if size:
            best = max(size, key=lambda c: (size[c], -first[c]))
            return {x for x in range(n) if comp[x] == best}, size[best]
        # one-way chains only: an end of the level's longest link
        level = [p for p in range(len(ids)) if cls[p] <= k and drivable[p]]
        return ({ends[max(level, key=lambda p: (length[p], -p))][0]} if level else set()), 0.0

    def weight(p: int, k: int) -> float:
        m = main[p]
        return 4 if m is None else own if m <= k else 1 if m == k + 1 else 2

    def reach(core: set, k: int, adj: list) -> tuple:
        """(cost, came) from the core over ``adj``: class <= k pieces are free."""
        cost, came = {x: 0.0 for x in core}, {}
        heap = [(0.0, x) for x in sorted(core)]
        done = set()
        while heap:
            d, u = heapq.heappop(heap)
            if u in done:
                continue
            done.add(u)
            for v, p in adj[u]:
                if v in done:
                    continue
                nd = d + (0.0 if cls[p] <= k else length[p] * weight(p, k))
                if nd <= most and nd < cost.get(v, float("inf")):
                    cost[v] = nd
                    came[v] = (p, u)
                    heapq.heappush(heap, (nd, v))
        return cost, came

    def stranded_parts(core: set, k: int) -> list:
        """The stranded links of level k in parts: joined at nodes outside the core."""
        parent, at = {}, {}

        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        for p in range(len(ids)):
            if cls[p] <= k and drivable[p] and not (ends[p][0] in core and ends[p][1] in core):
                find(p)
                for x in ends[p]:
                    if x not in core:
                        parent[find(p)] = find(at.setdefault(x, p))
        groups = collections.defaultdict(list)
        for p in parent:
            groups[find(p)].append(p)
        return [sorted(g) for g in sorted(groups.values(), key=min)]

    from . import native
    from .core import demand
    passes = None if compiled is False or not ids or not n else native.class_network()
    demand(compiled is not True or passes is not None, "The compiled passes of the class networks are not there")
    if passes is not None and all(isinstance(c, int) and 0 <= c < 256 for c in cls) \
            and all(m is None or (isinstance(m, int) and 0 <= m < 127) for m in main):
        import array
        import ctypes
        demand(array.array("i").itemsize == 4, "Arrays of 32-bit numbers expected")
        cls = bytearray(cls)                        # the passes read the classes as they change

        def given(kind, values, ctype):
            a = array.array(kind, values) if kind else values
            return a, (ctype * len(a)).from_buffer(a)

        def rows(adj):                              # each node's links in a row, in their order
            start, to, piece = array.array("i", [0]), array.array("i"), array.array("i")
            for row in adj:
                for v, p in row:
                    to.append(v)
                    piece.append(p)
                start.append(len(to))
            if not to:                              # no link can be driven: room for a pointer
                to.append(0)
                piece.append(0)
            return [given(None, a, ctypes.c_int32) for a in (start, to, piece)]
        held = {id(fwd): rows(fwd), id(bwd): rows(bwd)}
        c_cls = given(None, cls, ctypes.c_uint8)
        c_a, c_b = (given("i", [e[i] for e in ends], ctypes.c_int32) for i in (0, 1))
        c_length = given("d", length, ctypes.c_double)
        c_main = given("b", [-1 if m is None else m for m in main], ctypes.c_int8)
        c_drivable = given(None, bytearray(drivable), ctypes.c_uint8)
        c_piece, c_part = (given("i", bytes(4 * len(ids)), ctypes.c_int32) for _ in (0, 1))
        lib_core, lib_reach, lib_stranded = passes

        def core_of(k) -> tuple:                    # noqa: F811  (the nodes as a byte each)
            core, size = bytearray(n), ctypes.c_double()
            demand(lib_core(n, len(ids), *(c for _, c in held[id(fwd)]), c_a[1], c_b[1], c_length[1], c_cls[1],
                            c_drivable[1], k, (ctypes.c_uint8 * n).from_buffer(core), ctypes.byref(size)) == 0,
                   "No memory for the class networks")
            return core, size.value

        def reach(core, k: int, adj: list) -> tuple:        # noqa: F811
            cost = given("d", bytes(8 * n), ctypes.c_double)
            came = [given("i", bytes(4 * n), ctypes.c_int32) for _ in (0, 1)]
            demand(lib_reach(n, *(c for _, c in held[id(adj)]), c_length[1], c_cls[1], c_main[1], k, own, most,
                             (ctypes.c_uint8 * n).from_buffer(core), cost[1], came[0][1], came[1][1]) == 0,
                   "No memory for the class networks")
            found = _Reached(cost[0], came[0][0], came[1][0])
            return found, found

        def stranded_parts(core, k: int) -> list:           # noqa: F811
            count = lib_stranded(n, len(ids), c_a[1], c_b[1], c_cls[1], c_drivable[1], k,
                                 (ctypes.c_uint8 * n).from_buffer(core), c_piece[1], c_part[1])
            demand(count >= 0, "No memory for the class networks")
            groups = {}
            for p, part in zip(c_piece[0][:count], c_part[0][:count]):
                groups.setdefault(part, []).append(p)
            return [groups[part] for part in sorted(groups)]
    else:
        demand(compiled is not True, "The compiled passes of the class networks cannot take these classes")

    inf = float("inf")

    def heading(x, y):
        (ax, ay), (bx, by) = place[x], place[y]
        return math.atan2(by - ay, bx - ax)

    def turn(h1, h2):
        return abs((h1 - h2 + math.pi) % (2 * math.pi) - math.pi)

    def through(u, v, came) -> bool:
        """Whether the lower way u -> v (``came``) is one-way pieces only, between roads of
        class <= k that come into u and go on from v in about its heading: a few metres of
        one carriageway or one-way street at a lower class (DN2 in Bacau, where the road
        splits into two one-way streets), not a junction's slip road that turns off."""
        if not place or u not in place or v not in place:
            return False
        x = v
        while x != u:
            p, x = came[x]
            if pieces[ids[p]][4] not in (1, -1):
                return False
        ins = [heading(x, u) for x, p in bwd[u] if cls[p] <= k and drivable[p] and x in place]
        outs = [heading(v, y) for y, p in fwd[v] if cls[p] <= k and drivable[p] and y in place]
        if not ins or not outs or place[u] == place[v]:
            return False
        h = heading(u, v)
        return any(turn(a, h) <= THROUGH_TURN for a in ins) and any(turn(h, b) <= THROUGH_TURN for b in outs)

    def short_joins(core, k: int, ways: list) -> int:
        """Raise to k the short ways of lower main roads between places of the core that
        the class <= k network joins only by a long way round; the number of pieces raised.
        ``ways`` gets (length, the network's way or inf, the ids raised) of each."""
        inside = core.__contains__ if isinstance(core, (set, frozenset)) else (lambda x: core[x])
        count = 0
        both = [[] for _ in range(n)]                # node -> [(next node, cost)]: class <= k, either way
        one_way = set()                             # the nodes of one-way pieces: carriageways
        for p in range(len(ids)):
            if cls[p] <= k and drivable[p]:
                a, b = ends[p]
                both[a].append((b, length[p]))
                both[b].append((a, length[p]))
                if pieces[ids[p]][4] in (1, -1):
                    one_way.update((a, b))
        if hop > 0 and place:
            grid = collections.defaultdict(list)
            for x, xy in place.items():
                if inside(x) and x in one_way:
                    grid[(int(xy[0] // hop), int(xy[1] // hop))].append(x)
            for (gx, gy), xs in grid.items():
                for x in xs:
                    for ox in (gx - 1, gx, gx + 1):
                        for oy in (gy - 1, gy, gy + 1):
                            for y in grid.get((ox, oy), ()):
                                if y != x:
                                    h = math.hypot(place[x][0] - place[y][0], place[x][1] - place[y][1])
                                    if h <= hop:
                                        both[x].append((y, h))
        for u in range(n):
            if not inside(u):
                continue
            near, came, heap, found = {u: 0.0}, {}, [(0.0, u)], {}
            while heap:                             # the lower main roads from u, up to ``short``
                d, x = heapq.heappop(heap)
                if d > near[x]:
                    continue
                if x != u and inside(x):
                    found[x] = d
                    continue
                for y, p in fwd[x]:
                    if cls[p] <= k or main[p] is None or not drivable[p]:
                        continue
                    nd = d + length[p]
                    if nd <= short and nd < near.get(y, inf):
                        near[y] = nd
                        came[y] = (p, x)
                        heapq.heappush(heap, (nd, y))
            if not found:
                continue
            bound = {v: max(detour * d, d + detour_floor) for v, d in found.items()}
            limit, far = max(bound.values()), {u: 0.0}
            # Each search below stops once every place it is asked about is settled: their
            # distances are final then, and no other distance is read (the same classes and
            # report as a search to ``limit``; Greece took 26 minutes before, Dec 29).
            heap, want = [(0.0, u)], set(found)
            while heap:                             # the network's own way from u, as far as it matters
                d, x = heapq.heappop(heap)
                if d > far[x]:
                    continue
                if x in want:
                    want.discard(x)
                    if not want:
                        break
                for y, c in both[x]:
                    nd = d + c
                    if nd <= limit and nd < far.get(y, inf):
                        far[y] = nd
                        heapq.heappush(heap, (nd, y))
            gone, back = {}, {}
            asked = {v for v in found if far.get(v, inf) <= bound[v]}   # the only places ``gone`` is read at ...
            if directed and asked:                  # one way only: as driven, there and back
                for start, adj, out in ((u, fwd, gone), (u, bwd, back)):
                    if out is back:                 # ... and ``back`` where the way there is long
                        asked = {v for v in asked if gone.get(v, inf) > bound[v]}
                        if not asked:
                            break
                    out[start] = 0.0
                    heap, want = [(0.0, start)], set(asked)
                    while heap:
                        d, x = heapq.heappop(heap)
                        if d > out[x]:
                            continue
                        if x in want:
                            want.discard(x)
                            if not want:
                                break
                        for y, p in adj[x]:
                            if cls[p] > k or not drivable[p]:
                                continue
                            nd = d + length[p]
                            if nd <= limit and nd < out.get(y, inf):
                                out[y] = nd
                                heapq.heappush(heap, (nd, y))
            for v in sorted(found):
                if far.get(v, inf) <= bound[v] and not (directed and gone.get(v, inf) > bound[v] and
                                                        back.get(v, inf) <= bound[v] and
                                                        (directed != THROUGH or through(u, v, came))):
                    continue
                x, up = v, []
                while x != u:
                    p, x = came[x]
                    if cls[p] > k:
                        cls[p] = k
                        up.append(ids[p])
                count += len(up)
                if up:
                    ways.append((found[v], far.get(v, inf) if far.get(v, inf) > bound[v] else -gone.get(v, inf), up))
        return count

    for k in levels:
        raised, hopeless = 0, set()
        for _ in range(RISE_ROUNDS):
            core = core_of(k)[0]
            parts = [g for g in stranded_parts(core, k) if g[0] not in hopeless]
            if not parts:
                break
            (to, came_to), (back, came_back) = reach(core, k, fwd), reach(core, k, bwd)
            changed = False
            for g in parts:
                best, where = inf, None
                for p in g:
                    a, b = ends[p]
                    travel = pieces[ids[p]][4]
                    if travel == 0:
                        tails, heads = (a, b), (a, b)
                    else:
                        tails, heads = ((a,), (b,)) if travel == 1 else ((b,), (a,))
                    t = min(tails, key=lambda x: to.get(x, inf))
                    h = min(heads, key=lambda x: back.get(x, inf))
                    c = to.get(t, inf) + back.get(h, inf)
                    if c < best:
                        best, where = c, (t, h)
                way = set()                         # a piece driven there and back counts once
                if where is not None and best < inf:
                    for x, came in ((where[0], came_to), (where[1], came_back)):
                        while x in came:
                            p, x = came[x]
                            if cls[p] > k:
                                way.add(p)
                    best = sum(length[p] * weight(p, k) for p in way)
                if best > min(most, max(floor, share * sum(length[p] for p in g))):
                    hopeless.add(g[0])
                    continue
                for p in way:
                    cls[p] = k
                raised += len(way)
                changed = changed or bool(way)
            if not changed:
                break
            hopeless.clear()                        # the core has grown: a way may be shorter now
        core, core_length = core_of(k)
        sunk, left = 0, []
        groups = stranded_parts(core, k)
        kept = set()                                # the parts that a ferry landing holds: their first pieces
        near = [nodes for first, nodes in landed if first <= k and nodes]
        if near:
            in_core = (lambda x: bool(core[x])) if isinstance(core, (bytes, bytearray)) else core.__contains__
            part_at = {x: g[0] for g in groups for p in g for x in ends[p] if not in_core(x)}
            sizes = {g[0]: sum(length[p] for p in g if not ferry[p]) for g in groups}
            by_road = None                          # with ferries among the pieces: the core's roads in parts
            if any(ferry):
                parent, by_road = {}, collections.Counter()

                def find(x):
                    while parent.setdefault(x, x) != x:
                        parent[x] = parent[parent[x]]
                        x = parent[x]
                    return x
                roads = [p for p in range(len(ids)) if cls[p] <= k and drivable[p] and not ferry[p]
                         and in_core(ends[p][0]) and in_core(ends[p][1])]
                for p in roads:
                    parent[find(ends[p][0])] = find(ends[p][1])
                for p in roads:
                    by_road[find(ends[p][0])] += length[p]
            for nodes in near:
                there = [x for x in nodes if in_core(x)]
                if by_road is None:
                    core_road = inf if there else 0.0
                else:
                    core_road = max((by_road[find(x)] for x in there if x in parent), default=0.0)
                parts = {part_at[x] for x in nodes if x in part_at}
                if parts:
                    best = max(parts, key=lambda p: (sizes[p], -p))
                    if sizes[best] > core_road:
                        kept.add(best)
        for g in groups:
            size = sum(length[p] for p in g)
            out = g[0] in kept or any(x in outside for p in g for x in ends[p])
            if out or size > sink_share * core_length:
                left.append((size, ids[g[0]], out))
                continue
            for p in g:
                cls[p] = k + 1
            sunk += len(g)
        ways = []
        joins = short_joins(core, k, ways) if short > 0 else 0
        if report is not None:
            report[k] = {"raised": raised, "sunk": sunk, "short": joins, "short_ways": ways, "parts_left": len(left),
                         "left": sorted(left, key=repr, reverse=True)}
    return {i: c for p, (i, c) in enumerate(zip(ids, cls)) if c != pieces[i][3]}


ROUNDABOUT_TAGS = ("roundabout", "circular")
PAIR_ROUNDABOUT = 0x100                 # pair word 0 bit 8
PAIR_FERRY = 0x600                      # pair word 1: bit 10 a ferry, bit 9 a car train
PAIR_MINOR = 0x1000                     # pair word 0 bit 12: a minor road (below)
MINOR_FROM_CLASS = 3


def pair_for_class(word: int, pair: tuple) -> tuple:
    """The pair words a link of this attribute word may carry: without pair word 0 bit 12
    on a road of routing class 0-2.

    V19 sets that bit only on roads of class 3 to 6 (13 tiles of eight countries: none of
    11,753 links of class 0-2 with pair words, 1,013 of 25,549 of class 3-6, among them 86
    of 116 class-6 slip roads), and the unit avoids such a link far from the route's start and
    destination. A road that inherits the words of such a link and becomes a main road
    keeps its class but not the bit: in Zilina road 11 into the town took the pair words
    of 2017's class-6 slip road, and from 2 km away the unit left road 11 for side
    streets, or made a 28 km loop over the D3 (docs/LONG-ROUTES.md, Dec 25)."""
    if not pair or word & 7 >= MINOR_FROM_CLASS or not pair[0] & PAIR_MINOR:
        return pair
    return (pair[0] & ~PAIR_MINOR,) + tuple(pair[1:])


def is_roundabout(tags: dict) -> bool:
    return (tags or {}).get("junction") in ROUNDABOUT_TAGS


MINOR_HIGHWAYS = ("service", "track")    # osm_tile.minor_roads: below the street network
THROUGH_CLASS = 3                       # routing classes 0-3 (functional classes 1-4): the through roads


def may_inherit(tags: dict, pair: tuple, word: Optional[int] = None) -> bool:
    """Whether an OSM piece lying on a disc link (``match_segments``) may take that link's
    word and pair words (``inherit``).

    Not when one of them is a roundabout and the other is not. A new roundabout over a
    plain 2017 junction lies partly on the old road, and its pieces there would lose the
    roundabout flag (and take the old road's road-number list); a roundabout rebuilt as
    a plain junction would keep it (docs/ROUNDABOUTS.md).

    Not when OSM has a main road (motorway to tertiary, slip roads apart) and the disc
    link (``word``) is far below it: a restricted link (class 6 or 7) under a road OSM
    does not restrict, or a link two or more classes below a motorway, trunk or primary
    road. Those are 2017's roads under construction, closed carriageways and side roads
    that today's road lies on (Czechia: 667 pieces, 93 km, most of them motorway pieces
    of class 6), and one such piece cuts the road out of its class network
    (docs/LONG-ROUTES.md).

    Nor does a road that OSM has open to cars take the word of a disc link closed to them
    (direction bits 4-3 both set): such links were footpaths or streets being built in
    2017, and ``inherit`` never opens them (harkis123 in #10: in Lithuania 480 pieces of
    open residential streets, 31 km, and slip roads at three places stayed closed, and
    35 km of roads were cut off behind them).

    Nor does a service road or a track take the word of a through road (routing class
    0-3): the stub that is left of a road moved to a new junction, or a parking lane
    beside a main road, would get the main road's class, road numbers and street name,
    and the map would draw it as the main road.

    Nor does any road take the word of a ferry or a car train (pair word 1, bits 10 and
    9): a quay or a pier beside the ferry's line would be a ferry to the unit's route
    options, cost what a ferry costs and be drawn as one (80 quay links of Greece's build
    of Dec 26).

    Such a piece is a new road and is encoded from the templates."""
    disc = bool(pair and pair[0] & PAIR_ROUNDABOUT)
    if is_roundabout(tags) != disc:
        return False
    if len(pair) > 1 and pair[1] & PAIR_FERRY:
        return False
    if word is None:
        return True
    if tags and word & 0x18 == 0x18 and open_to_cars(tags):
        return False
    if (tags or {}).get("highway") in MINOR_HIGHWAYS and word & 7 <= THROUGH_CLASS:
        return False
    if str((tags or {}).get("highway", "")).endswith("_link"):
        return True                     # slip roads: as the disc has them
    return not far_below(tags, word & 7)


def ramp_classes(pieces: dict) -> dict:
    """The routing class of slip roads that are less important than both roads they join.

    ``pieces``: {id: (node a, node b, class, slip road)}. On the disc a slip road between
    two roads of class k has class k, and between roads of two classes it is never below
    the less important one (Czechia: 300 of 304 chains between equal ends; of the
    templates' slip roads on ``czechia-osm`` v6 only 36 % kept that). A slip road below
    both its roads cannot be driven at the level those roads meet at: the junction is
    there, and the router's level does not see it.

    A chain of slip roads runs from road to road (nodes with other links); each of its
    links takes the less important of the best road class at either side, when that is
    more important than its own. Returns {id: new class}."""
    at = collections.defaultdict(list)
    for i, (a, b, cls, ramp) in pieces.items():
        at[a].append(i)
        at[b].append(i)
    road = {}                                       # node -> the most important road class at it
    for n, ids in at.items():
        classes = [pieces[i][2] for i in ids if not pieces[i][3]]
        if classes:
            road[n] = min(classes)

    def best(start, without):
        """The most important road reached from ``start`` over slip roads, not ``without``."""
        found, seen, stack = None, {start}, [start]
        while stack:
            n = stack.pop()
            if n in road:                           # the chain ends at a road
                found = road[n] if found is None else min(found, road[n])
                continue
            for j in at[n]:
                if j != without and pieces[j][3]:
                    for m in pieces[j][:2]:
                        if m not in seen:
                            seen.add(m)
                            stack.append(m)
        return found
    out = {}
    for i, (a, b, cls, ramp) in pieces.items():
        if not ramp:
            continue
        sides = (best(a, i), best(b, i))
        if None not in sides and max(sides) < cls:
            out[i] = max(sides)
    return out


def two_way_main_road(tags: dict) -> bool:
    """Whether OSM has a main road (trunk to tertiary, slip roads apart) two-way by its
    default: no ``oneway`` tag and not a roundabout."""
    kind = str((tags or {}).get("highway", ""))
    return kind in ("trunk", "primary", "secondary", "tertiary") and "oneway" not in tags and \
        tags.get("junction") not in ("roundabout", "circular")


def inherit(word: int, pair: tuple, link, tags: dict, osm_two_way: bool = True) -> int:
    """A disc word with what OSM states explicitly: direction when ``oneway`` (or a
    roundabout / motorway) is tagged, speed when ``maxspeed`` is tagged.

    A main road OSM leaves two-way (``two_way_main_road``) is two-way too, whatever the
    disc's link was. Where the 2017 data had a road as two carriageways and OSM has one
    two-way way today, the way lies on one carriageway and would take its one direction:
    the other direction of the main road is then missing. On the Lithuania and Latvia
    build of Dec 28 that cut A10 (Via Baltica) northbound at Pasvalys, A6 eastbound
    near Plavinas, A9 eastbound and A17 at Panevezys (23 km of main road in all): the
    class-0 network ran 649 km from Panevezys to Bauska and 90 km back, and Kaunas-Riga
    took 574 km against V19's 266. Streets keep the disc's direction: there a one-way
    street OSM has without its tag is the likelier mistake. ``osm_two_way`` False: not where
    OSM has a one-way way of the road's name running against it beside it
    (``osm_xac.beside_one_way``), likely the other carriageway with its tag missing."""
    tags = tags or {}
    explicit_dir = "oneway" in tags or tags.get("junction") in ("roundabout", "circular") or \
        tags.get("highway") in ("motorway", "motorway_link") or (osm_two_way and two_way_main_road(tags))
    if explicit_dir and link.direction != "closed" and word & 0x18 != 0x18:
        word = (word & ~0x18) | DIRECTION_BITS[link.direction]
        word = (word & ~0x10000) | (0x10000 if link.direction == "both" or link.dual_carriageway else 0)
    if _kmh(tags) is not None:
        word = (word & ~0xE0) | ((max(1, min(8, link.speed_category)) - 1) << 5)
    return word


# -- matching new road pieces to disc links (for ``inherit``) ---------------------------

def _cells_of(a: tuple, b: tuple, size: int) -> set:
    """The cells of a ``size`` grid that the segment a-b passes through, with the cells
    around them (a margin of one cell, so rounding never drops one)."""
    (ax, ay), (bx, by) = a, b
    if ax > bx:
        (ax, ay), (bx, by) = (bx, by), (ax, ay)
    out = set()
    for cx in range(ax // size, bx // size + 1):
        if ax == bx:
            ylo, yhi = min(ay, by), max(ay, by)
        else:
            x0, x1 = max(ax, cx * size), min(bx, (cx + 1) * size)
            y0, y1 = ay + (by - ay) * (x0 - ax) / (bx - ax), ay + (by - ay) * (x1 - ax) / (bx - ax)
            ylo, yhi = min(y0, y1), max(y0, y1)
        for cy in range(int(ylo // size) - 1, int(yhi // size) + 2):
            for dx in (-1, 0, 1):
                out.add((cx + dx, cy))
    return out


def match_segments(segments: list, decoded, max_m: float = 10.0) -> dict:
    """``segments``: (id, (x1, y1), (x2, y2)) in native units. Returns id -> (disc edge,
    same direction) for pieces that lie on a disc link: at least two of three points along
    the piece within ``max_m`` of the same link, parallel to it (|cos| >= 0.85).

    Of two links equally near a point (at a shared end, say) the one first in the order
    of a grid of 600-unit cells (about 600 m) is taken, the order of the first version of
    this search; the links near a point are found with a grid of small cells, each link
    filed under the cells it passes through (a large cell held hundreds of links)."""
    import math
    cell, fine = 600, 32                        # native units (about 1 m at 50° N)
    edges = decoded.edges
    pts = [(p.x, p.y) for p in decoded.points]
    lat = (sum(p[1] for p in pts) / max(1, len(pts))) * 0.000009
    kx, ky = 111320 / 72000 * math.cos(math.radians(lat)), 111320 * 0.000009
    starts, vectors, boxes = [], [], []
    grid = collections.defaultdict(list)
    for k, e in enumerate(edges):
        a, b = pts[e.from_], pts[e.to]
        dx, dy = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky
        starts.append(a)
        vectors.append((dx, dy, dx * dx + dy * dy))
        boxes.append((min(a[0], b[0]) // cell - 1, max(a[0], b[0]) // cell + 1,
                      min(a[1], b[1]) // cell - 1, max(a[1], b[1]) // cell + 1))
        for c in _cells_of(a, b, fine):
            grid[c].append(k)
    r_old = int(max_m / min(kx, ky) / cell) + 1
    r = int(max_m / min(kx, ky) / fine) + 1
    hypot = math.hypot
    out = {}
    for sid, a, b in segments:
        sx, sy = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky
        slen = hypot(sx, sy)
        if slen < 1:
            continue
        votes = collections.Counter()
        cosines = collections.defaultdict(list)
        for f in (0.2, 0.5, 0.8):
            p = (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
            wx, wy = int(p[0] // cell), int(p[1] // cell)
            gx, gy = int(p[0] // fine), int(p[1] // fine)
            best = None
            seen = set()
            for cx in range(gx - r, gx + r + 1):
                for cy in range(gy - r, gy + r + 1):
                    for k in grid.get((cx, cy), ()):
                        if k in seen:
                            continue
                        seen.add(k)
                        ea = starts[k]
                        dx, dy, L = vectors[k]
                        ax, ay = (ea[0] - p[0]) * kx, (ea[1] - p[1]) * ky
                        t = 0 if L == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / L))
                        d = hypot(ax + t * dx, ay + t * dy)
                        if d > max_m or (best is not None and d > best[0]):
                            continue
                        x0, x1, y0, y1 = boxes[k]
                        if x0 > wx + r_old or x1 < wx - r_old or y0 > wy + r_old or y1 < wy - r_old:
                            continue            # outside the large cells around the point
                        rank = (max(wx - r_old, x0), max(wy - r_old, y0), k)
                        if best is None or (d, rank) < (best[0], best[1]):
                            best = (d, rank, k)
            if best:
                e = edges[best[2]]
                votes[e.recordOffset] += 1
                dx, dy, _ = vectors[best[2]]
                cosines[e.recordOffset].append((sx * dx + sy * dy) / (slen * hypot(dx, dy) + 1e-9))
                cosines.setdefault("edge:%d" % e.recordOffset, e)
        if not votes:
            continue
        ro, n = votes.most_common(1)[0]
        c = sum(cosines[ro]) / len(cosines[ro])
        if n >= 2 and abs(c) >= 0.85:
            out[sid] = (cosines["edge:%d" % ro], c > 0)
    return out
