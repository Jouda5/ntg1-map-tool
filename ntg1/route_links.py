"""Routes of the navigation software, from its own link numbers to roads of the disc.

The software knows a road link by one number:

    number of the link's block on the disc * 65536
    + byte offset of the link's forward entry in the framed block
    + 1 when the link is driven from its first node to its second (0: the other way)

Blocks are counted over all tiles and levels as the tile table of ``ED722.xah`` lists
them (``subset.tile_table``), so the same road has another number on every disc.
``tools/sh/navbox.py --route FROM TO --links FILE`` reads the numbers of a route the
original software calculated in the simulator. The finished route is a chain of level-1
links; the software's first report of a route still holds links of the long-distance
levels, which are left unresolved here.

``resolve`` finds each number's link in the level-1 tiles of the disc the route was
calculated on, with its two ends, its length and its names. From that: ``roads`` (the
route as stretches of equal name), ``geojson`` (lines to draw) and ``apart`` (where
one route leaves another, for routes of two discs whose link numbers cannot be
compared).
"""
from __future__ import annotations

import bisect
import math
from dataclasses import dataclass, field
from typing import Iterable, Optional

from .geometry import ED722Projection, GeometryDecoder


@dataclass
class RouteLink:
    number: int
    tile: Optional[str] = None          # the tile's code, None: no such block on the disc
    level: int = 0
    block: int = 0                      # the block's place among the tile's blocks of that level
    offset: int = 0
    forward: bool = True                # driven from the link's first node to its second
    start: Optional[tuple] = None       # map units, in driving direction; None: not resolved
    end: Optional[tuple] = None
    names: list = field(default_factory=list)
    road_class: Optional[int] = None    # link_attributes.LinkAttributes.class_code, 0 = the long-distance roads
    travel: Optional[str] = None        # attribute bits 4-3 of the link as stored: "both", "forward"
                                        # (first node to second), "backward", "closed"; None: not read

    @property
    def wrong_way(self) -> bool:
        """Driven against the link's one-way bits, or over a link closed to vehicles."""
        if self.travel in (None, "both"):
            return False
        return self.travel == "closed" or (self.travel == "forward") != self.forward

    @property
    def metres(self) -> float:
        return distance(self.start, self.end) if self.start else 0.0


def lonlat(point: tuple) -> tuple:
    return ED722Projection.geographic(point[0], point[1])


def distance(a: tuple, b: tuple) -> float:
    """Metres between two points in map units."""
    (lon1, lat1), (lon2, lat2) = lonlat(a), lonlat(b)
    p1, p2 = math.radians(lat1), math.radians(lat2)
    h = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 2 * 6371008.8 * math.asin(math.sqrt(h))


class Resolver:
    """Link numbers of one disc. Tiles are decoded when a route first enters them."""

    def __init__(self, disc):
        from .subset import tile_table
        self.disc = disc
        self.table = tile_table(disc, strict=False)
        self.spans = sorted((first, first + count, tile, level) for (tile, level), (count, first) in self.table.rows.items() if count)
        self._firsts = [s[0] for s in self.spans]
        self._tiles = {}

    def locate(self, number: int) -> Optional[tuple]:
        """(tile, level, block of the tile's level) of a link number, None when the disc has no such block."""
        block = number >> 16
        i = bisect.bisect_right(self._firsts, block) - 1
        if i < 0 or block >= self.spans[i][1]:
            return None
        return self.spans[i][2], self.spans[i][3], block - self.spans[i][0]

    def _tile(self, tile: int) -> Optional[tuple]:
        if tile not in self._tiles:
            name = "ED722_%s_1.xac" % self.table.codes[tile]
            member = next((m for m in self.disc.members if m.name == name), None)
            if member is None:
                self._tiles[tile] = None
            else:
                known, self.disc.knownMap = self.disc.knownMap, True       # a built disc has no vendor checksums
                try:
                    g = GeometryDecoder.decode(self.disc, member)
                finally:
                    self.disc.knownMap = known
                starts = [s.offset for s in self.disc.inspect(member).sections if s.name == "VEKTORBLOCK"]
                edges = {}
                for e in g.edges:
                    block = bisect.bisect_right(starts, e.recordOffset) - 1
                    edges[(block, e.recordOffset - starts[block])] = e
                self._tiles[tile] = (g, edges)
        return self._tiles[tile]

    def link(self, number: int) -> RouteLink:
        where = self.locate(number)
        if where is None:
            return RouteLink(number)
        tile, level, block = where
        out = RouteLink(number, self.table.codes[tile], level, block, number & 0xFFFE, bool(number & 1))
        decoded = self._tile(tile) if level == 1 else None
        edge = decoded[1].get((block, out.offset)) if decoded else None
        if edge is not None:
            g = decoded[0]
            a, b = g.points[edge.from_], g.points[edge.to]
            out.start, out.end = ((a.x, a.y), (b.x, b.y)) if out.forward else ((b.x, b.y), (a.x, a.y))
            for n in edge.streetNames:          # area 0: the street's own name, not the names of the town it is in
                if n.get("text") and not n.get("area") and n["text"] not in out.names:
                    out.names.append(n["text"])
            word = edge.attributeDecoding.get("expandedDictionaryWord") if edge.attributeDecoding else None
            if word is not None:
                from .link_attributes import decode
                out.road_class = decode(word).class_code
                out.travel = TRAVEL[(word >> 3) & 3]
        return out


