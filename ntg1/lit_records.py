"""Record decoder for LIT blocks (ROADMAP M3): the ``TTD`` schema interpreter.

The LIT describes its own record layouts. The ``TTD`` table in the file
header is a program of 10-word instructions (one structure definition per
record type) and the navigation software runs it with a small interpreter
(V19 application: ``0c44b7e4`` in the ``ISLIT 1.95`` library; set-up at
``0c44b728``). This module is a port of that interpreter plus a builder that
turns its event stream into records. Nothing about record layouts is
hard-coded here: the block header, the token table and every record type come
out of the schema. See docs/GDB-LIT.md for the format description.

Instruction (u16 words): ``w0`` = flags | opcode, ``w1`` destination register,
``w2`` field id, ``w3`` field sub-id, ``w4``/``w5`` operands, ``w6``/``w7``
condition mask (high/low word), ``w8``/``w9`` condition value.

Flags in ``w0``: 0x8000 disabled, 0x4000 header instruction (skipped when the
structure is entered through GOTO, because the dispatcher has already read
that byte), 0x2000 peek (do not consume), 0x1000 accumulate (add to the
previous value), 0x0800 conditional on ``(flags & mask) == value``, 0x0400
negate the condition.
"""
from __future__ import annotations

import gc
import weakref
from dataclasses import dataclass, field
from typing import Iterator, Optional, Union

from . import lit_compiled
from .lit import LitError, TokenTable

# opcodes
BEGIN, END = 0x10, 0x11
OPCODES = {
    0x10: "BEGIN", 0x11: "END",
    0x20: "svar", 0x21: "s8", 0x22: "s16", 0x23: "s24", 0x24: "s32",
    0x25: "uvar", 0x26: "u8", 0x27: "u16", 0x28: "u24", 0x29: "u32",
    0x40: "coord", 0x41: "ref", 0x42: "string", 0x43: "bytes", 0x44: "text",
    0x60: "arg8", 0x61: "arg16", 0x62: "arg32", 0x63: "repeat_index", 0x64: "loop_index",
    0x65: "next_id", 0x80: "const", 0x81: "bits",
    0xA0: "LOOP", 0xA1: "ENDLOOP", 0xA2: "REPEAT",
    0xC0: "GOTO", 0xC1: "CALL", 0xC2: "CALLBITS", 0xC3: "TRAP",
}
DESTINATIONS = {
    1: "loop_count", 2: "string_len", 3: "coord_bits", 4: "flags", 5: "flags<<8",
    6: "flags<<16", 7: "flags<<24", 8: "repeat_count", 9: "blob_len",
}

# event codes returned by the interpreter (as in the firmware)
EV_INT, EV_REF, EV_COORD, EV_BYTES, EV_TEXT, EV_STRING = 2, 3, 4, 5, 6, 7
EV_STRUCT, EV_RETURN, EV_CALL, EV_REPEAT, EV_JUMP, EV_END = 1, 0, -1, -2, -3, -4

# field ids with a meaning established from the data (docs/GDB-LIT.md)
FIELD_TYPE = 82
F_ENTRY_COUNT, F_SHIFT, F_X0, F_Y0 = 70, 41, 37, 38
F_TOKEN_CODE, F_TOKEN_TEXT = 91, 93
F_PREFIX, F_NAME, F_TARGET, F_OWNER = 53, 59, 60, 102
F_POSITION, F_BOX_MIN, F_BOX_MAX = 34, 62, 61
F_KEY, F_LIST, F_MEMBER = 73, 54, 86

FIELD_NAMES = {
    34: "position", 37: "x0", 38: "y0", 41: "shift", 53: "prefix", 54: "list",
    55: "code", 59: "name", 60: "target", 61: "box_max", 62: "box_min", 70: "entries",
    73: "key", 83: "letter", 86: "member", 102: "owner", 513: "country_no",
}


def _s8(b: int) -> int:
    return b - 256 if b & 0x80 else b


