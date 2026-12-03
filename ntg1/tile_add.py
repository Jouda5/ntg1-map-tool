"""Adding a tile to the disc (ROADMAP M6: tiles that outgrow their block limit are split).

What a tile is on the disc, besides its road data (docs/TILES.md):

* a **tile number**: its row index in the ``XAC-STRUKTUR`` tables of ``ED722.xah`` (base
  rows of 84 bytes with the 4-letter code, level rows of 44 bytes). The 2,905 codes are in
  alphabetical order, so a new tile is **appended** with a code that sorts last: every
  existing tile keeps its number, and with it everything that names tiles by number;
* the tile count in ``XACDB HEADER`` (+72);
* two members, ``ED722_<code>_1.xac`` and ``_2.xac`` (the unit builds the names from the
  code and finds members by name);
* a unit in its region's ``ED722_<r>_3.b``/``.v`` and ``_4.b``/``.v`` and in ``ED722_4.b``
  (directories sorted by tile number);
* membership in one ``GR`` record (its region; in ``FE GRUPPEN`` and ``L3 GRUPPEN``) and one
  ``LD`` record (its country; ``FE GRUPPEN``), repeated in the tile header (+78, +80);
* a row in ``NACHBARN`` (the tiles its border nodes lead to);
* the cells it owns: ``RASTERINFOS`` in the tile and the database raster ``ED722.ras``
  (one u16 tile number per 1 km cell), which is how a position finds its tile.

This module writes all of that for a tile **without roads**, the form 25 tiles of the disc
have (``AB0B`` and others: no block at any level, no cell, no neighbour). It is the first
step of a split and a hardware test of its own: does the unit accept one tile more?
"""
from __future__ import annotations

from struct import pack, pack_into, unpack_from
from typing import Optional

from .core import demand
from .subset import _sections_of, empty_unit_names, tile_table

NO_TILE = 0xFFFE                # ED722.ras: a cell no tile owns
ROW, LEVEL_ROW = 84, 44


def _frame(name: str, payload: bytes) -> bytes:
    return name.encode("ascii").ljust(16, b" ") + pack(">I", len(payload)) + payload


# -- the group tables -------------------------------------------------------------------------

def _records(section: bytes, at: int, count: int, tag: bytes) -> list:
    """[(offset, bytes)] of ``count`` GR or LD records from ``at`` (each 2-aligned)."""
    out = []
    for _ in range(count):
        demand(section[at:at + 2] == tag, "Group record not where expected")
        size = unpack_from(">H", section, at + 2)[0]
        out.append((at, section[at:at + size]))
        at += size + size % 2
    return out


def _with_member(record: bytes, tile: int) -> bytes:
    """A GR or LD record with one more tile (the lists are sorted; the new tile is last)."""
    head = 8 if record[:2] == b"GR" else 14
    size, count = unpack_from(">H", record, 2)[0], unpack_from(">H", record, head - 2)[0]
    demand(size == head + 2 * count == len(record), "Unexpected group record")
    demand(count == 0 or unpack_from(">H", record, len(record) - 2)[0] < tile, "The new tile must have the largest number")
    out = bytearray(record + pack(">H", tile))
    pack_into(">H", out, 2, size + 2)
    pack_into(">H", out, head - 2, count + 1)
    return bytes(out)


def group_records(section: bytes) -> tuple:
    """(GR records, LD records) of a framed ``FE GRUPPEN`` or ``L3 GRUPPEN`` section, each
    as [(offset, bytes)]. GR: ``'GR', u16 size, u16 region, u16 count, tiles``; LD:
    ``'LD', u16 size, u16 country key, u8 region, u8 flags, u32 ordinal, u16 count, tiles``."""
    if section[:10] == b"L3 GRUPPEN":
        offset, count = unpack_from(">HH", section, 24)
        return _records(section, offset, count, b"GR"), []
    demand(section[:10] == b"FE GRUPPEN" and unpack_from(">H", section, 20)[0] == 4, "Unsupported group table")
    gr_at, gr_count, ld_at, ld_count = unpack_from(">HHIH", section, 24)
    return _records(section, gr_at, gr_count, b"GR"), _records(section, ld_at, ld_count, b"LD")


def groups_with_tile(section: bytes, tile: int, region: int, country: Optional[int]) -> bytes:
    """The section with ``tile`` added to the GR record of ``region`` and, in ``FE
    GRUPPEN``, to the LD record with key ``country``."""
    grs, lds = group_records(section)
    fe = section[:10] == b"FE GRUPPEN"
    out = bytearray(section[20:grs[0][0]])
    for _, rec in grs:
        if unpack_from(">H", rec, 4)[0] == region:
            rec, region = _with_member(rec, tile), None
        out += rec + bytes(len(rec) % 2)
    demand(region is None, "No GR record for the region")
    if fe:
        out += bytes(-(len(out) + 20) % 4)
        pack_into(">I", out, 8, len(out) + 20)          # where the LD records start
        for _, rec in lds:
            if unpack_from(">H", rec, 4)[0] == country:
                rec, country = _with_member(rec, tile), None
            out += rec + bytes(len(rec) % 2)
        demand(country is None, "No LD record for the country")
    out += bytes(-len(out) % 4)
    return section[:16] + pack(">I", len(out)) + bytes(out)


