"""The route reference tables of the map display file: reading them, and writing them
again for the block numbering of a disc that is being built (docs/GDB-LIT.md, "The
route line and the reference tables").

Between the layer headers and the first cluster the file holds one table per routing
block (or pair of blocks). A table says, for a level-1 routing link and a map layer,
which map lines the link runs along: (tile key, element number, first point, last
point). The unit draws the route line of a layer along these lines; a link without an
entry is drawn from the route's own coordinates (layers 1 and up) or matched against
the map lines at that moment (layer 0).

The unit finds a link's entry by a number it computes from the disc's own tile table
(``Numbering``). A disc with fewer blocks, or with a tile that has another number of
blocks, numbers its links differently from the original, and the original's tables
then answer for the wrong links: a link that happens to have an entry there is drawn
as a road somewhere else in Europe, and the route line has a hole. ``rebuild`` writes
the tables for the new numbering: the entries of links that are where they were on
the original; for new links, on layer 0, an entry where the unit's own matching
(``UnitMatch``) would take another line (``shared_pairs``), and none otherwise.
``check`` is the desk check of a built disc.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Callable, Iterable, Optional

from .gdb import GdbError

HEAD_AT = 0x203                 # u16 number of tables, u32 directory offset, u32 directory size
ENTRY = 8                       # directory entry: u32 table offset, u32 table size
SUB = 10                        # per layer in a table: u32 offset, u32 size, u16 number of links
NO_KEY, NO_ELEMENT = 0xFFFFFFFF, 0x80000000     # the parser's state before the first reference


# -- the unit's numbering -------------------------------------------------------------------

@dataclass
class Numbering:
    """Where the unit looks for a link's entry (firmware ``CISGraVidTranslator``,
    0c2ca6e4 and 0c2ca950). A link is known to the unit by its block's number on the
    disc and the byte offset of its forward entry in the framed block. For the map it
    turns this into (table, offset in the table) in one of three ways, chosen from
    the disc's tile table:

    1. fewer than 32,768 blocks on the disc: the table is the block number, the
       offset the byte offset;
    2. otherwise, up to 32,766 level-1 blocks: the table is the block's place among
       the level-1 blocks of all tiles (counted in tile order), the offset the byte
       offset;
    3. otherwise (the original disc): a table holds two level-1 blocks; the offset
       is the byte offset halved, without its lowest bit, plus 16384 for the second
       block of the pair.
    """
    mode: int
    tables: int                         # the unit's table numbers are below this
    first: dict = field(default_factory=dict)       # tile -> number of its first level-1 block (mode 1: on the disc; 2, 3: among level-1 blocks)
    counts: dict = field(default_factory=dict)      # tile -> level-1 blocks

    def key(self, tile: int, block: int, offset: int) -> tuple:
        """(table, offset in the table) of the link whose forward entry is at byte
        ``offset`` of the framed level-1 block number ``block`` of the tile."""
        n = self.first[tile] + block
        if self.mode != 3:
            return n, offset & 0xFFFE
        return n >> 1, ((offset & 0x7FFC) >> 1) | (0x4000 if n & 1 else 0)

    def blocks(self) -> Iterable[tuple]:
        """(tile, block) of every level-1 block, in the unit's order."""
        for tile in sorted(self.first):
            for block in range(self.counts[tile]):
                yield tile, block


def numbering(rows: dict, tiles: int) -> Numbering:
    """The numbering of a disc whose tile table has these rows ({(tile, level):
    (block count, first block)}, ``subset.TileTable.rows`` or ``Subset.new_rows``)."""
    total = sum(rows[(t, lv)][0] for t in range(tiles) for lv in (1, 2, 3, 4))
    level1 = sum(rows[(t, 1)][0] for t in range(tiles))
    counts = {t: rows[(t, 1)][0] for t in range(tiles) if rows[(t, 1)][0]}
    if total < 0x8000:
        return Numbering(1, total, {t: rows[(t, 1)][1] for t in counts}, counts)
    if level1 > 0xFFFE:
        raise GdbError("%d level-1 blocks: more than the unit can number for the map" % level1)
    first, n = {}, 0
    for t in range(tiles):
        if t in counts:
            first[t] = n
            n += counts[t]
    if level1 <= 0x7FFE:
        return Numbering(2, level1 + 1, first, counts)
    return Numbering(3, (level1 + (level1 & 1) + 2) >> 1, first, counts)


