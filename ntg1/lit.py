"""Container reader for the destination-entry index ``ED722a.LIT`` (ROADMAP M3).

Recovered from the V19 application (``ISLIM 2.106k``): the header parser
``CISGdbLitMainDirectory`` at ``0c1c71a8`` and the block directories
``CISGdbLitDirectory`` (``0c1d2940``, ``0c1d2c4c``). See docs/GDB-LIT.md.

Layout (big-endian):

* header: ``Lit\\x02``, s16 version (+11 = format version, must be 3…12),
  u16 header size, four u32 (time, ``HBIS``, time, ``NT``), u16 year, two
  u8, then eight u32 = a section table of (offset, count, size) triples plus
  two more values: the first block directory offset and the number of LIT
  blocks; then four u8: skip bytes, offset width, size width and the size
  of one block-directory entry.
* ``TTD`` record (third section): ``TTD\\0``, version 1, offset and size of
  a u16 table (the firmware swaps it on little-endian hosts).
* block directories: one per 256 blocks, entries of ``entry size`` bytes
  (u32 offset, u16 size here). The blocks tile the rest of the file.

Blocks: a 12-byte header (u16 entry count, u8 coordinate shift, u8
coordinate bits, s32 x0, s32 y0), then a **token table** (see
:class:`TokenTable`), then the records (countries, towns, postcodes,
streets with house numbers, POIs). The record layouts are defined by the
``TTD`` table itself, a schema that ``ntg1/lit_records.py`` interprets; see
docs/LIT.md.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass, field
from typing import Callable, Optional

MAGIC = b"Lit\x02"
TTD_MAGIC = b"TTD\x00"
BLOCKS_PER_DIRECTORY = 256

Reader = Callable[[int, int], bytes]


class LitError(ValueError):
    pass


@dataclass
class Header:
    format_version: int
    header_size: int
    build_time: int
    tag: bytes
    build_time2: int
    tag2: bytes
    year: int
    bytes_1a: tuple[int, int]
    sections: list[tuple[int, int, int]]   # (offset, count, record size)
    block_directory_offset: int
    block_count: int
    entry_skip: int
    offset_width: int
    size_width: int
    entry_size: int
    dataset: str
    release: str


@dataclass
class BlockHeader:
    """The fixed 12 bytes of a block, read directly (``lit_records.Block`` has the named fields)."""
    word0: int          # number of entries
    word2: int          # coordinate shift << 8 | coordinate bits (0x0518, 0x040c, ...)
    long4: int          # origin x (unsigned here)
    long8: int          # origin y
    token_count: int    # byte 12: first byte of the token table


@dataclass
class TokenTable:
    """Per-block string dictionary (offset 12 of every block).

    ``u8 count``, then per token a head byte ``(step << 4) | length``:
    the token's code is the previous code + ``step``; ``step`` 0 means an
    absolute code byte follows. ``length`` 0 means a length byte follows.
    Then the body. Codes increase and stay within 1..255; the encoder gives
    tokens the byte values that the block doesn't use as characters (space,
    letters, digits and common punctuation stay literal). In text, a byte that
    is a token code expands to that token's text, recursively (bodies may
    refer to earlier or later tokens, never to themselves; V19 nests up to 9
    deep). Checked on all 44,401 V19 blocks: every table parses, no cycles.
    """
    codes: dict[int, bytes]   # code -> raw body
    end: int                  # offset of the first byte after the table

    @classmethod
    def parse(cls, block: bytes, offset: int = 12) -> "TokenTable":
        p = offset
        n = block[p]
        p += 1
        codes: dict[int, bytes] = {}
        code = 0
        for _ in range(n):
            head = block[p]
            p += 1
            step, length = head >> 4, head & 15
            if step == 0:
                new = block[p]
                p += 1
            else:
                new = code + step
            if not code < new <= 0xFF:
                raise LitError(f"token code {new:#x} after {code:#x}")
            code = new
            if length == 0:
                length = block[p]
                p += 1
            if p + length > len(block):
                raise LitError("token table runs past the block")
            codes[code] = block[p:p + length]
            p += length
        return cls(codes, p)

    def _kept_for(self) -> list:
        """[the codes as they were, each code's expanded text as far as asked, the
        expansions longest first or None]: kept while the table stays as it is (a name
        written into a block asked for every token's text again, each time)."""
        kept = self.__dict__.get("_kept")
        if kept is None or kept[0] != self.codes:
            kept = self.__dict__["_kept"] = [dict(self.codes), {}, None]
        return kept

    def expansions(self) -> list:
        """[(expanded text, code)] of every token, the longest first (in the codes' order
        among equals): what a writer tries at each place of a text."""
        kept = self._kept_for()
        if kept[2] is None:
            kept[2] = sorted(((self.expand(bytes((c,))), c) for c in self.codes), key=lambda e: -len(e[0]))
        return kept[2]

    def expand(self, text: bytes) -> bytes:
        """Replace token codes in ``text`` by their (recursively expanded) text."""
        cache: dict[int, bytes] = self._kept_for()[1]

        def token(code: int, stack: tuple[int, ...]) -> bytes:
            if code in cache:
                return cache[code]
            if code in stack:
                raise LitError(f"token cycle through {code:#x}")
            out = bytearray()
            for c in self.codes[code]:
                out += token(c, stack + (code,)) if c in self.codes else bytes((c,))
            cache[code] = bytes(out)
            return cache[code]

        out = bytearray()
        for c in text:
            out += token(c, ()) if c in self.codes else bytes((c,))
        return bytes(out)

    def strings(self) -> dict[int, str]:
        """Every token, expanded, as Latin-1 text."""
        return {c: self.expand(bytes((c,))).decode("latin-1") for c in self.codes}


@dataclass
class LitFile:
    read: Reader
    size: Optional[int] = None
    header: Header = field(init=False)
    _blocks: Optional[list[tuple[int, int]]] = field(default=None, init=False, repr=False)
    _schema: Optional[object] = field(default=None, init=False, repr=False)

    def __post_init__(self):
        self.header = self._parse_header()

    @classmethod
    def from_disc(cls, disc) -> "LitFile":
        m = next((m for m in disc.members if m.name.upper().endswith(".LIT")), None)
        if m is None:
            raise LitError("no .LIT member on this disc")
        base = m.offset
        return cls(lambda off, n: disc.read(base + off, n), m.size)

    @classmethod
    def from_path(cls, path: str) -> "LitFile":
        import os
        f = open(path, "rb")

        def read(off: int, n: int) -> bytes:
            f.seek(off)
            return f.read(n)
        return cls(read, os.path.getsize(path))

    def _parse_header(self) -> Header:
        d = self.read(0, 0x190)
        if d[:4] != MAGIC:
            raise LitError(f"bad magic {d[:4]!r}")
        version = struct.unpack_from(">h", d, 4)[0] + 11
        hsize = struct.unpack_from(">H", d, 6)[0]
        t1, tag, t2, tag2 = struct.unpack_from(">I4sI4s", d, 8)
        year = struct.unpack_from(">H", d, 0x18)[0]
        b1a = (d[0x1A], d[0x1B])
        words = struct.unpack_from(">12I", d, 0x1C)   # 0x1c: reserved, then 3 triples, then 2 values
        sections = [tuple(words[1 + 3 * i:4 + 3 * i]) for i in range(3)]
        dir_off, nblocks = words[10], words[11]
        skip, ow, sw, es = d[0x4C], d[0x4D], d[0x4E], d[0x4F]
        if not 3 <= version <= 12:
            raise LitError(f"unsupported format version {version}")
        if skip + ow + sw != es:
            raise LitError("inconsistent block directory entry size")
        dataset = d[0x50:0xA0].split(b"\0")[0].decode("latin-1")
        release = d[0xA0:0xF0].split(b"\0")[0].decode("latin-1")
        return Header(version, hsize, t1, tag, t2, tag2, year, b1a, sections, dir_off, nblocks,
                      skip, ow, sw, es, dataset, release)

    # -- TTD table
    def ttd(self) -> tuple[int, int]:
        """(offset, size) of the TTD u16 table (third section record)."""
        off, count, size = self.header.sections[2]
        rec = self.read(off, 16)
        magic, ver, toff, tsize = struct.unpack(">4sIII", rec)
        if magic != TTD_MAGIC or ver != 1:
            raise LitError("missing TTD record")
        if toff < self.header.header_size or not 10 <= tsize <= 0x20000:
            raise LitError("implausible TTD table")
        return toff, tsize

    def ttd_table(self) -> list[int]:
        off, size = self.ttd()
        return list(struct.unpack(f">{size // 2}H", self.read(off, size - size % 2)))

    # -- blocks
    @property
    def directory_count(self) -> int:
        return -(-self.header.block_count // BLOCKS_PER_DIRECTORY)

    def blocks(self) -> list[tuple[int, int]]:
        """(offset, size) of every block (firmware masks the size with 0xF0FFFFFF)."""
        if self._blocks is None:
            h = self.header
            raw = self.read(h.block_directory_offset, h.block_count * h.entry_size)
            out = []
            for i in range(h.block_count):
                e = raw[i * h.entry_size:(i + 1) * h.entry_size][h.entry_skip:]
                off = int.from_bytes(e[:h.offset_width], "big")
                size = int.from_bytes(e[h.offset_width:h.offset_width + h.size_width], "big") & 0xF0FFFFFF
                if off == 0 or size >= 0x10000:
                    raise LitError(f"block {i}: bad directory entry")
                out.append((off, size))
            self._blocks = out
        return self._blocks

    def block(self, index: int) -> bytes:
        off, size = self.blocks()[index]
        return self.read(off, size)

    @staticmethod
    def block_header(data: bytes) -> BlockHeader:
        w0, w2, l4, l8 = struct.unpack_from(">HHII", data, 0)
        return BlockHeader(w0, w2, l4, l8, data[12])

    def block_tokens(self, index: int) -> TokenTable:
        return TokenTable.parse(self.block(index))

    # -- records (ntg1/lit_records.py)
    def schema(self):
        """The TTD table as a record schema."""
        if self._schema is None:
            from .lit_records import Schema
            self._schema = Schema(self.ttd_table())
        return self._schema

    def decode_block(self, index: int):
        """Header, tokens and records of one block (see ``lit_records.Block``)."""
        from .lit_records import decode_block
        return decode_block(self.schema(), self.block(index), index)

    def resolve(self, ref, cache: Optional[dict] = None):
        """Follow a reference: (block, record, item index or None), or None."""
        if not ref:
            return None
        blocks = cache if cache is not None else {}
        block = blocks.get(ref.block)
        if block is None:
            try:
                block = blocks[ref.block] = self.decode_block(ref.block)
            except IndexError:
                if ref.block < len(self.blocks()):
                    raise
                raise LitError(f"reference outside the block directory: {ref}") from None
        hit = block.entry(ref.entry)
        return None if hit is None else (block,) + hit

    def check_tiling(self) -> None:
        """The blocks follow the block directory without gaps and end at the end of the file."""
        h = self.header
        expected = h.block_directory_offset + h.block_count * h.entry_size
        for i, (off, size) in enumerate(self.blocks()):
            if off != expected:
                raise LitError(f"block {i} at {off}, expected {expected}")
            expected = off + size
        if self.size is not None and expected != self.size:
            raise LitError(f"blocks end at {expected}, file has {self.size} bytes")