TRAVEL = {0: "both", 1: "forward", 2: "backward", 3: "closed"}     # attribute bits 4-3


def wrong_way(links: list) -> list:
    """The links of a route driven against their one-way bits (or closed to vehicles):
    [{"at" (metres from the start), "name", "metres", "start", "end" (lon, lat), "travel"}]."""
    out, at = [], 0.0
    for k in links:
        if not k.start:
            continue
        if k.wrong_way:
            out.append({"at": at, "name": road_name(k), "metres": k.metres, "travel": k.travel,
                        "start": lonlat(k.start), "end": lonlat(k.end)})
        at += k.metres
    return out


def finished(data: dict) -> dict:
    """The finished route of a ``navbox.py --links`` file (its last good one), with the names of
    the two places as ``start`` and ``destination``."""
    good = [r for r in data.get("routes", ()) if r.get("state") == 1 and r.get("links")]
    if not good:
        raise ValueError("no finished route in the file")
    return dict(good[-1], start=data.get("from", ""), destination=data.get("to", ""))


def resolve(disc, numbers: Iterable[int]) -> list:
    r = Resolver(disc)
    return [r.link(n) for n in numbers]


_PART_RESOLVERS: dict = {}               # in a worker process: disc path -> Resolver, kept between calls


def _resolve_part(path: str, numbers: list) -> list:
    r = _PART_RESOLVERS.get(path)
    if r is None:
        from .core import Disc
        disc = Disc(path, require_full_integrity=False)
        disc.verifiedMD5Count = len(disc.expectedMD5)            # decoders only
        r = _PART_RESOLVERS[path] = Resolver(disc)
    return [r.link(n) for n in numbers]


def resolve_parallel(path: str, numbers: list, pool) -> list:
    """resolve() for the disc at ``path``, each tile's links found in a process of ``pool`` (a
    concurrent.futures executor): decoding a tile takes seconds and a long route passes a dozen."""
    from .core import Disc
    disc = Disc(path, require_full_integrity=False)
    disc.verifiedMD5Count = len(disc.expectedMD5)
    where = Resolver(disc)
    groups: dict = {}
    for i, n in enumerate(numbers):
        w = where.locate(n)
        groups.setdefault(w[0] if w else None, []).append(i)
    out = [None] * len(numbers)
    jobs = [(pool.submit(_resolve_part, path, [numbers[i] for i in places]), places) for places in groups.values()]
    for job, places in jobs:
        for i, link in zip(places, job.result()):
            out[i] = link
    return out


def summary(links: list) -> dict:
    """How much of a list of link numbers was found, and whether it is one chain: links,
    resolved, joined (links that start where the one before ends), metres, tiles in order."""
    resolved = [k for k in links if k.start]
    tiles = []
    for k in links:
        if k.tile and (not tiles or tiles[-1] != k.tile):
            tiles.append(k.tile)
    return {"links": len(links), "resolved": len(resolved),
            "joined": sum(1 for a, b in zip(links, links[1:]) if a.end and b.start and a.end == b.start),
            "metres": round(sum(k.metres for k in resolved)), "tiles": tiles,
            "levels": {lv: sum(1 for k in links if k.level == lv) for lv in sorted({k.level for k in links})}}


def line(links: list) -> list:
    """The route's points in map units, one list per unbroken piece."""
    pieces = []
    for k in links:
        if not k.start:
            continue
        if pieces and pieces[-1][-1] == k.start:
            pieces[-1].append(k.end)
        else:
            pieces.append([k.start, k.end])
    return pieces


def road_name(link: RouteLink) -> str:
    """The link's names, or for a link without a name its road class."""
    if link.names:
        return " / ".join(link.names)
    return "(no name, road class %d)" % link.road_class if link.road_class is not None else "(no name)"


