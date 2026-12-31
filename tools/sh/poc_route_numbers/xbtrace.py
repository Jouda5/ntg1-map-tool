# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""xbtrace.py CASE: as xbtest.py, but stops at the flash writer's message and prints the chain of callers
(return addresses found on the stack). Memory only."""
import os, sys, struct
import _paths
import navbox
from ntg1 import fldb_crc
IMG = _paths.FW + "/B00306710.XBD.decoded.bin"
img = open(IMG, "rb").read(); BASE = 0x0c002000
def w16(a): return struct.unpack_from(">H", img, a - BASE)[0]
case = sys.argv[1]
flash = bytearray(open(_paths.FLASH, "rb").read())
H = 0x30000; size = int.from_bytes(flash[H + 4:H + 8], "big")
if case == "olderfix": flash[H + 0x14] = 0x66
elif case == "bodyfix": flash[H + 0x100000] ^= 1
if case.endswith("fix"):
    flash[H + size - 4:H + size] = fldb_crc.update(0, bytes(flash[H:H + size - 4])).to_bytes(4, "big")
elif case == "body": flash[H + 0x100000] ^= 1
s = img.index(b"TOOLS: Schreibe") + BASE
refs = [BASE + i for i in range(0, len(img) - 4, 2) if img[i:i + 4] == s.to_bytes(4, "big")]
print("string %08x pool refs %s" % (s, ["%08x" % r for r in refs]))
# the instruction that loads the pool entry: mov.l @(disp,pc),rn  (0xDnxx) within 1020 bytes before
sites = []
for r in refs:
    for a in range(r - 1020, r, 2):
        op = w16(a)
        if op >> 12 == 0xD and ((a + 4) & ~3) + (op & 0xff) * 4 == r: sites.append(a)
print("load sites", ["%08x" % a for a in sites])
box = navbox.NavBox(IMG, _paths.V19, None)
box.lib.sh3_flash_load(box.m, 0, bytes(flash), len(flash))
hits = []
def stop():
    pc = box.lib.sh3_get(box.m, 16); sp = box.lib.sh3_get(box.m, 15)
    stack = box.read(sp, 0x600)
    chain = []
    for i in range(0, len(stack) - 3, 4):
        v = struct.unpack_from(">I", stack, i)[0]
        if 0x0c002010 <= v < 0x0c3a0000 and v % 2 == 0:
            p = w16(v - 4)
            if p >> 12 == 0xB or (p & 0xf0ff) in (0x400b, 0x0003):      # bsr / jsr @rn / bsrf
                chain.append(v)
    hits.append((box.ms, pc, [box.lib.sh3_get(box.m, r) for r in range(16)], chain))
    box.stopped = "hit"
for a in sites: box.at(a, stop)
box.run(12000)
for ms, pc, regs, chain in hits:
    print("%.0f ms pc %08x  r4-r7 %s" % (ms, pc, " ".join("%08x" % r for r in regs[4:8])))
    print("callers:", " ".join("%08x" % c for c in chain))
for t, text in box.lines:
    if "\xa7" in text and ("3067" in text or "3066" in text) : print("%.3f %r" % (t / 1000, text[:100]))
print("END", box.stopped, box.ms)
