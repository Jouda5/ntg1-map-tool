"""Data that points at link and node addresses of a detailed tile, and how to move it
(ROADMAP M5: rebuilding a tile).

A detailed tile's links and nodes are addressed as (vector block, word address) or as
(block, byte offset = 2 x word address). When a tile is laid out again
(``xac_tile.relayout_within_blocks``), every one of these references has to follow:

| Where | What | Function |
|---|---|---|
| tile, ``ZE-NAMEN`` | street name -> links (block groups, sorted byte offsets) | ``remap_names`` |
| tile, ``HAUSNUMMERN`` | house-number groups -> links (front-coded word addresses) | ``remap_house_numbers`` |
| tile, ``LOCAL POIS`` | POI -> link (block, byte offset; extensions with more links) | ``remap_pois`` |
| ``_2`` tile, ``.v`` units | higher-level link -> run of detailed links (anchors) | ``remap_layer_refs`` |
| neighbour tiles (all levels) | border node -> our border node (global block id, byte offset) | ``remap_border_tails`` |
| ``ED722_n.poi`` | global POI -> link (global block id, byte offset) | ``remap_pois`` with ``global_ids`` |

The tile's own blocks (routing record targets, shared attributes, cross-block entries)
are handled by the layout itself. Found by reading the formats and by scanning the whole
disc for the block numbers of Monaco: no other member holds (block, address) pairs for
it. Not proven for formats whose content is still opaque (``FE_MIX_INFO``, TMC tables).

``remap`` arguments map old (block ordinal, word address) to new ones, for links and
for nodes (``xac_tile.relayout_within_blocks`` returns ("L"|"N", old) -> new).
"""
from __future__ import annotations

from struct import pack, pack_into, unpack_from

from .core import demand


def _split(remap: dict) -> tuple:
    links = {old: new for (kind, old), new in remap.items() if kind == "L"}
    nodes = {old: new for (kind, old), new in remap.items() if kind == "N"}
    return links, nodes


class _Within(dict):
    """Link remap that also moves an address a few words into a forward entry with that
    entry (one house-number reference in Monaco points at the second payload word)."""

    def __init__(self, links: dict):
        super().__init__(links)
        self.starts = {}
        for (b, w) in links:
            self.starts.setdefault(b, []).append(w)
        for v in self.starts.values():
            v.sort()

    def get(self, key, default=None):
        if key in self:
            return self[key]
        import bisect
        b, w = key
        starts = self.starts.get(b, [])
        i = bisect.bisect_right(starts, w) - 1
        if i >= 0 and w - starts[i] < 8:
            nb, nw = self[(b, starts[i])]
            return nb, nw + (w - starts[i])
        return default


# -- ZE-NAMEN ---------------------------------------------------------------------------

