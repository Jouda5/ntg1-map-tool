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
    for a new tile). On a working view of a region subset (``subset.kept_members``) the
    left-out tiles have empty rows too but still their roads: the tile's own header has to
    say it has none."""
    table = tile_table(disc, strict=False)
    members = {m.name: m for m in disc.members}
    for t in range(len(table.codes)):
        if all(table.rows[(t, lv)][0] == 0 for lv in (1, 2, 3, 4)):
            m = members.get("ED722_%s_1.xac" % table.codes[t])
            if m is not None and unpack_from(">I", disc.read(m.offset, 116), 112)[0] == 0:
                return t
    demand(False, "No tile without roads on the disc")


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


# -- a copy of a tile under a new number (the scaffold of a split) ------------------------------

def _renumbered_blocks(raw: bytes, number: int, ids: list) -> bytes:
    """Sections of a member or unit with the vector blocks given new numbers (payload +32
    own, +34 the level's first) and the tile number (+42)."""
    out = bytearray(raw)
    k = 0
    at = 0
    while at + 20 <= len(raw):
        size = unpack_from(">I", raw, at + 16)[0] + 20
        if raw[at:at + 11] == b"VEKTORBLOCK":
            pack_into(">HH", out, at + 20 + 32, ids[k], ids[0])
            pack_into(">H", out, at + 20 + 42, number)
            k += 1
        at += size
    demand(at == len(raw) and k == len(ids), "Vector blocks and block numbers do not match")
    return bytes(out)


def _set_unit(raw: bytes, tile: int, b: bool, body: bytes, sizes: tuple) -> bytes:
    """A ``.b``/``.v`` container with the body of a tile's unit (what follows its smart
    header) replaced; ``sizes``: (vector bytes, name bytes) for ``.b``, (reference
    bytes,) for ``.v``."""
    stride = 16 if b else 12
    count = unpack_from(">H", raw, 22)[0]
    fmt = ">HHIII" if b else ">HHII"
    entries = [list(unpack_from(fmt, raw, 24 + stride * i)) for i in range(count)]
    i = next(i for i, e in enumerate(entries) if e[0] == tile)
    off, old = entries[i][2], sum(entries[i][3:])
    demand(sum(sizes) == len(body), "Unit sizes do not add up")
    out = bytearray(raw[:off] + body + raw[off + old:])
    for j, e in enumerate(entries):
        if e[2] > off:
            e[2] += len(body) - old
        if j == i:
            e[3:] = list(sizes)
        pack_into(fmt, out, 24 + stride * j, *e)
    return bytes(out)


def _unit_body(raw: bytes, tile: int, b: bool) -> tuple:
    stride = 16 if b else 12
    for i in range(unpack_from(">H", raw, 22)[0]):
        e = unpack_from(">HHIII" if b else ">HHII", raw, 24 + stride * i)
        if e[0] == tile:
            return raw[e[2]:e[2] + sum(e[3:])], tuple(e[3:])
    raise KeyError(tile)


def clone_tile(view, parent: str, code: str, spare: list, report: Optional[dict] = None) -> dict:
    """{member: bytes} that make the (empty) tile ``code`` of ``view`` a copy of ``parent``:
    its two members, its rows in ``ED722.xah`` and its units, with the new tile's number
    and block numbers from ``spare``. A working state only: both tiles then hold the same
    roads, and the copy's border slots point at neighbours that do not point back.
    ``osm_xac`` rebuilds the two as the halves of a split, each with the parent's data as
    its template."""
    members = {m.name: m for m in view.members}
    table = tile_table(view)
    p, n = table.codes.index(parent), table.codes.index(code)
    demand(all(table.rows[(n, lv)][0] == 0 for lv in (1, 2, 3, 4)), "The new tile is not empty")
    region = table.region[p]
    demand(table.region[n] == region, "The two tiles are in different regions")
    ids, at = {}, 0
    for lv in (1, 2, 3, 4):
        ids[lv] = list(spare[at:at + table.rows[(p, lv)][0]])
        demand(len(ids[lv]) == table.rows[(p, lv)][0], "Not enough spare block numbers")
        at += len(ids[lv])
    out = {}
    for k in (1, 2):
        m = members["ED722_%s_%d.xac" % (parent, k)]
        raw = bytearray(_renumbered_blocks(view.read(m.offset, m.size), n, ids[k]))
        name_at = raw.index(parent.encode("ascii"), 28, 44)
        raw[24:28] = raw[name_at:name_at + 4] = code.encode("ascii")
        pack_into(">H", raw, 76, n)
        pack_into(">I", raw, 108, ids[k][0] if ids[k] else unpack_from(">I", raw, 108)[0])
        for name, sec_at, size in _sections_of(bytes(raw)):
            if name == "ZE-NAMEN-MMI":      # "the same street in this tile" now means the copy
                from .name_order import retile_aux
                raw[sec_at + 20:sec_at + size] = retile_aux(bytes(raw[sec_at + 20:sec_at + size]), p, n)
        out["ED722_%s_%d.xac" % (code, k)] = bytes(raw)
    for lv in (3, 4):
        for name in ["ED722_%d_%d.b" % (region, lv)] + (["ED722_4.b"] if lv == 4 else []):
            raw = view.read(members[name].offset, members[name].size)
            body, sizes = _unit_body(raw, p, True)
            vectors = _renumbered_blocks(body[:sizes[0]], n, ids[lv]) if ids[lv] else body[:sizes[0]]
            out[name] = _set_unit(raw, n, True, vectors + body[sizes[0]:], sizes)
        name = "ED722_%d_%d.v" % (region, lv)
        raw = view.read(members[name].offset, members[name].size)
        body, sizes = _unit_body(raw, p, False)
        out[name] = _set_unit(raw, n, False, body, sizes)
    xah = members["ED722.xah"]
    raw = bytearray(view.read(xah.offset, xah.size))
    for name, sec_at, size in _sections_of(bytes(raw)):
        if name == "XAC-STRUKTUR":
            row = bytearray(raw[sec_at + 24 + ROW * p:sec_at + 24 + ROW * (p + 1)])
            row[:4] = code.encode("ascii")
            raw[sec_at + 24 + ROW * n:sec_at + 24 + ROW * (n + 1)] = row
        elif name.startswith("XAC-STRUKTUR L"):
            lv = int(name[-1])
            row = bytearray(raw[sec_at + 24 + LEVEL_ROW * p:sec_at + 24 + LEVEL_ROW * (p + 1)])
            if ids[lv]:
                pack_into(">H", row, 18, ids[lv][0])
            raw[sec_at + 24 + LEVEL_ROW * n:sec_at + 24 + LEVEL_ROW * (n + 1)] = row
    out["ED722.xah"] = bytes(raw)
    if report is not None:
        report.update(clone_ids=ids, parent_number=p, parent_ids={lv: [table.rows[(p, lv)][1] + i for i in range(table.rows[(p, lv)][0])]
                                                                  for lv in (1, 2, 3, 4)})
    return out


# -- dividing a tile's cells --------------------------------------------------------------------

def tile_raster(tile_member: bytes):
    """``rasterinfos.Raster`` of a ``_1`` member."""
    from . import rasterinfos as ri
    return ri.decode(next(tile_member[at + 20:at + size] for name, at, size in _sections_of(tile_member)
                          if name == "RASTERINFOS"))


def raster_of(points: set, cell: int = 1000):
    """``rasterinfos.Raster`` that owns the cells with these south-west corners (native
    units): a grid just large enough, in a box two cells wider and higher, as on the disc;
    without cells, the placeholder of the disc's empty tiles."""
    from . import rasterinfos as ri
    if not points:
        return ri.Raster((-1330909, 3029900, -1330909 + 2 * cell, 3029900 + 2 * cell), 0, 0, set())
    x0, y0 = min(x for x, _ in points), min(y for _, y in points)
    cols = (max(x for x, _ in points) - x0) // cell + 1
    rows = (max(y for _, y in points) - y0) // cell + 1
    return ri.Raster((x0, y0, x0 + (cols + 2) * cell, y0 + (rows + 2) * cell), cols, rows,
                     {((x - x0) // cell, (y - y0) // cell) for x, y in points})


def owned_points(raster, cell: int = 1000) -> set:
    """South-west corners of the cells a raster owns."""
    return {(raster.box[0] + cell * c, raster.box[1] + cell * r) for c, r in raster.owned}


def with_raster(tile_member: bytes, raster) -> bytes:
    """A ``_1`` member with another ``RASTERINFOS`` (its last section; the header and the
    tile's ``ED722.xah`` row are not touched here: ``osm_xac.build`` writes them)."""
    from . import rasterinfos as ri
    name, at, size = _sections_of(tile_member)[-1]
    demand(name == "RASTERINFOS", "RASTERINFOS is not the last section")
    return tile_member[:at] + _frame("RASTERINFOS", ri.encode(raster))


def ras_with_cells(raw: bytes, points: set, tile: int) -> bytes:
    """``ED722.ras`` with these cells (south-west corners) given to ``tile``."""
    (x0, y0, cols, rows, cell), _ = db_raster(raw)
    out = bytearray(raw)
    for x, y in points:
        c, r = (x - x0) // cell, (y - y0) // cell
        demand(0 <= c < cols and 0 <= r < rows and (x - x0) % cell == 0 and (y - y0) % cell == 0, "Cell outside the database raster")
        pack_into(">H", out, 56 + 2 * (c * rows + r), tile)
    return bytes(out)


# -- the place index ----------------------------------------------------------------------------

def ort_with_tile(frame: bytes, group: int, beside: int, tile, which=None) -> tuple:
    """``ED722_<r>.ort`` (``ORTSNAMEN``) in which the places that list the tile ``beside``
    among the tiles where they have streets list ``tile`` as well: (bytes, places changed).
    ``which(place record)`` -> (it still has streets in ``beside``, it has streets in
    ``tile``), for a tile whose names were divided; without it every such place lists both.
    ``tile`` may be a list of tiles (the pieces of a tile split more than once): ``which``
    then gives a flag for ``beside`` and one for each of them.
    A place's trailer holds its tile numbers as u16 words, bit 15 set on all but the last
    (no limit known: the disc lists places in up to 49 tiles; 15 was assumed before the
    Benelux regions were read); the words follow its text in the name stream, so
    the stream changes size and the anchors (one per 16 names: key and stream offset) and
    the regions behind it (all that the header points to there) move."""
    from .locality_text import read_locality_text
    table = read_locality_text(frame, group)
    u = lambda at: unpack_from(">I", frame, at)[0]
    stream_at, stream_size = u(64), u(68)
    stream = frame[stream_at:stream_at + stream_size]
    out, last, shift_at, changed = bytearray(), 0, [], 0
    for ordinal, r in enumerate(table.records):
        words = [w & 0x7FFF for w in r.trailer_words]
        if ordinal % 16 == 0:
            shift_at.append(len(out) + r.stream_start - last)      # this block's new stream offset
        if beside not in words:
            continue
        tiles = list(tile) if isinstance(tile, (list, tuple)) else [tile]
        stay, *adds = which(r) if which else (True,) * (len(tiles) + 1)
        new_words = [w for w in words if w != beside or stay] + [t for t, add in zip(tiles, adds) if add and t not in words]
        if new_words and new_words != words:
            end = r.stream_end
            out += stream[last:end - 2 * len(words)]
            out += pack(">%dH" % len(new_words), *[w | 0x8000 for w in new_words[:-1]], new_words[-1])
            last = end
            changed += 1
    out += stream[last:]
    if not changed:
        return frame, 0
    # the frame again: the stream grows, what lies behind it moves (to a 4-byte boundary)
    fields = [(28, 32), (40, 44), (52, 56), (64, 68), (76, 80), (84, 88), (96, 100)]
    behind = sorted(u(a) for a, b in fields if u(b) and u(a) > stream_at)
    old_tail = behind[0] if behind else len(frame)
    demand(not any(frame[stream_at + stream_size:old_tail]), "Unexpected bytes after the name stream")
    new = bytearray(frame[:stream_at]) + out
    new += bytes(-len(new) % 4)
    shift = len(new) - old_tail
    new += frame[old_tail:]
    for a, b in fields:
        if u(b) and u(a) > stream_at:
            pack_into(">I", new, a, u(a) + shift)
    pack_into(">I", new, 68, len(out))
    anchors_at = u(28)
    demand(anchors_at < stream_at, "Anchors behind the name stream")
    for i, at in enumerate(shift_at):
        pack_into(">I", new, anchors_at + 12 * i + 8, at)
    pack_into(">I", new, 16, len(new) - 20)
    return bytes(new), changed
