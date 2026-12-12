"""LIT block writer (ROADMAP M3): the schema interpreter run in reverse.

``encode_block`` turns a :class:`ntg1.lit_records.Block` back into bytes. It
runs the same interpreter as the decoder (``lit_records.Interpreter``) with a
byte *writer* in place of the reader: the schema decides the order of the
values and the encoding of each one, the record supplies the values. Values
with a field id come from the record's fields (accumulated fields are
written as differences again); values without one (flags, counts, lengths)
come from ``Record.controls``. Fields that the schema computes instead of
reading (constants, flag bits, ``next_id``) are checked against the record,
so a record whose controls don't match its fields is refused.

Choices the schema leaves open (how long a variable-length number is, which
form a reference takes) follow the original encoder; see docs/LIT.md.
"""
from __future__ import annotations

import struct
from collections import deque
from typing import Optional

from .lit import LitError, TokenTable
from .lit_records import (BEGIN, END, EV_CALL, EV_END, EV_INT, EV_JUMP, EV_REPEAT, EV_RETURN, FIELD_TYPE,
                          Block, Interpreter, Ref, Schema, Struct)


def encode_tokens(tokens: TokenTable) -> bytes:
    """The token table: count, then per token head byte, [absolute code], [length], body."""
    out = bytearray([len(tokens.codes)])
    prev = 0
    for code in sorted(tokens.codes):
        body = tokens.codes[code]
        if not 0 < code <= 0xFF or len(body) > 0xFF:
            raise LitError(f"token {code:#x} can't be encoded")
        step = code - prev
        head = (step << 4) if 1 <= step <= 15 else 0
        head |= len(body) if 1 <= len(body) <= 15 else 0
        out.append(head)
        if not 1 <= step <= 15:
            out.append(code)
        if not 1 <= len(body) <= 15:
            out.append(len(body))
        out += body
        prev = code
    if len(tokens.codes) > 0xFF:
        raise LitError("more than 255 tokens")
    return bytes(out)


def encode_header(block: Block) -> bytes:
    return struct.pack(">HBBii", block.entry_count, block.shift, block.coord_bits,
                       block.x0, block.y0) + encode_tokens(block.tokens)


class _Ctx:
    __slots__ = ("struct", "fields", "index", "item", "last")

    def __init__(self, s: Struct):
        self.struct, self.fields, self.index, self.item, self.last = s, s.fields, 0, -1, {}

    def check_done(self, what: str) -> None:
        if self.index != len(self.fields):
            raise LitError(f"{what}: {len(self.fields) - self.index} field(s) of type {self.struct.type} not written")