def remap_names(payload: bytes, remap: dict) -> bytes:
    """Street-name associations of a ZE-NAMEN payload (without frame). Each block group
    lists names (``0x8000 | name``) followed by the byte offsets of their links in
    ascending order. Same size afterwards."""
    links, _ = _split(remap)
    out = bytearray(payload)
    start = unpack_from(">I", payload, 60)[0] - 20
    end = start + unpack_from(">I", payload, 64)[0]
    p = start
    while p + 8 <= end:
        if payload[p:p + 8] == b"\xff" * 8:
            break
        block, length = unpack_from(">H", payload, p)[0], unpack_from(">I", payload, p + 4)[0]
        words = list(unpack_from(">%dH" % (length // 2), payload, p + 8))
        new, run = [], []

        def flush():
            new.extend(sorted(run))
            run.clear()
        for w in words:
            if w & 0x8000:
                flush()
                new.append(w)
            else:
                nb, nw = links[(block, w // 2)]
                demand(nb == block, "A link changed block")
                run.append(nw * 2)
        flush()
        pack_into(">%dH" % len(new), out, p + 8, *new)
        p = (p + 8 + length + 3) & ~3
    return bytes(out)


# -- HAUSNUMMERN ------------------------------------------------------------------------

_SIDE_BYTES = (0, 1, 2, 2, 0, 2, 4, 4, 2, 2, 3, 3, 1, 1, 1, 1)
_CHAIN_LENGTH = {0x00: 1, 0x20: 2, 0x40: 3, 0x60: 3}


def _chain_element(kind: int, more: bool, prev, block: int, index: int) -> bytes:
    """Encode one reference, at least as wide as ``kind`` (1, 2 or 3 bytes)."""
    cont = 0x80 if more else 0
    if kind <= 1 and prev and prev[0] == block and -16 <= index - prev[1] < 16:
        return bytes([cont | ((index - prev[1] + 0x10) & 0x1F)])
    if kind <= 2 and prev and prev[0] == block and -4096 <= index - prev[1] < 4096:
        v = index - prev[1] + 0x1000
        return bytes([cont | 0x20 | (v >> 8), v & 0xFF])
    demand(0 <= index < 0x4000 and 0 <= block < 256, "House-number reference out of range")
    return bytes([cont | 0x40 | (index >> 8), index & 0xFF, block])


def remap_house_numbers(section: bytes, remap: dict) -> bytes:
    """A whole HAUSNUMMERN section (with frame). References keep their encoding width
    where the new delta fits and grow where it does not; the index table, payload size
    and frame size follow."""
    links = _Within(_split(remap)[0])
    demand(unpack_from(">H", section, 20)[0] == 5, "Unsupported house-number version")
    count, t_off, t_size, _, p_off, p_size = unpack_from(">6I", section, 24)
    bounds = [int.from_bytes(section[t_off + 3 * i:t_off + 3 * i + 3], "big") for i in range(count)]
    records = [section[p_off + bounds[i]:p_off + bounds[i + 1]] for i in range(count - 1)]
    old_prev = new_prev = None
    new_records = []
    for rec in records:
        out, p, n = bytearray(), 0, len(rec)
        try:
            while p < n:
                flags = rec[p]
                q = p + 1 + _SIDE_BYTES[flags & 15] + _SIDE_BYTES[flags >> 4]
                demand(q < n, "group past record")
                out += rec[p:q]
                while True:
                    head = rec[q]
                    size = _CHAIN_LENGTH[head & 0x60]
                    item = rec[q:q + size]
                    if size == 3:
                        old = (item[2], ((item[0] & 0x3F) << 8) | item[1])
                    elif size == 2:
                        old = (old_prev[0], old_prev[1] + ((((item[0] & 0x1F) << 8) | item[1]) - 0x1000))
                    else:
                        old = (old_prev[0], old_prev[1] + (item[0] & 0x1F) - 0x10)
                    new = links.get(old, old)
                    out += _chain_element(size, bool(head & 0x80), new_prev, *new)
                    old_prev, new_prev = old, new
                    q += size
                    if not head & 0x80:
                        break
                p = q
        except Exception:
            raise ValueError("House-number record outside the known grammar")
        new_records.append(bytes(out))
    payload = b"".join(new_records)
    new_bounds = [0]
    for r in new_records:
        new_bounds.append(new_bounds[-1] + len(r))
    head = bytearray(section[:p_off])
    for i, b in enumerate(new_bounds):
        head[t_off + 3 * i:t_off + 3 * i + 3] = b.to_bytes(3, "big")
    pack_into(">I", head, 44, len(payload))
    body = bytes(head) + payload
    out = bytearray(body + bytes(-len(body) % 4))
    pack_into(">I", out, 16, len(out) - 20)
    return bytes(out)


# -- POIs -------------------------------------------------------------------------------

def remap_pois(payload: bytes, remap: dict, global_ids=None) -> bytes:
    """LOCAL POIS (or GLOBAL POIS with ``global_ids``: tile block ordinal -> global block
    id) payload without frame. References keep their byte widths; a new offset that no
    longer fits is an error. Same size afterwards."""
    from .pois import PoiDecoder
    links, _ = _split(remap)
    ordinal_of = {g: i for i, g in enumerate(global_ids)} if global_ids else None
    out = bytearray(payload)
    for rec in _poi_reference_positions(payload, bool(global_ids)):
        at, pw, ow = rec
        prefix = int.from_bytes(payload[at:at + pw], "big")
        offset = int.from_bytes(payload[at + pw:at + pw + ow], "big")
        if ordinal_of is not None:
            if prefix not in ordinal_of:
                continue
            block = ordinal_of[prefix]
        else:
            block = prefix
        if offset % 2 or (block, offset // 2) not in links:
            continue
        nb, nw = links[(block, offset // 2)]
        demand(nb == block, "A link changed block")
        demand(nw * 2 < 1 << (8 * ow), "POI link offset no longer fits its width")
        out[at + pw:at + pw + ow] = (nw * 2).to_bytes(ow, "big")
    return bytes(out)


def _poi_reference_positions(payload: bytes, global_references: bool) -> list:
    """(byte position, prefix width, offset width) of every link reference in a POI payload."""
    from .pois import PoiDecoder
    h = PoiDecoder._header(payload)
    base = h["record_offset"]
    offsets = [int.from_bytes(payload[h["block_table_offset"] + 3 * i:h["block_table_offset"] + 3 * i + 3], "big")
               for i in range(h["block_count"])] + [h["record_size"]]
    out = []
    for block in range(h["block_count"]):
        p = base + offsets[block]
        n = min(16, h["count"] - 16 * block)
        p += n
        for _ in range(n):
            flags, link_flags = payload[p], payload[p + 1]
            p += 2
            p += (1 + (flags & 3)) + (1 + (flags >> 2 & 3)) + (1 + (flags >> 4 & 1))
            if flags & 0x80:
                p += 1
            p += 2 if link_flags & 1 else 1
            if link_flags & 2:
                p += 2
            if global_references:
                pw, ow = 1 + (link_flags >> 2 & 3), 1 + (link_flags >> 4 & 1)
            else:
                pw, ow = 1, 1 + (link_flags >> 4 & 1)
            out.append((p, pw, ow))
            p += pw + ow
            if link_flags & 0x80:
                ext = PoiDecoder.reference_extension(payload[p:p + unpack_from(">H", payload, p)[0]],
                                                     global_references=global_references)
                demand(ext["status"] == "decoded", "Opaque POI reference extension")
                for r in ext["references"]:
                    out.append((p + r["byteOffset"], r["linkPrefixBytes"], r["linkOffsetBytes"]))
                p += unpack_from(">H", payload, p)[0]
        demand(p == base + offsets[block + 1], "POI block not walked exactly")
    return out


# -- LAYER 1 VERWEISE -------------------------------------------------------------------

def remap_layer_refs(section: bytes, remap: dict) -> bytes:
    """A whole LAYER 1 VERWEISE section (``_2`` tile or one ``.v`` unit): anchors move to
    the new link addresses. The continuation after an anchor follows the order of the link
    entries inside each node, which a relayout keeps, so the anchor count stays the same.
    Same size afterwards."""
    links, _ = _split(remap)
    demand(section[:16] == b"LAYER 1 VERWEISE", "Not a layer reference section")
    _, _, stream_at, stream_len = unpack_from(">4I", section, 32)
    out = bytearray(section)
    at, end = stream_at, stream_at + stream_len
    while at < end:
        op = section[at]
        if op < 0x40:
            if at + 5 > end:
                break
            word = unpack_from(">I", section, at + 1)[0]
            block, word_index = word >> 16, word & 0x3FFF
            if (block, word_index) in links:
                nb, nw = links[(block, word_index)]
                demand(nb == block, "A link changed block")
                pack_into(">I", out, at + 1, (word & 0xFFFFC000) | nw)
            at += 5
        else:
            at += 1
    return bytes(out)


# -- border tails of neighbouring tiles ---------------------------------------------------

def remap_border_tails(raw_block: bytes, block_ids: list, remap: dict) -> bytes:
    """A neighbour's vector block payload: border slots that name a node of the relaid tile
    (global block id in ``block_ids``, by ordinal) get the node's new byte offset."""
    from . import xac_vector as xv
    _, nodes = _split(remap)
    ordinal_of = {g: i for i, g in enumerate(block_ids)}
    origin = unpack_from(">2i", raw_block, 20)
    blk = xv.parse_block(raw_block)
    changed = False
    for g in blk.groups:
        for rn in g.nodes:
            f = xv.node_fields(rn.words, origin)
            if not f.tail:
                continue
            tail = list(f.tail)
            demand(len(tail) == 9 and tail[0] == 0, "Unsupported border tail")
            for k in range(4):
                bid, word = tail[1 + 2 * k], tail[2 + 2 * k]
                if bid not in ordinal_of:
                    continue
                old = (ordinal_of[bid], (word & 0x7FFF) // 2)
                if old in nodes:
                    nb, nw = nodes[old]
                    demand(nb == old[0], "A node changed block")
                    tail[2 + 2 * k] = (word & 0x8000) | (nw * 2)
                    changed = True
            if tail != f.tail:
                f.tail = tail
                rn.words = xv.node_words(f, origin)
    return xv.encode_block(blk) if changed else raw_block
