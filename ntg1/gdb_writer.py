"""GDB tile writer (ROADMAP M3): the inverse of ``gdb.parse_tile_elements`` and friends.

``encode_tile`` turns elements, raw (token-coded) strings and an attribute
table into tile bytes that ``ntg1.gdb`` decodes back to the same content.
See docs/GDB-LIT.md for the format. Encoding choices:

* prefix bytes: a class change (``0xA0``) and a form change (``0xC0|form``)
  are written before the element that needs them;
* name: repeat (mode 0) if unchanged, "none" (1), difference (2) if it fits
  in s16, else literal u32 (3). Single points carry their name as u32 and
  don't change the running name;
* attribute: repeat (0), index into the tile's attribute table (1: u8,
  2: u16) or literal u32 (3). Single points set the running attribute to
  their code, as in the firmware;
* point stream: the reference point is the minimum corner; mode 2 for
  two-point lines, otherwise mode 0 or 1, whichever is smaller (or the
  element's original mode when ``keep_modes`` is set); widths are minimal
  (mode 1 keeps the bounding-box width for the first point and uses at
  least 1 bit per difference, as the original does);
* strings: front-coded with up to 7 shared bytes within each group of 16
  (a group starts with a whole string, so a skip can land there); skip
  values before every 16th and 256th string point at the next group's skip
  value (0 for the last group), counted from after the skip value; values
  of 250 or more use the long form (0xff + u16);
* counts of 250 points or more use the long form (0xff + u16).
"""
from __future__ import annotations

import struct
from typing import Optional, Sequence

from .gdb import FORM_POINT, FORM_POLYGON, FORM_POLYLINE, NO_NAME, Element, GdbError, split_key


def _need(v: int) -> int:
    return max(v, 0).bit_length()


class BitWriter:
    """MSB-first bit writer (the inverse of ``gdb.BitReader``)."""

    def __init__(self):
        self.out = bytearray()
        self.acc = 0
        self.n = 0

    def bits(self, value: int, n: int) -> None:
        if n and not 0 <= value < (1 << n):
            raise GdbError(f"value {value} doesn't fit {n} bits")
        for i in range(n - 1, -1, -1):
            self.acc = (self.acc << 1) | ((value >> i) & 1)
            self.n += 1
            if self.n == 8:
                self.out.append(self.acc)
                self.acc = self.n = 0

    def bytes(self) -> bytes:
        if self.n:
            return bytes(self.out) + bytes([(self.acc << (8 - self.n)) & 0xFF])
        return bytes(self.out)


def point_stream_size(points: Sequence[tuple], bits: int, flags: bool, mode: int) -> Optional[int]:
    """Size in bits of a point stream in the given mode, or None if the mode can't hold the points."""
    n = len(points)
    if n == 0:
        return None
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, y0 = min(xs), min(ys)
    w = max(1, _need(max(xs) - x0), _need(max(ys) - y0))
    fb = 2 if flags else 0
    if w > 31:
        return None
    head = 1 + 2 + 5 + 2 * bits
    if mode == 0:
        return head + n * (2 * w + fb)
    if mode == 2:
        return None if n != 2 else head + 2 * w + 2 * fb + 2
    a = max(1, _need(max([abs(points[i + 1][0] - points[i][0]) for i in range(n - 1)] or [0])))
    c = max(1, _need(max([abs(points[i + 1][1] - points[i][1]) for i in range(n - 1)] or [0])))
    if a > 31 or c > 31:
        return None
    return head + 10 + 2 * w + fb + (n - 1) * (2 + a + c + fb)


def choose_mode(points: Sequence[tuple], bits: int, flags: bool) -> int:
    if len(points) == 2:
        return 2
    sizes = [(point_stream_size(points, bits, flags, m), m) for m in (0, 1)]
    sizes = [s for s in sizes if s[0] is not None]
    if not sizes:
        raise GdbError("points too far apart for a point stream")
    return min(sizes)[1]


