"""Build LIT records from content (ROADMAP M3/M5): control bytes computed from fields.

``lit_writer`` encodes a record from its fields and its *controls* (type
byte, flag bytes, counts, lengths). For records read from a disc the
decoder keeps the controls; for new records ``controls_for`` computes them
from the fields, following the schema (``python3 -m ntg1 lit ISO schema``):
a flag bit for every optional field that is present, counts and lengths
from the items and byte strings. Type-byte bits that no field reflects are
taken from ``Record.controls`` when the record has them, else from
``TYPE_BYTE_DEFAULTS``.

Covered: the types of a country block (2 country, 3 town, 4 postcode area,
7 street, 16, 36 place, 48 name page, 49 target set, 50 letter index, 51 key
index, 6 group, 128 end) and the sub-structures 4097, 4098, 4099.
``check_controls`` compares with the decoder's controls; ``record`` and the
helpers build new records.
"""
from __future__ import annotations

from typing import Optional

from .lit import LitError
from .lit_records import Field, Record, Ref, Struct

TYPE_BYTE = {2: 0x98, 3: 0xA0, 4: 0x93, 6: 0xB0, 16: 0xB8, 36: 0xA8, 48: 0xD0, 49: 0xE0, 50: 0xD8,
             51: 0xF0, 128: 0x80, 24: 0x92, 32: 0x91, 33: 0x94, 34: 0x95, 35: 0x96, 52: 0x97, 1: 0x90}
# bits of the type byte that no field explains, for new records (most common value on V19)
TYPE_BYTE_DEFAULTS = {3: 0x00}


def _has(s: Struct, fid: int, sub: Optional[int] = None, item=None) -> bool:
    return s.get(fid, sub, item=item) is not None


def _count_ok(n: int) -> None:
    if n < 0:
        raise LitError("negative count")


def _keep(s: Struct, mask: int) -> int:
    """Bits of the existing type byte that are not derived from fields."""
    if isinstance(s, Record) and s.controls:
        return s.controls[0] & mask
    return TYPE_BYTE_DEFAULTS.get(s.type, 0) & mask


def house_controls(s: Struct) -> list:
    """Structure 4098 (house numbers)."""
    n = len(s.items)
    explicit = any(f.id != 515 and f.id != 139 for item in s.items for f in item) or \
        any(item and item[0].id == 139 and item[0].value != 0 for item in s.items)
    flags = (n if 1 <= n <= 15 else 0) | (0x40 if explicit else 0)
    out = [flags]
    if not 1 <= n <= 15:
        out.append(n)
    for item in s.items:
        if explicit:
            ib = 0
            vals = {f.id: f.value for f in item}
            ib |= (vals.get(139, 0) & 3) << 5
            if 49 in vals:
                ib |= 0x01
            if 48 in vals:
                ib |= 0x02
            if 138 in vals:
                ib |= 0x04
                if isinstance(vals[138], (bytes, bytearray)) and len(vals[138]) == 1:
                    ib |= 0x80
            if 34 in vals:
                ib |= 0x08
            if 113 in vals:
                ib |= 0x10
            out.append(ib)
            if 138 in vals and not ib & 0x80:
                out.append(len(vals[138]))
    return out


def annotation_controls(s: Struct, arg: int) -> list:
    """Structure 4097 (name annotation), called with ``arg`` = the parent's field 36."""
    if arg == 1:
        inner = s.get(51)
        return house_controls(inner) if isinstance(inner, Struct) else []
    if arg == 2:
        return [len(s.all(63))]
    return []


def extra_controls(s: Struct) -> list:
    """Structure 4099 (name-item extras): one flag byte."""
    b = 0
    if s.get(523) is not None:
        b |= (s.get(523) & 3) << 4
    if s.get(524) is not None:
        b |= 0x40
    if s.get(34) is not None:
        b |= 0x80
    if s.get(523) is None:
        b |= 0x20                      # (flags & 0x70) == 0x20 skips field 523
    return [b]


