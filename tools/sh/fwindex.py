"""Function table and cross-reference index for the raw SuperH firmware images.

    python3 tools/sh/fwindex.py fn 0c44b9f0            # function that contains an address
    python3 tools/sh/fwindex.py callers 0c44b7e4       # functions that call an address
    python3 tools/sh/fwindex.py refs 0c1d3488          # functions that load an address (strings, tables)
    python3 tools/sh/fwindex.py dis 0c44b64c[:COUNT]   # disassemble a function (or COUNT instructions)
    python3 tools/sh/fwindex.py summary 0c432d50 0c44d300   # one line per function in a range

Built on shdis.py (same SH_IMAGE / SH_BASE environment variables). Function
starts are detected by their prologue (``sts.l pr,@-r15``), so leaf functions
without one are missed and attributed to the function before them. Calls are
``jsr`` through a literal-pool address and ``bsr``; calls through object
pointers are not seen. The index is cached in ~/.cache/ntg1/.

It was used to find the LIT record interpreter: rank the functions of a
library by callers (``summary``), read the small ones first, then the large
switch (docs/LIT.md).
"""
import bisect
import hashlib
import os
import pickle
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shdis  # noqa: E402
from shdis import BASE, cstr, img, w16, w32  # noqa: E402

END = BASE + len(img)
_CACHE = os.path.join(os.path.expanduser("~/.cache/ntg1"),
                      "fwindex-" + hashlib.sha1(img).hexdigest()[:16] + ".pkl")


def _build():
    starts = sorted(set(shdis.func_starts(BASE + 2, END - 2)))
    callers, loads = {}, {}
    for i, s in enumerate(starts):
        e = starts[i + 1] if i + 1 < len(starts) else END
        try:
            for pc, target in shdis.calls(s, min(e, END - 8)):
                if target:
                    callers.setdefault(target, []).append(pc)
        except struct.error:
            pass
    for a in range(BASE, END - 4, 2):
        op = w16(a)
        if op >> 12 == 0xD:
            t = (a & ~3) + 4 + (op & 0xFF) * 4
            if t < END - 4:
                v = w32(t)
                if BASE <= v < END:
                    loads.setdefault(v, []).append(a)
    os.makedirs(os.path.dirname(_CACHE), exist_ok=True)
    with open(_CACHE, "wb") as f:
        pickle.dump((starts, callers, loads), f)
    return starts, callers, loads


if os.path.exists(_CACHE):
    with open(_CACHE, "rb") as _f:
        STARTS, CALLERS, LOADS = pickle.load(_f)
else:
    STARTS, CALLERS, LOADS = _build()


def fn(a: int) -> int:
    """Start of the function that contains ``a``."""
    return STARTS[max(bisect.bisect_right(STARTS, a) - 1, 0)]


def fend(a: int) -> int:
    i = bisect.bisect_right(STARTS, a)
    return STARTS[i] if i < len(STARTS) else END


def callers(a: int) -> list:
    return sorted({fn(pc) for pc in CALLERS.get(a, [])})


def refs(a: int) -> list:
    return sorted({fn(pc) for pc in LOADS.get(a, [])})


def dis(a: int, n=None) -> str:
    return shdis.dis(a, (fend(a) - a) // 2 if n is None else n)


def summary(lo: int, hi: int):
    for s in STARTS:
        if lo <= s < hi:
            e = fend(s)
            calls = [f"{t:x}" if t else "?" for _, t in shdis.calls(s, e)]
            strs = [cstr(v)[:40] for _, _, v, k in shdis.pool_loads(s, e) if k == "l" and cstr(v)]
            yield (f"{s:08x} {e - s:5d} B  call sites {len(CALLERS.get(s, [])):3d}  "
                   f"calls {','.join(calls[:10])}  {strs[:3] if strs else ''}")


def main(argv) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2
    cmd = argv[0]
    if cmd == "summary":
        print("\n".join(summary(int(argv[1], 16), int(argv[2], 16))))
        return 0
    for x in argv[1:]:
        a = int(x.split(":")[0], 16)
        if cmd == "fn":
            print(f"{x}: {fn(a):08x}..{fend(a):08x}")
        elif cmd == "callers":
            print(x, [f"{c:08x}" for c in callers(a)])
        elif cmd == "refs":
            print(x, [f"{c:08x}" for c in refs(a)], "at", [f"{p:08x}" for p in LOADS.get(a, [])])
        elif cmd == "dis":
            print(dis(a, int(x.split(":")[1]) if ":" in x else None))
        else:
            print(__doc__)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