class Schema:
    """The ``TTD`` program: ``words[4]`` = words per instruction, ``words[5]`` = total words."""

    def __init__(self, words: list[int]):
        if len(words) < 20 or words[4] < 10 or words[5] != len(words):
            raise LitError("implausible TTD table")
        self.words = words
        self.size = words[4]
        self.total = words[5]

    @property
    def count(self) -> int:
        return self.total // self.size

    def instruction(self, index: int) -> list[int]:
        return self.words[index * self.size:(index + 1) * self.size]

    def types(self) -> dict[int, int]:
        """Structure type id -> instruction index of its BEGIN."""
        out = {}
        for i in range(1, self.count):
            w = self.instruction(i)
            if w[0] & 0xFF == BEGIN and w[2]:
                out[w[2]] = i
        return out

    def disassemble(self) -> list[str]:
        out = []
        for i in range(1, self.count):
            w = self.instruction(i)
            w0, op = w[0], w[0] & 0xFF
            s = OPCODES.get(op, f"op{op:#x}")
            if op == BEGIN:
                s += f" type {w[2]}"
            elif op == END:
                s += f" -> {w[4] // self.size}" if w[4] else " (return)"
            elif op == 0x80:
                s += f" {(w[4] << 16) | w[5]}"
            elif op == 0x81:
                s += f" flags>>{w[4]} & {(1 << w[5]) - 1:#x}"
            elif op in (0xC0, 0xC1):
                s += f" @{w[4] // self.size}" + (f" arg={w[5]}" if op == 0xC1 and w[5] else "")
            elif op == 0xC2:
                s += f" @{w[4] // self.size} arg=flags>>{w[5] >> 8} & {(1 << (w[5] & 255)) - 1:#x}"
            if w[1]:
                s += f" -> {DESTINATIONS.get(w[1], w[1])}"
            if op != BEGIN and (w[2] or w[3]):
                s += f"  field {w[2]}" + (f".{w[3]}" if w[3] else "")
            notes = []
            for bit, name in ((0x1000, "accumulate"), (0x2000, "peek"), (0x4000, "header"), (0x8000, "disabled")):
                if w0 & bit:
                    notes.append(name)
            if w0 & 0x800:
                mask, value = (w[6] << 16) | w[7], (w[8] << 16) | w[9]
                notes.append(f"if {'not ' if w0 & 0x400 else ''}(flags & {mask:#x}) == {value:#x}")
            if notes:
                s += "   [" + ", ".join(notes) + "]"
            out.append(("\n" if op == BEGIN and i > 1 else "") + f"{i:3d}  {s}")
        return out


class _Frame:
    __slots__ = ("ip", "flags", "loop_count", "string_len", "repeat_count", "blob_len", "arg",
                 "repeat_ip", "loop_ip", "repeat_index", "loop_index")

    def __init__(self, ip: int, arg: int = 0):
        self.arg = arg
        self.reset(ip)

    def reset(self, ip: int) -> None:
        self.ip = ip
        self.flags = 0
        self.loop_count = self.string_len = self.repeat_count = self.blob_len = 0
        self.repeat_ip = self.loop_ip = 0
        self.repeat_index = self.loop_index = -1


_DERIVED = (0x60, 0x61, 0x62, 0x63, 0x64, 0x65, 0x80, 0x81)   # fields computed without reading


class _ByteReader:
    """Byte source for decoding. Integer reads without a field id ("controls":
    flags, counts, lengths) are logged, so a record can be written back."""

    def __init__(self, data: bytes):
        self.d = data
        self.p = 0
        self.controls: list[int] = []

    def mark(self) -> int:
        return self.p

    def reset(self, pos: int) -> None:
        self.p = pos

    def _u8(self) -> int:
        try:
            b = self.d[self.p]
        except IndexError:
            raise LitError("record data runs past the block") from None
        self.p += 1
        return b

    def _uint(self, n: int) -> int:
        v = 0
        for _ in range(n):
            v = (v << 8) | self._u8()
        return v

    def _log(self, w, v: int) -> int:
        if w[2] == 0:
            self.controls.append(v)
        return v

    def uint(self, n: int, w) -> int:
        return self._log(w, self._uint(n))

    def sint(self, n: int, w) -> int:
        v = self._uint(n)
        return self._log(w, v - (1 << (8 * n)) if v >> (8 * n - 1) else v)

    def uvar(self, w) -> int:
        b = self._u8()
        n = {0xFC: 2, 0xFD: 3, 0xFE: 4}.get(b)
        return self._log(w, b if n is None else self._uint(n))

    def svar(self, w) -> int:
        b = _s8(self._u8())
        n = {-124: 2, -125: 3, -126: 4}.get(b)
        if n is None:
            return self._log(w, b)
        v = self._uint(n)
        return self._log(w, v - (1 << (8 * n)) if v >> (8 * n - 1) else v)

    def coord(self, bits: int, w) -> tuple:
        if bits == 8:
            return self._u8(), self._u8()
        if bits == 12:
            x, y, b = self._u8(), self._u8(), self._u8()
            return x + ((b & 15) << 8), y + ((b & 0xF0) << 4)
        if bits == 16:
            return self._uint(2), self._uint(2)
        if bits == 24:
            return self._uint(3), self._uint(3)
        return 0, 0

    def take(self, n: int, w) -> bytes:
        if self.p + n > len(self.d):
            raise LitError("record data runs past the block")
        v = self.d[self.p:self.p + n]
        self.p += n
        return v

    def ref(self, ref: list, own: int, w) -> tuple[int, int]:
        b = self._u8()
        if b == 0xFF:
            ref[0] = ref[1] = -1
        elif not b & 0x80:                       # same block, entry + b
            ref[1] = (ref[1] + b) & 0xFFFF
        else:
            group, low = b & 0x60, b & 15
            if group == 0x00:
                ref[0] += low
            elif group == 0x20:
                ref[0] -= low
            elif group == 0x40:
                delta = (low << 8) | self._u8()
                ref[0] += delta - 0x1000 if delta & 0x800 else delta
            elif low == 13:
                ref[0] = own + _s8(self._u8())
            elif low == 12:
                ref[0] = own
            elif low == 14:
                self.p += 3
            else:
                ref[0] = (low << 16) | self._uint(2)
            if b & 0x10:
                ref[1] = self._uint(2)
            else:
                ref[1] = (ref[1] + _s8(self._u8())) & 0xFFFF
        return ref[0], ref[1]

    def derived(self, w, value) -> None:
        """A field computed without reading (const, bits, arg, index, next_id)."""