class _ByteWriter:
    """Byte sink for the interpreter; values come from the record being written."""

    def __init__(self, controls):
        self.out = bytearray()
        self.controls = deque(controls)
        self.stack: list[_Ctx] = []

    # -- positions (peeked values are written and then taken back)
    def mark(self) -> int:
        return len(self.out)

    def reset(self, pos: int) -> None:
        del self.out[pos:]

    # -- record structure, driven by the encoder loop
    def start(self, s: Struct) -> None:
        self.stack = [_Ctx(s)]

    def push(self, s: Struct) -> None:
        self.stack.append(_Ctx(s))

    def pop(self) -> None:
        ctx = self.stack.pop()
        self._check_items(ctx)

    def next_item(self) -> None:
        ctx = self.stack[-1]
        ctx.check_done("item")
        ctx.item += 1
        if ctx.item >= len(ctx.struct.items):
            raise LitError(f"type {ctx.struct.type}: schema reads more items than the record has")
        ctx.fields, ctx.index = ctx.struct.items[ctx.item], 0

    def finish(self) -> None:
        self._check_items(self.stack[0])

    @staticmethod
    def _check_items(ctx: _Ctx) -> None:
        ctx.check_done("record")
        if ctx.item != len(ctx.struct.items) - 1:
            raise LitError(f"type {ctx.struct.type}: {len(ctx.struct.items)} items, "
                           f"schema wrote {ctx.item + 1}")

    def field(self, w):
        ctx = self.stack[-1]
        if ctx.index >= len(ctx.fields):
            raise LitError(f"type {ctx.struct.type}: field {w[2]}.{w[3]} missing")
        f = ctx.fields[ctx.index]
        if (f.id, f.sub) != (w[2], w[3]):
            raise LitError(f"type {ctx.struct.type}: expected field {w[2]}.{w[3]}, record has {f.id}.{f.sub}")
        ctx.index += 1
        return f.value

    def struct_field(self, fid: int, sub: int) -> Struct:
        v = self.field([0, 0, fid, sub])
        if not isinstance(v, Struct):
            raise LitError(f"field {fid}.{sub} should hold a structure")
        return v

    # -- values
    def _int(self, w) -> int:
        if w[2] == 0:
            if not self.controls:
                raise LitError("out of control values")
            return self.controls.popleft()
        v = self.field(w)
        if not isinstance(v, int):
            raise LitError(f"field {w[2]}.{w[3]} should be an integer, not {v!r}")
        last = self.stack[-1].last
        raw = v - last.get(w[2], 0) if w[0] & 0x1000 else v
        last[w[2]] = v
        return raw

    def _emit(self, v: int, n: int, signed: bool) -> None:
        lo, hi = (-(1 << (8 * n - 1)), (1 << (8 * n - 1)) - 1) if signed else (0, (1 << (8 * n)) - 1)
        if not lo <= v <= hi:
            raise LitError(f"value {v} doesn't fit {n} byte(s)")
        self.out += (v & ((1 << (8 * n)) - 1)).to_bytes(n, "big")

    def uint(self, n: int, w) -> int:
        v = self._int(w)
        self._emit(v, n, False)
        return v

    def sint(self, n: int, w) -> int:
        v = self._int(w)
        self._emit(v, n, True)
        return v

    def uvar(self, w) -> int:
        v = self._int(w)
        if 0 <= v < 0xFC:
            self.out.append(v)
        else:
            n = 2 if 0 <= v <= 0xFFFF else 3 if 0 <= v <= 0xFFFFFF else 4
            self.out.append(0xFA + n)
            self._emit(v & 0xFFFFFFFF if n == 4 else v, n, False)
        return v

    def svar(self, w) -> int:
        v = self._int(w)
        if -128 <= v <= 127 and v not in (-124, -125, -126):
            self.out.append(v & 0xFF)
        else:
            n = 2 if -0x8000 <= v <= 0x7FFF else 3 if -0x800000 <= v <= 0x7FFFFF else 4
            self.out.append({2: 0x84, 3: 0x83, 4: 0x82}[n])
            self._emit(v, n, True)
        return v

    def coord(self, bits: int, w) -> tuple:
        x, y = self.field(w)
        if bits == 8:
            self._emit(x, 1, False), self._emit(y, 1, False)
        elif bits == 12:
            if not (0 <= x < 4096 and 0 <= y < 4096):
                raise LitError(f"coordinate ({x}, {y}) doesn't fit 12 bits")
            self.out += bytes((x & 0xFF, y & 0xFF, (x >> 8) | ((y >> 8) << 4)))
        elif bits == 16:
            self._emit(x, 2, False), self._emit(y, 2, False)
        elif bits == 24:
            self._emit(x, 3, False), self._emit(y, 3, False)
        return x, y

    def take(self, n: int, w) -> bytes:
        v = bytes(self.field(w)) if w[2] else bytes(self._control_bytes(n))
        if len(v) != n:
            raise LitError(f"field {w[2]}.{w[3]}: {len(v)} bytes, length says {n}")
        self.out += v
        return v

    def _control_bytes(self, n: int) -> bytes:
        raise LitError("byte strings without a field id are not supported")

    def ref(self, reg: list, own: int, w) -> tuple:
        target = self.field(w)
        if not isinstance(target, Ref):
            raise LitError(f"field {w[2]}.{w[3]} should be a reference")
        self.out += encode_ref(reg, own, target.block, target.entry)
        return reg[0], reg[1]

    def derived(self, w, value) -> None:
        v = self.field(w)
        if isinstance(value, tuple):
            ok = isinstance(v, Ref) and (v.block, v.entry) == value
        else:
            last = self.stack[-1].last
            if w[0] & 0x1000:
                value += last.get(w[2], 0)
            last[w[2]] = value
            ok = v == value
        if not ok:
            raise LitError(f"field {w[2]}.{w[3]} is {v!r} but the controls give {value!r}")


def encode_ref(reg: list, own: int, block: int, entry: int) -> bytes:
    """Bytes for a reference to (block, entry), relative to the running register ``reg`` (updated).

    Form choices of the original encoder (measured on V19): same block and
    entry + 0…127 → one byte; same block otherwise → "block − 0"; another
    block → previous ± 15, previous ± 2047, the block being written, that
    block ± 127, absolute, in this order (the most negative values −2048 and
    −128 are never used). The entry follows as a signed byte
    difference when it is within ±126, else as an absolute u16. After a null reference
    the register counts as far away (the original works on unsigned values).
    """
    if block < 0:
        reg[0] = reg[1] = -1
        return b"\xff"
    pb, pe = reg
    reg[0], reg[1] = block, entry
    known = pb >= 0
    de = entry - pe
    if known and block == pb and 0 <= de <= 0x7F:
        return bytes((de,))
    long_entry = not (known and -126 <= de <= 126)
    flag = 0x10 if long_entry else 0
    d = block - pb
    if known and 0 <= d <= 15 and block != pb:
        out = bytes((0x80 | flag | d,))
    elif known and 0 <= -d <= 15:
        out = bytes((0xA0 | flag | -d,))
    elif known and -2047 <= d <= 2047:          # never the most negative value
        out = bytes((0xC0 | flag | ((d >> 8) & 15), d & 0xFF))
    elif block == own:
        out = bytes((0xEC | flag,))
    elif -127 <= block - own <= 127:
        out = bytes((0xED | flag, (block - own) & 0xFF))
    else:
        if block >> 16 in (12, 13, 14) or block >> 16 > 15:
            raise LitError(f"block {block} can't be referenced absolutely")
        out = bytes((0xE0 | flag | (block >> 16),)) + (block & 0xFFFF).to_bytes(2, "big")
    return out + (entry.to_bytes(2, "big") if long_entry else bytes((de & 0xFF,)))