def encode_point_stream(points: Sequence[tuple], bits: int, flags: bool, mode: Optional[int] = None) -> bytes:
    """Bit-packed points ``(x, y, flags)`` (tile-local) of a polygon or polyline."""
    if mode is None:
        mode = choose_mode(points, bits, flags)
    if point_stream_size(points, bits, flags, mode) is None:
        raise GdbError(f"mode {mode} can't hold {len(points)} points")
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, y0 = min(xs), min(ys)
    w = max(1, _need(max(xs) - x0), _need(max(ys) - y0))     # the original never writes width 0
    out = BitWriter()
    out.bits(1 if flags else 0, 1)
    out.bits(mode, 2)
    out.bits(w, 5)
    out.bits(x0, bits)
    out.bits(y0, bits)
    if mode == 2:
        (xa, ya, fa), (xb, yb, fb) = points
        out.bits(abs(xb - xa), w)
        out.bits(abs(yb - ya), w)
        if flags:
            out.bits(fa, 2)
            out.bits(fb, 2)
        out.bits(1 if xa == x0 else 0, 1)
        out.bits(1 if ya == y0 else 0, 1)
    elif mode == 1:
        n = len(points)
        a = max(1, _need(max(abs(points[i + 1][0] - points[i][0]) for i in range(n - 1)))) if n > 1 else 1
        c = max(1, _need(max(abs(points[i + 1][1] - points[i][1]) for i in range(n - 1)))) if n > 1 else 1
        out.bits(a, 5)
        out.bits(c, 5)
        x, y, f = points[0]
        out.bits(x - x0, w)
        out.bits(y - y0, w)
        if flags:
            out.bits(f, 2)
        for nx, ny, nf in points[1:]:
            dx, dy = nx - x, ny - y
            out.bits(1 if dx < 0 else 0, 1)
            out.bits(abs(dx), a)
            out.bits(1 if dy < 0 else 0, 1)
            out.bits(abs(dy), c)
            if flags:
                out.bits(nf, 2)
            x, y = nx, ny
    else:
        for x, y, f in points:
            out.bits(x - x0, w)
            out.bits(y - y0, w)
            if flags:
                out.bits(f, 2)
    return out.bytes()


def encode_fixed_point(x: int, y: int, bits: int) -> bytes:
    if bits == 8:
        return bytes((x, y))
    if bits == 12:
        if not (0 <= x < 4096 and 0 <= y < 4096):
            raise GdbError(f"point ({x}, {y}) doesn't fit 12 bits")
        return bytes((x & 0xFF, y & 0xFF, (x >> 8) | ((y >> 8) << 4)))
    if bits == 16:
        return struct.pack(">HH", x, y)
    if bits == 24:
        return x.to_bytes(3, "big") + y.to_bytes(3, "big")
    if bits == 32:
        return struct.pack(">II", x, y)
    raise GdbError(f"unsupported coordinate width {bits}")


def _count(n: int) -> bytes:
    return bytes((n,)) if n < 250 else b"\xff" + struct.pack(">H", n)   # the original switches at 250


def encode_elements(elements: Sequence[Element], attributes: Sequence[int], bits: int,
                    keep_modes: bool = False) -> bytes:
    index = {}
    for i, a in enumerate(attributes):
        index.setdefault(a, i)
    out = bytearray(struct.pack(">H", len(elements)))
    form, klass, name, attr = FORM_POLYGON, 0xFFFF, NO_NAME, 0
    for e in elements:
        if e.klass != klass:
            d = e.klass - klass
            if 1 <= d <= 15:
                out.append(0xA0 | d)
            elif -16 <= d <= -1:
                out.append(0xA0 | (d + 32))
            else:
                out.append(0xA0)
                out += struct.pack(">H", e.klass)
            klass = e.klass
        if e.form != form:
            out.append(0xC0 | e.form)
            form = e.form
        if e.form == FORM_POINT:
            code = e.attribute
            if code < 62:
                out.append(code)
            elif code < 0x100:
                out += bytes((62, code))
            else:
                out.append(63)
                out += struct.pack(">H", code)
            attr = code
            out += struct.pack(">I", e.name_ref)
            x, y, _ = e.points[0]
            out += encode_fixed_point(x, y, bits)
            continue
        if e.form not in (FORM_POLYGON, FORM_POLYLINE):
            raise GdbError(f"element {e.index}: unknown form {e.form}")
        head, tail = 0, bytearray()
        if e.name_ref == NO_NAME:          # the original always writes "none" explicitly
            head |= 1
        elif e.name_ref == name:
            pass
        elif -0x8000 <= e.name_ref - name <= 0x7FFF:
            head |= 2
            tail += struct.pack(">h", e.name_ref - name)
        else:
            head |= 3
            tail += struct.pack(">I", e.name_ref)
        name = e.name_ref
        if e.attribute == attr:
            pass
        elif e.attribute in index and index[e.attribute] < 0x100:
            head |= 1 << 2
            tail.append(index[e.attribute])
        elif e.attribute in index:
            head |= 2 << 2
            tail += struct.pack(">H", index[e.attribute])
        else:
            head |= 3 << 2
            tail += struct.pack(">I", e.attribute)
        attr = e.attribute
        n = len(e.points)
        if e.form == FORM_POLYGON:
            if n in (0, 2, 3, 4, 5, 6, 7):
                head |= n << 4
            else:
                head |= 1 << 4
                tail += _count(n)
        else:
            if n in (2, 3, 4):
                head |= (n - 2) << 4
            else:
                head |= 0x30
                tail += _count(n)
            if e.side_record:
                head |= 0x40
                tail += e.side_record
        mode = e.stream_mode if keep_modes and e.stream_mode >= 0 else None
        out.append(head)
        out += tail
        out += encode_point_stream(e.points, bits, e.point_flags, mode)
    return bytes(out)


