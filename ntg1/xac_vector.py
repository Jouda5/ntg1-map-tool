"""VEKTORBLOCK sections of XAC tiles: exact read/write and layout from a link graph (ROADMAP M5).

A vector block is the road graph of one part of a tile:

* a 56-byte header (version 3, horizontal scale, bounds, origin, link and node
  counts, the global block number, the first block number of the tile, and
  per-tile constants kept as they are);
* one or more *groups*, each a 20-byte header (``0xC000 | node count``, the
  section offset of the next group or 0, bounding box) and node records;
* a zero word when needed for 4-byte alignment.

A node record is a list of 16-bit words: coordinates (two words relative to
the origin, or three words with a ``0x8000`` prefix word that also holds the
counts of the metadata words), metadata, one entry per link at the node, an
optional boundary tail (a zero word and four (block id, node offset) slots),
and a backlink word with the record's own word address. Link entries:

* forward ``0xC000 | target node word`` and the link's payload words, the
  last without bit 15;
* reverse ``0x4000 | forward entry word`` (the link's other end, same block);
* cross-block reverse ``0x8000 | forward entry word`` and the block ordinal of
  the forward entry.

Word addresses count from the start of the framed section (20-byte name and
size included), so a section is at most 32 KB.

Payload (first word): bit 14 the target node is in another block and a word
with its block ordinal follows; bits 13-12 which link ends have local records
(``local_records``); bit 11 the attribute is shared with an earlier forward
entry of this block, bits 10-0 the distance in words; else bits 10-0 index the
``ATTRIBUTE`` dictionary, followed by override, pair and list words as the
dictionary entry asks (``attributes.AttributeDecoder``), then the local tail.

``parse_block`` / ``encode_block`` re-encode every block byte for byte.
``layout_blocks`` assigns addresses for a graph given as nodes and links with
symbolic references and returns the raw blocks.
"""
from __future__ import annotations

import collections
from dataclasses import dataclass, field
from math import cos, floor, pi
from struct import pack, pack_into, unpack_from
from typing import Optional

from .core import InvalidError, demand


class BlockTooLarge(InvalidError):
    """A vector block's nodes and links take more than the 32 KB a block can have."""


HEADER_BYTES = 56
GROUP_BYTES = 20
FRAME_BYTES = 20


# -- raw layer ----------------------------------------------------------------------

@dataclass
class RawNode:
    words: list                 # everything except the backlink word


@dataclass
class RawGroup:
    box: tuple                  # min x, min y, max x, max y
    nodes: list


@dataclass
class RawBlock:
    header: bytes               # 56 bytes
    groups: list
    pad: bool = False           # a zero word at the end

    @property
    def block_id(self) -> int:
        return unpack_from(">H", self.header, 32)[0]


