"""The records of a LIT block decoded by Python code written from the ``TTD`` schema.

``lit_records.Interpreter`` runs the schema one instruction at a time, which costs
a method call or more for every value. Here the schema is turned once into two
functions: one reads the block header and the token table (``build_header``), the
other the records (``build``): the dispatcher and every structure it can reach, with the sub-structures
written in where they are called, the position, the reference register and each
frame's counters in local variables. It builds the same objects that
``lit_records.decode_block`` builds from the interpreter's events.

The interpreter stays the definition. This module handles only what it can show to
be the same: a schema that does anything else raises :class:`Unsupported` when it
is compiled, and data that the function cannot read raises too (any exception).
In both cases the caller decodes the block with the interpreter, which gives the
result or the error.
"""
from __future__ import annotations

BEGIN, END = 0x10, 0x11
_LOOP, _ENDLOOP, _REPEAT, _GOTO, _CALL, _CALLBITS, _TRAP = 0xA0, 0xA1, 0xA2, 0xC0, 0xC1, 0xC2, 0xC3
_INTS = (0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x29,
         0x60, 0x61, 0x62, 0x63, 0x64, 0x80, 0x81)
_DISABLED, _CONDITIONAL, _NEGATE, _ACCUMULATE, _PEEK, _HEADER = 0x8000, 0x800, 0x400, 0x1000, 0x2000, 0x4000
_FIELD_TYPE = 82
_TOKEN_CODE, _TOKEN_TEXT = 91, 93      # the header's fields that make up the token table
_MOST_LINES = 60000         # a schema that calls itself through many sites would not end


class Unsupported(Exception):
    """The schema does something this compiler does not reproduce."""


class Fail(Exception):
    """The data cannot be read here; the interpreter says why."""


