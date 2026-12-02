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
from dataclasses import dataclass, field
from struct import pack, pack_into, unpack_from
from typing import Optional

from .core import demand
from . import attribute_encode as ae
from . import xac_tile, xac_vector as xv


@dataclass
class NewTile:
    tile: object                        # xac_tile.TileInput
    link_info: dict                     # link id -> dict(tags, old (old edge record offset, same dir), names)
    old_of_border: dict                 # node id -> old border node record offset
    payloads: list = field(default_factory=list)
    addresses: dict = field(default_factory=dict)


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


def new_tile_input(disc, member_name: str, osm, sides, templates: Optional[ae.Templates] = None,
                   include=None, simplify_m: Optional[float] = None) -> NewTile:
    from .geometry import GeometryDecoder
    from .model_osm import link_from_tags
    from . import osm_tile
    member = next(m for m in disc.members if m.name == member_name)
    old = GeometryDecoder.decode(disc, member)
    position = {p.recordOffset: i for i, p in enumerate(old.points)}
    records = {r.recordOffset: r for r in old.records}
    old_border = {b.recordOffset: (old.points[position[b.recordOffset]].x, old.points[position[b.recordOffset]].y)
                  for b in old.boundaryNodes}
    options = {"include": include} if include else {}
    if simplify_m is not None:
        options["simplify_m"] = simplify_m
    graph = osm_tile.tile_graph_from_osm(osm, sides, old_border, **options)
    templates = templates or learn_templates(disc, member_name, osm)
    segs = [(lid, graph.nodes[a], graph.nodes[b]) for lid, a, b, tags, wid in graph.links if wid is not None]
    matched = ae.match_segments(segs, old)
    old_edges = {e.recordOffset: e for e in old.edges}
    edges_at = collections.defaultdict(list)
    for e in old.edges:
        edges_at[e.from_].append((e, 0))
        edges_at[e.to].append((e, 1))

    links, info = {}, {}
    for lid, a, b, tags, wid in graph.links:
        if wid is None:                 # connector to an unreached border node
            key = graph.border[a]
            e, end = edges_at[position[key]][0]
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
            word = ae.inherit(word, (), link, tags)
            pair, lst = tuple(ad["pairWords"] or ()), tuple(ad["listWords"] or ())
            info[lid] = dict(tags=tags, old=(e.recordOffset, same), names=list(e.nameIDs))
        else:
            word, pair, lst = ae.encode(link, tags, templates)
            info[lid] = dict(tags=tags, old=None, names=[])
        links[lid] = xac_tile.TileLink(lid, a, b, word, pair, lst)
    border = {n: _old_tail(records[key]) for n, key in graph.border.items()}
    from .turn_restrictions import from_osm
    forbidden, _ = from_osm(osm, {lid: (a, b, wid, links[lid].word) for lid, a, b, tags, wid in graph.links})
    tile = xac_tile.TileInput(dict(graph.nodes), links, border, forbidden=forbidden)
    return NewTile(tile, info, dict(graph.border))


# -- level 2 ---------------------------------------------------------------------------------

LEVEL2_CLEAR = 0x1000 | 0x10000 | 0x20000 | 0x40000000 | 0x20000000
LEVEL2_SET = 0x4800


def level_border(tile, level: int) -> set:
    """Border nodes that also exist at ``level`` (their tail has a slot for it)."""
    at = 2 * level - 1
    return {n for n, tail in tile.border.items() if tail[at] or tail[at + 1] & 0x7FFF}


def level2_border(tile) -> set:
    return level_border(tile, 2)


def level_selection(tile, tables, level: int = 2, within: Optional[set] = None) -> tuple:
    """(transit links, runs, kept nodes, graph) of the new tile's network at ``level``:
    the through routes between the border nodes of that level. Level 4 leaves out the
    alternatives for route options (docs/XAC-ROUTING.md). ``within``: the links of the
    level below; the search runs on those, so the levels stay nested."""
    from . import higher_levels as hl
    graph = xac_tile.routing_graph(tile)
    if within is not None:
        graph = hl.restricted(graph, within)
    graph.border = level_border(tile, level)
    transit = hl.transit_links(graph, tables, hl.ALL_LEVELS, (hl.is_tunnel,) if level < 4 else ())
    runs = hl.merged_links(graph, transit)
    kept = hl.kept_nodes(graph, transit) | {n for n in graph.border if n in graph.at}
    return transit, runs, kept, graph