def _dispatcher(schema: Schema) -> int:
    """Instruction index where records start: the target of the block header's END."""
    for i in range(1, schema.count):
        w = schema.instruction(i)
        if w[0] & 0xFF == END and w[4]:
            return w[4] // schema.size
    raise LitError("schema has no block header")


def encode_records(schema: Schema, block: Block, sizes: Optional[list] = None) -> bytes:
    """``sizes``: a list that gets the bytes of each record, in order."""
    w = _ByteWriter(c for r in block.records for c in r.controls)
    vm = Interpreter(schema, block=block.index, start=_dispatcher(schema), io=w)
    vm.coord_bits = block.coord_bits
    vm.entry_count = block.entry_count
    vm.ref = [-1, -1]          # the original writes the block's first reference in absolute form
    records = iter(block.records)
    current: Optional[Struct] = None
    pending: Optional[Struct] = None
    entry = done = 0
    while True:
        vm.own[1] = entry
        ev, fid, sub, value, add = vm.step()
        if ev == EV_INT and fid == FIELD_TYPE:
            if pending is not None:
                if pending.type != value:
                    raise LitError(f"sub-structure is type {pending.type}, schema calls type {value}")
                w.push(pending)
                pending = None
            else:
                current = next(records, None)
                if current is None:
                    raise LitError("schema wants another record")
                if current.type != value:
                    raise LitError(f"record {entry} is type {current.type}, its type byte selects {value}")
                w.start(current)
        elif ev == EV_REPEAT:
            w.next_item()
        elif ev == EV_CALL:
            pending = w.struct_field(fid, sub)
        elif ev == EV_RETURN:
            w.pop()
        elif ev in (EV_JUMP, EV_END):
            w.finish()
            if sizes is not None:
                sizes.append(len(w.out) - done)
                done = len(w.out)
            entry += 1 + len(current.items)
            if ev == EV_END:
                break
    if next(records, None) is not None:
        raise LitError("records left after the end marker")
    if w.controls:
        raise LitError(f"{len(w.controls)} control value(s) left over")
    if entry - 1 != block.entry_count:
        raise LitError(f"block has {entry - 1} entries, header says {block.entry_count}")
    return bytes(w.out)


def encode_block(schema: Schema, block: Block, sizes: Optional[list] = None) -> bytes:
    """The whole block: header, token table and records (``sizes``: see ``encode_records``)."""
    return encode_header(block) + encode_records(schema, block, sizes)


def build_lit(lit, blocks, chunk: int = 1 << 20):
    """A whole LIT file from ``lit``'s header and new block bytes; yields chunks.

    The header and sections up to the first block directory are copied from
    ``lit`` with the block count patched (offset 0x48); the directory (one
    entry per block, offset and size with the original widths) and the
    blocks follow. ``blocks`` is a list of block byte strings.
    """
    h = lit.header
    if h.entry_skip or h.offset_width != 4 or h.size_width != 2:
        raise LitError("only the V16/V19 directory layout is supported")
    prefix = bytearray(lit.read(0, h.block_directory_offset))
    prefix[0x48:0x4C] = len(blocks).to_bytes(4, "big")
    yield bytes(prefix)
    offset = h.block_directory_offset + len(blocks) * h.entry_size
    directory = bytearray()
    for b in blocks:
        if len(b) >= 0x10000:
            raise LitError(f"block of {len(b)} bytes is too large (limit 65,535)")
        directory += offset.to_bytes(4, "big") + len(b).to_bytes(2, "big")
        offset += len(b)
    yield bytes(directory)
    buf = bytearray()
    for b in blocks:
        buf += b
        if len(buf) >= chunk:
            yield bytes(buf)
            buf.clear()
    if buf:
        yield bytes(buf)


# -- editing helpers -------------------------------------------------------

NAME_PAGE = 48
_NAME_PREFIX, _NAME_TEXT = 53, 59


