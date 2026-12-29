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
from struct import pack
from typing import Optional

from .core import InvalidError, demand
from .costs import CostTables
from .local_records import Graph, short_records, wide_records, wide_words, WIDE_CONTROL
from . import xac_vector as xv
from .attribute_encode import pair_for_class

GROUP_NODES = 64
BLOCK_BYTES = 30000          # target size; the format allows 32 KB
BLOCK_LESS = (0, 2000, 4000, 6000)       # bytes below the target, tried in turn when a block comes out over 32 KB
BLOCK_STEP = 500             # ... and the sizes between two of them, where the tile has not the blocks for the lower
MAX_TILE_BLOCKS = 34         # the largest tile of the disc (block lists step by up to 63)


class TooMuchData(InvalidError):
    """A tile's roads do not fit the blocks it may have (``MAX_TILE_BLOCKS`` at most)."""


# With slots: a country's tiles hold millions of links, and each one's own dict was a third
# of what the main process keeps of a tile for the searches over the group (Germany's 416
# split tiles: about 12 MB each, Dec 16).
@dataclass(slots=True)
class TileLink:
    id: object
    a: object
    b: object
    word: int                       # expanded attribute word (bits 31 and 15 clear)
    pair: tuple = ()                # pair words when bit 30 is set
    lst: tuple = ()                 # list words when bit 29 is set (raw, with bit 14 chaining)

    def __getstate__(self):
        return (self.id, self.a, self.b, self.word, self.pair, self.lst)

    def __setstate__(self, state):
        if isinstance(state, dict):         # a build cache's file from before the slots
            state = (state["id"], state["a"], state["b"], state["word"], state.get("pair", ()), state.get("lst", ()))
        self.id, self.a, self.b, self.word, self.pair, self.lst = state


@dataclass
class TileInput:
    nodes: dict                     # id -> (x, y) native
    links: dict                     # id -> TileLink
    border: dict = field(default_factory=dict)      # node id -> boundary tail words (9 words)
    metadata: dict = field(default_factory=dict)    # node id -> (flags, metadata words), extended nodes
    forbidden: set = field(default_factory=set)     # turn restrictions: (node, from link, to link)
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
    x0, y0 = min(xs), min(ys)
    span = max(max(xs) - x0, max(ys) - y0, 1)
    scale = 65535 / span
    return sorted(nodes, key=lambda n: _hilbert(int((nodes[n][0] - x0) * scale),
                                                int((nodes[n][1] - y0) * scale)))


def routing_graph(tile: TileInput) -> Graph:
    """``local_records.Graph`` in metres for the record rules."""
    from math import cos, radians
    from .local_records import GLink
    lat0 = next(iter(tile.nodes.values()))[1] * 0.000009
    k = 111195.0
    xy = {n: (x / 72000.0 * k * cos(radians(lat0)), y * 0.000009 * k) for n, (x, y) in tile.nodes.items()}
    links = {i: GLink(i, l.a, l.b, l.word, tuple(l.pair)) for i, l in tile.links.items()}
    return Graph(links, xy, set(tile.border), set(tile.forbidden))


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


