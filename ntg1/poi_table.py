"""A tile's ``LOCAL POIS`` section written again with some POIs removed (ROADMAP M6).

Layout of the payload (docs/archive/POI-DECODING.md; offsets in the header are +20):

| Header | Region |
|---|---|
| +4 count, +8 offset, +12 size | text stream: per POI its name, front-coded against the previous name, then one string per field flag |
| +16 offset, +20 size | one 16-bit word per POI: field flags << 8, characters reused from the previous name |
| +24 count, +28 offset, +32 size | anchors: one 12-byte row per 16 POIs (8-byte search key of the first name, stream offset) |
| +36 offset, +40 size | search trees: ``FBB1`` (place name ID, size, body) per place, ``FBBT`` (category) before each category's trees |
| +44 250, +46 offset, +50 2500 | token dictionary |
| +56 offset, +60 size | records in blocks of 16: the block's category bytes, then the records |
| +64 count, +68 offset, +72 size | start of each record block (3 bytes) |
| +76 | four reference points (x, y, u16), the origin of record coordinates |
| +128 | 258 x u32: the first POI of each category (POIs are grouped by category) |

POIs keep their order, so the grouping by category and the order of names within a
category stay. What is generated:

- **Text**: a name whose predecessor changed, or that starts a 16-POI block now, is encoded
  again (``street_names.encode_text``); every other byte of the stream is the original's.
- **Anchors**: the key is the first eight collation weights of the name (the firmware's
  default table, ``global_locality_index.DEFAULT_WEIGHTS``).
- **Search trees**: a tree holds the POIs whose city is its place or a direct child of it
  (docs/archive/POI-LOCALITY-MEMBERSHIP.md), after a category marker those of that
  category. Siblings in order of first occurrence, a sibling list before its children's
  lists, a leaf names the 16-POI block of the first match (POI-TRIE-GENERATION.md). Where
  the original tree branched, the new one does while it has several names to tell apart;
  the firmware reads any tree of this form (REA-FBB-TRAVERSAL.md).
"""
from __future__ import annotations

from dataclasses import dataclass
from struct import pack, pack_into, unpack_from
from typing import Optional

from .core import demand

HEADER = 1160
CATEGORIES = 258
REUSE = 31                  # the most characters a name takes from the one before it: the software
                            # reads five bits (0c267c4e), and no name of V19's 3,056,361 has more


@dataclass
class Poi:
    flags: int                          # field flags (high byte of the word)
    name: bytes                         # raw text with its terminator 0x02
    reuse: int                          # characters taken from the previous name
    code: bytes                         # the rest of the name as stored
    fields: bytes                       # the encoded field strings, as stored
    category: int
    record: bytes
    city: int


def _tokens(payload: bytes) -> list:
    at = unpack_from(">I", payload, 46)[0] - 20
    out = []
    for i in range(250):
        t = bytearray()
        for ch in payload[at + 10 * i:at + 10 * i + 10]:
            if ch == 0:
                break
            t.append(ch)
            if ch == 2:
                break
        out.append(bytes(t))
    return out


def _record_end(payload: bytes, p: int) -> tuple:
    """(end, city name ID) of the record at ``p``."""
    flags, link = payload[p], payload[p + 1]
    p += 2 + (1 + (flags & 3)) + (1 + (flags >> 2 & 3)) + (1 + (flags >> 4 & 1)) + (1 if flags & 0x80 else 0)
    cw = 2 if link & 1 else 1
    city = int.from_bytes(payload[p:p + cw], "big")
    p += cw + (2 if link & 2 else 0) + 1 + (1 + (link >> 4 & 1))
    if link & 0x80:
        p += unpack_from(">H", payload, p)[0]
    return p, city


