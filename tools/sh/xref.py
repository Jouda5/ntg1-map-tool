"""Find code that references a string or constant in a raw big-endian SuperH image.

SH loads 32-bit constants PC-relatively (``mov.l @(disp,PC),Rn`` = 0xDndd,
target = (pc & ~3) + 4 + 4*dd) from literal pools next to the function, and
16-bit ones with ``mov.w @(disp,PC),Rn`` (0x9ndd, target = pc + 4 + 2*dd).
This tool locates the literal-pool words that hold an address/value and then
the instructions that load those words. It is a heuristic (data can look like
code) but fast, needs nothing beyond Python, and pairs well with Rizin for the
actual disassembly.

    python3 tools/sh/xref.py IMAGE [--base 0x0c002000] (--string TEXT | --value 0x...)...
    python3 tools/sh/xref.py IMAGE --strings PATTERN      # list matching strings
"""
from __future__ import annotations

import argparse
import re
import struct


def load(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def find_strings(image: bytes, base: int, pattern: str):
    rx = re.compile(pattern.encode(), re.I)
    for m in re.finditer(rb"[\x20-\x7e\x80-\xff]{4,}", image):
        if rx.search(m.group()):
            yield base + m.start(), m.group().decode("latin1")


def string_addresses(image: bytes, base: int, text: str) -> list[int]:
    """Exact match address(es), plus the start of the enclosing C string."""
    i = image.find(text.encode("latin1"))
    if i < 0:
        raise SystemExit(f"string not found: {text!r}")
    out = []
    while i >= 0:
        out.append(base + i)
        j = i
        while j > 0 and image[j - 1] != 0:  # back up to the start of the C string
            j -= 1
        if j != i:
            out.append(base + j)
        i = image.find(text.encode("latin1"), i + 1)
    return out


def pool_words(image: bytes, base: int, value: int):
    pat = struct.pack(">I", value)
    i = image.find(pat)
    while i >= 0:
        if i % 4 == 0:
            yield base + i
        i = image.find(pat, i + 1)


def loaders(image: bytes, base: int, pool: int):
    """Instructions mov.l @(disp,PC),Rn that load the word at `pool`."""
    lo = max(0, pool - base - 4 - 4 * 255)
    for off in range(lo & ~1, pool - base, 2):
        op = struct.unpack_from(">H", image, off)[0]
        if op >> 12 == 0xD:
            pc = base + off
            if ((pc & ~3) + 4 + 4 * (op & 0xFF)) == pool:
                yield pc, (op >> 8) & 0xF


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--base", type=lambda s: int(s, 0), default=0x0C002000)
    ap.add_argument("--string", action="append", default=[])
    ap.add_argument("--value", action="append", default=[], type=lambda s: int(s, 0))
    ap.add_argument("--strings")
    a = ap.parse_args()
    img = load(a.image)
    if a.strings:
        for addr, text in find_strings(img, a.base, a.strings):
            print(f"{addr:08x} {text}")
        return
    targets = [(t, addr) for t in a.string for addr in string_addresses(img, a.base, t)]
    targets += [(hex(v), v) for v in a.value]
    for label, value in targets:
        print(f"{label!r} @ {value:08x}")
        for pool in pool_words(img, a.base, value):
            refs = ", ".join(f"{pc:08x}(r{r})" for pc, r in loaders(img, a.base, pool)) or "-"
            print(f"   pool {pool:08x} <- {refs}")


if __name__ == "__main__":
    main()