def controls_for(r: Struct) -> list:  # noqa: C901 - one branch per record type, following the schema
    t = r.type
    if t == 128:
        return [0x80]
    if t == 7:
        n = len(r.items)
        b = r.get(85, default=0) & 3
        if 1 <= n <= 3:
            b |= n << 2
        hn = r.get(52, 10)
        if hn is not None:
            b |= 0x10
        if any(_has(r, 124, item=i) for i in range(n)):
            b |= 0x20
        out = [b]
        if hn is not None:
            out += house_controls(hn)
        if not 1 <= n <= 3:
            out.append(n)
        return out
    if t == 48:
        b = TYPE_BYTE[48] | (r.get(56, default=0) & 1)
        if any(_has(r, 525, item=i) for i in range(len(r.items))):
            b |= 0x02
        if _has(r, 36):
            b |= 0x04
        n = len(r.items)
        head = min(n, 0x7F) | (0x80 if _has(r, 102) else 0)
        out = [b, head]
        if (head & 0x3F) == 0x3F:
            out.append(n)
        prev = b""
        for i in range(n):
            text = bytes(r.get(59, item=i))
            pre = r.get(53, item=i)
            ib = (pre << 5) | min(len(text), 31)
            out.append(ib)
            if len(text) >= 31:
                out.append(len(text))
            if b & 0x02:
                out += extra_controls(r.get(525, item=i))
            if b & 0x04:
                out += annotation_controls(r.get(35, item=i), r.get(36))
        return out
    if t == 50:
        b = TYPE_BYTE[50] | (r.get(56, default=0) & 1)
        if _has(r, 81):
            b |= 0x02
        if _has(r, 36):
            b |= 0x04
        out = [b]
        if b & 0x04:
            out.append((r.get(36) & 0x7F) | (0x80 if _has(r, 54, 19) else 0))
        if b & 0x02:
            out.append(len(r.get(81)))
        out.append(len(r.items))
        for i in range(len(r.items)):
            letter = r.get(83, item=i)
            if isinstance(letter, int):
                if letter >= 0x80:
                    raise LitError("letter code >= 0x80 must be a byte string")
                out.append(letter)
            else:
                out.append(0x80 | len(letter))
            if b & 0x04:
                out += annotation_controls(r.get(35, item=i), r.get(36))
        return out
    if t == 49:
        b = TYPE_BYTE[49] | (r.get(56, default=0) & 1)
        if _has(r, 36):
            b |= 0x04
        n = len(r.items)
        if len(r.all(86)) != n:
            raise LitError("target set: members and targets must match")
        head = min(n, 0x7F) | (0x80 if _has(r, 102) else 0)
        out = [b, head]
        if (head & 0x7F) == 0x7F:
            out += [n, n]
        if b & 0x04:
            for i in range(n):
                out += annotation_controls(r.get(35, item=i), r.get(36))
        return out
    if t == 50 + 1:      # 51 key index
        n = len(r.items)
        b = TYPE_BYTE[51] | (n if 1 <= n <= 3 else 0)
        return [b] if 1 <= n <= 3 else [b, n]
    if t == 3:
        b = TYPE_BYTE[3] | (r.get(57, default=0) & 1) << 1 | _keep(r, 0x05)
        f = 0
        if _has(r, 513):
            f |= 0x80
        if _has(r, 54, 7):
            f |= 0x01
        if _has(r, 34):
            f |= 0x02
        if _has(r, 533):
            f |= 0x04
        if _has(r, 54, 6):
            f |= 0x08
        if _has(r, 54, 3):
            f |= 0x10
        if r.items:
            f |= 0x20
        if _has(r, 54, 16):
            f |= 0x40
        out = [b, f]
        if r.items:
            out.append(len(r.items))
        return out
    if t == 2:
        f = (0x01 if _has(r, 54, 3) else 0) | (0x02 if r.items else 0)
        out = [TYPE_BYTE[2], f]
        if r.items:
            out.append(len(r.items))
        return out
    if t == 4:
        f = (0x01 if _has(r, 62) else 0) | (0x02 if _has(r, 34) else 0)
        return [TYPE_BYTE[4], f]
    if t == 16:
        b = TYPE_BYTE[16] | (0x02 if _has(r, 54, 9) else 0) | (0x01 if _has(r, 54, 3) else 0) | \
            (0x04 if _has(r, 54, 19) else 0)
        return [b] + house_controls(r.get(52, 10))
    if t == 36:
        b = TYPE_BYTE[36] | (0x01 if _has(r, 78) else 0) | (0x04 if _has(r, 79) else 0) | \
            (0x02 if _has(r, 131) else 0)
        out = [b]
        if b & 0x04:
            out += [len(r.get(77)), len(r.get(75))]
        if b & 0x02:
            out += [len(r.all(44)), len(r.all(129))]
        return out
    if t == 6:
        n = r.get(69)
        if r.items:
            return [TYPE_BYTE[6] | 0x01]
        return [TYPE_BYTE[6]]
    raise LitError(f"no control builder for record type {t}")


def check_controls(block) -> dict:
    """Compare ``controls_for`` with the decoder's controls for every record of a block."""
    ok, bad = 0, []
    for r in block.records:
        try:
            c = controls_for(r)
        except LitError as e:
            bad.append((r.entry, r.type, str(e)))
            continue
        if c == r.controls:
            ok += 1
        else:
            bad.append((r.entry, r.type, r.controls, c))
    return {"ok": ok, "bad": bad}


# -- building new records ---------------------------------------------------

def record(rtype: int, fields: list, items: Optional[list] = None) -> Record:
    r = Record(rtype, [Field(*f) for f in fields], [[Field(*f) for f in it] for it in (items or [])])
    r.controls = controls_for(r)
    return r