def forward_offsets(payload: bytes) -> list:
    """Byte offsets, in the framed section, of the forward entries of the links of a
    VEKTORBLOCK payload (without frame), ascending: what the unit knows the block's
    links by."""
    from . import xac_vector as xv
    out = []
    words_of = struct.Struct(">H").unpack_from
    for start, end in xv.node_spans(payload):
        first = words_of(payload, start)[0]
        if first & 0x8000:
            short = (first >> 8) & 15
            at = start + 6
            count = (1 + words_of(payload, at)[0]) if short == 15 else short + ((first >> 12) & 1) + ((first >> 13) & 1)
        else:
            at, count = start + 4, 0
        at += 2 * count
        while at < end:
            w = words_of(payload, at)[0]
            if w == 0:
                break
            tag = w & 0xC000
            if tag == 0xC000:
                out.append(at + xv.FRAME_BYTES)
                at += 2
                while words_of(payload, at)[0] & 0x8000:
                    at += 2
                at += 2
            elif tag == 0x4000:
                at += 2
            elif tag == 0x8000:
                at += 4
            else:
                raise GdbError("bad link word in a vector block")
    return out


# -- one table ------------------------------------------------------------------------------

@dataclass
class Ref:
    """One reference as stored: the lead byte and its operands, the tile key and
    element number it resolves to, and the parser's state (tile key, element) before
    and after it."""
    lead: int
    key_bytes: bytes
    element_bytes: bytes
    range_bytes: bytes
    key: int
    element: int
    before: tuple
    after: tuple

    def points(self) -> tuple:
        """(first point, last point or None for the line's end)."""
        r, b = self.lead & 7, self.range_bytes
        if r == 0:
            return 0, None
        if r == 1:
            return 0, b[0]
        if r == 2:
            return b[0], None
        if r == 3:
            return b[0] & 15, b[0] >> 4
        if r == 4:
            return b[0], b[1]
        if r == 5:
            first, last = struct.unpack(">HH", b)
            return first, last or None
        first = b[0] if r == 6 else struct.unpack(">H", b)[0]
        return first, first + 1


RANGE_BYTES = (0, 1, 1, 1, 2, 4, 1, 2)


def ref(key: int, element: int, first: int = 0, last: Optional[int] = None) -> Ref:
    """A reference to points ``first`` to ``last`` (None: the line's end) of a line,
    its tile key and element number written in full."""
    if last is None:
        lead, points = (0, b"") if first == 0 else (2, bytes((first,))) if first < 256 else (5, struct.pack(">HH", first, 0))
    elif not first < last:
        raise GdbError("a reference runs from a point to a later one")
    elif last > 255:
        lead, points = (7, struct.pack(">H", first)) if last == first + 1 else (5, struct.pack(">HH", first, last))
    elif first == 0:
        lead, points = 1, bytes((last,))
    elif last == first + 1:
        lead, points = 6, bytes((first,))
    elif last < 16:
        lead, points = 3, bytes((last << 4 | first,))
    else:
        lead, points = 4, bytes((first, last))
    return Ref(0xE0 | lead, struct.pack(">I", key), struct.pack(">H", element), points, key, element, None, (key, element))


def parse_links(data: bytes, at: int = 0) -> tuple:
    """([(offset, [Ref])], end) of one layer's part of a table: u16 number of links,
    then per link a lead byte (bit 7: the offset is one byte, added to the link
    before; else three bytes; bits 5-0: number of references, 63: a byte follows, 255
    there: a u16 follows) and its references. A reference's lead byte: bits 7-6 the
    tile key (0 as before, 1 a signed byte doubled and added to the low half, 2 a
    signed byte doubled and added to the high half, 3 four bytes), bits 5-3 the
    element (0-3 added to the one before, 4 two bytes, 5 a signed byte added, 6 two
    less, 7 one less), bits 2-0 the points (``Ref.points``). Firmware 0c40b608."""
    count = struct.unpack_from(">H", data, at)[0]
    p = at + 2
    key, element, offset = NO_KEY, NO_ELEMENT, None
    out = []
    for _ in range(count):
        lead = data[p]
        if lead & 0x80:
            if offset is None:
                raise GdbError("the first link of a reference table has no offset")
            offset += data[p + 1]
            p += 2
        else:
            offset = int.from_bytes(data[p + 1:p + 4], "big")
            p += 4
        n = lead & 0x3F
        if n == 63:
            n = data[p]
            p += 1
            if n == 0xFF:
                n = struct.unpack_from(">H", data, p)[0]
                p += 2
        refs = []
        for _ in range(n):
            b = data[p]
            start = p = p + 1
            before = (key, element)
            form = b & 0xC0
            if form == 0x40:
                key = (key & 0xFFFF0000) | ((key + 2 * struct.unpack_from(">b", data, p)[0]) & 0xFFFF)
                p += 1
            elif form == 0x80:
                key = ((key + (struct.unpack_from(">b", data, p)[0] << 17)) & 0xFFFF0000) | (key & 0xFFFF)
                p += 1
            elif form == 0xC0:
                key = struct.unpack_from(">I", data, p)[0]
                p += 4
            key_end = p
            form = b & 0x38
            if form == 0x20:
                element = struct.unpack_from(">H", data, p)[0]
                p += 2
            elif form == 0x28:
                element += struct.unpack_from(">b", data, p)[0]
                p += 1
            elif form == 0x30:
                element -= 2
            elif form == 0x38:
                element -= 1
            else:
                element += form >> 3
            element_end = p
            p += RANGE_BYTES[b & 7]
            refs.append(Ref(b, bytes(data[start:key_end]), bytes(data[key_end:element_end]), bytes(data[element_end:p]),
                            key, element & 0xFFFF, before, (key, element)))
        out.append((offset, refs))
    return out, p


