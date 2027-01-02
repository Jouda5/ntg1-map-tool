"""Replace a detailed XAC tile's roads with OpenStreetMap (ROADMAP M5, test disc
``monaco-osm-routing``).

``build(disc, tile, osm, sides)`` returns new member bytes for the tile and for every
member that refers to it. What each part does:

* roads: ``osm_tile.tile_graph_from_osm`` (clipped to the old tile area, border nodes
  kept where the neighbours expect them);
* attributes: the disc link under an OSM piece is inherited (``attribute_encode.inherit``,
  including its pair and road-number list words), other pieces get template words learned
  from the tile's own disc links matched to OSM;
* vector blocks: ``xac_tile.build_blocks`` with the routing records; links of the level-2
  network go into the first block band;
* street names: inherited from the disc link, else the disc name with the same text, else
  a new name appended to the tile's name table (``street_names``);
* house numbers and POIs: moved to the new link that covers the old one, or the nearest;
* level 2: rebuilt from the new roads (``higher_levels``);
* neighbours' border tails, global POIs, ``ED722.xah`` rows: moved like a relayout.
"""
from __future__ import annotations

import collections
import math
import os
from dataclasses import dataclass, field
from struct import pack, pack_into, unpack_from
from typing import Optional

from .core import InvalidError, demand
from .osm_tile import BORDER_SNAP_M as BORDER_SNAP
from . import attribute_encode as ae
from . import progress as P
from . import slip_class
from . import xac_tile, xac_vector as xv


@dataclass
class NewTile:
    tile: object                        # xac_tile.TileInput
    link_info: dict                     # link id -> dict(tags, old (old edge record offset, same dir), names)
    old_of_border: dict                 # node id -> old border node record offset
    new_border: dict = field(default_factory=dict)      # node id -> key of a new border node
    border_joined: dict = field(default_factory=dict)   # how the old border nodes are attached
    payloads: list = field(default_factory=list)
    addresses: dict = field(default_factory=dict)
    templates: Optional[ae.Templates] = None            # for a class changed later (apply_classes)
    landings: tuple = ((), ())          # the old disc's ferries: where they land, where they leave the tile (ferry_landings);
                                        # and the new border nodes where a port's way leaves the tile (port_ways)


def _old_tail(record) -> list:
    from .geometry import GeometryDecoder
    return list(GeometryDecoder.node_layout(record).tail)


def learn_templates(disc, member_name: str, osm) -> ae.Templates:
    """Templates from the tile's own links matched to OSM."""
    from .model_osm import FUNCTIONAL_CLASS, link_from_tags
    from .osm_match import build_index, match_tile
    idx, cell = build_index(osm)
    rows = []
    for m in match_tile(disc, member_name, osm, idx, cell)[0]:
        t = m["tags"]
        if t.get("highway") not in FUNCTIONAL_CLASS:
            continue
        link = link_from_tags(0, 0, 1, [], t, 0)
        if link.direction in ("forward", "backward") and not m["same_dir"]:
            link.direction = {"forward": "backward", "backward": "forward"}[link.direction]
        ad = m["edge"].attributeDecoding
        rows.append((link, t, ad["expandedDictionaryWord"], tuple(ad["pairWords"] or ())))
    return ae.Templates.learn(rows)


def _flip(word: int) -> int:
    """The same attribute for the opposite storage direction."""
    d = word & 0x18
    return (word & ~0x18) | {0: 0, 0x08: 0x10, 0x10: 0x08, 0x18: 0x18}[d]


NEW_BORDER_TAIL = [0, 0, 0x8000, 0, 0x8000, 0, 0x8000, 0, 0]     # a border node's tail, no slot filled


INWARD_M = 30.0                         # how far along the old road its direction is read


def old_border_nodes(disc, member_name: str, old=None) -> tuple:
    """({record offset: (x, y)} of a detailed tile's border nodes, {record offset: a point
    of the old road inside the tile, about ``INWARD_M`` from the border node}).

    Only the border nodes that have a partner: a node whose tail names no node at any
    level (451 of the 7,850 in Czechia's tiles, none in Luxembourg's) is the end of an
    old road at a place where the disc has nothing beyond it, an unfinished motorway for
    one. No tile points at it, and today's road does not end there: taken as a crossing,
    it would cut that road, also in the middle of the tile."""
    from .geometry import GeometryDecoder
    if old is None:
        old = GeometryDecoder.decode(disc, next(m for m in disc.members if m.name == member_name), plain=True)
    index = {p.recordOffset: i for i, p in enumerate(old.points)}
    at = collections.defaultdict(list)
    for e in old.edges:
        at[e.from_].append(e.to)
        at[e.to].append(e.from_)
    border, inward = {}, {}
    for b in old.boundaryNodes:
        if all(s.is_empty for s in b.slots):
            continue
        i = index[b.recordOffset]
        x, y = old.points[i].x, old.points[i].y
        border[b.recordOffset] = (x, y)
        prev, cur, far = None, i, 0.0
        while at[cur] and far < INWARD_M:
            nxt = [n for n in at[cur] if n != prev]
            if prev is not None and len(at[cur]) != 2 or not nxt:
                break                   # a junction or the road's end
            prev, cur = cur, nxt[0]
            far = math.hypot((old.points[cur].x - x) * 0.9, (old.points[cur].y - y) * 1.0)
        if cur != i:
            inward[b.recordOffset] = (old.points[cur].x, old.points[cur].y)
    return border, inward



PORT_M = 10000.0        # a crossing no road reaches: its port is joined to the network this near
PLACE_M = 2000.0        # an old junction of level 3 or 4 is joined to the network this near


FERRY_BITS = ae.PAIR_FERRY      # pair word 1: bit 10 a ferry, bit 9 a car train
FERRY_TIE_M = 2000.0    # a ferry's landing is tied to a road of the new tile this near
MAX_NODE_LINKS = 7      # links at a landing's road node: as many as the disc has at a node at most (not the unit's limit: it routes through 12 at Kos)
LANDING_M = 2000.0      # the roads this near a ferry landing are the landing's


TIE_LEADS_M = 500.0     # a landing is tied to a road node from which this much road leads on, there and back
TIE_TRIES = 200         # among the nearest this many road nodes
QUAY_NODES = 50         # a quay's roads in the sea's tile are a stub: at most this many nodes


def quays(old, old_border) -> dict:
    """{node: border node} (indices into ``old.points``) for the landings of an old tile's
    ferries whose roads are the next tile's: the ferry meets a stub of road that leads to a
    border node and nowhere else (at most ``QUAY_NODES`` nodes, each at most
    ``FERRY_TIE_M`` from the landing), and the port's roads begin beyond that node. The
    ferry lands at the border node then: the nearest one along the stub.

    V19's tile of the Aegean (GR0U) has the ferries of Paros meet at a node 15 m from
    the border node at the quay of Parikia, with one link of road between the two; the
    island's roads are GR3R's. 17 of its 34 border nodes are such ends of a quay's road
    (Andros, Tinos, Mykonos, Samos, Ikaria and others), and on the first build with the
    ferries those islands' roads were not joined to their ferries at all."""
    import heapq
    at_sea, road = set(), collections.defaultdict(list)
    for e in old.edges:
        pair = e.attributeDecoding["pairWords"] or ()
        if len(pair) > 1 and pair[1] & FERRY_BITS:
            at_sea.update((e.from_, e.to))
        else:
            road[e.from_].append(e.to)
            road[e.to].append(e.from_)
    old_border, out = set(old_border), {}
    for start in sorted(i for i in at_sea if i in road and old.points[i].recordOffset not in old_border):
        kx, ky = scale_of(old.points[start].y)
        sx, sy = old.points[start].x, old.points[start].y
        dist, heap, found, stub = {start: 0.0}, [(0.0, start)], None, True
        while heap and stub:
            d, u = heapq.heappop(heap)
            if d > dist[u]:
                continue
            if found is None and old.points[u].recordOffset in old_border:
                found = u
            for v in road[u]:
                p, q = old.points[u], old.points[v]
                nd = d + math.hypot((q.x - p.x) * kx, (q.y - p.y) * ky)
                if nd < dist.get(v, float("inf")):
                    dist[v] = nd
                    heapq.heappush(heap, (nd, v))
                    if len(dist) > QUAY_NODES or math.hypot((q.x - sx) * kx, (q.y - sy) * ky) > FERRY_TIE_M:
                        stub = False
                        break
        if stub and found is not None:
            out[start] = found
    return out


def ferry_landings(old, old_border=()) -> tuple:
    """(landings, ends) of the ferries and car trains of an old tile, each a sorted list of
    (x, y, routing class). A landing is a node where a link with the ferry or the car-train
    bit meets a road, or where one ends that is no border node (a pier without a road); an
    end is a border node with such links alone: the ferry goes on in the next tile, or it
    lands there and the road is the next tile's (``port_landings``); so is the border node
    at the end of a quay's stub of road (``quays``). The class is that of
    the best such link at the node. ``old``: the tile's decoded geometry; ``old_border``:
    the record offsets of its border nodes.

    V19 has 29,522 ferry links (121,923 km) and 929 car-train links, of every routing
    class, and its class networks are one piece because of them: Crete hangs on the
    mainland by a class-1 ferry from Iraklio, which ends at a border node between the
    sea's tile (GR0U) and the town's (GR3E), and a class-2 ferry from Souda, which meets
    the road in its own tile (GR18). A build writes no ferry, so the landings stand in for
    them in ``group_classes``."""
    ferry, road = collections.defaultdict(list), set()
    for e in old.edges:
        ad = e.attributeDecoding
        pair = ad["pairWords"] or ()
        if len(pair) > 1 and pair[1] & FERRY_BITS:
            for i in (e.from_, e.to):
                ferry[i].append(ad["expandedDictionaryWord"] & 7)
        else:
            road.update((e.from_, e.to))
    landings, ends = [], []
    quay = quays(old, old_border)
    for i, classes in ferry.items():
        p = old.points[i]
        if i in quay:                   # the roads are the next tile's (``quays``)
            ends.append((old.points[quay[i]].x, old.points[quay[i]].y, min(classes)))
        elif i in road:
            landings.append((p.x, p.y, min(classes)))
        elif p.recordOffset in old_border:
            ends.append((p.x, p.y, min(classes)))
        elif len(classes) == 1:
            landings.append((p.x, p.y, min(classes)))
    return sorted(landings), sorted(ends)


FERRY_CUT = 1 << 40     # the cut nodes of ferries ("cut", FERRY_CUT + k): apart from those of OSM's roads


def half_planes(sides) -> list:
    """[(axis, at, low)] of the lines that make a piece of a split tile
    (``osm_tile.HalfSides``); none for a whole tile."""
    stamp = sides.stamp() if hasattr(sides, "stamp") and hasattr(sides, "half") else ()
    return [tuple(stamp[i:i + 3]) for i in range(0, len(stamp), 3)]


def ferry_span(p: tuple, q: tuple, planes) -> Optional[tuple]:
    """The part of the line p-q inside a piece of a split tile (``half_planes``): ((place,
    line), (place, line)) for its two ends in the order p, q, or None when no part of it
    is. ``line`` is None for an end at p or q itself and (axis, at) for an end on a line
    of the piece, at the place both pieces along that line find for it."""
    t0, t1, first, last = 0.0, 1.0, None, None
    for axis, at, low in planes:
        d0, d1 = p[axis] - at, q[axis] - at
        in0, in1 = (d0 < 0) == low, (d1 < 0) == low
        if in0 and in1:
            continue
        if not in0 and not in1:
            return None
        t = d0 / (d0 - d1)
        if in0 and t < t1:
            t1, last = t, (axis, at)
        elif in1 and t > t0:
            t0, first = t, (axis, at)
    if t0 >= t1:
        return None

    def end(t, line):
        if line is None:
            return (p if t == 0.0 else q), None
        axis, at = line
        d0, d1 = p[axis] - at, q[axis] - at
        other = round(p[1 - axis] + (q[1 - axis] - p[1 - axis]) * d0 / (d0 - d1))
        return ((at, other) if axis == 0 else (other, at)), line
    return end(t0, first), end(t1, last)


def old_ferries(old) -> list:
    """The ferry and car-train links of an old tile (pair word 1, ``FERRY_BITS``)."""
    return [e for e in old.edges if len(e.attributeDecoding["pairWords"] or ()) > 1
            and e.attributeDecoding["pairWords"][1] & FERRY_BITS]


def ferry_cuts(graph, old, sides) -> int:
    """For a piece of a split tile: the places where the old tile's ferries cross the piece's
    lines, as cut nodes of its graph from OSM (``graph.nodes``, ``graph.free_cuts``, in
    place). The piece beyond the line makes the same node with the same key at the same
    place, so the two are a new border node pair like a road's (``_pair_ends``), and
    ``add_ferries`` ends the ferry's part in each piece there: the Aegean's tile GR0U is
    split at 37.1 degrees north in every build of Greece, and the ferries from Piraeus to
    Crete cross that line. Returns the number of nodes added."""
    planes = half_planes(sides)
    if not planes:
        return 0
    found = {}
    for e in old_ferries(old):
        span = ferry_span((old.points[e.from_].x, old.points[e.from_].y), (old.points[e.to].x, old.points[e.to].y), planes)
        for place, line in span or ():
            if line is not None:
                found[(e.recordOffset,) + line] = place
    for k, (key, place) in enumerate(sorted(found.items())):
        node = ("cut", FERRY_CUT + k)
        graph.nodes[node] = place
        graph.free_cuts[node] = (("ferry",) + key, None, None)
    return len(found)


