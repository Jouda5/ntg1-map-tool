"""Build the vector blocks of a detailed tile from a road graph (ROADMAP M5).

Input is a ``local_records.Graph`` in native coordinates (``nodes``) plus the
attribute words of its links; output is the tile's VEKTORBLOCK payloads with
the routing records of ``local_records`` in the link payloads. The layout
rules come from ``xac_vector`` (checked byte for byte on the disc):

* nodes are put in space-filling-curve order and cut into the requested
  number of blocks (a replaced tile keeps its block count, because block
  numbers run through the whole disc) and into groups of up to
  ``GROUP_NODES`` nodes;
* a link's forward entry is at its "from" node, the reverse entry at its
  "to" node; coordinates are compact where they fit, else extended;
* the attribute word is taken from the ``ATTRIBUTE`` dictionary, with
  override words when the dictionary has no exact entry (entry 2047 takes
  any word);
* each link end gets its wide and short records; a payload's local mode
  says which ends have records.

Not done here: names, house numbers, POIs and the higher levels, which refer
to link addresses (``remap`` gives old -> new link addresses for a rebuild).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .core import demand
from .costs import CostTables
from .local_records import Graph, short_records, wide_records, wide_words, WIDE_CONTROL
from . import xac_vector as xv

GROUP_NODES = 64
BLOCK_BYTES = 30000          # target size; the format allows 32 KB


@dataclass
class TileLink:
    id: object
    a: object
    b: object
    word: int                       # expanded attribute word (bits 31 and 15 clear)
    pair: tuple = ()                # pair words when bit 30 is set
    lst: tuple = ()                 # list words when bit 29 is set (raw, with bit 14 chaining)


@dataclass
class TileInput:
    nodes: dict                     # id -> (x, y) native
    links: dict                     # id -> TileLink
    border: dict = field(default_factory=dict)      # node id -> boundary tail words (9 words)
    metadata: dict = field(default_factory=dict)    # node id -> (flags, metadata words), extended nodes
    order: Optional[list] = None    # node order; default: space-filling curve


def attribute_entry(word: int, dictionary: list, cache: Optional[dict] = None) -> tuple:
    """(dictionary index, override words) that expand to ``word``."""
    demand(word & 0x80008000 == 0, "Bits 31 and 15 of an attribute word are always clear")
    if cache is None:
        cache = {}
    if not cache:
        for i, w in enumerate(dictionary):
            cache.setdefault(("exact", w), i)
            if w & 0x80000000 and not w & 0x8000:
                cache.setdefault(("low", w & 0xFFFF), i)
            if w & 0x8000 and not w & 0x80000000:
                cache.setdefault(("high", w & 0xFFFF0000), i)
            if w & 0x80008000 == 0x80008000:
                cache.setdefault(("both",), i)
    if ("exact", word) in cache:
        return cache[("exact", word)], []
    if ("high", word & 0xFFFF0000) in cache:
        return cache[("high", word & 0xFFFF0000)], [word & 0x7FFF]
    if ("low", word & 0xFFFF) in cache:
        return cache[("low", word & 0xFFFF)], [(word >> 16) & 0x7FFF]
    demand(("both",) in cache, "No dictionary entry can express the attribute word")
    return cache[("both",)], [(word >> 16) & 0x7FFF, word & 0x7FFF]


def _hilbert(x: int, y: int, order: int = 16) -> int:
    d, s = 0, 1 << (order - 1)
    while s:
        rx, ry = (x & s) > 0, (y & s) > 0
        d += s * s * ((3 * rx) ^ ry)
        if not ry:
            if rx:
                x, y = s - 1 - x, s - 1 - y
            x, y = y, x
        s >>= 1
    return d


def curve_order(nodes: dict) -> list:
    xs = [p[0] for p in nodes.values()]
    ys = [p[1] for p in nodes.values()]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1)
    scale = 65535 / span
    return sorted(nodes, key=lambda n: _hilbert(int((nodes[n][0] - min(xs)) * scale),
                                                int((nodes[n][1] - min(ys)) * scale)))


def routing_graph(tile: TileInput) -> Graph:
    """``local_records.Graph`` in metres for the record rules."""
    from math import cos, radians
    from .local_records import GLink
    lat0 = next(iter(tile.nodes.values()))[1] * 0.000009
    k = 111195.0
    xy = {n: (x / 72000.0 * k * cos(radians(lat0)), y * 0.000009 * k) for n, (x, y) in tile.nodes.items()}
    links = {i: GLink(i, l.a, l.b, l.word, tuple(l.pair)) for i, l in tile.links.items()}
    return Graph(links, xy, set(tile.border))


def tail_records(tile: TileInput, tables: CostTables) -> dict:
    """{(link id, end): [(control, extra words, target link id, target low bit)]}, ends 0 from / 1 to,
    wide records first by level, then short records."""
    graph = routing_graph(tile)
    out = {}
    for r in wide_records(graph):
        out.setdefault((r.source, r.source_end), []).append(
            (WIDE_CONTROL, wide_words(graph, tables, r), r.target, 1 - r.target_end))
    for r in short_records(graph):
        out.setdefault((r.source, r.source_end), []).append((r.control, [], r.target, 1 - r.target_end))
    return out


def build_blocks(tile: TileInput, headers: list, dictionary: list, tables: CostTables,
                 records: bool = True) -> tuple:
    """Vector block payloads for ``tile`` with one block per entry of ``headers`` (56-byte
    templates: block numbers and tile constants are kept, the rest is computed).
    Returns (payloads, addresses) where addresses maps ("N", node id) and ("L", link id)
    to (block ordinal, word address)."""
    order = tile.order or curve_order(tile.nodes)
    cache: dict = {}
    entry = {i: attribute_entry(l.word, dictionary, cache) for i, l in tile.links.items()}
    tails = tail_records(tile, tables) if records else {}

    lnodes = {n: xv.LNode(n, x, y, []) for n, (x, y) in tile.nodes.items()}
    for i, l in tile.links.items():
        lnodes[l.a].links.append(("fwd", i))
        lnodes[l.b].links.append(("rev", i))
    for n, words in tile.border.items():
        lnodes[n].tail = list(words)
    for n, (flags, meta) in tile.metadata.items():
        lnodes[n].extended, lnodes[n].flags, lnodes[n].metadata = True, flags, list(meta)

    llinks = {}
    for i, l in tile.links.items():
        index, overrides = entry[i]
        extra = overrides + [w & 0x7FFF for w in l.pair] + [w & 0x7FFF for w in l.lst]
        to_group, from_group = tails.get((i, 1), []), tails.get((i, 0), [])
        mode = (1 if from_group else 0) | (2 if to_group else 0)
        payload = xv.LinkPayload(mode, None, index, extra, to_group + from_group)
        llinks[i] = xv.LLink(i, l.a, l.b, _payload(i, payload, l.b))

    # cut the curve order into blocks of about equal size, then groups
    sizes = {n: _estimate(lnodes[n], llinks, tile) for n in order}
    total = sum(sizes.values())
    k = len(headers)
    demand(total / k < BLOCK_BYTES, "Too much data for %d blocks" % k)
    blocks, cur, acc, target = [[]], 0, 0, total / k
    for n in order:
        if acc + sizes[n] > target * (len(blocks)) and len(blocks) < k and blocks[-1]:
            blocks.append([])
        blocks[-1].append(n)
        acc += sizes[n]
    while len(blocks) < k:
        demand(len(blocks[-1]) > 1, "Not enough nodes for the block count")
        blocks.insert(len(blocks) - 1, [blocks[-1].pop(0)])
    lblocks = [xv.LBlock(h, [b[i:i + GROUP_NODES] for i in range(0, len(b), GROUP_NODES)])
               for h, b in zip(headers, blocks)]
    for blk in lblocks:                 # extended coordinates where compact ones do not fit
        members = [lnodes[n] for g in blk.groups for n in g]
        xs, ys = [n.x for n in members], [n.y for n in members]
        ox, oy = min(xs) + (max(xs) - min(xs) + 1) // 2, min(ys) + (max(ys) - min(ys) + 1) // 2
        for n in members:
            if not (-16384 <= n.x - ox < 16384 and -32768 <= n.y - oy < 32768):
                n.extended = True
    addresses: dict = {}
    payloads = xv.layout_blocks(lblocks, lnodes, llinks, addresses=addresses)
    return payloads, addresses


def _estimate(node: xv.LNode, links: dict, tile: TileInput) -> int:
    size = 2 * (3 + len(node.metadata) + len(node.tail) + 1)
    for kind, i in node.links:
        if kind == "fwd":
            p = links[i].payload.p
            size += 2 * (3 + len(p.extra) + sum(2 + len(x) + 1 for _, x, _, _ in p.tail))
        else:
            size += 4
    return size


class _payload:
    def __init__(self, lid, p: xv.LinkPayload, target):
        self.lid, self.p, self.target = lid, p, target

    def __call__(self, addr):
        return self.p.words(self.lid, addr, addr[("N", self.target)][0])


def read_back(payloads: list, dictionary: list):
    """Decode generated payloads with the normal readers (as one tile)."""
    from .attributes import AttributeDecoder
    from .geometry import DecodedMap, GeometryDecoder, MapEdge, MapRecord
    out = DecodedMap()
    offsets, at = [], 196
    for p in payloads:
        offsets.append(at)
        at += 20 + len(p)
    for off, p in zip(offsets, payloads):
        part = GeometryDecoder.block(p, section_offset=off)
        base = len(out.points)
        out.points.extend(part.points)
        for r in part.records:
            out.records.append(MapRecord(r.nodeIndex, r.sectionOffset, r.recordOffset, r.coordinateWords,
                                         r.words, (r.pointIndex + base) if r.pointIndex is not None else None))
        out.boundaryNodes.extend(part.boundaryNodes)
        out.notes.extend(part.notes)
        out.declaredNodes += part.declaredNodes
        out.declaredLinks += part.declaredLinks
    GeometryDecoder.topology(out, offsets)
    AttributeDecoder.attach(out, dictionary, detailed_block_offsets=offsets)
    return out