def encode_links(links: list) -> bytes:
    """One layer's part of a table from [(offset, [Ref])], offsets ascending. A
    reference is written as it was read while the parser's state before it is the one
    it was read in; where it is not (the first of a table, the first after a link
    that was left out) its tile key and element number are written in full."""
    out = bytearray(struct.pack(">H", len(links)))
    state, last = (NO_KEY, NO_ELEMENT), None
    for offset, refs in links:
        n = len(refs)
        lead = min(n, 63)
        if last is not None and 0 <= offset - last <= 0xFF:
            out += bytes((0x80 | lead, offset - last))
        else:
            out += bytes((lead,)) + offset.to_bytes(3, "big")
        last = offset
        if n >= 63:
            out += bytes((n,)) if n < 0xFF else b"\xff" + struct.pack(">H", n)
        for r in refs:
            if r.before == state:
                out += bytes((r.lead,)) + r.key_bytes + r.element_bytes + r.range_bytes
                state = r.after
            else:
                out += bytes((0xE0 | r.lead & 7,)) + struct.pack(">IH", r.key, r.element) + r.range_bytes
                state = (r.key, r.element)
    return bytes(out)


def encode_table(layers: list, at: int) -> bytes:
    """A table that starts at file offset ``at``: per layer its part's offset in the
    file, size and number of links, a zero u32, then the parts, each on a multiple of
    four bytes, as on the original. ``layers``: [[(offset, [Ref])]] per map layer."""
    return table_of([encode_links(links) for links in layers], [len(links) for links in layers], at)


def table_of(parts: list, counts: list, at: int) -> bytes:
    """``encode_table`` from the layers' encoded parts (``encode_links``, which do not
    depend on where the table goes) and their numbers of links."""
    head = bytearray(SUB * len(parts) + 4)
    body = bytearray()
    for i, part in enumerate(parts):
        body += bytes(-(at + len(head) + len(body)) % 4)
        struct.pack_into(">IIH", head, SUB * i, at + len(head) + len(body), len(part), counts[i])
        body += part
    return bytes(head + body)


class Tables:
    """The reference tables of a map display file; ``read(offset, size)`` reads it."""

    def __init__(self, read: Callable[[int, int], bytes]):
        self.read = read
        self.layers = read(0x24, 1)[0]
        self.count, self.offset, self.size = struct.unpack(">HII", read(HEAD_AT, 10))
        if self.size != ENTRY * self.count:
            raise GdbError("the reference table directory does not hold its %d tables" % self.count)
        self._directory = read(self.offset, self.size)
        self._last: dict = {}

    def entry(self, table: int) -> tuple:
        """(file offset, size) of a table; size 0: there is none."""
        return struct.unpack_from(">II", self._directory, ENTRY * table)

    @property
    def end(self) -> int:
        """Where the tables end in the file."""
        ends = [sum(self.entry(i)) for i in range(self.count) if self.entry(i)[1]]
        return max(ends) if ends else self.offset + self.size

    def raw(self, table: int) -> bytes:
        return self.read(*self.entry(table))

    def table(self, table: int) -> Optional[list]:
        """[{offset: [Ref]}] per layer, or None where the file has no such table."""
        if table in self._last:
            return self._last[table]
        at, size = self.entry(table) if 0 <= table < self.count else (0, 0)
        out = None
        if size:
            data = self.read(at, size)
            out = []
            for i in range(self.layers):
                part, part_size, count = struct.unpack_from(">IIH", data, SUB * i)
                links = {}
                if part and count:
                    parsed, end = parse_links(data, part - at)
                    if len(parsed) != count or end != part - at + part_size:
                        raise GdbError("reference table %d, layer %d: not read to its end" % (table, i))
                    for offset, refs in parsed:
                        links.setdefault(offset, []).extend(refs)
                out.append(links)
        if len(self._last) >= 4:
            self._last.pop(next(iter(self._last)))
        self._last[table] = out
        return out

    def lookup(self, numbering: Numbering, tile: int, block: int, offset: int, layer: int) -> list:
        """What the unit finds for a link on a map layer: [(tile key, element, first
        point, last point or None)]; empty without an entry or a table."""
        table, at = numbering.key(tile, block, offset)
        layers = self.table(table)
        if not layers or layer >= len(layers):
            return []
        return [(r.key, r.element) + r.points() for r in layers[layer].get(at, ())]