def add_ferries(old, nodes: dict, links: dict, info: dict, border: dict, planes=(), cuts=None,
                within: float = FERRY_TIE_M) -> dict:
    """The old tile's ferries and car trains among the links of the new tile (``nodes``,
    ``links`` and ``info`` of ``new_tile_input``, in place): OSM's extracts hold roads
    alone, and the disc's ferries are what joins an island to the rest. Each link keeps
    its attribute word (routing class, speed category 7 or 6, kind 4), its pair words (the
    ferry or car-train bit, which the unit's route options test), its road-number list
    and its names; its level marks are set anew with every other link's
    (``settle_words``), from the levels the old disc had it on (``info[...]["level"]``,
    ``ferry_levels``).

    Its ends: an old border node is the new tile's node for it (``border``: {old border
    node: node}), so a ferry that crosses to the next tile at sea still does; a node at
    sea, where ferries meet or bend, is a node of its own, ``("ferry", record offset)``,
    at its old place. A landing, where the ferry met a road or ended on its own, is tied to
    the nearest node of a road of the new tile that cars may use, at most ``within``
    metres away: the ferry's last leg ends there. The node is one that roads lead on
    from, there and back (``TIE_LEADS_M``; at Patra and Kyllini the nearest was the end
    of a one-way service road, which a car could reach but not leave). A landing without such a road stays a
    node of its own (a pier no road leads to). A landing on a quay whose roads are the
    next tile's is the border node at the quay (``quays``).

    ``planes``: for a piece of a split tile, its lines (``half_planes``); the piece takes
    the part of each ferry link on its side, which ends on a line at the cut node made
    for it (``cuts``: {(the link's record offset, axis, at): node}, ``ferry_cuts``). A
    part without its cut node is left out (counted as ``cut``).

    No more than ``MAX_NODE_LINKS`` links meet at a node. Where the ferries of the landings
    tied to one road node would be more with its roads, each of those landings stays a node
    of its own at its old place, and a short leg joins it to the road node: a link like
    the landing's main ferry (``legs``). Santorini's port has eleven ferry links at two
    landings 40 m apart; the disc joins each to the quay's road by 20 to 40 m of road. Tied
    to the one road node they made a node of 13 links and a record of 118 words, both
    beyond anything on the disc, and the unit found no way between a ferry and the island's
    roads there, to either side (Dec 29; which of the two stops it is not known).

    Returns the counts: ``links`` added, ``landings`` tied to a road, ``quays``, ``alone`` (landings
    without one), ``cut``, ``legs``, ``tie_m`` (the longest tie) and ``km``."""
    ferry = old_ferries(old)
    at_sea = {id(e) for e in ferry}
    road = {i for e in old.edges if id(e) not in at_sea for i in (e.from_, e.to)}
    counts = dict(links=0, landings=0, quays=0, alone=0, cut=0, legs=0, tie_m=0.0, km=0.0)
    if not ferry:
        return counts
    legs = {}                           # landing -> the road node its leg leads to
    place = lambda i: (old.points[i].x, old.points[i].y)
    planes, cuts = list(planes), cuts or {}
    inside = lambda i: all((place(i)[axis] < at) == low for axis, at, low in planes)
    degree = collections.Counter(i for e in ferry for i in (e.from_, e.to))
    node_of = {}
    for i in degree:
        n = border.get(old.points[i].recordOffset)
        if n is not None:
            node_of[i] = n
    for i, b in sorted(quays(old, border).items()):
        if i in degree and i not in node_of:        # the quay's roads are the next tile's
            node_of[i] = border[old.points[b].recordOffset]
            counts["quays"] += 1
    landings = sorted(i for i in degree if i not in node_of and inside(i) and (i in road or degree[i] == 1))
    if landings:
        # the nearest road node of each landing: one pass over the road nodes, each looked
        # up in the landings' cells
        scale = {i: scale_of(old.points[i].y) for i in landings}
        cell = within / min(min(k) for k in scale.values())
        cells = collections.defaultdict(list)
        for i in landings:
            x, y = place(i)
            cells[(int(x // cell), int(y // cell))].append(i)
        near = collections.defaultdict(list)
        usable, at = set(), collections.defaultdict(list)
        for lid, l in links.items():
            if l.word & 0x18 != 0x18 and l.word & 7 <= ae.CLOSED_CLASS and not ae.restricted(info[lid]["tags"]):
                at[l.a].append(l)
                at[l.b].append(l)
                if info[lid]["tags"] is not None and l.word & 7 < ae.CLOSED_CLASS:
                    usable.update((l.a, l.b))
        for n in usable:
            x, y = nodes[n]
            cx, cy = int(x // cell), int(y // cell)
            for gx in (cx - 1, cx, cx + 1):
                for gy in (cy - 1, cy, cy + 1):
                    for i in cells.get((gx, gy), ()):
                        px, py = place(i)
                        d = (math.hypot((x - px) * scale[i][0], (y - py) * scale[i][1]), repr(n), n)
                        if d[0] <= within:
                            near[i].append(d)
        ends_of = set(border.values())

        def leads_on(n, away: bool) -> bool:
            """Whether a car gets ``TIE_LEADS_M`` of road away from the node (or to it), or to
            a border node: not a dead end of a one-way quay road."""
            seen, todo, length = {n}, [n], 0.0
            kx, ky = scale_of(nodes[n][1])
            while todo:
                u = todo.pop()
                for l in at[u]:
                    v = l.b if l.a == u else l.a
                    travel = TRAVEL[l.word & 0x18]
                    if v in seen or (travel and (travel == 1) != ((l.a == u) == away)):
                        continue
                    length += math.hypot((nodes[v][0] - nodes[u][0]) * kx, (nodes[v][1] - nodes[u][1]) * ky)
                    if length >= TIE_LEADS_M or v in ends_of:
                        return True
                    seen.add(v)
                    todo.append(v)
            return False
        best = {}
        for i, found in near.items():
            found.sort(key=lambda d: d[:2])
            best[i] = next((d for d in found[:TIE_TRIES] if leads_on(d[2], True) and leads_on(d[2], False)), found[0])
        for i in landings:
            if i in best:
                node_of[i] = best[i][2]
                counts["landings"] += 1
                counts["tie_m"] = max(counts["tie_m"], round(best[i][0], 1))
            else:
                counts["alone"] += 1
        # no more links at a node than the disc has anywhere (MAX_NODE_LINKS): where the
        # ferries of the landings tied to a road node would be too many there, each of
        # those landings stays a node of its own at its old place, a short leg from the road
        tied = collections.defaultdict(list)
        for i in landings:
            if i in best:
                tied[node_of[i]].append(i)
        roads_at = collections.Counter(n for l in links.values() for n in (l.a, l.b) if n in tied)
        for n, here in tied.items():
            if roads_at[n] + sum(degree[i] for i in here) > MAX_NODE_LINKS:
                for i in here:
                    legs[i] = n
                    node_of[i] = ("ferry", old.points[i].recordOffset)
                    nodes[node_of[i]] = place(i)
    lid = max((k for k in links if isinstance(k, int)), default=-1) + 1

    def add(e, a, b):
        nonlocal lid
        ad = e.attributeDecoding
        links[lid] = xac_tile.TileLink(lid, a, b, ad["expandedDictionaryWord"],
                                       tuple(ad["pairWords"] or ()), tuple(ad["listWords"] or ()))
        info[lid] = dict(tags=None, old=(e.recordOffset, True), names=list(e.nameIDs), ferry=True,
                         level=(ad["expandedDictionaryWord"] >> 24 & 3) or 4)
        (ax, ay), (bx, by) = nodes[a], nodes[b]
        k = scale_of(ay)
        counts["km"] += math.hypot((bx - ax) * k[0], (by - ay) * k[1]) / 1000
        counts["links"] += 1
        lid += 1
    # a landing's leg to its road node: as the landing's main ferry (the lowest class, then
    # the highest level), so the way from the road to every ferry there is that ferry's
    for i, n in sorted(legs.items()):
        here = [e for e in ferry if i in (e.from_, e.to)]
        main = min(here, key=lambda e: (e.attributeDecoding["expandedDictionaryWord"] & 7,
                                        -((e.attributeDecoding["expandedDictionaryWord"] >> 24 & 3) or 4), e.recordOffset))
        add(main, node_of[i], n)
        info[lid - 1]["level"] = max((e.attributeDecoding["expandedDictionaryWord"] >> 24 & 3) or 4 for e in here)
        counts["legs"] += 1
    for e in ferry:
        span = ferry_span(place(e.from_), place(e.to), planes)
        if span is None:
            continue                    # another piece's
        ends = []
        for i, (xy, line) in zip((e.from_, e.to), span):
            if line is not None:        # the link goes on beyond a line of the piece
                ends.append(cuts.get((e.recordOffset,) + line))
                continue
            if i not in node_of:
                node_of[i] = ("ferry", old.points[i].recordOffset)
                nodes[node_of[i]] = place(i)
            ends.append(node_of[i])
        if None in ends:
            counts["cut"] += 1
            continue
        if ends[0] == ends[1]:
            continue                    # both landings at one road node: nothing to cross
        add(e, ends[0], ends[1])
    counts["km"] = round(counts["km"], 1)
    return counts


LOOP_M = 3000.0         # a landing's loop of road on the ferry's levels: a way round this long at most


def car_roads(links: dict, info: dict) -> dict:
    """{node: its links} over the roads a car drives far from a trip's ends: no ferry, no
    closed link, none of the closed class, no restricted road."""
    at = collections.defaultdict(list)
    for lid, l in links.items():
        i = info[lid]
        if i.get("ferry") or l.word & 0x18 == 0x18 or l.word & 7 >= ae.CLOSED_CLASS or ae.restricted(i["tags"]):
            continue
        at[l.a].append(l)
        at[l.b].append(l)
    return at


def landing_loop(nodes: dict, at: dict, start, reach: float = LOOP_M) -> tuple:
    """(links, nodes to keep) of the shortest way a car has from a ferry's landing over
    the roads (``at``: ``car_roads``) and back to it without turning round on the spot:
    out by a road, round a loop (a roundabout, a block) and back, each one-way street
    the right way. The nodes to keep are two inside the round (one where it has two
    links), so that no link of a higher level starts and ends at one node. Without such
    a way within ``reach`` metres: the road from the landing to the first node where
    roads part, and no node. ((), ()) for a landing without a road."""
    import heapq
    if not at.get(start):
        return (), ()
    kx, ky = scale_of(nodes[start][1])

    def out_of(u):
        for l in sorted(at[u], key=lambda l: repr(l.id)):
            travel = TRAVEL[l.word & 0x18]
            if travel and (travel == 1) != (l.a == u):
                continue
            v = l.b if l.a == u else l.a
            yield l, v, math.hypot((nodes[v][0] - nodes[u][0]) * kx, (nodes[v][1] - nodes[u][1]) * ky)
    best, back, heap, k = {}, {}, [], 0
    for l, v, d in out_of(start):
        if v != start and d < best.get((v, l.id), reach + 1):
            best[(v, l.id)] = d
            back[(v, l.id)] = None
            heapq.heappush(heap, (d, k, v, l.id))
            k += 1
    end = None
    while heap:
        d, _, u, came = heapq.heappop(heap)
        if d > best.get((u, came), -1):
            continue
        if u == start:
            end = (u, came)
            break
        for l, v, step in out_of(u):
            if l.id == came or d + step > reach:
                continue
            if d + step < best.get((v, l.id), reach + 1):
                best[(v, l.id)] = d + step
                back[(v, l.id)] = (u, came)
                heapq.heappush(heap, (d + step, k, v, l.id))
                k += 1
    if end is None:
        # no way round: the road to the first node where roads part (or its end)
        way, u, came = [], start, None
        while len(way) < 200:
            onward = [(l, v) for l, v, _ in out_of(u) if l.id != came]
            if not onward or (u != start and len(at[u]) != 2):
                break
            way.append(onward[0][0].id)
            u, came = onward[0][1], onward[0][0].id
        return tuple(way), ()
    walk = []                                           # (link, node reached), from the landing
    while end is not None:
        walk.append((end[1], end[0]))
        end = back[end]
    walk.reverse()
    count = collections.Counter(lid for lid, _ in walk)
    once = [k for k, (lid, _) in enumerate(walk) if count[lid] == 1]       # the round itself
    inner = [walk[k][1] for k in once[:-1]]             # its nodes but the one it closes at
    keep = {inner[len(inner) // 3], inner[2 * len(inner) // 3]} if inner else set()
    return tuple(dict.fromkeys(lid for lid, _ in walk)), tuple(sorted(keep - {start}, key=repr))


def ferry_levels(nt, quays=None) -> tuple:
    """({level: links}, nodes to keep, {border node: level}) for levels 2 to 4: what the
    old disc's ferries need of a tile's higher levels beside the through routes
    (``level_selection``, ``group_selection``), and the border nodes where its ferries
    end with the highest level of each.

    - A ferry or car-train link of the old disc is on the levels the disc had it on
      (``add_ferries`` notes the level). A level of a build is the through routes between
      its border nodes, and a ferry that ends on an island is on none: Skiathos' ferry
      from Volos was on no level above 1, its border node at sea a dead end of level 2.
    - Where such a link lands, the landing's loop of road is on the ferry's levels too
      (``landing_loop``). V19 has it at every landing: Skiathos' level 2 is the ferry,
      190 m of road and a loop of three links; Naxos' a loop of 130 m, Santorini's the
      road up the cliff. With the landing a node of level 2 that no road of the level
      reaches, the unit found no route from Athens to Naxos town, 600 m from the quay,
      and one to the quay itself (Dec 29).
    - ``quays``: {border node: level}, where a ferry of another tile ends at a border
      node of this one (``ferry_quays``; the tile cannot see it on its own): the loop is
      this tile's. Parikia's ferries are the sea tile's and end at the quay's border
      node; V19 has 90 m of road and a loop of three links there on Paros' level 2."""
    tile, info = nt.tile, nt.link_info
    levels, keep, top = {2: set(), 3: set(), 4: set()}, set(), {}
    for lid, l in tile.links.items():
        i = info.get(lid) or {}
        if not i.get("ferry"):
            continue
        level = i.get("level", 1)
        for k in range(2, level + 1):
            levels[k].add(lid)
        if level > 1:
            for n in (l.a, l.b):
                top[n] = max(top.get(n, 1), level)
    ends = {n: level for n, level in top.items() if n in tile.border}
    for n, level in (quays or {}).items():
        if n in tile.border:
            top[n] = max(top.get(n, 1), level)
    at = car_roads(tile.links, info) if top else {}
    for n in sorted((n for n in top if n in at), key=repr):
        loop, nodes = landing_loop(tile.nodes, at, n)
        for k in range(2, top[n] + 1):
            levels[k].update(loop)
        keep.update(nodes)
    return levels, keep, ends


def ferry_quays(places, ends: dict) -> dict:
    """{tile: {border node: level}}: the border nodes where another tile's ferry ends,
    with the ferry's highest level (``ferry_levels``' ``quays``). ``places``: the border
    nodes that are one place, [(tile, node), ...] each; ``ends``: {tile: {border node:
    level}} of the tiles' own ferries."""
    out = collections.defaultdict(dict)
    for v in places:
        for t, n in v:
            level = max((ends.get(t2, {}).get(n2, 1) for t2, n2 in v if t2 != t), default=1)
            if level > ends.get(t, {}).get(n, 1):
                out[t][n] = level
    return dict(out)


PORT_ROUNDS = 4         # a port's way is followed through this many tiles (build_group)
PORT_BORDERS = 3            # a port's way that finds no road of its class in a tile goes on at this many border nodes, the nearest
PORT_WAY_M = 3000.0     # a ferry's landing is joined to a road of the ferry's class over a way this long


def ferry_ends(links: dict, info: dict) -> dict:
    """{node: routing class} where the ferries among a tile's links (``add_ferries``) meet its
    roads or its border: the ends that are not nodes at sea, each with its best ferry's class."""
    out = {}
    for lid, l in links.items():
        if info[lid].get("ferry"):
            for n in (l.a, l.b):
                if not (isinstance(n, tuple) and n and n[0] == "ferry"):
                    out[n] = min(out.get(n, 7), l.word & 7)
    return out


def port_ways(nodes: dict, links: dict, info: dict, starts: dict, reach: float = PORT_WAY_M,
              border=(), passed: Optional[dict] = None) -> dict:
    """{link: routing class}: the roads between a ferry's landing and the network, with the
    ferry's class. ``starts``: {node: the ferry's routing class} (``ferry_ends``, and the
    border nodes where a neighbouring tile's ferry ends).

    The disc gives the way out of a port the class of its ferry (Iraklio: class 1 from the
    quay to the coast road), and the unit drives a long route only over links of the
    upper classes far from its ends. OSM has the roads of a port as service roads, class
    6 here, so the ferry would end in roads no long route may take, and the class
    networks cannot raise them: they work on the main roads alone (``class_view``).

    From each start the shortest way over the tile's roads that cars may use, in the
    direction of travel, to the nearest road of the ferry's class or better, and the
    shortest way back from one; each at most ``reach`` metres. Their links of a lower class
    rise to the ferry's. Where no such road is that near, the same to the nearest road of
    class 3 (the lowest class of the group's networks), and failing that to the nearest
    main road of any class, with class 3: ``attribute_encode.connect_directed`` joins
    them to the rest over the main roads. For a ferry of class 0-3 the road must be a main
    road by OSM's type (motorway to tertiary), as the group's networks hold nothing else
    below class 4: a street with the class of the old disc's port road is not the network
    (Chios: a residential street of class 2 at the quay, and the island's roads of
    classes 2 and 3 all sank to 4 on the first build). For a ferry of class 4 or 5 any
    road counts but a service road or a track. A ferry of class 6 or 7 raises nothing.

    The way out and the way back are looked for each on its own: the roads of a port are
    often one-way, in at one end of the quay and out at the other. Where the tile has no
    road of the ferry's class that near, the port's roads may go on in the next tile: the
    ways to the nearest border nodes (``border``, old and new; ``PORT_BORDERS`` of them)
    rise to the ferry's class as well, and the next tile takes them from there
    (``passed``, in place: {border node: the ferry's class}; ``border_ports``). At
    Mytilini the one-way road along the quay leaves the island's tile for the sea's at
    the ferry's border node and comes back 60 m on, at a border node the new roads make.
    A road in the tile comes first: a way that ended at the first border node went from
    tile to tile around the quay and never reached the town."""
    import heapq
    out = {}
    if not starts:
        return out
    border = set(border)
    at = collections.defaultdict(list)
    for lid, l in links.items():
        if (l.a != l.b and not info[lid].get("ferry") and l.word & 0x18 != 0x18 and l.word & 7 <= ae.CLOSED_CLASS
                and not ae.restricted(info[lid]["tags"])):
            at[l.a].append(lid)
            at[l.b].append(lid)
    cls = lambda lid: out.get(lid, links[lid].word & 7)

    def network(lid, target: int, main: bool) -> bool:
        tags = info[lid]["tags"]
        if tags is None or cls(lid) > target:
            return False
        if main:
            return ae.main_road_class(tags) is not None
        return tags.get("highway") not in ("service", "track")

    def way(start, target: Optional[int], main: bool, away: bool):
        """The links from ``start`` to the nearest road of the network (``target``: its
        class at most), or None; with ``target`` None the ways to the nearest border
        nodes instead, [(links, border node)]."""
        kx, ky = scale_of(nodes[start][1])
        dist, came, heap, count, leave = {start: 0.0}, {}, [(0.0, 0, start)], 0, []

        def back(u):
            found = []
            while u in came:
                lid, u = came[u]
                found.append(lid)
            return found
        while heap:
            d, _, u = heapq.heappop(heap)
            if d > dist[u]:
                continue
            if target is not None and any(network(lid, target, main) for lid in at[u]):
                return back(u)
            if target is None and u != start and u in border:
                leave.append((back(u), u))      # the next tile goes on from here
                if len(leave) == PORT_BORDERS:
                    break
                continue
            for lid in at[u]:
                l = links[lid]
                v = l.b if l.a == u else l.a
                travel = TRAVEL[l.word & 0x18]
                if travel and (travel == 1) != ((l.a == u) == away):
                    continue                    # one-way against the search
                nd = d + math.hypot((nodes[v][0] - nodes[u][0]) * kx, (nodes[v][1] - nodes[u][1]) * ky)
                if nd <= reach and nd < dist.get(v, float("inf")):
                    count += 1
                    dist[v], came[v] = nd, (lid, u)
                    heapq.heappush(heap, (nd, count, v))
        return leave if target is None else None
    for start, first in sorted(starts.items(), key=lambda kv: (kv[1], repr(kv[0]))):
        if first >= ae.CLOSED_CLASS or start not in at:
            continue
        low = ae.LEVELS[-1]
        tries = [(first, first)]                # (the road's class at most, the way's class)
        if first < low:
            tries.append((low, low))
        if first <= low:
            tries.append((ae.CLOSED_CLASS, low))
        for away in (True, False):
            for k, (target, to) in enumerate(tries):
                found = way(start, target, first <= low, away)
                if found is not None:
                    for lid in found:
                        if cls(lid) > to:
                            out[lid] = to
                    break
                if k == 0 and border:
                    # no road of the ferry's class in this tile: the port's roads may go on
                    # in the next, which takes them from the border nodes (with the
                    # ferry's class up to there)
                    for found, end in way(start, None, False, away):
                        for lid in found:
                            if cls(lid) > first:
                                out[lid] = first
                        if passed is not None:
                            passed[end] = min(passed.get(end, first), first)
    return out


def scale_of(y: float) -> tuple:
    """Metres per native unit east and north at the latitude of ``y``."""
    return 111195.0 / 72000.0 * math.cos(math.radians(y * 0.000009)), 0.000009 * 111195.0


def old_ports(disc, member_name: str, keys) -> dict:
    """{record offset: (x, y)} for border nodes (``keys``) that no road of the new tile
    reaches: the far end of the old road from each, followed through nodes with two
    roads. Such a crossing is a ferry in nearly every case (Tallinn-Helsinki leaves
    EE03 at sea, 41 km from the port), and the far end is its port."""
    from .geometry import GeometryDecoder
    keys = set(keys)
    if not keys:
        return {}
    member = next((m for m in disc.members if m.name == member_name), None)
    if member is None:
        return {}
    old = GeometryDecoder.decode(disc, member, plain=True)
    index = {p.recordOffset: i for i, p in enumerate(old.points)}
    at = collections.defaultdict(list)
    for e in old.edges:
        at[e.from_].append(e.to)
        at[e.to].append(e.from_)
    ports = {}
    for key in keys & set(index):
        start = index[key]
        prev, cur = None, start
        for _ in range(100000):
            nxt = [n for n in at[cur] if n != prev]
            if cur != start and len(at[cur]) != 2 or not nxt or nxt[0] == start:
                break                   # a junction, the road's end or back where it began
            prev, cur = cur, nxt[0]
        if cur != start:
            ports[key] = (old.points[cur].x, old.points[cur].y)
    return ports

def new_tile_input(disc, member_name: str, osm, sides, templates: Optional[ae.Templates] = None,
                   include=None, simplify_m: Optional[float] = None, graph=None, region=None) -> NewTile:
    """``graph``: the tile's ``osm_tile.tile_graph_from_osm`` when the caller has it
    already (``build_group`` marks new border nodes in it). ``region``: for a half of a
    split tile, the test for its side of the line: only the old border nodes there are
    its own."""
    from .geometry import GeometryDecoder
    from .model_osm import link_from_tags
    from . import osm_tile
    member = next(m for m in disc.members if m.name == member_name)
    old = GeometryDecoder.decode(disc, member)
    position = {p.recordOffset: i for i, p in enumerate(old.points)}
    records = {r.recordOffset: r for r in old.records}
    old_border, inward = old_border_nodes(disc, member_name, old)
    if region is not None:
        old_border = {key: xy for key, xy in old_border.items() if region(xy)}
    options = {"include": include} if include else {}
    if simplify_m is not None:
        options["simplify_m"] = simplify_m
    if graph is None:
        graph = osm_tile.tile_graph_from_osm(osm, sides, old_border, inward=inward, **options)
    templates = templates or learn_templates(disc, member_name, osm)
    # slip roads OSM leaves without a direction that cannot be driven one way (two_way_traps)
    glinks = graph.links
    trapped = two_way_traps(glinks, set(graph.border) | set(graph.free_cuts) | set(graph.new_border))
    if trapped:
        glinks = [(lid, a, b, dict(tags, oneway="no") if lid in trapped else tags, wid)
                  for lid, a, b, tags, wid in glinks]
    segs = [(lid, graph.nodes[a], graph.nodes[b]) for lid, a, b, tags, wid in glinks if wid is not None]
    matched = ae.match_segments(segs, old)
    # a piece of a new roundabout on a plain old road (or the reverse) is not that road
    tags_of = {lid: tags for lid, a, b, tags, wid in glinks}
    matched = {lid: m for lid, m in matched.items()
               if ae.may_inherit(tags_of[lid], tuple(m[0].attributeDecoding["pairWords"] or ()),
                                 m[0].attributeDecoding["expandedDictionaryWord"])}
    old_edges = {e.recordOffset: e for e in old.edges}
    edges_at = collections.defaultdict(list)
    for e in old.edges:
        edges_at[e.from_].append((e, 0))
        edges_at[e.to].append((e, 1))

    beside = beside_one_way(glinks, graph.nodes)
    links, info = {}, {}
    for lid, a, b, tags, wid in glinks:
        if wid is None:                 # connector to an unreached border node
            key = graph.border[a]
            e, end = min(edges_at[position[key]], key=lambda ee: bool(
                len(ee[0].attributeDecoding["pairWords"] or ()) > 1 and ee[0].attributeDecoding["pairWords"][1] & FERRY_BITS))
            ad = e.attributeDecoding
            word = ad["expandedDictionaryWord"] if end == 0 else _flip(ad["expandedDictionaryWord"])
            links[lid] = xac_tile.TileLink(lid, a, b, word, tuple(ad["pairWords"] or ()),
                                           tuple(ad["listWords"] or ()))
            info[lid] = dict(tags=None, old=(e.recordOffset, end == 0), names=list(e.nameIDs))
            continue
        link = link_from_tags(lid, a, b, [], tags, wid)
        if lid in matched:
            e, same = matched[lid]
            ad = e.attributeDecoding
            word = ad["expandedDictionaryWord"] if same else _flip(ad["expandedDictionaryWord"])
            word = ae.inherit(word, (), link, tags, osm_two_way=lid not in beside)
            pair, lst = tuple(ad["pairWords"] or ()), tuple(ad["listWords"] or ())
            info[lid] = dict(tags=tags, old=(e.recordOffset, same), names=list(e.nameIDs))
        else:
            word, pair, lst = ae.encode(link, tags, templates)
            info[lid] = dict(tags=tags, old=None, names=[])
        links[lid] = xac_tile.TileLink(lid, a, b, word, pair, lst)
    # the disc's ferries and car trains, which OSM's roads do not hold (add_ferries)
    nodes = dict(graph.nodes)
    ferries = add_ferries(old, nodes, links, info, {key: n for n, key in graph.border.items()}, half_planes(sides),
                          {key[0][1:]: n for n, key in graph.free_cuts.items()
                           if isinstance(key[0], tuple) and key[0][:1] == ("ferry",)})
    # A piece without a disc link under it, on a way that has one elsewhere: the attributes
    # of the nearest matched piece along the way (same OSM way, same tags), not the
    # template's. Otherwise the road class changes back and forth along one road, which
    # cuts the long-distance links there and sends the class-limited searches elsewhere.
    by_way = collections.defaultdict(list)
    for lid, a, b, tags, wid in glinks:
        if wid is not None:
            by_way[wid].append(lid)
    for lids in by_way.values():
        have = [k for k, lid in enumerate(lids) if info[lid]["old"]]
        if not have or len(have) == len(lids):
            continue
        for k, lid in enumerate(lids):
            if not info[lid]["old"]:
                like = links[lids[min(have, key=lambda h: abs(h - k))]]
                links[lid] = xac_tile.TileLink(lid, links[lid].a, links[lid].b, like.word, like.pair, like.lst)
                info[lid]["like"] = like.id
    # ... which is the disc's road at an old border node only where the disc's link there has
    # that class (unlike_at)
    unlike_at(links, info, {n: {e.attributeDecoding["expandedDictionaryWord"] & 7 for e, _ in edges_at[position[key]]}
                            for n, key in graph.border.items()})
    # A piece of a numbered road whose class would still come from a template: the class
    # of the nearest piece of that road that has the disc's (attribute_encode.even_classes)
    import math
    # a road OSM closes or restricts, of class 6 or 7 (a motorway section not yet opened):
    # no class network counts it, and none of the rules below raises it
    shut = {lid for lid, l in links.items() if l.word & 7 >= ae.CLOSED_CLASS and ae.restricted(info[lid]["tags"])}
    pieces = {}
    for lid, a, b, tags, wid in glinks:
        if wid is not None and lid not in shut:
            (ax, ay), (bx, by) = graph.nodes[a], graph.nodes[b]
            known = info[lid]["old"] or "like" in info[lid]
            pieces[lid] = (a, b, math.hypot(bx - ax, by - ay), links[lid].word & 7 if known else None, ae.road_numbers(tags))
    def with_class(lid, cls, why):
        _with_class(links, info, templates, lid, cls, why)
    for lid, cls in ae.even_classes(pieces).items():
        with_class(lid, cls, "evened")
    # a slip road is not less important than both roads it joins (attribute_encode.ramp_classes)
    slip = lambda lid: bool(links[lid].word & 0x400) or str((info[lid]["tags"] or {}).get("highway", "")).endswith("_link")
    for lid, cls in ae.ramp_classes({lid: (l.a, l.b, l.word & 7, slip(lid)) for lid, l in links.items()
                                     if lid not in shut}).items():
        with_class(lid, cls, "ramp")
    # ... and the network of every class in one piece, as on the disc (attribute_encode.connect_classes)
    length = lambda l: math.hypot(nodes[l.a][0] - nodes[l.b][0], nodes[l.a][1] - nodes[l.b][1])
    joined = ae.connect_classes({lid: (l.a, l.b, length(l), l.word & 7, bool(info[lid]["old"]) or info[lid]["tags"] is None,
                                       ae.main_road_class(info[lid]["tags"]))
                                 for lid, l in links.items() if lid not in shut},
                                set(graph.border) | set(graph.free_cuts))
    for lid, cls in joined.items():
        with_class(lid, cls, "joined")
    # the way out of each port has its ferry's class (port_ways)
    passed = {}
    for lid, cls in port_ways(nodes, links, info, ferry_ends(links, info), border=set(graph.border) | set(graph.new_border),
                              passed=passed).items():
        with_class(lid, cls, "port")
    border = {n: _old_tail(records[key]) for n, key in graph.border.items()}
    new_border = sorted(graph.new_border)   # a set of ("cut", n): in another order each run
    for n in new_border:                # the slots are filled when both tiles are laid out
        border[n] = list(NEW_BORDER_TAIL)
    from .turn_restrictions import from_osm
    forbidden, _ = from_osm(osm, {lid: (a, b, wid, links[lid].word) for lid, a, b, tags, wid in glinks})
    tile = xac_tile.TileInput(nodes, links, border, forbidden=forbidden)
    # how the old border nodes are attached: on a road of the new graph, by a connector
    # link, or not at all; "higher": the latter two among the nodes of levels 2-4, where
    # long-distance routes enter and leave the tile
    loose = {graph.border[a] for _, a, _, _, wid in glinks if wid is None} | set(graph.unmatched_border)
    joined = {"road": len(old_border) - len(loose),
              "connector": len(loose) - len(graph.unmatched_border), "alone": len(graph.unmatched_border),
              "higher": sum(1 for n, key in graph.border.items() if key in loose and (border[n][3] or border[n][4] & 0x7FFF)),
              "ends_at_edge": len(graph.free_cuts) - len(graph.new_border), "ways_added": graph.ways_added,
              "isolated_pieces": getattr(graph, "isolated", (0,))[0], "isolated_links": getattr(graph, "isolated", (0, 0))[1],
              "classes_evened": sum(1 for i in info.values() if "evened" in i),
              "classes_ramp": sum(1 for i in info.values() if "ramp" in i),
              "classes_joined": sum(1 for i in info.values() if "joined" in i),
              "ferries": dict(ferries, port_links=sum(1 for i in info.values() if "port" in i))}
    landings = tuple([l for l in part if region is None or region(l[:2])] for part in ferry_landings(old, old_border))
    # a port's way that leaves the tile at a border node: the ferry ends there for the next tile
    landings = (landings[0], sorted(set(landings[1]) | {tuple(nodes[n]) + (cls,) for n, cls in passed.items()
                                                        if n in graph.border}),
                sorted(((n, cls) for n, cls in passed.items() if n not in graph.border), key=repr))
    return NewTile(tile, info, dict(graph.border), {n: graph.free_cuts[n] for n in new_border}, joined,
                   templates=templates, landings=landings)


PARALLEL_M = 40.0          # beside_one_way: how far apart the two carriageways of one road lie at most
PARALLEL_RUN_M = 100.0     # ... and how long the other one runs beside at least


def beside_one_way(glinks, nodes) -> set:
    """The links of a main road OSM leaves two-way (``attribute_encode.two_way_main_road``)
    beside a way of the same name or number that OSM has one-way against the link's drawn
    direction, within PARALLEL_M, over at least PARALLEL_RUN_M of such ways, and with no
    one-way way of that name running the link's own way there. Such a link is likely the
    other carriageway with its oneway tag missing, and keeps the disc's direction
    (``inherit``): made two-way it would send drivers against the traffic. A junction's
    flared approach, where a short one-way piece runs beside the two-way road, is too short
    to count. Over the Czech inputs of Dec 25 this keeps 12 of the 569 links the rule would
    open (0.8 km, such as Lidicka and Banskobystricka in Brno and Pocernicka in Prague); over Lithuania and
    Latvia (Dec 28) 3 of 382."""
    def unit(a, b):
        (ax, ay), (bx, by) = nodes[a], nodes[b]
        n = math.hypot(bx - ax, by - ay)
        return ((bx - ax) / n, (by - ay) / n, n) if n else None
    def names(tags):
        return {tags.get("ref"), tags.get("name")} - {None, ""}
    cells, one_way = collections.defaultdict(list), {}
    for lid, a, b, tags, wid in glinks:
        tags = tags or {}
        ow = tags.get("oneway")
        if ow not in ("yes", "1", "true", "-1") or tags.get("junction") in ("roundabout", "circular") \
                or str(tags.get("highway", "")).endswith("_link") or not names(tags):
            continue
        u = unit(a, b)
        if u is None:
            continue
        dx, dy, n = u
        if ow == "-1":
            dx, dy = -dx, -dy
        one_way[lid] = (a, b, dx, dy, n, names(tags))
        (ax, ay), steps = nodes[a], int(n // (PARALLEL_M / 2)) + 1
        bx, by = nodes[b]
        for c in {(int((ax + (bx - ax) * k / steps) // PARALLEL_M), int((ay + (by - ay) * k / steps) // PARALLEL_M))
                  for k in range(steps + 1)}:
            cells[c].append(lid)
    out = set()
    for lid, a, b, tags, wid in glinks:
        if not ae.two_way_main_road(tags) or not names(tags):
            continue
        u = unit(a, b)
        if u is None:
            continue
        dx, dy, n = u
        (ax, ay), (bx, by) = nodes[a], nodes[b]
        mx, my = (ax + bx) / 2, (ay + by) / 2
        against, along = 0.0, False
        seen = set()
        for cx in range(int(mx // PARALLEL_M) - 1, int(mx // PARALLEL_M) + 2):
            for cy in range(int(my // PARALLEL_M) - 1, int(my // PARALLEL_M) + 2):
                for o in cells.get((cx, cy), ()):
                    if o in seen or o == lid:
                        continue
                    seen.add(o)
                    oa, ob, ex, ey, m, nm = one_way[o]
                    cos = dx * ex + dy * ey
                    if abs(cos) < 0.9 or not (nm & names(tags)):
                        continue
                    (px, py), (qx, qy) = nodes[oa], nodes[ob]
                    t = max(0.0, min(1.0, ((mx - px) * (qx - px) + (my - py) * (qy - py)) / (m * m)))
                    d = math.hypot(mx - px - t * (qx - px), my - py - t * (qy - py))
                    if not 3.0 < d <= PARALLEL_M:
                        continue
                    if cos < 0:
                        against += m
                    else:
                        along = True
        if against >= PARALLEL_RUN_M and not along:
            out.add(lid)
    return out


def two_way_traps(glinks, border=()) -> set:
    """The links of OSM slip roads (``motorway_link``) without a ``oneway`` tag that are
    to be two-way: OSM's default makes such a link one-way in its drawn direction
    (``model_osm._oneway``), and where that leaves a node that can be entered and not left
    (or left and not entered), the mapper meant no direction. Over a tile's graph
    (``glinks``: [(link, a, b, tags, way)]): the untagged slip-road links joined among
    themselves are a group, and a group with such a node (not a ``border`` node: the
    network goes on beyond) is two-way as a whole, unless a link of it is closed to
    traffic (``attribute_encode.restricted``). A ramp that is one half of a pair leads
    on, and stays one-way.

    At the north end of the open A2 over the Preseka pass (MK00, 41.480,20.818, OSM of
    Dec 2026) the northbound carriageway leaves over ramps to road R2246 that OSM draws
    towards the motorway: one-way, the northbound A2 had no way out at all. The class
    networks over the group could not join the 13 km of motorway, sank it to class 4
    (``connect_directed``), and Skopje-Ohrid ran 425 km over Demir Hisar against V19's
    184 (Dec 26). In the OSM extracts of Dec 2026 that group of 5 ways is the only one
    in North Macedonia, Croatia, Albania, Kosovo, Greece, Romania and Czechia."""
    from .model_osm import link_from_tags
    travel, untagged = {}, []
    for lid, a, b, tags, wid in glinks:
        if wid is None or not tags:
            travel[lid] = (a, b, 0)
            continue
        d = link_from_tags(lid, a, b, [], tags, wid).direction
        travel[lid] = (a, b, {"both": 0, "forward": 1, "backward": -1}.get(d, 2))
        if tags.get("highway") == "motorway_link" and "oneway" not in tags and travel[lid][2] in (1, -1):
            untagged.append(lid)
    if not untagged:
        return set()
    out, into = collections.Counter(), collections.Counter()
    for a, b, d in travel.values():
        if d in (0, 1):
            out[a] += 1
            into[b] += 1
        if d in (0, -1):
            out[b] += 1
            into[a] += 1
    tags_of = {lid: tags for lid, a, b, tags, wid in glinks}
    parent, at = {}, {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for lid in untagged:
        for n in travel[lid][:2]:
            parent[find(lid)] = find(at.setdefault(n, lid))
    groups = collections.defaultdict(set)
    for lid in untagged:
        groups[find(lid)].add(lid)
    return {lid for g in groups.values()
            if not any(ae.restricted(tags_of[x]) for x in g)
            and any(n not in border and not (out[n] and into[n]) for x in g for n in travel[x][:2]) for lid in g}


def unlike_at(links: dict, info: dict, disc_classes: dict) -> None:
    """Note ``"unlike"`` (the disc's classes there) on a piece that took its word from
    another piece of its way (``"like"``) and ends at an old border node where the
    disc's link has another class (``disc_classes``: {old border node: classes of the
    disc's links at it}). Such a piece is not the road the disc's slots there were
    chosen for (``_changed_at``): the A1 northbound at the Tempi tunnels crosses from
    GR32 into GR33 at 39.9682,22.6414, where V19 has a class-6 link and no level-3 slot;
    the piece took the motorway's class 0 from further along its way. Left as the disc's
    road, the pair stayed apart at level 3, level 3 had no northbound A1 through Tempi
    (the old road EO1 beside it, class 0 on the disc, is class 3 now), and the
    class-limited searches far from start and destination sent Larisa-Thessaloniki over
    Kozani and the Egnatia (313 km against V19's 154, Dec 26)."""
    for lid, l in links.items():
        if "like" not in info[lid]:
            continue
        for n in (l.a, l.b):
            have = disc_classes.get(n)
            if have and l.word & 7 not in have:
                info[lid]["unlike"] = sorted(have)
                break


def _with_class(links: dict, info: dict, templates, lid, cls: int, why: str) -> None:
    """Link ``lid`` with routing class ``cls``; ``info[lid][why]`` notes it."""
    from .model_osm import link_from_tags
    l, i = links[lid], info[lid]
    if cls == l.word & 7:
        return
    if i["tags"] is None or i["old"] or "like" in i:        # a disc word: only the class changes
        links[lid] = xac_tile.TileLink(lid, l.a, l.b, (l.word & ~7) | cls, l.pair, l.lst)
    else:
        word, pair, lst = ae.encode(link_from_tags(lid, l.a, l.b, [], i["tags"], 0), i["tags"], templates, cls=cls)
        links[lid] = xac_tile.TileLink(lid, l.a, l.b, word, pair, lst)
    i[why] = cls


TRAVEL = {0: 0, 0x08: 1, 0x10: -1, 0x18: 2}     # attribute bits 4-3 -> travel a -> b (2: closed)
OUTSIDE_M = 300.0           # border nodes that lead outside this near each other: one crossing


def low_motorways(nt: NewTile) -> dict:
    """{link: 0} of the tile's motorways (by OSM, and not restricted) with a lower class, on a
    road of the disc or not. The disc has motorways of class 1 (Czechia's D4, D6, D7, D10), and
    one opened since takes the class of the disc's roads under OSM's motorways of its tile, that
    of a main road where the disc has no motorway there: Poland's S61 had class 1 in three tiles
    and 0 before and behind them. A long route takes class 0 alone far from its ends, so
    Suwalki to Warszawa went via Bialystok, 325 km instead of 294.

    The new pieces alone will not do: a motorway of class 1 on the disc got class 0 wherever OSM's
    line has no disc road under it, and in Czechia the D1 from Vyskov to Hulin stayed at
    class 1, as its new pieces beyond joined the network another way (Dec 23). The group's class
    networks decide what a motorway is in the end: a stub that joins nothing sinks."""
    out = {}
    for lid, l in nt.tile.links.items():
        tags = nt.link_info[lid]["tags"] or {}
        if 0 < l.word & 7 < ae.CLOSED_CLASS and tags.get("highway") == "motorway" and not ae.restricted(tags):
            out[lid] = 0
    return out


def class_view(nt: NewTile) -> tuple:
    """What ``group_classes`` needs of a tile: ({link: (node a, node b, length, class,
    travel, the class of OSM's road type, place a, place b, a ferry)} for its main roads (by OSM's type or a class
    <= 3; a road OSM restricts only by its class), {old border node: place}, {link: class}
    raised before the group search (``low_motorways``), the old disc's ferries
    (``ferry_landings``), {node: place} for the nodes of the roads of the classes
    ``group_classes`` works on that came from OSM, when the tile or a neighbour may have a
    ferry landing, {link: (node a, node b, class, travel, place a, place b)} for the other
    roads at the nodes of slip roads). A piece's tenth entry: a slip road."""
    tile, pieces = nt.tile, {}
    raised = low_motorways(nt)
    for lid, l in tile.links.items():
        tags = nt.link_info[lid]["tags"]
        main = None if ae.restricted(tags) else ae.main_road_class(tags)
        cls = raised.get(lid, l.word & 7)
        if main is None and cls > ae.LEVELS[-1]:
            continue
        (ax, ay), (bx, by) = tile.nodes[l.a], tile.nodes[l.b]
        pieces[lid] = (l.a, l.b, math.hypot(bx - ax, by - ay), cls, TRAVEL[l.word & 0x18], main, (ax, ay), (bx, by),
                       bool(nt.link_info[lid].get("ferry")),
                       bool(l.word & 0x400) or str((tags or {}).get("highway", "")).endswith("_link"))
    # the other roads at the slip roads' nodes: what a slip road joins (slip_class.slip_classes)
    at_slip = {n for p in pieces.values() if p[9] for n in p[:2]}
    others = {lid: (l.a, l.b, l.word & 7, TRAVEL[l.word & 0x18], tile.nodes[l.a], tile.nodes[l.b])
              for lid, l in tile.links.items() if lid not in pieces and (l.a in at_slip or l.b in at_slip)}
    landings = tuple(map(tuple, getattr(nt, "landings", ((), ()))))
    # where the roads of each class are, for the search from a landing (``landing_nodes``):
    # in a tile with a landing, and in one with an old border node, where a neighbour's
    # ferry may land (``port_landings``); a tile's own class view otherwise stays small
    xy = {}
    if landings[0] or nt.old_of_border:
        for lid, (a, b, _, cls, travel, *_) in pieces.items():
            if cls <= ae.LEVELS[-1] and travel != 2 and nt.link_info[lid]["tags"] is not None:
                xy[a], xy[b] = tile.nodes[a], tile.nodes[b]
    return pieces, {n: tile.nodes[n] for n in nt.old_of_border}, raised, landings, xy, others


def border_ports(views: dict, pairs=()) -> dict:
    """{tile: {border node: routing class}}: the border nodes where another tile's ferry
    ends and the tile's own roads begin (Iraklio: the ferry is the sea tile's, the port the
    town's). The tile cannot see them on its own; ``port_view`` gives each its way out.
    Also the new border nodes (``pairs``: [[(tile, node), (tile, node)]]) where a port's
    way leaves the other tile (a view's part 3, third entry)."""
    ends = collections.defaultdict(dict)
    for t, view in views.items():
        for x, y, cls in (view[3][1] if len(view) > 3 else ()):
            ends[(x, y)][t] = min(ends[(x, y)].get(t, cls), cls)
    out = collections.defaultdict(dict)
    for t, view in views.items():
        for n, xy in view[1].items():
            if xy in ends and t not in ends[xy]:
                out[t][n] = min(ends[xy].values())
    partner = {}
    for a, b in pairs:
        partner[tuple(a)], partner[tuple(b)] = tuple(b), tuple(a)
    for t, view in views.items():
        for n, cls in (view[3][2] if len(view) > 3 and len(view[3]) > 2 else ()):
            if (t, n) in partner and partner[(t, n)][0] in views:
                t2, n2 = partner[(t, n)]
                out[t2][n2] = min(cls, out[t2].get(n2, cls))
    return dict(out)


def port_view(nt: NewTile, starts: dict) -> tuple:
    """What a tile's ``class_view`` gains by the ways out of its ports at border nodes
    (``starts``: ``border_ports``; ``port_ways``): ({link: piece}, {link: class} raised
    before the group search, {node: place}), as the view's parts 0, 2 and 4, and where
    such a way leaves the tile again, which are ends of the ferry for the tile beyond:
    the places (x, y, class) of old border nodes and (new border node, class) (the
    view's part 3)."""
    tile, passed = nt.tile, {}
    raised = port_ways(tile.nodes, tile.links, nt.link_info, starts, border=set(nt.old_of_border) | set(nt.new_border),
                       passed=passed)
    pieces, xy = {}, {}
    for lid, cls in raised.items():
        l, tags = tile.links[lid], nt.link_info[lid]["tags"]
        main = None if ae.restricted(tags) else ae.main_road_class(tags)
        if main is None and cls > ae.LEVELS[-1]:
            continue
        (ax, ay), (bx, by) = tile.nodes[l.a], tile.nodes[l.b]
        pieces[lid] = (l.a, l.b, math.hypot(bx - ax, by - ay), cls, TRAVEL[l.word & 0x18], main, False)
        if tags is not None:
            xy[l.a], xy[l.b] = tile.nodes[l.a], tile.nodes[l.b]
    return (pieces, raised, xy, sorted(tuple(tile.nodes[n]) + (cls,) for n, cls in passed.items() if n in nt.old_of_border),
            sorted(((n, cls) for n, cls in passed.items() if n not in nt.old_of_border), key=repr))


def port_landings(views: dict) -> list:
    """[(x, y, routing class)] of the old disc's ferry landings over the tiles of
    ``views`` ({tile: ``class_view``}), sorted: each tile's own, and the ends of ferries at
    border nodes where exactly one of the tiles there has the ferry (the other has the
    road: a port; where two have it the ferry crosses from tile to tile at sea). A place
    named twice has the best class."""
    best, ends, border = {}, collections.defaultdict(list), collections.Counter()
    for t, view in views.items():
        for xy in set(view[1].values()):
            border[xy] += 1
        if len(view) > 3:
            for x, y, cls in view[3][0]:
                best[(x, y)] = min(best.get((x, y), cls), cls)
            for x, y, cls in view[3][1]:
                ends[(x, y)].append(cls)
    for xy, classes in ends.items():
        if len(classes) == 1 and border[xy] > 1:
            best[xy] = min(best.get(xy, classes[0]), classes[0])
    return sorted(xy + (cls,) for xy, cls in best.items())


def landing_nodes(views: dict, landings, within: float = LANDING_M) -> list:
    """[(routing class, [(tile, node)])] for the ferry landings (x, y, routing class) that
    have a road near: the nodes of the tiles' main roads at most ``within`` metres from the
    landing, sorted. Of the parts of a class network that hold one of them, the longest
    leads outside (``attribute_encode.connect_directed``): where the old disc's ferry
    joined an island to the rest, the island's roads keep their classes."""
    if not landings:
        return []
    from math import ceil, cos, radians
    cell = 1000
    grid = collections.defaultdict(list)
    for t, view in views.items():
        for n, (x, y) in (view[4] if len(view) > 4 else {}).items():
            grid[(x // cell, y // cell)].append((t, n, x, y))
    out, ky = [], 0.000009 * 111195.0
    for x, y, cls in landings:
        kx = 111195.0 / 72000.0 * cos(radians(y * 0.000009))
        rx, ry = int(ceil(within / (kx * cell))), int(ceil(within / (ky * cell)))
        near = [(t, n) for i in range(int(x // cell) - rx, int(x // cell) + rx + 1)
                for j in range(int(y // cell) - ry, int(y // cell) + ry + 1)
                for t, n, px, py in grid.get((i, j), ()) if math.hypot((px - x) * kx, (py - y) * ky) <= within]
        if near:
            out.append((cls, sorted(near, key=repr)))
    return out


def group_classes(views: dict, pairs=(), report: Optional[dict] = None) -> dict:
    """{tile: {link: routing class}}: the changes that let every class network of the
    tiles built together be driven both ways (``attribute_encode.connect_directed``,
    docs/LONG-ROUTES.md). ``views``: {tile: ``class_view``}; the tiles are joined where
    their old border nodes share a place and at the new border node ``pairs``; an old
    border node without a partner among the tiles leads outside, to a place it shares
    with the other such nodes near it. Each tile has made its
    own networks one piece before (``connect_classes``), without the direction of travel
    and without its neighbours: a motorway junction's slip roads, a piece that took a
    side road's class, and the same across a tile edge are closed here. Before that a slip
    road takes the class of the lesser road it joins (``slip_class.slip_classes``)."""
    at = collections.defaultdict(list)
    for t, view in views.items():
        for n, xy in view[1].items():
            at[xy].append((t, n))
    joined = {tn: group[0] for group in at.values() if len(group) > 1 for tn in group}
    # the crossings outside: the border nodes without a partner, those within OUTSIDE_M of
    # each other one place (the carriageways of one road at a border)
    alone = sorted((xy, group[0]) for xy, group in at.items() if len(group) == 1)
    cells, place = collections.defaultdict(list), {}
    for k, (xy, tn) in enumerate(alone):
        cells[(int(xy[0] // OUTSIDE_M), int(xy[1] // OUTSIDE_M))].append(k)

    def find(k):
        while place.setdefault(k, k) != k:
            place[k] = place[place[k]]
            k = place[k]
        return k
    for k, ((x, y), _) in enumerate(alone):
        cx, cy = int(x // OUTSIDE_M), int(y // OUTSIDE_M)
        for i in (cx - 1, cx, cx + 1):
            for j in (cy - 1, cy, cy + 1):
                for m in cells.get((i, j), ()):
                    if m < k and math.hypot(alone[m][0][0] - x, alone[m][0][1] - y) <= OUTSIDE_M:
                        place[find(k)] = find(m)
    anchors = {tn: find(k) for k, (_, tn) in enumerate(alone)}
    for a, b in pairs:
        a, b = tuple(a), tuple(b)
        if a[0] in views and b[0] in views:
            joined[b] = joined[a] = joined.get(a, joined.get(b, a))
    # where a ferry of the old disc landed the roads lead outside too, from the ferry's
    # class on: an island keeps its main roads' classes. Without it every part that no road
    # joins to the largest sinks to class 4: Crete had no road of class 0-3, and the unit
    # found no route of 80 km there (Dec 28).
    landings = [(cls, sorted({joined.get(tn, tn) for tn in near}, key=repr))
                for cls, near in landing_nodes(views, port_landings(views))]
    pieces = {}
    for t, view in views.items():
        for lid, piece in view[0].items():
            pieces[(t, lid)] = tuple(joined.get((t, n), (t, n)) for n in piece[:2]) + tuple(piece[2:])
    levels = {}
    out = collections.defaultdict(dict)
    for t, view in views.items():
        if len(view) > 2 and view[2]:
            out[t].update(view[2])
    # the slip roads by what they join, before the networks are made drivable: that step
    # raises again what a network needs. After it the rule cut the networks apart (a
    # motorway's end turns round over its slip roads): the largest part of Czechia's class 0
    # that can be driven both ways fell from 2,899 km to 1,546 km, and 22 of 37 routes or more
    # were longer than V19's, with 11 before (Dec 30; docs/LONG-ROUTES.md).
    others = {(t, lid): tuple(joined.get((t, n), (t, n)) for n in o[:2]) + tuple(o[2:])
              for t, view in views.items() for lid, o in (view[5] if len(view) > 5 else {}).items()
              if (t, lid) not in pieces}
    slips = {}
    lowered = slip_class.slip_classes(pieces, others, report=slips)
    pieces = {key: p[:3] + (lowered.get(key, p[3]),) + p[4:] for key, p in pieces.items()}
    for (t, lid), cls in lowered.items():
        out[t][lid] = cls
    # NTG1_CLASSES: "python" keeps the passes over the network in Python (the reference),
    # "both" runs them both ways and demands the same classes and report
    import time
    mode, began = os.environ.get("NTG1_CLASSES", ""), time.time()
    found = ae.connect_directed(pieces, anchors, report=levels, compiled=False if mode in ("python", "both") else None,
                                landings=landings)
    if mode == "both":
        again, took, began = {}, time.time() - began, time.time()
        demand(ae.connect_directed(pieces, anchors, report=again, compiled=True, landings=landings) == found
               and again == levels,
               "The compiled passes of the class networks give other classes than Python's")
        if report is not None:
            report["both"] = "the class networks in Python (%d s) and compiled (%d s): the same classes and report" % (
                took, time.time() - began)
    for (t, lid), cls in found.items():
        out[t][lid] = cls
    if report is not None:
        report["slip_roads"] = dict(slips, lowered=len(lowered), kept=sum(1 for key in lowered if key not in found))
        report.update(levels=levels, links=sum(map(len, out.values())), tiles=len(out), main_road_links=len(pieces),
                      outside_places=len(set(anchors.values())), landings=len(landings))
    return dict(out)


def apply_classes(nt: NewTile, classes: dict) -> NewTile:
    """``nt`` with the classes of ``group_classes`` (in place; ``link_info`` notes them
    as "driven")."""
    for lid, cls in sorted(classes.items(), key=lambda kv: str(kv[0])):
        _with_class(nt.tile.links, nt.link_info, nt.templates, lid, cls, "driven")
    return nt


# -- level 2 ---------------------------------------------------------------------------------

TOP_LEVEL = 0x3000000       # attribute bits 25-24: the highest level a road is on, 4 as 0
DIRECTION_BITS = {0: 0, 1: 0x08, -1: 0x10, 2: 0x18}     # travel from -> to: bits 4-3


def settle_words(tile, transit: dict) -> None:
    """Bits 25-24 of the attribute words of a tile's links (in place): the highest level
    the road is on, 1, 2, 3, and 0 for level 4. ``transit``: {level: the links chosen for
    it}, for the levels above 1. V19 has no exception (all 477,707 links of 19 tiles in 10
    countries, harkis123 in #10; every level-1 link of Czechia's tiles, Dec 25). A word
    learned from another road or kept from the disc says so of the old network.

    (Bits 14 and 18, which V19 has only in the countries of Eastern Europe that were not
    mapped in full, stay as the templates have them.)"""
    top = {}
    for level, links in sorted(transit.items()):
        top.update(dict.fromkeys(links, level))
    for lid, l in tile.links.items():
        word = l.word & ~TOP_LEVEL | (top.get(lid, 1) & 3) << 24
        if word != l.word:
            tile.links[lid] = xac_tile.TileLink(lid, l.a, l.b, word, l.pair, l.lst)


def costliest_words(tile, network, levels, dictionary: list) -> None:
    """The words of a tile's links (in place) before levels 3 and 4 are chosen, for a size
    that no choice exceeds: 1 off the level-2 ``network``, and on it the level among 2 and
    ``levels`` (those above that the tile has) whose word takes the most override words
    (``xac_tile.attribute_entry``: none, one or two, by what the disc's dictionary holds).
    A link's word is all that the levels change of a node's bytes, and each link's own
    word decides its override words, so the bytes counted with these are at least those
    of any choice of levels 3 and 4."""
    settle_words(tile, {2: network})
    options = [lv & 3 for lv in levels]
    if not options:
        return
    cache: dict = {}
    cost = lambda w: len(xac_tile.attribute_entry(w, dictionary, cache)[1])
    for lid in network:
        l = tile.links[lid]
        words = [l.word] + [l.word & ~TOP_LEVEL | v << 24 for v in options]
        word = max(words, key=cost)                 # the level-2 word where none costs more
        if word != l.word:
            tile.links[lid] = xac_tile.TileLink(lid, l.a, l.b, word, l.pair, l.lst)


def level_border(tile, level: int) -> set:
    """Border nodes that also exist at ``level`` (their tail has a slot for it)."""
    at = 2 * level - 1
    return {n for n, tail in tile.border.items() if tail[at] or tail[at + 1] & 0x7FFF}


def level2_border(tile) -> set:
    return level_border(tile, 2)


def level_selection(tile, tables, level: int = 2, within: Optional[set] = None,
                    transit: Optional[set] = None, also=(), keep=()) -> tuple:
    """(transit links, runs, kept nodes, graph) of the new tile's network at ``level``:
    the through routes between the border nodes of that level. Level 4 leaves out the
    alternatives for route options (docs/XAC-ROUTING.md). ``within``: the links of the
    level below; the search runs on those, so the levels stay nested. ``transit``: the
    links when they were chosen over a group of tiles (``group_selection``). ``also``:
    nodes that count as border nodes of the level without a slot for it yet (the new
    border nodes: their slots follow from what is chosen here). ``keep``: nodes that stay
    nodes of the level wherever its network passes them (``ferry_levels``)."""
    from . import higher_levels as hl
    graph = xac_tile.routing_graph(tile)
    if within is not None:
        graph = hl.restricted(graph, within)
    graph.border = level_border(tile, level) | {n for n in also if n in tile.border}
    graph.keep = set(keep)
    if transit is None:
        transit = hl.transit_links(graph, tables, hl.ALL_LEVELS, (hl.is_tunnel,) if level < 4 else ())
    runs = hl.merged_links(graph, transit)
    kept = hl.kept_nodes(graph, transit) | {n for n in graph.border if n in graph.at}
    return transit, runs, kept, graph


def level2_selection(tile, tables) -> tuple:
    return level_selection(tile, tables, 2)


def without_level2(disc, tiles) -> list:
    """Those of ``tiles`` that have level 1 on the disc and no level 2 (19 tiles of V19:
    DE4W, FI1X, GR35…). A level the disc has not is not made for them (``build``), so no
    road of theirs is chosen for one: Greece's GR35, Mount Athos, has no road on the disc
    and 1002 links in OSM, and the layout refused the through routes found in them
    (Dec 22)."""
    from .subset import tile_table
    table = tile_table(disc, strict=False)
    number = {"ED722_" + c: t for t, c in enumerate(table.codes)}
    return [t for t in tiles if t in number and table.rows[(number[t], 1)][0] and not table.rows[(number[t], 2)][0]]


def one_side_slots(at: dict, partners: dict) -> dict:
    """``at`` ({place: [(tile, border node with a slot for the level)]}) with each place's
    partners in other tiles added (``partners``: the same for the nodes without the slot).

    The disc gives a pair of border nodes the slot of a level on one side only in places:
    on the A2 out of Bucharest the nodes at 44.4065,26.2169 and 44.4066,26.2181 have a
    level-3 slot in RO0E and none in RO0F, and V19's level 3 runs through both. Taken by
    their own slots the RO0E node was an outer crossing and the RO0F one nothing, so the
    three short RO0F pieces between them joined nothing at level 3, the search left them
    out, and every long trip from central Bucharest left north over Ploiesti
    (Bucharest-Iasi 657 km against V19's 386, Dec 26). A place is one place at the level
    when a side has the slot; a place where neither has it stays apart, as the disc has it."""
    out = {}
    for place, group in at.items():
        have = {t for t, _ in group}
        out[place] = group + [tn for tn in partners.get(place, ()) if tn[0] not in have]
    return out


def group_selection(tiles: dict, tables, level: int, within: dict, joins=(), also=(),
                    packed: Optional[bool] = None, ports: Optional[dict] = None, places=()) -> dict:
    """{tile: transit links} at level 3 or 4 for tiles built together (``tiles``: name ->
    TileInput, ``within``: name -> the links of the level below). The disc chooses these
    levels over a group of tiles, a country or several (docs/XAC-ROUTING.md): the tiles are
    joined at the border nodes they share at this level, and a link stays when a best route
    between two of the group's outer border nodes of the level uses it. With the whole
    group given this is the disc's rule; with a part of it the search still sees more than
    one tile at a time. ``joins``: pairs ((tile, node), (tile, node)) that are one place
    whatever their slots say: the new border nodes between two tiles of the group (a
    road that crosses where the disc has no border node; at level 2 only between the
    halves of a split tile, which is searched as the whole it was). ``also``: (tile,
    node) that are outer border nodes of the level without a slot for it (at level 2 a
    half's new border nodes towards other tiles). ``ports``: {(tile, node): (x, y)} for
    border nodes of the old disc that no new road reaches, with their port (``old_ports``):
    the node of the network nearest the port stands in for the crossing at this level.
    Without it a country whose crossings of a level are ferries has none: the Baltic
    group kept 16 level-4 links of V19's 1,008, all at the Polish border (Dec 25).
    ``places``: (x, y) of the old disc's junctions of this level (``old_junctions``); the
    network's node nearest each, within ``PLACE_M``, is a search end as well, so the level
    joins the places V19's did (with ports alone the Baltic level 4 ran Kaunas-Klaipeda-
    Siauliai, not Kaunas-Siauliai: Vilnius-Siauliai was 470 km).
    A country inside a group needs it at level 3 too: no best route between the western
    Balkans' outer crossings runs through Bosnia, which kept 18 level-3 links of V19's 568,
    and Banja Luka-Sarajevo was 1,305 km (Dec 26).

    With the compiled search (``native.through_kept``) the network is made as arrays
    (``_group_selection_packed``); ``packed=False`` makes it of objects as before, the
    tests' reference and the form for a computer without the library."""
    from math import cos, radians
    from . import higher_levels as hl
    from .local_records import GLink, Graph
    at = collections.defaultdict(list)              # place -> [(tile, border node of the level)]
    partners = collections.defaultdict(list)        # place -> [(tile, border node without the level)]
    for t, tile in tiles.items():
        nodes = tile.nodes                          # once a tile: a _GroupTile makes them anew each time
        of_level = level_border(tile, level)
        for n in tile.border:
            (at if n in of_level else partners)[nodes[n]].append((t, n))
    del nodes
    at = one_side_slots(at, partners)
    joined = {tn: group[0] for group in at.values() if len(group) > 1 for tn in group}
    inner = set()
    for a, b in joins:
        if a[0] in tiles and b[0] in tiles:
            joined[a] = joined[b] = a
            inner.update((a, b))
    lat0 = next(iter(next(iter(tiles.values())).nodes.values()))[1] * 0.000009
    kx, ky = 111195.0 / 72000.0 * cos(radians(lat0)), 0.000009 * 111195.0
    if ports:
        also = list(also) + port_nodes(tiles, level, within, joined, ports, kx, ky)
    if places:
        also = list(also) + place_nodes(tiles, within, joined, places, kx, ky)
    if packed is None:
        from . import native
        packed = native.through_kept() is not None
    if packed:
        return _group_selection_packed(tiles, tables, level, within, at, joined, inner, also, kx, ky)
    links, xy = {}, {}
    for t, tile in tiles.items():
        tile_links, nodes = tile.links, tile.nodes
        for i in within[t]:
            l = tile_links[i]
            ends = []
            for n in (l.a, l.b):
                node = joined.get((t, n), (t, n))
                xy[node] = (nodes[n][0] * kx, nodes[n][1] * ky)
                ends.append(node)
            links[(t, i)] = GLink((t, i), ends[0], ends[1], l.word, tuple(l.pair))
    # the tiles' turn restrictions: the routes chosen must be legal (higher_levels.transit_links)
    forbidden = {(joined.get((t, n), (t, n)), (t, f), (t, to)) for t, tile in tiles.items()
                 for n, f, to in getattr(tile, "forbidden", ()) if (t, f) in links and (t, to) in links}
    graph = Graph(links, xy, set(), forbidden)
    graph.border = {tn for group in at.values() if len(group) == 1 for tn in group
                    if tn in graph.at and tn not in inner}
    graph.border |= {tn for tn in map(tuple, also) if tn[0] in tiles and tn in graph.at and tn not in inner}
    used = hl.transit_links(graph, tables, hl.ALL_LEVELS, (hl.is_tunnel,) if level < 4 else (), in_order=True)
    out = {t: set() for t in tiles}
    for t, i in used:
        out[t].add(i)
    return out


def port_nodes(tiles: dict, level: int, within: dict, joined: dict, ports: dict, kx: float, ky: float) -> list:
    """(tile, node) of the level-below network nearest each port of ``ports`` whose border
    node has a slot for ``level`` and no road of that network, at most ``PORT_M`` away. A
    place two tiles share is left out: it is no border node of its own."""
    near, ended = _network_nodes(tiles, within, joined, kx, ky)
    want = [xy for (t, n), xy in sorted(ports.items(), key=repr)
            if t in tiles and (t, n) not in ended and n in level_border(tiles[t], level)]
    return _nearest_nodes(near, want, kx, ky, PORT_M)


def place_nodes(tiles: dict, within: dict, joined: dict, places, kx: float, ky: float) -> list:
    """(tile, node) of the level-below network nearest each of ``places`` (x, y), at most
    ``PLACE_M`` away: the old disc's junctions of the level (``old_junctions``)."""
    near, _ = _network_nodes(tiles, within, joined, kx, ky)
    return _nearest_nodes(near, list(places), kx, ky, PLACE_M)


def _network_nodes(tiles: dict, within: dict, joined: dict, kx: float, ky: float) -> tuple:
    near, ended = {}, set()
    for t, tile in tiles.items():
        nodes, links = tile.nodes, tile.links
        for i in within[t]:
            for n in (links[i].a, links[i].b):
                ended.add((t, n))
                if (t, n) not in joined:
                    near[(t, n)] = (nodes[n][0] * kx, nodes[n][1] * ky)
    return near, ended


def _nearest_nodes(near: dict, points: list, kx: float, ky: float, limit: float) -> list:
    """The node of ``near`` nearest each point, if within ``limit`` metres; each once, in
    the points' order. A grid of 2 km cells keeps it quick for many points."""
    if not near or not points:
        return []
    cell = 2000.0
    grid = collections.defaultdict(list)
    for tn, (x, y) in near.items():
        grid[(int(x // cell), int(y // cell))].append(tn)
    reach = int(limit // cell) + 1
    out, seen = [], set()
    for px, py in points:
        x, y = px * kx, py * ky
        cx, cy = int(x // cell), int(y // cell)
        best, bd = None, limit * limit
        for i in range(cx - reach, cx + reach + 1):
            for j in range(cy - reach, cy + reach + 1):
                for tn in grid.get((i, j), ()):
                    d = (near[tn][0] - x) ** 2 + (near[tn][1] - y) ** 2
                    if d <= bd and (best is None or d < bd or repr(tn) < repr(best)):
                        best, bd = tn, d
        if best is not None and best not in seen:
            seen.add(best)
            out.append(best)
    return out


def _group_selection_packed(tiles: dict, tables, level: int, within: dict, at: dict, joined: dict, inner: set,
                            also, kx: float, ky: float) -> dict:
    """``group_selection``'s network as arrays (``higher_levels.PackedGraph``) and its
    search on them: the same links in the same order, each with its two nodes' numbers.
    Only the nodes that may be asked for by name (the places two tiles share and the
    border nodes) have their name kept."""
    from . import higher_levels as hl
    from .local_records import PAIR_TUNNEL
    names_of = collections.defaultdict(dict)        # tile -> {node: its name where it is not (tile, node)}
    for (t, n), name in joined.items():
        names_of[t][n] = name
    asked = collections.defaultdict(set)            # tile -> the nodes that may be border nodes
    for group in at.values():
        for t, n in group:
            asked[t].add(n)
    also = [tuple(tn) for tn in also]
    for t, n in also:
        asked[t].add(n)
    net = hl.PackedGraph()
    named = {}                                      # name -> node, of the nodes above
    for t, tile in tiles.items():
        names, may, nodes, links = names_of.get(t, {}), asked.get(t, ()), tile.nodes, tile.links
        local, index = {}, {}
        for i in within[t]:
            l = links[i]
            ends = []
            for n in (l.a, l.b):
                k = local.get(n)
                if k is None:
                    name = names.get(n)
                    if name is None and n in may:
                        name = (t, n)
                    if name is None:
                        k = net.node()
                    else:
                        k = named.get(name)
                        if k is None:
                            k = named[name] = net.node()
                    local[n] = k
                    net.place(k, nodes[n][0] * kx, nodes[n][1] * ky)
                elif n in names:                    # a shared place is where its last link has it
                    net.place(k, nodes[n][0] * kx, nodes[n][1] * ky)
                ends.append(k)
            index[i] = net.link(ends[0], ends[1], l.word, bool(l.pair and l.pair[0] & PAIR_TUNNEL))
        for n, f, to in sorted(getattr(tile, "forbidden", ()), key=str):    # the tile's turn restrictions
            if n in local and f in index and to in index:
                net.forbid(local[n], index[f], index[to])
    border = [tn for group in at.values() if len(group) == 1 for tn in group if tn in named and tn not in inner]
    border += [tn for tn in also if tn[0] in tiles and tn in named and tn not in inner]
    net.border = {tn: named[tn] for tn in border}
    marks = hl.transit_marks(net, tables, hl.ALL_LEVELS, avoid_tunnels=level < 4)
    out, k = {}, 0
    for t in tiles:
        chosen = out[t] = set()
        for i in within[t]:
            if marks[k]:
                chosen.add(i)
            k += 1
    return out


MIDDLE_CLASS, MIDDLE_HOPS = 3, 8


def block_bands(tile, networks: dict) -> list:
    """Node sets for the seven block bands of a detailed tile (docs/XAC-WRITER.md, "Block
    bands"). ``networks``: {level: (links, border nodes)} for levels 2-4. The first three
    bands hold the level-4, level-3 and level-2 networks, each with the nodes one link away
    (the unit keeps only these blocks along a route corridor, and guidance needs the side
    roads of every junction). The middle band holds the more important local roads near
    them, with their neighbours; everything else goes last."""
    near = collections.defaultdict(set)
    best = {}
    for l in tile.links.values():
        near[l.a].add(l.b)
        near[l.b].add(l.a)
        for n in (l.a, l.b):
            best[n] = min(best.get(n, 7), l.word & 7)
    bands, seen = [], set()
    for level in (4, 3, 2):
        links, border = networks.get(level, ((), ()))
        core = {n for i in links for n in (tile.links[i].a, tile.links[i].b)} | set(border)
        band = (core | {m for n in core for m in near[n]}) - seen
        bands.append(band)
        seen |= band
    hops, frontier = dict.fromkeys(seen, 0), list(seen)
    for h in range(1, MIDDLE_HOPS + 1):
        nxt = []
        for n in frontier:
            for m in near[n]:
                if m not in hops:
                    hops[m] = h
                    nxt.append(m)
        frontier = nxt
    main = {n for n in hops if n not in seen and best.get(n, 7) <= MIDDLE_CLASS}
    middle = (main | {m for n in main for m in near[n]}) - seen
    slot = next((i for i in range(3) if bands[i]), 2)       # as on the disc: the middle band
    bands += [middle if i == slot else set() for i in range(3)]     # of the first network
    return bands


UNIT_BYTES = 32000                      # estimate up to which one block is tried (the format: 32,768)


def level2_tile(tile, runs, graph, tables, old_level2, dictionary, headers: Optional[list] = None,
                spare: Optional[list] = None, layout: Optional[dict] = None, region=None,
                new_tails: Optional[dict] = None, shrink: bool = False, sizes_only: bool = False) -> tuple:
    """Vector block payloads and LLinks of the new level-2 tile. ``old_level2``: the old
    ``_2`` member's decoded map and its first raw block (for the header and the border
    tails). ``headers``: the 56-byte headers of the level's old blocks when it has several
    (one block per header, more from ``spare`` block numbers when the data needs them;
    ``layout["added"]`` receives the numbers taken). For a half of a split tile:
    ``region`` keeps only the old border nodes on its side, ``new_tails`` gives the tails
    of new border nodes that exist at this level ({node: words}), ``shrink`` uses only the
    blocks the data needs.

    None when the level has neither a link nor a border node (a half of a split tile
    whose side has no through route and none of the parent's crossings at the level).
    ``sizes_only``: the estimated bytes of the level alone (0 for None)."""
    from .local_records import (SPEED_KMH, SPEED_LIMITS, WIDE_CONTROL, GLink, Graph, encode_base4,
                                short_records, wide_records, wide_words)
    from . import higher_levels as hl
    from .quantity_codec import decode_base4
    from .attributes import AttributeDictionary  # noqa: F401
    old_decoded, old_raw = old_level2
    old_tails = collections.defaultdict(list)       # place -> the tails of the level's old border nodes there
    for r in old_decoded.records:
        if r.pointIndex is not None:
            t = _old_tail(r)
            if t:
                p = old_decoded.points[r.pointIndex]
                if region is None or region((p.x, p.y)):
                    old_tails[(p.x, p.y)].append(t)
    new_tails = new_tails or {}
    nodes, links, cache, payloads, glinks = {}, {}, {}, {}, {}
    for i, run in enumerate(runs):
        (s, se), (t, te) = run[0], run[-1]
        a = graph.links[s].node(se)
        b = graph.links[t].node(1 - te)
        # speed of the run: mean speed over its links
        total = sum(graph.length(l) for l, _ in run) or 1.0
        hours = sum(graph.length(l) / SPEED_KMH[(tile.links[l].word >> 5) & 7] for l, _ in run)
        mean = total / hours if hours else SPEED_KMH[(tile.links[s].word >> 5) & 7]
        speed = next((k for k, lim in enumerate(SPEED_LIMITS) if mean > lim), 7)
        # the direction of the whole run, not of its first piece (a -> b is from -> to)
        w, pair = hl.level_link([tile.links[l].word for l, _ in run], [tile.links[l].pair for l, _ in run],
                                DIRECTION_BITS[hl.run_travel(graph, run)], speed)
        cost = run_cost(graph, tables, tile, run)
        index, extra = xac_tile.attribute_entry(w, dictionary, cache)
        extra = list(extra) + list(pair)
        suffix = [encode_base4(int(round(total))), encode_base4(int(cost))]
        payloads[i] = xv.LinkPayload(0, None, index, extra, [], suffix)
        glinks[i] = GLink(i, a, b, w, pair, (decode_base4(suffix[0]), decode_base4(suffix[1])))
        for n in (a, b):
            if n not in nodes:
                x, y = tile.nodes[n]
                nodes[n] = xv.LNode(n, x, y, [])
        nodes[a].links.append(("fwd", i))
        nodes[b].links.append(("rev", i))
    at_place = collections.defaultdict(list)
    for n, v in nodes.items():
        at_place[(v.x, v.y)].append(n)
    for place, those in at_place.items():
        taken = tails_of(those, old_tails.get(place, ()), tile.border)
        for n in those:
            nodes[n].tail = list(taken.get(n) or new_tails.get(n, []))
    # routing records over the level-2 links, by the level-1 rules with the runs' stored
    # length and cost (docs/XAC-ROUTING.md)
    from math import cos, radians
    lat0 = next(iter(tile.nodes.values()))[1] * 0.000009
    xy = {n: (v.x / 72000.0 * 111195.0 * cos(radians(lat0)), v.y * 0.000009 * 111195.0) for n, v in nodes.items()}
    # turn restrictions at the ends of runs: a run stands for its first and last level-1 link
    ends = {}
    for i, run in enumerate(runs):
        ends[(glinks[i].a, i)] = run[0][0]
        ends[(glinks[i].b, i)] = run[-1][0]
    forbidden2 = set()
    for n, v in nodes.items():
        here = [i for _, i in v.links]
        for f in here:
            for t in here:
                if f != t and (n, ends[(n, f)], ends[(n, t)]) in tile.forbidden:
                    forbidden2.add((n, f, t))
    g2 = Graph(glinks, xy, {n for n, v in nodes.items() if v.tail}, forbidden2)
    tails = {}
    for r in wide_records(g2):
        tails.setdefault((r.source, r.source_end), []).append(
            (WIDE_CONTROL, wide_words(g2, tables, r), r.target, 1 - r.target_end))
    for r in short_records(g2):
        tails.setdefault((r.source, r.source_end), []).append((r.control, [], r.target, 1 - r.target_end))
    for i, p in payloads.items():
        to_group, from_group = tails.get((i, 1), []), tails.get((i, 0), [])
        p.mode = (1 if from_group else 0) | (2 if to_group else 0)
        p.tail = to_group + from_group
        links[i] = xv.LLink(i, glinks[i].a, glinks[i].b, _L2Payload(i, p, glinks[i].b))
    # every old level-2 border node stays (the neighbours point at it), joined or not
    for (x, y), tails_here in old_tails.items():
        left = [t for t in tails_here if not any(nodes[n].tail == t for n in at_place.get((x, y), ()))]
        for k, tail in enumerate(left if len(tails_here) > 1 or not at_place.get((x, y)) else ()):
            nodes[("border2", x, y) + ((k,) if k else ())] = xv.LNode(("border2", x, y) + ((k,) if k else ()), x, y, [], tail=list(tail))
    if not nodes:
        return 0 if sizes_only else None    # no link and no border node: the tile has no such level
    from .turn_restrictions import encode, fitting
    per_node = {}
    for n, f, t in forbidden2:
        here = [i for _, i in nodes[n].links]
        if here.count(f) == 1 and here.count(t) == 1:
            per_node.setdefault(n, []).append((here.index(f), here.index(t)))
    for n, turns in per_node.items():
        turns = fitting(turns)
        if not turns:
            continue
        nodes[n].extended = True
        nodes[n].flags, nodes[n].metadata = encode(turns)
    # blocks: the curve order cut into equal parts, as many as the old tile has or the
    # data needs
    order = xac_tile.curve_order({n: (v.x, v.y) for n, v in nodes.items()})
    headers = list(headers or [old_raw[:56]])

    def size(n):
        v = nodes[n]
        words = 3 + len(v.metadata) + len(v.tail) + 1
        for kind, i in v.links:
            p = payloads[i]
            words += 2 + len(p.extra) + len(p.suffix) + sum(2 + len(x) for _, x, _, _ in p.tail) if kind == "fwd" else 2
        return int(2 * words * 1.04) + 1
    sizes = {n: size(n) for n in order}
    total = sum(sizes.values())
    if sizes_only:
        return total
    need = max(1, -(-total // xac_tile.BLOCK_BYTES))
    if len(headers) == 1 and total <= UNIT_BYTES:
        need = 1                        # a level that has one block keeps it while the data fits
    if shrink:
        headers = headers[:need]
    # a level of one block with no more to take (the unit of a tile at levels 3 and 4,
    # always one block) is tried in its block where the estimate is over: the estimate is
    # above the bytes (1.04 and a word a node), and the layout stops at the format's 32 KB
    # (``xac_vector.BlockTooLarge``). Where they do not fit, the tile has too much data for
    # its blocks, as at level 1: it is split (``TileTooLarge``), and the build goes on.
    # Luxembourg's LU00 stopped the build at level 3 with "about 32,562 bytes" (Dec 29).
    one = len(headers) == 1 and need > 1 + len(spare or ())
    if one:
        need = 1
    if need > len(headers) + len(spare or ()):
        raise xac_tile.TooMuchData("Too much data for the level's %d blocks (about %d bytes)" % (len(headers), total))
    added = list(spare[:need - len(headers)]) if need > len(headers) else []
    headers += [headers[-1][:32] + pack(">H", i) + headers[-1][34:] for i in added]
    demand(len(order) >= len(headers), "Fewer nodes than blocks at this level")
    parts, acc = [[]], 0
    for k, n in enumerate(order):
        left = len(order) - k           # every later block still gets a node
        if parts[-1] and len(parts) < len(headers) and (acc >= total * len(parts) / len(headers)
                                                         or left <= len(headers) - len(parts)):
            parts.append([])
        parts[-1].append(n)
        acc += sizes[n]
    blocks = [xv.LBlock(h, [part[i:i + xac_tile.GROUP_NODES] for i in range(0, len(part), xac_tile.GROUP_NODES)])
              for h, part in zip(headers, parts)]
    xac_tile.mark_extended(blocks, nodes, links)
    addresses: dict = {}
    try:
        out = xv.layout_blocks(blocks, nodes, links, addresses=addresses, share=True)
    except xv.BlockTooLarge as e:
        raise xac_tile.TooMuchData("Too much data for the level's %d blocks (about %d bytes%s): %s" % (
            len(headers), total, ", tried in one" if one else "", e)) from e
    if layout is not None:
        layout["added"] = added
    return out, addresses, nodes, links


def _level_tails(nt, level: int) -> dict:
    """The border nodes of ``nt`` (a tile's input) that exist at a level by build_group's
    mark, with their tails. ``nt.tails``: (old border node, level) that needs a tail though
    it has the slot."""
    wanted = getattr(nt, "tails", ())
    return {n: tail for n, tail in nt.tile.border.items() if len(tail) == 9 and (
        _has_slot(tail, level) if n in nt.new_border else _placeholder(tail, level) or (n, level) in wanted)}


def tails_of(nodes: list, tails, border: dict) -> dict:
    """{node: tail} for the nodes of a level at one place and the tails of the disc's border
    nodes of the level there. As a rule one of each. Where two roads cross on the edge of a
    tile, a border node of each is at the place: the tail that leads to the same node of the
    neighbour as the node's own does at level 1 (``border``) is its. By the place alone both
    had the one tail, and the neighbours' slots the other's address: the A4 at Wroclaw ran on
    into the road of the bridge over it, and a route to Katowice took 548 km, not 196."""
    if len(nodes) == 1 and len(tails) == 1:
        return {nodes[0]: tails[0]}
    own = {n: border[n] for n in nodes if len(border.get(n) or ()) == 9}
    out = {n: next(t for t in tails if t[1:3] == tail[1:3]) for n, tail in own.items() if any(t[1:3] == tail[1:3] for t in tails)}
    left = [t for t in tails if not any(t is x for x in out.values())]
    if len(left) == 1 and not out:                  # one tail and no node that has it at level 1: as before
        out = {n: left[0] for n in nodes}
    return out


def run_cost(graph, tables, tile, run) -> float:
    """Cost of a run of links as stored at level 2: length x cost per metre of every link
    plus the bend penalty between them (a single 20 m class-4 link stores 20 x 100)."""
    from .costs import CostTables
    linear = sum(graph.length(l) * tables.primaryValues[CostTables.primary_index(tile.links[l].word)]
                 for l, _ in run)
    heads = [graph.heading(l, e) for l, e in run]
    bend = sum(abs((b - a + 180) % 360 - 180) for a, b in zip(heads, heads[1:]))
    return linear + tables.auxiliaryValues[tile.links[run[0][0]].word & 7] * bend


class _L2Payload:
    def __init__(self, lid, p, target):
        self.lid, self.p, self.target = lid, p, target

    def __call__(self, addr):
        return self.p.words(self.lid, addr, addr[("N", self.target)][0])


LIST_MARGIN = 1000                      # native units (about a metre) around a path


def encode_references(runs, l2_addresses, l1_decoded, l1_block_offsets, l1_address_of,
                      cutoffs: Optional[tuple] = None, boxes: Optional[list] = None) -> bytes:
    """LAYER 1 VERWEISE for the links of a higher level (``runs`` in link-id order): anchors
    where the continuation rule of ``higher_levels.DetailedIndex`` would not follow the
    run, then the two block lists. ``cutoffs`` = (end of the first bands, end of the middle
    band) as block ordinals and ``boxes`` = the detailed blocks' bounding boxes: class 01
    lists the first-band blocks of the path's nodes and of the nodes one link away, class
    10 the other blocks before the second cutoff within ``LIST_MARGIN`` of the path (the
    unit keeps listed blocks along a route corridor). Without ``cutoffs``: the blocks of
    the path's nodes, and every other block."""
    from . import higher_levels as hl
    from .layer_reference_paths import IndexedPath, encode_layer1_references
    index = hl.DetailedIndex(l1_decoded, l1_block_offsets)
    block_at = {off: i for i, off in enumerate(l1_block_offsets)}
    node_block = {i: block_at[p.sectionOffset] for i, p in enumerate(l1_decoded.points)}
    paths = []
    nblocks = len(l1_block_offsets)
    for i, run in enumerate(runs):
        seq = [(l1_address_of[l], 1 if e == 0 else 0) for l, e in run]   # (record offset, orientation)
        commands, at = bytearray(), 0
        anchors = set()
        while at < len(seq):
            ro, o = seq[at]
            block = max(b for b, off in enumerate(l1_block_offsets) if off <= ro)
            anchors.add(block)
            extra, cur = 0, (ro, o)
            while at + 1 + extra < len(seq) and extra < 63:
                e = index.edges[cur[0]]
                rows = [r for r in index.at[e.to if cur[1] else e.from_] if r[1] != cur[0]]
                if not rows or len(rows) > 7:
                    break
                _, link, orient = min(rows, key=lambda r: index._class(r[1]))
                if (link, orient) != seq[at + 1 + extra]:
                    break
                extra += 1
                cur = (link, orient)
            word = (block << 16) | (o << 15) | ((ro - l1_block_offsets[block]) // 2) | (0x4000 if at == 0 else 0)
            commands += pack(">BI", extra, word)
            at += 1 + extra
        blocks, on_path = set(), set()
        for ro, o in seq:
            e = index.edges[ro]
            on_path.update((e.from_, e.to))
        for n in on_path:
            blocks.add(node_block[n])
        if cutoffs is None:
            k1 = sorted(blocks - anchors)
            k2 = sorted(set(range(nblocks)) - anchors - set(k1))
        else:
            for n in on_path:
                for _, link, _ in index.at[n]:
                    e = index.edges[link]
                    blocks.update(b for b in (node_block[e.from_], node_block[e.to]) if b < cutoffs[0])
            k1 = sorted(blocks - anchors)
            xs = [l1_decoded.points[n].x for n in on_path]
            ys = [l1_decoded.points[n].y for n in on_path]
            x0, y0, x1, y1 = min(xs) - LIST_MARGIN, min(ys) - LIST_MARGIN, max(xs) + LIST_MARGIN, max(ys) + LIST_MARGIN
            k2 = sorted(b for b in range(cutoffs[1]) if b not in anchors and b not in blocks
                        and boxes[b][0] <= x1 and boxes[b][2] >= x0 and boxes[b][1] <= y1 and boxes[b][3] >= y0)
        for cls, lst in ((1, k1), (2, k2)):
            prev = 0
            for b in lst:
                commands += bytes([(cls << 6) | (b - prev)])
                prev = b
        bi, w = l2_addresses[("L", i)]
        paths.append(IndexedPath(bi, w * 2, bytes(commands)))
    return _encode_paths(paths)


def _encode_paths(paths) -> bytes:
    """``encode_layer1_references`` without its absolute-only restriction."""
    rows, stream, count, previous = [], bytearray(), 0, None
    paths = sorted(paths, key=lambda p: (p.block_ordinal, p.descriptor))
    for p in paths:
        delta = p.descriptor - previous.descriptor if previous else 0
        if previous is None or p.block_ordinal != previous.block_ordinal or delta > 254 or len(rows[-1][3]) == 16:
            rows.append([p.block_ordinal, p.descriptor, len(stream), []])
        else:
            rows[-1][3].append(delta)
        stream += p.commands
        previous = p
    records = 0                         # anchors and block-list bytes
    for p in paths:
        at = 0
        while at < len(p.commands):
            records += 1
            at += 5 if p.commands[at] < 0x40 else 1
    index = b"".join(pack(">HHI16s", b, d, o, bytes(ds)) for b, d, o, ds in rows)
    payload = pack(">HH6I", 1, 0, len(rows), 48, len(index), records, 48 + len(index), len(stream))
    payload += index + stream + bytes(-len(stream) % 4)
    return b"LAYER 1 VERWEISE" + pack(">I", len(payload)) + payload


# -- the whole tile ----------------------------------------------------------------------

def _frame(name: str, payload: bytes) -> bytes:
    return name.encode("ascii").ljust(16, b" ") + pack(">I", len(payload)) + payload


def _sections_of(disc, member) -> list:
    return [(s.name, disc.read(member.offset + s.offset, s.size)) for s in disc.inspect(member).sections]


def _assemble(sections: list) -> tuple:
    """Member bytes and section offsets from [(name, framed bytes)]."""
    out, offsets = bytearray(), []
    for name, data in sections:
        offsets.append((name, len(out), len(data)))
        out += data
    return bytes(out), offsets


def unit_entry(raw: bytes, tile_number: int, b: bool):
    """(entry index, offset, size) of a tile's vector blocks in a ``.b`` container or of its
    references in a ``.v`` container; None if the container has no such tile."""
    stride = 16 if b else 12
    for i in range(unpack_from(">H", raw, 22)[0]):
        at = 24 + stride * i
        if unpack_from(">H", raw, at)[0] == tile_number:
            return (i,) + unpack_from(">2I", raw, at + 4)
    return None


def replace_unit(raw: bytes, tile_number: int, b: bool, section: bytes) -> bytes:
    """A ``.b`` / ``.v`` container with the tile's vector block / references replaced by
    ``section`` (framed); the later units move and the directory follows."""
    i, off, size = unit_entry(raw, tile_number, b)
    demand(size > 0, "The tile has no unit in this container")
    out = bytearray(raw[:off] + section + raw[off + size:])
    stride = 16 if b else 12
    for j in range(unpack_from(">H", raw, 22)[0]):
        at = 24 + stride * j + 4
        o = unpack_from(">I", raw, at)[0]
        if o > off:
            pack_into(">I", out, at, o + len(section) - size)
    pack_into(">I", out, 24 + stride * i + 8, len(section))
    return bytes(out)


def _union(payloads: list) -> tuple:
    boxes = [unpack_from(">4i", p, 4) for p in payloads]
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def _patch_header(header: bytes, payloads: list, layout: list, cut_ordinals=None, sub_ordinals=None,
                  refs_records: Optional[int] = None) -> bytes:
    """XAC HEADER fields that follow the vector blocks."""
    h = bytearray(header)
    vec = [(o, s) for n, o, s in layout if n == "VEKTORBLOCK"]
    starts = [0]
    for _, s in vec:
        starts.append(starts[-1] + s)
    pack_into(">4i", h, 84, *_union(payloads))
    pack_into(">I", h, 100, sum(unpack_from(">H", p, 30)[0] for p in payloads))
    pack_into(">I", h, 104, sum(unpack_from(">H", p, 28)[0] for p in payloads))
    pack_into(">3I", h, 112, len(vec), vec[0][0], starts[-1])
    if cut_ordinals is not None:
        pack_into(">4I", h, 124, *[starts[i] for i in cut_ordinals])
        pack_into(">2I", h, 164, *[starts[i] for i in sub_ordinals])
    if refs_records is not None:
        pack_into(">I", h, 160, refs_records)
    return bytes(h)


def _ordinals(header: bytes, sizes: list) -> tuple:
    """Old band cutoffs as block ordinals."""
    starts = [0]
    for s in sizes:
        starts.append(starts[-1] + s)
    cuts = unpack_from(">4I", header, 124)
    subs = unpack_from(">2I", header, 164)
    return [starts.index(c) for c in cuts], [starts.index(c) for c in subs]


_Spot = collections.namedtuple("_Spot", "a b")      # a point as a link for ``_LinkGrid``


class _LinkGrid:
    """The link nearest to a point, as a scan of all links in order finds it (the first of
    equally near ones), from a grid of the links' boxes instead of a scan."""

    CELL = 2048

    def __init__(self, links: dict, pts: dict):
        self.order = {lid: k for k, lid in enumerate(links)}
        self.cells = collections.defaultdict(list)
        c = self.CELL
        for lid, l in links.items():
            (ax, ay), (bx, by) = pts[l.a], pts[l.b]
            for gx in range(min(ax, bx) // c, max(ax, bx) // c + 1):
                for gy in range(min(ay, by) // c, max(ay, by) // c + 1):
                    self.cells[(gx, gy)].append(lid)
        keys = list(self.cells) or [(0, 0)]
        self.reach = max(max(abs(gx) for gx, _ in keys), max(abs(gy) for _, gy in keys)) * 2 + 2
        self.box = (min(gx for gx, _ in keys), min(gy for _, gy in keys),
                    max(gx for gx, _ in keys), max(gy for _, gy in keys))

    def nearest(self, x, y, squared):
        """Rings of cells around the point's cell, outwards, until no link outside the
        rings can be nearer. Only the cells of a ring inside the box of the occupied cells
        are visited, and the search starts at the first ring that reaches the box and ends
        once the rings cover it: a point far from the tile's roads (a POI of the other
        half of a split tile) took (2r + 1)² steps a ring, minutes a point."""
        c = self.CELL
        cx, cy = int(x) // c, int(y) // c
        x0, y0, x1, y1 = self.box
        near = max(x0 - cx, cx - x1, y0 - cy, cy - y1, 0)      # first ring that reaches the box
        far = max(cx - x0, x1 - cx, cy - y0, y1 - cy)           # the rings cover the box
        cells = self.cells
        best, seen = None, set()
        for r in range(near, self.reach + 1 + max(abs(cx), abs(cy))):
            ilo, ihi = max(-r, x0 - cx), min(r, x1 - cx)
            jlo, jhi = max(-r, y0 - cy), min(r, y1 - cy)
            for i in range(ilo, ihi + 1):
                js = range(jlo, jhi + 1) if abs(i) == r else [j for j in (-r, r) if jlo <= j <= jhi]
                for j in js:
                    for lid in cells.get((cx + i, cy + j), ()):
                        if lid in seen:
                            continue
                        seen.add(lid)
                        d = squared(lid, x, y)
                        if best is None or (d, self.order[lid]) < best:
                            best = (d, self.order[lid], lid)
            # every link not seen yet lies outside the square of cells reached: at least
            # r cells from the point's cell, so farther than r * CELL from the point
            if best is not None and (best[0] < (r * c) ** 2 or r >= far):
                break
        return best[2]


def build(disc, tile: str, osm, sides, include=None, report: Optional[dict] = None,
          simplify_m: Optional[float] = None, spare: Optional[list] = None, graph=None,
          prepared: Optional[tuple] = None, half: Optional[dict] = None, sizes_only: bool = False,
          own_only: bool = False):
    """New member bytes for the tile from OSM and for the members that refer to it.
    ``include`` (highway values) and ``simplify_m`` (shape tolerance) trade detail for size
    when the OSM roads don't fit the tile's blocks. ``spare``: block numbers no tile uses
    (``subset.spare_blocks``); a tile that needs more blocks than the original takes them
    for its extra blocks and names them in ``report["blocks_added"]``. Those numbers are
    out of sequence: the result is complete only after ``subset.builder(...,
    replaced=result, extra=report["extra_blocks"])`` has renumbered the disc (the level-2
    tile can take spare blocks too). ``graph``: see ``new_tile_input``. ``prepared``: (the
    tile's ``NewTile``, {level: transit links}) from ``build_group``, which chooses levels
    3 and 4 over all its tiles.

    ``half``: the tile is one half of a tile that is split (docs/TILES.md), and its old
    data are the parent's. ``half["region"]`` tests a point for this half's side of the
    line: old border nodes, house numbers and POIs elsewhere are the other half's, and
    so are the street names this half has no road for (``report["names"]``: the new IDs
    of the names that stay). ``half["takes_over"]`` ({level: block
    numbers}): the parent's blocks, when this is the new tile: the neighbours' border
    slots and the global POIs that name them are moved to this tile's blocks.

    ``sizes_only``: return only (the tile's blocks, the estimated bytes of each band) as
    ``xac_tile.build_blocks`` would lay them out (``osm`` is not needed then), and {level:
    the estimated bytes of the tile's unit} at levels 3 and 4.
    ``sizes_only="early"``: the same before levels 3 and 4 are chosen (``prepared`` names
    level 2 alone): (the tile's blocks, the bytes of the first three bands together, of
    the middle band and of the rest, how many of levels 3 and 4 the tile has). The first
    three bands hold the level-2 network, cut where levels 3 and 4 will be chosen in it:
    how their sum falls into blocks is not known yet, and the sum itself is the most it
    can be, because a link's word says the highest level the road is on
    (``costliest_words``, ``may_be_too_large``).

    ``own_only``: return (the tile's own two members, what ``_shared`` needs to make the
    changes in the members of others) and leave those to the caller: ``build_group`` lays
    its tiles out at the same time, each from the disc as it was, and makes the changes
    in the tiles' order afterwards (``_merge_layouts``)."""
    from .attributes import AttributeDictionary
    from .costs import CostTables
    from .geometry import GeometryDecoder
    from .names import NameDecoder
    from .pois import PoiDecoder
    from . import xac_refs
    from .xac_relayout import block_ids, neighbours
    members = {m.name: m for m in disc.members}
    m1, m2 = members[tile + "_1.xac"], members[tile + "_2.xac"]
    dictionary = AttributeDictionary.decode(disc).words
    tables = CostTables.decode(disc)
    report = report if report is not None else {}

    # roads, level-2 selection, blocks
    old = GeometryDecoder.decode(disc, m1)
    region = half["region"] if half else None
    takes = (half or {}).get("takes_over") or {}
    if prepared is None:
        nt, chosen = new_tile_input(disc, m1.name, osm, sides, include=include, simplify_m=simplify_m, graph=graph,
                                    region=region), {}
    else:
        # prepared against the original disc; the neighbours built since then have moved
        # their border nodes, and the old tile's slots (same record offsets) follow them
        nt, chosen = prepared
        records = {r.recordOffset: r for r in old.records}
        as_given = {n: nt.tile.border[n] for n in nt.old_of_border} if sizes_only == "early" else None
        for n, key in nt.old_of_border.items():
            nt.tile.border[n] = _with_marks(_old_tail(records[key]), nt.tile.border[n])
    old1 = _sections_of(disc, m1)
    old_vec = [d for n, d in old1 if n == "VEKTORBLOCK"]
    number = unpack_from(">H", old1[0][1], 76)[0]
    from .subset import tile_table
    table = tile_table(disc, strict=False)
    units = {}                          # level 3/4 -> its container names and old vector block
    for level in (3, 4):
        count, first_id = table.rows[(number, level)]
        if count:
            demand(count == 1 and number in table.region, "Unsupported level-%d unit" % level)
            names = ["ED722_%d_%d.b" % (table.region[number], level)] + (["ED722_4.b"] if level == 4 else [])
            raw = disc.read(members[names[0]].offset, members[names[0]].size)
            _, off, size = unit_entry(raw, number, True)
            demand(unpack_from(">I", raw, off + 16)[0] + 20 == size, "Level-%d unit with several blocks" % level)
            units[level] = {"b": names, "v": names[0][:-1] + "v", "block": raw[off:off + size], "id": first_id}
    if sizes_only == "early":
        networks = {2: (chosen[2], set().union(*(level_border(nt.tile, lv) for lv in [2] + sorted(units))))}
        links = dict(nt.tile.links)
        costliest_words(nt.tile, chosen[2], sorted(units), dictionary)
        sizes = xac_tile.build_blocks(nt.tile, [v[20:76] for v in old_vec], dictionary, tables,
                                      bands=block_bands(nt.tile, networks), sizes_only=True)
        nt.tile.links.update(links)     # the tile goes on to the searches as it came
        if as_given:
            nt.tile.border.update(as_given)
        return len(old_vec), sum(sizes[:3]), sum(sizes[3:6]), sizes[6], len(units)
    selection, within = {}, None        # level -> (transit links, runs, kept nodes, graph)
    # the old disc's ferries on their levels, a loop of road at each landing (0: another tile's ferries at this
    # tile's border nodes, from ``build_group``)
    ferries, keep, _ = ferry_levels(nt, dict(chosen.get(0, ())))
    for level in [2] + sorted(units):
        links = chosen.get(level)
        if links is None and ferries[level]:            # a level searched here: a tile built alone
            links = level_selection(nt.tile, tables, level, within)[0] | (
                ferries[level] if within is None else ferries[level] & within)
        selection[level] = level_selection(nt.tile, tables, level, within, links, keep=keep)
        within = selection[level][0]
    settle_words(nt.tile, {level: s[0] for level, s in selection.items()})
    within = None
    for level, (links, *_) in sorted(selection.items()):        # the runs end where the words change
        selection[level] = level_selection(nt.tile, tables, level, within, links, keep=keep)
        within = links
    transit, runs, kept, graph = selection[2]
    bands = block_bands(nt.tile, {lv: (s[0], level_border(nt.tile, lv)) for lv, s in selection.items()})
    if sizes_only:
        # ... and the estimated bytes of the tile's units at levels 3 and 4, one block each:
        # one over ``UNIT_BYTES`` is laid out before the others (``at_risk_of_blocks``)
        unit_bytes = {}
        for level, unit in sorted(units.items()):
            old_raw = unit["block"][20:]
            _, lruns, _, lgraph = selection[level]
            unit_bytes[level] = level2_tile(nt.tile, lruns, lgraph, tables, (GeometryDecoder.block(old_raw, section_offset=0),
                                                                              old_raw), dictionary, region=region,
                                            new_tails=_level_tails(nt, level), sizes_only=True)
        return len(old_vec), xac_tile.build_blocks(nt.tile, [v[20:76] for v in old_vec], dictionary, tables,
                                                   bands=bands, sizes_only=True), unit_bytes
    banding = {}
    payloads, addr = xac_tile.build_blocks(nt.tile, [v[20:76] for v in old_vec], dictionary, tables,
                                           bands=bands, layout=banding, spare=spare, shrink=bool(half))
    ends = banding["bounds"]            # block ordinal after each of the seven bands
    cuts, subs = [ends[1], ends[2], ends[4], ends[5]], [ends[0], ends[3]]
    report.update(nodes=len(nt.tile.nodes), links=len(nt.tile.links), inherited=sum(1 for i in nt.link_info.values() if i["old"]),
                  turn_restrictions=len(nt.tile.forbidden),
                  level2_links=len(runs), blocks=[len(p) for p in payloads], band_ends=ends,
                  band_bytes=banding["sizes"], level_links={lv: len(s[1]) for lv, s in selection.items()})
    report["tile_number"], report["blocks_added"] = number, banding["added"]
    report["border_joined"] = nt.border_joined
    # the roads as built, for the map and the destination entry of the same area
    # (``gdb_country``, ``lit_country``): ends, attribute word, pair words, OSM tags
    # (not the disc's ferries: the map keeps their lines, ``gdb_country.is_road``)
    report["roads"] = tile_roads(nt)

    old_secs = disc.inspect(m1).sections
    old_vo = [s.offset for s in old_secs if s.name == "VEKTORBLOCK"]
    link_of = {lid: v for (k, lid), v in addr.items() if k == "L" and isinstance(v, tuple)}
    node_of = {nid: v for (k, nid), v in addr.items() if k == "N" and isinstance(v, tuple)}
    new_from_old = collections.defaultdict(list)
    for lid, i in nt.link_info.items():
        if i["old"]:
            new_from_old[i["old"][0]].append(lid)
    pts = {n: xy for n, xy in nt.tile.nodes.items()}

    def squared(lid, x, y):
        l = nt.tile.links[lid]
        (ax, ay), (bx, by) = pts[l.a], pts[l.b]
        dx, dy = bx - ax, by - ay
        L = dx * dx + dy * dy
        t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
        return (ax + t * dx - x) ** 2 + (ay + t * dy - y) ** 2

    link_grid = _LinkGrid(nt.tile.links, pts)

    def nearest_link(x, y, candidates=None):
        if not candidates:
            return link_grid.nearest(x, y, squared)
        best = None
        for lid in candidates:
            d = squared(lid, x, y)
            if best is None or d < best[0]:
                best = (d, lid)
        return best[1]

    def link_ref(lid):
        bi, w = link_of[lid]
        return bi, w * 2

    old_xy = {e.recordOffset: ((old.points[e.from_].x + old.points[e.to].x) // 2,
                               (old.points[e.from_].y + old.points[e.to].y) // 2) for e in old.edges}
    old_dir = {e.recordOffset: (old.points[e.to].x - old.points[e.from_].x,
                                old.points[e.to].y - old.points[e.from_].y) for e in old.edges}

    # street names
    # a tile without street names (CS0U: roads, but no ZE-NAMEN, ZE-NAMEN-MMI or
    # HAUSNUMMERN) stays without: its new roads have no names, as its old ones had none
    ze_sec = next((s for s in old_secs if s.name == "ZE-NAMEN"), None)
    named_tile = ze_sec is not None
    ze = disc.read(m1.offset + ze_sec.offset, ze_sec.size) if named_tile else None
    texts = NameDecoder.street_names_by_id(ze[20:], ze_sec) if named_tile else {}
    if not named_tile:
        report["names_no_section"] = True
    from . import street_names as sn
    by_text = {}
    for nid, t in texts.items():
        if t.get("text"):
            by_text.setdefault(sn.match_key(t["text"]), nid)
    by_text.pop("", None)               # no key: the same as no other name
    link_names = {}
    wanted = {}                         # new disc text -> links that carry it
    new_norm = {}                       # normalized OSM name -> new disc text
    for lid, i in nt.link_info.items():
        names = list(i["names"]) if named_tile else []
        if not names and i["tags"] and i["tags"].get("name"):
            nid = by_text.get(sn.match_key(i["tags"]["name"]))
            text = sn.disc_text(i["tags"]["name"])
            if nid is not None:
                names = [nid]
            elif named_tile and sn.writable(text):     # not a name with nothing the disc can spell ("µ")
                wanted.setdefault(text, []).append(lid)
                new_norm[sn.match_key(i["tags"]["name"])] = text
        link_names[lid] = names
    # names that are new: catalog row and MMI parent copied from the nearest old link that
    # has a name (the trailer too, but every trailer is written again once the links have
    # their blocks, below); numbered after the old ones here, sorted in at the end
    from . import name_order
    if named_tile:
        mmi_sec = next(s for s in old_secs if s.name == "ZE-NAMEN-MMI")
        mmi = disc.read(m1.offset + mmi_sec.offset, mmi_sec.size)
        old_recs = name_order.read_parents(mmi[20:], name_order.read_names(ze[20:]))
    else:
        mmi, old_recs = None, []
    named_old = [(e, e.nameIDs[0]) for e in old.edges if e.nameIDs]
    spots = [old_xy[e.recordOffset] for e, _ in named_old]
    # the nearest by a grid: ``min`` over all old named links for each new name was 8 % of a
    # Luxembourg tile's layout. (The measure is no less than the squared distance, which is
    # what the grid's rings are bounded by; the first of equally near ones, as ``min``.)
    spot_grid = _LinkGrid({k: _Spot(k, k) for k in range(len(spots))}, spots)

    def spot_measure(k, x, y):
        return (spots[k][0] - x) ** 2 * 1.25 + (spots[k][1] - y) ** 2
    additions = []
    for text in sorted(wanted):
        lid = wanted[text][0]
        (ax, ay), (bx, by) = pts[nt.tile.links[lid].a], pts[nt.tile.links[lid].b]
        x, y = (ax + bx) // 2, (ay + by) // 2
        near = named_old[spot_grid.nearest(x, y, spot_measure)][1] if named_old else 0
        additions.append(name_order.NameRecord(text, old_recs[near].row, False, None, old_recs[near].trailer,
                                               old_recs[near].parent))
    first_new = len(old_recs)
    for k, text in enumerate(sorted(wanted)):
        for lid in wanted[text]:
            link_names[lid] = [first_new + k]
    # not the first record of the name, or one new record for all streets of a new
    # name, but for each street the record of its name and place (``street_records``)
    from . import osm_house_numbers as ohn, street_records
    streets, roads = None, {lid: (pts[l.a], pts[l.b]) for lid, l in nt.tile.links.items()}
    hn_sec = next((s for s in old_secs if s.name == "HAUSNUMMERN"), None)
    points = [] if hn_sec is None else ohn.address_points(osm)
    if named_tile:
        at = lambda i: (old.points[i].x, old.points[i].y)
        streets = street_records.Records(old_recs, name_order.catalog(ze[20:]), [
            (at(e.from_), at(e.to), e.nameIDs) for e in old.edges if e.nameIDs], sn.match_key, sn.disc_text)
        link_names, additions = streets.assign({
            lid: roads[lid] + ((i["tags"] or {}).get("name"), i["names"]) for lid, i in nt.link_info.items()}, points)
        report["streets_given"] = dict(streets.counts)

    # house numbers: old link -> the new links on it that carry the street, else the
    # nearest new link that carries it, else the nearest link
    street_links = collections.defaultdict(list)
    for lid, names in link_names.items():
        for nid in names:
            street_links[nid].append(lid)

    def chain_fn(name, gi, chain):
        out, along = [], 0
        for b, w in chain:
            ro = old_vo[b] + 2 * w if b is not None and b < len(old_vo) else None
            if region is not None and ro in old_xy and not region(old_xy[ro]):
                continue                # the other half's link
            new = [lid for lid in new_from_old.get(ro, ()) if name in link_names[lid]]
            if not new and ro in old_xy:
                lid = nearest_link(*old_xy[ro], street_links.get(name))
                if streets is not None and street_records.metres_off(roads[lid], old_xy[ro]) > street_records.JOIN_M:
                    lid = nearest_link(*old_xy[ro])         # the record's other street, in the next village
                if name not in link_names[lid]:
                    # a street with no road of its own (steps, footpaths): its numbers go
                    # to the nearest road, which carries the street's name as well
                    link_names[lid].append(name)
                    street_links[name].append(lid)
                new = [lid]
            for lid in new:
                l = nt.tile.links[lid]
                (ax, ay), (bx, by) = pts[l.a], pts[l.b]
                ox_, oy_ = old_dir.get(ro, (0, 0))
                along += 1 if (bx - ax) * ox_ * 1.25 + (by - ay) * oy_ >= 0 else -1
                bi, nw = link_of[lid]
                if (bi, nw) not in out:
                    out.append((bi, nw))
        return out, along < 0
    new_hn, alias = None, {}
    if hn_sec is None:
        # a tile without house numbers (the disc has some, CZ01 for one) stays without:
        # a section of its own is not written, OSM's numbers are left out of the tile
        report.update(osm_house_numbers=0, house_numbers_added=0, house_numbers_in_front=0, house_numbers_unplaced=0,
                      house_numbers_no_section=True)
    else:
        unreadable = []
        new_hn = xac_refs.rebuild_house_numbers(disc.read(m1.offset + hn_sec.offset, hn_sec.size), chain_fn,
                                                unreadable)
        report["house_numbers_unreadable"] = len(unreadable)
        new_hn = xac_refs.extend_house_numbers(new_hn, len(additions))

        # house numbers from OSM that the street's record does not have yet
        name_ids = dict(by_text)
        for k, text in enumerate(sorted(wanted)):
            for norm, t in new_norm.items():
                if t == text:
                    name_ids.setdefault(norm, first_new + k)
        street_ids = lambda s: [name_ids[key] for key in (sn.match_key(s),) if key in name_ids]
        # where each street has its record, a number goes to the nearest road with the street's
        # name, whichever record that is; and a record can hold two streets (one name in two
        # villages of a town), each with its own numbers: ``piece`` tells them apart
        piece = {}
        if streets is not None:
            street_ids = streets.ids
            piece = {(nid, lid): k for nid, lids in street_links.items() for k, street in enumerate(
                street_records.pieces({lid: roads[lid] for lid in lids})) for lid in street}
        along, where = {}, collections.defaultdict(dict)        # where the houses are along their links
        placed, unplaced = ohn.place(points, pts, {lid: (l.a, l.b) for lid, l in nt.tile.links.items()},
                                     street_links, street_ids, piece, along)
        near = ohn.nearby(points, roads, street_links, street_ids)
        # a street that shares another's record (an alias) has its numbers there
        alias = name_order.house_aliases(new_hn)
        merged = {}
        for (nid, lid), sides_ in placed.items():
            slot = merged.setdefault((alias.get(nid, nid), lid), {"L": set(), "R": set()})
            slot["L"] |= sides_["L"]
            slot["R"] |= sides_["R"]
            where[alias.get(nid, nid), lid].update(along[nid, lid])
        for nid, of in alias.items():
            near[of] |= near[nid]
        new_hn, added, moved = ohn.add_numbers(new_hn, merged, where, roads, link_of, piece, near)
        report.update(osm_house_numbers=sum(len(s["L"]) + len(s["R"]) for s in placed.values()),
                      house_numbers_added=added, house_numbers_in_front=moved, house_numbers_unplaced=unplaced)

    # POIs: a half keeps those in its area
    po_sec = next((s for s in old_secs if s.name == "LOCAL POIS"), None)
    po = disc.read(m1.offset + po_sec.offset, po_sec.size) if po_sec else None
    pois = PoiDecoder.decode(po[20:]) if po_sec else []
    poi_keep = [i for i, p in enumerate(pois) if region is None or region((p["x"], p["y"]))]

    # every name in search order: renumber names, tags, parents, search trees, the
    # auxiliary table, house-number records, links and POI cities (name_order). A half
    # keeps the names it uses (roads, house numbers, its POIs' cities) and what they need.
    all_recs = old_recs + additions
    kept = None
    if half:
        used = {nid for names in link_names.values() for nid in names} | {pois[i]["cityNameID"] for i in poi_keep}
        numbered = set()
        if new_hn is not None:
            count, t_off = unpack_from(">2I", new_hn, 24)
            bounds = [int.from_bytes(new_hn[t_off + 3 * i:t_off + 3 * i + 3], "big") for i in range(count)]
            numbered = {i for i in range(count - 1) if bounds[i + 1] > bounds[i] and i not in alias}
        kept = name_order.with_dependants(all_recs, used | numbered, {a: t for a, t in alias.items() if t in numbered})
    perm = name_order.order(all_recs, kept)
    recs = name_order.renumber(all_recs, perm)
    added = collections.defaultdict(list)
    for k, r in enumerate(additions):
        if perm[first_new + k] is not None:
            added[r.text, r.parent & name_order.NO_PARENT].append(perm[first_new + k])
    twins = {i: [perm[k] for k in more if perm[k] is not None] for i, *more in (streets.twins if streets else ()) if i < first_new}
    report["names"] = {"old": {i: perm[i] for i in range(first_new) if perm[i] is not None}, "new": dict(added),
                       "twins": {i: ids for i, ids in twins.items() if ids}}
    report["names_left_out"], report["pois_left_out"] = len(all_recs) - len(recs), len(pois) - len(poi_keep)
    tile_number = unpack_from(">H", old1[0][1], 76)[0]
    by_block = collections.defaultdict(lambda: collections.defaultdict(list))
    for lid, names in link_names.items():
        for nid in names:
            bi, off = link_ref(lid)
            by_block[bi][perm[nid]].append(off)
    report["named_links"] = sum(1 for v in link_names.values() if v)
    report["new_names"] = len(additions)
    # each name's trailer: the blocks that hold its links, as on the original (the
    # firmware's street iterator searches only these blocks; docs/SNAPPING.md)
    blocks_of = collections.defaultdict(set)
    for bi, names in by_block.items():
        for nid, offs in names.items():
            if offs:
                blocks_of[nid].add(bi)
    recs = name_order.with_trailers(recs, blocks_of)
    new_ze = new_mmi = None
    if named_tile:
        new_ze = _frame("ZE-NAMEN", xac_refs.rebuild_names(name_order.write_names(ze[20:], recs), by_block))
        tied = () if streets is None else streets.meeting(
            link_names, {lid: (l.a, l.b) for lid, l in nt.tile.links.items()}, [r.text for r in all_recs],
            lambda i: perm[i] is not None)
        new_mmi = _frame("ZE-NAMEN-MMI", name_order.write_mmi(mmi[20:], recs, name_order.catalog(ze[20:]), perm,
                                                              tile_number, [(perm[i], perm[j]) for i, j in tied]))
    if new_hn is not None:
        new_hn = name_order.reorder_house_numbers(new_hn, perm)

    # POIs: nearest of the new links on the old one, else the nearest link; then the table
    # with the POIs that stay, its search trees under the places' new IDs (poi_table)
    def poi_fn(i, k, block, off):
        ro = old_vo[block] + off if block < len(old_vo) else None
        p = pois[i]
        if region is not None and not region((p["x"], p["y"])):
            return None if k == 0 else (0, 0)       # the other half's POI: left out below
        lid = nearest_link(p["x"], p["y"], new_from_old.get(ro) or None)
        return link_ref(lid)
    new_po = None
    if poi_keep:                        # a tile without POIs has no section (as 68 tiles of the disc)
        demand(named_tile, "%s has POIs but no street names" % tile)
        from . import poi_table
        new_po = xac_refs.rebuild_pois(po[20:], poi_fn, lambda c: perm[c] or 0)
        classes = name_order.catalog(ze[20:])
        new_po = _frame("LOCAL POIS", poi_table.select(new_po, poi_keep, name_order.place_above(recs, classes),
                                                       root=lambda r: perm[r]))

    # assemble level 1
    sections = []
    for name, data in old1:
        if name == "VEKTORBLOCK":
            if not any(n == "VEKTORBLOCK" for n, _ in sections):
                sections += [("VEKTORBLOCK", _frame("VEKTORBLOCK", p)) for p in payloads]
        elif name == "ZE-NAMEN":
            sections.append((name, new_ze))
        elif name == "ZE-NAMEN-MMI":
            sections.append((name, new_mmi))
        elif name == "HAUSNUMMERN":
            sections.append((name, new_hn))
        elif name == "LOCAL POIS":
            if new_po is not None:
                sections.append((name, new_po))
        else:
            sections.append((name, data))
    _, layout = _assemble(sections)
    header = bytearray(_patch_header(old1[0][1], payloads, layout, cuts, subs))
    pack_into(">I", header, 144, len(recs))
    if new_hn is not None:
        pack_into(">I", header, 148, unpack_from(">I", new_hn, 36)[0])     # mirrors HAUSNUMMERN +36
    pack_into(">I", header, 152, len(poi_keep))
    sections[0] = ("XAC HEADER", bytes(header))
    new1, layout1 = _assemble(sections)

    # level 2
    old2 = _sections_of(disc, m2)
    g2 = GeometryDecoder.decode(disc, m2)
    old_vec2 = [d for n, d in old2 if n == "VEKTORBLOCK"]
    offs = [o for n, o, s in layout1 if n == "VEKTORBLOCK"]
    back = _read_back_at(payloads, dictionary, offs)
    address_of = {lid: offs[bi] + 2 * w for lid, (bi, w) in link_of.items()}
    lay2 = {}

    def new_tails(level):
        return _level_tails(nt, level)
    tails2 = new_tails(2)
    if old_vec2:
        level2 = level2_tile(nt.tile, runs, graph, tables, (g2, old_vec2[0][20:]), dictionary,
                             headers=[v[20:76] for v in old_vec2],
                             spare=[i for i in spare or () if i not in banding["added"]], layout=lay2,
                             region=region, new_tails=tails2, shrink=bool(half))
    else:
        # the disc's own tile is without level 2 (19 tiles with level 1: DE4W in Germany's
        # build, FI1X, NO1V…): the new one stays so, its member as the disc has it. A level
        # where the disc has none (its blocks, its row, its references) is not made.
        demand(not runs and not tails2, "%s has no level 2 on the disc, and its new roads have one "
               "(%d runs, %d crossings): a level is not made where the disc has none" % (tile, len(runs), len(tails2)))
        level2 = None
    # a half of a split tile can have nothing at level 2 (no road of the level on its side
    # and no crossing of the parent's): it is written as the disc's 44 tiles without
    # level 2 are (docs/TILES.md "A half without level 2")
    empty2 = level2 is None
    demand(not empty2 or ((bool(half) or not old_vec2) and not tails2),
           "%s has no road and no crossing at level 2: only the half of a split tile is written without level 2" % tile)
    pays2, addr2, nodes2, links2 = ([], {}, {}, {}) if empty2 else level2
    lay2.setdefault("added", [])
    report["extra_blocks"] = {k: v for k, v in (((number, 1), banding["added"]), ((number, 2), lay2["added"])) if v}
    lists = ((ends[2], ends[5]), [unpack_from(">4i", p, 4) for p in payloads])
    if empty2:
        refs = None
        new2, layout2 = empty_level2(old2[0][1], empty_level2_names(disc, table))
    else:
        refs = encode_references(runs, addr2, back, offs, address_of, *lists)
        records = unpack_from(">I", refs, 36)[0]
        sections2 = []
        for name, data in old2:
            if name == "VEKTORBLOCK":
                if not any(n == "VEKTORBLOCK" for n, _ in sections2):
                    sections2 += [(name, _frame("VEKTORBLOCK", p)) for p in pays2]
            elif name == "LAYER 1 VERWEISE":
                sections2.append((name, refs))
            else:
                sections2.append((name, data))
        _, layout2 = _assemble(sections2)
        sections2[0] = ("XAC HEADER", _patch_header(old2[0][1], pays2, layout2, refs_records=records))
        new2, layout2 = _assemble(sections2)
    out = {m1.name: new1, m2.name: new2}

    # neighbours' border tails: old border node addresses -> new ones, at both levels
    ids1, ids2 = block_ids(disc, m1), block_ids(disc, m2)
    new_ids1, new_ids2 = (ids1 + banding["added"])[:len(payloads)], (ids2 + lay2["added"])[:len(pays2)]
    src1, src2 = takes.get(1, ids1), takes.get(2, ids2)     # whose border slots follow the nodes
    # where each new border node is a border node (has a tail): at level 1, and at a higher
    # level only where it is marked as one (the halves of a split tile); elsewhere the road's
    # end may be a plain node of the level, and the long-distance levels keep the old crossings
    border_at = {key: {1: node_of[n], 2: addr2.get(("N", n)) if n in tails2 else None} for n, key in nt.new_border.items()}
    # ... and the old border nodes, for those that gain a level (their pair's slots are
    # written like a new pair's then): at a level where the node has a tail
    old_at = {n: {1: node_of[n]} for n in nt.old_of_border if n in node_of}
    for n, at in old_at.items():
        if not empty2 and isinstance(addr2.get(("N", n)), tuple) and nodes2[n].tail:
            at[2] = addr2[("N", n)]
    remap1 = {("N", (old_vo.index(old.points[old.points.index(p)].sectionOffset), (key - p.sectionOffset) // 2)):
              node_of[n] for n, key in nt.old_of_border.items()
              for p in [next(q for q in old.points if q.recordOffset == key)]}
    vo2 = [s.offset for s in disc.inspect(m2).sections if s.name == "VEKTORBLOCK"]
    remap2 = {} if empty2 else {("N", (vo2.index(p.sectionOffset), (p.recordOffset - p.sectionOffset) // 2)): v
                                for p, v in _by_place(g2, addr2, nodes2)}
    report["border_level1"], report["border_level2"] = len(remap1), len(remap2)

    # levels 3 and 4: the tile's units in the region containers, built like level 2
    higher = []                         # (block ids, border remap) per level
    emptied = {}                        # level -> its unit, where the new tile has nothing
    for level, unit in sorted(units.items()):
        old_raw = unit["block"][20:]
        old_dec = GeometryDecoder.block(old_raw, section_offset=0)
        _, lruns, _, lgraph = selection[level]
        tails = new_tails(level)
        built = level2_tile(nt.tile, lruns, lgraph, tables, (old_dec, old_raw), dictionary,
                            region=region, new_tails=tails)
        if built is None:
            # nothing of this level on the tile's side (the half of a split tile, when the
            # through routes and the parent's crossings are all in the other half): the
            # tile has no unit at the level, as the disc's tiles without one (NL14, NL18)
            emptied[level] = unit
            continue
        (pay,), laddr, lnodes, _ = built
        for n, key in nt.new_border.items():
            border_at[key][level] = laddr.get(("N", n)) if n in tails else None
        for n, at in old_at.items():
            if isinstance(laddr.get(("N", n)), tuple) and lnodes[n].tail:
                at[level] = laddr[("N", n)]
        unit["new"] = _frame("VEKTORBLOCK", pay)
        unit["refs"] = encode_references(lruns, laddr, back, offs, address_of, *lists)
        unit["box"] = unpack_from(">4i", pay, 4)
        remap = {("N", (0, (q.recordOffset - q.sectionOffset) // 2)): v
                 for q, v in _by_place(old_dec, laddr, lnodes)}
        higher.append((takes.get(level, [unit["id"]]), remap, [unit["id"]]))
        report["border_level%d" % level] = len(remap)
    for level in emptied:
        del units[level]
    report["levels_emptied"] = sorted(emptied) if not empty2 else [2] + sorted(emptied)
    # where the new border nodes are at each level, and each level's blocks (build_group
    # fills their slots when both tiles are laid out)
    report["new_border"] = {key: {lv: v for lv, v in at.items() if isinstance(v, tuple)} for key, at in border_at.items()}
    report["new_border"].update((("old", n), at) for n, at in old_at.items())
    report["level_ids"] = {1: new_ids1, 2: new_ids2}
    report["level_ids"].update({lv: [u["id"]] for lv, u in units.items()})
    report["unit_containers"] = {lv: u["b"] for lv, u in units.items()}

    def global_pois(disc) -> dict:
        """{``.poi`` member: {section offset: {reference number: (global block, byte
        offset)}}}: the global POIs that point into the tile, at the nearest new link."""
        found = {}
        for m in disc.members:
            if not m.name.endswith(".poi"):
                continue
            for s in disc.inspect(m).sections:
                if s.name != "GLOBAL POIS":
                    continue
                gp = PoiDecoder.decode(disc.read(m.offset + s.offset + 20, s.size - 20), global_references=True)
                changes = {}
                k = 0
                for p in gp:
                    for r in [p] + list((p["referenceExtension"] or {}).get("references", [])):
                        if r["linkPrefix"] in src1 and (region is None or region((p["x"], p["y"]))):
                            bi, off = link_ref(nearest_link(p["x"], p["y"]))
                            changes[k] = (new_ids1[bi], off)
                        k += 1
                if changes:
                    found.setdefault(m.name, {})[s.offset] = changes
        return found

    # what the tile's layout changes in the members of others (``_shared``)
    state = {"m1": m1.name, "m2": m2.name, "half": bool(half), "number": number, "perm": perm,
             "remaps": [(src1, remap1, new_ids1), (src2, remap2, new_ids2)] + higher,
             "units": units, "emptied": emptied, "header1": old1[0][1], "new1": new1, "layout1": layout1,
             "new2": new2, "layout2": layout2, "refs": refs, "empty2": empty2, "empty_row_tail": table.empty_row_tail}
    if own_only:
        state["neighbours"] = [m.name for m in neighbours(disc, m1, [i for ids, _, _ in state["remaps"] for i in ids])]
        state["pois"] = global_pois(disc)
        return out, state
    return _shared(disc, state, out, report, global_pois(disc))


def _follow(disc, m, state: dict, report: dict, names=None) -> Optional[bytes]:
    """A member that names a tile laid out anew (``state``, from ``build``), with its
    border slots at the tile's new node addresses and its street links at the tile's new
    name IDs; None when nothing in it changes. ``names(at, payload)``: whether the vector
    block at ``at`` on the disc names any of the tile's old blocks, ``payload()`` giving
    its bytes if they are needed for that (None: every block is read)."""
    from . import name_order, xac_refs
    from .xac_relayout import _rebuild
    rep = {}
    for s in disc.inspect(m).sections:
        if s.name == "VEKTORBLOCK":
            at = m.offset + s.offset
            if names is not None and not names(at, lambda: disc.read(at + 20, s.size - 20)):
                continue
            raw = disc.read(at, s.size)
            new = raw[20:]
            for ids, remap, new_ids in state["remaps"]:
                new = xac_refs.remap_border_tails(new, ids, remap, new_ids)
            if new != raw[20:]:
                rep[s.offset] = raw[:20] + new
        elif s.name == "ZE-NAMEN-MMI" and not state["half"]:
            # the same street in our tile, by our (renumbered) name ID (for the halves
            # of a split tile, tile_split.link_streets does it once both are built)
            raw = disc.read(m.offset + s.offset, s.size)
            new = name_order.remap_neighbour_mmi(raw[20:], state["number"], state["perm"])
            if new != raw[20:]:
                rep[s.offset] = raw[:20] + new
                report["neighbour_name_refs"] = report.get("neighbour_name_refs", 0) + 1
    return _rebuild(disc, m, rep) if rep else None


def _shared(disc, state: dict, out: dict, report: dict, pois: dict, named=None, names=None) -> dict:
    """The second part of ``build``: what a tile's layout changes outside its own two
    members. ``state``: what ``build`` knows of the tile by then; ``out``: its new members,
    which the other members changed here join (the result). ``disc`` is the disc as the
    tiles laid out before have left it.

    * the members whose border slots name the tile (``xac_relayout.neighbours``, or
      ``named`` when the caller knows them) follow its nodes and names (``_follow``);
    * the global POIs that point into it (``pois``, from ``build``) take their new links;
    * its level-3/4 units go into their containers, its rows into ``ED722.xah``."""
    from . import xac_refs
    from .xac_relayout import _rebuild, neighbours
    members = {m.name: m for m in disc.members}
    number, units, emptied = state["number"], state["units"], state["emptied"]
    if named is None:
        named = neighbours(disc, members[state["m1"]], [i for ids, _, _ in state["remaps"] for i in ids])
    for m in named:
        new = _follow(disc, m, state, report, names)
        if new is not None:
            out[m.name] = new

    # global POIs pointing into the tile: nearest new link (same widths)
    for name, sections in pois.items():
        m = members[name]
        for offset, changes in sections.items():
            raw = disc.read(m.offset + offset, unpack_from(">I", disc.read(m.offset + offset + 16, 4))[0] + 20)
            demand(raw[:11] == b"GLOBAL POIS", "The global POIs are not where they were")
            payload = raw[20:]
            # a reference whose new offset needs a wider field widens it (the
            # section grows: it is the member's only one)
            new = xac_refs.rewrite_global_pois(payload, changes)
            report["global_pois_widened"] = report.get("global_pois_widened", 0) + (len(new) != len(payload))
            out[m.name] = _rebuild(disc, m, {offset: raw[:16] + pack(">I", len(new)) + new})

    # the level-3/4 containers: our unit, after the neighbours' units in them were patched
    for level, unit in units.items():
        for name in unit["b"]:
            raw = out.get(name) or disc.read(members[name].offset, members[name].size)
            out[name] = replace_unit(raw, number, True, unit["new"])
        v = members[unit["v"]]
        out[v.name] = replace_unit(disc.read(v.offset, v.size), number, False, unit["refs"])

    for level, unit in emptied.items():
        for name in unit["b"] + [unit["v"]]:
            raw = out.get(name) or disc.read(members[name].offset, members[name].size)
            out[name] = empty_unit(raw, number, name.endswith(".b"))

    # ED722.xah: the tile row and the level rows
    xah = _patch_xah(disc, members["ED722.xah"], state["header1"], state["new1"], state["layout1"], state["new2"],
                     state["layout2"], state["refs"])
    xah = _patch_xah_units(disc, members["ED722.xah"], xah, number, units)
    out["ED722.xah"] = _empty_xah_rows(xah, number, ([2] if state["empty2"] else []) + sorted(emptied), state["empty_row_tail"])
    return out


def numbers_in_turn(tiles: list, spare: list, took: dict) -> tuple:
    """({tile: the extra block numbers it takes one after another}, the tile that stops
    the build or None), from what each took when it was given all the spare numbers
    (``took[t]``; None: too much data even so).

    One after another, a tile is given the spare numbers that the tiles before it left
    and takes the first of them that it needs: at level 1, then at level 2. How many it
    needs follows from its data alone (``xac_tile.build_blocks``: the count is not a
    matter of the numbers, only whether there are enough), so each tile takes as many
    as it took here, from where the tiles before it ended. The build stops at the first
    tile that has too much data or finds fewer numbers left than it needs."""
    left, out = list(spare), {}
    for t in tiles:
        if took[t] is None or len(took[t]) > len(left):
            return out, t
        out[t], left = left[:len(took[t])], left[len(took[t]):]
    return out, None


def at_risk_of_blocks(tiles: list, sizes: dict, spare: int, shrink=frozenset()) -> set:
    """The tiles that the layout can still find too large after ``too_large`` has passed
    them (``sizes``, ``spare``, ``shrink`` as there; here every tile is given all the
    spare numbers, as when the tiles are laid out at the same time): those whose bands no
    longer fit once a block has to hold less than ``xac_tile.BLOCK_BYTES``. The sizes are
    estimates; where a block of a tile comes out over the format's 32 KB the tile is laid
    out again with less in each block (``xac_tile.BLOCK_LESS``), and a tile that has no
    blocks left for that stops the build (France's FR0B, 898,658 bytes in 5 bands: it
    fits 34 blocks of 30,000 bytes and not of 28,000). So are those with a unit of level 3
    or 4 estimated over ``UNIT_BYTES`` (``sizes[t][2]``, where given): a unit is one block
    whatever it holds, and one over the format's 32 KB has the tile split (Luxembourg's
    LU02, Dec 29)."""
    out, less = set(), xac_tile.BLOCK_BYTES - xac_tile.BLOCK_LESS[1]
    for t in tiles:
        k, bands = sizes[t][:2]
        if len(sizes[t]) > 2 and any(b > UNIT_BYTES for b in sizes[t][2].values()):
            out.add(t)
            continue
        try:
            if t in shrink:
                k = min(k, max(1, sum(xac_tile.allot_blocks(bands, 0, xac_tile.MAX_TILE_BLOCKS, less))))
            xac_tile.allot_blocks(bands, k, max(0, min(spare, xac_tile.MAX_TILE_BLOCKS - k)), less)
        except xac_tile.TooMuchData:
            out.add(t)
    return out


def layouts_that_decide(tiles: list, spare: list, first, lay_out, took_of) -> tuple:
    """({tile: its layout}, the tile with too much data that stops the build or None) with
    as few tiles laid out as decide it. ``lay_out(tiles)`` gives {tile: layout} of some
    tiles, ``took_of(layout)`` the spare numbers a layout took, None for too much data.

    The tiles in ``first`` (``at_risk_of_blocks``) are laid out before the others. When
    one of them has too much data, only the tiles before it in the tiles' order are laid
    out as well: they decide whether it is the one that stops the build
    (``numbers_in_turn``), and the tiles after it are not looked at. The layout of the
    whole group went on to its end before (France, Dec 26: FR0B was found after 13
    minutes, the other 552 tiles took 43 minutes more, and all were laid out again with
    FR0B split). Where the numbers run out before that tile, and where no tile of
    ``first`` has too much data, all are laid out as before: the result is None and the
    caller goes by ``numbers_in_turn`` over all of them, so the build ends in every case
    as it did."""
    done = {}

    def run(some):
        some = [t for t in some if t not in done]
        if some:
            done.update(lay_out(some))
    run([t for t in tiles if t in first])
    large = [t for t in tiles if t in done and took_of(done[t]) is None]
    if large:
        upto = tiles[:tiles.index(large[0]) + 1]
        run(upto)
        stops = numbers_in_turn(upto, spare, {t: took_of(done[t]) for t in upto})[1]
        if took_of(done[stops]) is None:
            return done, stops
    run(tiles)
    return done, None


def with_numbers(laid: tuple, numbers: dict) -> tuple:
    """A tile's layout (its own members, state, report from ``build(..., own_only=True)``)
    with its extra block numbers exchanged: ``numbers`` {the number it took: the number
    it has}. The values are changed in place; the result is the three again.

    A tile laid out from the disc as it was holds a number it took in the header of that
    block, in ``state`` where the members of others are given its blocks (the block
    numbers of each level in ``remaps``, the global POIs' blocks) and in its report;
    border tails that name such a block are looked for too (in its own blocks and in its
    units of levels 3 and 4). Everything else addresses a block by its place among the
    tile's blocks or in the member, which is why the final renumbering
    (``subset.patch_tile``) changes no more than this in a tile either."""
    from .subset import _sections_of as sections
    own, state, rep = laid
    numbers = {a: b for a, b in numbers.items() if a != b}
    if not numbers:
        return laid

    def block(payload: bytes) -> bytes:
        out = bytearray(payload)
        for at in (32, 34):             # the block's number, its level's first
            i = unpack_from(">H", payload, at)[0]
            if i in numbers:
                pack_into(">H", out, at, numbers[i])
        for at, tail in xv.border_tails(payload):
            new = list(tail)
            for k in range(4):
                if tail[1 + 2 * k] in numbers:
                    new[1 + 2 * k] = numbers[tail[1 + 2 * k]]
            if new != list(tail):
                pack_into(">9H", out, at, *new)
        return bytes(out)

    def ids(numbered: list) -> list:
        return [numbers.get(i, i) for i in numbered]
    for name, data in list(own.items()):
        out = bytearray(data)
        for section, at, size in sections(data):
            if section == "VEKTORBLOCK":
                out[at + 20:at + size] = block(data[at + 20:at + size])
        own[name] = bytes(out)
    state["new1"], state["new2"] = own[state["m1"]], own[state["m2"]]
    state["remaps"] = [(src, remap, ids(new_ids)) for src, remap, new_ids in state["remaps"]]
    for unit in state["units"].values():
        unit["new"] = unit["new"][:20] + block(unit["new"][20:])
    state["pois"] = {member: {at: {k: (numbers.get(b, b), offset) for k, (b, offset) in changes.items()}
                              for at, changes in found.items()} for member, found in state["pois"].items()}
    rep["blocks_added"] = ids(rep["blocks_added"])
    rep["extra_blocks"] = {key: ids(v) for key, v in rep["extra_blocks"].items()}
    rep["level_ids"] = {lv: ids(v) for lv, v in rep["level_ids"].items()}
    return own, state, rep


def _merge_layouts(disc, tiles: list, laid: dict, done=None) -> dict:
    """The new members of a group of tiles that were each laid out from the disc as it
    was (``laid[t]``: (its own members, state, report) from ``build(..., own_only=True)``),
    as laying them out one after another in the order of ``tiles`` gives them: byte for
    byte what the serial loop of ``build_group`` returns, which stays as the reference.

    One after another, a tile's layout does two things with the tiles around it. It
    reads its own old members as the tiles before it left them: the border slots that
    name their nodes and the street links that name their streets have their new values.
    And it writes into the members of others (``_shared``). The values a tile reads so
    are carried into its new members as they are, slot for slot, so here they are set
    afterwards: a tile's new members wait (``ahead``) and follow each earlier tile as its
    old ones would have (``_follow``), its level-3/4 units too, until its turn comes.
    Everything else is ``_shared`` in the tiles' order on the disc as the tiles so far
    have left it (``live``), with the members to look at from the scan each tile's
    layout made of the disc as it was: of those, one that a tile before has laid out
    anew counts only if it still names this tile, as ``xac_relayout.neighbours`` would
    find on the changed disc. ``done(tile)`` after each.

    ``laid[t]`` may be a function that gives the three (a file of the build cache read
    then): a tile's state is in memory only while its turn lasts; what waits of the tiles
    still to come is their members and units as bytes."""
    import hashlib
    from . import xac_refs
    from .xac_relayout import Live, _sections, beside

    def get(t):
        return laid[t]() if callable(laid[t]) else laid[t]
    live, ahead = Live(disc), Live(disc)
    waiting = {}                        # the own members of the tiles still to come, as they stand
    pending = {}                        # (tile, level) -> its new level-3/4 unit, as it stands
    for t in tiles:
        own, state, _ = get(t)
        for name, data in own.items():
            demand(name not in waiting, "Two tiles with the member %s" % name)
            waiting[name] = data
            ahead.put(name, data)
        for lv, unit in state["units"].items():
            pending[(t, lv)] = unit["new"]
        del own, state
    seen = {}                           # digest of a vector block -> the blocks its border tails name

    def named_by(payload) -> frozenset:
        key = hashlib.blake2b(payload, digest_size=16).digest()
        if key not in seen:
            seen[key] = frozenset(tail[1 + 2 * k] for _, tail in xv.border_tails(payload) for k in range(4))
        return seen[key]
    # ... and by where a block is in ``live``: the bytes at a place never change there (a
    # member put anew gets a new place), so a block is read and hashed once, not for
    # every tile that asks (most of Germany's 16 minutes here were that, Dec 18)
    at_names = {}

    def names_at(at: int, payload) -> frozenset:
        found = at_names.get(at)
        if found is None:
            found = at_names[at] = named_by(payload())
        return found

    def names_any(m, wanted: set) -> bool:
        """``xac_relayout.names_blocks`` of a member of ``live``."""
        view = live.view
        for s in _sections(view, m):
            if s.name == "VEKTORBLOCK":
                at = m.offset + s.offset
                if not wanted.isdisjoint(names_at(at, lambda: view.read(at + 20, s.size - 20))):
                    return True
        return False
    units = {key: named_by(unit[20:]) for key, unit in pending.items()}
    out = {}
    for t in tiles:
        own, state, rep = get(t)
        wanted = {i for ids, _, _ in state["remaps"] for i in ids}
        new = {name: waiting.pop(name) for name in own}
        for lv in state["units"]:
            del units[(t, lv)]
            state["units"][lv]["new"] = pending.pop((t, lv))
        box = unpack_from(">4i", live.view.read(live.member(state["m1"]).offset, 100), 84)
        named = []
        for name in state["neighbours"]:
            if name in new:
                # its own level 2 as it was: found by the scan when an unused slot of its
                # border tails reads as one of the tile's blocks (a slot left at zero and
                # the tile that holds block 0: a piece of Germany's first tile, Dec 17).
                # One after another it is looked at as any member is, and nothing in it
                # changes: the tile's new member stays
                demand(_follow(live.view, live.member(name), state, {}) is None,
                       "%s as it was follows its own tile's new layout" % name)
                continue
            if name in waiting:         # of a tile still to come: its new member follows, as its old one would have
                changed = _follow(ahead.view, ahead.member(name), state, rep)
                if changed is not None:
                    waiting[name] = changed
                    ahead.put(name, changed)
            elif name.endswith(".b"):
                named.append(live.member(name))
            else:
                m = live.member(name)
                if beside(box, unpack_from(">4i", live.view.read(m.offset, 100), 84)) and names_any(m, wanted):
                    named.append(m)
        for (u, lv), ids in units.items():      # ... and the units of the tiles still to come
            if wanted.isdisjoint(ids):
                continue
            payload = pending[(u, lv)][20:]
            for src, remap, new_ids in state["remaps"]:
                payload = xac_refs.remap_border_tails(payload, src, remap, new_ids)
            pending[(u, lv)] = pending[(u, lv)][:20] + payload
            units[(u, lv)] = named_by(payload)
        _shared(live.view, state, new, rep, state["pois"], named=named,
                names=lambda at, payload, wanted=wanted: not wanted.isdisjoint(names_at(at, payload)))
        out.update(new)
        for name, data in new.items():
            live.put(name, data)
        if done:
            done(t)
    return out


EMPTY2_SECTIONS = 2                     # XAC HEADER (framed) +140: the member's sections


def empty_level2(header: bytes, names: bytes) -> tuple:
    """(member bytes, layout) of a ``_2.xac`` without roads, as the disc's 44 tiles without
    level 2 have it (DE4W, FI1X, NO1V…; 308 bytes): the XAC HEADER and an empty ZF-NAMEN,
    no VEKTORBLOCK and no LAYER 1 VERWEISE. ``header``: the tile's own level-2 header
    (framed); it keeps the tile's code, number, region and block number (+108, the number
    after the tile's level-1 blocks once the disc is renumbered). The fields that differ
    from a header with blocks: the box (+84) is the empty box, no nodes (+100), no links
    (+104), no vector blocks (+112), first vector block at 0xFFFFFFFF (+116), size 0 (+120),
    two sections (+140; four with blocks), no level-1 references (+160)."""
    from .subset import EMPTY_BOX
    h = bytearray(header)
    h[84:100] = EMPTY_BOX
    pack_into(">2I", h, 100, 0, 0)
    pack_into(">3I", h, 112, 0, 0xFFFFFFFF, 0)
    pack_into(">I", h, 140, EMPTY2_SECTIONS)
    pack_into(">I", h, 160, 0)
    return _assemble([("XAC HEADER", bytes(h)), ("ZF-NAMEN", names)])


def empty_level2_names(disc, table) -> bytes:
    """The ZF-NAMEN section (framed) of a tile without level 2 on the disc (they are all the same)."""
    members = {m.name: m for m in disc.members}
    for (t, lv), (count, _) in sorted(table.rows.items()):
        name = "ED722_%s_2.xac" % table.codes[t]
        if lv == 2 and count == 0 and name in members:
            secs = _sections_of(disc, members[name])
            if [n for n, _ in secs] == ["XAC HEADER", "ZF-NAMEN"]:
                return secs[1][1]
    raise InvalidError("No tile without level 2 on the disc to copy an empty ZF-NAMEN from")


def empty_unit(raw: bytes, tile_number: int, b: bool) -> bytes:
    """A ``.b`` / ``.v`` container with the tile's unit in the form of a tile without roads
    at the level: after the smart header an empty ZF-NAMEN in ``.b`` (that of another
    empty unit of the container: they are all the same), nothing in ``.v``."""
    from .subset import empty_unit_names
    from .tile_add import _set_unit
    if not b:
        return _set_unit(raw, tile_number, False, b"", (0,))
    names = empty_unit_names(raw)
    return _set_unit(raw, tile_number, True, names, (0, len(names)))


def _empty_xah_rows(xah: bytes, tile_number: int, levels, empty_tail: bytes) -> bytes:
    """``ED722.xah`` with the tile's rows of ``levels`` as a level without blocks has them:
    the empty box, no block, the sizes of an empty unit. The block number stays until the
    disc is renumbered (``subset.patch_xah`` names the next one in sequence)."""
    from .subset import EMPTY_BOX, _sections_of as sections
    if not levels:
        return xah
    demand(len(empty_tail) == 24, "No row of a level without blocks to copy")
    out = bytearray(xah)
    at = {name: a for name, a, _ in sections(xah)}
    for level in levels:
        r = at["XAC-STRUKTUR L%d" % level] + 24 + 44 * tile_number
        out[r:r + 16] = EMPTY_BOX
        pack_into(">H", out, r + 16, 0)
        out[r + 20:r + 44] = empty_tail
    return bytes(out)


def _by_place(old, addresses: dict, nodes) -> list:
    """(old point, new address) for the new border nodes of a level: each to the old
    nodes at its place. ``old``: the disc's decoded blocks of the level. Two or more nodes can
    share a place (a tile has two level-2 nodes on one point in Czechia): each old one goes to
    the new one with its tail (``tails_of``); without tails to tell by, equal counts pair in
    order, otherwise every old one goes to the first new one, so that no neighbour's slot
    keeps an old address."""
    old_at = collections.defaultdict(list)
    for p in old.points:
        old_at[(p.x, p.y)].append(p)
    new_at = collections.defaultdict(list)
    for nid, v in addresses.items():
        if nid[0] == "N" and isinstance(v, tuple) and nodes[nid[1]].tail:
            new_at[(nodes[nid[1]].x, nodes[nid[1]].y)].append((v, nodes[nid[1]].tail))
    tails, out = None, []
    for place, news in new_at.items():
        olds = sorted(old_at.get(place, ()), key=lambda p: (p.sectionOffset, p.recordOffset))
        rest = sorted(v for v, _ in news)
        if len(olds) > 1:
            if tails is None:
                tails = {old.points[r.pointIndex].recordOffset: _old_tail(r) for r in old.records if r.pointIndex is not None}
            slot = {tuple(tail[1:3]): v for v, tail in sorted(news, key=lambda x: x[0], reverse=True) if len(tail) == 9}
            named = [(p, slot[tuple(tails[p.recordOffset][1:3])]) for p in olds
                     if tuple((tails.get(p.recordOffset) or ())[1:3]) in slot]
            out += named
            done, used = {p.recordOffset for p, _ in named}, {v for _, v in named}
            olds = [p for p in olds if p.recordOffset not in done]
            rest = [v for v in rest if v not in used] or rest
        out += zip(olds, rest) if len(olds) == len(rest) else [(p, rest[0]) for p in olds]
    return out


def clear_dead_slots(disc, out: dict, tiles: list) -> dict:
    """Empty every border slot that names a node without links at its level, in the tiles
    built (``tiles``, names like ``ED722_CZ0A``; their members in ``out``) and in every
    tile their slots name. ``out`` is updated in place.

    On the original disc every set slot names a node that has links at that level. A
    build keeps the old crossings' tails while the roads behind them are new, so an old
    border node that the new network of a level does not reach stays at that level as a
    node without links, and the slots that lead to it are dead ends for the router
    (czechia-osm v5: 712, 191 and 68 such slots of levels 2, 3 and 4; docs/LONG-ROUTES.md).
    Emptying them is what the disc does where a crossing's road is not in a level. The
    nodes themselves stay (nothing names them any more), so no block is laid out again.

    Returns {"dead nodes": {level: count}, "cleared": {level: count}, "tiles": scanned}."""
    from .subset import tile_table, _sections_of as sections
    table = tile_table(disc, strict=False)
    number = {"ED722_" + c: i for i, c in enumerate(table.codes)}
    members = {m.name: m for m in disc.members}
    owner = {}
    for (t, lv), (count, first) in table.rows.items():
        for i in range(count):
            owner[first + i] = t
    data = {}

    def raw(name):
        if name not in data:
            data[name] = bytearray(out[name] if name in out else disc.read(members[name].offset, members[name].size))
        return data[name]

    def places(t):
        """(level, member, start, end) of each vector block payload of tile ``t``."""
        res = []
        for lv in (1, 2):
            name = "ED722_%s_%d.xac" % (table.codes[t], lv)
            if name in out or name in members:
                res += [(lv, name, at + 20, at + size) for n, at, size in sections(bytes(raw(name)))
                        if n == "VEKTORBLOCK"]
        for lv in (3, 4):
            for name in ["ED722_%d_%d.b" % (table.region[t], lv)] + (["ED722_4.b"] if lv == 4 else []):
                if name not in out and name not in members:
                    continue
                entry = unit_entry(raw(name), t, True)
                if entry is None:
                    continue
                _, off, size = entry
                if size > 20 + xv.HEADER_BYTES and raw(name)[off:off + 11] == b"VEKTORBLOCK":
                    res.append((lv, name, off + 20, off + size))
        return res

    dead, found, tails = set(), collections.defaultdict(set), {}
    group = [number[t] for t in tiles if t in number]
    scope, seen = list(group), set(group)
    for i, t in enumerate(scope):
        for place in places(t):
            lv, name, a, b = place
            p = bytes(raw(name)[a:b])
            bid = unpack_from(">H", p, 32)[0]
            nodes = xv.tailed_nodes(p)
            tails[place] = [tail for _, _, tail, _ in nodes]
            for addr, _, tail, linked in nodes:
                if not linked:
                    dead.add((bid, addr))
                    found[lv].add((bid, addr))          # level 4 is in two containers
                if i < len(group):              # the tiles the built ones lead to are scanned too
                    for k in range(4):
                        o = owner.get(tail[1 + 2 * k])
                        if o is not None and o not in seen and (tail[1 + 2 * k] or tail[2 + 2 * k] & 0x7FFF):
                            seen.add(o)
                            scope.append(o)
    cleared, changed = collections.Counter(), set()
    for place, ts in tails.items():
        if not any((tail[1 + 2 * k], tail[2 + 2 * k] & 0x7FFF) in dead for tail in ts for k in range(4)):
            continue
        lv, name, a, b = place
        new, c = xv.clear_slots(bytes(raw(name)[a:b]), dead)
        raw(name)[a:b] = new
        if name != "ED722_4.b":                 # its level-4 units repeat the regions'
            cleared.update(c)
        changed.add(name)
    for name in changed:
        out[name] = bytes(data[name])
    return {"dead nodes": {lv: len(v) for lv, v in found.items()}, "cleared": dict(cleared), "tiles": len(scope)}


def _slots_in_block(payload: bytes, changes: dict) -> bytes:
    """A VEKTORBLOCK payload with the tails of new border nodes written: ``changes`` maps
    a node's word address to {level: (global block number, byte offset) or None}; the
    four slots are set as given, a level without a peer as an empty slot. Same size."""
    origin = unpack_from(">2i", payload, 20)
    blk = xv.parse_block(payload)
    todo = dict(changes)
    word = (xv.FRAME_BYTES + xv.HEADER_BYTES) // 2
    for g in blk.groups:
        word += xv.GROUP_BYTES // 2
        for rn in g.nodes:
            slots = todo.pop(word, None)
            word += len(rn.words) + 1
            if slots is None:
                continue
            f = xv.node_fields(rn.words, origin)
            demand(len(f.tail) == 9, "Not a border node")
            tail = [0]
            for level in (1, 2, 3, 4):
                block, offset = slots.get(level) or (0, 0)
                demand(0 <= offset < 0x8000, "Border slot offset out of range")
                tail += [block, (0x8000 if level < 4 else 0) | offset]
            f.tail = tail
            rn.words = xv.node_words(f, origin)
    demand(not todo, "No node at a border slot address")
    new = xv.encode_block(blk)
    demand(len(new) == len(payload), "Border slots changed the block size")
    return new


def set_border_slots(member: bytes, changes: dict) -> bytes:
    """A tile member with the tails of new border nodes written: ``changes`` maps (block
    ordinal, word address of the node) to {level: (global block number, byte offset) of
    the same node in the neighbouring tile at that level}. Same size."""
    from .subset import _sections_of as sections
    out = bytearray(member)
    blocks = [(at, size) for name, at, size in sections(member) if name == "VEKTORBLOCK"]
    for bi in sorted({b for b, _ in changes}):
        at, size = blocks[bi]
        out[at + 20:at + size] = _slots_in_block(member[at + 20:at + size],
                                                 {w: v for (b, w), v in changes.items() if b == bi})
    return bytes(out)


CLIP_MARGIN = 0.1           # degrees around a tile's old roads: its part of the extract
CACHE_VERSION = 24          # bump when what the per-tile phases of build_group compute changes; 8: templates not learned from links far below a main road, 9: nor from links matched to an address building's outline, 10: a loose piece joined by its ways in the order of their ids (the same in every run), 11: a group's search with a link of no length right from both ends, equal routes by the links' order, 12: a loose piece joined in the order a set of its nodes' ids has, as before 10, the same in every run, 13: no road OSM has open to cars takes the word of a disc link closed to them, 14: pieces of road that join nothing left out (osm_tile.drop_isolated), 15: no car park kind above class 5, unpaved on class 6 alone, the pedestrian zone on closed links alone, pair words learned from every link of a kind, 16: a piece like its way's disc piece is a changed road at an old border node where the disc's link has another class (unlike_at), 17: untagged slip roads that cannot be driven one way are two-way (two_way_traps), 18: where the old disc's ferries land the network leads outside (islands keep their classes), 19: a main road OSM leaves two-way is two-way whatever the disc's link was (attribute_encode.two_way_main_road), unless a one-way way of its name runs against it beside it (beside_one_way), 20: the old disc's ferries and car trains are links of the new tile, 21: the way out of a port leads to a main road, a ferry on a quay lands at the border node, 22: the old disc's ferries on the levels it had them on, a loop of road at each landing (ferry_levels), 23: a border node names every level the node across has (pair_slots), 24: a landing whose ferries would make more than seven links at a road node stays a node beside it (MAX_NODE_LINKS) (these five were 19 to 23 on #56's branch before #62 took 19)
LAYOUT_VERSION = 27         # bump when build() changes (the layouts kept in the cache); 3: Cyrillic names (latin.py), 4: V19 punctuation only, 5: old border pairs can gain a level, 6: their marks survive the second read of the slots, 7: a tail for an old node that has the slot without a node of its own, 8: the roads in a file of their own (KeptRoads), 9: Lithuanian street names (lithuanian.py), 10: Lithuania: a street's record by its place (street_records.py), 12: the numbers and names of POIs as the software reads them (xac_refs._width; 11 is taken by #11), 13: names with Å, Æ, Ø, Ä, Ö in the software's order (poi_table.weights), 14: two border nodes at one place each with its own slots at levels 2-4, 15: a street's record by its place in every country, 16: ranges of house numbers as they run along the link, 17: the attribute words of levels 2-4 from their level-1 links, the highest level in those of level 1, 18: no forbidden turn in the selection of levels 2-4, no minor-road flag (pair word 0 bit 12) on a road of class 0-2, 19: the numbers over 255 a street already has (18 is taken by #34), 20: house numbers where the unit shows them nearest to their houses, 21: a record of its own for a street whose house numbers another one of its name and place has, 22: Polish street names (polish.py), 23: the levels 3 and 4 of #51 and the islands of #55, and #34's 18, which went in at 21, 24: short main roads where the network of a class goes round (attribute_encode.short_joins) and the main roads OSM leaves two-way, 25: the carried ferries of #56, 27: wide records run across bridges (local_records.CHAIN_MASK without bit 30; 25 and 26 are taken by #56 and a local test)
_JOB = {}                   # what build_group's worker processes read (inherited by fork)


def tile_box(disc, tile: str, margin: float = CLIP_MARGIN) -> tuple:
    """(lon min, lat min, lon max, lat max) of the tile's old roads, ``margin`` degrees
    wider: the part of an extract the tile is built from (``osm_pbf.split``). OSM roads
    the tile takes are near its old ones, and house numbers further than
    ``osm_house_numbers.MAX_M`` from a road are not used."""
    from .geometry import GeometryDecoder
    from .model import lonlat
    m = next(m for m in disc.members if m.name == tile + "_1.xac")
    g = GeometryDecoder.decode(disc, m)
    (x0, y0), (x1, y1) = (lonlat(min(p.x for p in g.points), min(p.y for p in g.points)),
                          lonlat(max(p.x for p in g.points), max(p.y for p in g.points)))
    return x0 - margin, y0 - margin, x1 + margin, y1 + margin


def write_clips(disc, tiles: list, osm, directory: str) -> dict:
    """{tile: file}: each tile's part of ``osm`` (``tile_box``, with the ways joined to
    its ways: ``osm_pbf.split``), pickled into ``directory`` for ``build_group(...,
    clips=…)``."""
    return write_box_clips({t: tile_box(disc, t) for t in tiles}, osm, directory)


def write_box_clips(boxes: dict, osm, directory: str) -> dict:
    """``write_clips`` with the tiles' boxes given: {tile: box}."""
    import pickle
    from .osm_pbf import split
    os.makedirs(directory, exist_ok=True)
    out = {}
    for t, part in split(osm, boxes, joined=True).items():
        out[t] = os.path.join(directory, "%s.osm.pkl" % t)
        with open(out[t] + ".new", "wb") as f:
            pickle.dump(part, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(out[t] + ".new", out[t])
    return out


def _run(fn, items: list, workers: int, weight=None, done=None, size=None, report=None) -> list:
    """[fn(item)] in item order; with ``workers`` > 1 in forked processes, the heaviest
    items (``weight``) first. A process does one item and ends, so its memory goes back.
    ``done(item, result)`` is called in this process as each item is finished (progress).
    Only as many run at once as the memory holds (``memory.run_forked``: ``size(item)``,
    what an item's memory grows with, default ``weight``); ``report``: a progress callable
    told when items are held back or stopped for memory. An item is worked on with
    Python's garbage collector off (``_collector_off``)."""
    import gc
    from .memory import can_fork
    if workers <= 1 or len(items) <= 1 or not can_fork():
        out = []
        for x in items:
            off = _collector_off()
            try:
                out.append(fn(x))
            finally:
                if off:
                    gc.enable()
            if done:
                done(x, out[-1])
        return out
    from .memory import run_forked
    order = sorted(range(len(items)), key=lambda i: -(weight(items[i]) if weight else 0))
    gc.freeze()                         # the workers' collector leaves this process's objects alone
    try:
        return run_forked(fn, items, workers, order=order, done=done, size=size or weight,
                          initializer=_in_worker, report=report, budget=_budget_of(fn))
    finally:
        gc.unfreeze()


_BUDGETS: dict = {}                     # a kind of job -> what its jobs took so far in this process


def _budget_of(fn):
    """The memory estimate (``memory.Budget``) for the jobs of ``fn``, one for all the
    runs of a build: a tile's graph is made in the first round, again with the border
    nodes' roads agreed and again for the halves of every round of splits, and each run
    started on the first guess, its largest job alone until it ended (Poland: a dozen
    such starts, a minute or two each). None for a function without a name of its own."""
    from .memory import Budget
    key = (getattr(fn, "__module__", None), getattr(fn, "__qualname__", None))
    if None in key or "<lambda>" in key[1]:
        return None
    return _BUDGETS.setdefault(key, Budget())


def _collector_off() -> bool:
    """Turns Python's cyclic garbage collector off for the time of one tile's job; True
    when it was on (the caller turns it on again: a job in this process). A job makes
    millions of small objects that stay until it ends, and the collector looked through
    them thousands of times to free next to nothing: 15 % of a median Polish tile's time
    from its roads to its members (186 s to 158 s, the same bytes, Dec 24). What the
    collector alone can free (objects that point at each other) stays until the job's
    process ends, or until this process collects again: that tile's peak was 8 % higher.
    ``NTG1_COLLECTOR=on`` leaves the collector as it is (to compare)."""
    import gc
    if os.environ.get("NTG1_COLLECTOR", "") == "on" or not gc.isenabled():
        return False
    gc.disable()
    return True


def _in_worker():
    from . import higher_levels as hl
    hl.WORKERS = 1                      # a worker process cannot have workers of its own
    hl.THREADS = None
    _collector_off()                    # for good: the process does one job and ends


def _osm_of(t):
    clips = _JOB["clips"]
    if clips is None:
        return _JOB["osm"]
    from .osm_pbf import load_part
    return load_part(clips[t])


def _stamp(*parts) -> str:
    import hashlib
    return hashlib.sha1(repr(parts).encode()).hexdigest()[:16]


def _cached(name: str, make, directory: Optional[str] = None):
    """``make()``, kept in ``directory`` (default ``_JOB["cache"]``; None: no cache)
    under ``name``."""
    import pickle
    directory = directory or _JOB["cache"]
    if directory is None:
        return make()
    path = os.path.join(directory, name + ".pkl")
    if os.path.exists(path):
        used(path)
        with open(path, "rb") as f:
            return pickle.load(f)
    value = make()
    with open(path + ".%d" % os.getpid(), "wb") as f:
        pickle.dump(value, f, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(path + ".%d" % os.getpid(), path)
    return value


def tile_roads(nt) -> list:
    """The roads of a tile's input for the map and destination entry: [(end, end, attribute
    word, pair words, OSM tags)], without the disc's ferries (``build``'s
    ``report["roads"]``)."""
    return [(nt.tile.nodes[l.a], nt.tile.nodes[l.b], l.word, tuple(l.pair), nt.link_info[lid]["tags"])
            for lid, l in nt.tile.links.items() if not nt.link_info[lid].get("ferry")]


def roads_print(roads) -> bytes:
    """What names a tile's roads (``tile_roads``) in their order, apart from the bits of
    the highest level a road is on (``TOP_LEVEL``), which the searches of levels 3 and 4
    decide and neither the map nor destination entry reads: the same for a tile's input
    (``InputRoads``) and for the tile as laid out where the layout left the roads as they
    came."""
    import hashlib
    h = hashlib.sha256()
    texts = {}                          # one text for each tags object: the roads of a way share theirs
    for a, b, word, pair, tags in roads:
        text = texts.get(id(tags))
        if text is None:
            text = texts[id(tags)] = repr(sorted(tags.items())).encode() if tags else b"-"
        h.update(repr((a, b, word & ~TOP_LEVEL, pair)).encode())
        h.update(text)
    return h.digest()


class InputRoads:
    """A tile's roads as its input in the build cache has them (``tile_roads`` of the
    input with the classes chosen over the group), read when they are iterated: what the
    map and destination entry can be made from before the tile is laid out
    (``build_group``, ``before_levels``)."""

    def __init__(self, cache: str, name: str, classes: dict):
        self.cache, self.name, self.classes = cache, name, classes

    def touch(self) -> None:
        used(os.path.join(self.cache, self.name + ".pkl"))

    def __iter__(self):
        return iter(tile_roads(apply_classes(_load(self.name, self.cache), self.classes)))


class KeptRoads:
    """A tile's built roads (``build``'s ``report["roads"]``) in a file of the build
    cache, read when they are iterated: a country's roads (GBs as objects) are in memory
    only where the map or destination entry works on them, not in the process that
    builds the disc."""

    def __init__(self, path: str, count: int = 0):
        self.path, self.count = path, count

    def keep(self, roads: list) -> int:
        """Write the roads; their number."""
        import pickle
        with open(self.path + ".%d" % os.getpid(), "wb") as f:
            pickle.dump(roads, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(self.path + ".%d" % os.getpid(), self.path)
        return len(roads)

    def touch(self) -> None:
        used(self.path)                 # a build reads it: not for ``prune_cache`` yet

    def __len__(self) -> int:
        return self.count

    def __iter__(self):
        import pickle
        used(self.path)
        with open(self.path, "rb") as f:
            return iter(pickle.load(f))

    def digest(self) -> bytes:
        """What names the roads' content (for ``osm_country.stage_key``)."""
        import hashlib
        h = hashlib.sha256()
        with open(self.path, "rb") as f:
            for piece in iter(lambda: f.read(1 << 20), b""):
                h.update(piece)
        return h.digest()


def used(path: str) -> None:
    """Mark a build-cache file as read now (its time of change is when a build last used
    it: ``osm_country.prune_cache`` removes the files no build uses any more)."""
    try:
        os.utime(path)
    except OSError:
        pass


def too_large(tiles: list, sizes: dict, spare: int, shrink=frozenset()) -> list:
    """[(tile, (bytes, blocks it may have))] for the tiles whose estimated band sizes
    (``sizes[t]``: (its blocks, [bytes of each band]) from ``build(..., sizes_only=True)``)
    do not fit, as the layout of ``tiles`` in this order would find them: each tile may take
    up to ``xac_tile.MAX_TILE_BLOCKS`` blocks from the ``spare`` ones that the tiles before
    it left; the tiles in ``shrink`` (halves of split tiles) use only the blocks they need."""
    out = []
    for t in tiles:
        k, bands = sizes[t][:2]
        try:
            if t in shrink:
                k = min(k, max(1, sum(xac_tile.allot_blocks(bands, 0, xac_tile.MAX_TILE_BLOCKS))))
            room = max(0, min(spare, xac_tile.MAX_TILE_BLOCKS - k))
            spare -= max(0, sum(xac_tile.allot_blocks(bands, k, room)) - k)
        except xac_tile.TooMuchData:
            out.append((t, (sum(bands), min(xac_tile.MAX_TILE_BLOCKS, k + spare))))
    return out


def may_be_too_large(tiles: list, early: dict) -> list:
    """[(tile, (bytes, blocks it could need))] for the tiles that could need more than
    ``xac_tile.MAX_TILE_BLOCKS`` blocks, whatever roads levels 3 and 4 take
    (``early[t]``: ``build(..., sizes_only="early")``, the network's bytes at the most the
    levels can make them). The level-2 network's bytes go into up to three bands, one for each of levels 4, 3 and 2 the tile has, and every band
    starts a block: next to the blocks their sum needs, one more for each of levels 3 and
    4. A tile this passes fits whatever the searches over the group find (``too_large``
    with all the numbers it asks for), so no tile is found too large after them, when a
    split means searching the whole region again; a tile it stops could have fitted (in
    Germany one tile in thirty), and is split all the same."""
    out, per = [], xac_tile.BLOCK_BYTES
    for t in tiles:
        _, network, middle, rest, levels = early[t]
        need = sum(-(-b // per) for b in (network, middle, rest)) + (levels if network else 0)
        if need > xac_tile.MAX_TILE_BLOCKS:
            out.append((t, (network + middle + rest, need)))
    return out


def beyond_the_early_count(tiles: list, early: dict, sizes: dict) -> tuple:
    """(the tiles whose bytes after levels 3 and 4 are not within what the check before
    them counted, (the least, the most) thousandths a network came out under its count).
    ``early``, ``sizes``: as for ``may_be_too_large`` and ``too_large``. The network's
    bytes may be fewer than counted (``costliest_words``), never more; the middle band's
    and the rest's are the same bytes."""
    after = {t: (sum(sizes[t][1][:3]), sum(sizes[t][1][3:6]), sizes[t][1][6]) for t in tiles}
    off = [t for t in tiles if after[t][0] > early[t][1] or after[t][1:] != tuple(early[t][2:4])]
    under = [1000.0 * (early[t][1] - after[t][0]) / early[t][1] for t in tiles if early[t][1]]
    return off, (min(under, default=0.0), max(under, default=0.0))


def blocks_wanted(tiles: list, sizes: dict, shrink=frozenset()) -> int:
    """The spare block numbers the layout of ``tiles`` takes where there are enough
    (``sizes``, ``shrink``: as for ``too_large``, whose count this follows)."""
    n = 0
    for t in tiles:
        k, bands = sizes[t][:2]
        if t in shrink:
            k = min(k, max(1, sum(xac_tile.allot_blocks(bands, 0, xac_tile.MAX_TILE_BLOCKS))))
        n += max(0, sum(xac_tile.allot_blocks(bands, k, max(0, xac_tile.MAX_TILE_BLOCKS - k))) - k)
    return n


def _tile_stamp(t) -> str:
    """What a tile's input depends on: the old tile, the extract's part, the options."""
    import hashlib
    disc, h = _JOB["disc"], _JOB["halves"].get(t)
    m = next(m for m in disc.members if m.name == t + "_1.xac")
    old = hashlib.sha1(disc.read(m.offset, m.size)).hexdigest()
    clips = _JOB["clips"]
    with open(clips[t], "rb") as f:
        part = hashlib.sha1(f.read()).hexdigest()
    sides = h and (h["parent"],) + h["sides"].stamp()
    return _stamp(CACHE_VERSION, t, old, part, _JOB["include_key"], _JOB["simplify_m"], sides, sorted(_JOB["shared"][t]))


class TileTooLarge(InvalidError):
    """Tiles whose roads need more blocks than a tile may have (``xac_tile.MAX_TILE_BLOCKS``):
    ``tiles`` (names like ``ED722_LU00``). Such a tile has to be split
    (``tile_split.split_tiles``)."""

    def __init__(self, tiles, message: str):
        super().__init__(message)
        self.tiles = list(tiles)


class TilesWithoutRoads(InvalidError):
    """Tiles (``tiles``, names like ``ED722_HR0N``) OSM has no road for: sea, or a corner of
    the country outside its extract. There is nothing to build them from, so they stay as
    the disc has them: the caller leaves them out of the group."""

    def __init__(self, tiles):
        super().__init__("No roads in OSM for %s" % ", ".join(tiles))
        self.tiles = list(tiles)


class NoBlockNumbers(InvalidError):
    """The tiles together need more block numbers than the disc has left. All tiles of a
    disc share one u16 range (``subset.spare_blocks``: 805 are free on the whole V19 disc,
    many thousands once regions are left out), so splitting a tile does not help: the new
    piece takes numbers of its own."""

    def __init__(self, need: int, spare: int):
        super().__init__("Not enough spare block numbers: the new roads need at least %d more, the disc has %d left. "
                         "Leave out regions to free the numbers of their tiles." % (need, spare))
        self.need, self.spare = need, spare


# links per block for the least a tile can need: more than any tile measured had (Czechia's
# tiles that grew: 1,590-1,955), as this stops a build for good where a split only costs time
SURE_LINKS_PER_BLOCK = 2250


def least_blocks(links: dict, blocks: dict, over, halves=frozenset()) -> int:
    """The block numbers a group takes at the very least, known once its roads are read:
    ``links`` {tile: links of its road graph}, ``blocks`` {tile: (its level-1 blocks, its
    blocks of all levels)}. A tile in ``over`` is split, and the new piece starts with as
    many blocks as the tile has (``tile_add.clone_tile``); another tile grows by what its
    links need beyond its level-1 blocks. ``halves`` use only the blocks they need and are
    not counted."""
    over = set(over)
    return sum(blocks[t][1] for t in over) + sum(
        max(0, n // SURE_LINKS_PER_BLOCK - blocks[t][0]) for t, n in links.items() if t not in over and t not in halves)


class _Cuts:
    """What build_group keeps of a tile's graph while the graph itself waits in the cache:
    the free cuts with their places, and the new border nodes found among them."""

    def __init__(self, graph):
        self.free_cuts = graph.free_cuts
        self.nodes = {n: graph.nodes[n] for n in graph.free_cuts}
        self.new_border = set()
        self.moved = {}                 # free cut -> its new place (``_pair_ends``)
        self.counts = (len(graph.nodes), len(graph.links))
        # the old border nodes, for ``_agree``: where each is, the road it lies on, the
        # roads it could lie on
        self.places = {key: graph.nodes[n] for n, key in graph.border.items()}
        self.placed = graph.border_on
        self.roads = graph.border_roads


AGREE_ROUNDS = 5
AGREED_SLACK_M = 5.0        # an agreed road may lie this much further from the border node than measured
NO_ROAD = (None, 0, 0.0, None, None)     # agreed for a border node: it stays off the roads


def _border_view(graph) -> tuple:
    """({old border key: place}, the road of those on one, the roads each could lie on:
    ``OsmTileGraph.border_on`` and ``border_roads``) of a tile's graph or its ``_Cuts``."""
    if isinstance(graph, _Cuts):
        return graph.places, graph.placed, graph.roads
    return {key: graph.nodes[n] for n, key in graph.border.items()}, graph.border_on, graph.border_roads


def _one_crossing(a: tuple, b: tuple) -> bool:
    """Whether two tiles' roads at a shared border node, (way id, direction, inner,
    outer, joint) each, are one road through it: the same way from there in opposite
    directions (the same piece of it: a track can pass a place twice), or two ways that
    go on into each other at an OSM node there, each tile with its own (OSM's ways are
    often divided where the old tiles are). Not two ways that end at a junction: a slip
    road in one tile and the motorway it joins in the other would leave the motorway of
    the second cut at the junction."""
    if a[0] == b[0]:
        return a[1] == -b[1] and (None not in (a[2], b[3]) and a[2] == b[3] or None not in (a[3], b[2]) and a[3] == b[2])
    return a[4] is not None and a[4] == b[4]


def _agree(graphs: dict, tiles: list, tried: Optional[dict] = None, own: Optional[dict] = None,
           failed: Optional[dict] = None) -> tuple:
    """One road for each old border node pair that two of the tiles share: ({tile: {key:
    (way id, direction, metres, inner, outer)}}, as ``osm_tile._border_splits`` takes
    them, counts by how the pair was decided).

    An old border node and its partner in the neighbouring tile are at one place, and a
    route crosses there from the road of the one to the road of the other. Each tile puts
    its node on a road on its own (``osm_tile._border_splits``: the nearest road that runs
    into the tile as the old road did), and where OSM's roads lie away from the old ones,
    or several meet at the place, the two choices can be two different roads: a motorway
    in one tile and its slip road in the other, with the motorway of the second tile
    ending at the edge. So the pair is decided here, once for both:

    * the two already lie on one road through the place (``_one_crossing``): kept;
    * else the road one of them took on its own: the one that the other tile found to
      run into it there as well, in the opposite direction (``border_roads``), else
      the nearer of the two, else the road of the tile whose node lies on one. The other tile takes
      it whatever the old road's direction says there: a crossing that works is worth
      more than its doubt, and at a junction on the edge it gets the junction (its own
      roads meet the crossing there);
    * neither on a road: left as it is.

    ``build_group`` builds the tiles whose own choice was another again, with the
    decided roads given (``agreed``), and asks again. ``tried``: what the tiles were
    given so far; ``own``: {tile: (the roads its border nodes took, those they could
    take)} when the tiles were built on their own, from which a pair is decided also
    in later rounds; ``failed``: {(tile, key): roads}, filled here. A tile that was
    given a road and still is not on it cannot take it (the road's next node on its
    side belongs to the other tile already, through another border node: two old
    crossings at a junction). That road is out (``failed``) and the other tile's is
    tried. When none is left, neither tile puts the node on a road (``NO_ROAD``): on
    one side only, it would cut that tile's road for a crossing that leads nowhere."""
    view = {t: _border_view(graphs[t]) for t in tiles}
    tried = tried or {}
    own = own or {t: view[t][1:] for t in tiles}
    failed = failed if failed is not None else {}
    at = collections.defaultdict(list)
    for t in tiles:
        for key, xy in view[t][0].items():
            at[xy].append((t, key))
    decided, counts = {t: {} for t in tiles}, collections.Counter()
    pairs = []
    for xy in sorted(at):
        here = collections.defaultdict(list)
        for t, key in at[xy]:
            here[t].append(key)
        if len(here) != 2:
            continue
        (ta, keys_a), (tb, keys_b) = sorted(here.items())
        if len(keys_a) != len(keys_b) or len(keys_a) > 3:
            continue
        # two nodes of each tile at one place (the disc has such): which belongs to which
        # is the way round in which more of them lie on one road
        import itertools
        fit = lambda ka, kb: (ka in view[ta][1] and kb in view[tb][1] and _one_crossing(view[ta][1][ka], view[tb][1][kb]))
        order = max(itertools.permutations(sorted(keys_b)), key=lambda perm: sum(fit(ka, kb) for ka, kb in zip(sorted(keys_a), perm)))
        pairs += [(ta, ka, tb, kb) for ka, kb in zip(sorted(keys_a), order)]
    for ta, ka, tb, kb in pairs:
        on_a, on_b = view[ta][1].get(ka), view[tb][1].get(kb)
        given = [tried.get(t, {}).get(k) for t, k in ((ta, ka), (tb, kb))]
        if NO_ROAD in given:
            decided[ta][ka] = decided[tb][kb] = NO_ROAD
            counts["no road for both"] += 1
            continue
        if on_a is None and on_b is None:
            counts["no road"] += 1
            continue
        if on_a is not None and on_b is not None and _one_crossing(on_a, on_b):
            counts["agree"] += 1                        # also two ways that meet there: each keeps its own
            for t, k, on in ((ta, ka, on_a), (tb, kb, on_b)):
                metres = next((r[0] for r in view[t][2].get(k, ()) if r[1:3] == on[:2]), BORDER_SNAP)
                decided[t][k] = on[:2] + (metres + AGREED_SLACK_M,) + on[2:4]
            continue
        # a road a tile was given and is not on is out; roads as tile A sees them
        out = failed.setdefault((ta, ka), set())
        for g, t, k, turn in ((given[0], ta, ka, 1), (given[1], tb, kb, -1)):
            if g is not None and not _on_its_road(graphs[t], k, g):
                out.add((g[0], g[1] * turn))
        # the tiles' own choices: (way id, A's direction) -> metres, and the roads taken
        ra = {(r[1], r[2]): r[0] for r in own[ta][1].get(ka, ())}
        rb = {(r[1], -r[2]): r[0] for r in own[tb][1].get(kb, ())}
        on_a, on_b = own[ta][0].get(ka), own[tb][0].get(kb)
        pa, pb = on_a and on_a[:2], on_b and (on_b[0], -on_b[1])
        # the road of one of the two: one that the other tile can take as well (the same
        # piece of it: as far from the place for both), else the nearer
        options = []
        for road, mine, theirs in ((pa, ra, rb), (pb, rb, ra)):
            if road is not None and road not in out:
                metres = mine.get(road, BORDER_SNAP)
                options.append((not (road in theirs and abs(theirs[road] - metres) <= AGREED_SLACK_M), metres, road))
        if not options:
            decided[ta][ka] = decided[tb][kb] = NO_ROAD
            counts["no road for both"] += 1
            continue
        other, metres, choice = min(options)
        counts["a road both take" if not other else "the nearer of two roads" if pa is not None and pb is not None
               else "the road of the one tile"] += 1
        # the piece of the road as well: that of the tile whose road it is, the other
        # tile's on the far side of the border node (inner and outer the other way round)
        piece = on_a[2:4] if pa == choice else on_b[3:1:-1]
        decided[ta][ka] = tuple(choice) + (metres + AGREED_SLACK_M,) + piece
        decided[tb][kb] = (choice[0], -choice[1], metres + AGREED_SLACK_M) + piece[::-1]
    return decided, counts


def _on_its_road(graph, key, road: tuple) -> bool:
    """Whether the tile's border node lies on the road decided for it (``_agree``): the
    way, the direction, and no further from it than decided."""
    _, placed, roads = _border_view(graph)
    on = placed.get(key)
    if road[0] is None:
        return on is None
    if on is None or on[:2] != road[:2]:
        return False
    metres = next((r[0] for r in roads.get(key, ()) if r[1:3] == on[:2]), None)
    return metres is None or metres <= road[2]


def _on_its_piece(graph, key, road: tuple) -> bool:
    """... and on the piece of the road decided, where one is named and the tile's road
    has it (the next node on the tile's side or on the other is the one named)."""
    on = _border_view(graph)[1].get(key)
    return _on_its_road(graph, key, road) and (on is None or road[3:5] == (None, None)
                                                or any(w is not None and w == b for w, b in zip(road[3:5], on[2:4])))


PAIR_M = 150.0      # how far apart two ends of one road may be cut and still be made a pair


def _pair_ends(graphs: dict, tiles: list) -> list:
    """The new border node pairs among the tiles' free cuts: [[(tile, node), (tile, node)]].

    Both tiles cut a road that crosses between them, each at its own estimate of the
    edge. Where the two estimates agree, the two ends lie on the same piece of road at the
    same place (``free_cuts`` key and place equal), and they pair as they are. Where they
    do not, because each tile simplifies the road with its own neighbours or takes its
    side from a border node, the ends lie apart: on the same OSM way, or on two ways that
    meet at an OSM node. These pair too, the nearest first, up to ``PAIR_M``; the end in
    the later tile moves to the place of the other (``_Cuts.moved``), so the pair has one
    place. Ends that stay open are towards tiles outside the group, or where the other
    tile's road runs on past the end (its road has no end there)."""
    from .osm_tile import _metres
    ends = collections.defaultdict(list)            # (road piece, place) -> [(tile, node)]
    for t in tiles:
        for n, key in graphs[t].free_cuts.items():
            ends[(key, graphs[t].nodes[n])].append((t, n))
    pairs = sorted([sorted(v) for v in ends.values() if len(v) == 2 and v[0][0] != v[1][0]])
    taken = {e for v in pairs for e in v}
    by = collections.defaultdict(set)               # OSM way or OSM node -> open ends
    for t in tiles:
        for n, key in graphs[t].free_cuts.items():
            if (t, n) not in taken:
                by[("way", key[0])].add((t, n))
                for o in key[1:]:
                    if o is not None:
                        by[("node", o)].add((t, n))
    order = {t: i for i, t in enumerate(tiles)}
    near = set()
    for group in by.values():
        group = sorted(group)
        for i, (ta, na) in enumerate(group):
            for tb, nb in group[i + 1:]:
                if ta == tb:
                    continue
                (ax, ay), (bx, by_) = graphs[ta].nodes[na], graphs[tb].nodes[nb]
                kx, ky = _metres(ay * 0.000009)
                d = math.hypot((ax - bx) * kx, (ay - by_) * ky)
                if d <= PAIR_M:
                    near.add((d, (ta, na), (tb, nb)) if order[ta] < order[tb] else (d, (tb, nb), (ta, na)))
    loose = []
    for d, a, b in sorted(near):
        if a in taken or b in taken:
            continue
        taken |= {a, b}
        loose.append([a, b])
        (ta, na), (tb, nb) = a, b
        place = graphs[ta].nodes[na]
        if graphs[tb].nodes[nb] != place:
            graphs[tb].nodes[nb] = place
            if isinstance(graphs[tb], _Cuts):
                graphs[tb].moved[nb] = place
    return pairs, loose


class _GroupTile:
    """What the search over a group needs of a tile: its border nodes with their tails,
    the links of a level's network (``links``) and their nodes. The tile's first node
    stays first (``group_selection`` takes its latitude).

    The nodes and the links are held packed (their pickle) and made anew each time they
    are read, so a reader takes them once (``nodes = tile.nodes``) and lets them go with
    the tile. As objects, Germany's 443 tiles were 5 GB in the main process from the
    inputs to the levels (a half of a split tile comes with all its links), and what was
    left of them between the build's lasting data kept 3 GB from going back afterwards
    (Dec 17). ``border`` is held as it is: the search marks the tails (``mark``); so are the
    turn restrictions (``forbidden``), a few hundred a tile."""

    def __init__(self, tile, links: set):
        need = {n for i in links for n in (tile.links[i].a, tile.links[i].b)} | set(tile.border)
        first = next(iter(tile.nodes))
        self.border = {n: list(tail) for n, tail in tile.border.items()}
        self.forbidden = set(tile.forbidden)        # turn restrictions: the routes chosen must be legal
        self._pack({n: xy for n, xy in tile.nodes.items() if n in need or n == first},
                   {i: tile.links[i] for i in links})

    def _pack(self, nodes: dict, links: dict) -> None:
        import pickle
        self.count = len(links)
        self.packed_nodes = pickle.dumps(nodes, pickle.HIGHEST_PROTOCOL)
        self.packed_links = pickle.dumps(links, pickle.HIGHEST_PROTOCOL)

    @property
    def nodes(self) -> dict:
        import pickle
        return pickle.loads(self.packed_nodes)

    @property
    def links(self) -> dict:
        import pickle
        return pickle.loads(self.packed_links)

    def keep(self, links) -> None:
        """Only these links from here on, with their nodes and the border nodes: a level's
        network once it is chosen (the search of the next level reads no other link)."""
        if len(links) >= self.count:
            return
        nodes, kept = self.nodes, {i: l for i, l in self.links.items() if i in links}
        need = {n for l in kept.values() for n in (l.a, l.b)}
        first = next(iter(nodes))
        self._pack({n: xy for n, xy in nodes.items() if n in need or n in self.border or n == first}, kept)


def _graph_name(t, own: bool = False) -> str:
    """The cache name of the tile's graph: built with the roads agreed for its border
    nodes (``_JOB["agreed"]``) or, without any or with ``own``, on its own."""
    agreed = None if own else _JOB.get("agreed", {}).get(t)
    if agreed:
        return "%s-%s-%s-graph" % (t, _JOB["stamps"][t], _stamp(sorted(agreed.items())))
    return "%s-%s-graph" % (t, _JOB["stamps"][t])


def _base_name(t, new_border, moved=None, classes=None) -> str:
    """The cache name of the tile's input as the tile makes it on its own
    (``new_tile_input``); with ``classes``, of what follows from it with the classes
    chosen over the group (``_input_name``)."""
    parts, agreed = [sorted(new_border)], _JOB.get("agreed", {}).get(t)
    if moved:
        parts.append(sorted(moved.items()))
    if agreed:
        parts.append(("agreed", sorted(agreed.items())))
    if classes:
        parts.append(("classes", sorted(classes.items(), key=repr)))
    if classes is not None:
        parts.append("new border nodes at level 2")     # the rule of _input_job
    return "%s-%s-%s-%s" % (t, _JOB["stamps"][t], _stamp(*parts), "input" if classes is not None else "base")


def _input_name(t, new_border, moved=None) -> str:
    """The name of the tile's input with the classes chosen over the group
    (``_JOB["classes"]``): its level-2 links in the cache, and what the later stages'
    names are made from."""
    return _base_name(t, new_border, moved, _JOB.get("classes", {}).get(t, {}))


def _load(name: str, directory: Optional[str] = None):
    import pickle
    path = os.path.join(directory or _JOB["cache"], name + ".pkl")
    used(path)
    with open(path, "rb") as f:
        return pickle.load(f)


def _places_job(t):
    """{key: place} of the tile's old border nodes (a half of a split tile: its own)."""
    h = _JOB["halves"].get(t)
    border = old_border_nodes(_JOB["disc"], t + "_1.xac")[0]
    return {key: xy for key, xy in border.items() if h["sides"].half(xy)} if h else border


def _graph_job(t):
    """Phase 1 of build_group for one tile: its sides and its graph from OSM (with a
    cache: None and the graph's ``_Cuts``, the rest stays in the cache). With roads
    agreed for its border nodes (``_JOB["agreed"]``, the second time round), the graph
    with these."""
    from . import osm_tile
    agreed = _JOB.get("agreed", {}).get(t)

    def make():
        disc, h = _JOB["disc"], _JOB["halves"].get(t)
        if h:
            sides = h["sides"]
        elif agreed:                    # the tile's area is the same as the first time
            sides = _JOB["sides"][t] if _JOB["cache"] is None else _load(_graph_name(t, own=True))[0]
        else:
            sides = tile_sides(disc, t, kept=None if _JOB["cache"] is None else _cached)
        border, inward = old_border_nodes(disc, t + "_1.xac")
        if h:
            border = {key: xy for key, xy in border.items() if h["sides"].half(xy)}
        graph = osm_tile.tile_graph_from_osm(_osm_of(t), sides, border, inward=inward, agreed=agreed,
                                             shared=_JOB["shared"][t], **_JOB["options"])
        if h:                           # the old disc's ferries across the line of the split
            from .geometry import GeometryDecoder
            ferry_cuts(graph, GeometryDecoder.decode(disc, next(m for m in disc.members if m.name == t + "_1.xac")), sides)
        return sides, graph
    if _JOB["cache"] is None:
        return make()
    return None, _Cuts(_cached(_graph_name(t), make)[1])


def _base_job(t):
    """Phase 2 of build_group for one tile: its input (``new_tile_input``), with the
    classes it gives its roads on its own. The result is (the input, its ``class_view``);
    with a cache the input stays there and the result is the view."""
    cuts = _JOB["graphs"][t]

    def make():
        sides, graph = (_JOB["sides"][t], cuts) if _JOB["cache"] is None else _load(_graph_name(t))
        graph.new_border |= cuts.new_border
        graph.nodes.update(getattr(cuts, "moved", {}))
        return new_tile_input(_JOB["disc"], t + "_1.xac", _osm_of(t), sides, include=_JOB["include"],
                              simplify_m=_JOB["simplify_m"], graph=graph, region=_JOB["regions"][t])
    if _JOB["cache"] is None:
        nt = make()
        return nt, class_view(nt)
    return class_view(_cached(_base_name(t, cuts.new_border, cuts.moved), make))


def _port_job(t):
    """For a tile with a port at a border node (``_JOB["ports"]``): ``port_view`` of its
    input, which is in the cache."""
    cuts = _JOB["graphs"][t]
    return port_view(_load(_base_name(t, cuts.new_border, cuts.moved)), _JOB["ports"][t])


def _input_job(t):
    """Phase 3 for one tile, with the classes chosen over the group (``_JOB["classes"]``)
    in its input: unless it is a half of a split tile, its level-2 links. With a cache
    these are kept there, and the result is (the tile's ``_GroupTile`` for the level-2
    links, the level-2 links, the first link at each new border node, the old border nodes
    whose road has changed, the ferries' levels and ends: ``ferry_levels``, and
    ``roads_print`` of the input's roads); without one, (the level-2 links, the ferries'
    levels and ends)."""
    cuts = _JOB["graphs"][t]
    if _JOB["cache"] is None:
        nt = _JOB["inputs"][t]                          # build_group has put the classes in
    else:
        nt = apply_classes(_load(_base_name(t, cuts.new_border, cuts.moved)), _JOB["classes"].get(t, {}))

    ferries, _, ends = ferry_levels(nt)

    def make():
        # a new border node is a border node of level 2 as nearly every one of the disc's
        # is: its road is a way into the tile like any other (docs/LONG-ROUTES.md); the
        # old disc's ferries and their landings' loops are on it as well (``ferry_levels``)
        if t in _JOB["whole"]:
            return None
        return level_selection(nt.tile, _JOB["tables"], 2, also=nt.new_border)[0] | ferries[2]
    if _JOB["cache"] is None:
        return make(), (ferries, ends)
    level2 = _cached(_input_name(t, cuts.new_border, cuts.moved), make)
    return (_GroupTile(nt.tile, level2 if level2 is not None else set(nt.tile.links)), level2, _link_at(nt),
            _changed_at(nt), (ferries, ends), roads_print(tile_roads(nt)))


def _quay_job(t):
    """For a tile with another tile's ferry at a border node (``_JOB["quays"][t]``:
    (``ferry_quays``, the tile's level-2 links)): (``ferry_levels``' links with them, the
    tile's ``_GroupTile`` with the level-2 links among them)."""
    cuts = _JOB["graphs"][t]
    quays, level2 = _JOB["quays"][t]
    nt = apply_classes(_load(_base_name(t, cuts.new_border, cuts.moved)), _JOB["classes"].get(t, {}))
    levels = ferry_levels(nt, quays)[0]
    return levels, (None if level2 is None else _GroupTile(nt.tile, set(level2) | levels[2]))


def _link_at(nt) -> dict:
    """{border node: its links}, for the tile's new and old border nodes."""
    ends_of = collections.defaultdict(list)
    for i, l in nt.tile.links.items():
        for n in (l.a, l.b):
            if n in nt.tile.border:
                ends_of[n].append(i)
    return {n: tuple(v) for n, v in ends_of.items()}


def _changed_at(nt) -> set:
    """The old border nodes whose road is not the disc's road of 2017 any more: a link
    there has no disc link under it (a road built since, or one too far from the disc's
    link to take its attributes: ``attribute_encode.may_inherit``), a piece that took
    another piece's word has another class than the disc's link there (``unlike_at``),
    or a rule has given it another class (``ramp_classes``, ``connect_classes``,
    ``group_classes``). The disc's slots at such a node were chosen for another road."""
    out = set()
    for i, l in nt.tile.links.items():
        info = nt.link_info[i]
        as_on_disc = info["tags"] is None or info["old"] or "like" in info
        if not as_on_disc or any(why in info for why in ("ramp", "joined", "driven", "unlike")):
            out.update(n for n in (l.a, l.b) if n in nt.old_of_border)
    return out


def pair_slots(theirs: dict, their_blocks: dict) -> dict:
    """{level: (global block number, byte offset)}: the slots of a border node of a pair,
    from the node across (``theirs``: {level: (block of the tile's level, node word)} for
    the levels it exists at; ``their_blocks``: {level: the tile's global block numbers}).

    Every level the node across exists at, whether or not this one does. The two differ
    where one tile's road is in a level and the other tile has no unit of it: west of
    Volos the road in GR3B is level 3 up to the border and GR20 has no level 3 at all.
    The disc's GR20 nodes there name GR3B's level-3 node in their slot 3 (V19 has 148
    such crossings in Greece), and a route whose next tile is held at level 3 passes
    only so. With the levels both have alone (until Dec 29) GR20's slot 3 was emptied,
    and no route from far away reached the port of Volos' ferries: Athens to Skiathos
    and Skopelos had none."""
    return {lv: (their_blocks[lv][block], 2 * word) for lv, (block, word) in theirs.items()}


def _has_slot(tail, level: int) -> bool:
    """Whether a border node's tail has a slot (or ``build_group``'s placeholder) at ``level``."""
    return bool(tail[2 * level - 1] or tail[2 * level] & 0x7FFF)


def _placeholder(tail, level: int) -> bool:
    """Whether the tail's slot at ``level`` is ``build_group``'s mark: no block, offset 1
    (a slot's offset is even)."""
    return tail[2 * level - 1] == 0 and tail[2 * level] & 0x7FFF == 1


def _with_marks(tail: list, marked: list) -> list:
    """``tail`` (an old border node's slots as the disc has them now, after the neighbours
    laid out before) with ``build_group``'s marks of ``marked`` (the same node's tail as
    the search left it): the levels the node gains stay marked when its slots are read
    again."""
    if len(tail) == 9 and len(marked) == 9:
        for level in (2, 3, 4):
            if _placeholder(marked, level) and not _has_slot(tail, level):
                tail[2 * level] |= 1
    return tail


def _graph_counts(graph) -> tuple:
    return getattr(graph, "counts", None) or (len(graph.nodes), len(graph.links))


def _search_hook(progress, key: str):
    """``higher_levels.PROGRESS`` for a stage: (sources done, sources added)."""
    if not isinstance(progress, P.Tracker):
        return None

    def hook(done=0, added=0):
        if added:
            progress.grow(key, added)
        if done:
            progress.advance(key, done)
    return hook


def _split_level2(group: dict, tables, tiles: list, whole: dict, joins, progress=None,
                  cache: Optional[str] = None, names: Optional[dict] = None, also=()) -> dict:
    """{tile: level-2 links} of the pieces of the split tiles (``whole``: piece -> its
    parent): each parent's pieces are searched as the one tile they were
    (``group_selection`` over them, joined at ``joins``). With a ``cache``, each parent's
    result is kept there, named by its pieces' inputs (``names``: piece -> the cache name
    of its input, ``_input_name``) and their joins, so a restart does not search again.
    ``also``: the new border nodes (tile, node), border nodes of the level where they lead
    to a tile outside the parent."""
    from . import higher_levels as hl
    parts = {}
    for t in tiles:
        if t in whole:
            parts.setdefault(whole[t], []).append(t)

    def name(parent):
        part = parts[parent]
        own = sorted(map(sorted, (j for j in joins if j[0][0] in part and j[1][0] in part)))
        out = sorted(tn for tn in map(tuple, also) if tn[0] in part)
        return "%s-%s-level2" % (str(parent).replace("/", "_"), _stamp(
            CACHE_VERSION, [(t, names[t]) for t in part], own, *([out] if out else [])))
    kept = set()
    if cache is not None:                               # the stage's scale: the splits (pieces - 1)
        kept = {p for p in parts if os.path.exists(os.path.join(cache, name(p) + ".pkl"))}
        P.plan(progress, "level2", sum(len(v) - 1 for p, v in parts.items() if p not in kept),
               sum(len(v) - 1 for p, v in parts.items() if p in kept))
    P.start(progress, "level2", None)
    saved, hl.PROGRESS = hl.PROGRESS, _search_hook(progress, "level2")
    within = {}
    try:
        for parent in sorted(parts, key=str):
            part = {t: group[t] for t in parts[parent]}

            def search(part=part):
                if also:
                    return group_selection(part, tables, 2, {t: set(x.links) for t, x in part.items()}, joins, also)
                return group_selection(part, tables, 2, {t: set(x.links) for t, x in part.items()}, joins)
            within.update(search() if cache is None else _cached(name(parent), search, cache))
    finally:
        hl.PROGRESS = saved
    P.finish(progress, "level2", "level 2 of split tiles from the cache: %s" % ", ".join(sorted(map(str, kept)))
             if cache is not None and kept else None)
    return within


def _group_ports(disc, group: dict, tiles: list, whole: dict, within: dict) -> dict:
    """{(tile, node): port} for the border nodes of levels 3 and 4 that no road of the
    level-2 network reaches (``old_ports``), for ``group_selection``."""
    out = {}
    for t in tiles:
        tile = group[t]
        links = tile.links
        ended = {n for i in within[t] for n in (links[i].a, links[i].b)}
        keys = {n[1]: n for n in level_border(tile, 3) | level_border(tile, 4)
                if isinstance(n, tuple) and len(n) == 2 and n[0] == "border" and n not in ended}
        if not keys:
            continue
        w = whole.get(t, t)
        name = (w if w.startswith("ED722_") else "ED722_" + w) + "_1.xac"
        for key, xy in old_ports(disc, name, keys).items():
            out[(t, keys[key])] = xy
    return out

def old_junctions(disc, tiles: list, whole: dict, level: int) -> list:
    """(x, y) of the old disc's junctions at ``level`` (nodes of three or more links in a
    tile's unit of ``ED722_<region>_<level>.b``) in these tiles, sorted."""
    from .attributes import AttributeDictionary
    from .subset import tile_table
    from . import xac_vector as xv
    table = tile_table(disc, strict=False)
    index = {"ED722_" + c: i for i, c in enumerate(table.codes)}
    numbers = collections.defaultdict(set)              # region -> tile numbers
    for t in tiles:
        w = whole.get(t, t)
        i = index.get(w if w.startswith("ED722_") else "ED722_" + w)
        if i is not None and table.region.get(i) is not None:
            numbers[table.region[i]].add(i)
    if not numbers:
        return []
    members = {m.name: m for m in disc.members}
    words = AttributeDictionary.decode(disc).words
    out = set()
    for region, wanted in numbers.items():
        m = members.get("ED722_%d_%d.b" % (region, level))
        if m is None:
            continue
        raw = disc.read(m.offset, m.size)
        for k in range(unpack_from(">H", raw, 22)[0]):
            at = 24 + 16 * k
            number = unpack_from(">H", raw, at)[0]
            off, size = unpack_from(">2I", raw, at + 4)
            if number not in wanted or size <= 20 + xv.HEADER_BYTES or raw[off:off + 11] != b"VEKTORBLOCK":
                continue
            _, nodes, links, _ = xv.tile_graph([raw[off + 20:off + size]], words, level)
            degree = collections.Counter()
            for l in links.values():
                if l.a != l.b:
                    degree[(nodes[l.a].x, nodes[l.a].y)] += 1
                    degree[(nodes[l.b].x, nodes[l.b].y)] += 1
            out.update(p for p, d in degree.items() if d >= 3)
    return sorted(out)

def _level_groups(disc, tiles: list, whole: dict) -> list:
    """The tiles split by the disc's region (a split tile's new half by its parent's), in
    tile order: the groups over which levels 3 and 4 are chosen."""
    from .subset import tile_table
    table = tile_table(disc, strict=False)
    index = {"ED722_" + c: i for i, c in enumerate(table.codes)}
    parts = collections.defaultdict(list)
    for t in tiles:
        w = whole.get(t, t)             # split_tiles names the parent by its code ("NL14")
        parts[table.region.get(index.get(w if w.startswith("ED722_") else "ED722_" + w))].append(t)
    return [parts[r] for r in sorted(parts, key=lambda r: (r is None, r or 0))]


def build_group(disc, tiles: list, osm, include=None, simplify_m: Optional[float] = None,
                report: Optional[dict] = None, spare: Optional[list] = None, progress=None,
                halves: Optional[dict] = None, workers: int = 1, clips: Optional[dict] = None,
                cache: Optional[str] = None, max_links: Optional[int] = None, before_levels=None) -> dict:
    """New member bytes for several tiles from OSM, a country for example (``tiles``:
    names like ``ED722_LU00``). The tiles are built one after the other, each against the
    result so far, so they point at each other's new border nodes.

    Where a road crosses between two of these tiles at a place without a border node, the
    two ends become a **new border node pair** (level 1 only: the long-distance levels keep
    the original crossings). Towards tiles outside the group only the original border nodes
    are used; other roads end at the tile edge.

    ``halves``: {tile: {"parent": tile, "sides": its ``osm_tile.HalfSides``, "takes_over":
    {level: block numbers} for the new tile}} for the two halves of a tile that is split
    (docs/TILES.md; ``disc`` is the working view in which the new tile is a copy of its
    parent, and the new tile comes first in ``tiles``). The halves are searched as one
    tile, and a new border node pair between them exists at every level whose network
    uses the road.

    ``workers``: processes for the work of each tile (its graph from OSM, its input, its
    level-2 links) and for the searches of levels 3 and 4 over the group; the tiles are
    then laid out one after the other in this process. ``clips``: {tile: file} from
    ``write_clips``, each tile's part of the extract (``osm`` may then be None); with
    ``workers`` or ``cache`` and no clips, they are made from ``osm``. ``cache``: a
    directory that keeps the clips, each tile's graph and input and the group's levels
    3 and 4, so a build that
    stopped, or one with a tile changed, does the rest again only. The result is the same
    byte for byte whatever ``workers``, ``clips`` and ``cache`` are.

    ``report[tile]`` is each tile's build report; ``report["extra_blocks"]`` goes to
    ``subset.builder(..., extra=…)`` with the result (see ``build``); ``report["sides"]``
    are the tiles' areas (``osm_tile.Sides``) and ``report[tile]["roads"]`` the roads as
    built, from which the map and the destination entry of the area are made (with a
    ``cache`` a ``KeptRoads``: read from the cache when iterated).

    ``max_links``: stop with ``TileTooLarge`` right after the roads are read from OSM
    when a tile has more links than this (the hours of the group's searches are not
    spent on a build that cannot fit). A tile that passes and still needs more blocks
    than it may have stops the build with ``TileTooLarge`` before the layout, together
    with every other such tile (``too_large``). Tiles OSM has no road for stop it with
    ``TilesWithoutRoads``: they are for the caller to leave out.

    ``before_levels`` (with a ``cache``): called once the tiles' inputs are made and their
    sizes checked, before the searches of levels 3 and 4, with {"names": {tile: the name of
    its input in the cache}, "inputs": {tile: ``InputRoads``}, "prints": {tile:
    ``roads_print`` of them}, "sides": {tile: its area, or None}, "graphs": {tile: the cache
    name its area is read from, ``_load(name)[0]``}}: all that the map and destination
    entry need of the tiles, hours before they are laid out. ``report["input_roads"]`` is
    then {"names", "inputs", "prints"} again and "same": the tiles whose
    layout left the roads as the input has them (``roads_print``)."""
    from . import higher_levels as hl
    from .costs import CostTables
    from .xac_relayout import overlay
    report = report if report is not None else {}
    halves = halves or {}
    options = {"include": include} if include else {}
    if simplify_m is not None:
        options["simplify_m"] = simplify_m
    from . import native
    told = native.refresh()             # before any job: a library left behind by an update
    if told and progress is not None:
        progress(told)
    from . import compiled
    told = compiled.told()
    if told and progress is not None:
        progress(told)
    scratch = None
    if clips is None and (workers > 1 or cache is not None):
        import tempfile
        if cache is None:
            scratch = tempfile.mkdtemp(prefix="ntg1-clips-")
        clips = write_clips(disc, tiles, osm, cache or scratch)
    include_key = sorted(include) if isinstance(include, (set, frozenset)) else getattr(include, "__qualname__", include)
    _JOB.clear()
    _JOB.update(disc=disc, osm=osm, clips=clips, cache=cache, options=options, include=include, simplify_m=simplify_m,
                include_key=include_key, halves=halves, tables=CostTables.decode(disc),
                whole={t: halves[t]["parent"] for t in halves},
                regions={t: (halves[t]["sides"].half if t in halves else None) for t in tiles})
    weight = {t: next(m.size for m in disc.members if m.name == t + "_1.xac") for t in tiles}.get
    # what a tile's job needs in memory grows with its part of the extracts (Dec 7: 3 to
    # 12.6 GB for the Netherlands' parts of 0.1 to 0.34 GB, pickled)
    from .osm_pbf import part_size
    size = {t: part_size(clips[t]) for t in tiles}.get if clips else weight
    try:
        # the old border nodes that two of the tiles share: each tile is told its own
        at = collections.defaultdict(set)
        places = dict(zip(tiles, _run(_places_job, tiles, workers)))
        for t in tiles:
            for xy in places[t].values():
                at[xy].add(t)
        _JOB["shared"] = {t: {key for key, xy in places[t].items() if len(at[xy]) > 1} for t in tiles}
        del at, places
        if cache is not None:
            _JOB["stamps"] = dict(zip(tiles, _run(_tile_stamp, tiles, workers)))
        # the old tile boundaries, before anything is rebuilt, and the roads from OSM
        sides, graphs = {}, {}
        mb = {t: size(t) / 1e6 for t in tiles}         # the progress estimate's scale
        P.plan_units(progress, "roads", mb, workers=workers, cached=None if cache is None else [
            t for t in tiles if os.path.exists(os.path.join(cache, _graph_name(t) + ".pkl"))])
        P.start(progress, "roads", len(tiles))
        for t, (sides[t], graphs[t]) in zip(tiles, _run(_graph_job, tiles, workers, weight, size=size, report=progress, done=lambda t, r: P.advance(
                progress, "roads", 1, "%s: %d nodes, %d links from OSM" % ((t,) + _graph_counts(r[1]))))):
            pass
        links = {t: (getattr(graphs[t], "counts", None) or (0, len(graphs[t].links)))[1] for t in tiles}
        bare = [t for t in tiles if not links[t] and t not in halves]
        if bare:
            raise TilesWithoutRoads(bare)
        if max_links is not None:
            over = [t for t in tiles if links[t] > max_links]
            from .subset import tile_table
            table = tile_table(disc)
            rows = {t: [table.rows[(table.codes.index(t[6:]), lv)][0] for lv in (1, 2, 3, 4)] for t in tiles}
            need = least_blocks(links, {t: (rows[t][0], sum(rows[t])) for t in tiles}, over, set(halves))
            if need > len(spare or ()):
                raise NoBlockNumbers(need, len(spare or ()))
            if over:
                raise TileTooLarge(over, "More links than a tile can hold (%d): %s" % (
                    max_links, ", ".join("%s %d" % (t, links[t]) for t in over)))
        for t in halves:
            sides[t] = halves[t]["sides"]
        # the old border nodes that two of the tiles share: one road for both (_agree),
        # and the tiles that had chosen another are built again with it
        agreed = _JOB["agreed"] = {}
        _JOB["sides"] = sides
        own, failed = {t: _border_view(graphs[t])[1:] for t in tiles}, {}
        for again in range(AGREE_ROUNDS + 1):
            decided, agreement = _agree(graphs, tiles, agreed, own, failed)
            redo = [t for t in tiles if agreed.get(t) != decided[t]
                    and not all(_on_its_piece(graphs[t], key, road) for key, road in decided[t].items())]
            if not redo or again == AGREE_ROUNDS:
                break
            for t in redo:
                agreed[t] = decided[t]
            P.grow(progress, "roads", len(redo))
            for t, (_, graphs[t]) in zip(redo, _run(_graph_job, redo, workers, weight, size=size, report=progress, done=lambda t, r: P.advance(
                    progress, "roads", 1, "%s: %d nodes, %d links with the border nodes' roads agreed"
                    % ((t,) + _graph_counts(r[1]))))):
                pass
        P.finish(progress, "roads")
        report["border_agreement"] = dict(agreement, tiles_built_again=len(agreed), nodes_off_their_road=sum(
            1 for t in tiles for key, road in decided[t].items() if not _on_its_road(graphs[t], key, road)))
        regions, whole = _JOB["regions"], _JOB["whole"]
        exact, loose = _pair_ends(graphs, tiles)
        pairs = exact + loose
        for v in pairs:
            for t, n in v:
                graphs[t].new_border.add(n)
        # the long-distance levels: level 2 per tile, levels 3 and 4 over all the tiles; the
        # halves of a split tile as the one tile they were, at every level
        tables = _JOB["tables"]
        _JOB.update(sides=sides, graphs=graphs)
        # each tile's input (kept in the cache when there is one: what the search over the
        # group needs of it is its _GroupTile), its level-2 links, its new border nodes' links
        inputs, group, level2, link_at, changed, ferries, prints = {}, {}, {}, {}, {}, {}, {}

        def input_done(t, result):
            l2 = result if cache is None else result[1]
            P.advance(progress, "input", 1, ("%s: input%s" % (t, "" if l2 is None else ", %d level-2 links" % len(l2)))
                      if len(tiles) > 1 else None)
        P.plan_units(progress, "input", mb, workers=workers, cached=None if cache is None else [
            t for t in tiles if os.path.exists(os.path.join(cache, _base_name(
                t, graphs[t].new_border, getattr(graphs[t], "moved", None)) + ".pkl"))])
        P.start(progress, "input", 2 * len(tiles))
        # the classes over all the tiles: every class network can be driven both ways. With a
        # cache they are kept, named by the tiles' own inputs and the new border pairs (what
        # ``group_classes`` is given): building Germany again from its cache read 443 inputs
        # for their views and searched 17 minutes at 7.6 GB, in each round of splits.
        bases = {t: _base_name(t, graphs[t].new_border, getattr(graphs[t], "moved", None)) for t in tiles} if cache is not None else {}
        kept = cache and os.path.join(cache, "classes-%s.pkl" % _stamp(CACHE_VERSION, sorted(bases.items()), pairs, "motorways at 0", "short joins", "slip roads by what they join"))
        if kept and os.path.exists(kept) and all(os.path.exists(os.path.join(cache, name + ".pkl")) for name in bases.values()):
            classes, report["classes_driven"] = _load(os.path.basename(kept)[:-4], cache)
            _JOB["classes"] = classes
            P.advance(progress, "input", len(tiles))
        else:
            views = {}
            for t, result in zip(tiles, _run(_base_job, tiles, workers, weight, size=size, report=progress,
                                             done=lambda t, r: P.advance(progress, "input", 1))):
                if cache is None:
                    inputs[t], views[t] = result
                else:
                    views[t] = result
            # a port at a border node: the ferry is one tile's, the way out of the port
            # another's, which has it raised to the ferry's class here (border_ports)
            # a way that leaves that tile again at another border node goes on in the next
            # (a quay's one-way roads through two tiles): a few rounds
            port_links, done = 0, {}
            for _ in range(PORT_ROUNDS):
                ports = {t: {n: cls for n, cls in starts.items() if done.get((t, n), 9) > cls}
                         for t, starts in border_ports(views, pairs).items()}
                ports = _JOB["ports"] = {t: starts for t, starts in ports.items() if starts}
                if not ports:
                    break
                gained = ([port_view(inputs[t], ports[t]) for t in sorted(ports)] if cache is None
                          else _run(_port_job, sorted(ports), workers, weight, size=size))
                for t, (pieces, raised, xy, passed, passed_new) in zip(sorted(ports), gained):
                    done.update(((t, n), cls) for n, cls in ports[t].items())
                    for lid, piece in pieces.items():
                        if lid not in views[t][0] or piece[3] < views[t][0][lid][3]:
                            views[t][0][lid] = piece
                    for lid, cls in raised.items():
                        views[t][2][lid] = min(cls, views[t][2].get(lid, cls))
                    views[t][4].update(xy)
                    if passed or passed_new:
                        was = views[t][3]
                        views[t] = views[t][:3] + ((was[0], tuple(sorted(set(was[1]) | set(passed))),
                                                    tuple(sorted(set(was[2] if len(was) > 2 else ()) | set(passed_new), key=repr))),) \
                            + views[t][4:]
                    port_links += len(raised)
            report["classes_driven"] = {}
            classes = _JOB["classes"] = group_classes(views, pairs, report["classes_driven"])
            report["classes_driven"]["port_links"] = port_links
            del views
            if kept:
                import pickle
                with open(kept + ".%d" % os.getpid(), "wb") as f:
                    pickle.dump((classes, report["classes_driven"]), f, protocol=pickle.HIGHEST_PROTOCOL)
                os.replace(kept + ".%d" % os.getpid(), kept)
        if progress and report["classes_driven"].get("both"):
            progress(report["classes_driven"]["both"])
        if progress:
            progress("classes over the group: %d of %d main-road links in %d tiles changed (%s)" % (
                report["classes_driven"]["links"], report["classes_driven"]["main_road_links"],
                report["classes_driven"]["tiles"], "; ".join(
                    "class %d: %d raised, %d sunk, %d parts left" % (k, v["raised"], v["sunk"], v["parts_left"])
                    for k, v in sorted(report["classes_driven"]["levels"].items()))))
            slips = report["classes_driven"].get("slip_roads")
            if slips:
                progress("slip roads by what they join: %d of %d slip road links lowered, %d of them still after the networks were made drivable" % (
                    slips["lowered"], slips.get("slip_roads", 0), slips["kept"]))
            for k, v in sorted(report["classes_driven"]["levels"].items()):
                for metres, (t, lid), out in v["left"][:10]:
                    progress("  class %d, left stranded: %.1f km at %s link %s%s" % (
                        k, metres / 1000.0, t, lid, ", leads outside" if out else ""))
        if cache is None:
            for t in tiles:
                apply_classes(inputs[t], classes.get(t, {}))
            _JOB["inputs"] = inputs
        for t, result in zip(tiles, _run(_input_job, tiles, workers, weight, size=size, report=progress, done=input_done)):
            if cache is None:
                level2[t], ferries[t] = result
                group[t], link_at[t], changed[t] = inputs[t].tile, _link_at(inputs[t]), _changed_at(inputs[t])
            else:
                group[t], level2[t], link_at[t], changed[t], ferries[t], prints[t] = result
        # a ferry that ends at a border node whose roads are the next tile's (a quay): that
        # tile has the landing's loop of road on the ferry's levels (``ferry_levels``)
        ends = {t: ferries[t][1] for t in tiles}
        ferries = {t: ferries[t][0] for t in tiles}
        quays = {}
        if any(ends.values()):
            at_place = collections.defaultdict(list)
            for t in tiles:
                nodes = group[t].nodes
                for n in group[t].border:
                    at_place[nodes[n]].append((t, n))
            del nodes
            quays = ferry_quays([v for v in at_place.values() if len(v) > 1 and any(n in ends[t] for t, n in v)], ends)
            del at_place
            _JOB["quays"] = {t: (quays[t], level2[t]) for t in quays}
            gained = ([(ferry_levels(inputs[t], quays[t])[0], None) for t in sorted(quays)] if cache is None
                      else _run(_quay_job, sorted(quays), workers, weight, size=size))
            for t, (levels, tile) in zip(sorted(quays), gained):
                ferries[t] = levels
                if level2[t] is not None:
                    level2[t] = set(level2[t]) | levels[2]
                    if tile is not None:
                        group[t] = tile
            _JOB.pop("quays")
            report["ferry_quays"] = sum(len(v) for v in quays.values())
        _JOB.pop("inputs", None)
        P.finish(progress, "input")
        new_border = {t: set(graphs[t].new_border) for t in tiles}
        moved = {t: dict(getattr(graphs[t], "moved", {})) for t in tiles}
        key_of = {(t, n): graphs[t].free_cuts[n] for v in pairs for t, n in v}
        graphs = None                   # (not del: inner functions name it, and Cython refuses that)
        _JOB.pop("graphs")
        # the new border node pairs: one place at levels 3 and 4 wherever both tiles are
        # searched together; at level 2 only between the halves of a split tile, the other
        # pairs' nodes are border nodes of their tiles there
        every = [tuple(map(tuple, v)) for v in pairs]
        joins = [v for v in every if whole.get(v[0][0]) is not None and whole.get(v[0][0]) == whole.get(v[1][0])]
        inner = set(joins)
        apart = [tn for v in every if v not in inner for tn in v]
        # ... and the old pairs between two tiles of the build whose road has changed
        # (``_changed_at``). An old pair's slots are the disc's, chosen for the road of
        # 2017: where today's road is another (a motorway opened since, a road the classes
        # have raised), the pair is one place at levels 3 and 4 like a new pair and gains
        # the levels its road is chosen for. The other old pairs stay as the disc has them:
        # one place at the levels they have a slot for, and no way through above. (With
        # every old pair one place the search leaves out a third of the disc's own level 3,
        # main roads between towns among it: docs/LONG-ROUTES.md.)
        places = collections.defaultdict(list)
        for t in tiles:
            nodes = group[t].nodes
            for n in group[t].border:
                if n not in new_border[t]:
                    places[nodes[n]].append((t, n))
        del nodes
        old_pairs = [tuple(v) for v in places.values() if len(v) == 2 and v[0][0] != v[1][0]
                     and any(n in changed[t] for t, n in v)]
        report["old_border_pairs_changed"] = len(old_pairs)
        key_of.update(((t, n), ("old", n)) for v in old_pairs for t, n in v)
        del places
        marks = []                                      # (tile, node, level), for the inputs as built
        tails = set()                                   # (tile, node, level): has the slot, needs a tail

        def mark(level, chosen_links):
            """Pairs whose road is in the level's network on both sides become border nodes
            of it (where they are not yet). An old node can have the disc's slot for a
            level without a node of its own there (163 Czech nodes at level 3: the slot
            leads from the tile's level 1 into the neighbour's level 3); now that its
            road is in the level on its side too, that node needs a tail (``tails``)."""
            for (ta, na), (tb, nb) in every + old_pairs:
                if all(any(i in chosen_links[t] for i in link_at[t].get(n, ())) for t, n in ((ta, na), (tb, nb))):
                    for t, n in ((ta, na), (tb, nb)):
                        if not _has_slot(group[t].border[n], level):
                            group[t].border[n][2 * level] |= 1      # a placeholder until both are laid out
                            marks.append((t, n, level))
                        elif not _placeholder(group[t].border[n], level):
                            tails.add((t, n, level))
        known = None

        def early_roads() -> dict:
            """What ``before_levels`` is given, and ``report["input_roads"]`` at the end."""
            names = {t: _input_name(t, new_border[t], moved[t]) for t in tiles}
            bases = {t: _base_name(t, new_border[t], moved[t]) for t in tiles}
            graph_names = {t: _graph_name(t) for t in tiles if sides[t] is None}
            return {"names": names, "inputs": {t: InputRoads(cache, bases[t], classes.get(t, {})) for t in tiles},
                    "prints": dict(prints), "sides": dict(sides), "graphs": graph_names}
        chosen, early = {t: ({0: frozenset(quays[t].items())} if t in quays else {}) for t in tiles}, None
        saved, hl.WORKERS = hl.WORKERS, max(workers, 1)     # the searches over the group
        saved_threads, hl.THREADS = hl.THREADS, hl.search_threads()     # the compiled ones: by the cores
        saved_hook = hl.PROGRESS
        if len(tiles) > 1:
            within = {}
            if whole:
                within = _split_level2(group, tables, tiles, whole, joins, progress, cache=cache, names=None if cache is None else {
                    t: _input_name(t, new_border[t], moved[t]) for t in whole}, also=apart)
            for t in tiles:
                if t not in within:
                    within[t] = level2[t]
                else:                           # a piece of a split tile: the ferries as in _input_job
                    within[t] = set(within[t]) | ferries[t][2]
            local = [t for t in without_level2(disc, tiles) if within[t]]
            for t in local:                     # its roads stay at level 1, no crossing is marked above
                within[t] = set()
            report["kept_without_level2"] = local
            if local and progress:
                progress("no level 2 on the disc, the new roads stay at level 1: %s" % ", ".join(local))
            for t in tiles:
                chosen[t][2] = within[t]
            mark(2, within)
            for t in tiles:                     # levels 3 and 4 are searched within level 2
                if isinstance(group[t], _GroupTile):        # without a cache: the tile's input itself
                    group[t].keep(within[t])

            # every tile's size before levels 3 and 4 are searched: a tile found too large
            # after them is split and the whole region searched again (France: 2 h 27 min a
            # round, three rounds). What the searches decide of a tile's size is how its
            # level-2 network falls into the blocks of three bands, and the words of the
            # links they take (counted at their most, ``costliest_words``), so a tile that
            # could come out too large is split now (``may_be_too_large``).
            # ``NTG1_SIZES=late`` leaves the sizes to the check after the searches, as before.
            if os.environ.get("NTG1_SIZES", "") != "late":
                def early_of(t):
                    h = halves.get(t)

                    def estimate():
                        if cache is None:
                            nt = inputs[t]
                        else:
                            nt = apply_classes(_load(_base_name(t, new_border[t], moved[t]), cache), classes.get(t, {}))
                            for tm, n, level in marks:
                                if tm == t:
                                    nt.tile.border[n][2 * level] |= 1
                        return build(disc, t, None, sides[t], include, {}, simplify_m, prepared=(nt, {2: within[t]}),
                                     half={"region": regions[t], "takes_over": h.get("takes_over")} if h else None,
                                     sizes_only="early")
                    if cache is None:
                        return estimate()
                    key = _stamp(CACHE_VERSION, LAYOUT_VERSION, include_key, simplify_m, t, _input_name(t, new_border[t], moved[t]),
                                 sorted(map(repr, within[t])), sorted(repr(m) for m in marks if m[0] == t), bool(h))
                    return _cached("%s-%s-early" % (t, key), estimate, cache)
                if progress:
                    progress("checking the size of %d tiles before levels 3 and 4" % len(tiles))
                early = dict(zip(tiles, _run(early_of, tiles, workers)))
                over = may_be_too_large(tiles, early)
                if over:
                    raise TileTooLarge([t for t, _ in over], "Too much data for the blocks a tile may have, whatever "
                                       "levels 3 and 4 take: %s" % "; ".join("%s about %d bytes, up to %d blocks" % (t, b, k)
                                                                             for t, (b, k) in over))

            if cache is not None:
                known = early_roads()
                if before_levels is not None:
                    before_levels(dict(known))
            # the disc chooses levels 3 and 4 per region (L3 GRUPPEN in ED722.xah are the 16
            # regions): tiles of different regions are searched apart, so a crossing between
            # two regions stays an outer border node of both (a split half: its parent's)
            parts = _level_groups(disc, tiles, whole)

            def higher(within=within):
                ports = _group_ports(disc, group, tiles, whole, within)
                if ports and progress:
                    progress("crossings without a road (ferries), joined at their ports: %d" % len(ports))
                places = {level: old_junctions(disc, tiles, whole, level) for level in (3, 4)}
                if progress:
                    progress("the old disc's junctions in the group: %d at level 3, %d at level 4"
                             % (len(places[3]), len(places[4])))
                levels = {}
                for level in (3, 4):
                    key = "level%d" % level
                    P.start(progress, key, None)
                    hl.PROGRESS = _search_hook(progress, key)
                    hl.JOINED[:] = [0, 0]
                    try:
                        chosen_level = {}
                        for part in parts:
                            chosen_level.update(group_selection({t: group[t] for t in part}, tables, level,
                                                                {t: within[t] for t in part}, every + old_pairs,
                                                                ports=ports, places=places.get(level, ())))
                        # the old disc's ferries stay on its levels, with their landings' loops
                        within = {t: set(chosen_level[t]) | (ferries[t][level] & within[t]) for t in tiles}
                        for t in tiles:
                            if isinstance(group[t], _GroupTile):
                                group[t].keep(within[t])
                    finally:
                        hl.PROGRESS = saved_hook
                    levels[level] = within
                    mark(level, within)
                    P.finish(progress, key, "level %d over the group: %s links%s"
                             % (level, {t[6:]: len(v) for t, v in within.items()},
                                "; %d searches with runs joined, %d of them searched as before (two routes of one cost)"
                                % tuple(hl.JOINED) if hl.JOINED[0] else ""))
                return levels
            stamp = [[(t, _JOB.get("stamps", {}).get(t)) for t in tiles], sorted(map(sorted, pairs)),
                     include_key, sorted((t, sorted(a.items())) for t, a in agreed.items())]
            if classes:
                stamp.append(["classes"] + sorted((t, sorted(c.items(), key=repr)) for t, c in classes.items()))
            stamp.append("new pairs and old pairs whose road changed are one place at levels 3 and 4")
            stamp.append("crossings without a road count at their ports at levels 3 and 4")
            stamp.append("the old junctions of levels 3 and 4 are search ends at their level")
            stamp.append("a border place is one place at a level when one side has its slot")
            stamp.append("the old disc's ferries on its levels, a loop of road at each landing")
            if len(parts) > 1:
                stamp.append(["by region"] + parts)     # one region: the key of the builds before
            if local:
                stamp.append(["without level 2"] + local)
            if cache is not None:
                kept = os.path.exists(os.path.join(cache, "group-%s.pkl" % _stamp(*stamp)))
                for key in ("level3", "level4"):
                    P.plan_units(progress, key, mb, cached=tiles if kept else ())
            levels = higher() if cache is None else _cached("group-%s" % _stamp(*stamp), higher)
            for level in (3, 4):
                for t in tiles:
                    chosen[t][level] = levels[level][t]
                mark(level, levels[level])
                P.finish(progress, "level%d" % level)          # from the cache: done
        else:
            for key in ("level2", "level3", "level4"):          # one tile: no search over a group
                P.finish(progress, key)
        group = None                    # (as graphs above)
        stamps = _JOB.get("stamps")
    finally:
        if "saved" in locals():
            hl.WORKERS = saved
            hl.PROGRESS = saved_hook
        if "saved_threads" in locals():
            hl.THREADS = saved_threads
        osm_of = dict(clips) if clips else None
        _JOB.clear()

    def input_name(t, base=False):
        _JOB.update(stamps=stamps, agreed=agreed, classes=classes)
        name = (_base_name if base else _input_name)(t, new_border[t], moved[t])
        _JOB.clear()
        return name

    def input_of(t, keep=False):
        """The tile's input as the search left it (``keep``: also for a later call)."""
        if cache is None:
            nt = inputs[t] if keep else inputs.pop(t)
        else:
            nt = apply_classes(_load(input_name(t, base=True), cache), classes.get(t, {}))
            for tm, n, level in marks:
                if tm == t:
                    nt.tile.border[n][2 * level] |= 1
        nt.tails = {(n, level) for tm, n, level in tails if tm == t}
        return nt

    def marks_of(t):                    # for the names of what is kept in the cache
        return sorted({repr(m) for m in marks if m[0] == t}) + sorted(repr(m) for m in tails if m[0] == t)
    out, extra, spare = {}, {}, list(spare or ())

    # every tile's size before any is laid out: all the tiles too large for their blocks
    # stop the build at once (one round of splits, not one layout of the group per tile)
    def sizes_of(t):
        h = halves.get(t)

        def estimate():
            return build(disc, t, None, sides[t], include, {}, simplify_m, prepared=(input_of(t, keep=True), chosen[t]),
                         half={"region": regions[t], "takes_over": h.get("takes_over")} if h else None,
                         sizes_only=True)
        if cache is None:
            return estimate()
        key = _stamp(CACHE_VERSION, LAYOUT_VERSION, include_key, simplify_m, t, input_name(t),
                     sorted((lv, sorted(map(repr, v))) for lv, v in chosen[t].items()),
                     marks_of(t), bool(h))
        return _cached("%s-%s-sizes-units" % (t, key), estimate, cache)     # with the units' bytes
    if progress:
        progress("checking the size of %d tiles before the layout" % len(tiles))
    sizes = dict(zip(tiles, _run(sizes_of, tiles, workers)))
    if early is not None:               # what the check before the searches counted on
        off, under = beyond_the_early_count(tiles, early, sizes)
        report["sizes_before_levels"] = {"tiles": len(tiles), "network_under": under, "other_after": off}
        if progress and os.environ.get("NTG1_SIZES", "") == "both":
            progress("the networks' bytes after levels 3 and 4: %.2f to %.2f %% under the most the check before them counted"
                     % (under[0] / 10, under[1] / 10))
        if off and progress:
            progress("bytes after levels 3 and 4 that the check before them did not count: %s" % ", ".join(
                "%s %s, then %s" % (t, list(early[t][1:4]), sizes[t][1]) for t in off[:12]))
        demand(not off or os.environ.get("NTG1_SIZES", "") != "both",
               "A tile's bytes after levels 3 and 4 are not within those the check before them counted")
    over = too_large(tiles, sizes, len(spare), set(halves))
    if over:
        # tiles that would fit if the disc had more numbers: no split helps them
        dense = {t for t, _ in too_large(tiles, sizes, len(tiles) * xac_tile.MAX_TILE_BLOCKS, set(halves))}
        if any(t not in dense for t, _ in over):
            raise NoBlockNumbers(blocks_wanted([t for t in tiles if t not in dense], sizes, set(halves)), len(spare))
        raise TileTooLarge([t for t, _ in over], "Too much data for the blocks a tile may have: %s" % "; ".join(
            "%s about %d bytes for %d blocks" % (t, b, k) for t, (b, k) in over))
    # with a cache, each tile's layout is kept too, named by all that came before it
    chain, chains = cache and _stamp(CACHE_VERSION, LAYOUT_VERSION, include_key, simplify_m, sorted(spare), disc.path), {}
    if cache is not None:
        for t in tiles:
            chain = chains[t] = _stamp(chain, t, input_name(t), sorted((lv, sorted(map(repr, v))) for lv, v in chosen[t].items()),
                                       marks_of(t), bool(halves.get(t)))
    # The tiles are laid out at the same time, each from the disc as it was, and put
    # together in their order afterwards (``_merge_layouts``); one after another, each on
    # the disc the tiles before it left (the loop below: the reference, and what
    # ``NTG1_LAYOUTS=serial`` asks for), a country took a minute a tile on one core.
    # ``NTG1_LAYOUTS=both`` does both and stops the build unless they give the same.
    mode = os.environ.get("NTG1_LAYOUTS", "")
    together = workers > 1 and len(tiles) > 1 and mode != "serial"
    both = None
    group_key = cache and _stamp(CACHE_VERSION, LAYOUT_VERSION, include_key, simplify_m, disc.path, tiles, sorted(
        (t, h.get("parent"), h["sides"].stamp() if h.get("sides") is not None else None, sorted((h.get("takes_over") or {}).items()))
        for t, h in halves.items()))

    def own_name(t, numbers):
        return "%s-%s-own" % (t, _stamp(group_key, t, input_name(t), sorted((lv, sorted(map(repr, v))) for lv, v in chosen[t].items()),
                                        marks_of(t), numbers))

    def numbers_in(rep):
        return [i for ids in rep["extra_blocks"].values() for i in ids]

    def lay_out_own(job):
        """A worker's job: the tile from the disc as it was, with these spare block numbers
        to take from. (Its own members, state, report); with a cache they are kept there
        and the job gives the list of the numbers it took. Why not, as text, when the
        tile has too much data."""
        t, numbers = job
        h = halves.get(t)

        def make():
            from .latin import style_for
            rep = dict(report.get(t, {}))
            with style_for(h["parent"] if h and h.get("parent") else t[6:]):    # Cyrillic as the country writes it
                tile_osm = osm
                if osm_of:
                    from .osm_pbf import load_part
                    tile_osm = load_part(osm_of[t])
                own, state = build(disc, t, tile_osm, sides[t], include, rep, simplify_m, numbers,
                                   prepared=(input_of(t, keep=True), chosen[t]),
                                   half={"region": regions[t], "takes_over": h.get("takes_over")} if h else None,
                                   own_only=True)
            return own, state, rep
        try:
            if cache is None:
                return make()
            name = own_name(t, numbers)
            roads = KeptRoads(os.path.join(cache, name + "-roads.pkl"))

            def kept():
                own, state, rep = make()
                return own, state, dict(rep, roads_print=roads_print(rep["roads"]), roads=roads.keep(rep["roads"]))
            return numbers_in(_cached(name, kept, cache)[2])
        except xac_tile.TooMuchData as e:
            return str(e)

    def lay_out_together():
        """({member: new bytes}, {(tile number, level): extra block numbers}) of the
        tiles, laid out in the workers. A tile that takes spare block numbers takes the
        first of those the tiles before it left, and how many a tile takes is known only
        when it is laid out: so every tile is given all of them, and the numbers it took
        are exchanged for those it has in its turn (``numbers_in_turn``, ``with_numbers``;
        nine of ten Polish tiles take some, a quarter of Germany's)."""
        laid, took, why = {}, {}, {}

        def have(t):                    # in the cache already
            name = own_name(t, spare)
            if not os.path.exists(os.path.join(cache, name + "-roads.pkl")) and os.path.exists(os.path.join(cache, name + ".pkl")):
                os.remove(os.path.join(cache, name + ".pkl"))       # the roads' file went without it
            return os.path.exists(os.path.join(cache, name + ".pkl"))

        def load(t, numbers):           # from the cache: the roads stay in their file until they are read
            name = own_name(t, spare)
            own, state, rep = _cached(name, None, cache)
            roads = KeptRoads(os.path.join(cache, name + "-roads.pkl"), rep["roads"])
            roads.touch()
            mine = report.setdefault(t, {})
            mine.update(rep, roads=roads)
            return with_numbers((own, state, mine), numbers)
        P.plan_units(progress, "layout", {t: size(t) / 1e6 for t in tiles}, workers=workers,
                     cached=None if cache is None else [t for t in tiles if have(t)])
        P.start(progress, "layout", len(tiles))

        def lay_out(some):
            jobs = [(t, spare) for t in some if cache is None or not have(t)]
            results = dict(zip((t for t, _ in jobs), _run(
                lay_out_own, jobs, workers, lambda job: weight(job[0]), size=lambda job: size(job[0]), report=progress,
                done=lambda job, result: P.advance(progress, "layout", 1, "%s laid out" % job[0]))))
            for t in some:
                if t not in results:
                    P.advance(progress, "layout", 1, "%s laid out (from the cache)" % t)
                    results[t] = numbers_in(_cached(own_name(t, spare), None, cache)[2])
            return results

        def took_of(r):
            return None if isinstance(r, str) else r if isinstance(r, list) else numbers_in(r[2])
        # the tiles that can still have too much data first: one that has stops the build
        # before the others are laid out (``layouts_that_decide``)
        results, stops = layouts_that_decide(tiles, spare, at_risk_of_blocks(tiles, sizes, len(spare), set(halves)),
                                             lay_out, took_of)
        if stops is not None:
            raise TileTooLarge([stops], "%s: %s" % (stops, results[stops]))
        for t in tiles:
            r = results[t]
            if isinstance(r, str):      # too much data
                took[t], why[t] = None, r
            elif isinstance(r, list):
                took[t] = r
            else:
                laid[t], took[t] = r, numbers_in(r[2])
        theirs, stops = numbers_in_turn(tiles, spare, took)
        if stops is not None:
            if took[stops] is not None:         # it fits, but the tiles before it took the numbers
                raise NoBlockNumbers(sum(len(took[t]) for t in tiles if took[t]), len(spare))
            raise TileTooLarge([stops], "%s: %s" % (stops, why[stops]))
        if progress:
            progress("putting the layouts of %d tiles together (%d with extra blocks, %d blocks)" % (
                len(tiles), sum(1 for t in tiles if took[t]), sum(len(took[t]) for t in tiles)))
        for t in tiles:
            numbers = dict(zip(took[t], theirs[t]))
            if cache is None:
                inputs.pop(t, None)
                own, state, rep = laid[t]
                mine = report.setdefault(t, {})
                mine.update(rep)
                laid[t] = with_numbers((own, state, mine), numbers)
            else:
                laid[t] = lambda t=t, numbers=numbers: load(t, numbers)
        merged = _merge_layouts(disc, tiles, laid)
        return merged, {k: v for t in tiles for k, v in report[t]["extra_blocks"].items()}

    if together:
        before = {t: dict(report.get(t, {})) for t in tiles} if mode == "both" else None
        out, extra = lay_out_together()
        if mode == "both":
            both = out, extra, {t: {k: v for k, v in report[t].items() if k != "roads"} for t in tiles}, {
                t: report[t]["roads"] for t in tiles}
            out, extra = {}, {}
            for t in tiles:             # the reports as they were, for the second way
                report[t].clear()
                report[t].update(before[t])
            if progress:
                progress("the same layouts one after another, to compare")
    else:
        P.plan_units(progress, "layout", {t: size(t) / 1e6 for t in tiles}, cached=None if cache is None else [
            t for t in tiles if os.path.exists(os.path.join(cache, "%s-%s-layout.pkl" % (t, chains[t])))])
        P.start(progress, "layout", len(tiles))
    for t in () if together and both is None else tiles:
        rep = report.setdefault(t, {})
        h = halves.get(t)

        def lay_out(t=t, rep=rep, h=h):
            from .latin import style_for
            with style_for(h["parent"] if h and h.get("parent") else t[6:]):    # Cyrillic as the country writes it
                return _lay_out(t, rep, h)

        def _lay_out(t, rep, h):
            tile_osm = osm
            if osm_of:
                from .osm_pbf import load_part
                tile_osm = load_part(osm_of[t])
            new = build(overlay(disc, out) if out else disc, t, tile_osm, sides[t], include, rep, simplify_m, spare,
                        prepared=(input_of(t), chosen[t]),
                        half={"region": regions[t], "takes_over": h.get("takes_over")} if h else None)
            return new, rep
        try:
            if cache is None:
                new = lay_out()[0]
            else:
                name = "%s-%s-layout" % (t, chains[t])
                roads = KeptRoads(os.path.join(cache, name + "-roads.pkl"))

                def kept_apart(roads=roads):
                    new, rep = lay_out()
                    rep = dict(rep, roads_print=roads_print(rep["roads"]), roads=roads.keep(rep["roads"]))
                    return new, rep
                if not os.path.exists(roads.path) and os.path.exists(os.path.join(cache, name + ".pkl")):
                    os.remove(os.path.join(cache, name + ".pkl"))       # the roads' file went without it
                if not os.path.exists(os.path.join(cache, name + ".pkl")):
                    # in a process of its own: what the layout of a tile takes (its part of
                    # the extract, GBs for a dense tile) goes back, and this process stays
                    # as small as its results (Benelux grew by 7 GB over 123 layouts)
                    from .memory import apart
                    apart(lambda: _cached(name, kept_apart, cache) and None)
                new, kept = _cached(name, kept_apart, cache)
                roads.count = kept["roads"]
                roads.touch()
                rep.update(kept, roads=roads)       # the roads stay in their file until they are read
        except xac_tile.TooMuchData as e:
            raise TileTooLarge([t], "%s: %s" % (t, e)) from e
        out.update(new)
        extra.update(rep["extra_blocks"])
        used = {i for ids in rep["extra_blocks"].values() for i in ids}
        spare = [i for i in spare if i not in used]
        P.advance(progress, "layout", 1, "%s: %d blocks" % (t, len(rep["blocks"])))
    P.finish(progress, "layout")
    if both is not None:
        differ = sorted(n for n in set(out) | set(both[0]) if out.get(n) != both[0].get(n))
        reports = sorted((t, k) for t in tiles for k in set(report[t]) | set(both[2][t])
                         if k != "roads" and report[t].get(k) != both[2][t].get(k))
        reports += [(t, "roads") for t in tiles if list(report[t]["roads"]) != list(both[3][t])]
        if progress:
            progress("layouts at the same time and one after another: %d members, %d of them differ%s; %d report entries differ%s" % (
                len(set(out) | set(both[0])), len(differ), ": " + ", ".join(differ[:12]) if differ else "",
                len(reports), ": " + ", ".join("%s %s" % r for r in reports[:12]) if reports else ""))
        demand(not differ and not reports and extra == both[1], "The layouts at the same time are not the layouts one after another")
        both = None
    # the new border nodes name each other, each at every level the other exists at (pair_slots)
    changes = collections.defaultdict(dict)         # (tile, level) -> {(block ordinal, word): slots}
    gained = {(t, n) for t, n, _ in marks}
    gained = [v for v in old_pairs if v[0] in gained or v[1] in gained]     # old pairs with a new level
    report["old_border_pairs_gained"] = dict(collections.Counter(
        level for t, n, level in set(marks) if key_of.get((t, n), (None,))[0] == "old"))
    for (ta, na), (tb, nb) in pairs + gained:
        a, b = report[ta]["new_border"][key_of[(ta, na)]], report[tb]["new_border"][key_of[(tb, nb)]]
        for t, mine, theirs, other in ((ta, a, b, tb), (tb, b, a, ta)):
            slots = pair_slots(theirs, report[other]["level_ids"])
            for lv in mine:
                changes[(t, lv)][mine[lv]] = slots
    for (t, lv), ch in changes.items():
        if lv <= 2:
            name = "%s_%d.xac" % (t, lv)
            out[name] = set_border_slots(out[name], ch)
            continue
        for name in report[t]["unit_containers"][lv]:
            raw = out[name]
            _, off, size = unit_entry(raw, report[t]["tile_number"], True)
            new = _slots_in_block(raw[off + 20:off + size], {w: v for (_, w), v in ch.items()})
            out[name] = raw[:off + 20] + new + raw[off + size:]
    # no slot may lead to a node without links at its level (old crossings whose road the
    # new network of a level does not take)
    report["dead_slots"] = clear_dead_slots(disc, out, tiles)
    report["extra_blocks"], report["new_border_pairs"] = extra, len(pairs)
    report["new_border_pairs_apart"] = len(loose)
    if cache is not None:               # the tiles' areas wait in the cache until now
        _JOB.update(cache=cache, stamps=stamps, agreed=agreed)
        for t in tiles:
            if sides[t] is None:
                sides[t] = _load(_graph_name(t))[0]
        _JOB.clear()
    report["sides"] = sides
    if known is not None:               # for the map and destination entry made from the inputs
        report["input_roads"] = {"names": known["names"], "inputs": known["inputs"], "prints": known["prints"],
                                 "same": sorted(t for t in tiles if report[t].get("roads_print") == prints.get(t, b""))}
    report["new_border_levels"] = dict(collections.Counter(max(lv for lv in (1, 2, 3, 4)
                                                               if all(lv in report[t]["new_border"][key_of[(t, n)]] for t, n in v))
                                                           for v in pairs))
    return out


def _read_back_at(payloads: list, dictionary: list, offsets: list):
    from .attributes import AttributeDecoder
    from .geometry import DecodedMap, GeometryDecoder, MapRecord
    out = DecodedMap()
    for off, p in zip(offsets, payloads):
        part = GeometryDecoder.block(p, section_offset=off)
        base = len(out.points)
        out.points.extend(part.points)
        for r in part.records:
            out.records.append(MapRecord(r.nodeIndex, r.sectionOffset, r.recordOffset, r.coordinateWords,
                                         r.words, (r.pointIndex + base) if r.pointIndex is not None else None))
        out.boundaryNodes.extend(part.boundaryNodes)
        out.declaredNodes += part.declaredNodes
        out.declaredLinks += part.declaredLinks
    GeometryDecoder.topology(out, offsets)
    AttributeDecoder.attach(out, dictionary, detailed_block_offsets=offsets)
    return out


XACDB_MAXIMA = ((120, 140), (132, 144), (140, 152))     # XACDB HEADER (framed) <- tile header: the
                                                        # most ZF names, street names and POIs of a tile


def _patch_xah(disc, xah, header1: bytes, new1: bytes, layout1: list, new2: bytes, layout2: list, refs: bytes) -> bytes:
    data = bytearray(disc.read(xah.offset, xah.size))
    secs = {s.name: s for s in disc.inspect(xah).sections}
    top = secs["XACDB HEADER"].offset
    for at, field in XACDB_MAXIMA:                      # the disc-wide maxima cover the new tile
        value = unpack_from(">I", new1, field)[0]
        if value > unpack_from(">I", data, top + at)[0]:
            pack_into(">I", data, top + at, value)
    tile_number = unpack_from(">H", header1, 76)[0]
    where = {n: (o, s) for n, o, s in layout1}
    h1 = new1[:196]
    row = secs["XAC-STRUKTUR"].offset + 24 + 84 * tile_number
    pack_into(">4I", data, row + 4, *unpack_from(">4I", h1, 124))
    for off, name in {20: "ZE-NAMEN", 28: "ZE-NAMEN-MMI", 36: "HAUSNUMMERN", 44: "LOCAL POIS", 60: "RASTERINFOS"}.items():
        pack_into(">2I", data, row + off, *where.get(name, (0, 0)))
    pack_into(">2I", data, row + 68, *unpack_from(">2I", h1, 164))
    for level, (new, layout) in ((1, (new1, layout1)), (2, (new2, layout2))):
        s = secs["XAC-STRUKTUR L%d" % level]
        r = s.offset + 24 + 44 * tile_number
        h = new[:196]
        demand(unpack_from(">H", data, r + 18)[0] == unpack_from(">I", h, 108)[0], "Layer row of another tile")
        pack_into(">4i", data, r, *unpack_from(">4i", h, 84))
        pack_into(">H", data, r + 16, unpack_from(">I", h, 112)[0])       # block count
        pack_into(">2I", data, r + 20, *unpack_from(">2I", h, 116))
        if level == 2 and unpack_from(">I", h, 112)[0]:      # (a level 2 without blocks: _empty_xah_rows)
            w = {n: (o, sz) for n, o, sz in layout}
            pack_into(">2I", data, r + 36, *w["LAYER 1 VERWEISE"])
    return bytes(data)


def _patch_xah_units(disc, xah, data: bytes, tile_number: int, units: dict) -> bytes:
    """The level-3/4 rows: bounding box and the sizes of the vector block and references
    (the offsets describe the unit as if it were a member: header, names, blocks,
    references)."""
    data = bytearray(data)
    secs = {s.name: s for s in disc.inspect(xah).sections}
    for level, unit in units.items():
        r = secs["XAC-STRUKTUR L%d" % level].offset + 24 + 44 * tile_number
        demand(unpack_from(">H", data, r + 18)[0] == unit["id"], "Layer row of another tile")
        voff, vsize, zoff, zsize, roff, rsize = unpack_from(">6I", data, r + 20)
        demand(vsize == len(unit["block"]) and roff == voff + vsize, "Unexpected level-%d row" % level)
        pack_into(">4i", data, r, *unit["box"])
        pack_into(">6I", data, r + 20, voff, len(unit["new"]), zoff, zsize, voff + len(unit["new"]), len(unit["refs"]))
    return bytes(data)


def check_levels(view, tile: str) -> dict:
    """Read a tile's levels 2-4 back (``view``: a disc or ``xac_relayout.overlay``): every
    path expands over detailed links from one end of its link to the other, all its links
    lie in the first block bands, and its block lists stay inside the bands they may name.
    The attribute word of a link follows from those of its path (``higher_levels.level_link``),
    and every detailed link names the highest level it is on.
    Returns {level: {"paths", "links", "blocks 01", "blocks 10"}} and the band ends."""
    from .attributes import AttributeDictionary
    from .geometry import GeometryDecoder
    from . import higher_levels as hl
    from .local_records import Graph
    from .subset import tile_table
    members = {m.name: m for m in view.members}
    m1, m2 = members[tile + "_1.xac"], members[tile + "_2.xac"]
    dictionary = AttributeDictionary.decode(view).words
    g1 = GeometryDecoder.decode(view, m1)
    secs1 = _sections_of(view, m1)
    vec = [len(d) for n, d in secs1 if n == "VEKTORBLOCK"]
    cuts, subs = _ordinals(secs1[0][1], vec)
    vo = [s.offset for s in view.inspect(m1).sections if s.name == "VEKTORBLOCK"]
    index = hl.DetailedIndex(g1, vo)
    block_of = lambda ro: max(b for b, off in enumerate(vo) if off <= ro)
    number = unpack_from(">H", secs1[0][1], 76)[0]
    table = tile_table(view, strict=False)
    xah = members["ED722.xah"]
    xs = {s.name: s for s in view.inspect(xah).sections}
    row = view.read(xah.offset + xs["XAC-STRUKTUR"].offset + 24 + 84 * number, 84)
    demand(unpack_from(">4I", row, 4) == unpack_from(">4I", secs1[0][1], 124)
           and unpack_from(">2I", row, 68) == unpack_from(">2I", secs1[0][1], 164), "XAH row and tile header disagree on the bands")
    units = {}
    s2 = _sections_of(view, m2)
    units[2] = ([d[20:] for n, d in s2 if n == "VEKTORBLOCK"], next(d for n, d in s2 if n == "LAYER 1 VERWEISE"))
    for level in (3, 4):
        if table.rows[(number, level)][0]:
            parts = []
            for ext, b in ((".b", True), (".v", False)):
                m = members["ED722_%d_%d%s" % (table.region[number], level, ext)]
                raw = view.read(m.offset, m.size)
                _, off, size = unit_entry(raw, number, b)
                parts.append(raw[off:off + size])
            units[level] = ([parts[0][20:]], parts[1])
            if level == 4:
                m = members["ED722_4.b"]
                raw = view.read(m.offset, m.size)
                _, off, size = unit_entry(raw, number, True)
                demand(raw[off:off + size] == parts[0], "ED722_4.b holds another level-4 block")
    out, top = {"cutoffs": (cuts, subs)}, {}
    graph = Graph.from_decoded(g1)
    for level, (payloads, refs) in sorted(units.items()):
        starts = [0]                    # the blocks one after the other, each with its frame
        for p in payloads[:-1]:
            starts.append(starts[-1] + 20 + len(p))
        back = _read_back_at(payloads, dictionary, starts)
        edges = {e.recordOffset: e for e in back.edges}
        stats = collections.Counter()
        paths = hl.read_references(refs)
        demand(len(paths) == len(edges), "Level %d: %d paths for %d links" % (level, len(paths), len(edges)))
        for p in paths:
            e = edges[starts[p.block] + p.descriptor]
            run = index.expand_path(p)
            first, last = index.edges[run[0][0]], index.edges[run[-1][0]]
            a = g1.points[first.from_ if run[0][1] else first.to]
            b = g1.points[last.to if run[-1][1] else last.from_]
            ha, hb = back.points[e.from_], back.points[e.to]
            demand((a.x, a.y, b.x, b.y) == (ha.x, ha.y, hb.x, hb.y), "Level %d path does not join its link's nodes" % level)
            for ro, _ in run:
                demand(block_of(ro) < cuts[1], "Level %d link outside the first bands" % level)
                top[ro] = level
            word, pair = hl.level_link([graph.links[ro].word for ro, _ in run], [graph.links[ro].pair for ro, _ in run],
                                       DIRECTION_BITS[hl.run_travel(graph, [(ro, 1 - o) for ro, o in run])], 0)
            ad = e.attributeDecoding
            stats["words not as the path's"] += (word, pair) != (ad["expandedDictionaryWord"] & ~0x800080E0,
                                                                 tuple(w & 0x7FFF for w in ad["pairWords"] or ()))
            for kind, blk in p.block_lists:
                demand(blk < (cuts[1] if kind == 1 else cuts[3]), "Block list names a block outside its band")
                stats["blocks %02d" % (1 if kind == 1 else 10)] += 1
            stats["paths"] += 1
            stats["links"] += len(run)
        out[level] = dict(stats)
    out["links with another highest level"] = sum(1 for i, l in graph.links.items() if l.word >> 24 & 3 != top.get(i, 1) & 3)
    return out


def check_names(view, tile: str) -> dict:
    """Read a detailed tile's street names back: {"names", "with_links", "stale"}, where
    "stale" counts the names whose trailer is not exactly the blocks of their links
    (``name_order.stale_trailers``; 0 on every tile of the original disc)."""
    from . import name_order
    m1 = next(m for m in view.members if m.name == tile + "_1.xac")
    ze = dict(_sections_of(view, m1)).get("ZE-NAMEN")
    if ze is None:                      # a tile without street names (CS0U)
        return {"names": 0, "with_links": 0, "stale": 0}
    payload = ze[20:]
    return {"names": len(name_order.read_names(payload)),
            "with_links": len(name_order.association_blocks(payload)),
            "stale": len(name_order.stale_trailers(payload))}


def check_borders(view, tile: str) -> dict:
    """How a detailed tile's border nodes sit in its road network, read back from the disc
    or an overlay: {"border": all, "isolated": without a link, "isolated_higher": of those,
    the nodes that also exist at level 2 (long-distance routes enter and leave there),
    "reachable": border nodes in the largest connected part of the tile}."""
    from .geometry import GeometryDecoder
    m1 = next(m for m in view.members if m.name == tile + "_1.xac")
    g = GeometryDecoder.decode(view, m1)
    index = {p.recordOffset: i for i, p in enumerate(g.points)}
    near = collections.defaultdict(list)
    for e in g.edges:
        near[e.from_].append(e.to)
        near[e.to].append(e.from_)
    tails = {r.recordOffset: _old_tail(r) for r in g.records if r.pointIndex is not None}
    border = [index[b.recordOffset] for b in g.boundaryNodes]
    seen, largest = set(), set()
    for start in range(len(g.points)):
        if start in seen or start not in near:
            continue
        part, stack = {start}, [start]
        while stack:
            for n in near[stack.pop()]:
                if n not in part:
                    part.add(n)
                    stack.append(n)
        seen |= part
        if len(part) > len(largest):
            largest = part
    isolated = [i for i in border if i not in near]
    higher = [i for i in isolated if (lambda t: t[3] or t[4] & 0x7FFF)(tails[g.points[i].recordOffset])]
    return {"border": len(border), "isolated": len(isolated), "isolated_higher": len(higher),
            "reachable": sum(1 for i in border if i in largest)}


SIDE_SAMPLE = 40                        # native units between the points taken along an old link
SIDE_PAD = 3000             # native units: how near another tile's box has to come to count as a neighbour, beyond the
                            # clip margin (``side_pad``)


def side_pad(margin: float = CLIP_MARGIN) -> tuple:
    """(x, y) in native units: how near another tile's box has to come to count as a
    neighbour. A tile is built from the OSM roads within ``margin`` degrees of its old
    ones (``tile_box``), so every tile whose roads can lie in that part has to be asked,
    and ``SIDE_PAD`` more. With ``SIDE_PAD`` alone two tiles 3 to 11 km apart each took
    the other's roads for its own: Greece's GR1U (north Evia) and GR1Z (Skopelos) are
    4.9 km apart, and the builds held 285 km of north Evia's roads a second time in
    GR1Z and 142 km of Skopelos' in GR1U, each copy joined to nothing (Dec 29)."""
    from .model import native
    x0, y0 = native(0.0, 0.0)
    x1, y1 = native(margin, margin)
    return abs(x1 - x0) + SIDE_PAD, abs(y1 - y0) + SIDE_PAD


def side_neighbours(disc, tile: str) -> list:
    """The members of the detailed tiles whose boxes (member header) come within
    ``side_pad`` of the tile's own (``tile_sides`` reads their roads)."""
    from struct import unpack_from
    m1 = next(m for m in disc.members if m.name == tile + "_1.xac")
    box = unpack_from(">4i", disc.read(m1.offset, 100), 84)
    px, py = side_pad()
    out = []
    for m in disc.members:
        if m is m1 or not m.name.endswith("_1.xac"):
            continue
        b = unpack_from(">4i", disc.read(m.offset, 100), 84)
        if b[0] > box[2] + px or b[2] < box[0] - px or b[1] > box[3] + py or b[3] < box[1] - py:
            continue
        out.append(m)
    return out


def sides_stamp(disc, tile: str) -> str:
    """What ``tile_sides`` depends on: the bytes of the tile and of its
    ``side_neighbours``, and the sampling. For keys of the build cache."""
    import hashlib
    h = hashlib.sha1()
    m1 = next(m for m in disc.members if m.name == tile + "_1.xac")
    for m in [m1] + sorted(side_neighbours(disc, tile), key=lambda m: m.name):
        h.update(m.name.encode() + b"\0" + hashlib.sha1(disc.read(m.offset, m.size)).digest())
    return _stamp(SIDE_SAMPLE, side_pad(), h.hexdigest())


def side_points(disc, member) -> tuple:
    """What ``tile_sides`` takes of one detailed tile, as its own or as a neighbour: (the
    places of its nodes, in their order; the points along its links, every
    ``SIDE_SAMPLE`` units; the places of its border nodes, a set)."""
    from .geometry import GeometryDecoder
    g = GeometryDecoder.decode(disc, member, plain=True)
    nodes = [(p.x, p.y) for p in g.points]
    along = []
    for e in g.edges:
        a, b = g.points[e.from_], g.points[e.to]
        n = int(max(abs(b.x - a.x), abs(b.y - a.y)) // SIDE_SAMPLE)
        along += [(a.x + (b.x - a.x) * i // (n + 1), a.y + (b.y - a.y) * i // (n + 1)) for i in range(1, n + 1)]
    pos = {p.recordOffset: p for p in g.points}
    border = {(pos[b.recordOffset].x, pos[b.recordOffset].y) for b in g.boundaryNodes}
    return nodes, along, border


def side_points_name(disc, member) -> str:
    """The name of a tile's ``side_points`` in a build cache: one file for the tile and
    for each tile it is a neighbour of."""
    import hashlib
    return "%s-%s-points" % (member.name[:-len("_1.xac")], _stamp(
        CACHE_VERSION, SIDE_SAMPLE, hashlib.sha1(disc.read(member.offset, member.size)).hexdigest()))


def tile_sides(disc, tile: str, kept=None):
    """``osm_tile.Sides`` for a tile: its own roads against those of the neighbouring
    detailed tiles. Each road counts with its nodes and with points along its links
    (every ``SIDE_SAMPLE`` units), so a point on an old road belongs to that road's tile
    also between two nodes that are far apart; border nodes, which both tiles share, are
    left out.

    The neighbours are the detailed tiles whose boxes (member header) come within
    ``side_pad`` of this tile's, not only those it shares a border node with: two tiles
    can lie side by side with no old road between them (``CZ18`` and ``CZ1B`` along a
    military area), and each would take the other's roads for its own. Points that this
    tile and a neighbour both have are left out as well, so that two tiles' sides are
    each other's reverse: a place is in one of them and not in the other.

    ``kept(name, make)``: where a tile's ``side_points`` are kept (a build cache), so
    that a tile is read once and not again for each of its neighbours (a large Polish
    tile's sides: 55 seconds for nine tiles read in full, Dec 18)."""
    from .osm_tile import Sides

    def of(m):
        return kept(side_points_name(disc, m), lambda: side_points(disc, m)) if kept else side_points(disc, m)

    def points(m, border):
        nodes, along, _ = of(m)
        return [p for p in nodes if p not in border] + along
    m1 = next(m for m in disc.members if m.name == tile + "_1.xac")
    border = of(m1)[2]
    outside = []
    for m in side_neighbours(disc, tile):
        outside += points(m, border)
    # a point that this tile and a neighbour both have (not only border nodes: the disc
    # has other nodes of two tiles at one place) says nothing about the side, and each
    # tile would count it as its own
    inside = points(m1, border)
    both = set(inside) & set(outside)
    if both:
        inside, outside = [p for p in inside if p not in both], [p for p in outside if p not in both]
    return Sides(inside, outside)


def tile_sides_whole(disc, tile: str):
    """``tile_sides`` as it was until Dec 18, each tile decoded in full: the tests'
    reference."""
    from .geometry import GeometryDecoder
    from .osm_tile import Sides

    def points(g, border):
        out = [(p.x, p.y) for p in g.points if (p.x, p.y) not in border]
        for e in g.edges:
            a, b = g.points[e.from_], g.points[e.to]
            n = int(max(abs(b.x - a.x), abs(b.y - a.y)) // SIDE_SAMPLE)
            out += [(a.x + (b.x - a.x) * i // (n + 1), a.y + (b.y - a.y) * i // (n + 1)) for i in range(1, n + 1)]
        return out
    m1 = next(m for m in disc.members if m.name == tile + "_1.xac")
    g = GeometryDecoder.decode(disc, m1)
    pos = {p.recordOffset: p for p in g.points}
    border = {(pos[b.recordOffset].x, pos[b.recordOffset].y) for b in g.boundaryNodes}
    outside = []
    for m in side_neighbours(disc, tile):
        outside += points(GeometryDecoder.decode(disc, m), border)
    inside = points(g, border)
    both = set(inside) & set(outside)
    if both:
        inside, outside = [p for p in inside if p not in both], [p for p in outside if p not in both]
    return Sides(inside, outside)