class Interpreter:
    """Port of the firmware's schema interpreter. :meth:`step` returns one event.

    Events are ``(code, field, sub, value, accumulate)``; ``code`` is one of
    the ``EV_*`` constants. Integer fields come with the instruction's
    accumulate flag: the consumer adds the value to the previous value of that
    field. ``io`` is a byte reader (decoding) or a ``lit_writer`` byte writer
    (encoding): the same control flow serves both directions.
    """

    def __init__(self, schema: Schema, data: bytes = b"", block: int = 0, start: int = 1, io=None):
        self.s = schema
        self.io = io if io is not None else _ByteReader(data)
        self.level = 0
        self.frames = [_Frame(start * schema.size)]
        self.own = [block, 0]          # id of the record being read (block, entry)
        self.ref = [0, 0]              # last reference, the base for relative ones
        self.coord_bits = 0
        self.entry_count: Optional[int] = None   # entries in this block, for next_id
        self.entered_by_goto = False

    @property
    def p(self) -> int:
        return self.io.mark()

    def step(self):  # noqa: C901 - mirrors the firmware's switch
        s, words, size, total = self.s, self.s.words, self.s.size, self.s.total
        f = self.frames[self.level]
        ip = f.ip
        while True:
            if not 0 < ip < total:
                raise LitError(f"schema position {ip} out of range")
            w = words[ip:ip + size]
            w0 = w[0]
            if w0 & 0x8000:
                ip += size
                continue
            if w0 & 0x800:
                ok = ((f.flags >> 16) & w[6]) == w[8] and (f.flags & w[7]) == w[9]
                if bool(w0 & 0x400) == ok:
                    ip += size
                    continue
            op, dest, fid, sub = w0 & 0xFF, w[1], w[2], w[3]
            io = self.io
            start, mask, value, code = io.mark(), 0, None, EV_INT
            if op == BEGIN:
                if fid:
                    value, mask, fid = fid, 0xFFFFFFFF, FIELD_TYPE
                else:
                    code = EV_STRUCT
                if self.entered_by_goto:
                    while words[ip + size] & 0x4000:
                        ip += size
                    self.entered_by_goto = False
                f.repeat_index = f.loop_index = -1
                f.repeat_count = f.repeat_ip = f.loop_ip = 0
            elif op == END:
                if f.repeat_index >= 0 and f.repeat_index + 1 < f.repeat_count and f.repeat_ip:
                    f.repeat_index += 1
                    ip, code = f.repeat_ip, EV_REPEAT
                elif w[4] == 0:
                    if self.level > 0:
                        self.level -= 1
                        code = EV_RETURN
                    else:
                        code = EV_END
                else:
                    if w[4] >= total:
                        raise LitError("END target out of range")
                    self.entered_by_goto = False
                    ip, code = w[4] - size, EV_JUMP
                    f.reset(ip)
            elif op == 0x20:
                value, mask = io.svar(w), 0xFFFFFFFF
            elif 0x21 <= op <= 0x24:
                n = op - 0x20
                value, mask = io.sint(n, w), (1 << (8 * n)) - 1
            elif op == 0x25:
                value, mask = io.uvar(w), 0xFFFFFFFF
            elif 0x26 <= op <= 0x29:
                n = op - 0x25
                value, mask = io.uint(n, w), (1 << (8 * n)) - 1
            elif op == 0x40:
                value, code = io.coord(self.coord_bits, w), EV_COORD
            elif op == 0x41:
                value, code = io.ref(self.ref, self.own[0], w), EV_REF
            elif op == 0x42:
                value, code = io.take(f.string_len, w), EV_STRING
            elif op == 0x43:
                value, code = io.take(f.blob_len, w), EV_BYTES
            elif op == 0x44:
                value, code = io.take(f.blob_len, w), EV_TEXT
            elif op == 0x60:
                value, mask = f.arg & 0xFF, 0xFF
            elif op == 0x61:
                value, mask = f.arg & 0xFFFF, 0xFFFF
            elif op == 0x62:
                value, mask = f.arg, 0xFFFFFFFF
            elif op == 0x63:
                value, mask = f.repeat_index, 0xFFFF
            elif op == 0x64:
                value, mask = f.loop_index, 0xFFFF
            elif op == 0x65:                      # id of the entry after this record's items
                blk, ent = self.own[0], self.own[1] + 1 + f.repeat_count
                if self.entry_count is not None and ent >= self.entry_count:
                    blk, ent = blk + 1, 0         # it is the first entry of the next block
                value, code = (blk, ent), EV_REF
            elif op == 0x80:
                value, mask = (w[4] << 16) | w[5], 0xFFFFFFFF
            elif op == 0x81:
                mask = (1 << w[5]) - 1 if w[5] <= 31 else 0xFFFFFFFF
                value = (f.flags >> w[4]) & mask
            elif op == 0xA0:
                code = EV_STRUCT
                if f.loop_count == 0:
                    while words[ip] & 0xFF != 0xA1:
                        ip += size
                        if ip >= total:
                            raise LitError("LOOP without ENDLOOP")
                    fid = sub = 0
                else:
                    if f.loop_index >= 0:
                        raise LitError("nested LOOP")
                    f.loop_index, f.loop_ip = 0, ip
            elif op == 0xA1:
                code = EV_STRUCT
                if not f.loop_count or f.loop_index < 0 or not f.loop_ip:
                    raise LitError("ENDLOOP without LOOP")
                f.loop_index += 1
                if f.loop_index < f.loop_count:
                    ip = f.loop_ip
                else:
                    f.loop_index = -1
            elif op == 0xA2:
                if f.repeat_count == 0:
                    while words[ip + size] & 0xFF != END:
                        ip += size
                        if ip + size >= total:
                            raise LitError("REPEAT without END")
                    fid = sub = 0
                    code = EV_STRUCT
                else:
                    if f.repeat_index >= 0:
                        raise LitError("REPEAT entered twice")
                    f.repeat_index, f.repeat_ip, code = 0, ip, EV_REPEAT
            elif op == 0xC0:
                if not 0 < w[4] < total:
                    raise LitError("GOTO target out of range")
                ip, self.entered_by_goto, code = w[4] - size, True, EV_STRUCT
            elif op in (0xC1, 0xC2):
                target = w[4]
                if not 0 < target < total or words[target] != BEGIN or self.level > 2:
                    raise LitError("bad CALL")
                arg = w[5]
                if op == 0xC2:
                    arg = (f.flags >> (w[5] >> 8)) & ((1 << (w[5] & 0xFF)) - 1)
                self.level += 1
                if len(self.frames) <= self.level:
                    self.frames.append(_Frame(target))
                self.frames[self.level].reset(target)
                self.frames[self.level].arg = arg
                code = EV_CALL
            else:
                raise LitError(f"schema opcode {op:#x} at instruction {ip // size}")

            if fid and op in _DERIVED:
                io.derived(w, value)
            if code == EV_INT and dest:
                add, v = w0 & 0x1000, value & 0xFFFFFFFF
                low = v & 0xFFFF
                if dest == 1:
                    f.loop_count = (f.loop_count + low) & 0xFFFF if add else low
                elif dest == 2:
                    f.string_len = (f.string_len + low) & 0xFFFF if add else low
                elif dest == 3:
                    self.coord_bits = (self.coord_bits + low) & 0xFFFF if add else low
                elif 4 <= dest <= 7:
                    shift = (dest - 4) * 8
                    m = (mask << shift) & 0xFFFFFFFF
                    new = (f.flags + (v << shift)) if add else (v << shift)
                    f.flags = ((f.flags & ~m) | (new & m)) & 0xFFFFFFFF
                elif dest == 8:
                    f.repeat_count = (f.repeat_count + low) & 0xFFFF if add else low
                elif dest == 9:
                    f.blob_len = (f.blob_len + low) & 0xFFFF if add else low
                else:
                    raise LitError(f"schema destination {dest}")
            if w0 & 0x2000:
                io.reset(start)
            ip += size
            if fid == 0 and code > 0:
                continue
            f.ip = ip
            return code, fid, sub, value, bool(w0 & 0x1000)