def encode_strings(raw: Sequence[bytes]) -> bytes:
    """The tile's string table from raw (token-coded) strings."""
    bodies = []
    prev = b""
    for i, s in enumerate(raw):
        shared = 0
        while i % 16 and shared < min(len(prev), len(s), 7) and prev[shared] == s[shared]:
            shared += 1
        rest = s[shared:]
        head = bytes(((shared << 5) | min(len(rest), 31),))
        if len(rest) >= 31:
            head += struct.pack(">H", len(rest))
        bodies.append(head + rest)
        prev = s
    n = len(raw)
    skips = {(i, k): 0 for i in range(n) for k in (256, 16) if i % k == 0}
    for _ in range(8):                         # widths of the skip values depend on the values
        width = {key: (1 if v < 250 else 3) for key, v in skips.items()}   # as for counts: long from 250
        pos, out_pos = {}, 0
        for i in range(n):
            for k in (256, 16):
                if (i, k) in skips:
                    pos[(i, k)] = out_pos
                    out_pos += width[(i, k)]
            out_pos += len(bodies[i])
        new = {}
        for (i, k) in skips:
            nxt = pos.get((i + k, k))
            new[(i, k)] = 0 if nxt is None else nxt - (pos[(i, k)] + width[(i, k)])
        if new == skips:
            break
        skips = new
    out = bytearray(struct.pack(">H", n))
    for i in range(n):
        for k in (256, 16):
            if (i, k) in skips:
                v = skips[(i, k)]
                out += bytes((v,)) if v < 250 else b"\xff" + struct.pack(">H", v)
        out += bodies[i]
    return bytes(out)


class TileOver64K(GdbError):
    """A tile whose 16-bit header offsets cannot reach its tables; ``size``: its bytes."""
    def __init__(self, size: int):
        super().__init__("tile larger than 64 KB (%d bytes)" % size)
        self.size = size


def encode_tile(elements: Sequence[Element], raw_strings: Sequence[bytes], attributes: Sequence[int],
                bits: int, keep_modes: bool = False) -> bytes:
    """A whole tile: header, elements, string table, attribute table."""
    body = encode_elements(elements, attributes, bits, keep_modes)
    strings = encode_strings(raw_strings)
    strings_at = 4 + len(body)
    attrs_at = strings_at + len(strings)
    if attrs_at + 4 * len(attributes) > 0xFFFF:
        raise TileOver64K(attrs_at + 4 * len(attributes))
    return (struct.pack(">HH", strings_at, attrs_at) + body + strings
            + b"".join(struct.pack(">I", a) for a in attributes))