def level2_selection(tile, tables) -> tuple:
    return level_selection(tile, tables, 2)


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


def level2_tile(tile, runs, graph, tables, old_level2, dictionary) -> tuple:
    """Vector block payload and LLinks of the new level-2 tile. ``old_level2``: the old
    ``_2`` member's decoded map and raw block (for the header and the border tails)."""
    from .local_records import (SPEED_KMH, SPEED_LIMITS, WIDE_CONTROL, GLink, Graph, encode_base4,
                                short_records, wide_records, wide_words)
    from .quantity_codec import decode_base4
    from .attributes import AttributeDictionary  # noqa: F401
    old_decoded, old_raw = old_level2
    pos = {p.recordOffset: i for i, p in enumerate(old_decoded.points)}
    old_tails = {}
    for r in old_decoded.records:
        if r.pointIndex is not None:
            t = _old_tail(r)
            if t:
                p = old_decoded.points[r.pointIndex]
                old_tails[(p.x, p.y)] = t
    nodes, links, cache, payloads, glinks = {}, {}, {}, {}, {}
    for i, run in enumerate(runs):
        (s, se), (t, te) = run[0], run[-1]
        a = graph.links[s].node(se)
        b = graph.links[t].node(1 - te)
        w = tile.links[s].word if se == 0 else _flip(tile.links[s].word)
        # speed of the run: mean speed over its links
        total = sum(graph.length(l) for l, _ in run) or 1.0
        hours = sum(graph.length(l) / SPEED_KMH[(tile.links[l].word >> 5) & 7] for l, _ in run)
        mean = total / hours if hours else SPEED_KMH[(w >> 5) & 7]
        speed = next((k for k, lim in enumerate(SPEED_LIMITS) if mean > lim), 7)
        w = ((w & ~LEVEL2_CLEAR) | LEVEL2_SET) & ~0xE0 | (speed << 5)
        cost = run_cost(graph, tables, tile, run)
        index, extra = xac_tile.attribute_entry(w, dictionary, cache)
        suffix = [encode_base4(int(round(total))), encode_base4(int(cost))]
        payloads[i] = xv.LinkPayload(0, None, index, list(extra), [], suffix)
        glinks[i] = GLink(i, a, b, w, (), (decode_base4(suffix[0]), decode_base4(suffix[1])))
        for n in (a, b):
            if n not in nodes:
                x, y = tile.nodes[n]
                nodes[n] = xv.LNode(n, x, y, [], tail=list(old_tails.get((x, y), [])))
        nodes[a].links.append(("fwd", i))
        nodes[b].links.append(("rev", i))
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
    present = {(v.x, v.y) for v in nodes.values()}
    for (x, y), tail in old_tails.items():
        if (x, y) not in present:
            nodes[("border2", x, y)] = xv.LNode(("border2", x, y), x, y, [], tail=list(tail))
    order = xac_tile.curve_order({n: (v.x, v.y) for n, v in nodes.items()})
    blk = xv.LBlock(old_raw[:56], [order[i:i + xac_tile.GROUP_NODES] for i in range(0, len(order), xac_tile.GROUP_NODES)])
    xs = [v.x for v in nodes.values()]
    ys = [v.y for v in nodes.values()]
    ox, oy = min(xs) + (max(xs) - min(xs) + 1) // 2, min(ys) + (max(ys) - min(ys) + 1) // 2
    for v in nodes.values():
        v.extended = not (-16384 <= v.x - ox < 16384 and -32768 <= v.y - oy < 32768)
    from .turn_restrictions import encode
    per_node = {}
    for n, f, t in forbidden2:
        here = [i for _, i in nodes[n].links]
        if here.count(f) == 1 and here.count(t) == 1:
            per_node.setdefault(n, []).append((here.index(f), here.index(t)))
    for n, turns in per_node.items():
        nodes[n].extended = True
        nodes[n].flags, nodes[n].metadata = encode(turns)
    addresses: dict = {}
    payload = xv.layout_blocks([blk], nodes, links, addresses=addresses, share=True)[0]
    return payload, addresses, nodes, links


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


