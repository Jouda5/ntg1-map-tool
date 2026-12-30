"""Slip roads by what they join: the routing class of a junction's slip roads.

A long route is searched from both ends in stages, each with fewer classes than the one
before. The stage of the classes 0 and 1 ends early when both ends have eight or more
pieces of class 0 waiting, and from then on only those pieces go on, over class 0 alone
(docs/LONG-ROUTES.md, "Slip roads by what they join"). A build from OSM gave a slip road
the class of the better road it touches: every exit of a motorway was a piece of class 0
that waits at a route's end, and a branch of the class-0 network. Near a town with a few
motorway junctions both ends held more than eight pieces before the main roads had met,
and the route went round over the motorways.

``slip_classes`` gives a slip road the class of the lesser road it joins, over all the
tiles of a build and before their class networks are made drivable
(``osm_xac.group_classes``, ``attribute_encode.connect_directed``): a slip road lowered
here may be the only way a road turns round at its end, and that step raises it again.

Pieces are those of ``connect_directed``: {id: (node a, node b, length, class, travel, the
class of OSM's road type, place a, place b, a ferry, a slip road)}; the places are turned
into metres by ``metres`` (``map_metres`` for the disc's units).
"""
from __future__ import annotations

import collections
import math
from typing import Optional

SAME_ROAD_TURN = 20.0           # two places are on one road when its headings there differ by at most this (degrees) ...
SAME_ROAD_ALONG_M = 2000.0      # ... they are at most this far apart along it ...
SAME_ROAD_ACROSS_M = 60.0       # ... and this far across it (the other carriageway), plus ...
SAME_ROAD_DRIFT = 0.08          # ... this share of the way along (a bend)
SLIP_GROUP_MOST = 2000          # slip roads joined into a larger group than this keep their classes
SLIP_LOWEST = 5                 # no slip road sinks below this class (6 and 7 are restricted roads)


def map_metres(place) -> tuple:
    """A place of the disc (x in 1/72000 degree, y in 0.000009 degree) in metres, good for
    distances between places near each other."""
    x, y = place
    return x * 111195.0 / 72000.0 * math.cos(math.radians(y * 0.000009)), y * 0.000009 * 111195.0


def _positions(pieces: dict, metres, others: Optional[dict] = None) -> dict:
    pos = {}
    for p in pieces.values():
        if len(p) > 7:
            for n, place in zip(p[:2], p[6:8]):
                if place is not None and n not in pos:
                    pos[n] = metres(place)
    for o in (others or {}).values():
        for n, place in zip(o[:2], o[4:6]):
            if place is not None and n not in pos:
                pos[n] = metres(place)
    return pos


def _same_road(a: tuple, b: tuple) -> bool:
    """Whether two places where roads meet a group of slip roads are on one road: the same
    place, or the roads run the same way there (either direction: the other carriageway
    is the same road) and one lies on the other's line."""
    (na, pa, _, ha), (nb, pb, _, hb) = a, b
    if na == nb or (pa is not None and pa == pb):
        return True
    if pa is None or pb is None or ha is None or hb is None:
        return False
    d = abs(ha - hb) % 180.0
    if min(d, 180.0 - d) > SAME_ROAD_TURN:
        return False
    dx, dy, r = pb[0] - pa[0], pb[1] - pa[1], math.radians(ha)
    along = abs(dx * math.sin(r) + dy * math.cos(r))
    across = abs(dx * math.cos(r) - dy * math.sin(r))
    return along < SAME_ROAD_ALONG_M and across < SAME_ROAD_ACROSS_M + SAME_ROAD_DRIFT * along