def build_gdb(gdb, replace: Optional[dict] = None, chunk: int = 1 << 22, refs=None):
    """The whole GDB file with some tiles replaced; yields byte chunks.

    ``replace`` maps ``(layer, cluster index, tile key)`` to new tile bytes, or to the
    tiles that take the tile's place: ``[(TileEntry, bytes)]``, which together cover
    its cells (``gdb_country.rebuild_tile`` divides a tile whose content does not fit).
    Everything before the first cluster (file header, layer headers and the
    region after them that ``ntg1.gdb`` doesn't read yet) is copied, with the
    cluster offsets in the layer headers updated, and the header size and tile
    count of a cluster that got more tiles. Clusters follow in (layer,
    index) order, each header 4-byte aligned and followed by its tiles, as in
    the original. Tiles keep the original's sharing: entries that pointed at
    the same data still do (a replaced tile gets its own copy), so with no
    replacements the file is rebuilt byte for byte.

    ``refs``: ``refs(replace) -> (number of tables, directory and tables)``,
    the route reference tables for the disc the file goes on
    (``gdb_refs.rebuild``). They take the place of the file's own, which end where
    the first cluster starts, and the clusters move up or down behind them.
    """
    replace = dict(replace or {})
    clusters = [(L, c) for L in gdb.layers() for c in L.clusters if not c.empty]
    start = min(c.offset for _, c in clusters)
    prefix = bytearray(gdb.read(0, start))
    if refs is not None:
        from . import gdb_refs
        tables = gdb_refs.Tables(gdb.read)
        if not tables.offset + tables.size <= tables.end <= start < tables.end + 4:
            raise GdbError("the reference tables do not end where the clusters start")
        count, body = refs(replace)
        prefix = prefix[:tables.offset] + body
        struct.pack_into(">HII", prefix, gdb_refs.HEAD_AT, count, tables.offset, gdb_refs.ENTRY * count)
        start = len(prefix)
    layout = []              # (header offset, header bytes, [(offset, data or None)])
    offset = start
    placed: dict[int, int] = {}     # original data offset -> new offset
    for L, c in clusters:
        raw_header = gdb.read(c.offset, c.header_size)
        entries, _ = gdb.cluster(L, c.index)
        new = []             # (entry, new data or None for the original's)
        for e in entries:
            data = replace.pop((L.index, c.index, e.key), None)
            new += data if isinstance(data, list) else [(e, data)]
        if len(new) != len(entries):
            new = cluster_order(new)
            if len(new) > CLUSTER_TILES.get(L.index, 0):
                raise GdbError(f"layer {L.index} cluster {c.index}: {len(new)} tiles, more than a cluster holds")
        header = bytearray(18 * len(new)) + raw_header[18 * len(entries):]
        if len(header) > 0xFFFF:
            raise GdbError(f"layer {L.index} cluster {c.index}: header larger than 64 KB")
        offset = (offset + 3) & ~3
        header_at = offset
        offset += len(header)
        tiles = []
        for i, (e, data) in enumerate(new):
            if data is None and e.offset in placed:
                at, size, write = placed[e.offset], e.size, None
            else:
                write = gdb.read(e.offset, e.size) if data is None else data
                at, size = offset, len(write)
                offset += size
                if data is None:
                    placed[e.offset] = at
            struct.pack_into(">IHHBBII", header, 18 * i, e.key, e.pot_x, e.pot_y, e.flag, e.bits, at, size)
            tiles.append((at, write))
        layout.append((header_at, header, tiles))
        index = L.offset + 0x48B
        struct.pack_into(">IH", prefix, index + 6 * c.index, header_at, len(header))
        struct.pack_into(">H", prefix, index + 6 * len(L.clusters) + 4 * c.index, len(new))
    if replace:
        raise GdbError(f"tiles not found: {sorted(replace)[:3]}")
    yield bytes(prefix)
    pos = start
    buf = bytearray()
    for header_at, header, tiles in layout:
        buf += bytes(header_at - pos)
        buf += header
        pos = header_at + len(header)
        for at, data in tiles:
            if data is not None:
                if at != pos:
                    raise GdbError("internal layout error")
                buf += data
                pos += len(data)
        if len(buf) >= chunk:
            yield bytes(buf)
            buf.clear()
    if buf:
        yield bytes(buf)


# the most tiles a cluster of each layer has on the original (layer 0: Paris); a cluster
# whose tiles are divided takes no more (the unit's limits are 65,535 tiles and a 64 KB
# header, but its memory for a cluster is not known)
CLUSTER_TILES = {0: 490, 1: 120, 2: 45, 3: 41, 4: 17}


def cluster_order(tiles: list) -> list:
    """The tiles of a cluster, [(TileEntry, data)], in the order its header lists them:
    the Z-order of their first cells, x in the lower bit (every cluster of the original).
    The tiles' data follows in the same order; the unit looks a tile up by its offset."""
    def z(item) -> int:
        _, x, y = split_key(item[0].key)
        return sum(((x >> b & 1) << 2 * b) | ((y >> b & 1) << 2 * b + 1) for b in range(16))
    return sorted(tiles, key=z)


def rename_labels(gdb, layer: int, box: tuple, old: str, new: str) -> dict:
    """Replacement tiles that rename the label ``old`` to ``new`` in the tiles of
    ``layer`` touching ``box`` (native min_x, min_y, max_x, max_y).

    Only whole strings equal to ``old`` change (not address lines that contain
    it). The new text is written literally, so none of its bytes may be a token
    of the cluster dictionary. Returns a ``build_gdb`` replace dict.
    """
    from .gdb import _attribute_table, parse_tile_elements, parse_tile_strings, parse_tile_strings_raw
    L = gdb.layer(layer)
    out = {}
    for ci in gdb.clusters_in(L, *box):
        entries, dictionary = gdb.cluster(L, ci)
        for e in entries:
            x0, y0, x1, y1 = gdb.tile_bounds(L, e)
            if x1 < box[0] or x0 > box[2] or y1 < box[1] or y0 > box[3]:
                continue
            data = gdb.read(e.offset, e.size)
            strings = parse_tile_strings(data, dictionary)
            if old not in strings:
                continue
            raw = new.encode("latin-1")
            if set(raw) & set(dictionary):
                raise GdbError(f"{new!r} uses bytes that are tokens in cluster {ci}")
            raws = parse_tile_strings_raw(data)
            for i, s in enumerate(strings):
                if s == old:
                    raws[i] = raw
            elements = parse_tile_elements(data, e.bits)
            attrs = _attribute_table(data, struct.unpack_from(">H", data, 2)[0])
            out[(layer, ci, e.key)] = encode_tile(elements, raws, attrs, e.bits, keep_modes=True)
    return out
