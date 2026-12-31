# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""littrace.py: where in the packed body each byte of the budget tables comes from (a literal of the packed
stream, or a copy of earlier output), and how many output bytes depend on each such literal. Reads only."""
import os, sys, struct
import _paths
from ntg1 import firmware
MASK = 0xFFFFFFFF
for name in ("B00306710.XB1D",):
    raw = open(_paths.SCRATCH + "/fw/%s.raw" % name, "rb").read()
    if raw is None: print(name, "no raw"); continue
    pk = firmware.split_package(raw); data = pk.body
    pos = 0; buffer = 0; out = bytearray(); origin = []   # origin[i] = packed position of the literal byte i derives from
    previous = 1
    def byte():
        global pos
        v = data[pos]; pos += 1; return v
    def bit():
        global buffer
        buffer = (buffer * 2) & MASK
        if buffer & 255 == 0: buffer = byte() * 2 + 1
        return (buffer >> 8) & 1
    while True:
        while bit():
            origin.append(pos); out.append(byte())
        code = 1
        while True:
            code = 2 * code + bit()
            if bit(): break
            code = 2 * (code - 1) + bit()
        if code == 2:
            distance = previous; seed = bit()
        else:
            encoded = (code - 3) * 256 + byte()
            if encoded == MASK: break
            seed = (~encoded) & 1; distance = (encoded >> 1) + 1; previous = distance
        length = 2 * seed + bit()
        if length == 0:
            length = 1
            while True:
                length = 2 * length + bit()
                if bit(): break
            length += 2
        length += int(distance > 0x500) + 1
        for _ in range(length):
            origin.append(origin[-distance]); out.append(out[-distance])
    img = open(_paths.SCRATCH + "/fw/%s.decoded.bin" % name, "rb").read()
    print(name, "decoded equal:", bytes(out) == img, "literals:", len(set(origin)), "of", len(out), "bytes; packed", len(data))
    fan = {}
    for o in origin: fan[o] = fan.get(o, 0) + 1
    def show(label, addr, n):
        off = addr - 0x0c002000
        print(" ", label, "%08x" % addr, out[off:off + n].hex())
        print("    ", " ".join("%x:%d" % (origin[off + i], fan[origin[off + i]]) for i in range(n)))
    show("thr", 0x0c388144, 12)
    show("stage classes", 0x0c388150, 16)
    for s in range(6): show("rec%d" % s, 0x0c388244 + 8 * s, 8)
    for s in range(4): show("add%d" % s, 0x0c3882a4 + 8 * s, 8)