# -- entries for new links ------------------------------------------------------------------

def link_ends(disc, name: str, data: bytes) -> list:
    """Per vector block of the level-1 tile member ``name`` with the bytes ``data``:
    ``array('i')`` of (forward-entry offset, x and y of the link's start, x and y of
    its end) for each link, in map units."""
    import bisect
    from array import array
    from .geometry import GeometryDecoder
    from .xac_relayout import overlay
    if any(m.name == name for m in disc.members):
        view = overlay(disc, {name: data})
    else:
        view = overlay(disc, {}, {name: (data, next(m.name for m in disc.members if m.name.endswith("_1.xac")))})
    view.knownMap = True                        # bytes this build made, or the disc's own
    m = next(m for m in view.members if m.name == name)
    g = GeometryDecoder.decode(view, m)
    starts = [s.offset for s in view.inspect(m).sections if s.name == "VEKTORBLOCK"]
    out = [array("i") for _ in starts]
    for e in g.edges:
        block = bisect.bisect_right(starts, e.recordOffset) - 1
        p, q = g.points[e.from_], g.points[e.to]
        out[block].extend((e.recordOffset - starts[block], p.x, p.y, q.x, q.y))
    return out


def is_road_line(e) -> bool:
    """A line the unit's own matcher looks at: a polyline of categories 0 to 7
    (firmware ``0c3fff2c``)."""
    return e.form == 1 and e.attribute & 63 <= 7


class UnitMatch:
    """The unit's own matching of a link to the road lines of the most detailed map
    layer, for links without a table entry (firmware ``0c3f890c``): it goes through
    the road lines of the tile in element order and takes the first that has both of
    the link's end points among its points, exactly; the piece between them is
    painted. Only links with both ends in one tile are modelled here."""

    def __init__(self, gdb):
        self.gdb, self.layer = gdb, gdb.layer(0)
        self.clusters, self.tiles = {}, {}

    def tile(self, p: tuple) -> Optional[tuple]:
        """(tile key, [(element number, points)]) of the tile a point is in."""
        g, L = self.gdb, self.layer
        try:
            c = g.cluster_index_at(L, p[0], p[1])
        except GdbError:
            return None
        if c not in self.clusters:
            entries, dictionary = g.cluster(L, c)
            self.clusters[c] = [(g.tile_bounds(L, e), e, dictionary) for e in entries]
        for (x0, y0, x1, y1), e, dictionary in self.clusters[c]:
            if x0 <= p[0] < x1 and y0 <= p[1] < y1:
                if e.key not in self.tiles:
                    if len(self.tiles) > 512:
                        self.tiles.clear()
                    t = g.tile(L, e, dictionary)
                    self.tiles[e.key] = (e.key, [(i, [t.native(x, y) for x, y, _ in el.points])
                                                 for i, el in enumerate(t.elements) if is_road_line(el)])
                return self.tiles[e.key]
        return None

    def match(self, a: tuple, b: tuple) -> tuple:
        """("two tiles", None), ("no line", None) or (verdict, (tile key, element,
        first point, last point)) for the link from ``a`` to ``b``. Verdicts: "its
        line" (the two points are neighbours on the line taken, or on no line),
        "another line" (they are neighbours on a later line: a detour is painted),
        "round the ring" (the line taken has one of the points twice: the rest of
        the ring is painted)."""
        t, other = self.tile(a), self.tile(b)
        if t is None or other is None or t[0] != other[0]:
            return "two tiles", None
        taken = None
        beside = False
        for element, points in t[1]:
            i = j = -1
            for k, q in enumerate(points):
                if i >= 0 and j >= 0:
                    break
                if q == a:
                    i = k
                if q == b:
                    j = k
            if i < 0 or j < 0:
                continue
            if taken is None:
                taken = (element, min(i, j), max(i, j), points)
            elif abs(i - j) == 1:
                beside = True
        if taken is None:
            return "no line", None
        element, lo, hi, points = taken
        found = (t[0], element, lo, hi)
        if points.count(a) > 1 or points.count(b) > 1:
            return ("round the ring" if hi - lo > 1 else "its line"), found
        return ("its line" if hi - lo == 1 or not beside else "another line"), found


def new_road_lines(gdb, replace: dict, layer: int = 0):
    """(tile key, [(element number, [points in map units])]) of the road lines of each
    new tile of a layer; ``replace`` as ``gdb_writer.build_gdb`` takes it."""
    from .gdb import parse_tile_elements
    L = gdb.layer(layer)
    for (ly, cluster, key), data in replace.items():
        if ly != layer:
            continue
        if not isinstance(data, list):
            entries, _ = gdb.cluster(L, cluster)
            data = [(next(e for e in entries if e.key == key), data)]
        for entry, tile in data:
            if tile is None or len(tile) < 16:
                continue
            ox, oy = gdb.tile_origin(L, entry)
            lines = [(i, [(ox + (x << L.shift), oy + (y << L.shift)) for x, y, _ in e.points])
                     for i, e in enumerate(parse_tile_elements(tile, entry.bits)) if is_road_line(e)]
            if lines:
                yield entry.key, lines