def parse_block(payload: bytes) -> RawBlock:
    """A VEKTORBLOCK payload (without the 20-byte frame)."""
    demand(len(payload) >= HEADER_BYTES and unpack_from(">H", payload, 0)[0] == 3, "Unsupported vector block")
    groups, at = [], HEADER_BYTES
    pad = False
    while True:
        flags, nxt = unpack_from(">HH", payload, at)
        demand(flags & 0xC000 == 0xC000, "Bad group marker")
        box = unpack_from(">4i", payload, at + 4)
        start = at + GROUP_BYTES
        end = len(payload) if nxt == 0 else nxt - FRAME_BYTES
        trailer = end - 2
        if nxt == 0 and unpack_from(">H", payload, trailer)[0] == 0:
            trailer -= 2
            pad = True
        nodes = []
        for _ in range(flags & 0x3FFF):
            index = unpack_from(">H", payload, trailer)[0]
            pos = index * 2 - FRAME_BYTES
            demand(start <= pos < trailer, "Bad node backlink")
            nodes.append(RawNode(list(unpack_from(">%dH" % ((trailer - pos) // 2), payload, pos))))
            trailer = pos - 2
        demand(trailer + 2 == start, "Group not covered by its nodes")
        groups.append(RawGroup(tuple(box), nodes[::-1]))
        if nxt == 0:
            break
        at = end
    block = RawBlock(bytes(payload[:HEADER_BYTES]), groups, pad)
    return block


def node_spans(payload: bytes) -> list:
    """(start, end) byte offsets in ``payload`` of every node record's words (without
    the backlink word), in the order ``parse_block`` lists them, with its checks; for
    reading or patching words in place without building a ``RawBlock``."""
    demand(len(payload) >= HEADER_BYTES and unpack_from(">H", payload, 0)[0] == 3, "Unsupported vector block")
    spans, at = [], HEADER_BYTES
    while True:
        flags, nxt = unpack_from(">HH", payload, at)
        demand(flags & 0xC000 == 0xC000, "Bad group marker")
        start = at + GROUP_BYTES
        end = len(payload) if nxt == 0 else nxt - FRAME_BYTES
        trailer = end - 2
        if nxt == 0 and unpack_from(">H", payload, trailer)[0] == 0:
            trailer -= 2
        group = []
        for _ in range(flags & 0x3FFF):
            pos = unpack_from(">H", payload, trailer)[0] * 2 - FRAME_BYTES
            demand(start <= pos < trailer, "Bad node backlink")
            group.append((pos, trailer))
            trailer = pos - 2
        demand(trailer + 2 == start, "Group not covered by its nodes")
        spans += group[::-1]
        if nxt == 0:
            return spans
        at = end


def border_tails(payload: bytes) -> list:
    """(byte offset, words) of every node record's border tail in ``payload``: the record's
    last nine words, a zero word and four (block id, node offset) slots. Only records whose
    ninth word from the end is zero are decoded (``node_fields``); a tail of another length
    is refused. For patching slots in place, which gives the bytes ``encode_block`` would."""
    origin = unpack_from(">2i", payload, 20)
    words = unpack_from(">%dH" % (len(payload) // 2), payload)
    out = []
    for pos, end in node_spans(payload):
        last = end // 2
        if last - pos // 2 < 9 or words[last - 9]:
            continue
        tail = node_fields(list(words[pos // 2:last]), origin).tail
        if tail:
            demand(len(tail) == 9 and tail[0] == 0, "Unsupported border tail")
            out.append((end - 18, list(tail)))
    return out


def tailed_nodes(payload: bytes) -> list:
    """(node address, tail byte offset, tail words, has links) of every node record with a
    border tail in ``payload``: the address as border slots name it (byte offset in the
    framed section), the tail as ``border_tails`` finds it, and whether the record has
    any link entry at this level."""
    origin = unpack_from(">2i", payload, 20)
    words = unpack_from(">%dH" % (len(payload) // 2), payload)
    out = []
    for pos, end in node_spans(payload):
        last = end // 2
        if last - pos // 2 < 9 or words[last - 9]:
            continue
        f = node_fields(list(words[pos // 2:last]), origin)
        if f.tail:
            demand(len(f.tail) == 9 and f.tail[0] == 0, "Unsupported border tail")
            out.append((pos + FRAME_BYTES, end - 18, list(f.tail), bool(f.links)))
    return out


def empty_slot(k: int) -> tuple:
    """The words of an empty slot ``k`` (0-3 for levels 1-4), as the disc writes them."""
    return 0, (0x8000 if k < 3 else 0)


def clear_slots(payload: bytes, dead: set) -> tuple:
    """(payload, cleared) with every border slot that names a node in ``dead`` ((global block
    number, node address) pairs) made empty, patched in place (same size). ``cleared``
    counts the slots by level (1-4)."""
    out, cleared = None, collections.Counter()
    for _, at, tail, _ in tailed_nodes(payload):
        changed = False
        for k in range(4):
            bid, word = tail[1 + 2 * k], tail[2 + 2 * k]
            if (bid, word & 0x7FFF) in dead and not (bid == 0 and word & 0x7FFF == 0):
                tail[1 + 2 * k], tail[2 + 2 * k] = empty_slot(k)
                cleared[k + 1] += 1
                changed = True
        if changed:
            out = out if out is not None else bytearray(payload)
            pack_into(">9H", out, at, *tail)
    return (bytes(out) if out is not None else payload), cleared


def encode_block(block: RawBlock) -> bytes:
    out = bytearray(block.header)
    for gi, group in enumerate(block.groups):
        body = bytearray()
        base = len(out) + GROUP_BYTES
        for node in group.nodes:
            index = (base + len(body) + FRAME_BYTES) // 2
            body += pack(">%dH" % len(node.words), *node.words) + pack(">H", index)
        nxt = 0 if gi == len(block.groups) - 1 else len(out) + GROUP_BYTES + len(body) + FRAME_BYTES
        out += pack(">HH4i", 0xC000 | len(group.nodes), nxt, *group.box) + body
    if block.pad:
        out += b"\0\0"
    return bytes(out)


def horizontal_scale(min_y: int, max_y: int) -> int:
    """Header word +2 (docs/archive/VECTOR-METRICS.md)."""
    middle = min_y + (max_y - min_y) // 2
    return floor(32768 * (125 / 81) * cos(middle * 0.000009 * pi / 180))


# -- node records -------------------------------------------------------------------

@dataclass
class NodeFields:
    x: int
    y: int
    extended: bool
    flags: int                  # bits 13-8 of the extended prefix word (metadata counts)
    metadata: list
    links: list                 # ("fwd", node word, payload) / ("rev", fwd word) / ("xrev", fwd word, block)
    tail: list


def node_fields(words: list, origin: tuple) -> NodeFields:
    ox, oy = origin
    if words[0] & 0x8000:
        first = words[0]
        x = ox + words[1] + ((first & 15) - 8) * 65536
        y = oy + words[2] + (((first >> 4) & 15) - 8) * 65536
        short = (first >> 8) & 15
        optional = ((first >> 12) & 1) + ((first >> 13) & 1)
        at = 3
        count = (1 + words[3]) if short == 15 else short + optional
        extended, flags = True, (first >> 8) & 0x3F
    else:
        x, y = ox + words[0] - 16384, oy + words[1] - 32768
        at, count, extended, flags = 2, 0, False, 0
    metadata = list(words[at:at + count])
    at += count
    links = []
    while at < len(words):
        w = words[at]
        if w == 0:
            break
        tag = w & 0xC000
        if tag == 0xC000:
            start = at + 1
            at = start
            while words[at] & 0x8000:
                at += 1
            links.append(("fwd", w & 0x3FFF, list(words[start:at + 1])))
            at += 1
        elif tag == 0x4000:
            links.append(("rev", w & 0x3FFF))
            at += 1
        elif tag == 0x8000:
            links.append(("xrev", w & 0x3FFF, words[at + 1]))
            at += 2
        else:
            raise ValueError("bad link word")
    return NodeFields(x, y, extended, flags, metadata, links, list(words[at:]))


def node_words(n: NodeFields, origin: tuple) -> list:
    ox, oy = origin
    dx, dy = n.x - ox, n.y - oy
    if n.extended:
        hx, hy = (dx >> 16) + 8, (dy >> 16) + 8
        demand(0 <= hx < 16 and 0 <= hy < 16, "Node too far from the block origin")
        words = [0x8000 | (n.flags << 8) | (hy << 4) | hx, dx & 0xFFFF, dy & 0xFFFF]
    else:
        demand(-16384 <= dx < 16384 and -32768 <= dy < 32768, "Node needs extended coordinates")
        words = [dx + 16384, dy + 32768]
    words += n.metadata
    for entry in n.links:
        if entry[0] == "fwd":
            words += [0xC000 | entry[1]] + list(entry[2])
        elif entry[0] == "rev":
            words.append(0x4000 | entry[1])
        else:
            words += [0x8000 | entry[1], entry[2]]
    return words + n.tail


# -- layout from a graph ------------------------------------------------------------

@dataclass
class LNode:
    """A node to lay out. ``links`` lists its link entries in storage order:
    ("fwd", link id) at the link's from end, ("rev", link id) at its to end."""
    id: object
    x: int
    y: int
    links: list
    extended: bool = False
    flags: int = 0
    metadata: list = field(default_factory=list)
    tail: list = field(default_factory=list)


@dataclass
class LLink:
    """A link: from/to node ids and a payload builder. ``payload(addr)`` returns the
    payload words once addresses are known; ``addr`` maps ("L", link id) to
    (block ordinal, forward entry word) and ("N", node id) to (block ordinal, node word)."""
    id: object
    a: object
    b: object
    payload: object


@dataclass
class LBlock:
    header: bytes               # 56 bytes: bytes 32-55 (block numbers, tile constants) are kept
    groups: list                # lists of node ids
    boxes: list = field(default_factory=list)   # group boxes; empty or None entries: computed
    pad: Optional[bool] = None  # None: pad to 4 bytes when needed
    bounds: Optional[tuple] = None              # block bounds; None: from the nodes


def group_box(group: list, nodes: dict, links: dict) -> tuple:
    """Box of a group: its nodes and the far ends of their links (true for every group
    on the disc). The block bounds are the union of its group boxes."""
    xs, ys = [], []
    for nid in group:
        n = nodes[nid]
        xs.append(n.x)
        ys.append(n.y)
        for _, lid in n.links:
            link = links[lid]
            other = nodes[link.b if link.a == nid else link.a]
            xs.append(other.x)
            ys.append(other.y)
    return (min(xs), min(ys), max(xs), max(ys))


def _choose_sharing(blocks: list, nodes: dict, links: dict, addr: dict, explicit=frozenset()) -> dict:
    """Share an attribute record (with extra words) with the nearest earlier forward entry
    of the same block that stores it explicitly, at most 0x7FF words back."""
    out = {}
    for bi, blk in enumerate(blocks):
        last = {}
        for group in blk.groups:
            for nid in group:
                for kind, lid in nodes[nid].links:
                    if kind != "fwd":
                        continue
                    rec = links[lid].payload.p.record(links)
                    out[("R", lid)] = rec
                    w = addr[("L", lid)][1]
                    holder = last.get(rec)
                    if rec[1] and holder is not None and lid not in explicit \
                            and 0 < w - addr[("L", holder)][1] <= 0x7FF:
                        out[("S", lid)] = holder
                    else:
                        out[("S", lid)] = False
                        last[rec] = lid
    return out


def layout_blocks(blocks: list, nodes: dict, links: dict, origins: Optional[list] = None,
                  max_passes: int = 8, addresses: Optional[dict] = None, share: bool = False,
                  explicit=frozenset()) -> list:
    """Assign word addresses and encode. ``blocks`` holds the node grouping, ``nodes`` and
    ``links`` the graph. Payload sizes can depend on addresses (cross-block words, shared
    attributes, local tails), so the layout is repeated until it is stable. With
    ``share`` the layout chooses which links share an attribute record (the rule
    of the disc, except for the links in ``explicit``); otherwise each payload's own
    choice is kept. Returns the
    block payloads (without frames); ``addresses``, if given, is filled with the final
    word addresses keyed ("N", node id) and ("L", link id)."""
    where = {}
    for bi, blk in enumerate(blocks):
        for group in blk.groups:
            for nid in group:
                where[nid] = bi
    payload_len = {lid: 1 for lid in links}
    addr: dict = {}
    for _ in range(max_passes):
        new_addr = {}
        for bi, blk in enumerate(blocks):
            at = (FRAME_BYTES + HEADER_BYTES) // 2
            for group in blk.groups:
                at += GROUP_BYTES // 2
                for nid in group:
                    n = nodes[nid]
                    new_addr[("N", nid)] = (bi, at)
                    pos = at + (3 if n.extended else 2) + len(n.metadata)
                    for kind, lid in n.links:
                        if kind == "fwd":
                            new_addr[("L", lid)] = (bi, pos)
                            pos += 1 + payload_len[lid]
                        else:
                            pos += 1 if where[links[lid].a] == bi else 2
                    at += pos - at + len(n.tail) + 1
            if at * 2 > 32768:
                raise BlockTooLarge("Vector block exceeds 32 KB")
        if share:
            new_addr.update(_choose_sharing(blocks, nodes, links, new_addr, explicit))
        sizes = {lid: len(link.payload(new_addr)) for lid, link in links.items()}
        if new_addr == addr and sizes == payload_len:
            break
        addr, payload_len = new_addr, sizes
    else:
        raise ValueError("Layout did not settle")
    if addresses is not None:
        addresses.update(addr)
    out = []
    for bi, blk in enumerate(blocks):
        members = [nid for g in blk.groups for nid in g]
        xs = [nodes[n].x for n in members]
        ys = [nodes[n].y for n in members]
        header = bytearray(blk.header)
        if blk.bounds:
            bounds = blk.bounds
        else:
            boxes = [blk.boxes[gi] if blk.boxes and blk.boxes[gi] else group_box(g, nodes, links)
                     for gi, g in enumerate(blk.groups)]
            bounds = (min(b[0] for b in boxes), min(b[1] for b in boxes),
                      max(b[2] for b in boxes), max(b[3] for b in boxes))
        origin = origins[bi] if origins else (bounds[0] + (bounds[2] - bounds[0] + 1) // 2,
                                              bounds[1] + (bounds[3] - bounds[1] + 1) // 2)
        n_links = sum(1 for n in members for k, _ in nodes[n].links if k == "fwd")
        pack_into(">HH4i2iHH", header, 0, 3, horizontal_scale(bounds[1], bounds[3]), *bounds, *origin,
                  n_links, len(members))
        groups = []
        for gi, group in enumerate(blk.groups):
            box = blk.boxes[gi] if blk.boxes and blk.boxes[gi] else group_box(group, nodes, links)
            raw = []
            for nid in group:
                n = nodes[nid]
                entries = []
                for kind, lid in n.links:
                    link = links[lid]
                    if kind == "fwd":
                        entries.append(("fwd", addr[("N", link.b)][1], link.payload(addr)))
                    elif addr[("L", lid)][0] == bi:
                        entries.append(("rev", addr[("L", lid)][1]))
                    else:
                        entries.append(("xrev", addr[("L", lid)][1], addr[("L", lid)][0]))
                fields = NodeFields(n.x, n.y, n.extended, n.flags, n.metadata, entries, n.tail)
                raw.append(RawNode(node_words(fields, origin)))
            groups.append(RawGroup(tuple(box), raw))
        size = HEADER_BYTES + sum(GROUP_BYTES + 2 * sum(len(r.words) + 1 for r in g.nodes) for g in groups)
        pad = blk.pad if blk.pad is not None else size % 4 != 0
        out.append(encode_block(RawBlock(bytes(header), groups, pad)))
    return out


# -- payload words ------------------------------------------------------------------

def payload_words(*, cross_block: Optional[int], mode: int, shared_distance: Optional[int] = None,
                  dictionary_index: Optional[int] = None, extra: list = (), tail: list = ()) -> list:
    """Payload of a forward entry: ``extra`` are the override, pair and list words
    (with their own continuation bits), ``tail`` the local tail words."""
    head = (mode & 3) << 12
    if shared_distance is not None:
        demand(0 < shared_distance <= 0x7FF, "Shared attribute too far back")
        head |= 0x0800 | shared_distance
    else:
        demand(dictionary_index is not None and 0 <= dictionary_index < 2048, "Missing dictionary index")
        head |= dictionary_index
    words = [head]
    if cross_block is not None:
        words[0] |= 0x4000
        words.append(cross_block)
    words += [w & 0x7FFF for w in extra] + [w & 0x7FFF for w in tail]
    return [w | 0x8000 for w in words[:-1]] + [words[-1]]


# -- symbolic graph of existing blocks -------------------------------------------------

@dataclass
class LinkPayload:
    """A forward entry's payload with addresses replaced by link ids."""
    mode: int
    shared: object = None               # link id whose attribute this link shares
    dictionary_index: Optional[int] = None
    extra: list = field(default_factory=list)
    tail: list = field(default_factory=list)   # (control, extra words, target link id, target low bit)
    suffix: list = field(default_factory=list)  # higher levels: run length and cost (no local tail)

    def record(self, links: Optional[dict] = None) -> tuple:
        """(dictionary index, extra words), following a shared reference."""
        p = self
        while p.shared is not None and p.dictionary_index is None:
            p = links[p.shared].payload.p
        return p.dictionary_index, tuple(p.extra)

    def words(self, own_id, addr: dict, target_block: Optional[int]) -> list:
        bi, own = addr[("L", own_id)]
        shared = None
        auto = addr.get(("S", own_id))
        if auto is not None:                # chosen by the layout (share=True)
            shared = own - addr[("L", auto)][1] if auto is not False else None
        elif self.shared is not None:
            sb, sw = addr[("L", self.shared)]
            demand(sb == bi and sw < own, "Shared attribute must be earlier in the same block")
            shared = own - sw
        tail = []
        for n, (control, extra, target, low) in enumerate(self.tail):
            tb, tw = addr[("L", target)]
            head = control | (0x2000 if tb != bi else 0) | (0x4000 if n + 1 < len(self.tail) else 0)
            tail += [head] + list(extra) + [tw * 2 | low] + ([tb] if tb != bi else [])
        index, extra = (self.dictionary_index, self.extra)
        if shared is None and index is None:
            index, extra = addr[("R", own_id)]
        return payload_words(cross_block=target_block if target_block != bi else None, mode=self.mode,
                             shared_distance=shared, dictionary_index=index,
                             extra=[] if shared is not None else extra, tail=list(self.suffix) + tail)


def _split_attribute(words: list, dictionary: list) -> tuple:
    """(dictionary index, extra words, rest) of a payload after the head (and block word)."""
    head = words[0]
    i = 0
    rest = words[1:]
    if head & 0x0800:
        return None, [], rest
    index = head & 0x7FF
    word = dictionary[index]
    take = (1 if word & 0x80000000 else 0) + (1 if word & 0x8000 else 0)
    hi = (rest[0] & 0x7FFF) << 16 if word & 0x80000000 else 0
    if word & 0x80000000:
        word = (word & 0xFFFF) | hi
    if word & 0x8000:
        word = (word & 0xFFFF0000) | (rest[take - 1] & 0x7FFF)
    i = take
    if word & 0x40000000:
        i += 2
    if word & 0x20000000:
        while True:
            i += 1
            if not rest[i - 1] & 0x4000:
                break
    return index, rest[:i], rest[i:]


def _parse_tail(words: list) -> list:
    out, at = [], 0
    while at < len(words):
        head = words[at] & 0x7FFF
        n_extra = 3 if head & 0x0100 else 0
        extra = [w & 0x7FFF for w in words[at + 1:at + 1 + n_extra]]
        target = words[at + 1 + n_extra] & 0x7FFF
        block = (words[at + 2 + n_extra] & 0x7FFF) if head & 0x2000 else None
        out.append((head & 0x1FFF, extra, target, block))
        at += 2 + n_extra + (1 if block is not None else 0)
    return out


def tile_graph(raw_blocks: list, dictionary: list, level: int = 1) -> tuple:
    """Symbolic graph of a tile's vector blocks: (LBlocks, nodes, links). Node ids are
    (block ordinal, node word), link ids (block ordinal, forward entry word). Laying
    the result out again with ``layout_blocks`` gives the same bytes."""
    parsed = [parse_block(b) for b in raw_blocks]
    nodes, links, lblocks, origins = {}, {}, [], []
    entries = {}
    for bi, (raw, blk) in enumerate(zip(raw_blocks, parsed)):
        origin = unpack_from(">2i", raw, 20)
        origins.append(origin)
        at = (FRAME_BYTES + HEADER_BYTES) // 2
        groups = []
        for group in blk.groups:
            at += GROUP_BYTES // 2
            ids = []
            for rn in group.nodes:
                f = node_fields(rn.words, origin)
                nid = (bi, at)
                pos = at + (3 if f.extended else 2) + len(f.metadata)
                lst = []
                for e in f.links:
                    if e[0] == "fwd":
                        lid = (bi, pos)
                        entries[lid] = (nid, e[1], e[2])
                        lst.append(("fwd", lid))
                        pos += 1 + len(e[2])
                    elif e[0] == "rev":
                        lst.append(("rev", (bi, e[1])))
                        pos += 1
                    else:
                        lst.append(("rev", (e[2], e[1])))
                        pos += 2
                nodes[nid] = LNode(nid, f.x, f.y, lst, f.extended, f.flags, f.metadata, f.tail)
                ids.append(nid)
                at += len(rn.words) + 1
            groups.append(ids)
        lblocks.append(LBlock(blk.header, groups, [g.box for g in blk.groups], blk.pad,
                              unpack_from(">4i", raw, 4)))
    to_end = {}
    for nid, n in nodes.items():
        for kind, lid in n.links:
            if kind == "rev":
                to_end[lid] = nid
    for lid, (a, target_word, words) in entries.items():
        bi = lid[0]
        cross = bool(words[0] & 0x4000)
        body = [words[0]] + (words[2:] if cross else words[1:])
        index, extra, rest = _split_attribute(body, dictionary)
        shared = (bi, lid[1] - (words[0] & 0x7FF)) if words[0] & 0x0800 else None
        mode = (words[0] >> 12) & 3
        suffix = []
        if level > 1:                    # run length and cost come first
            suffix, rest = [w & 0x7FFF for w in rest[:2]], rest[2:]
        demand(not rest or mode, "Unread payload words")
        tail = [(c, x, (bi if blk is None else blk, t >> 1), t & 1) for c, x, t, blk in _parse_tail(rest)]
        b = to_end[lid]
        demand(b[1] == target_word, "Forward entry and reverse entry disagree")
        links[lid] = LLink(lid, a, b, _Payload(lid, LinkPayload(mode, shared, index, [w & 0x7FFF for w in extra],
                                                                 tail, suffix), nodes, b))
    return lblocks, nodes, links, origins


class _Payload:
    def __init__(self, lid, payload: LinkPayload, nodes, target_node):
        self.lid, self.p, self.target = lid, payload, target_node

    def __call__(self, addr):
        return self.p.words(self.lid, addr, addr[("N", self.target)][0])