class _Compiler:
    def __init__(self, words: list, size: int, dispatcher: int = 0, coord_bits: int = 0):
        self.words, self.size, self.total = words, size, len(words)
        self.dispatcher, self.coord_bits = dispatcher, coord_bits
        self.in_header = False
        self.lines: list = []
        self.depth = 0

    def emit(self, text: str) -> None:
        self.lines.append("    " * self.depth + text)
        if len(self.lines) > _MOST_LINES:
            raise Unsupported("too much code")

    def instruction(self, ip: int) -> list:
        if not 0 < ip < self.total or ip % self.size:
            raise Unsupported("schema position out of range")
        return self.words[ip:ip + self.size]

    # -- the whole function
    def source(self) -> str:
        self.emit("def decode(data, p, block, r0, r1, entry_count, records, shared):")
        self.depth += 1
        self.emit("refs, same = (shared[0], shared[1].setdefault) if shared is not None else (None, None)")
        self.emit("size = len(data)")
        self.emit("entry = 0")
        self.emit("controls = []")
        self.emit("while True:")
        self.depth += 1
        self.emit("offset = p")
        self.emit("flags0 = loops0 = strlen0 = repeats0 = blob0 = arg0 = 0")
        self._dispatch()
        self.depth -= 1
        self.emit("return p")
        return "\n".join(self.lines) + "\n"

    def header_source(self) -> str:
        """``head(data) -> (fields, token codes, coordinate bits, position, dispatcher)``."""
        self.in_header = True
        begin = self.size
        w = self.instruction(begin)
        if w[0] != BEGIN or w[1] or w[2]:
            raise Unsupported("the header does not start with a plain BEGIN")
        self.emit("def head(data):")
        self.depth += 1
        self.emit("size = len(data)")
        self.emit("header = {}")
        self.emit("codes = {}")
        self.emit("p = code = coord_bits = 0")
        self.emit("flags0 = loops0 = strlen0 = repeats0 = blob0 = arg0 = 0")
        self.emit("rix0 = lix0 = -1")
        body, end = self._up_to_end(begin + self.size)
        self._body(body, 0, {}, in_repeat=False, in_loop=False)
        if not 0 < end[4] < self.total:
            raise Unsupported("a header without records after it")
        self.emit(f"return header, codes, coord_bits, p, {end[4]}")
        return "\n".join(self.lines) + "\n"

    def _up_to_end(self, ip: int) -> tuple:
        """([(instruction index, words)] of a structure's body from ``ip``, its END)."""
        body = []
        while True:
            w = self.instruction(ip)
            if w[0] & 0xFF == END:
                break
            if w[0] & 0xFF == BEGIN:
                raise Unsupported("BEGIN inside a structure")
            body.append((ip, w))
            ip += self.size
        if w[0] & (_DISABLED | _CONDITIONAL | _PEEK) or w[1] or w[2]:
            raise Unsupported("unusual END")
        return body, w

    def _dispatch(self) -> None:
        ip = self.dispatcher
        w = self.instruction(ip)
        if w[0] != BEGIN or w[1] or w[2]:
            raise Unsupported("the dispatcher does not start with a plain BEGIN")
        while True:
            ip += self.size
            w = self.instruction(ip)
            w0, op = w[0], w[0] & 0xFF
            if w0 & _DISABLED:
                continue
            if op == _GOTO:
                if w0 & _PEEK or w[2]:
                    raise Unsupported("GOTO with a field or peek")
                target = w[4]
                if self.instruction(target)[0] != BEGIN:
                    raise Unsupported("GOTO not to a structure")
                before = self.depth
                self._condition(w)
                self._structure(target, 0, goto=True)
                self.depth = before
                if not w0 & _CONDITIONAL:
                    return
            elif op in (_TRAP, END):
                if w0 & _CONDITIONAL:
                    raise Unsupported("conditional end of the dispatcher")
                self.emit("raise Fail")
                return
            elif op in _INTS and op not in (0x63, 0x64) and not w[2]:
                before = self.depth
                self._condition(w)
                self._plain(w, 0, {})
                self.depth = before
            else:
                raise Unsupported(f"opcode {op:#x} in the dispatcher")

    def _condition(self, w: list, level: int = 0) -> None:
        """Open an ``if`` for a conditional instruction."""
        if not w[0] & _CONDITIONAL:
            return
        mask, value = (w[6] << 16) | w[7], (w[8] << 16) | w[9]
        sign = "!=" if w[0] & _NEGATE else "=="
        self.emit(f"if flags{level} & {mask:#x} {sign} {value:#x}:")
        self.depth += 1

    # -- a structure: from its BEGIN to its END
    def _structure(self, begin: int, level: int, goto: bool = False, call: tuple = (0, 0)) -> None:
        w = self.instruction(begin)
        kind = w[2]
        if w[0] != BEGIN or w[1] or not kind:
            raise Unsupported("a structure without a type")
        L = level
        if L == 0:
            self.emit(f"rec = Record({kind}, entry=entry, offset=offset)")
            self.emit("records.append(rec)")
            self.emit("obj0 = rec")
        else:
            self.emit(f"obj{L} = Struct({kind})")
            self.emit(f"to{L - 1}.append(Field({call[0]}, {call[1]}, obj{L}))")
        self.emit(f"to{L} = obj{L}.fields")
        ip = begin + self.size
        if goto:        # the dispatcher has read the header already
            while self.instruction(ip)[0] & _HEADER:
                ip += self.size
        body, end = self._up_to_end(ip)
        last = {w[2]: f"last{L}_{w[2]}" for _, w in body
                if w[0] & 0xFF in _INTS and w[2] and w[0] & _ACCUMULATE and not w[0] & _DISABLED}
        for name in last.values():
            self.emit(f"{name} = 0")
        self.emit(f"rix{L} = lix{L} = -1")
        if not L:       # BEGIN forgets a repeat count the dispatcher may have set
            self.emit("repeats0 = 0")
        self._body(body, L, last, in_repeat=False, in_loop=False)
        if L:
            if end[4]:
                raise Unsupported("a sub-structure that jumps")
            self.emit("if shared is not None:")
            self.emit(f"    _exact(obj{L})")
        else:
            if end[4] and end[4] != self.dispatcher:
                raise Unsupported("a record that jumps elsewhere")
            if end[4]:
                self.emit("entry += 1 + len(rec.items)")
            self.emit("rec.controls = controls[:]")
            self.emit("controls.clear()")
            self.emit("if shared is not None:")
            self.emit("    _exact(rec)")
            self.emit("continue" if end[4] else "break")

    def _body(self, body: list, L: int, last: dict, in_repeat: bool, in_loop: bool) -> None:
        i = 0
        while i < len(body):
            ip, w = body[i]
            i += 1
            w0, op = w[0], w[0] & 0xFF
            if w0 & _DISABLED:
                # LOOP and REPEAT with nothing to do look for their end among all instructions
                if op == _ENDLOOP:
                    raise Unsupported("disabled ENDLOOP")
                continue
            if op in (_LOOP, _ENDLOOP, _REPEAT) and w0 & (_CONDITIONAL | _PEEK):
                raise Unsupported("conditional loop")
            if op == _LOOP:
                j = next((j for j in range(i, len(body)) if body[j][1][0] & 0xFF == _ENDLOOP), None)
                if j is None or in_loop or w[1] or body[j][1][0] & _DISABLED:
                    raise Unsupported("LOOP")
                inner = body[i:j]
                if any(x[1] in (1, 8) or x[0] & 0xFF in (_LOOP, _REPEAT) for _, x in inner):
                    raise Unsupported("a loop that changes its count or holds another")
                self.emit(f"for lix{L} in range(loops{L}):")
                self.depth += 1
                self.emit("pass")
                self._body(inner, L, last, in_repeat, True)
                self.depth -= 1
                self.emit(f"lix{L} = -1")
                i = j + 1
            elif op == _ENDLOOP:
                raise Unsupported("ENDLOOP without LOOP")
            elif op == _REPEAT:
                if in_repeat or in_loop or w[1] or self.in_header:
                    raise Unsupported("REPEAT")
                inner = body[i:]
                if any(x[1] == 8 or x[0] & 0xFF == _REPEAT for _, x in inner):
                    raise Unsupported("a repeat that changes its count or holds another")
                self.emit(f"for rix{L} in range(repeats{L}):")
                self.depth += 1
                self.emit(f"to{L} = []")
                self.emit(f"obj{L}.items.append(to{L})")
                self._body(inner, L, last, True, False)
                self.depth -= 1
                return
            else:
                before = self.depth
                self._condition(w, L)
                if op in (_CALL, _CALLBITS):
                    self._call(w, L)
                elif op in _INTS:
                    self._plain(w, L, last)
                else:
                    self._other(w, L)
                self.depth = before

    def _call(self, w: list, L: int) -> None:
        target = w[4]
        if self.in_header or w[0] & _PEEK or w[1] or not 0 < target < self.total or self.words[target] != BEGIN or L > 2:
            raise Unsupported("CALL")
        if w[0] & 0xFF == _CALLBITS:
            arg = f"(flags{L} >> {w[5] >> 8}) & {(1 << (w[5] & 0xFF)) - 1:#x}"
        else:
            arg = str(w[5])
        n = L + 1
        self.emit(f"arg{n} = {arg}")
        self.emit(f"flags{n} = loops{n} = strlen{n} = repeats{n} = blob{n} = 0")
        self._structure(target, n, call=(w[2], w[3]))

    # -- integers
    def _read(self, n: int) -> None:
        """``v`` = the next ``n`` bytes, unsigned (IndexError at the end of the data)."""
        if n == 1:
            self.emit("v = data[p]")
        else:
            parts = [f"data[p + {i}] << {8 * (n - 1 - i)}" if i < n - 1 else f"data[p + {i}]" for i in range(n)]
            parts[0] = f"data[p] << {8 * (n - 1)}"
            self.emit("v = " + " | ".join(parts))
        self.emit(f"p += {n}")

    def _signed(self, n: int) -> None:
        self.emit(f"if v & {1 << (8 * n - 1):#x}:")
        self.emit(f"    v -= {1 << (8 * n):#x}")

    def _plain(self, w: list, L: int, last: dict) -> None:
        w0, op, dest, fid, sub = w[0], w[0] & 0xFF, w[1], w[2], w[3]
        if fid == _FIELD_TYPE:
            raise Unsupported("a field that starts a structure")
        if w0 & _PEEK:
            self.emit("start = p")
        # low, high: what the value can be (None: not known)
        mask, low, high, read = 0xFFFFFFFF, None, None, True
        if op == 0x20:
            self.emit("v = data[p]")
            self.emit("p += 1")
            self.emit("if 0x82 <= v <= 0x84:")
            self.depth += 1
            self.emit("if v == 0x84:")
            self.depth += 1
            self._read(2)
            self._signed(2)
            self.depth -= 1
            self.emit("elif v == 0x83:")
            self.depth += 1
            self._read(3)
            self._signed(3)
            self.depth -= 1
            self.emit("else:")
            self.depth += 1
            self._read(4)
            self._signed(4)
            self.depth -= 2
            self.emit("elif v & 0x80:")
            self.emit("    v -= 0x100")
        elif 0x21 <= op <= 0x24:
            n = op - 0x20
            self._read(n)
            self._signed(n)
            mask, low, high = (1 << (8 * n)) - 1, -(1 << (8 * n - 1)), (1 << (8 * n - 1)) - 1
        elif op == 0x25:
            self.emit("v = data[p]")
            self.emit("p += 1")
            self.emit("if 0xFC <= v <= 0xFE:")
            self.depth += 1
            self.emit("if v == 0xFC:")
            self.depth += 1
            self._read(2)
            self.depth -= 1
            self.emit("elif v == 0xFD:")
            self.depth += 1
            self._read(3)
            self.depth -= 1
            self.emit("else:")
            self.depth += 1
            self._read(4)
            self.depth -= 2
            low, high = 0, 0xFFFFFFFF
        elif 0x26 <= op <= 0x29:
            n = op - 0x25
            self._read(n)
            mask, low, high = (1 << (8 * n)) - 1, 0, (1 << (8 * n)) - 1
        else:
            read = False
            if op in (0x60, 0x61, 0x62):
                mask = {0x60: 0xFF, 0x61: 0xFFFF, 0x62: 0xFFFFFFFF}[op]
                self.emit(f"v = arg{L}" if op == 0x62 else f"v = arg{L} & {mask:#x}")
                low, high = 0, mask if op != 0x62 else None
            elif op in (0x63, 0x64):
                mask = 0xFFFF
                self.emit(f"v = {'rix' if op == 0x63 else 'lix'}{L}")
            elif op == 0x80:
                value = (w[4] << 16) | w[5]
                self.emit(f"v = {value}")
                low = high = value
            else:
                mask = (1 << w[5]) - 1 if w[5] <= 31 else 0xFFFFFFFF
                self.emit(f"v = (flags{L} >> {w[4]}) & {mask:#x}")
                low, high = 0, mask
        if read and not fid and not self.in_header:
            self.emit("controls.append(v)")
        if dest:
            self._store(dest, w0 & _ACCUMULATE, L, mask, low, high)
        if w0 & _PEEK:
            self.emit("p = start")
        if fid and self.in_header:
            if fid == _TOKEN_CODE:
                self.emit("code += v" if w0 & _ACCUMULATE else "code = v")
            else:
                self.emit(f"header[{fid}] = v")
        elif fid:
            if fid in last:
                if w0 & _ACCUMULATE:
                    self.emit(f"v += {last[fid]}")
                self.emit(f"{last[fid]} = v")
            if (w0 & _ACCUMULATE and fid in last) or low is None or high is None or low < -5 or high > 256:
                self.emit("if same is not None and not -5 <= v <= 256:")
                self.emit("    v = same(v, v)")
            self.emit(f"to{L}.append(Field({fid}, {sub}, v))")

    def _store(self, dest: int, add: int, L: int, mask: int, low, high) -> None:
        fits = low is not None and high is not None and low >= 0
        if dest in (1, 2, 8, 9):
            name = {1: "loops", 2: "strlen", 8: "repeats", 9: "blob"}[dest] + str(L)
            v = "v" if fits and high <= 0xFFFF else "(v & 0xFFFF)"
            self.emit(f"{name} = ({name} + {v}) & 0xFFFF" if add else f"{name} = {v}")
        elif 4 <= dest <= 7:
            shift = (dest - 4) * 8
            m = (mask << shift) & 0xFFFFFFFF
            keep = 0xFFFFFFFF & ~m
            v = "v" if fits and high <= 0xFFFFFFFF else "(v & 0xFFFFFFFF)"
            if add:
                self.emit(f"flags{L} = flags{L} & {keep:#x} | (flags{L} + ({v} << {shift})) & {m:#x}")
            elif fits and high <= mask and mask << shift <= 0xFFFFFFFF:
                self.emit(f"flags{L} = flags{L} & {keep:#x} | v << {shift}")
            else:
                self.emit(f"flags{L} = flags{L} & {keep:#x} | ({v} << {shift}) & {m:#x}")
        elif dest == 3 and self.in_header:
            v = "v" if fits and high <= 0xFFFF else "(v & 0xFFFF)"
            self.emit(f"coord_bits = (coord_bits + {v}) & 0xFFFF" if add else f"coord_bits = {v}")
        else:       # 3 (the coordinate width) is fixed for the records; there are no others
            raise Unsupported(f"schema destination {dest}")

    # -- positions, references, byte strings, next_id
    def _other(self, w: list, L: int) -> None:
        w0, op, fid, sub = w[0], w[0] & 0xFF, w[2], w[3]
        if w0 & _PEEK or w[1] or fid == _FIELD_TYPE:
            raise Unsupported(f"opcode {op:#x} with a destination or peek")
        if self.in_header and op not in (0x42, 0x43, 0x44):
            raise Unsupported(f"opcode {op:#x} in the header")
        if op == 0x40:
            self._coord()
            if fid:
                self.emit("if same is not None:")
                self.emit("    v = (same(x, x), same(y, y))")
                self.emit("else:")
                self.emit("    v = (x, y)")
        elif op == 0x41:
            self._ref()
            if fid:
                self._object("r0", "r1")
        elif op in (0x42, 0x43, 0x44):
            self.emit(f"e = p + {'strlen' if op == 0x42 else 'blob'}{L}")
            self.emit("if e > size:")
            self.emit("    raise Fail")
            self.emit("v = data[p:e]")
            self.emit("p = e")
        elif op == 0x65:
            self.emit("blk = block")
            self.emit(f"ent = entry + 1 + repeats{L}")
            self.emit("if entry_count is not None and ent >= entry_count:")
            self.emit("    blk, ent = blk + 1, 0")
            if fid:
                self._object("blk", "ent")
        elif op == _TRAP:
            self.emit("raise Fail")
            return
        else:       # GOTO inside a structure, unknown opcodes
            raise Unsupported(f"opcode {op:#x}")
        if self.in_header:
            if fid == _TOKEN_TEXT and op != 0x42:
                self.emit("codes[code] = v")
        elif fid:
            self.emit(f"to{L}.append(Field({fid}, {sub}, v))")

    def _coord(self) -> None:
        bits = self.coord_bits
        if bits == 8:
            self.emit("x = data[p]")
            self.emit("y = data[p + 1]")
            self.emit("p += 2")
        elif bits == 12:
            self.emit("v = data[p + 2]")
            self.emit("x = data[p] + ((v & 15) << 8)")
            self.emit("y = data[p + 1] + ((v & 0xF0) << 4)")
            self.emit("p += 3")
        elif bits == 16:
            self.emit("x = data[p] << 8 | data[p + 1]")
            self.emit("y = data[p + 2] << 8 | data[p + 3]")
            self.emit("p += 4")
        elif bits == 24:
            self.emit("x = data[p] << 16 | data[p + 1] << 8 | data[p + 2]")
            self.emit("y = data[p + 3] << 16 | data[p + 4] << 8 | data[p + 5]")
            self.emit("p += 6")
        else:
            self.emit("x = y = 0")

    def _ref(self) -> None:
        """``_ByteReader.ref`` with the register in ``r0``, ``r1``."""
        for line in (
                "v = data[p]",
                "p += 1",
                "if v < 0x80:",
                "    r1 = (r1 + v) & 0xFFFF",
                "elif v == 0xFF:",
                "    r0 = r1 = -1",
                "else:",
                "    g = v & 0x60",
                "    if g == 0x00:",
                "        r0 += v & 15",
                "    elif g == 0x20:",
                "        r0 -= v & 15",
                "    elif g == 0x40:",
                "        g = (v & 15) << 8 | data[p]",
                "        p += 1",
                "        r0 += g - 0x1000 if g & 0x800 else g",
                "    else:",
                "        g = v & 15",
                "        if g == 13:",
                "            g = data[p]",
                "            p += 1",
                "            r0 = block + (g - 0x100 if g & 0x80 else g)",
                "        elif g == 12:",
                "            r0 = block",
                "        elif g == 14:",
                "            p += 3",
                "        else:",
                "            r0 = g << 16 | data[p] << 8 | data[p + 1]",
                "            p += 2",
                "    if v & 0x10:",
                "        r1 = data[p] << 8 | data[p + 1]",
                "        p += 2",
                "    else:",
                "        g = data[p]",
                "        p += 1",
                "        r1 = (r1 + g - 0x100 if g & 0x80 else r1 + g) & 0xFFFF"):
            self.emit(line)

    def _object(self, block: str, entry: str) -> None:
        """``v`` = the reference, shared as ``decode_block`` shares them. ``Ref`` is frozen,
        and its own ``__init__`` takes twice as long as setting the two slots."""
        for line in (
                "if refs is None:",
                "    v = new(Ref)",
                f"    set_block(v, one({block}, {block}))",
                f"    set_entry(v, one({entry}, {entry}))",
                "else:",
                f"    g = refs.get({block})",
                "    if g is None:",
                f"        g = refs[one({block}, {block})] = {{}}",
                f"    v = g.get({entry})",
                "    if v is None:",
                f"        v = g[one({entry}, {entry})] = new(Ref)",
                f"        set_block(v, one({block}, {block}))",
                f"        set_entry(v, one({entry}, {entry}))"):
            self.emit(line)


