"""Region subsets of the disc (ROADMAP M6b).

The disc's 2,905 tiles belong to 16 regions (the ``n`` in ``ED722_n.poi``, ``.ort``,
``.plz``, ``ED722_n_3.b`` …; region 0 is France with Monaco and Andorra, 1 Belgium,
3 Luxembourg, 14 Germany, 6 eastern Europe, …). Every tile is in exactly one region and
the per-region members only refer to tiles of their own region, so a subset of whole
regions keeps them consistent: kept regions keep their members, removed regions lose them.

What a subset changes:

* the ``_1``/``_2`` tiles of removed regions, their ``.b``/``.v`` containers and their
  global POIs (``.poi``) are left out; ``.ort``/``.plz`` stay (they name tiles only by
  tile number), as do the LIT and the GDB (not cut yet);
* **global block numbers are compacted**: they run through the disc tile by tile (levels
  1 to 4 of a tile together, tile numbers rising), without gaps, and 64,729 of the 65,536
  u16 numbers are in use. Holders rewritten: vector block headers (+32 own number, +34 the
  first block of the tile's level) in ``_1``, ``_2`` and ``.b``; the tile header (u32 at
  framed +108); the ``XAC-STRUKTUR L1–L4`` rows (+16 count, +18 first block); the block
  total in ``XACDB HEADER`` (+78); border tails of every kept tile and level; global POI
  references;
* a removed tile keeps its tile number and its rows, written in the form the disc uses
  for a level without roads (empty box, count 0, first block = the next number); its
  level-4 unit in ``ED722_4.b`` (which holds every tile's level-4 unit) becomes an empty
  unit as on the disc; border tail slots that named its nodes become empty slots.

* the lists of ``L4 LOAD TABLE`` (which regions' level-3/4 data a route between two
  countries needs) name only the kept regions (``compact_l4_load_table``);
* the rows of ``NACHBARN`` (the tiles a tile's border slots lead to) name only kept
  tiles: the unit loads level 2 of every tile in the rows of a trip's first and last
  tile, and finds no route when one is not on the disc (``patch_neighbours``);
* the cells of removed tiles in ``ED722.ras`` (the tile of every 1 km cell) are cells no
  tile owns: the unit loads level 1 of every tile around a position (``patch_raster``).

Not changed (references to removed tiles by tile number stay):
``FE GRUPPEN``, ``L3 GRUPPEN``, ``FE_MIX_INFO``, ``VIA-LISTE``, the base
``XAC-STRUKTUR`` rows, ``.ort``, the LIT. Whether the unit accepts this is a
hardware question (docs/SUBSETS.md).
"""
from __future__ import annotations

import collections
from dataclasses import dataclass, field
from struct import pack, pack_into, unpack_from
from typing import Optional

from .core import demand

EMPTY_BOX = pack(">4i", 0x7FFFFFFF, 0x7FFFFFFF, -0x80000000, -0x80000000)
TOTAL_AT = 78               # XACDB HEADER (framed): number of vector blocks on the disc
NEAR = 16                   # border pair tolerance in check(), native units
# border pairs of the original far apart (SP39 on the Spanish coast and SP3A on the Canary
# Islands: a ferry, about 450 km); their slots are checked by block and offset only
FAR_PAIRS = {("SP39", "SP3A"), ("SP3A", "SP39")}
TILE_FIRST_AT = 108         # XAC HEADER (framed): u32 first block of the tile's level
LAST_BLOCK = 0xFFFE         # largest block number in use (0xFFFF: no block, in global POIs)
# on the working view of ``kept_members``: a border slot towards a left-out region (the
# crossing stays one for the build, which chooses levels 3 and 4 between crossings; the
# final renumbering empties it). Never a placeholder of ``spare_blocks``.
OUTSIDE = LAST_BLOCK


def _sections_of(raw: bytes, start: int = 0) -> list:
    """(name, offset, size incl. frame) of the framed sections of a member."""
    out, at = [], start
    while at + 20 <= len(raw):
        name = raw[at:at + 16].decode("latin-1").rstrip(" \0")
        size = unpack_from(">I", raw, at + 16)[0] + 20
        demand(at + size <= len(raw), "Section runs past the member")
        out.append((name, at, size))
        at += size
    demand(at == len(raw), "Member does not end on a section")
    return out


@dataclass
class TileTable:
    codes: list                         # tile number -> 4-letter code
    rows: dict                          # (tile, level) -> (count, first block)
    region: dict                        # tile -> region
    empty_row_tail: bytes = b""         # bytes 20-43 of a native row without roads

    @property
    def total(self) -> int:
        return sum(c for c, _ in self.rows.values())

    def tiles_of(self, regions) -> list:
        return sorted(t for t, r in self.region.items() if r in set(regions))