def allot_blocks(sizes: list, k: int, spare: int = 0, block_bytes: Optional[int] = None) -> list:
    """Blocks per band for bands of these byte sizes: every band gets what it needs at
    ``block_bytes`` a block. With fewer than ``k`` needed, the other blocks go to the
    fullest bands; with more, up to ``spare`` extra blocks are taken (a tile that grows)."""
    block_bytes = block_bytes or BLOCK_BYTES
    total = sum(sizes)
    need = [-(-s // block_bytes) if s else 0 for s in sizes]
    if sum(need) > k + spare:
        raise TooMuchData("Too much data for %d blocks (about %d bytes in %d bands, %d per block fit)"
                          % (k + spare, total, sum(1 for s in sizes if s), block_bytes))
    for _ in range(k - sum(need)):
        i = max((i for i in range(len(sizes)) if sizes[i]), key=lambda i: sizes[i] / need[i])
        need[i] += 1
    return need


def build_blocks(tile: TileInput, headers: list, dictionary: list, tables: CostTables,
                 records: bool = True, first: Optional[set] = None, bands: Optional[list] = None,
                 layout: Optional[dict] = None, spare: Optional[list] = None, shrink: bool = False,
                 sizes_only: bool = False):
    """Vector block payloads for ``tile`` with one block per entry of ``headers`` (56-byte
    templates: block numbers and tile constants are kept, the rest is computed).
    ``spare``: block numbers the tile may take when it needs more blocks than ``headers``
    (at most ``MAX_TILE_BLOCKS`` in all); ``layout["added"]`` receives the numbers taken.
    ``shrink``: use only as many blocks as the data needs (the first headers; a half of a
    split tile does not fill its parent's blocks).
    ``bands``: node sets in block order (docs/XAC-WRITER.md, "Block bands"); every band
    starts a new block and nodes in no band go last. ``first`` is the short form for one
    band before the rest. ``layout["bounds"]`` receives the block ordinal after each band.
    Returns (payloads, addresses) where addresses maps ("N", node id) and ("L", link id)
    to (block ordinal, word address); with ``sizes_only`` only the estimated bytes of each
    band (what ``allot_blocks`` takes), before anything is laid out."""
    order = tile.order or curve_order(tile.nodes)
    if bands is None:
        bands = [first] if first else []
    banded, seen = [], set()
    for b in bands:
        banded.append([n for n in order if n in b and n not in seen])
        seen.update(banded[-1])
    banded.append([n for n in order if n not in seen])
    order = [n for b in banded for n in b]
    cache: dict = {}
    entry = {i: attribute_entry(l.word, dictionary, cache) for i, l in tile.links.items()}
    tails = tail_records(tile, tables) if records else {}

    lnodes = {n: xv.LNode(n, x, y, []) for n, (x, y) in tile.nodes.items()}
    for i, l in tile.links.items():
        lnodes[l.a].links.append(("fwd", i))
        lnodes[l.b].links.append(("rev", i))
    for n, words in tile.border.items():
        lnodes[n].tail = list(words)
    if tile.forbidden:                  # turn restrictions, unless the node's words are given
        from .turn_restrictions import node_metadata
        for n, (flags, meta) in node_metadata(tile, tile.forbidden).items():
            if n not in tile.metadata:
                lnodes[n].extended, lnodes[n].flags, lnodes[n].metadata = True, flags, list(meta)
    for n, (flags, meta) in tile.metadata.items():
        lnodes[n].extended, lnodes[n].flags, lnodes[n].metadata = True, flags, list(meta)

    llinks = {}
    for i, l in tile.links.items():
        index, overrides = entry[i]
        pair = pair_for_class(l.word, tuple(l.pair))   # no minor-road flag on a main road
        extra = overrides + [w & 0x7FFF for w in pair] + [w & 0x7FFF for w in l.lst]
        to_group, from_group = tails.get((i, 1), []), tails.get((i, 0), [])
        mode = (1 if from_group else 0) | (2 if to_group else 0)
        payload = xv.LinkPayload(mode, None, index, extra, to_group + from_group)
        llinks[i] = xv.LLink(i, l.a, l.b, _payload(i, payload, l.b))

    # cut the curve order into blocks of about equal size, then groups
    sizes = {n: _estimate(lnodes[n], llinks, tile) for n in order}
    if sizes_only:
        return [sum(sizes[n] for n in b) for b in banded]
    def split(nodes, parts):
        out, acc, tot = [[]], 0, sum(sizes[n] for n in nodes)
        for n in nodes:
            if acc + sizes[n] > tot / parts * len(out) and len(out) < parts and out[-1]:
                out.append([])
            out[-1].append(n)
            acc += sizes[n]
        return out
    band_sizes = [sum(sizes[n] for n in b) for b in banded]
    given, plain = list(headers), {n: v.extended for n, v in lnodes.items()}
    # the sizes are estimates: where a block comes out over the format's 32 KB (a dense
    # piece of a split tile, whose blocks are all filled to the target: Poland, Dec 15),
    # the tile is laid out again with less in each block. Where the tile has not the
    # blocks for the next size, the sizes between the two are tried before the tile is
    # given up as too large (France's FR0B, 898,658 bytes in 5 bands: 33 blocks of 30,000
    # bytes, one of them over 32 KB, 36 of 28,000, and 34, all it may have, of 29,500; a
    # tile given up is split and its whole region searched again, two hours in France).
    targets, last, between = [BLOCK_BYTES - less for less in BLOCK_LESS], None, False
    while True:
        target = targets.pop(0)
        k, headers = len(given), list(given)
        for n, v in lnodes.items():
            v.extended = plain[n]
        room = max(0, min(len(spare or ()), MAX_TILE_BLOCKS - k))
        try:
            if shrink:
                k = min(k, max(1, sum(allot_blocks(band_sizes, 0, MAX_TILE_BLOCKS, target))))
                headers = headers[:k]
            counts = allot_blocks(band_sizes, k, room, target)
        except TooMuchData:
            targets = [] if last is None or between else list(range(last - BLOCK_STEP, target, -BLOCK_STEP))
            if not targets:
                raise
            between = True
            continue
        added = list(spare[:sum(counts) - k]) if sum(counts) > k else []
        headers = headers + [headers[-1][:32] + pack(">H", i) + headers[-1][34:] for i in added]
        blocks, bounds = [], []
        for nodes, parts in zip(banded, counts):
            got = split(nodes, parts) if parts else []
            while len(got) < parts:         # fewer nodes than blocks: one-node blocks
                big = max(got, key=len)
                demand(len(big) > 1, "Not enough nodes for the block count")
                got.insert(got.index(big) + 1, [big.pop()])
            blocks += got
            bounds.append(len(blocks))
        if layout is not None:
            layout["bounds"] = bounds
            layout["sizes"] = band_sizes
            layout["added"] = added
        lblocks = [xv.LBlock(h, [b[i:i + GROUP_NODES] for i in range(0, len(b), GROUP_NODES)])
                   for h, b in zip(headers, blocks)]
        mark_extended(lblocks, lnodes, llinks)
        addresses: dict = {}
        try:
            payloads = xv.layout_blocks(lblocks, lnodes, llinks, addresses=addresses)
            break
        except xv.BlockTooLarge as e:
            if not targets:
                raise TooMuchData("%s, also with blocks of %d bytes (about %d bytes in %d blocks)"
                                  % (e, target, sum(band_sizes), len(blocks))) from e
            last = target
    return payloads, addresses


def mark_extended(lblocks: list, lnodes: dict, llinks: dict) -> None:
    """Extended coordinates for the nodes that compact ones cannot hold. The origin is the
    one ``layout_blocks`` will use: the centre of the group boxes, which also cover the far
    ends of the groups' links."""
    for blk in lblocks:
        boxes = [xv.group_box(g, lnodes, llinks) for g in blk.groups]
        x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        ox, oy = x0 + (x1 - x0 + 1) // 2, y0 + (y1 - y0 + 1) // 2
        for g in blk.groups:
            for n in g:
                if not (-16384 <= lnodes[n].x - ox < 16384 and -32768 <= lnodes[n].y - oy < 32768):
                    lnodes[n].extended = True


def _estimate(node: xv.LNode, links: dict, tile: TileInput) -> int:
    """Bytes of a node record with its link entries, before the layout: coordinates,
    metadata, border tail and backlink; per forward link the entry word, the payload head,
    its attribute words and its routing records; one word per reverse entry. Words that
    depend on the layout (targets in another block, extended coordinates) and the group
    headers are covered by a 4 % allowance."""
    words = 2 + (1 if node.extended else 0) + len(node.metadata) + len(node.tail) + 1
    for kind, i in node.links:
        if kind == "fwd":
            p = links[i].payload.p
            words += 2 + len(p.extra) + sum(2 + len(x) for _, x, _, _ in p.tail)
        else:
            words += 1
    return int(2 * words * 1.04) + 1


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


# -- relayout of an existing tile ---------------------------------------------------------

def relayout(raw_blocks: list, dictionary: list, level: int = 1, order: Optional[list] = None) -> tuple:
    """Lay out a tile's existing blocks again in a new node order (default: curve order),
    keeping every payload (attributes, routing records) and the block count.
    Returns (payloads, remap) where remap maps old ("N"|"L", (block, word)) addresses to
    new (block, word) addresses."""
    blocks, nodes, links, origins = xv.tile_graph(raw_blocks, dictionary, level)
    # shared attributes may not survive a new order: store them explicitly
    for lid, link in links.items():
        p = link.payload.p
        seen = set()
        while p.shared is not None:
            demand(p.shared not in seen, "Shared attribute loop")
            seen.add(p.shared)
            target = links[p.shared].payload.p
            p.dictionary_index, p.extra, p.shared = target.dictionary_index, list(target.extra), target.shared
    coords = {n: (v.x, v.y) for n, v in nodes.items()}
    order = order or curve_order(coords)
    sizes = {n: 2 * (len(_words_estimate(nodes[n], links)) + 1) for n in order}
    k = len(blocks)
    total = sum(sizes.values())
    parts, acc = [[]], 0
    for n in order:
        if acc + sizes[n] > total / k * len(parts) and len(parts) < k and parts[-1]:
            parts.append([])
        parts[-1].append(n)
        acc += sizes[n]
    demand(len(parts) == k, "Could not keep the block count")
    new_blocks = [xv.LBlock(b.header, [p[i:i + GROUP_NODES] for i in range(0, len(p), GROUP_NODES)])
                  for b, p in zip(blocks, parts)]
    for blk in new_blocks:
        members = [nodes[n] for g in blk.groups for n in g]
        xs, ys = [n.x for n in members], [n.y for n in members]
        ox, oy = min(xs) + (max(xs) - min(xs) + 1) // 2, min(ys) + (max(ys) - min(ys) + 1) // 2
        for n in members:
            if not n.metadata and not n.flags:
                n.extended = not (-16384 <= n.x - ox < 16384 and -32768 <= n.y - oy < 32768)
    addresses: dict = {}
    payloads = xv.layout_blocks(new_blocks, nodes, links, addresses=addresses)
    return payloads, addresses


def _words_estimate(node: xv.LNode, links: dict) -> list:
    n = (3 if node.extended else 2) + len(node.metadata) + len(node.tail)
    for kind, lid in node.links:
        if kind == "fwd":
            p = links[lid].payload.p
            n += 3 + len(p.extra) + len(p.suffix) + sum(3 + len(x) for _, x, _, _ in p.tail)
        else:
            n += 2
    return [0] * n


def relayout_within_blocks(raw_blocks: list, dictionary: list, level: int = 1) -> tuple:
    """New addresses for the nodes and links of a tile while each block keeps its nodes,
    its group sizes and its byte size: the nodes after the first group of each block in
    reverse order (the first group keeps its addresses), attribute sharing chosen
    again and topped up with explicit records to the old size. Everything outside the
    blocks that holds block offsets or sizes (tile header, ``ED722.xah``) stays valid.
    Returns (payloads, remap) with remap old ("N"|"L", (block, word)) -> new (block, word)."""
    blocks, nodes, links, origins = xv.tile_graph(raw_blocks, dictionary, level)
    new_blocks = []
    for blk in blocks:
        # the first group stays where it is (one-byte POI offsets point into it)
        order = list(blk.groups[0]) + [n for g in blk.groups[1:] for n in g][::-1]
        groups, at = [], 0
        for g in blk.groups:
            groups.append(order[at:at + len(g)])
            at += len(g)
        new_blocks.append(xv.LBlock(blk.header, groups, [], None, None))
    explicit: set = set()
    for _ in range(12):
        addresses: dict = {}
        payloads = xv.layout_blocks(new_blocks, nodes, links, origins, addresses=addresses, share=True,
                                    explicit=frozenset(explicit))
        short = [len(r) - len(p) for r, p in zip(raw_blocks, payloads)]
        if not any(short):
            break
        demand(all(d >= 0 for d in short), "Relayout grew a block")
        for bi, missing in enumerate(short):
            if not missing:
                continue
            # make shared links explicit until the block is back to its size
            want = missing // 2
            candidates = sorted((len(addresses[("R", lid)][1]), lid) for lid in links
                                if addresses[("L", lid)][0] == bi and addresses.get(("S", lid)) not in (None, False))
            for size, lid in candidates:
                if size <= want:
                    explicit.add(lid)
                    want -= size
                if want == 0:
                    break
            if want:                        # one word left: toggle the alignment pad
                new_blocks[bi].pad = not (new_blocks[bi].pad or False)
    else:
        raise ValueError("Could not keep the block sizes")
    remap = {}
    for key, old in _old_addresses(raw_blocks, dictionary, level).items():
        remap[(key[0], old)] = addresses[key]
    return payloads, remap


def _old_addresses(raw_blocks: list, dictionary: list, level: int) -> dict:
    blocks, nodes, links, origins = xv.tile_graph(raw_blocks, dictionary, level)
    return {("N", n): n for n in nodes} | {("L", l): l for l in links} if False else \
        {**{("N", n): n for n in nodes}, **{("L", l): l for l in links}}