def roads(links: list, shortest: float = 0.0) -> list:
    """The route as stretches of equal names: [{"name", "metres", "links", "at" (metres from the
    start), "position" (lon, lat of the stretch's start)}]. Stretches shorter than ``shortest``
    metres are added to the one before."""
    out, at = [], 0.0
    for k in links:
        if not k.start:
            continue
        name = road_name(k)
        if out and out[-1]["name"] == name:
            out[-1]["metres"] += k.metres
            out[-1]["links"] += 1
        else:
            out.append({"name": name, "metres": k.metres, "links": 1, "at": at, "position": lonlat(k.start)})
        at += k.metres
    if shortest > 0:
        merged = []
        for s in out:
            if merged and s["metres"] < shortest:
                merged[-1]["metres"] += s["metres"]
                merged[-1]["links"] += s["links"]
            elif merged and merged[-1]["name"] == s["name"]:
                merged[-1]["metres"] += s["metres"]
                merged[-1]["links"] += s["links"]
            else:
                merged.append(dict(s))
        out = merged
    return out


def geojson(routes: list) -> dict:
    """A GeoJSON FeatureCollection with one feature per route: ``routes`` is a list of
    (properties, links). Coordinates are longitude and latitude."""
    features = []
    for properties, links in routes:
        pieces = [[list(lonlat(p)) for p in piece] for piece in line(links)]
        s = summary(links)
        props = dict(properties, links=s["links"], resolved=s["resolved"], metres=s["metres"])
        geometry = ({"type": "LineString", "coordinates": pieces[0]} if len(pieces) == 1
                    else {"type": "MultiLineString", "coordinates": pieces})
        features.append({"type": "Feature", "properties": props, "geometry": geometry})
    return {"type": "FeatureCollection", "features": features}


class _Near:
    """The segments of a route in a grid, to ask how far a point is from the route."""

    def __init__(self, links: list, cell: float = 2000.0):
        self.cell = cell
        self.grid = {}
        for k in links:
            if not k.start:
                continue
            a, b = self._metric(k.start), self._metric(k.end)
            steps = max(1, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) // cell) + 1)
            for i in range(steps + 1):
                x, y = a[0] + (b[0] - a[0]) * i / steps, a[1] + (b[1] - a[1]) * i / steps
                self.grid.setdefault((int(x // cell), int(y // cell)), set()).add((a, b))

    @staticmethod
    def _metric(p: tuple) -> tuple:
        """Map units to metres on a plane good enough for distances of a few hundred metres."""
        lon, lat = lonlat(p)
        return lon * 111319.5 * math.cos(math.radians(lat)), lat * 111319.5

    def metres(self, point: tuple, limit: float) -> float:
        """Distance of a point (map units) to the route, or ``limit`` when it is farther."""
        px, py = self._metric(point)
        reach = int(limit // self.cell) + 1
        cx, cy = int(px // self.cell), int(py // self.cell)
        best = limit
        for gx in range(cx - reach, cx + reach + 1):
            for gy in range(cy - reach, cy + reach + 1):
                for (ax, ay), (bx, by) in self.grid.get((gx, gy), ()):
                    dx, dy = bx - ax, by - ay
                    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
                    best = min(best, math.hypot(px - ax - t * dx, py - ay - t * dy))
        return best


def apart(links: list, other: list, within: float = 250.0, shortest: float = 1000.0) -> list:
    """Where the route ``links`` runs farther than ``within`` metres from the route ``other``:
    [{"from", "to" (metres from the start), "metres", "start", "end" (lon, lat), "roads"}], only
    stretches of at least ``shortest`` metres. For routes of two discs: the same road is
    drawn a little differently on each, so nearness stands in for "the same road"."""
    near = _Near(other)
    out, at, current = [], 0.0, None
    for k in links:
        if not k.start:
            continue
        n = max(1, int(k.metres // 100))                # a point every 100 m; most of them decide
        far = sum(1 for i in range(n) if near.metres(
            (k.start[0] + (k.end[0] - k.start[0]) * (i + 0.5) / n, k.start[1] + (k.end[1] - k.start[1]) * (i + 0.5) / n),
            within * 4) > within)
        away = 2 * far > n
        if away:
            if current is None:
                current = {"from": at, "start": lonlat(k.start), "names": []}
            for name in k.names:
                if name not in current["names"]:
                    current["names"].append(name)
            current["to"], current["end"] = at + k.metres, lonlat(k.end)
        elif current is not None:
            out.append(current)
            current = None
        at += k.metres
    if current is not None:
        out.append(current)
    joined = []
    for s in out:                               # a short stretch back on the other route does not split one detour
        if joined and s["from"] - joined[-1]["to"] < shortest:
            joined[-1]["to"], joined[-1]["end"] = s["to"], s["end"]
            joined[-1]["names"] += [n for n in s["names"] if n not in joined[-1]["names"]]
        else:
            joined.append(s)
    for s in joined:
        s["metres"] = s["to"] - s["from"]
        s["roads"] = s.pop("names")
    return [s for s in joined if s["metres"] >= shortest]