# Ref, Field, Struct and Record with slots: a country's decoded blocks are tens of millions
# of them (a session of Germany's about 10 GB, Dec 16), and a slotted object is a fifth
# smaller. Record has slots for the notes writers hang on records too (subset_lit
# ``_kept`` and ``_index``, lit_street ``_old``): a record with a dict of its own took
# 160 bytes, 6% of a session; it takes 104 (Dec 17).
@dataclass(frozen=True, slots=True)
class Ref:
    """Reference to an entry: ``block`` number and ``entry`` index in that block."""
    block: int
    entry: int

    def __bool__(self) -> bool:
        return self.block >= 0

    def __str__(self) -> str:
        return f"{self.block}:{self.entry}" if self else "-"


Value = Union[int, Ref, tuple, bytes, "Struct"]

# The block and entry numbers of decoded references, one object each: a country's millions
# of references name a few thousand blocks and entries (Germany's 12.9 million: 19 million
# numbers, 0.5 GB, Dec 16). No more of them than a file has blocks and a block has entries.
_NUMBERS: dict = {}

# While a country's blocks are decoded to stay in memory together (``sharing``): its
# equal references are one object, its equal numbers are one object (those of its
# positions too), and its lists are as long as what they hold. Luxembourg's 120,590
# references name 51,343 entries, its 40,721 numbers above 256 are 4,265 values, and its
# 67,119 items have room for 154,470 fields more than they hold (a list that grew by one
# has room for four): a seventh of a session together (Dec 17; Germany's session: 8 GB).
# References are frozen and numbers are numbers, so nothing can tell; the tables go when
# the blocks are decoded.
_SHARED: Optional[tuple] = None         # ({block: {entry: Ref}}, {number: number}) while sharing


class sharing:
    """``with sharing():`` the blocks decoded inside share their equal references and
    numbers and have lists without spare room (see ``_SHARED``)."""

    def __enter__(self):
        global _SHARED
        self.was = _SHARED
        if _SHARED is None:
            _SHARED = ({}, {})
        return self

    def __exit__(self, *exc):
        global _SHARED
        _SHARED = self.was
        return False


