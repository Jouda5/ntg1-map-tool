"""Reader for the map-display database ``ED722_15_v32a.gdb`` (ROADMAP M3).

The layout was recovered from the V19 navigation application (``ISGdb``
component, ``ISGDB 34.70``); addresses below are in ``B00306710.XBD`` decoded
at ``0x0c002000``. See docs/GDB-LIT.md for the format write-up.

Structure (all integers big-endian):

* **File header** (``gdb_c``, parser ``0c3e7f08``/``0c3e8088``): magic
  ``DEADBEEF``, header length, format byte, flag, build time, two u16, then at
  +0x14 the bounding box ``min_x, min_y, max_x, max_y`` in XAC native units
  (``lon = x / 72000``, ``lat = y * 0.000009``), a layer count (u8), two
  reserved u32 and one ``(u32 offset, u16 size)`` record per layer.
* **Layer header** (``gdb_ebenen_header_c``): cell size, cluster size as a
  power of two in cells (``pot``), display scale range, the coordinate shift,
  an unparsed block, then the cluster index: ``count`` records
  ``(u32 offset, u16 header size)`` followed by ``count`` records
  ``(u16 tile count, u16 dictionary size)``. Clusters form a row-major grid
  over the bounding box.
* **Cluster** (``gdb_cluster_c``, ``0c3f54dc``): one 18-byte entry per tile
  (key, ``pot_x``, ``pot_y``, flag, coordinate bits, data offset, data size),
  then a 255-entry token dictionary used by the tile strings.
* **Tile** (``gdb_kachel_c``): ``u16 strings offset, u16 attribute table
  offset, u16 element count``, the elements, a front-coded string table and a
  u32 attribute table.
* **Elements** (``gdb_kachel_elemente_c``, ``0c4084e8``): a head byte
  ("Kopfbyte") with optional prefix bytes, a name reference, an attribute and
  a point list. Polygons and polylines use a bit-packed point stream
  (``CISGdbTileElementPointIterator``, ``0c3fea74``); single points use
  fixed-width coordinates.

What the attribute values and element classes mean is not decoded yet (only
observed: polyline attributes carry a small road category in the low byte,
polygon attributes are 0x10..0x1f).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Callable, Iterator, Optional

MAGIC = 0xDEADBEEF
NO_NAME = 0x3FFFF            # name reference "none" (firmware default 0x3ffff)
TILE_STRING_BASE = 0x3FF40000  # name reference = TILE_STRING_BASE + index into the tile's string table

FORM_POLYGON = 0
FORM_POLYLINE = 1
FORM_POINT = 2
FORM_NAMES = {FORM_POLYGON: "polygon", FORM_POLYLINE: "polyline", FORM_POINT: "point"}

Reader = Callable[[int, int], bytes]


class GdbError(ValueError):
    pass


# ---------------------------------------------------------------- helpers

def split_key(key: int) -> tuple[int, int, int]:
    """Tile key -> (layer index, x, y) in layer cells (firmware ``0c3f3b58``)."""
    lo, hi = key & 0xFFFF, key >> 16
    if key & 0x80000000:
        if key & 0x40000000:
            return lo >> 8, lo & 0xFF, hi & 0xFF
        return lo >> 12, lo & 0xFFF, hi & 0xFFF
    if key & 0x8000:
        return 1, lo & 0x7FFF, hi
    return 0, lo, hi


class BitReader:
    """MSB-first bit reader (firmware ``0c3ff2bc`` / ``0c3ff2f0``)."""

    def __init__(self, data: bytes, byte_offset: int):
        self.data = data
        self.pos = byte_offset * 8

    def bit(self) -> int:
        b = (self.data[self.pos >> 3] >> (7 - (self.pos & 7))) & 1
        self.pos += 1
        return b

    def bits(self, n: int) -> int:
        v = 0
        for _ in range(n):
            v = (v << 1) | self.bit()
        return v

    @property
    def byte_end(self) -> int:
        return (self.pos + 7) >> 3


def decode_point_stream(data: bytes, at: int, count: int, bits: int) -> tuple[list[tuple[int, int, int]], int]:
    """Bit-packed points of a polygon or polyline -> ([(x, y, flags)], end offset).

    Header: 1 flag bit F (2 extra flag bits per point follow), 2-bit mode,
    5-bit delta width W, then the reference point (X0, Y0) with ``bits`` bits
    each. Modes:

    * 0: every point is (X0 + W bits, Y0 + W bits)
    * 1: first point (X0 + W bits, Y0 + W bits); two 5-bit widths A and C,
      then per further point a sign bit + A bits (dx) and a sign bit + C
      bits (dy)
    * 2: a two-point segment: (X1, Y1) with W bits each, then two
      orientation bits that say which end is the start
    """
    r = BitReader(data, at)
    has_flags = r.bit()
    mode = r.bits(2)
    w = r.bits(5)
    x0 = r.bits(bits)
    y0 = r.bits(bits)
    pts: list[tuple[int, int, int]] = []
    if mode == 2:
        if count != 2:
            raise GdbError(f"two-point segment with {count} points")
        x1, y1 = r.bits(w), r.bits(w)
        flags = (r.bits(2), r.bits(2)) if has_flags else (0, 0)
        ox, oy = r.bit(), r.bit()
        xa, xb = (x0, x0 + x1) if ox else (x0 + x1, x0)
        ya, yb = (y0, y0 + y1) if oy else (y0 + y1, y0)
        pts = [(xa, ya, flags[0]), (xb, yb, flags[1])]
    elif mode == 1:
        a, c = r.bits(5), r.bits(5)
        x, y = x0 + r.bits(w), y0 + r.bits(w)
        pts.append((x, y, r.bits(2) if has_flags else 0))
        for _ in range(count - 1):
            sx = r.bit(); dx = r.bits(a)
            sy = r.bit(); dy = r.bits(c)
            x += -dx if sx else dx
            y += -dy if sy else dy
            pts.append((x, y, r.bits(2) if has_flags else 0))
    else:
        for _ in range(count):
            x, y = x0 + r.bits(w), y0 + r.bits(w)
            pts.append((x, y, r.bits(2) if has_flags else 0))
    return pts, r.byte_end


def decode_fixed_points(data: bytes, at: int, count: int, bits: int) -> tuple[list[tuple[int, int, int]], int]:
    """Fixed-width points (single-point elements), firmware ``0c3feaac``."""
    out = []
    for _ in range(count):
        if bits == 8:
            x, y = data[at], data[at + 1]; at += 2
        elif bits == 12:
            b0, b1, b2 = data[at:at + 3]; at += 3
            x, y = b0 + ((b2 & 0x0F) << 8), b1 + ((b2 & 0xF0) << 4)
        elif bits == 16:
            x, y = struct.unpack_from(">HH", data, at); at += 4
        elif bits == 24:
            x = int.from_bytes(data[at:at + 3], "big"); y = int.from_bytes(data[at + 3:at + 6], "big"); at += 6
        elif bits == 32:
            x, y = struct.unpack_from(">II", data, at); at += 8
        else:
            raise GdbError(f"unsupported coordinate width {bits}")
        out.append((x, y, 0))
    return out, at


def side_record_size(data: bytes, at: int) -> int:
    """Size of the per-element side record of polylines with head bit 0x40 (``0c3fde50``)."""
    h = data[at]
    if h & 0x80:
        return 4
    if h & 0x40:
        count, q = 1, at + 1
        if not h & 0x20:
            count = data[q]
        size = 1 if count == 1 else 2
        size += count if h & 0x08 else 2 * count
        return size + 4 + 4 * count
    return struct.unpack_from(">H", data, at + 2)[0]


# ---------------------------------------------------------------- data classes

@dataclass
class Element:
    index: int
    form: int                 # FORM_POLYGON / FORM_POLYLINE / FORM_POINT
    klass: int                # value set by 0xa0..0xbf prefix bytes (0xffff = never set)
    head: int                 # the head byte
    name_ref: int             # TILE_STRING_BASE + i, NO_NAME, or another reference
    attribute: int            # u32 for polygons/polylines; point code for points
    points: list[tuple[int, int, int]]   # tile-local (x, y, flags)
    offset: int               # byte offset of the head byte in the tile data
    side_record: bytes = b""
    point_flags: bool = False  # the point stream carries 2 flag bits per point (header bit F)
    stream_mode: int = -1      # point-stream mode used (0, 1, 2), -1 for single points

    @property
    def form_name(self) -> str:
        return FORM_NAMES.get(self.form, str(self.form))


@dataclass
class TileEntry:
    key: int
    pot_x: int
    pot_y: int
    flag: int
    bits: int
    offset: int
    size: int

    @property
    def layer(self) -> int:
        return split_key(self.key)[0]

    @property
    def cell(self) -> tuple[int, int]:
        _, x, y = split_key(self.key)
        return x, y


@dataclass
class Tile:
    entry: TileEntry
    origin: tuple[int, int]   # native coordinates of the tile's lower-left corner
    shift: int
    elements: list[Element]
    strings: list[str]
    attributes: list[int]

    def native(self, x: int, y: int) -> tuple[int, int]:
        return self.origin[0] + (x << self.shift), self.origin[1] + (y << self.shift)

    def name(self, element: Element) -> Optional[str]:
        ref = element.name_ref
        if TILE_STRING_BASE <= ref < TILE_STRING_BASE + len(self.strings):
            return self.strings[ref - TILE_STRING_BASE]
        return None


@dataclass
class ClusterRef:
    index: int
    offset: int
    header_size: int
    tile_count: int
    dictionary_size: int

    @property
    def empty(self) -> bool:
        return self.tile_count == 0 or self.offset == 0


@dataclass
class Layer:
    index: int
    offset: int
    size: int
    cell_w: int
    cell_h: int
    pot_x: int
    pot_y: int
    scale_min: int
    scale_max: int
    shift: int
    unknown_53: int
    clusters_x: int
    clusters_y: int
    clusters: list[ClusterRef] = field(default_factory=list)

    @property
    def cluster_w(self) -> int:
        return self.cell_w << self.pot_x

    @property
    def cluster_h(self) -> int:
        return self.cell_h << self.pot_y


@dataclass
class Header:
    header_length: int
    format: int
    flag: int
    build_time: int
    word_0e: int
    word_10: int
    min_x: int
    min_y: int
    max_x: int
    max_y: int
    layer_count: int
    reserved: tuple[int, int]
    layer_table: list[tuple[int, int]]


# ---------------------------------------------------------------- tile parsing

def parse_tile_elements(data: bytes, bits: int) -> list[Element]:
    """All elements of one tile (``0c408388`` reset + ``0c4084e8`` next)."""
    strings_at, attrs_at = struct.unpack_from(">HH", data, 0)
    attributes = _attribute_table(data, attrs_at)
    p = 4
    count = struct.unpack_from(">H", data, p)[0]
    p += 2
    form, klass, name, attr = FORM_POLYGON, 0xFFFF, NO_NAME, 0
    out: list[Element] = []
    for i in range(count):
        head = data[p]; p += 1
        while head & 0x80:          # prefix bytes
            kind = head & 0xE0
            if kind == 0xA0:
                low = head & 0x1F
                if low == 0:
                    klass = struct.unpack_from(">H", data, p)[0]; p += 2
                elif low <= 15:
                    klass += low
                else:
                    klass += low - 32
            elif kind == 0xC0:
                form = head & 0x0F
            else:
                raise GdbError(f"element {i}: bad prefix byte {head:#04x} at {p - 1:#x}")
            head = data[p]; p += 1
        start = p - 1
        side = b""
        if form in (FORM_POLYGON, FORM_POLYLINE):
            mode = head & 3
            if mode == 1:
                name = NO_NAME
            elif mode == 2:
                name += struct.unpack_from(">h", data, p)[0]; p += 2
            elif mode == 3:
                name = struct.unpack_from(">I", data, p)[0]; p += 4
            mode = (head >> 2) & 3
            if mode == 1:
                attr = attributes[data[p]]; p += 1
            elif mode == 2:
                attr = attributes[struct.unpack_from(">H", data, p)[0]]; p += 2
            elif mode == 3:
                attr = struct.unpack_from(">I", data, p)[0]; p += 4
            if form == FORM_POLYGON:
                n = (head >> 4) & 7
                if n == 1:
                    n, p = _count(data, p)
            else:
                n = {0x00: 2, 0x10: 3, 0x20: 4}.get(head & 0x30)
                if n is None:
                    n, p = _count(data, p)
                if head & 0x40:
                    size = side_record_size(data, p)
                    side = data[p:p + size]; p += size
            point_flags, stream_mode = bool(data[p] & 0x80), (data[p] >> 5) & 3
            points, p = decode_point_stream(data, p, n, bits)
            element_attr, element_name = attr, name
        elif form == FORM_POINT:
            code = head & 0x3F
            if code == 62:
                code = data[p]; p += 1
            elif code == 63:
                code = struct.unpack_from(">H", data, p)[0]; p += 2
            # code 61 carries an extra value only in format versions > 31 (not seen here)
            attr = code          # the firmware also stores it as the "previous attribute"
            element_name = struct.unpack_from(">I", data, p)[0]; p += 4   # not kept as previous name
            points, p = decode_fixed_points(data, p, 1, bits)
            element_attr = code
        else:
            raise GdbError(f"element {i}: unknown form {form}")
        if form == FORM_POINT:
            point_flags, stream_mode = False, -1
        out.append(Element(i, form, klass, head, element_name, element_attr, points, start, side,
                           point_flags, stream_mode))
        if p > strings_at:
            raise GdbError(f"element {i} runs past the string table ({p:#x} > {strings_at:#x})")
    if p != strings_at:
        raise GdbError(f"elements end at {p:#x}, string table starts at {strings_at:#x}")
    return out


def _count(data: bytes, p: int) -> tuple[int, int]:
    n = data[p]; p += 1
    if n == 0xFF:
        n = struct.unpack_from(">H", data, p)[0]; p += 2
    return n, p


def _attribute_table(data: bytes, at: int) -> list[int]:
    n = (len(data) - at) // 4
    return list(struct.unpack_from(f">{n}I", data, at)) if n > 0 else []


def parse_tile_strings(data: bytes, dictionary: dict[int, bytes]) -> list[str]:
    """Front-coded string table (``0c3fa5a0``), expanded with the cluster dictionary.

    Bytes with a non-empty dictionary entry are tokens and expand recursively
    (``0c3fa794``). See :func:`parse_tile_strings_raw` for the layout.
    """
    return [expand_tokens(raw, dictionary).decode("latin-1") for raw in parse_tile_strings_raw(data)]


def parse_tile_strings_raw(data: bytes) -> list[bytes]:
    """The tile's strings as stored (token-coded, before dictionary expansion).

    u16 count, then per string: before every 256th string a skip value, and
    before every 16th one another (u8; 0xff = u16 follows): the distance from
    after the skip value to the next group's skip value of the same kind, 0
    for the last group. Then a header byte (prefix length << 5 | length,
    length 31 = u16 follows) and the bytes after the shared prefix.
    """
    at = struct.unpack_from(">H", data, 0)[0]
    count = struct.unpack_from(">H", data, at)[0]
    p = at + 2
    out: list[bytes] = []
    prev = b""
    for i in range(count):
        for every in (0xFF, 0x0F):
            if i & every == 0:
                v = data[p]; p += 1
                if v == 0xFF:
                    p += 2
        h = data[p]; p += 1
        prefix, length = h >> 5, h & 0x1F
        if length == 31:
            length = struct.unpack_from(">H", data, p)[0]; p += 2
        raw = prev[:prefix] + data[p:p + length]
        p += length
        prev = raw
        out.append(raw)
    return out


def parse_dictionary(block: bytes) -> dict[int, bytes]:
    """Cluster token dictionary: 255 cumulative u16 end offsets + the token bytes (``0c3f6a94``)."""
    if len(block) < 510:
        return {}
    ends = struct.unpack_from(">255H", block, 0)
    text = block[510:]
    tokens = {}
    for code in range(1, 256):
        a = 0 if code == 1 else ends[code - 2]
        b = ends[code - 1]
        if b > a:
            tokens[code] = text[a:b]
    return tokens


def expand_tokens(raw: bytes, tokens: dict[int, bytes], depth: int = 0) -> bytes:
    if depth > 32:
        raise GdbError("token expansion too deep")
    out = bytearray()
    for c in raw:
        t = tokens.get(c)
        if t is not None:
            out += expand_tokens(t, tokens, depth + 1)
        else:
            out.append(c)
    return bytes(out)


# ---------------------------------------------------------------- the file

class GdbFile:
    """Lazy reader over the GDB member. ``read(offset, size)`` is relative to the member."""

    INDEX_AT = 0x487   # u32 cluster count inside a layer header; the index follows

    def __init__(self, read: Reader, size: Optional[int] = None):
        self.read = read
        self.size = size
        self.header = self._parse_header()
        self._layers: dict[int, Layer] = {}
        self._cluster_cache: dict[tuple[int, int], tuple[list[TileEntry], dict[int, bytes]]] = {}

    @classmethod
    def from_disc(cls, disc) -> "GdbFile":
        m = next((m for m in disc.members if m.name.lower().endswith(".gdb")), None)
        if m is None:
            raise GdbError("no .gdb member on this disc")
        base = m.offset
        return cls(lambda off, n: disc.read(base + off, n), m.size)

    @classmethod
    def from_path(cls, path: str) -> "GdbFile":
        f = open(path, "rb")

        def read(off: int, n: int) -> bytes:
            f.seek(off)
            return f.read(n)
        import os
        return cls(read, os.path.getsize(path))

    # -- header and layers
    def _parse_header(self) -> Header:
        d = self.read(0, 0x40)
        magic, hlen = struct.unpack_from(">II", d, 0)
        if magic != MAGIC:
            raise GdbError(f"bad magic {magic:#x}")
        fmt, flag = d[8], d[9]
        build, w0e, w10 = struct.unpack_from(">IHH", d, 10)
        min_x, min_y, max_x, max_y = struct.unpack_from(">iiii", d, 0x14)
        n = d[0x24]
        reserved = struct.unpack_from(">II", d, 0x25)
        d = self.read(0x2D, 6 * n)
        table = [struct.unpack_from(">IH", d, 6 * i) for i in range(n)]
        return Header(hlen, fmt, flag, build, w0e, w10, min_x, min_y, max_x, max_y, n, reserved, table)

    def layer(self, index: int) -> Layer:
        if index in self._layers:
            return self._layers[index]
        off, size = self.header.layer_table[index]
        d = self.read(off, size)
        cw, ch, px, py = struct.unpack_from(">IIBB", d, 0)
        smin, smax = struct.unpack_from(">II", d, 0x0A)
        shift, u53 = d[0x52], d[0x53]
        h = self.header
        nx = -(-(h.max_x - h.min_x) // (cw << px))
        ny = -(-(h.max_y - h.min_y) // (ch << py))
        count = struct.unpack_from(">I", d, self.INDEX_AT)[0]
        if count != nx * ny:
            raise GdbError(f"layer {index}: {count} clusters, grid {nx}x{ny}")
        idx, sizes = self.INDEX_AT + 4, self.INDEX_AT + 4 + 6 * count
        if sizes + 4 * count != size:
            raise GdbError(f"layer {index}: index does not fill the layer header")
        clusters = []
        for i in range(count):
            co, hs = struct.unpack_from(">IH", d, idx + 6 * i)
            tc, ds = struct.unpack_from(">HH", d, sizes + 4 * i)
            clusters.append(ClusterRef(i, co, hs, tc, ds))
        layer = Layer(index, off, size, cw, ch, px, py, smin, smax, shift, u53, nx, ny, clusters)
        self._layers[index] = layer
        return layer

    def layers(self) -> list[Layer]:
        return [self.layer(i) for i in range(self.header.layer_count)]

    # -- geometry helpers
    def cluster_index_at(self, layer: Layer, x: int, y: int) -> int:
        h = self.header
        cx = (x - h.min_x) // layer.cluster_w
        cy = (y - h.min_y) // layer.cluster_h
        if not (0 <= cx < layer.clusters_x and 0 <= cy < layer.clusters_y):
            raise GdbError("point outside the database bounds")
        return cy * layer.clusters_x + cx

    def clusters_in(self, layer: Layer, min_x: int, min_y: int, max_x: int, max_y: int) -> list[int]:
        h = self.header
        cx0 = max(0, (min_x - h.min_x) // layer.cluster_w)
        cx1 = min(layer.clusters_x - 1, (max_x - h.min_x) // layer.cluster_w)
        cy0 = max(0, (min_y - h.min_y) // layer.cluster_h)
        cy1 = min(layer.clusters_y - 1, (max_y - h.min_y) // layer.cluster_h)
        return [cy * layer.clusters_x + cx for cy in range(cy0, cy1 + 1) for cx in range(cx0, cx1 + 1)]

    def tile_origin(self, layer: Layer, entry: TileEntry) -> tuple[int, int]:
        x, y = entry.cell
        return self.header.min_x + x * layer.cell_w, self.header.min_y + y * layer.cell_h

    def tile_bounds(self, layer: Layer, entry: TileEntry) -> tuple[int, int, int, int]:
        ox, oy = self.tile_origin(layer, entry)
        return ox, oy, ox + (layer.cell_w << entry.pot_x), oy + (layer.cell_h << entry.pot_y)

    # -- clusters and tiles
    def cluster(self, layer: Layer, index: int) -> tuple[list[TileEntry], dict[int, bytes]]:
        k = (layer.index, index)
        if k in self._cluster_cache:
            return self._cluster_cache[k]
        ref = layer.clusters[index]
        if ref.empty:
            result: tuple[list[TileEntry], dict[int, bytes]] = ([], {})
        else:
            d = self.read(ref.offset, ref.header_size)
            entries = [TileEntry(*struct.unpack_from(">IHHBBII", d, 18 * i)) for i in range(ref.tile_count)]
            for e in entries:
                if e.layer != layer.index:
                    raise GdbError(f"tile key {e.key:#x} is not in layer {layer.index}")
            result = (entries, parse_dictionary(d[18 * ref.tile_count:]))
        if len(self._cluster_cache) > 64:
            self._cluster_cache.clear()
        self._cluster_cache[k] = result
        return result

    def tile(self, layer: Layer, entry: TileEntry, dictionary: dict[int, bytes]) -> Tile:
        data = self.read(entry.offset, entry.size)
        elements = parse_tile_elements(data, entry.bits)
        strings = parse_tile_strings(data, dictionary)
        attrs = _attribute_table(data, struct.unpack_from(">H", data, 2)[0])
        return Tile(entry, self.tile_origin(layer, entry), layer.shift, elements, strings, attrs)

    def tiles_in(self, layer_index: int, min_x: int, min_y: int, max_x: int, max_y: int) -> Iterator[Tile]:
        layer = self.layer(layer_index)
        for ci in self.clusters_in(layer, min_x, min_y, max_x, max_y):
            entries, dictionary = self.cluster(layer, ci)
            for e in entries:
                bx0, by0, bx1, by1 = self.tile_bounds(layer, e)
                if bx1 < min_x or bx0 > max_x or by1 < min_y or by0 > max_y:
                    continue
                yield self.tile(layer, e, dictionary)

    # -- export
    def features(self, layer_index: int, min_x: int, min_y: int, max_x: int, max_y: int) -> list[dict]:
        """Elements in a native rectangle as plain dicts (native coordinates)."""
        out = []
        for t in self.tiles_in(layer_index, min_x, min_y, max_x, max_y):
            for e in t.elements:
                pts = [t.native(x, y) for x, y, _ in e.points]
                name, fields = split_label(t.name(e))
                item = {"tile": f"{t.entry.key:08x}", "index": e.index, "form": e.form_name,
                        "class": e.klass, "attribute": e.attribute, "name": name, "points": pts}
                if fields:
                    item["fields"] = fields
                out.append(item)
        return out


def split_label(text: Optional[str]) -> tuple[Optional[str], dict[str, str]]:
    """Point labels can carry extra lines "<digit><value>": 0 postcode, 1 town, 2 street
    (observed; 4 looks like a phone number). Returns (first line, {digit: value})."""
    if not text or "\n" not in text:
        return text, {}
    first, *rest = text.split("\n")
    return first, {line[0]: line[1:] for line in rest if line}


def geojson(features: list[dict]) -> dict:
    """Features from :meth:`GdbFile.features` as GeoJSON (WGS84 degrees)."""
    def ll(p):
        return [round(p[0] / 72000, 7), round(p[1] * 0.000009, 7)]
    out = []
    for f in features:
        coords = [ll(p) for p in f["points"]]
        if f["form"] == "point":
            geom = {"type": "Point", "coordinates": coords[0]}
        elif f["form"] == "polygon" and len(coords) >= 3:
            geom = {"type": "Polygon", "coordinates": [coords + [coords[0]]]}
        else:
            geom = {"type": "LineString", "coordinates": coords}
        props = {k: v for k, v in f.items() if k != "points"}
        out.append({"type": "Feature", "geometry": geom, "properties": props})
    return {"type": "FeatureCollection", "features": out}