def shared_pairs(key: int, lines: list, out: Optional[dict] = None) -> dict:
    """The pairs of points that more than one road line of a map tile holds: {(point,
    point), the lesser first: Ref or None}. Between such a pair the unit cannot tell
    by itself which line a link is drawn on (it takes the first line that has both
    points, so a side street that leaves a road and comes back to it is painted for
    the piece of road between), and the original gives the link a table entry that
    names the line: the one on which the two points are neighbours, from the first of
    them to the second. None: no line, or more than one, has them as neighbours.
    ``lines``: [(element number, [points])] of one tile, ``out``: a dict to add to."""
    out = {} if out is None else out
    at = {}
    for element, points in lines:
        for i, p in enumerate(points):
            at.setdefault(p, {}).setdefault(element, i)         # a point's first place on a line
    count = {element: len(points) for element, points in lines}
    together = {}                               # (line, line) -> the points both have
    for p, on in at.items():
        if len(on) > 1:
            elements = sorted(on)
            for i, e1 in enumerate(elements):
                for e2 in elements[i + 1:]:
                    together.setdefault((e1, e2), []).append(p)
    pairs = set()
    for points in together.values():
        if 2 <= len(points) <= 64:              # more: two lines drawn over each other
            points.sort()
            pairs.update((p, q) for i, p in enumerate(points) for q in points[i + 1:])
    for p, q in pairs:
        beside = [(e, at[p][e], at[q][e]) for e in at[p] if e in at[q] and abs(at[p][e] - at[q][e]) == 1]
        if len(beside) == 1:
            element, i, j = beside[0]
            lo, hi = min(i, j), max(i, j)
            out[(p, q)] = ref(key, element, lo, None if hi == count[element] - 1 else hi)
        else:
            out[(p, q)] = None
    return out


def entries_of(ends, pairs: dict) -> dict:
    """{forward-entry offset: [Ref]} for the links of a block (``link_ends``) that run
    between a pair of ``shared_pairs`` with a line of its own."""
    out = {}
    for i in range(0, len(ends), 5):
        offset, ax, ay, bx, by = ends[i:i + 5]
        a, b = (ax, ay), (bx, by)
        r = pairs.get((a, b) if a < b else (b, a))
        if r is not None:
            out[offset] = [r]
    return out


TABLES_A_JOB = 1024                 # tables written again by one process of ``rebuild``