def slip_classes(pieces: dict, others: Optional[dict] = None, metres=map_metres, report: Optional[dict] = None) -> dict:
    """{id: class} for the slip roads that are more important than what they join.

    A slip road takes the best class c at which it lies on a way, one-ways respected, from
    a road of class <= c to a different road of class <= c, over slip roads alone. A way
    back onto the road it left does not count, on either carriageway: the exit and the
    entry of one junction, or a turn back. The slip roads of a junction between two
    motorways keep class 0; the exit from a motorway to a class-2 road has class 2, and is no
    longer a piece of class 0 that waits at a route's end or a branch of the class-0 network.
    Of the old disc's slip road links in Czechia 69 % have exactly that class, 24 % a less
    important one and 6 % a more important one (Dec 30).

    ``others``: {id: (node a, node b, class, travel, place a, place b)}, the roads at the
    slip roads' nodes that are not among the pieces (local roads). Only less important
    classes are returned, none below ``SLIP_LOWEST``; a slip road that joins no two roads
    keeps its class, and so do the slip roads of a group larger than ``SLIP_GROUP_MOST``."""
    pos = _positions(pieces, metres, others)
    slip = {i for i, p in pieces.items() if len(p) > 9 and p[9] and p[4] != 2}
    at = collections.defaultdict(list)
    for i in slip:
        at[pieces[i][0]].append(i)
        at[pieces[i][1]].append(i)
    roads = collections.defaultdict(list)           # node -> [(node, place, class, heading)]

    def road(a, b, cls):
        h = None
        if a in pos and b in pos and pos[a] != pos[b]:
            h = math.degrees(math.atan2(pos[b][0] - pos[a][0], pos[b][1] - pos[a][1]))
        for n in (a, b):
            if n in at:
                roads[n].append((n, pos.get(n), cls, h))
    for i, p in pieces.items():
        if i not in slip and p[4] != 2:
            road(p[0], p[1], p[3])
    for o in (others or {}).values():
        if o[3] != 2 and o[2] <= SLIP_LOWEST:
            road(o[0], o[1], o[2])

    def arcs(i):
        a, b, travel = pieces[i][0], pieces[i][1], pieces[i][4]
        return ([(a, b)] if travel in (0, 1) else []) + ([(b, a)] if travel in (0, -1) else [])
    out, seen, tally = {}, set(), collections.Counter()
    for first in sorted(slip, key=repr):
        if first in seen:
            continue
        group, stack = [], [first]
        seen.add(first)
        while stack:
            i = stack.pop()
            group.append(i)
            for n in pieces[i][:2]:
                for j in at[n]:
                    if j not in seen:
                        seen.add(j)
                        stack.append(j)
        if len(group) > SLIP_GROUP_MOST:
            tally["in groups too large"] += len(group)
            continue
        nodes = {n for i in group for n in pieces[i][:2]}
        fwd, bwd = collections.defaultdict(list), collections.defaultdict(list)
        for i in group:
            for u, v in arcs(i):
                fwd[u].append(v)
                bwd[v].append(u)

        def reach(start, graph):
            got, stack = {start}, [start]
            while stack:
                for v in graph[stack.pop()]:
                    if v not in got:
                        got.add(v)
                        stack.append(v)
            return got
        ahead, behind = {}, {}                      # node -> the roads reached from it / that reach it
        for i in group:
            for u, v in arcs(i):
                if v not in ahead:
                    ahead[v] = sorted((r for n in reach(v, fwd) for r in roads.get(n, ())), key=lambda r: r[2])
                if u not in behind:
                    behind[u] = sorted((r for n in reach(u, bwd) for r in roads.get(n, ())), key=lambda r: r[2])
        for i in group:
            best = None
            for u, v in arcs(i):
                for a in behind[u]:
                    if best is not None and a[2] >= best:
                        break
                    for x in ahead[v]:
                        c = max(a[2], x[2])
                        if best is not None and c >= best:
                            break
                        if not _same_road(a, x):
                            best = c
            if best is None:
                tally["join no two roads"] += 1
            elif best > pieces[i][3]:
                out[i] = min(best, max(SLIP_LOWEST, pieces[i][3]))
                tally["sunk from class %d" % pieces[i][3]] += 1
    if report is not None:
        report.update(slip_roads=len(slip), **{k.replace(" ", "_"): v for k, v in tally.items()})
    return {i: c for i, c in out.items() if c != pieces[i][3]}
