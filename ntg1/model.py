"""Source-neutral road model (ROADMAP M5).

One representation for map content, filled from the original disc
(``model_xac``) or from OpenStreetMap (``model_osm``), and the input for the
writers. Coordinates are XAC native units (``lon = x / 72000``,
``lat = y * 0.000009``). Classes use NAVTEQ functional classes (1 = motorway
and main highway … 5 = local road) plus "pedestrian" (no vehicles), because
that is what the disc stores (docs/ATTRIBUTES.md).
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Optional

PEDESTRIAN = 6           # functional class value used for links closed to vehicles


def lonlat(x: int, y: int) -> tuple[float, float]:
    return x / 72000, y * 0.000009


def native(lon: float, lat: float) -> tuple[int, int]:
    return round(lon * 72000), round(lat / 0.000009)


def distance_m(a: tuple, b: tuple) -> float:
    """Distance in metres between two native points (equirectangular)."""
    lat = (a[1] + b[1]) / 2 * 0.000009
    dx = (b[0] - a[0]) / 72000 * 111320 * math.cos(math.radians(lat))
    dy = (b[1] - a[1]) * 0.000009 * 111320
    return math.hypot(dx, dy)


@dataclass
class HouseRange:
    side: str                 # "left" or "right" of the link in its start -> end direction
    start: int                # number nearest the link start
    end: int                  # number nearest the link end
    step: int                 # 2 for one side of a street, 1 for consecutive numbers

    def numbers(self) -> list[int]:
        s = self.step if self.end >= self.start else -self.step
        return list(range(self.start, self.end + s, s))


def compress_numbers(side: str, numbers: list) -> list[HouseRange]:
    """A list of house numbers in link order -> ranges with step 1 or 2."""
    out: list[HouseRange] = []
    for n in numbers:
        if out:
            r = out[-1]
            d = n - r.end
            if r.start == r.end and abs(d) in (1, 2):
                r.end, r.step = n, abs(d)
                continue
            if r.start != r.end and d == (r.step if r.end > r.start else -r.step):
                r.end = n
                continue
        out.append(HouseRange(side, n, n, 2))
    return out


@dataclass
class Link:
    id: int
    start: int
    end: int
    shape: list = field(default_factory=list)      # intermediate native points
    functional_class: int = 5                      # 1..5, PEDESTRIAN
    direction: str = "both"                        # both, forward (start -> end), backward, closed
    speed_category: int = 6                        # NAVTEQ 1..8
    ramp: bool = False
    roundabout: bool = False
    tunnel: bool = False
    bridge: bool = False
    unpaved: bool = False
    controlled_access: bool = False
    dual_carriageway: bool = False
    restricted: bool = False                       # private / restricted access
    names: list = field(default_factory=list)
    house_numbers: list = field(default_factory=list)   # HouseRange
    source: dict = field(default_factory=dict)          # origin details (tile, record, OSM way, raw words)


@dataclass
class Place:
    id: int
    names: list
    kind: str                 # country, town, district, postcode
    x: int
    y: int
    parent: Optional[int] = None
    source: dict = field(default_factory=dict)


@dataclass
class Poi:
    id: int
    name: str
    category: str             # NAVTEQ symbolic category, e.g. POI_RESTAURANT, or the decoder's name
    x: int
    y: int
    fields: dict = field(default_factory=dict)    # street, house number, city, postcode, phone, brand
    source: dict = field(default_factory=dict)


@dataclass
class RoadModel:
    nodes: dict = field(default_factory=dict)     # id -> (x, y)
    links: dict = field(default_factory=dict)     # id -> Link
    places: dict = field(default_factory=dict)
    pois: dict = field(default_factory=dict)

    def add_node(self, x: int, y: int, key=None) -> int:
        nid = key if key is not None else len(self.nodes) + 1
        self.nodes[nid] = (x, y)
        return nid

    def add_link(self, link: Link) -> Link:
        self.links[link.id] = link
        return link

    def length_m(self, link: Link) -> float:
        pts = [self.nodes[link.start]] + list(link.shape) + [self.nodes[link.end]]
        return sum(distance_m(a, b) for a, b in zip(pts, pts[1:]))

    def degree(self) -> Counter:
        c: Counter = Counter()
        for l in self.links.values():
            c[l.start] += 1
            c[l.end] += 1
        return c

    def merge_chains(self) -> "RoadModel":
        """Join links through nodes of degree 2 when both links carry the same
        attributes and names (shape points stored as nodes, as XAC does).
        Returns a new model; the original is unchanged."""
        def sig(l: Link):
            return (l.functional_class, l.speed_category, l.ramp, l.roundabout, l.tunnel, l.bridge,
                    l.unpaved, l.controlled_access, l.dual_carriageway, l.restricted, tuple(l.names))
        at = defaultdict(list)
        for l in self.links.values():
            at[l.start].append(l)
            at[l.end].append(l)
        used, out = set(), RoadModel(dict(self.nodes), {}, dict(self.places), dict(self.pois))

        def joinable(n: int) -> bool:
            ls = at[n]
            return len(ls) == 2 and ls[0] is not ls[1] and sig(ls[0]) == sig(ls[1]) and not ls[0].house_numbers \
                and not ls[1].house_numbers

        def oriented(l: Link, frm: int):
            if l.start == frm:
                return l.end, list(l.shape), l.direction
            back = {"forward": "backward", "backward": "forward"}.get(l.direction, l.direction)
            return l.start, list(reversed(l.shape)), back

        for l in self.links.values():
            if l.id in used:
                continue
            start = l.start
            while joinable(start):
                other = next(o for o in at[start] if o is not l)
                if other.id in used or other is l:
                    break
                start = other.end if other.start == start else other.start
                l = other
                if start == l.start and start == l.end:
                    break
            # walk forward from start along the chain
            cur, node = l, start
            shape, dirs, members = [], set(), []
            while True:
                used.add(cur.id)
                members.append(cur.id)
                nxt, pts, d = oriented(cur, node)
                shape += pts
                dirs.add(d)
                node = nxt
                if not joinable(node):
                    break
                cand = next(o for o in at[node] if o is not cur)
                if cand.id in used:
                    break
                shape.append(self.nodes[node])
                cur = cand
            if len(dirs) > 1:          # mixed directions: keep the pieces
                for mid in members:
                    out.links[mid] = self.links[mid]
                continue
            base = self.links[members[0]]
            merged = Link(**{**base.__dict__, "start": start, "end": node, "shape": shape,
                             "direction": dirs.pop(), "source": {"merged": members}})
            out.links[merged.id] = merged
        used_nodes = {n for x in out.links.values() for n in (x.start, x.end)}
        out.nodes = {n: p for n, p in out.nodes.items() if n in used_nodes}
        return out

    def summary(self) -> dict:
        km = Counter()
        oneway_km = 0.0
        named_km = 0.0
        flags = Counter()
        for l in self.links.values():
            length = self.length_m(l) / 1000
            km[l.functional_class] += length
            if l.direction in ("forward", "backward"):
                oneway_km += length
            if l.names:
                named_km += length
            for f in ("ramp", "roundabout", "tunnel", "bridge", "unpaved", "controlled_access", "restricted"):
                if getattr(l, f):
                    flags[f] += length
        houses = sum(len(r.numbers()) for l in self.links.values() for r in l.house_numbers)
        return {"nodes": len(self.nodes), "links": len(self.links),
                "km_by_class": {k: round(v, 1) for k, v in sorted(km.items())},
                "km": round(sum(km.values()), 1), "oneway_km": round(oneway_km, 1),
                "named_share": round(named_km / max(sum(km.values()), 1e-9), 3),
                "flag_km": {k: round(v, 1) for k, v in flags.items()},
                "house_numbers": houses, "places": len(self.places), "pois": len(self.pois)}
