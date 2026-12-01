"""Fill the road model from detailed XAC tiles (ROADMAP M5).

Links carry their decoded attributes (``link_attributes``), street names and
house numbers; POIs come from ``LOCAL POIS``. The raw attribute payload is
kept in ``Link.source`` so a writer can reproduce the original exactly.
Tile borders: each tile's nodes are separate (boundary-node pairing across
tiles is not done yet).
"""
from __future__ import annotations

from .geometry import GeometryDecoder
from .link_attributes import decode
from .model import PEDESTRIAN, Link, Poi, RoadModel, compress_numbers


def functional_class(word: int) -> int:
    """NAVTEQ functional class from the attribute word: bits 2-0 (docs/ATTRIBUTES.md)."""
    if (word >> 3) & 1 and (word >> 4) & 1:
        return PEDESTRIAN
    if word & 4:
        return 5
    return (word & 3) + 1


def add_tile(model: RoadModel, disc, member_name: str) -> int:
    """Add one detailed tile's links and POIs; returns the number of links added."""
    member = next(m for m in disc.members if m.name == member_name)
    g = GeometryDecoder.decode(disc, member)
    node_ids = {}
    for i, p in enumerate(g.points):
        key = (member_name, i)
        node_ids[i] = key
        model.nodes[key] = (p.x, p.y)
    added = 0
    for e in g.edges:
        ad = e.attributeDecoding
        if ad is None or ad.get("expandedDictionaryWord") is None:
            continue
        w = ad["expandedDictionaryWord"]
        a = decode(w, ad.get("pairWords") or ())
        link = Link(
            id=(member_name, e.recordOffset), start=node_ids[e.from_], end=node_ids[e.to],
            functional_class=functional_class(w), direction=a.direction, speed_category=a.speed_category,
            ramp=a.ramp, roundabout=bool(a.roundabout), tunnel=bool(a.tunnel), bridge=bool(a.bridge),
            unpaved=bool(a.unpaved) and functional_class(w) == 5, controlled_access=a.controlled_access,
            dual_carriageway=a.dual_carriageway, restricted=bool(w & 4 and w & 2),
            names=[s["text"] for s in e.streetNames],
            source={"tile": member_name, "record": e.recordOffset, "word": w,
                    "dictionary_index": ad.get("dictionaryIndex"), "pair": ad.get("pairWords"),
                    "list": ad.get("listWords"), "tail": ad.get("localTail")})
        for group in g.houseNumbers.get(e.recordOffset, []):
            for side in ("left", "right"):
                if group[side]:
                    link.house_numbers += compress_numbers(side, group[side])
        model.add_link(link)
        added += 1
    for p in g.pois:
        key = (member_name, "poi", p["poiID"])
        model.pois[key] = Poi(key, p.get("name") or "", p.get("categoryName") or str(p.get("category")),
                              p["x"], p["y"], dict(p.get("fields") or {}), {"tile": member_name, "category": p.get("category")})
    return added


def from_xac(disc, member_names) -> RoadModel:
    model = RoadModel()
    for name in member_names:
        add_tile(model, disc, name)
    return model