def rebuild(source: Tables, old: Numbering, new: Numbering, kept: Callable[[int, int], Optional[list]],
            dropped=frozenset(), report: Optional[dict] = None, entries=None, workers: int = 1) -> tuple:
    """(number of tables, directory and tables) for a disc numbered ``new``, from the
    tables ``source`` of a disc numbered ``old``; the bytes go where the source's
    directory starts. ``kept(tile, block)``: the byte offsets of the forward entries
    of a level-1 block of the new disc (``forward_offsets``) when its links are where
    they are in block ``block`` of the same tile on the source disc, else None. Such
    a link takes its entries along. A block of new links gets a table without
    entries, so the unit draws their route line without the tables; a link whose
    entry names a map tile in ``dropped`` (tile keys whose content is new) loses its
    entry on that layer for the same reason. Block numbers that are not level-1
    blocks have no table, as the original's last table number.

    ``entries(tile, block)``: {forward-entry offset: [Ref]} for layer 0 of a block of
    new links (``entries_of``), or None.

    ``workers`` > 1: the tables are read and written again in that many forked
    processes at once (the original has 28,383 tables with 51 million entries, four
    minutes on one core), ``TABLES_A_JOB`` tables a process; the bytes are the same.

    ``report`` receives counts."""
    layers = source.layers
    start = source.offset + ENTRY * new.tables
    directory = bytearray(ENTRY * new.tables)
    body = bytearray()
    stats = {"tables": 0, "blocks_kept": 0, "blocks_new": 0, "links": [0] * layers, "links_dropped": [0] * layers,
             "links_new": 0, "parts_beyond_64k": 0}
    groups = []                         # (table, its blocks) in the unit's order
    for tile, block in new.blocks():
        table = new.key(tile, block, 0)[0]
        if not groups or groups[-1][0] != table:
            groups.append((table, []))
        groups[-1][1].append((tile, block))

    def some(span) -> tuple:
        """The tables ``groups[span[0]:span[1]]``: [(table, each layer's part, each
        layer's number of links)] and their counts."""
        count = {"blocks_kept": 0, "blocks_new": 0, "links": [0] * layers, "links_dropped": [0] * layers, "links_new": 0}
        out = []
        for table, blocks in groups[span[0]:span[1]]:
            content = [{} for _ in range(layers)]
            for tile, block in blocks:
                offsets = kept(tile, block)
                if offsets is None or block >= old.counts.get(tile, 0):
                    count["blocks_new"] += 1
                    for offset, refs in ((entries and entries(tile, block)) or {}).items():
                        content[0][new.key(tile, block, offset)[1]] = refs
                        count["links_new"] += 1
                    continue
                count["blocks_kept"] += 1
                for offset in offsets:
                    from_table, from_at = old.key(tile, block, offset)
                    was = source.table(from_table)
                    if was is None:
                        continue
                    at = new.key(tile, block, offset)[1]
                    for i in range(layers):
                        refs = was[i].get(from_at)
                        if not refs:
                            continue
                        if any(r.key in dropped for r in refs):
                            count["links_dropped"][i] += 1
                            continue
                        if at in content[i]:
                            raise GdbError("two links of a block at one place in a reference table")
                        content[i][at] = refs
                        count["links"][i] += 1
            out.append((table, [encode_links(sorted(links.items())) for links in content], [len(links) for links in content]))
        return out, count

    spans = [(i, min(i + TABLES_A_JOB, len(groups))) for i in range(0, len(groups), TABLES_A_JOB)]
    if workers > 1 and len(spans) > 1:
        from .memory import run_forked
        done = iter(run_forked(some, spans, workers))
    else:
        done = map(some, spans)
    for tables, count in done:
        for table, parts, counts in tables:
            at = start + len(body)
            data = table_of(parts, counts, at)
            if max(struct.unpack_from(">I", data, SUB * i)[0] for i in range(layers)) - at > 0xFFFF:
                stats["parts_beyond_64k"] += 1                      # the unit does not read such a part
            struct.pack_into(">II", directory, ENTRY * table, at, len(data))
            body.extend(data)
            stats["tables"] += 1
        for k, v in count.items():
            stats[k] = [a + b for a, b in zip(stats[k], v)] if isinstance(v, list) else stats[k] + v
    if report is not None:
        report.update(stats, mode=new.mode, numbered_tables=new.tables, bytes=len(directory) + len(body))
    return new.tables, bytes(directory) + bytes(body)


# -- desk check -----------------------------------------------------------------------------

def _blocks_of(disc, table, tile: int) -> list:
    """The forward-entry offsets of each level-1 block of a tile of a disc."""
    from .subset import _sections_of
    name = "ED722_%s_1.xac" % table.codes[tile]
    m = next((m for m in disc.members if m.name == name), None)
    if m is None:
        return []
    raw = disc.read(m.offset, m.size)
    return [forward_offsets(raw[at + 20:at + size]) for section, at, size in _sections_of(raw) if section == "VEKTORBLOCK"]


class _Lines:
    """The number of points of each road line of a map file, by (tile key, element)."""

    def __init__(self, gdb):
        from .gdb import split_key
        self.gdb, self.split, self.tiles = gdb, split_key, {}

    def points(self, key: int, element: int) -> Optional[int]:
        """Points of the line, None where the file has no such tile or line."""
        if key not in self.tiles:
            g = self.gdb
            counts = None
            layer, x, y = self.split(key)
            if layer < g.header.layer_count:
                L = g.layer(layer)
                cx, cy = x >> L.pot_x, y >> L.pot_y
                if cx < L.clusters_x and cy < L.clusters_y:
                    entries, dictionary = g.cluster(L, cy * L.clusters_x + cx)
                    e = next((e for e in entries if e.key == key), None)
                    if e is not None:
                        counts = [len(el.points) if el.form_name == "polyline" else None for el in g.tile(L, e, dictionary).elements]
            if len(self.tiles) > 4096:
                self.tiles.clear()
            self.tiles[key] = counts
        counts = self.tiles[key]
        return counts[element] if counts is not None and element < len(counts) else None

    def piece(self, key: int, element: int, first: int, last: Optional[int]) -> Optional[list]:
        """The points of a piece of a line in map units, None where there is none."""
        g = self.gdb
        layer, x, y = self.split(key)
        if layer >= g.header.layer_count:
            return None
        L = g.layer(layer)
        cx, cy = x >> L.pot_x, y >> L.pot_y
        if not (cx < L.clusters_x and cy < L.clusters_y):
            return None
        entries, dictionary = g.cluster(L, cy * L.clusters_x + cx)
        e = next((e for e in entries if e.key == key), None)
        if e is None:
            return None
        t = g.tile(L, e, dictionary)
        if element >= len(t.elements):
            return None
        points = [t.native(x, y) for x, y, _ in t.elements[element].points]
        return points[first:] if last is None else points[first:last + 1]