def _exact(s: "Struct") -> None:
    """The structure's lists without spare room."""
    s.fields = list(s.fields)
    if s.items:
        s.items = list(tuple(list(item) for item in s.items))


@dataclass(slots=True)
class Field:
    id: int
    sub: int
    value: Value


@dataclass(slots=True)
class Struct:
    """One structure: its type id, head fields and repeat items (lists of fields)."""
    type: int
    fields: list[Field] = field(default_factory=list)
    items: list[list[Field]] = field(default_factory=list)

    def get(self, fid: int, sub: Optional[int] = None, item: Optional[int] = None, default=None):
        for f in (self.fields if item is None else self.items[item]):
            if f.id == fid and (sub is None or f.sub == sub):
                return f.value
        return default

    def all(self, fid: int, sub: Optional[int] = None, item: Optional[int] = None) -> list:
        return [f.value for f in (self.fields if item is None else self.items[item])
                if f.id == fid and (sub is None or f.sub == sub)]


@dataclass(slots=True)
class _Record(Struct):
    entry: int = 0       # entry index of the record; item i is entry + 1 + i
    offset: int = 0      # byte offset in the block
    # Values read without a field id, in reading order, starting with the type
    # byte: flags, counts and lengths. The writer needs them to re-encode the
    # record; a generator computes them (lit_writer).
    controls: list = field(default_factory=list)


class Record(_Record):
    """A record: a structure with its entry number, its place and its control values.
    The three more slots are the notes writers hang on records while they work (they
    are not fields: unset until a writer sets one, not compared, not copied)."""
    __slots__ = ("_old", "_kept", "_index")


@dataclass
class Block:
    """A decoded LIT block."""
    index: int
    entry_count: int
    shift: int           # coordinates are stored >> shift
    coord_bits: int      # 8, 12, 16 or 24
    x0: int
    y0: int
    tokens: TokenTable
    records: list[Record]

    def native(self, xy: tuple) -> tuple:
        """Stored coordinate -> XAC native units (lon = x / 72000, lat = y * 0.000009)."""
        return self.x0 + (xy[0] << self.shift), self.y0 + (xy[1] << self.shift)

    def lonlat(self, xy: tuple) -> tuple:
        x, y = self.native(xy)
        return x / 72000, y * 0.000009

    def text(self, raw: bytes) -> str:
        return self.tokens.expand(bytes(raw)).decode("latin-1")

    def entry(self, n: int) -> Optional[tuple]:
        """Entry index -> (record, None) for a record or (record, item index) for an item."""
        lo, hi = 0, len(self.records) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            r = self.records[mid]
            if n < r.entry:
                hi = mid - 1
            elif n > r.entry + len(r.items):
                lo = mid + 1
            else:
                return (r, None) if n == r.entry else (r, n - r.entry - 1)
        return None

    def names(self, record: Struct) -> list[str]:
        """Names of a name-list record: items are front-coded on the raw (token) bytes."""
        out, prev = [], b""
        for i in range(len(record.items)):
            raw = prev[:record.get(F_PREFIX, item=i, default=0)] + bytes(record.get(F_NAME, item=i, default=b""))
            out.append(self.text(raw))
            prev = raw
        return out

    def name(self, record: Struct, item: int) -> str:
        return self.names(record)[item]


# The functions ``lit_compiled`` writes from a schema: {its words (the header's function)
# or (words, dispatcher, coordinate bits) (the records'): function, or None for a schema
# it does not support}.
_COMPILED: dict = {}
_COMPILED_FOR: "weakref.WeakKeyDictionary[Schema, dict]" = weakref.WeakKeyDictionary()


def _compiled_header(schema: Schema):
    mine = _COMPILED_FOR.get(schema)
    if mine is None:
        mine = _COMPILED_FOR[schema] = {}
    if None not in mine:
        key = tuple(schema.words)
        if key not in _COMPILED:
            _COMPILED[key] = lit_compiled.build_header(schema.words, schema.size)
        mine[None] = _COMPILED[key]
    return mine[None]


def _compiled(schema: Schema, dispatcher: int, coord_bits: int):
    mine = _COMPILED_FOR.get(schema)
    if mine is None:
        mine = _COMPILED_FOR[schema] = {}
    if (dispatcher, coord_bits) not in mine:
        key = (tuple(schema.words), dispatcher, coord_bits)
        if key not in _COMPILED:
            names = {"Record": Record, "Struct": Struct, "Field": Field, "Ref": Ref, "new": object.__new__,
                     "set_block": Ref.block.__set__, "set_entry": Ref.entry.__set__,
                     "one": _NUMBERS.setdefault, "_exact": _exact}
            _COMPILED[key] = lit_compiled.build(schema.words, schema.size, dispatcher, coord_bits, names)
        mine[dispatcher, coord_bits] = _COMPILED[key]
    return mine[dispatcher, coord_bits]