def tile_table(disc, strict: bool = True) -> TileTable:
    """The tile table of ``ED722.xah`` and each tile's region (from the per-region
    ``.b``/``.v``). On a subset disc the removed regions' members are gone, so their tiles
    have no region: pass ``strict=False`` there."""
    xah = next(m for m in disc.members if m.name == "ED722.xah")
    data = disc.read(xah.offset, xah.size)
    secs = {s.name: s for s in disc.inspect(xah).sections}
    base = secs["XAC-STRUKTUR"]
    n = (base.size - 24) // 84
    codes = [data[base.offset + 24 + 84 * t:base.offset + 28 + 84 * t].decode("latin-1") for t in range(n)]
    rows, tail = {}, b""
    for lv in (1, 2, 3, 4):
        s = secs["XAC-STRUKTUR L%d" % lv]
        demand((s.size - 24) // 44 == n, "Layer table has another tile count")
        for t in range(n):
            r = s.offset + 24 + 44 * t
            rows[(t, lv)] = unpack_from(">HH", data, r + 16)
            if not tail and rows[(t, lv)][0] == 0:
                tail = data[r + 20:r + 44]
    region = {}
    for m in disc.members:
        parts = m.name[:-2].split("_")
        if m.name.endswith((".b", ".v")) and len(parts) == 3:
            for t in _unit_tiles(disc.read(m.offset, min(m.size, 24 + 16 * 4096)), m.name.endswith(".b")):
                region[t] = int(parts[1])
    demand(not strict or len(region) == n, "A tile is in no region")
    return TileTable(codes, rows, region, tail)


def regions(disc, table: Optional[TileTable] = None) -> dict:
    """{region: {"countries": {prefix: tiles}, "tiles": n, "xac_bytes": n}}."""
    table = table or tile_table(disc)
    sizes = {m.name: m.size for m in disc.members}
    out = {}
    for t, r in table.region.items():
        e = out.setdefault(r, {"countries": collections.Counter(), "tiles": 0, "xac_bytes": 0})
        e["countries"][table.codes[t][:2]] += 1
        e["tiles"] += 1
        e["xac_bytes"] += sum(sizes.get("ED722_%s_%d.xac" % (table.codes[t], k), 0) for k in (1, 2))
    return out


def _unit_tiles(head: bytes, b: bool) -> list:
    n = unpack_from(">H", head, 22)[0]
    stride = 16 if b else 12
    return [unpack_from(">H", head, 24 + stride * i)[0] for i in range(n)]


# -- numbering ----------------------------------------------------------------------------

def spare_blocks(table: TileTable) -> list:
    """Block numbers no tile uses, for the extra blocks of tiles that grow
    (``osm_xac.build(spare=…)``). The largest u16 stays free: 2-byte global POI references
    use it for "no such block", and ``OUTSIDE`` marks a crossing towards a left-out region
    on a working view."""
    return list(range(table.total, OUTSIDE))


def renumbering(table: TileTable, keep: set, extra: Optional[dict] = None, counted: bool = False) -> tuple:
    """(new rows {(tile, level): (count, first)}, block map {old: new}) with the blocks of
    the kept tiles numbered again from 0, tile by tile, levels 1-4. ``extra`` maps (tile,
    level) to the out-of-sequence numbers of blocks added to that level (a tile that
    grew): they follow the level's own blocks. ``counted``: the table is read from a
    working view whose rows count those blocks already (and may count fewer blocks than
    the original, or hold tiles the original does not have)."""
    extra = extra or {}
    new_rows, bmap, nxt = {}, {}, 0
    for t in range(len(table.codes)):
        for lv in (1, 2, 3, 4):
            count, first = table.rows[(t, lv)]
            if t in keep and count:
                more = list(extra.get((t, lv), ()))
                ids = [first + i for i in range(count - len(more) if counted else count)] + more
                for i, old in enumerate(ids):
                    demand(old not in bmap, "Block number %d is used twice" % old)
                    bmap[old] = nxt + i
                new_rows[(t, lv)] = (len(ids), nxt)
                nxt += len(ids)
            else:
                demand((t, lv) not in extra, "Extra blocks for a level that is left out or empty")
                new_rows[(t, lv)] = (0, None)
    demand(nxt - 1 <= LAST_BLOCK, "The disc has more vector blocks than block numbers (%d)" % nxt)
    # a row without blocks names the next number in sequence
    order = [(t, lv) for t in range(len(table.codes)) for lv in (1, 2, 3, 4)]
    following = nxt
    for key in reversed(order):
        count, first = new_rows[key]
        if count:
            following = first
        else:
            new_rows[key] = (0, following)
    return new_rows, bmap


# -- vector blocks ------------------------------------------------------------------------

def patch_block(payload: bytes, bmap: dict, outside: Optional[int] = None) -> bytes:
    """A VEKTORBLOCK payload (without frame) with its own and its tile's first block number
    and every border tail slot renumbered; slots naming a removed block become empty, or
    with ``outside`` name that block number (``OUTSIDE``, ``kept_members``).

    The slots are patched in place (``xac_vector.border_tails``). The first version,
    which parsed and encoded the whole block, is kept in tests/test_subset.py; both give
    the same bytes."""
    from . import xac_vector as xv
    out = bytearray(payload)
    own, first = unpack_from(">HH", payload, 32)
    pack_into(">HH", out, 32, bmap[own], bmap[first])
    for at, before in xv.border_tails(payload):
        tail = list(before)
        for k in range(4):
            bid, word = tail[1 + 2 * k], tail[2 + 2 * k]
            if bid == 0 and word & 0x7FFF == 0:
                continue                                        # empty slot
            if bid in bmap:
                tail[1 + 2 * k] = bmap[bid]
            elif outside is not None:
                tail[1 + 2 * k] = outside
            else:
                tail[1 + 2 * k], tail[2 + 2 * k] = 0, (0x8000 if k < 3 else 0)
        if tail != before:
            pack_into(">9H", out, at, *tail)
    return bytes(out)


def patch_tile(raw: bytes, bmap: dict, first: int, outside: Optional[int] = None) -> bytes:
    """A ``_1``/``_2`` tile member with its block numbers renumbered (same size); ``first``
    is the new first block of the tile's level (from its row)."""
    out = bytearray(raw)
    for name, at, size in _sections_of(raw):
        if name == "XAC HEADER":
            pack_into(">I", out, at + TILE_FIRST_AT, first)
        elif name == "VEKTORBLOCK":
            out[at + 20:at + size] = patch_block(raw[at + 20:at + size], bmap, outside)
    return bytes(out)


def patch_container(raw: bytes, bmap: dict, keep: set, empty_names: Optional[bytes],
                    outside: Optional[int] = None) -> bytes:
    """A ``.b`` container: kept tiles' units renumbered, other units emptied (a smart
    header and an empty ZF-NAMEN, as the disc stores a tile without roads at a level)."""
    secs = _sections_of(raw)
    demand(secs[0][0] == "VERYSMART XAC HD", "Not a smart container")
    head = raw[:secs[0][2]]
    count = unpack_from(">H", head, 22)[0]
    entries = [unpack_from(">HHIII", head, 24 + 16 * i) for i in range(count)]
    units, cur = [], None
    for name, at, size in secs[1:]:
        if name == "SMART XAC HEADER":
            cur = [unpack_from(">H", raw, at + 22)[0], [(name, at, size)]]
            units.append(cur)
        else:
            cur[1].append((name, at, size))
    demand([u[0] for u in units] == [e[0] for e in entries], "Container units out of directory order")
    body, new_entries = bytearray(), []
    at0 = len(head)
    for (tile, parts), e in zip(units, entries):
        if tile in keep:
            data = []
            for name, at, size in parts:
                sec = raw[at:at + size]
                if name == "VEKTORBLOCK":
                    sec = sec[:20] + patch_block(sec[20:], bmap, outside)
                data.append((name, sec))
        else:
            demand(empty_names is not None, "No empty unit to copy")
            data = [(parts[0][0], raw[parts[0][1]:parts[0][1] + parts[0][2]]), ("ZF-NAMEN", empty_names)]
        start = at0 + len(body)
        offset = start + len(data[0][1])
        vsize = sum(len(s) for n, s in data if n == "VEKTORBLOCK")
        nsize = sum(len(s) for n, s in data if n == "ZF-NAMEN")
        for _, s in data:
            body += s
        new_entries.append((tile, e[1], offset, vsize, nsize))
    head = bytearray(head)
    for i, e in enumerate(new_entries):
        pack_into(">HHIII", head, 24 + 16 * i, *e)
    return bytes(head) + bytes(body)


def empty_unit_names(raw_container: bytes) -> bytes:
    """The ZF-NAMEN section of an empty unit of a ``.b`` container on the disc."""
    head = raw_container[:24]
    count = unpack_from(">H", head, 22)[0]
    for i in range(count):
        tile, _, off, vsize, nsize = unpack_from(">HHIII", raw_container, 24 + 16 * i)
        if vsize == 0 and nsize:
            return raw_container[off:off + nsize]
    raise ValueError("no empty unit in this container")


# -- global POIs, XAH ---------------------------------------------------------------------

def patch_global_pois(raw: bytes, bmap: dict) -> tuple:
    """A ``.poi`` member with every link reference renumbered; references into removed
    tiles get the largest number of their width (no such block). Returns (bytes, how
    many references named a removed block).

    A reference keeps its width, unless its new number needs more: region 6 has five
    one-byte references into Albania's first blocks, which come after block 255 once its
    tiles from OSM have 20-30 blocks each (Balkans build, Dec 12). Then the section is
    written again with that reference wider (``xac_refs.rewrite_global_pois``; the
    records, the block table and the sizes follow) and the member grows."""
    from .xac_refs import _poi_reference_positions, _width, rewrite_global_pois
    out, lost = bytearray(raw), 0
    grown = []                          # (section at, size, new payload)
    for name, at, size in _sections_of(raw):
        if name != "GLOBAL POIS":
            continue
        payload = raw[at + 20:at + size]
        changes, wider = {}, False
        for k, (pos, pw, ow) in enumerate(_poi_reference_positions(payload, True)):
            p = at + 20 + pos
            block = int.from_bytes(raw[p:p + pw], "big")
            if block in bmap:
                new = bmap[block]
            else:
                new, lost = (1 << (8 * pw)) - 1, lost + 1
            changes[k] = (new, int.from_bytes(raw[p + pw:p + pw + ow], "big"))
            if block not in bmap or _width(new, 4) <= pw:
                out[p:p + pw] = new.to_bytes(pw, "big")
            else:
                wider = True
        if wider:
            grown.append((at, size, rewrite_global_pois(payload, changes)))
    for at, size, payload in sorted(grown, reverse=True):
        out[at + 16:at + size] = pack(">I", len(payload)) + payload
    return bytes(out), lost


# ``L4 LOAD TABLE`` in ED722.xah (offsets from the start of the framed section, big-endian):
# +20 u16 1, u16 0, u32 N (keys), u32 offset of the keys (36), u32 offset of the lists
# (136); at the keys N u16 country keys (the 'LD' keys of FE GRUPPEN); at the lists
# N*(N+1)/2 lists of region numbers (0-15), each ended by 0xFFFF. The firmware (V19,
# 0c31371c) stores list(i, j) for i = 0..N-1, j = i, i-1, ..., 0 and reads list(max, min)
# for a pair of key indices; it only asks whether a region is in a list and never reads
# past the last terminator. A region not in a pair's list is not loaded for that pair.
L4_TABLE = "L4 LOAD TABLE"
L4_KEYS_AT = 36
L4_KEYS = 49                # keys on the ED722 discs (1,225 lists)
REGIONS = 16
END = 0xFFFF


def l4_list_index(a: int, b: int) -> int:
    """Position of the list for the pair of key indices (a, b) (order does not matter)."""
    i, j = max(a, b), min(a, b)
    return i * (i + 1) // 2 + (i - j)


def l4_load_table(section: bytes, count: Optional[int] = None) -> tuple:
    """(keys, lists) of a framed ``L4 LOAD TABLE`` section; raises unless the layout is
    the expected one (``count``: the number of keys, when known)."""
    demand(len(section) >= L4_KEYS_AT and section[:16].decode("latin-1").rstrip(" \0") == L4_TABLE,
           "Not an L4 LOAD TABLE section")
    demand(unpack_from(">I", section, 16)[0] + 20 == len(section), "L4 LOAD TABLE: frame size differs")
    one, zero, n, keys_at, lists_at = unpack_from(">HHIII", section, 20)
    demand((one, zero) == (1, 0), "L4 LOAD TABLE: unknown header")
    demand(n > 0 and (count is None or n == count), "L4 LOAD TABLE: unexpected number of keys (%d)" % n)
    demand(keys_at == L4_KEYS_AT and keys_at + 2 * n <= lists_at <= len(section) and lists_at % 2 == 0,
           "L4 LOAD TABLE: keys or lists not where expected")
    demand(not any(section[keys_at + 2 * n:lists_at]), "L4 LOAD TABLE: padding after the keys is not zero")
    keys = list(unpack_from(">%dH" % n, section, keys_at))
    lists, cur, at = [], [], lists_at
    while len(lists) < n * (n + 1) // 2:
        demand(at + 2 <= len(section), "L4 LOAD TABLE: fewer lists than pairs of keys")
        v = unpack_from(">H", section, at)[0]
        at += 2
        if v == END:
            lists.append(cur)
            cur = []
        else:
            demand(v < REGIONS, "L4 LOAD TABLE: region number %d" % v)
            cur.append(v)
    demand(not any(section[at:]), "L4 LOAD TABLE: data after the last list")
    return keys, lists


def compact_l4_load_table(section: bytes, keep_regions, count: Optional[int] = None) -> bytes:
    """The framed ``L4 LOAD TABLE`` section with every list naming only ``keep_regions``
    (order kept; a list left without regions is just its terminator). The section keeps
    its size: the lists are written from their offset and the rest is zeros. Keeping every
    region named gives the same bytes."""
    _, lists = l4_load_table(section, count)
    lists_at = unpack_from(">I", section, 32)[0]
    keep = set(keep_regions)
    body = b"".join(pack(">%dH" % (len(k) + 1), *k, END) for k in ([r for r in l if r in keep] for l in lists))
    out = section[:lists_at] + body
    demand(len(out) <= len(section), "L4 LOAD TABLE grew")
    return out + bytes(len(section) - len(out))


def l4_absent_region_lists(section: bytes, present) -> int:
    """How many lists of a framed ``L4 LOAD TABLE`` section name a region not in ``present``."""
    present = set(present)
    return sum(1 for l in l4_load_table(section)[1] if any(r not in present for r in l))


def patch_neighbours(section: bytes, keep: set) -> bytes:
    """``NACHBARN`` (framed) of a subset: the row of a kept tile names only kept tiles, the
    row of a left-out tile is empty, the disc's form for a tile without roads. A row is the
    tiles a tile's level-1 border slots name (docs/TILES.md), and those slots are empty
    now. The unit loads the level-2 member of every tile in the rows of the tiles a trip
    starts and ends in, before it searches: with a left-out tile in the row it reports
    "file 'ED722_BG00_2.xac' not found on disc" and finds no route at all (Serres beside
    Bulgaria on a disc of Greece alone, Dec 29; docs/SUBSETS.md). The same bytes when
    nothing is left out."""
    from .tile_split import neighbour_rows, neighbours_section
    rows = neighbour_rows(section)
    new = {t: [n for n in ns if n in keep] if t in keep else [] for t, ns in rows.items()}
    return section if new == rows else neighbours_section(section, new)


RASTER = "ED722.ras"
RASTER_CELLS_AT = 56        # ``DB RASTERINFOS``: one u16 per 1 km cell from here, the tile that owns it
NO_TILE = 0xFFFE            # a cell no tile owns (the sea, the ground beyond the map)


def patch_raster(raw: bytes, keep: set) -> bytes:
    """``ED722.ras`` of a subset: the cells of left-out tiles are cells no tile owns, as
    beyond the edge of the map. The unit reads the cells around a position and loads level
    1 of every tile it finds there, before it looks for the nearest road: within about a
    kilometre of a left-out tile it reported "file 'ED722_BG00_1.xac' not found on disc"
    and took no start or destination at all (Promachonas at the Bulgarian border on a
    disc of Greece alone, Dec 29). The same bytes when nothing is left out."""
    import array
    import sys
    demand(raw[:14] == b"DB RASTERINFOS" and (len(raw) - RASTER_CELLS_AT) % 2 == 0, "Unsupported database raster")
    cells = array.array("H", raw[RASTER_CELLS_AT:])
    demand(cells.itemsize == 2, "No 16-bit array type")
    little = sys.byteorder == "little"
    if little:
        cells.byteswap()
    gone = set(cells) - set(keep) - {NO_TILE}
    if not gone:
        return raw
    table = list(range(0x10000))
    for t in gone:
        table[t] = NO_TILE
    cells = array.array("H", map(table.__getitem__, cells))
    if little:
        cells.byteswap()
    return raw[:RASTER_CELLS_AT] + cells.tobytes()


def raster_cells_left_out(raw: bytes, table: TileTable, regions=None) -> int:
    """Cells of ``ED722.ras`` owned by a tile that is not on the disc (see
    ``neighbours_left_out``)."""
    import array
    import sys
    here = set(table.region.values()) if regions is None else set(regions)
    cells = array.array("H", raw[RASTER_CELLS_AT:])
    if sys.byteorder == "little":
        cells.byteswap()
    gone = {t for t in set(cells) - {NO_TILE} if table.region.get(t) not in here}
    return sum(1 for t in cells if t in gone) if gone else 0


def neighbours_left_out(section: bytes, table: TileTable, regions=None) -> int:
    """Entries of ``NACHBARN`` rows of the tiles on the disc that name a tile which is not
    on it: one of a region whose containers are gone (``regions``: the regions on the
    disc, by default those of the table). A tile without roads may be named: the original
    has two such entries (``GR0U`` names ``GR3O`` and ``GR3M``, whose members are there)."""
    from .tile_split import neighbour_rows
    here = set(table.region.values()) if regions is None else set(regions)
    there = {t for t in range(len(table.codes)) if table.region.get(t) in here}
    return sum(n not in there for t, ns in neighbour_rows(section).items() if t in there for n in ns)


def patch_xah(raw: bytes, table: TileTable, new_rows: dict, check_total: bool = True,
              keep_regions=None, keep: Optional[set] = None) -> bytes:
    """``ED722.xah`` with the rows and block total of the new numbering; with
    ``keep_regions`` also ``L4 LOAD TABLE`` naming only those regions; with ``keep``
    (tile numbers) ``NACHBARN`` naming only those tiles (``patch_neighbours``)."""
    out = bytearray(raw)
    secs = {n: (at, size) for n, at, size in _sections_of(raw)}
    if keep_regions is not None:
        demand(L4_TABLE in secs, "ED722.xah has no L4 LOAD TABLE")
        at, size = secs[L4_TABLE]
        out[at:at + size] = compact_l4_load_table(raw[at:at + size], keep_regions, L4_KEYS)
    for lv in (1, 2, 3, 4):
        at = secs["XAC-STRUKTUR L%d" % lv][0]
        for t in range(len(table.codes)):
            r = at + 24 + 44 * t
            count, first = new_rows[(t, lv)]
            old_count = table.rows[(t, lv)][0]
            if old_count and not count:                     # removed: a row without roads
                out[r:r + 16] = EMPTY_BOX
                out[r + 20:r + 44] = table.empty_row_tail
            pack_into(">HH", out, r + 16, count, first)
    total = sum(c for c, _ in new_rows.values())
    at = secs["XACDB HEADER"][0]
    demand(not check_total or unpack_from(">H", raw, at + TOTAL_AT)[0] == table.total,
           "XACDB HEADER block total not where expected")
    pack_into(">H", out, at + TOTAL_AT, total)
    if keep is not None and "NACHBARN" in secs:
        demand(len(out) == len(raw), "ED722.xah changed its size before NACHBARN")
        at, size = secs["NACHBARN"]
        out[at:at + size] = patch_neighbours(bytes(out[at:at + size]), keep)
    return bytes(out)


# -- the subset -----------------------------------------------------------------------------

@dataclass
class Subset:
    keep_regions: set
    table: TileTable
    keep: set = field(default_factory=set)          # tile numbers
    new_rows: dict = field(default_factory=dict)
    bmap: dict = field(default_factory=dict)
    report: dict = field(default_factory=dict)
    extra: dict = field(default_factory=dict)       # (tile, level) -> numbers of added blocks
    counted: bool = False                           # the table's rows count them (see renumbering)
    outside: Optional[int] = None                   # slots towards left-out tiles (patch_block)

    def __post_init__(self):
        self.keep = set(self.table.tiles_of(self.keep_regions))
        self.new_rows, self.bmap = renumbering(self.table, self.keep, self.extra, self.counted)

    def country_codes(self) -> set:
        """NAVTEQ codes of the countries with kept tiles (the first two letters of a tile code)."""
        return {self.table.codes[t][:2] for t in self.keep}

    def member_plan(self, disc) -> tuple:
        """(members to rewrite, members to remove)."""
        rewrite, remove = [], []
        number = {c: t for t, c in enumerate(self.table.codes)}
        for m in disc.members:
            n = m.name
            if n.endswith(".xac") and n.startswith("ED722_"):
                (rewrite if number.get(n[6:10]) in self.keep else remove).append(n)
            elif n.endswith((".b", ".v", ".poi")) and n.startswith("ED722_"):
                parts = n.rsplit(".", 1)[0].split("_")
                if len(parts) == 2 and n.endswith(".b"):
                    rewrite.append(n)                       # ED722_4.b: every tile's level 4
                    continue
                region = int(parts[1])
                if region not in self.keep_regions:
                    remove.append(n)
                elif not n.endswith(".v"):
                    rewrite.append(n)
            elif n in ("ED722.xah", RASTER):
                rewrite.append(n)
        return rewrite, remove

    def rewrite(self, name: str, raw: bytes, empty_names: Optional[bytes] = None) -> bytes:
        if name.endswith(".xac"):
            t, lv = self.table.codes.index(name[6:10]), int(name[11])
            return patch_tile(raw, self.bmap, self.new_rows[(t, lv)][1], self.outside)
        if name.endswith(".b"):
            if empty_names is None:
                try:
                    empty_names = empty_unit_names(raw)
                except ValueError:
                    pass
            return patch_container(raw, self.bmap, self.keep, empty_names, self.outside)
        if name.endswith(".poi"):
            return patch_global_pois(raw, self.bmap)[0]
        # what the unit loads by tile number, on the image itself (a working view, which has
        # ``outside``, keeps both tables: the build still knows the tiles beyond)
        final = self.outside is None
        if name == "ED722.xah":
            return patch_xah(raw, self.table, self.new_rows, check_total=not self.counted,
                             keep_regions=self.keep_regions, keep=self.keep if final else None)
        if name == RASTER:
            return patch_raster(raw, self.keep) if final else raw
        raise ValueError(name)


GDB_MEMBER, LIT_MEMBER = "ED722_15_v32a.gdb", "ED722a.LIT"


ENDS_WEIGHT = 20            # ``builder``'s progress: a tile whose links' ends are read counts as this many members


def builder(disc, keep_regions=None, progress=None, gdb: bool = True, lit: bool = True,
            replaced: Optional[dict] = None, extra: Optional[dict] = None, added: Optional[dict] = None,
            cells: Optional[dict] = None, gdb_tiles: Optional[dict] = None, lit_blocks: Optional[dict] = None,
            base: Optional[dict] = None, workers: int = 1):
    """A ``DiscBuilder`` for the subset that keeps these regions (None: all of them). With
    ``gdb`` the detailed map tiles of left-out areas are blanked (ntg1/subset_gdb.py), with
    ``lit`` the left-out countries are cut from destination entry's country lists
    (ntg1/subset_lit.py); the reports are in ``Subset.report``.

    ``progress(phase, done, total, detail)`` with ``phase`` ``"xac"`` (one call per
    rewritten member, ``detail`` = its name), ``"gdb"`` (``subset_gdb.cut``) and ``"lit"``;
    it may raise to stop. ``cells``: ``subset_gdb.raster_cells`` output (read from the disc
    when not given).

    ``replaced`` holds new bytes for members ({name: bytes}, e.g. from ``osm_xac.build``),
    still in the disc's numbering; ``extra`` names the blocks that tiles in it gained
    ({(tile, level): numbers from ``spare_blocks``}). They are renumbered with the rest, so
    a tile that grew gets its place in the sequence and every later block moves up. A
    member the renumbering leaves as it is on the disc is not touched.

    ``added``: new members ({name: (bytes, a member whose archive it joins)}) of tiles the
    disc does not have (``tile_add``, ``tile_split``); the tile table is then read from the
    result, with its new rows.

    ``gdb_tiles``: new map tiles (``gdb_writer.build_gdb``'s ``replace``) and
    ``lit_blocks``: new destination-entry blocks ({block: bytes}), of countries rebuilt
    from OSM (``osm_country``). They go in with the cuts: a map tile that the cut blanks
    stays blank, and the country lists are cut from the new blocks.

    The map's route reference tables are written for the new disc's block numbers
    (``gdb_refs``) whenever those numbers, a tile's links or a map tile differ from the
    source disc's, with or without ``gdb``; ``Subset.report["route_references"]`` counts them.

    ``base``: ``kept_members(disc, keep_regions)``, when ``replaced``, ``extra`` and
    ``added`` were built on that numbering (``osm_country`` builds countries on a subset
    this way, so that the block numbers of left-out regions are free for them)."""
    from .build import DiscBuilder
    from .xac_relayout import overlay
    base = dict(base or {})
    replaced, added = dict(base, **(replaced or {})), dict(added or {})
    if added:
        view = overlay(disc, replaced, added)
    else:
        view = overlay(disc, base) if base else disc
    table = tile_table(view)
    everything = keep_regions is None or set(keep_regions) == set(table.region.values())
    s = Subset(set(table.region.values()) if keep_regions is None else set(keep_regions), table, extra=dict(extra or {}),
               counted=bool(added))
    b = DiscBuilder(disc)
    members = {m.name: m for m in disc.members}
    rewrite, remove = s.member_plan(view)
    big = members["ED722_4.b"]
    empty_names = empty_unit_names(disc.read(big.offset, big.size))
    changed = 0
    # the map's route reference tables are found by the disc's block numbering (gdb_refs): they
    # are written again whenever that numbering, a tile's links or a map tile are not the source's
    from . import gdb_refs
    source = tile_table(disc) if (base or added) else table
    number = {c: t for t, c in enumerate(table.codes)}
    was = gdb_refs.numbering(source.rows, len(source.codes))
    was = gdb_refs.Numbering(was.mode, was.tables, *({number[source.codes[t]]: v for t, v in d.items() if source.codes[t] in number}
                                                   for d in (was.first, was.counts)))
    now = gdb_refs.numbering(s.new_rows, len(table.codes))
    new_references = GDB_MEMBER not in replaced and bool(
        (was.mode, was.first, was.counts) != (now.mode, now.first, now.counts) or gdb_tiles
        or any(n.endswith("_1.xac") for n in list(replaced) + list(added)))
    layouts = {}                # tile -> per level-1 block: its links' places if they are the source disc's (link_layout)
    source_blocks: dict = {}    # the member SourceLayout read last
    ends = {}                   # tile -> per level-1 block: where its links run (gdb_refs.link_ends), for tiles with new links
    # the tiles with new links, (tile, member, its bytes): their links' ends are read after
    # the loop, in worker processes where there are any (each a whole tile's geometry
    # decoded: most of this loop's 45 minutes for Germany's 443 tiles, Dec 17)
    with_new_links = []
    might = sum(1 for n in rewrite if n.endswith("_1.xac") and (n in added or n in replaced)) \
        if new_references and gdb_tiles else 0
    steps = len(rewrite) + ENDS_WEIGHT * might
    for i, name in enumerate(rewrite):
        if name in added:
            data, beside = added.pop(name)
            data = s.rewrite(name, data, empty_names)
            if new_references and name.endswith("_1.xac"):
                layouts[number[name[6:10]]] = link_layout(data, None)
                if gdb_tiles:
                    with_new_links.append((number[name[6:10]], name, data))
            b.add_member(name, data, beside)
            changed += 1
            continue
        m = members[name]
        original = disc.read(m.offset, m.size)
        renumbered = name not in replaced
        data = s.rewrite(name, replaced.pop(name, original), empty_names)
        if new_references and name.endswith("_1.xac"):
            if renumbered:              # the source's member with other block numbers: read when its tables are written
                layouts[number[name[6:10]]] = SourceLayout(disc, m, sum(
                    1 for section, _, _ in _sections_of(data) if section == "VEKTORBLOCK"), source_blocks)
            else:
                layouts[number[name[6:10]]] = link_layout(data, original)
                if gdb_tiles and None in layouts[number[name[6:10]]]:
                    with_new_links.append((number[name[6:10]], name, data))
        if data != original:
            b.replace_member(name, data)
            changed += 1
        if progress:
            progress("xac", i + 1, steps, name)
    read = [0]

    def ends_of(job) -> list:
        return gdb_refs.link_ends(view, job[1], job[2])

    def ends_read(job, result=None):
        read[0] += 1
        if progress:
            progress("xac", len(rewrite) + ENDS_WEIGHT * min(read[0], might), steps, job[1])
    from .memory import can_fork
    if workers > 1 and len(with_new_links) > 1 and can_fork():
        from .memory import run_forked
        found = run_forked(ends_of, with_new_links, workers, done=ends_read, size=lambda job: len(job[2]))
    else:
        found = []
        for job in with_new_links:
            found.append(ends_of(job))
            ends_read(job)
    for (tile, _, _), value in zip(with_new_links, found):     # in the loop's order
        ends[tile] = value
    del with_new_links, found
    if progress and rewrite:
        progress("xac", steps, steps, rewrite[-1])
    s.report["members_rewritten"] = changed
    for name in remove:
        demand(name not in replaced, "New data for %s, which the subset leaves out" % name)
        b.remove_member(name)
    cut_gdb, cut_lit = gdb and not everything, lit and not everything
    demand(not (cut_gdb and GDB_MEMBER in replaced) and not (cut_lit and LIT_MEMBER in replaced),
           "A new GDB or LIT cannot be cut for a subset yet")
    for name, data in replaced.items():                     # members without block numbers
        b.replace_member(name, data)
    for name, (data, beside) in added.items():
        b.add_member(name, data, beside)
    demand(not ((gdb_tiles and GDB_MEMBER in replaced) or (lit_blocks and LIT_MEMBER in replaced)),
           "New GDB or LIT bytes and new tiles or blocks for it")
    refs = None
    if new_references:
        def refs(replace):
            from .gdb import GdbFile
            source_gdb = GdbFile.from_disc(disc)
            pairs = {}                  # between these points a link needs an entry to be painted on its own line
            if ends:
                for key, lines in gdb_refs.new_road_lines(source_gdb, replace):
                    gdb_refs.shared_pairs(key, lines, pairs)

            def kept(tile, block):
                blocks = layouts.get(tile)
                return None if not blocks or block >= len(blocks) or blocks[block] is None else list(blocks[block])

            def entries(tile, block):
                return gdb_refs.entries_of(ends[tile][block], pairs) if tile in ends and block < len(ends[tile]) else None
            report = s.report.setdefault("route_references", {})
            report["ambiguous_pairs"] = len(pairs)
            report["ambiguous_pairs_without_a_line"] = sum(1 for r in pairs.values() if r is None)
            return gdb_refs.rebuild(gdb_refs.Tables(source_gdb.read), was, now, kept, {key for _, _, key in replace},
                                    report=report, entries=entries, workers=workers)
    if cut_gdb:
        from . import subset_gdb
        step = (lambda done, total, detail: progress("gdb", done, total, detail)) if progress else None
        data, s.report["gdb"] = subset_gdb.cut(disc, s.table, s.keep, cells=cells, progress=step, tiles=gdb_tiles,
                                               refs=refs)
        b.replace_member(GDB_MEMBER, data)
    elif gdb_tiles or refs:
        from .gdb import GdbFile
        from .gdb_writer import build_gdb
        b.replace_member(GDB_MEMBER, b"".join(build_gdb(GdbFile.from_disc(disc), gdb_tiles, refs=refs)))
    if cut_lit or lit_blocks:
        from . import subset_lit
        from .lit import LitFile
        from .lit_update import Patched
        from .lit_writer import replace_blocks
        f = LitFile.from_disc(disc)
        blocks = dict(lit_blocks or {})
        if cut_lit:
            if progress:
                progress("lit", 0, 2, "country lists")
            cut, s.report["lit"] = subset_lit.cut_countries(Patched(f, blocks) if blocks else f, s.country_codes())
            blocks.update(cut)
        if progress:
            progress("lit", 1, 2, LIT_MEMBER)
        b.replace_member(LIT_MEMBER, replace_blocks(f, blocks))
        if progress:
            progress("lit", 2, 2, LIT_MEMBER)
    return b, s


def kept_members(disc, keep_regions, progress=None) -> dict:
    """{member: bytes}: the routing members of the kept regions with their block numbers
    as the subset numbers them and the rows of left-out tiles emptied; everything else as
    on the disc (the members of left-out regions are still there, for reading). A working
    numbering for building countries from OSM on a subset: every block number the
    left-out regions used is free (``spare_blocks`` of the result's tile table). Pass the
    result as ``builder(..., base=…)``.

    Border slots towards left-out tiles name ``OUTSIDE`` (their node offsets kept): the
    build still takes those crossings as border nodes, at the levels they have. Levels 3
    and 4 are the best routes between crossings, so without them a disc of whole regions
    would have no long-distance network at all. ``builder`` empties them, as on a subset
    of the original data."""
    table = tile_table(disc)
    s = Subset(set(keep_regions), table, outside=OUTSIDE)
    demand(s.new_rows and max(f + c for c, f in s.new_rows.values() if c) < OUTSIDE, "No room for the outside mark")
    rewrite, _ = s.member_plan(disc)
    members = {m.name: m for m in disc.members}
    big = members["ED722_4.b"]
    empty_names = empty_unit_names(disc.read(big.offset, big.size))
    out = {}
    for i, name in enumerate(rewrite):
        m = members[name]
        raw = disc.read(m.offset, m.size)
        data = s.rewrite(name, raw, empty_names)
        if data != raw:
            out[name] = data
        if progress:
            progress("xac", i + 1, len(rewrite), name)
    return out


def estimate_size(disc, subset: Subset, gdb_report: Optional[dict] = None, keep_trailing: bool = True) -> int:
    """Image size for this selection from member sizes alone, without rewriting anything.
    ``gdb_report`` is the report of ``subset_gdb.blank_tiles`` (None: the GDB is kept). The
    ``.b`` containers are counted at their old size, so the result is up to about 2 MB
    high."""
    from . import fldb
    from .iso import IsoTemplate
    _, remove = subset.member_plan(disc)
    remove = set(remove)
    by_parent = {}
    for m in disc.members:
        by_parent.setdefault(m.parent, []).append(m)
    sizes = {}
    for c in disc.containers:
        ms = by_parent.get(c.name, [])
        has_gdb = gdb_report is not None and any(m.name == GDB_MEMBER for m in ms)
        if not has_gdb and not any(m.name in remove for m in ms):
            continue
        kept = [m for m in ms if m.name not in remove]
        total = fldb.align(fldb.TABLE_OFFSET + fldb.RECORD_SIZE * len(kept))
        for m in kept:
            size = m.size
            if has_gdb and m.name == GDB_MEMBER:
                size -= sum(v["bytes"] - 8 * v["tiles blanked"] for v in gdb_report.values())
            total += fldb.align(size)
        sizes[c.name] = total
    return IsoTemplate(disc.read, disc.size).build(sizes, keep_trailing)[2]


REQUIRED_MEMBERS = ("ED722.xah", "ED722_4.b", GDB_MEMBER, LIT_MEMBER)


def supported(disc) -> tuple:
    """(True, "") when the subset builder can handle this disc, else (False, reason):
    ``"not_ntg1"`` (no FLDB map archives) or ``"unsupported_disc"`` (another release than
    ED722, or a tile table that does not read as expected)."""
    names = {m.name for m in disc.members}
    if not any(n.endswith(".xac") for n in names):
        return False, "not_ntg1"
    if not all(n in names for n in REQUIRED_MEMBERS):
        return False, "unsupported_disc"
    try:
        table = tile_table(disc)
    except Exception:
        return False, "unsupported_disc"
    if len(set(table.region.values())) != 16:
        return False, "unsupported_disc"
    return True, ""


class SourceLayout:
    """``link_layout`` of a level-1 member that is the source disc's ``member`` with
    other block numbers (``Subset.rewrite``), each block read when it is asked for.
    Renumbering changes a block's two numbers in its header and the slots of border
    tails (``patch_block``); ``gdb_refs.forward_offsets`` reads a node record up to
    the zero word its tail starts with, so the offsets are the source block's, and
    are read from it, by the process that writes the block's reference table.
    ``last``: a dict shared by the members of a disc, which keeps the one read last."""

    def __init__(self, disc, member, blocks: int, last: dict):
        self.disc, self.member, self.blocks, self.last = disc, member, blocks, last

    def __len__(self) -> int:
        return self.blocks

    def __iter__(self):
        return (self[i] for i in range(self.blocks))

    def __getitem__(self, block: int):
        from array import array
        from .gdb_refs import forward_offsets
        last, m = self.last, self.member
        if last.get("member") != m.name:
            data = self.disc.read(m.offset, m.size)
            last.clear()
            last.update(member=m.name, data=data, offsets={},
                        blocks=[(at, size) for name, at, size in _sections_of(data) if name == "VEKTORBLOCK"])
            demand(len(last["blocks"]) == self.blocks, "A renumbered member has other blocks than the source's")
        if block not in last["offsets"]:
            at, size = last["blocks"][block]
            last["offsets"][block] = array("H", forward_offsets(last["data"][at + 20:at + size]))
        return last["offsets"][block]


def link_layout(data: bytes, original: Optional[bytes]) -> list:
    """Per vector block of a level-1 tile member: the byte offsets of its links' forward
    entries (``gdb_refs.forward_offsets``, as ``array('H')``) when they are those of the
    same block of ``original`` (the member on the source disc), else None. The unit knows
    a link by its block and this offset (the map's route reference tables are found by
    them), so a block that passes still has the source disc's links: renumbering and
    border slots patched in place leave it so, a tile built from other roads does not."""
    from array import array
    from .gdb_refs import forward_offsets
    new = [(at, size) for name, at, size in _sections_of(data) if name == "VEKTORBLOCK"]
    old = [(at, size) for name, at, size in _sections_of(original) if name == "VEKTORBLOCK"] if original else []
    out = []
    for i, (at, size) in enumerate(new):
        if i >= len(old) or old[i][1] != size:
            out.append(None)
            continue
        offsets = forward_offsets(data[at + 20:at + size])
        was = old[i][0]
        if data[at:at + size] != original[was:was + size] and offsets != forward_offsets(original[was + 20:was + size]):
            out.append(None)
        else:
            out.append(array("H", offsets))
    return out


# -- checking ---------------------------------------------------------------------------------

def node_offsets(payload: bytes, linked: bool = False) -> dict:
    """{byte offset in the framed section: (x, y)} of the nodes of a VEKTORBLOCK payload;
    with ``linked`` (x, y, whether the node has a link entry)."""
    from . import xac_vector as xv
    origin = unpack_from(">2i", payload, 20)
    at = (xv.FRAME_BYTES + xv.HEADER_BYTES) // 2
    out = {}
    for g in xv.parse_block(payload).groups:
        at += xv.GROUP_BYTES // 2
        for rn in g.nodes:
            f = xv.node_fields(rn.words, origin)
            out[2 * at] = (f.x, f.y, bool(f.links)) if linked else (f.x, f.y)
            at += len(rn.words) + 1
    return out


def check(view, tiles, table: Optional[TileTable] = None, progress=None, regions=None,
          raster: bool = False) -> collections.Counter:
    """Read a (subset) disc back: every vector block of these tiles carries the number its
    row says, and every border tail slot names a node with the same coordinates (within
    ``NEAR`` units). ``progress(done, total, tile code)`` is called per tile.
    ``["dead slots"]`` counts slots whose node has no link at its level: the original has
    none, and a build from OSM must not have any (docs/LONG-ROUTES.md). They are counted,
    not refused, so that older images can still be read back.
    ``["l4_absent_region_lists"]``: lists of ``L4 LOAD TABLE`` that name a region not on
    the disc (``regions``; by default the regions of the table, whose containers are
    there); 0 on a subset from ``builder``.
    ``["neighbours_left_out"]``: entries of ``NACHBARN`` rows that name a tile of a region
    not on the disc (``neighbours_left_out``, ``regions`` as above); 0 on the original and
    on a subset from ``builder``. With ``raster`` also ``["raster_cells_left_out"]``, the
    cells of ``ED722.ras`` such a tile owns (35 MB to read)."""
    from . import xac_vector as xv
    table = table or tile_table(view)
    members = {m.name: m for m in view.members}
    xah = view.read(members["ED722.xah"].offset, members["ED722.xah"].size)
    l4 = next((xah[at:at + size] for n, at, size in _sections_of(xah) if n == L4_TABLE), None)
    owner = {}
    for (t, lv), (count, first) in table.rows.items():
        for i in range(count):
            owner[first + i] = (t, lv, i)
    cache, nodes_cache = {}, collections.OrderedDict()

    def nodes_at(t, lv, i):
        """The nodes of a block that slots name (the last few hundred blocks kept)."""
        key = (t, lv, i)
        if key in nodes_cache:
            nodes_cache.move_to_end(key)
        else:
            nodes_cache[key] = node_offsets(blocks_of(t, lv)[i], linked=True)
            if len(nodes_cache) > 512:
                nodes_cache.popitem(last=False)
        return nodes_cache[key]

    def blocks_of(t, lv):
        if (t, lv) not in cache:
            if lv <= 2:
                m = members["ED722_%s_%d.xac" % (table.codes[t], lv)]
                raw = view.read(m.offset, m.size)
                cache[(t, lv)] = [raw[at + 20:at + size] for n, at, size in _sections_of(raw) if n == "VEKTORBLOCK"]
            else:
                m = members["ED722_%d_%d.b" % (table.region[t], lv)]
                raw = view.read(m.offset, m.size)
                out, cur = [], None
                for n, at, size in _sections_of(raw):
                    if n == "SMART XAC HEADER":
                        cur = unpack_from(">H", raw, at + 22)[0]
                    elif n == "VEKTORBLOCK" and cur == t:
                        out.append(raw[at + 20:at + size])
                cache[(t, lv)] = out
        return cache[(t, lv)]

    res = collections.Counter()
    nach = next((xah[at:at + size] for n, at, size in _sections_of(xah) if n == "NACHBARN"), None)
    if nach is not None:
        res["neighbours_left_out"] = neighbours_left_out(nach, table, regions)
    if raster and RASTER in members:
        res["raster_cells_left_out"] = raster_cells_left_out(
            view.read(members[RASTER].offset, members[RASTER].size), table, regions)
    if l4 is not None:
        res["l4_absent_region_lists"] = l4_absent_region_lists(
            l4, set(table.region.values()) if regions is None else regions)
    tiles = list(tiles)
    for n, t in enumerate(tiles):
        if progress:
            progress(n, len(tiles), table.codes[t])
        for lv in (1, 2, 3, 4):
            count, first = table.rows[(t, lv)]
            blocks = blocks_of(t, lv) if count else []
            demand(len(blocks) == count, "Tile %s level %d: %d blocks, row says %d" % (table.codes[t], lv, len(blocks), count))
            for i, p in enumerate(blocks):
                demand(unpack_from(">HH", p, 32) == (first + i, first), "Block number differs from the row")
                origin = unpack_from(">2i", p, 20)
                for g in xv.parse_block(p).groups:
                    for rn in g.nodes:
                        f = xv.node_fields(rn.words, origin)
                        if not f.tail:
                            continue
                        for k in range(4):
                            bid, word = f.tail[1 + 2 * k], f.tail[2 + 2 * k]
                            if bid == 0 and word & 0x7FFF == 0:
                                res["empty slots"] += 1
                                continue
                            demand(bid in owner, "Border slot names block %d, which no tile has" % bid)
                            ot, olv, oi = owner[bid]
                            target = nodes_at(ot, olv, oi).get(word & 0x7FFF)
                            demand(target is not None, "Border slot names no node")
                            if not target[2]:
                                res["dead slots"] += 1
                            # a few border pairs of the original are a few units apart
                            # (DE17/DE2D at level 2, FR8I/FRAM at level 3)
                            gap = abs(target[0] - f.x) + abs(target[1] - f.y)
                            if gap > NEAR and (table.codes[t], table.codes[ot]) in FAR_PAIRS:
                                res["far slots of the original"] += 1
                                continue
                            demand(gap <= NEAR, "Border slot names another node")
                            res["slots" if not gap else "near slots"] += 1
                res["blocks"] += 1
    if progress:
        progress(len(tiles), len(tiles), "")
    return res