def source(words: list, size: int, dispatcher: int, coord_bits: int) -> str:
    """The Python source of ``decode`` for this schema (``dispatcher``: word index of the
    record loop's BEGIN)."""
    return _Compiler(words, size, dispatcher, coord_bits).source()


def build_header(words: list, size: int):
    """``head(data) -> (fields, token codes, coordinate bits, position, dispatcher)``, or
    None for a schema that is not supported."""
    try:
        code = compile(_Compiler(words, size).header_source(), "<TTD header decoder>", "exec")
    except (Unsupported, SyntaxError, IndexError, RecursionError):
        return None
    scope = {"Fail": Fail}
    exec(code, scope)
    return scope["head"]


def build(words: list, size: int, dispatcher: int, coord_bits: int, names: dict):
    """``decode(data, p, block, r0, r1, entry_count, records, shared) -> end position``,
    with ``names`` (Record, Struct, Field, Ref, one, _exact) as its globals; None for a
    schema that is not supported."""
    try:
        code = compile(source(words, size, dispatcher, coord_bits), f"<TTD decoder {coord_bits} bit>", "exec")
    except (Unsupported, SyntaxError, IndexError, RecursionError):
        return None
    scope = dict(names, Fail=Fail)
    exec(code, scope)
    return scope["decode"]