def check(disc, source=None, lines: bool = True, progress=None) -> dict:
    """Desk check of the reference tables of a disc against its own routing blocks:
    the tables are numbered as the unit will look for them, every table reads to its
    end, every entry belongs to a link of its block, and (``lines``) every reference
    names a road line of the disc's own map with the points it gives. With ``source``
    (the disc this one was built from) also: a block whose links are where they are
    on the source finds what it found there, or nothing. Any other block holds new
    links: on layers above 0 they find nothing; on layer 0 an entry must name the
    piece of line between the link's own two end points, and a link without an entry
    is matched as the unit will match it (``UnitMatch``): painted on another line or
    round a ring is a problem. Without ``source`` every block is checked that way.
    Returns counts; ``problems`` lists what is wrong (empty: all is well)."""
    from .gdb import GdbFile
    from .subset import tile_table
    table = tile_table(disc, strict=False)
    n = numbering(table.rows, len(table.codes))
    gdb = GdbFile.from_disc(disc)
    tables = Tables(gdb.read)
    layers = tables.layers
    out = {"mode": n.mode, "tables_numbered": n.tables, "tables_in_file": tables.count, "tables_with_content": 0,
           "blocks": 0, "links": 0, "entries": [0] * layers, "references": [0] * layers, "problems": []}
    problems = out["problems"]

    def problem(text):
        if len(problems) < 50:
            problems.append(text)
    if tables.count != n.tables:
        problem("the file has %d tables, the unit numbers %d" % (tables.count, n.tables))
    first_cluster = min(c.offset for L in gdb.layers() for c in L.clusters if not c.empty)
    if not tables.end <= first_cluster < tables.end + 4:
        problem("the tables end at %d, the clusters start at %d" % (tables.end, first_cluster))
    out["tables_with_content"] = sum(1 for t in range(tables.count) if tables.entry(t)[1])
    found = _Lines(gdb) if lines else None
    unit = UnitMatch(gdb)
    out["new_links"] = {"blocks": 0, "entries": 0}
    old = was = was_table = None
    if source is not None:
        was_table = tile_table(source, strict=False)
        old = numbering(was_table.rows, len(was_table.codes))
        was = Tables(GdbFile.from_disc(source).read)
        out.update(blocks_as_source=0, entries_as_source=[0] * layers, entries_left_out=[0] * layers)
    seen = {}                                   # table -> the offsets its blocks' links may have
    tiles = sorted(n.first)
    for done, tile in enumerate(tiles):
        if progress:
            progress(done, len(tiles), table.codes[tile])
        blocks = _blocks_of(disc, table, tile)
        if len(blocks) != n.counts[tile]:
            problem("tile %s: %d level-1 blocks, the tile table says %d" % (table.codes[tile], len(blocks), n.counts[tile]))
            continue
        before = _blocks_of(source, was_table, was_table.codes.index(table.codes[tile])) if source is not None and \
            table.codes[tile] in was_table.codes else []
        source_tile = was_table.codes.index(table.codes[tile]) if before else None
        ends = None
        for block, offsets in enumerate(blocks):
            out["blocks"] += 1
            out["links"] += len(offsets)
            number = n.key(tile, block, 0)[0]
            content = tables.table(number)
            if content is None:
                problem("tile %s block %d: no table %d" % (table.codes[tile], block, number))
                continue
            keys = {n.key(tile, block, o)[1]: o for o in offsets}
            if len(keys) != len(offsets):
                problem("tile %s block %d: two links at one place of table %d" % (table.codes[tile], block, number))
            seen.setdefault(number, set()).update(keys)
            same = source is not None and block < len(before) and before[block] == offsets
            if same:
                out["blocks_as_source"] += 1
            else:
                if ends is None:
                    m = next(m for m in disc.members if m.name == "ED722_%s_1.xac" % table.codes[tile])
                    ends = link_ends(disc, m.name, disc.read(m.offset, m.size))
                out["new_links"]["blocks"] += 1
                where = ends[block]
                for i in range(0, len(where), 5):
                    offset, a, b = where[i], (where[i + 1], where[i + 2]), (where[i + 3], where[i + 4])
                    refs = content[0].get(n.key(tile, block, offset)[1])
                    if refs:
                        out["new_links"]["entries"] += 1
                        piece = [found.piece(r.key, r.element, *r.points()) for r in refs] if found else []
                        if found and (len(refs) != 1 or not piece[0] or {piece[0][0], piece[0][-1]} != {a, b}):
                            problem("tile %s block %d offset %d: the entry's piece does not run between the link's ends" % (
                                table.codes[tile], block, offset))
                        continue
                    if a == b:
                        continue
                    verdict, taken = unit.match(a, b)
                    out["new_links"][verdict] = out["new_links"].get(verdict, 0) + 1
                    if verdict in ("another line", "round the ring"):
                        problem("tile %s block %d offset %d: without an entry the unit paints %s (%08x #%d points %d to %d)" % (
                            (table.codes[tile], block, offset, verdict) + taken))
            places = [(at, offset, old.key(source_tile, block, offset)[1] if same else None) for at, offset in keys.items()]
            before_layers = was.table(old.key(source_tile, block, 0)[0]) if same else None
            for layer in range(layers):
                here = content[layer]
                there = before_layers[layer] if before_layers else {}
                if not here and not there:
                    continue
                for at, offset, old_at in places:
                    refs = here.get(at)
                    then = there.get(old_at) if same else None
                    if not refs:
                        if then:
                            out["entries_left_out"][layer] += 1
                        continue
                    out["entries"][layer] += 1
                    out["references"][layer] += len(refs)
                    now = [(r.key, r.element) + r.points() for r in refs]
                    if same:
                        if then and now == [(r.key, r.element) + r.points() for r in then]:
                            out["entries_as_source"][layer] += 1
                        else:
                            problem("tile %s block %d offset %d layer %d: %s, on the source %s" % (
                                table.codes[tile], block, offset, layer, now[:2],
                                then and [(r.key, r.element) + r.points() for r in then][:2]))
                    elif source is not None and layer:
                        problem("tile %s block %d offset %d layer %d: an entry for a new link" % (
                            table.codes[tile], block, offset, layer))
                    if found:
                        for key, element, first, last in now:
                            points = found.points(key, element)
                            if points is None:
                                problem("tile %s block %d offset %d layer %d: no road line %08x #%d on the map" % (
                                    table.codes[tile], block, offset, layer, key, element))
                            elif max(first, last or 0) >= points:
                                problem("tile %s block %d offset %d layer %d: line %08x #%d has %d points, not %s" % (
                                    table.codes[tile], block, offset, layer, key, element, points, (first, last)))
    for number, keys in seen.items():
        content = tables.table(number)
        for layer in range(layers):
            extra = set(content[layer]) - keys
            if extra:
                problem("table %d layer %d: %d entries of no link (e.g. offset %d)" % (number, layer, len(extra), min(extra)))
    for number in range(tables.count):
        if tables.entry(number)[1] and number not in seen:
            problem("table %d belongs to no level-1 block" % number)
    return out


