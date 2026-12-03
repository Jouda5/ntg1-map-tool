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
  keep the disc's word and change only what OSM states explicitly (one-way, maxspeed).

The routing class drives the router (docs/XAC-ROUTING.md), so ``routing_class`` follows
the measured distribution per OSM road type (motorway 0, trunk 1, primary 2, secondary 3,
tertiary and local roads 4, restricted 6, steps and pedestrian 7).
"""
from __future__ import annotations

import collections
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


def routing_class(tags: dict) -> int:
    hw = (tags or {}).get("highway", "road")
    cls = ROUTING_CLASS.get(hw, 4)
    if cls >= 4 and restricted(tags):
        cls = 6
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


def pair_words(link, template: Optional[tuple] = None) -> tuple:
    """Pair words (without continuation bits) for a link that needs them, else ()."""
    if not (link.roundabout or link.tunnel or link.bridge or link.unpaved or link.ramp):
        return ()
    w0, w1 = (template or (0, 0))
    w0 &= ~(0x100 | 0x800 | 0x400 | 0x2) & 0x7FFF
    w1 &= ~0x80 & 0x7FFF
    w0 |= (0x100 if link.roundabout else 0) | (0x800 if link.tunnel else 0) | \
        (0x400 if link.bridge else 0) | (0x2 if link.unpaved else 0)
    w1 |= 0x80 if link.ramp else 0
    return (w0, w1)


def _road(tags: dict) -> tuple:
    tags = tags or {}
    return (tags.get("highway", "road"), restricted(tags), "ref" in tags)


@dataclass
class Templates:
    """Learned from disc links matched to OSM: the most common routing class and speed
    category per OSM road type (with access and route number), and the most common
    remaining bits and pair words per kind of link."""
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
            classes[road][word & 7] += 1
            if _kmh(tags) is None:
                speeds[road + (link.direction,)][((word >> 5) & 7) + 1] += 1
            k = (word & 7,) + _kind(link, tags)[1:]
            rest = word & ~SET_BY_FIELDS
            words[k][rest] += 1
            by_class[word & 7][rest] += 1
            if pair:
                pairs[k][tuple(w & 0x7FFF for w in pair)] += 1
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


def encode(link, tags: dict, templates: Optional[Templates] = None, lst: tuple = ()) -> tuple:
    """(attribute word, pair words, list words) for a new road."""
    k = _kind(link, tags)
    rest = 0
    if templates:
        k = (templates.routing_class(tags),) + k[1:]
        rest = templates.words.get(k, templates.by_class.get(k[0], 0))
        speed = templates.speed_category(link, tags)
        if speed != link.speed_category:
            import copy
            link = copy.copy(link)
            link.speed_category = speed
    word = field_bits(link, tags, k[0]) | (rest & ~SET_BY_FIELDS)
    pair = pair_words(link, templates.pairs.get(k) if templates else None)
    if pair:
        word |= 0x40000000
    if lst:
        word |= 0x20000000
    return word, pair, tuple(lst)


def inherit(word: int, pair: tuple, link, tags: dict) -> int:
    """A disc word with what OSM states explicitly: direction when ``oneway`` (or a
    roundabout / motorway) is tagged, speed when ``maxspeed`` is tagged."""
    tags = tags or {}
    explicit_dir = "oneway" in tags or tags.get("junction") in ("roundabout", "circular") or \
        tags.get("highway") in ("motorway", "motorway_link")
    if explicit_dir and link.direction != "closed" and word & 0x18 != 0x18:
        word = (word & ~0x18) | DIRECTION_BITS[link.direction]
        word = (word & ~0x10000) | (0x10000 if link.direction == "both" or link.dual_carriageway else 0)
    if _kmh(tags) is not None:
        word = (word & ~0xE0) | ((max(1, min(8, link.speed_category)) - 1) << 5)
    return word


# -- matching new road pieces to disc links (for ``inherit``) ---------------------------

def match_segments(segments: list, decoded, max_m: float = 10.0) -> dict:
    """``segments``: (id, (x1, y1), (x2, y2)) in native units. Returns id -> (disc edge,
    same direction) for pieces that lie on a disc link: at least two of three points along
    the piece within ``max_m`` of the same link, parallel to it (|cos| >= 0.85)."""
    import math
    cell = 600                                  # native units (about 8 m in x, 5 m in y)
    grid = collections.defaultdict(list)
    pts = [(p.x, p.y) for p in decoded.points]
    for e in decoded.edges:
        a, b = pts[e.from_], pts[e.to]
        for cx in range(min(a[0], b[0]) // cell - 1, max(a[0], b[0]) // cell + 2):
            for cy in range(min(a[1], b[1]) // cell - 1, max(a[1], b[1]) // cell + 2):
                grid[(cx, cy)].append(e)
    lat = (sum(p[1] for p in pts) / max(1, len(pts))) * 0.000009
    kx, ky = 111320 / 72000 * math.cos(math.radians(lat)), 111320 * 0.000009

    def metres(p, q):
        return (q[0] - p[0]) * kx, (q[1] - p[1]) * ky
    out = {}
    for sid, a, b in segments:
        sx, sy = metres(a, b)
        slen = math.hypot(sx, sy)
        if slen < 1:
            continue
        votes = collections.Counter()
        cosines = collections.defaultdict(list)
        for f in (0.2, 0.5, 0.8):
            p = (a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1]))
            best = None
            r = int(max_m / min(kx, ky) / cell) + 1
            seen = set()
            for cx in range(int(p[0] // cell) - r, int(p[0] // cell) + r + 1):
                for cy in range(int(p[1] // cell) - r, int(p[1] // cell) + r + 1):
                    for e in grid.get((cx, cy), ()):
                        if id(e) in seen:
                            continue
                        seen.add(id(e))
                        ea, eb = pts[e.from_], pts[e.to]
                        ax, ay = metres(p, ea)
                        dx, dy = metres(ea, eb)
                        L = dx * dx + dy * dy
                        t = 0 if L == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / L))
                        d = math.hypot(ax + t * dx, ay + t * dy)
                        if d <= max_m and (best is None or d < best[0]):
                            best = (d, e, (dx, dy))
            if best:
                votes[best[1].recordOffset] += 1
                dx, dy = best[2]
                cosines[best[1].recordOffset].append((sx * dx + sy * dy) / (slen * math.hypot(dx, dy) + 1e-9))
                cosines.setdefault("edge:%d" % best[1].recordOffset, best[1])
        if not votes:
            continue
        ro, n = votes.most_common(1)[0]
        c = sum(cosines[ro]) / len(cosines[ro])
        if n >= 2 and abs(c) >= 0.85:
            out[sid] = (cosines["edge:%d" % ro], c > 0)
    return out