def _decode_compiled(schema: Schema, data: bytes, index: int) -> Optional[Block]:
    """``decode_block`` by the compiled functions; None when they cannot."""
    head = _compiled_header(schema)
    if head is None:
        return None
    try:
        header, codes, coord_bits, p, dispatcher = head(data)
        decode = _compiled(schema, dispatcher, coord_bits)
        if decode is None:
            return None
        block = Block(index, header.get(F_ENTRY_COUNT, 0), header.get(F_SHIFT, 0), coord_bits,
                      header.get(F_X0, 0), header.get(F_Y0, 0), TokenTable(codes, p), [])
        end = decode(data, p, index, 0, 0, header.get(F_ENTRY_COUNT), block.records, _SHARED)
    except MemoryError:
        raise
    except Exception:           # the interpreter says what is wrong
        return None
    return block if end == len(data) else None


def _header(vm: Interpreter, index: int) -> Block:
    """The block header and token table: a block without records yet."""
    header: dict[int, int] = {}
    codes: dict[int, bytes] = {}
    code = 0
    while True:                                    # the first structure is the block header
        ev, fid, sub, value, add = vm.step()
        if ev == EV_JUMP:
            break
        if ev == EV_INT:
            if fid == F_TOKEN_CODE:
                code = code + value if add else value
            else:
                header[fid] = value
        elif ev in (EV_TEXT, EV_BYTES) and fid == F_TOKEN_TEXT:
            codes[code] = bytes(value)
        elif ev == EV_END:
            raise LitError("block ends in its header")
    block = Block(index, header.get(F_ENTRY_COUNT, 0), header.get(F_SHIFT, 0), vm.coord_bits,
                  header.get(F_X0, 0), header.get(F_Y0, 0), TokenTable(codes, vm.p), [])
    vm.entry_count = header.get(F_ENTRY_COUNT)
    return block


def decode_block(schema: Schema, data: bytes, index: int = 0) -> Block:
    """Decode a whole block: header, token table and all records up to the end marker.

    The block is read by the functions ``lit_compiled`` writes from the schema; what they
    cannot read (bad data, an unusual schema) is left to ``decode_block_interpreted``,
    which gives the result or the error.

    The cycle collector waits meanwhile: a block holds no cycles, but its some 20,000
    new objects make it run dozens of times, each time over whatever else is alive (222 s
    of the 401 s of Estonia's points of interest, Dec 24)."""
    paused = gc.isenabled()
    if paused:
        gc.disable()
    try:
        if type(data) is bytes:
            block = _decode_compiled(schema, data, index)
            if block is not None:
                return block
        return decode_block_interpreted(schema, data, index)
    finally:
        if paused:          # who has stopped it enables it: never left off
            gc.enable()


def decode_block_interpreted(schema: Schema, data: bytes, index: int = 0) -> Block:
    """``decode_block`` by the interpreter alone, one instruction at a time."""
    vm = Interpreter(schema, data, index)
    block = _header(vm, index)
    entry = 0
    stack: list[Struct] = []
    target: Optional[list[Field]] = None           # list that receives fields
    last: dict[int, int] = {}                      # for accumulated fields
    lasts: list[dict[int, int]] = []
    pending: Optional[tuple[int, int]] = None      # field of a CALL whose structure comes next
    offset = vm.p
    controls = vm.io.controls
    ctl_start = len(controls)
    one = _NUMBERS.setdefault
    shared = _SHARED
    refs, same = (shared[0], shared[1].setdefault) if shared is not None else (None, None)
    while True:
        vm.own[1] = entry
        ev, fid, sub, value, add = vm.step()
        if ev == EV_INT and fid == FIELD_TYPE:
            if pending is not None:                # sub-structure of a CALL
                child = Struct(value)
                target.append(Field(pending[0], pending[1], child))
                stack.append(child)
                lasts.append(last)
                last, pending = {}, None
            else:
                rec = Record(value, entry=entry, offset=offset)
                block.records.append(rec)
                stack, lasts, last = [rec], [], {}
            target = stack[-1].fields
        elif ev == EV_INT:
            if add:
                value += last.get(fid, 0)
            last[fid] = value
            if same is not None and not -5 <= value <= 256:
                value = same(value, value)
            target.append(Field(fid, sub, value))
        elif ev == EV_REF:
            b, e = value
            if refs is None:
                ref = Ref(one(b, b), one(e, e))
            else:
                to = refs.get(b)
                if to is None:
                    to = refs[one(b, b)] = {}
                ref = to.get(e)
                if ref is None:
                    ref = to[one(e, e)] = Ref(one(b, b), one(e, e))
            target.append(Field(fid, sub, ref))
        elif ev in (EV_COORD, EV_BYTES, EV_TEXT, EV_STRING):
            if ev != EV_COORD:
                value = bytes(value)
            elif same is not None:      # a position's two numbers
                value = tuple([same(v, v) for v in value])
            target.append(Field(fid, sub, value))
        elif ev == EV_REPEAT:
            if vm.level != len(stack) - 1:
                raise LitError("repeat outside its structure")
            target = []
            stack[-1].items.append(target)
        elif ev == EV_CALL:
            pending = (fid, sub)
        elif ev == EV_RETURN:
            child = stack.pop()
            if shared is not None:
                _exact(child)
            last = lasts.pop()
            target = stack[-1].items[-1] if stack[-1].items else stack[-1].fields
        elif ev == EV_JUMP:                        # back to the dispatcher: the record is complete
            entry += 1 + len(stack[0].items)
            offset = vm.p
            stack[0].controls = controls[ctl_start:]
            ctl_start = len(controls)
            if shared is not None:
                _exact(stack[0])
        elif ev == EV_END:
            stack[0].controls = controls[ctl_start:]
            if shared is not None:
                _exact(stack[0])
            break
    if vm.p != len(data):
        raise LitError(f"block {index}: records end at {vm.p}, block has {len(data)} bytes")
    return block