def build(disc, tile: str, osm, sides, include=None, report: Optional[dict] = None,
          simplify_m: Optional[float] = None, spare: Optional[list] = None) -> dict:
    """New member bytes for the tile from OSM and for the members that refer to it.
    ``include`` (highway values) and ``simplify_m`` (shape tolerance) trade detail for size
    when the OSM roads don't fit the tile's blocks. ``spare``: block numbers no tile uses
    (``subset.spare_blocks``); a tile that needs more blocks than the original takes them
    for its extra blocks and names them in ``report["blocks_added"]``. Those numbers are
    out of sequence: the result is complete only after ``subset.builder(...,
    replaced=result, extra={(tile number, 1): report["blocks_added"]})`` has renumbered
    the disc."""
    from .attributes import AttributeDictionary
    from .costs import CostTables
    from .geometry import GeometryDecoder
    from .names import NameDecoder
    from .pois import PoiDecoder
    from .model_osm import normalize_name
    from . import xac_refs
    from .xac_relayout import block_ids, neighbours
    members = {m.name: m for m in disc.members}
    m1, m2 = members[tile + "_1.xac"], members[tile + "_2.xac"]
    dictionary = AttributeDictionary.decode(disc).words
    tables = CostTables.decode(disc)
    report = report if report is not None else {}

    # roads, level-2 selection, blocks
    nt = new_tile_input(disc, m1.name, osm, sides, include=include, simplify_m=simplify_m)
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
    selection, within = {}, None        # level -> (transit links, runs, kept nodes, graph)
    for level in [2] + sorted(units):
        selection[level] = level_selection(nt.tile, tables, level, within)
        within = selection[level][0]
    transit, runs, kept, graph = selection[2]
    bands = block_bands(nt.tile, {lv: (s[0], level_border(nt.tile, lv)) for lv, s in selection.items()})
    banding = {}
    payloads, addr = xac_tile.build_blocks(nt.tile, [v[20:76] for v in old_vec], dictionary, tables,
                                           bands=bands, layout=banding, spare=spare)
    ends = banding["bounds"]            # block ordinal after each of the seven bands
    cuts, subs = [ends[1], ends[2], ends[4], ends[5]], [ends[0], ends[3]]
    report.update(nodes=len(nt.tile.nodes), links=len(nt.tile.links), inherited=sum(1 for i in nt.link_info.values() if i["old"]),
                  turn_restrictions=len(nt.tile.forbidden),
                  level2_links=len(runs), blocks=[len(p) for p in payloads], band_ends=ends,
                  band_bytes=banding["sizes"], level_links={lv: len(s[1]) for lv, s in selection.items()})
    report["tile_number"], report["blocks_added"] = number, banding["added"]

    old = GeometryDecoder.decode(disc, m1)
    old_secs = disc.inspect(m1).sections
    old_vo = [s.offset for s in old_secs if s.name == "VEKTORBLOCK"]
    link_of = {lid: v for (k, lid), v in addr.items() if k == "L" and isinstance(v, tuple)}
    node_of = {nid: v for (k, nid), v in addr.items() if k == "N" and isinstance(v, tuple)}
    new_from_old = collections.defaultdict(list)
    for lid, i in nt.link_info.items():
        if i["old"]:
            new_from_old[i["old"][0]].append(lid)
    pts = {n: xy for n, xy in nt.tile.nodes.items()}

    def nearest_link(x, y, candidates=None):
        best = None
        for lid in (candidates or nt.tile.links):
            l = nt.tile.links[lid]
            (ax, ay), (bx, by) = pts[l.a], pts[l.b]
            dx, dy = bx - ax, by - ay
            L = dx * dx + dy * dy
            t = 0 if L == 0 else max(0, min(1, ((x - ax) * dx + (y - ay) * dy) / L))
            d = (ax + t * dx - x) ** 2 + (ay + t * dy - y) ** 2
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
    ze_sec = next(s for s in old_secs if s.name == "ZE-NAMEN")
    ze = disc.read(m1.offset + ze_sec.offset, ze_sec.size)
    texts = NameDecoder.street_names_by_id(ze[20:], ze_sec)
    by_text = {}
    for nid, t in texts.items():
        if t.get("text"):
            by_text.setdefault(normalize_name(t["text"]), nid)
    from . import street_names as sn
    link_names = {}
    wanted = {}                         # new disc text -> links that carry it
    new_norm = {}                       # normalized OSM name -> new disc text
    for lid, i in nt.link_info.items():
        names = list(i["names"])
        if not names and i["tags"] and i["tags"].get("name"):
            nid = by_text.get(normalize_name(i["tags"]["name"]))
            if nid is not None:
                names = [nid]
            else:
                wanted.setdefault(sn.disc_text(i["tags"]["name"]), []).append(lid)
                new_norm[normalize_name(i["tags"]["name"])] = sn.disc_text(i["tags"]["name"])
        link_names[lid] = names
    # names that are new: catalog row, trailer and MMI parent copied from the nearest old
    # link that has a name; numbered after the old ones here, sorted in at the end
    from . import name_order
    mmi_sec = next(s for s in old_secs if s.name == "ZE-NAMEN-MMI")
    mmi = disc.read(m1.offset + mmi_sec.offset, mmi_sec.size)
    old_recs = name_order.read_parents(mmi[20:], name_order.read_names(ze[20:]))
    named_old = [(e, e.nameIDs[0]) for e in old.edges if e.nameIDs]
    additions = []
    for text in sorted(wanted):
        lid = wanted[text][0]
        (ax, ay), (bx, by) = pts[nt.tile.links[lid].a], pts[nt.tile.links[lid].b]
        x, y = (ax + bx) // 2, (ay + by) // 2
        near = min(named_old, key=lambda en: (old_xy[en[0].recordOffset][0] - x) ** 2 * 1.25
                   + (old_xy[en[0].recordOffset][1] - y) ** 2)[1] if named_old else 0
        additions.append(name_order.NameRecord(text, old_recs[near].row, False, None, old_recs[near].trailer,
                                               old_recs[near].parent))
    first_new = len(old_recs)
    for k, text in enumerate(sorted(wanted)):
        for lid in wanted[text]:
            link_names[lid] = [first_new + k]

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
            new = [lid for lid in new_from_old.get(ro, ()) if name in link_names[lid]]
            if not new and ro in old_xy:
                lid = nearest_link(*old_xy[ro], street_links.get(name))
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
    hn_sec = next(s for s in old_secs if s.name == "HAUSNUMMERN")
    new_hn = xac_refs.rebuild_house_numbers(disc.read(m1.offset + hn_sec.offset, hn_sec.size), chain_fn)
    new_hn = xac_refs.extend_house_numbers(new_hn, len(additions))

    # house numbers from OSM that the street's record does not have yet
    from . import osm_house_numbers as ohn
    from .core import Section
    from .housenumbers import HouseNumberDecoder
    name_ids = dict(by_text)
    for k, text in enumerate(sorted(wanted)):
        for norm, t in new_norm.items():
            if t == text:
                name_ids.setdefault(norm, first_new + k)
    placed, unplaced = ohn.place(ohn.address_points(osm), pts, {lid: (l.a, l.b) for lid, l in nt.tile.links.items()},
                                 street_links, lambda s: name_ids.get(normalize_name(s)))
    have = HouseNumberDecoder.decode(new_hn, Section("HAUSNUMMERN", 0, len(new_hn), 5, 0))["streets"]
    per_street = collections.defaultdict(list)
    added = 0
    for (nid, lid), sides_ in sorted(placed.items(), key=lambda kv: (kv[0][0], link_of[kv[0][1]])):
        known = ohn.covered(have.get(nid, ()))
        left, right = sides_["L"] - known, sides_["R"] - known
        if left or right:
            per_street[nid].append((left, right, link_of[lid]))
            added += len(left) + len(right)
    extra, sides_added = {}, 0
    for nid, items in per_street.items():
        extra[nid], s = ohn.encode_street(items)
        sides_added += s
    new_hn = ohn.append_groups(new_hn, extra, sides_added)
    report.update(osm_house_numbers=sum(len(s["L"]) + len(s["R"]) for s in placed.values()),
                  house_numbers_added=added, house_numbers_unplaced=unplaced)

    # every name in search order: renumber names, tags, parents, search trees, the
    # auxiliary table, house-number records, links and POI cities (name_order)
    all_recs = old_recs + additions
    perm = name_order.order(all_recs)
    recs = name_order.renumber(all_recs, perm)
    tile_number = unpack_from(">H", old1[0][1], 76)[0]
    by_block = collections.defaultdict(lambda: collections.defaultdict(list))
    for lid, names in link_names.items():
        for nid in names:
            bi, off = link_ref(lid)
            by_block[bi][perm[nid]].append(off)
    report["named_links"] = sum(1 for v in link_names.values() if v)
    report["new_names"] = len(additions)
    new_ze = _frame("ZE-NAMEN", xac_refs.rebuild_names(name_order.write_names(ze[20:], recs), by_block))
    new_mmi = _frame("ZE-NAMEN-MMI", name_order.write_mmi(mmi[20:], recs, name_order.catalog(ze[20:]), perm,
                                                          tile_number))
    new_hn = name_order.reorder_house_numbers(new_hn, perm)

    # POIs: nearest of the new links on the old one, else the nearest link
    po_sec = next(s for s in old_secs if s.name == "LOCAL POIS")
    po = disc.read(m1.offset + po_sec.offset, po_sec.size)
    pois = PoiDecoder.decode(po[20:])

    def poi_fn(i, k, block, off):
        ro = old_vo[block] + off if block < len(old_vo) else None
        p = pois[i]
        lid = nearest_link(p["x"], p["y"], new_from_old.get(ro) or None)
        return link_ref(lid)
    new_po = _frame("LOCAL POIS", xac_refs.rebuild_pois(po[20:], poi_fn, lambda c: perm[c]))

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
            sections.append((name, new_po))
        else:
            sections.append((name, data))
    _, layout = _assemble(sections)
    header = bytearray(_patch_header(old1[0][1], payloads, layout, cuts, subs))
    pack_into(">I", header, 144, len(texts) + len(additions))
    pack_into(">I", header, 148, unpack_from(">I", new_hn, 36)[0])     # mirrors HAUSNUMMERN +36
    sections[0] = ("XAC HEADER", bytes(header))
    new1, layout1 = _assemble(sections)

    # level 2
    old2 = _sections_of(disc, m2)
    g2 = GeometryDecoder.decode(disc, m2)
    raw2 = next(d for n, d in old2 if n == "VEKTORBLOCK")[20:]
    back = xac_tile.read_back(payloads, dictionary)
    offs = [o for n, o, s in layout1 if n == "VEKTORBLOCK"]
    back = _read_back_at(payloads, dictionary, offs)
    address_of = {lid: offs[bi] + 2 * w for lid, (bi, w) in link_of.items()}
    pay2, addr2, nodes2, links2 = level2_tile(nt.tile, runs, graph, tables, (g2, raw2), dictionary)
    lists = ((ends[2], ends[5]), [unpack_from(">4i", p, 4) for p in payloads])
    refs = encode_references(runs, addr2, back, offs, address_of, *lists)
    records = unpack_from(">I", refs, 36)[0]
    sections2 = []
    for name, data in old2:
        if name == "VEKTORBLOCK":
            sections2.append((name, _frame("VEKTORBLOCK", pay2)))
        elif name == "LAYER 1 VERWEISE":
            sections2.append((name, refs))
        else:
            sections2.append((name, data))
    _, layout2 = _assemble(sections2)
    sections2[0] = ("XAC HEADER", _patch_header(old2[0][1], [pay2], layout2, refs_records=records))
    new2, layout2 = _assemble(sections2)
    out = {m1.name: new1, m2.name: new2}

    # neighbours' border tails: old border node addresses -> new ones, at both levels
    ids1, ids2 = block_ids(disc, m1), block_ids(disc, m2)
    new_ids1 = ids1 + banding["added"]
    remap1 = {("N", (old_vo.index(old.points[old.points.index(p)].sectionOffset), (key - p.sectionOffset) // 2)):
              node_of[n] for n, key in nt.old_of_border.items()
              for p in [next(q for q in old.points if q.recordOffset == key)]}
    pos2 = {(p.x, p.y): p for p in g2.points}
    vo2 = [s.offset for s in disc.inspect(m2).sections if s.name == "VEKTORBLOCK"]
    remap2 = {}
    for nid, v in addr2.items():
        if nid[0] == "N" and isinstance(v, tuple):
            n = nodes2[nid[1]]
            p = pos2.get((n.x, n.y))
            if p is not None and n.tail:
                remap2[("N", (vo2.index(p.sectionOffset), (p.recordOffset - p.sectionOffset) // 2))] = v
    report["border_level1"], report["border_level2"] = len(remap1), len(remap2)

    # levels 3 and 4: the tile's units in the region containers, built like level 2
    higher = []                         # (block ids, border remap) per level
    for level, unit in sorted(units.items()):
        old_raw = unit["block"][20:]
        old_dec = GeometryDecoder.block(old_raw, section_offset=0)
        _, lruns, _, lgraph = selection[level]
        pay, laddr, lnodes, _ = level2_tile(nt.tile, lruns, lgraph, tables, (old_dec, old_raw), dictionary)
        demand(len(pay) < 0x8000, "Level-%d block too large" % level)
        unit["new"] = _frame("VEKTORBLOCK", pay)
        unit["refs"] = encode_references(lruns, laddr, back, offs, address_of, *lists)
        unit["box"] = unpack_from(">4i", pay, 4)
        old_at = {(q.x, q.y): q for q in old_dec.points}
        remap = {}
        for nid, v in laddr.items():
            if nid[0] == "N" and isinstance(v, tuple):
                n = lnodes[nid[1]]
                q = old_at.get((n.x, n.y))
                if q is not None and n.tail:
                    remap[("N", (0, (q.recordOffset - q.sectionOffset) // 2))] = v
        higher.append(([unit["id"]], remap))
        report["border_level%d" % level] = len(remap)
    for m in neighbours(disc, m1, ids1 + ids2 + [i for ids, _ in higher for i in ids]):
        rep = {}
        for s in disc.inspect(m).sections:
            if s.name == "VEKTORBLOCK":
                raw = disc.read(m.offset + s.offset, s.size)
                new = xac_refs.remap_border_tails(raw[20:], ids1, remap1, new_ids1)
                new = xac_refs.remap_border_tails(new, ids2, remap2)
                for ids, remap in higher:
                    new = xac_refs.remap_border_tails(new, ids, remap)
                if new != raw[20:]:
                    rep[s.offset] = raw[:20] + new
            elif s.name == "ZE-NAMEN-MMI":
                # the same street in our tile, by our (renumbered) name ID
                raw = disc.read(m.offset + s.offset, s.size)
                new = name_order.remap_neighbour_mmi(raw[20:], tile_number, perm)
                if new != raw[20:]:
                    rep[s.offset] = raw[:20] + new
                    report["neighbour_name_refs"] = report.get("neighbour_name_refs", 0) + 1
        if rep:
            from .xac_relayout import _rebuild
            out[m.name] = _rebuild(disc, m, rep)

    # global POIs pointing into the tile: nearest new link (same widths)
    for m in disc.members:
        if not m.name.endswith(".poi"):
            continue
        for s in disc.inspect(m).sections:
            if s.name != "GLOBAL POIS":
                continue
            raw = disc.read(m.offset + s.offset, s.size)
            payload = raw[20:]
            gp = PoiDecoder.decode(payload, global_references=True)
            new = bytearray(payload)
            changed = False
            positions = xac_refs._poi_reference_positions(payload, True)
            k = 0
            for p in gp:
                refs_here = [p] + list((p["referenceExtension"] or {}).get("references", []))
                for r in refs_here:
                    at, pw, ow = positions[k]
                    k += 1
                    if r["linkPrefix"] in ids1:
                        bi, off = link_ref(nearest_link(p["x"], p["y"]))
                        demand(off < 1 << (8 * ow), "Global POI offset does not fit")
                        new[at:at + pw] = new_ids1[bi].to_bytes(pw, "big")
                        new[at + pw:at + pw + ow] = off.to_bytes(ow, "big")
                        changed = True
            if changed:
                from .xac_relayout import _rebuild
                out[m.name] = _rebuild(disc, m, {s.offset: raw[:20] + bytes(new)})

    # the level-3/4 containers: our unit, after the neighbours' units in them were patched
    for level, unit in units.items():
        for name in unit["b"]:
            raw = out.get(name) or disc.read(members[name].offset, members[name].size)
            out[name] = replace_unit(raw, number, True, unit["new"])
        v = members[unit["v"]]
        out[v.name] = replace_unit(disc.read(v.offset, v.size), number, False, unit["refs"])

    # ED722.xah: the tile row and the level rows
    xah = _patch_xah(disc, members["ED722.xah"], old1[0][1], new1, layout1, new2, layout2, refs)
    out["ED722.xah"] = _patch_xah_units(disc, members["ED722.xah"], xah, number, units)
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
        pack_into(">2I", data, row + off, *where[name])
    pack_into(">2I", data, row + 68, *unpack_from(">2I", h1, 164))
    for level, (new, layout) in ((1, (new1, layout1)), (2, (new2, layout2))):
        s = secs["XAC-STRUKTUR L%d" % level]
        r = s.offset + 24 + 44 * tile_number
        h = new[:196]
        demand(unpack_from(">H", data, r + 18)[0] == unpack_from(">I", h, 108)[0], "Layer row of another tile")
        pack_into(">4i", data, r, *unpack_from(">4i", h, 84))
        pack_into(">H", data, r + 16, unpack_from(">I", h, 112)[0])       # block count
        pack_into(">2I", data, r + 20, *unpack_from(">2I", h, 116))
        if level == 2:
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
    Returns {level: {"paths", "links", "blocks 01", "blocks 10"}} and the band ends."""
    from .attributes import AttributeDictionary
    from .geometry import GeometryDecoder
    from . import higher_levels as hl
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
    units[2] = (next(d for n, d in s2 if n == "VEKTORBLOCK")[20:], next(d for n, d in s2 if n == "LAYER 1 VERWEISE"))
    for level in (3, 4):
        if table.rows[(number, level)][0]:
            parts = []
            for ext, b in ((".b", True), (".v", False)):
                m = members["ED722_%d_%d%s" % (table.region[number], level, ext)]
                raw = view.read(m.offset, m.size)
                _, off, size = unit_entry(raw, number, b)
                parts.append(raw[off:off + size])
            units[level] = (parts[0][20:], parts[1])
            if level == 4:
                m = members["ED722_4.b"]
                raw = view.read(m.offset, m.size)
                _, off, size = unit_entry(raw, number, True)
                demand(raw[off:off + size] == parts[0], "ED722_4.b holds another level-4 block")
    out = {"cutoffs": (cuts, subs)}
    for level, (payload, refs) in units.items():
        back = _read_back_at([payload], dictionary, [0])
        edges = {e.recordOffset: e for e in back.edges}
        stats = collections.Counter()
        paths = hl.read_references(refs)
        demand(len(paths) == len(edges), "Level %d: %d paths for %d links" % (level, len(paths), len(edges)))
        for p in paths:
            e = edges[p.descriptor]
            run = index.expand_path(p)
            first, last = index.edges[run[0][0]], index.edges[run[-1][0]]
            a = g1.points[first.from_ if run[0][1] else first.to]
            b = g1.points[last.to if run[-1][1] else last.from_]
            ha, hb = back.points[e.from_], back.points[e.to]
            demand((a.x, a.y, b.x, b.y) == (ha.x, ha.y, hb.x, hb.y), "Level %d path does not join its link's nodes" % level)
            for ro, _ in run:
                demand(block_of(ro) < cuts[1], "Level %d link outside the first bands" % level)
            for kind, blk in p.block_lists:
                demand(blk < (cuts[1] if kind == 1 else cuts[3]), "Block list names a block outside its band")
                stats["blocks %02d" % (1 if kind == 1 else 10)] += 1
            stats["paths"] += 1
            stats["links"] += len(run)
        out[level] = dict(stats)
    return out


def tile_sides(disc, tile: str):
    """``osm_tile.Sides`` for a tile: its own road nodes against those of the neighbouring
    detailed tiles (border nodes, which both share, left out)."""
    from .geometry import GeometryDecoder
    from .osm_tile import Sides
    from .xac_relayout import block_ids, neighbours
    members = {m.name: m for m in disc.members}
    m1 = members[tile + "_1.xac"]
    g = GeometryDecoder.decode(disc, m1)
    pos = {p.recordOffset: p for p in g.points}
    border = {(pos[b.recordOffset].x, pos[b.recordOffset].y) for b in g.boundaryNodes}
    outside = []
    for m in neighbours(disc, m1, block_ids(disc, m1)):
        if m.name.endswith("_1.xac"):
            outside += [(p.x, p.y) for p in GeometryDecoder.decode(disc, m).points if (p.x, p.y) not in border]
    return Sides([(p.x, p.y) for p in g.points if (p.x, p.y) not in border], outside)