def read(payload: bytes) -> list:
    """The POIs of a LOCAL POIS payload (without frame), in order."""
    demand(len(payload) >= HEADER and unpack_from(">H", payload, 0)[0] == 9, "Unsupported LOCAL POIS header")
    count = unpack_from(">I", payload, 4)[0]
    text_at, text_size, word_at = unpack_from(">3I", payload, 8)
    stream = payload[text_at - 20:text_at - 20 + text_size]
    words = unpack_from(">%dH" % count, payload, word_at - 20)
    tokens = _tokens(payload)
    rec_at, rec_size, blocks, table_at = unpack_from(">4I", payload, 56)
    starts = [int.from_bytes(payload[table_at - 20 + 3 * i:table_at - 20 + 3 * i + 3], "big") for i in range(blocks)]
    starts.append(rec_size)
    out, p, prev = [], 0, b""

    def text(s: bytes) -> bytes:
        nonlocal p
        while not s.endswith(b"\x02"):
            code = stream[p]
            if code == 1:
                s += stream[p + 1:p + 2]
                p += 2
            elif code == 2:
                s += b"\x02"
                p += 1
            elif code == 3:
                s += stream[p + 2:p + 2 + stream[p + 1]]
                p += 2 + stream[p + 1]
            else:
                demand(code >= 6, "Unexpected control byte in POI text")
                s += tokens[code - 6]
                p += 1
        return s
    for i in range(count):
        if i % 16 == 0:
            q = rec_at - 20 + starts[i // 16]
            n = min(16, count - i)
            cats = payload[q:q + n]
            q += n
        demand(words[i] & 0xFF <= len(prev), "POI name reuse longer than the previous name")
        start = p
        name = text(prev[:words[i] & 0xFF])
        at = p
        for bit in range(8):
            if words[i] >> 8 & (1 << bit):
                text(b"")
        end, city = _record_end(payload, q)
        out.append(Poi(words[i] >> 8, name, words[i] & 0xFF, stream[start:at], stream[at:p], cats[i % 16], payload[q:end], city))
        q, prev = end, name
        if i % 16 == 15 or i == count - 1:
            demand(q == rec_at - 20 + starts[i // 16 + 1], "POI block not filled exactly")
    demand(p == text_size, "POI text not consumed exactly")
    return out


KEY_WEIGHTS = {0xC5: 0x5B, 0xC6: 0x5C, 0xD8: 0x5D}       # Å, Æ, Ø: not the default table's order


def weights(name: bytes) -> bytes:
    """The collation weights of a name (with or without its terminator), by the firmware's
    default table except for three Nordic letters."""
    from .global_locality_index import DEFAULT_WEIGHTS
    out = bytearray()
    for byte in name.rstrip(b"\x02"):
        if byte in KEY_WEIGHTS:
            out.append(KEY_WEIGHTS[byte])
        else:
            out += bytes(v for v in DEFAULT_WEIGHTS[2 * byte:2 * byte + 2] if v)
    return bytes(out)


def anchor_key(name: bytes) -> bytes:
    """8-byte search key of a name: its first collation weights."""
    return weights(name)[:8].ljust(8, b"\0")


# -- search trees ------------------------------------------------------------------------

def trees(payload: bytes) -> list:
    """[(category or None, place name ID, body)] of the search-tree region."""
    at, size = unpack_from(">2I", payload, 36)
    env, out, p, category = payload[at - 20:at - 20 + size], [], 0, None
    while True:
        tag = env[p:p + 4]
        if tag == b"FBBT":
            category = unpack_from(">H", env, p + 4)[0]
            p += 6
        elif tag == b"FBB1":
            root, n = unpack_from(">HH", env, p + 4)
            out.append((category, root, env[p + 8:p + 8 + n]))
            p += 8 + n
        else:
            demand(tag == b"FBBx" and not any(env[p + 4:]), "Unexpected search-tree marker")
            return out


def tree_nodes(body: bytes) -> list:
    """[(prefix, leaf anchor or None)] of a tree body in stored order."""
    out, lists = [], [(0, b"")]
    while lists:
        p, prefix = lists.pop(0)
        children = []
        while True:
            ch, control = body[p], body[p + 1]
            value, q = control & 15, p + 2
            if control & 0x10:
                while True:
                    value = value << 7 | body[q] & 127
                    q += 1
                    if not body[q - 1] & 0x80:
                        break
            demand(not control & 0x20, "Unsupported search-tree node")
            if control & 0x40:
                out.append((prefix + bytes([ch]), value))
            else:
                out.append((prefix + bytes([ch]), None))
                children.append((p + 2 + value, prefix + bytes([ch])))
            p = q
            if control & 0x80:
                break
        lists[:0] = children
    return out


def build_tree(names: list, members: list, branches: set, wide: bool = False) -> bytes:
    """Body of a search tree over ``members`` (POI ordinals, ascending; ``names[i]`` the raw
    name of POI *i* ending with 0): a prefix in ``branches`` gets a child list, any other
    prefix is a leaf naming the 16-POI block of its first match."""
    from .street_search_writer import _node, _node_width
    nodes = []

    def emit(prefix: bytes, matches: list):
        buckets = {}
        for i in matches:
            buckets.setdefault(names[i][len(prefix)], []).append(i)
        mine = []
        for ordinal, (ch, found) in enumerate(buckets.items()):     # first occurrence order
            branch = ch != 0 and prefix + bytes([ch]) in branches
            mine.append((len(nodes), prefix + bytes([ch]), found, branch))
            nodes.append(dict(byte=ch, last=ordinal == len(buckets) - 1, child=None,
                              anchor=None if branch else found[0] // 16, width=3 if wide and branch else 2))
        for at, sub, found, branch in mine:
            if branch:
                nodes[at]["child"] = len(nodes)
                emit(sub, found)
    emit(b"", members)
    for _ in range(3 * len(nodes) + 2):
        offsets, cursor = [], 0
        for node in nodes:
            offsets.append(cursor)
            cursor += node["width"]
        changed = False
        for i, node in enumerate(nodes):
            value = node["anchor"] if node["child"] is None else offsets[node["child"]] - offsets[i] - 2
            width = _node_width(value)
            if width > node["width"] or (wide and width < node["width"] and node["child"] is not None):
                node["width"], changed = width, True
        if not changed:
            break
    else:
        demand(False, "Search-tree widths did not settle")
    demand(cursor <= 0xFFFF, "A POI search tree exceeds its u16 size")
    body = bytearray()
    for i, node in enumerate(nodes):
        value = node["anchor"] if node["child"] is None else offsets[node["child"]] - offsets[i] - 2
        body += _node(node["byte"], value, node["last"], node["child"] is None, _node_width(value))
        demand(_node_width(value) == node["width"], "Search-tree width changed while writing")
    return bytes(body)


def select(payload: bytes, keep: list, parent, root=None, encode_all: bool = False) -> bytes:
    """A LOCAL POIS payload (without frame) holding only the POIs ``keep`` (ordinals,
    ascending). ``parent(name ID)``: a place name's parent, for the search trees (None at
    the top). ``root(name ID)``: the new ID of a tree's place where the names were
    renumbered since the trees were written (the POIs' own city IDs are current).
    ``encode_all`` encodes every name again (a test of the encoder)."""
    from .street_names import encode_text
    pois = read(payload)
    demand(keep and list(keep) == sorted(set(keep)) and keep[-1] < len(pois), "POIs to keep must be ascending ordinals")
    tokens = _tokens(payload)
    kept = [pois[i] for i in keep]
    stream, words, anchors = bytearray(), [], bytearray()
    for j, q in enumerate(kept):
        prev = kept[j - 1].name if j % 16 else b""
        if j % 16 == 0:
            anchors += anchor_key(q.name) + pack(">I", len(stream))
        same = j and keep[j - 1] == keep[j] - 1 and (j % 16 == 0) == (keep[j] % 16 == 0)
        if (same or (j == 0 and keep[0] == 0)) and not encode_all:
            reuse, code = q.reuse, q.code
        else:
            reuse = 0
            while reuse < min(REUSE, len(prev), len(q.name)) and prev[reuse] == q.name[reuse]:
                reuse += 1
            code = encode_text(q.name[reuse:], tokens)
        words.append(q.flags << 8 | reuse)
        stream += code + q.fields
    # search trees
    names = [q.name[:-1] + b"\0" for q in kept]
    old_trees = {}
    for category, r, body in trees(payload):
        r = root(r) if root else r
        if r is not None:
            old_trees[(category, r)] = body
    roots = {r for c, r in old_trees if c is None}
    found = {}                                  # (category or None, place) -> its POIs, in order
    for j, q in enumerate(kept):
        places = {q.city, parent(q.city)} & roots
        demand(places, "A POI's city has no search tree")
        for r in places:
            found.setdefault((None, r), []).append(j)
            found.setdefault((q.category, r), []).append(j)
    region, last = bytearray(), None
    for category, r in sorted(found, key=lambda k: (-1 if k[0] is None else k[0], k[1])):
        old = old_trees.get((category, r))
        old_nodes = tree_nodes(old) if old is not None else []
        body = build_tree(names, found[(category, r)], {prefix for prefix, leaf in old_nodes if leaf is None})
        if old is not None and tree_nodes(body) == old_nodes:
            body = old                          # the same tree: the original's choice of widths
        if category != last:
            region += b"FBBT" + pack(">H", category)
            last = category
        region += b"FBB1" + pack(">HH", r, len(body)) + body
    region += b"FBBx"
    # record blocks and the category index
    blocks = []
    for j in range(0, len(kept), 16):
        part = kept[j:j + 16]
        blocks.append(bytes(q.category for q in part) + b"".join(q.record for q in part))
    index, j = [], 0
    for category in range(CATEGORIES):
        while j < len(kept) and kept[j].category < category:
            j += 1
        index.append(j)
    demand(all(a.category <= b.category for a, b in zip(kept, kept[1:])), "POIs are not grouped by category")
    dict_at = unpack_from(">I", payload, 46)[0] - 20
    out = bytearray(payload[:HEADER])
    pack_into(">%dI" % CATEGORIES, out, 128, *index)

    def put(data: bytes) -> int:
        out.extend(bytes(-len(out) % 4))
        at = len(out) + 20
        out.extend(data)
        return at
    pack_into(">I", out, 4, len(kept))
    pack_into(">2I", out, 8, put(bytes(stream)), len(stream))
    pack_into(">2I", out, 16, put(pack(">%dH" % len(words), *words)), 2 * len(words))
    pack_into(">3I", out, 24, len(anchors) // 12, put(bytes(anchors)), len(anchors))
    at = put(bytes(region))
    out.extend(bytes(-len(out) % 4))
    pack_into(">2I", out, 36, at, len(out) + 20 - at)
    pack_into(">I", out, 46, put(payload[dict_at:dict_at + 2500]))
    records = b"".join(blocks)
    pack_into(">2I", out, 56, put(records), len(records))
    table, at = bytearray(), 0
    for b in blocks:
        table += at.to_bytes(3, "big")
        at += len(b)
    pack_into(">3I", out, 64, len(blocks), put(bytes(table)), len(table))
    out.extend(bytes(-len(out) % 4))
    return bytes(out)