# -- a decoded block in plain form: across processes --
# Blocks decoded in worker processes come back to the process that works on them. Pickled
# as they are, a block's objects take half as long to read back as to decode (each object
# through its class's own pickling); as nested tuples of numbers and bytes they pickle
# fast, and the objects are made from them here (Luxembourg's 24 blocks, Dec 17: decoded
# in 4.4 s, pickled back in 2.3 s; from the plain form in a tenth of that).
# A field (id, sub, value); a value: a number, bytes or a position's tuple as they are, a
# reference (None, block, entry), a structure [type, fields, items].
def plain(block: "Block") -> tuple:
    """``block`` as nested tuples and lists of numbers and bytes (``from_plain``)."""
    def value(v):
        t = type(v)
        if t is int or t is bytes or t is tuple:
            return v
        if t is Ref:
            return (None, v.block, v.entry)
        if t is Struct:
            return [v.type, fields(v.fields), [fields(item) for item in v.items]]
        raise LitError("a value of type %s in a decoded block" % t.__name__)

    def fields(fs):
        return [(f.id, f.sub, value(f.value)) for f in fs]
    records = [(r.type, fields(r.fields), [fields(item) for item in r.items], r.entry, r.offset, r.controls)
               for r in block.records]
    return (block.index, block.entry_count, block.shift, block.coord_bits, block.x0, block.y0, block.tokens, records)


def from_plain(data: tuple) -> "Block":
    """The block of ``plain(block)``: equal to it, and inside ``sharing()`` with the
    references and numbers shared as ``decode_block`` shares them."""
    one = _NUMBERS.setdefault
    shared = _SHARED
    refs, same = (shared[0], shared[1].setdefault) if shared is not None else (None, None)

    def field_of(f):
        fid, sub, v = f
        t = type(v)
        if t is int:
            if same is not None and not -5 <= v <= 256:
                v = same(v, v)
        elif t is tuple:
            if v[0] is None:
                b, e = v[1], v[2]
                if refs is None:
                    v = Ref(one(b, b), one(e, e))
                else:
                    to = refs.get(b)
                    if to is None:
                        to = refs[one(b, b)] = {}
                    v = to.get(e)
                    if v is None:
                        v = to[one(e, e)] = Ref(one(b, b), one(e, e))
            elif same is not None:
                v = tuple([same(x, x) for x in v])
        elif t is list:
            v = Struct(v[0], fields_of(v[1]), list(tuple(map(fields_of, v[2]))))
        return Field(fid, sub, v)

    def fields_of(fs):
        return list(tuple(map(field_of, fs)))       # a list from a tuple has no spare room
    index, entry_count, shift, coord_bits, x0, y0, tokens, records = data
    block = Block(index, entry_count, shift, coord_bits, x0, y0, tokens, [])
    for rtype, fs, items, entry, offset, controls in records:
        block.records.append(Record(rtype, fields_of(fs), list(tuple(map(fields_of, items))), entry=entry,
                                    offset=offset, controls=controls[:]))
    return block

def house_numbers(numbers: Struct, suffix_bits: int = 0) -> list[tuple[int, int, int]]:
    """House-number ranges of a structure of type 4098 as ``(first, last, step)``.

    From the firmware's reader (``0c44a3a4``). Packed form (field 515): the
    low two bits are the kind, then ``suffix_bits`` bits of a suffix index
    (0 in the data seen), then a number ``n``. Kind 0 is the single number
    ``n``. Otherwise the next item holds a count ``d`` and the range is
    ``n … n + d``: kind 1 doubles both ends (even numbers), kind 2 doubles
    and adds one (odd numbers), kind 3 is a plain range. The explicit form
    uses field 49 (first), 48 (last) and 50 (kind).
    """
    out: list[tuple[int, int, int]] = []
    items = iter(range(len(numbers.items)))
    for i in items:
        packed = numbers.get(515, item=i)
        if packed is None:
            first, last, kind = (numbers.get(f, item=i) for f in (49, 48, 50))
            if first is None:
                continue
            last = first if last is None else last
            kind = 0 if first == last else (kind or 3)
        else:
            kind, first = packed & 3, packed >> (2 + suffix_bits)
            last = first
            if kind:
                j = next(items, None)
                if j is None:
                    raise LitError("house-number range without its count")
                last = first + (numbers.get(515, item=j) or 0)
        if kind == 1:
            first, last = 2 * first, 2 * last
        elif kind == 2:
            first, last = 2 * first + 1, 2 * last + 1
        out.append((first, last, 1 if kind in (0, 3) else 2))
    return out