def neighbours_with_row(section: bytes, tile: int, neighbours) -> bytes:
    """``NACHBARN`` (framed) with a row for a new tile: ``tile, neighbours…, FFFF`` after
    the last row; the section is padded with ``FFFF`` words to four bytes, as on the disc."""
    end = len(section)
    while end >= 28 and section[end - 4:end] == b"\xff\xff\xff\xff":
        end -= 2                                        # padding after the last terminator
    body = section[20:end] + pack(">%dH" % (len(neighbours) + 2), tile, *neighbours, 0xFFFF)
    body += b"\xff\xff" * (len(body) % 4 // 2)
    return section[:16] + pack(">I", len(body)) + body


# -- ED722.xah --------------------------------------------------------------------------------

def xah_with_tile(raw: bytes, code: str, like: int, model: int) -> tuple:
    """``ED722.xah`` with one more tile, without roads: (bytes, the new tile's number).
    ``like``: a tile of the region and country the new tile joins; ``model``: a tile
    without roads whose rows are copied (``empty_model``)."""
    secs = {name: (at, size) for name, at, size in _sections_of(raw)}
    at, size = secs["XAC-STRUKTUR"]
    number = (size - 24) // ROW
    codes = [raw[at + 24 + ROW * t:at + 28 + ROW * t] for t in range(number)]
    demand(len(code) == 4 and code.encode("ascii") > codes[-1] and codes == sorted(codes),
           "The new tile's code has to sort after every code of the disc")
    total = sum(unpack_from(">H", raw, secs["XAC-STRUKTUR L%d" % lv][0] + 24 + LEVEL_ROW * t + 16)[0]
                for lv in (1, 2, 3, 4) for t in range(number))
    out = bytearray()
    for name, at, size in _sections_of(raw):
        sec = bytearray(raw[at:at + size])
        if name == "XACDB HEADER":
            demand(unpack_from(">I", sec, 72)[0] == number, "XACDB HEADER tile count not where expected")
            pack_into(">I", sec, 72, number + 1)
        elif name == "XAC-STRUKTUR":
            row = bytearray(sec[24 + ROW * model:24 + ROW * (model + 1)])
            row[:4] = code.encode("ascii")
            sec += row
        elif name.startswith("XAC-STRUKTUR L"):
            row = bytearray(sec[24 + LEVEL_ROW * model:24 + LEVEL_ROW * (model + 1)])
            demand(unpack_from(">H", row, 16)[0] == 0, "The model tile has roads")
            pack_into(">H", row, 18, total)             # a level without blocks names the next number
            sec += row
        elif name in ("FE GRUPPEN", "L3 GRUPPEN"):
            grs, lds = group_records(bytes(sec))
            region = next(unpack_from(">H", r, 4)[0] for _, r in grs if like in unpack_from(">%dH" % ((len(r) - 8) // 2), r, 8))
            country = next((unpack_from(">H", r, 4)[0] for _, r in lds
                            if like in unpack_from(">%dH" % ((len(r) - 14) // 2), r, 14)), None)
            sec = bytearray(groups_with_tile(bytes(sec), number, region, country))
        elif name == "NACHBARN":
            sec = bytearray(neighbours_with_row(bytes(sec), number, ()))
        pack_into(">I", sec, 16, len(sec) - 20)
        out += sec
    return bytes(out), number


def empty_model(disc) -> int:
    """A tile of the disc without roads at any level (its rows and members are the pattern
    for a new tile)."""
    table = tile_table(disc, strict=False)
    return next(t for t in range(len(table.codes)) if all(table.rows[(t, lv)][0] == 0 for lv in (1, 2, 3, 4)))


# -- the tile's members and units ---------------------------------------------------------------

def empty_member(raw: bytes, model_code: str, code: str, number: int, region: int, country: int, first: int) -> bytes:
    """A ``_1``/``_2`` member of a tile without roads for a new tile: the model's bytes with
    the code, the member name, the tile number, the region and country tags and the next
    block number."""
    out = bytearray(raw)
    demand(raw[:10] == b"XAC HEADER" and raw[24:28] == model_code.encode("ascii"), "Not the model tile's member")
    at = raw.index(model_code.encode("ascii"), 28, 44)          # the name "ED722_<code>_1"
    out[24:28] = out[at:at + 4] = code.encode("ascii")
    demand(unpack_from(">I", raw, 112)[0] == 0, "The model tile has roads")
    pack_into(">3H", out, 76, number, region, country)
    pack_into(">I", out, 108, first)
    return bytes(out)


def container_with_tile(raw: bytes, number: int, b: bool, empty_names: bytes) -> bytes:
    """A ``.b``/``.v`` container with a unit for the new tile, in the form a tile without
    roads has at a level: a smart header, and in ``.b`` an empty ZF-NAMEN
    (``subset.empty_unit_names``)."""
    stride = 16 if b else 12
    count = unpack_from(">H", raw, 22)[0]
    entries = [list(unpack_from(">HHIII" if b else ">HHII", raw, 24 + stride * i)) for i in range(count)]
    demand(entries and all(e[0] < number for e in entries), "The new tile must have the largest number")
    smart = bytearray(raw[entries[0][2] - 24:entries[0][2]])
    demand(smart[:16] == b"SMART XAC HEADER" and unpack_from(">H", smart, 22)[0] == entries[0][0], "Unexpected unit header")
    pack_into(">H", smart, 22, number)
    unit = bytes(smart) + (empty_names if b else b"")
    head_end = 24 + stride * count
    for e in entries:
        e[2] += stride
    entries.append([number, 0, len(raw) + stride + 24, 0] + ([len(empty_names)] if b else []))
    head = bytearray(raw[:24])
    pack_into(">I", head, 16, unpack_from(">I", raw, 16)[0] + stride)
    pack_into(">H", head, 22, count + 1)
    return bytes(head) + b"".join(pack(">HHIII" if b else ">HHII", *e) for e in entries) + raw[head_end:] + unit


def add_empty_tile(disc, code: str, like: str, report: Optional[dict] = None) -> tuple:
    """A tile without roads added to the disc: ({member: new bytes}, {new member: (bytes,
    the member whose archive it joins)}). ``like``: the code of a tile whose region and
    country the new tile shares. The tile owns no cell (``ED722.ras`` is unchanged), has
    no neighbour and no block; every other tile keeps its number."""
    members = {m.name: m for m in disc.members}
    table = tile_table(disc)
    model, like_n = empty_model(disc), table.codes.index(like)
    xah = members["ED722.xah"]
    new_xah, number = xah_with_tile(disc.read(xah.offset, xah.size), code, like_n, model)
    like_1 = members["ED722_%s_1.xac" % like]
    region, country = unpack_from(">2H", disc.read(like_1.offset + 78, 4))
    demand(region == table.region[like_n], "Region tag and containers disagree")
    replaced, added = {"ED722.xah": new_xah}, {}
    big = members["ED722_4.b"]
    empty_names = empty_unit_names(disc.read(big.offset, big.size))
    for name in ["ED722_%d_%d.%s" % (region, lv, ext) for lv in (3, 4) for ext in ("b", "v")] + ["ED722_4.b"]:
        m = members[name]
        replaced[name] = container_with_tile(disc.read(m.offset, m.size), number, name.endswith(".b"), empty_names)
    for k in (1, 2):
        m = members["ED722_%s_%d.xac" % (table.codes[model], k)]
        added["ED722_%s_%d.xac" % (code, k)] = (
            empty_member(disc.read(m.offset, m.size), table.codes[model], code, number, region, country, table.total),
            like_1.name)
    if report is not None:
        report.update(number=number, region=region, country=country, model=table.codes[model])
    return replaced, added


# -- the database raster ----------------------------------------------------------------------

def db_raster(raw: bytes) -> tuple:
    """((x min, y min, columns, rows, cell), cells) of ``ED722.ras``: one u16 tile number per
    cell (``NO_TILE``: none), column by column from the west, south to north within a
    column, on the grid the tiles' own ``RASTERINFOS`` use."""
    demand(raw[:14] == b"DB RASTERINFOS" and unpack_from(">I", raw, 20)[0] == 0x00010000, "Unsupported database raster")
    x0, y0, x1, y1, cols, rows, cw, ch = unpack_from(">4i4I", raw, 24)
    demand(cw == ch and len(raw) == 56 + 2 * cols * rows, "Unexpected database raster size")
    return (x0, y0, cols, rows, cw), memoryview(raw)[56:].cast("B")


def raster_tile(raw: bytes, x: int, y: int) -> int:
    """The tile that owns the cell of a position (native units), or ``NO_TILE``."""
    (x0, y0, cols, rows, cell), _ = db_raster(raw)
    c, r = (x - x0) // cell, (y - y0) // cell
    if not (0 <= c < cols and 0 <= r < rows):
        return NO_TILE
    return unpack_from(">H", raw, 56 + 2 * (c * rows + r))[0]