def encode_text(tokens: TokenTable, text: str, strict: bool = False) -> bytes:
    """Latin-1 text for a block: existing tokens are used greedily (longest
    first), the rest stays literal. Characters outside Latin-1 are folded to
    plain letters; a letter whose byte is a token code of the block is written
    without its accent (``strict``: that is an error instead). A character
    with no usable form is left out."""
    import unicodedata
    text = text.replace("\u2019", "'").replace("\u2018", "'").replace("\u2013", "-").replace("\u2014", "-")
    chars = []
    for ch in text:
        try:
            ch.encode("latin-1")
            chars.append(ch)
        except UnicodeEncodeError:
            chars.append(unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode())
    raw = "".join(chars).encode("latin-1")
    expansions = sorted(((tokens.expand(bytes((c,))), c) for c in tokens.codes), key=lambda e: -len(e[0]))
    out = bytearray()
    i = 0
    while i < len(raw):
        for exp, code in expansions:
            if len(exp) > 1 and raw.startswith(exp, i):
                out.append(code)
                i += len(exp)
                break
        else:
            c = raw[i]
            if c in tokens.codes:
                if strict:
                    raise LitError(f"character {chr(c)!r} is a token code in this block")
                plain = unicodedata.normalize("NFKD", chr(c)).encode("ascii", "ignore")
                if not plain or plain[0] in tokens.codes:
                    i += 1
                    continue
                c = plain[0]
            out.append(c)
            i += 1
    return bytes(out)


def set_page_names(record, raw_names: list[bytes]) -> None:
    """Rewrite the names of a name page (type 48), keeping each item's other fields.

    Names are front-coded on the raw bytes with up to 7 shared bytes (the
    original's rule, true for all names checked); the controls (type byte,
    head flags, item bytes, lengths) are recomputed. Pages whose items carry
    sub-structures (type byte bits 1 and 2) are not supported yet.
    """
    if record.type != NAME_PAGE:
        raise LitError("not a name page")
    type_byte = record.controls[0]
    if type_byte & 0x06:
        raise LitError("name pages with annotations are not supported yet")
    if len(raw_names) != len(record.items):
        raise LitError("set_page_names keeps the number of names")
    count = len(raw_names)
    head = (min(count, 0x7F)) | (0x80 if record.get(102) is not None else 0)
    controls = [type_byte, head]
    if (head & 0x3F) == 0x3F:
        controls.append(count)
    prev = b""
    for item, raw in zip(record.items, raw_names):
        shared = 0
        while shared < min(len(prev), len(raw), 7) and prev[shared] == raw[shared]:
            shared += 1
        rest = raw[shared:]
        controls.append((shared << 5) | min(len(rest), 31))
        if len(rest) >= 31:
            controls.append(len(rest))
        for f in item:
            if f.id == _NAME_PREFIX:
                f.value = shared
            elif f.id == _NAME_TEXT:
                f.value = rest
        prev = raw
    record.controls = controls


def rename(block, old: str, new: str) -> int:
    """Rename ``old`` to ``new`` in every name page of the block; returns the number of names changed.

    The new name has to sort at the same position (names are kept in order
    for spelling search)."""
    changed = 0
    for record in block.records:
        if record.type != NAME_PAGE:
            continue
        names = block.names(record)
        if old not in names:
            continue
        raws, prev = [], b""
        for i in range(len(record.items)):
            raw = prev[:record.get(_NAME_PREFIX, item=i)] + bytes(record.get(_NAME_TEXT, item=i))
            raws.append(raw)
            prev = raw
        for i, name in enumerate(names):
            if name == old:
                if (i > 0 and names[i - 1] > new) or (i + 1 < len(names) and new > names[i + 1]):
                    raise LitError(f"{new!r} would not sort where {old!r} is")
                raws[i] = encode_text(block.tokens, new)
                changed += 1
        set_page_names(record, raws)
    return changed


def replace_blocks(lit, new_blocks: dict) -> bytes:
    """The whole LIT file with some blocks replaced (block index -> new bytes).

    Blocks keep their numbers, so references stay valid; the directory is
    recomputed because later blocks move. Indexes from the file's block count on
    are new blocks appended in order (``lit_move``); they must follow without a gap."""
    data = lit.read(0, lit.size)
    blocks = [new_blocks[i] if i in new_blocks else memoryview(data)[o:o + s]
              for i, (o, s) in enumerate(lit.blocks())]
    added = sorted(i for i in new_blocks if i >= len(blocks))
    if added and added != list(range(len(blocks), len(blocks) + len(added))):
        raise LitError("new blocks %s do not follow block %d" % (added, len(blocks) - 1))
    blocks += [new_blocks[i] for i in added]
    return b"".join(build_lit(_Prefix(lit, data), blocks))


class _Prefix:
    """Gives build_lit the header of an already loaded file."""

    def __init__(self, lit, data: bytes):
        self.header, self._data = lit.header, data

    def read(self, off: int, n: int) -> bytes:
        return bytes(self._data[off:off + n])