def answering_range(records: list, number: int) -> Optional[tuple[int, list]]:
    """What answers a house number when the unit looks through several records of a street
    name: (the first number of the range, the indices of the records it can be in), or None.

    ``records``: ``house_numbers`` of each record. The unit looks at the ranges of all of
    them (docs/LIT.md, "Which record answers a house number"): one that starts with the
    number wins, then the smallest first number, then the smallest last one. Of several
    that start with the number, and of equal ones, it can take any."""
    best, having = None, []
    for i, ranges in enumerate(records):
        for first, last, step in ranges:
            if first <= number <= last and not (number - first) % step:
                rank = (False, first, first) if first == number else (True, first, last)
                if best is None or rank < best:
                    best, having = rank, [i]
                elif rank == best and i not in having:
                    having.append(i)
    return None if best is None else (best[1], having)


def format_value(block: Block, value) -> str:
    if isinstance(value, Struct):
        parts = [format_field(block, f) for f in value.fields]
        parts += ["| " + " ".join(format_field(block, f) for f in item) for item in value.items]
        return f"{{type {value.type} " + " ".join(parts) + "}"
    if isinstance(value, bytes):
        text = block.text(value)
        return repr(text) if text.isprintable() else value.hex()
    if isinstance(value, tuple):
        return f"({value[0]},{value[1]})"
    return str(value)


def format_field(block: Block, f: Field) -> str:
    name = FIELD_NAMES.get(f.id, str(f.id))
    return f"{name}{'.' + str(f.sub) if f.sub else ''}={format_value(block, f.value)}"


def format_record(block: Block, record: Record, max_items: int = 20) -> list[str]:
    out = [f"e{record.entry} type {record.type}: " + " ".join(format_field(block, f) for f in record.fields)]
    names = block.names(record) if record.type == 48 else None
    for i, item in enumerate(record.items[:max_items]):
        text = " ".join(format_field(block, f) for f in item)
        out.append(f"   [{record.entry + 1 + i}] " + (f"{names[i]!r}  " if names else "") + text)
    if len(record.items) > max_items:
        out.append(f"   … {len(record.items)} items")
    return out


def _name_target(block, page, i):
    targets = page.all(F_TARGET, item=i)
    if not targets or not targets[-1]:
        raise LitError(f"missing name target at {block.index}:{page.entry + 1 + i}")
    return targets[-1]


def _page_names(lit, block, page, cache):
    if page.type == 48:
        return block.names(page)
    # A locality's street set borrows names from the commune. Its targets
    # are local to the set, so keep yielding the set page and item below.
    members = page.all(F_MEMBER)
    if len(members) != len(page.items):
        raise LitError("street set has a different number of names and targets")
    decoded = {}
    names = []
    for member in members:
        source = lit.resolve(member, cache)
        if source is None or source[1].type != 48 or source[2] is None:
            raise LitError(f"street set member {member} is not a name item")
        owner, record, item = source
        key = owner.index, record.entry
        if key not in decoded:
            decoded[key] = owner.names(record)
        names.append(decoded[key][item])
    return names


def iter_names(lit, ref: Ref, cache: Optional[dict] = None) -> Iterator[tuple]:
    """Names of a name list: yields ``(name, target, block, record, item)``.

    ``ref`` points at a name page (48), a street set (49), or a letter
    index (50). A letter index gives the first name (field 45)
    and the number of names (field 101). The pages can span blocks and
    contain intervening letter indexes, which do not count as names.
    """
    cache = {} if cache is None else cache
    hit = lit.resolve(ref, cache)
    if hit is None:
        return
    block, record, _ = hit
    if record.type in (48, 49):
        for i, name in enumerate(_page_names(lit, block, record, cache)):
            yield name, _name_target(block, record, i), block, record, i
    elif record.type == 50:
        left = record.get(101, default=0)
        first = lit.resolve(record.get(45), cache)
        if left and (first is None or first[1] is record):
            raise LitError(f"name index {ref} has no first page")
        if first is None:
            return
        block, page, start = first
        index = block.records.index(page)
        start = start or 0
        limit = None
        while left > 0:
            if index >= len(block.records) or block.records[index].type == 128:
                number = block.index + 1
                if limit is None:
                    # A Patched view can include blocks not yet in the header.
                    limit = len(lit.blocks())
                if number >= limit:
                    break
                block = cache.get(number)
                if block is None:
                    block = cache[number] = lit.decode_block(number)
                index, start = 0, 0
                continue
            page = block.records[index]
            if page.type == 50:
                index, start = index + 1, 0
                continue
            if page.type not in (48, 49):
                break
            names = _page_names(lit, block, page, cache)
            for i in range(start, len(names)):
                if left <= 0:
                    break
                yield names[i], _name_target(block, page, i), block, page, i
                left -= 1
            index, start = index + 1, 0


def iter_events(schema: Schema, data: bytes, index: int = 0) -> Iterator[tuple]:
    """Raw interpreter events with the data position, for inspection."""
    vm = Interpreter(schema, data, index)
    while True:
        ev = vm.step()
        yield (vm.p, vm.level) + ev
        if ev[0] == EV_END:
            return