def link_report(disc, code: str, a: tuple, b: tuple, within: int = 25) -> list:
    """What the unit finds for the level-1 links of tile ``code`` that run between the
    points ``a`` and ``b`` (map units, either way round, each end within ``within``
    units): [{"block", "offset", "from", "to", "layers": [[(tile key, element, first
    point, last point or None, the piece's points)] per layer]}]. For a desk check of
    one place: an empty layer is drawn without the tables."""
    import bisect
    import math
    from .gdb import GdbFile, split_key
    from .geometry import GeometryDecoder
    from .subset import tile_table
    table = tile_table(disc, strict=False)
    n = numbering(table.rows, len(table.codes))
    if code not in table.codes:
        raise GdbError("no routing tile %r on this disc: give the routing tile's code, such as CZ0E "
                       "(from the member ED722_CZ0E_1.xac), not a map tile key" % code)
    tile = table.codes.index(code)
    gdb = GdbFile.from_disc(disc)
    tables = Tables(gdb.read)
    m = next((m for m in disc.members if m.name == "ED722_%s_1.xac" % code), None)
    if m is None:
        raise GdbError("routing tile %s has no level-1 member on this disc" % code)
    g = GeometryDecoder.decode(disc, m)
    starts = [s.offset for s in disc.inspect(m).sections if s.name == "VEKTORBLOCK"]

    def near(p, q):
        return math.hypot(p.x - q[0], p.y - q[1]) <= within

    def piece(key, element, first, last):
        layer, x, y = split_key(key)
        L = gdb.layer(layer)
        entries, dictionary = gdb.cluster(L, (y >> L.pot_y) * L.clusters_x + (x >> L.pot_x))
        e = next((e for e in entries if e.key == key), None)
        if e is None:
            return None
        t = gdb.tile(L, e, dictionary)
        if element >= len(t.elements):
            return None
        points = [t.native(x, y) for x, y, _ in t.elements[element].points]
        return points[first:] if last is None else points[first:last + 1]
    out = []
    for e in g.edges:
        p, q = g.points[e.from_], g.points[e.to]
        if not ((near(p, a) and near(q, b)) or (near(p, b) and near(q, a))):
            continue
        block = bisect.bisect_right(starts, e.recordOffset) - 1
        offset = e.recordOffset - starts[block]
        layers = [[r + (piece(*r),) for r in tables.lookup(n, tile, block, offset, layer)] for layer in range(tables.layers)]
        out.append({"block": block, "offset": offset, "from": (p.x, p.y), "to": (q.x, q.y), "layers": layers})
    return out
