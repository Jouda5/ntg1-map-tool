# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""xbinst.py DISC FLASH_IN FLASH_OUT [SECONDS] [STOP_AFTER_WORDS]: one start of the simulated unit, as after power-on.
The program that runs is the one in FLASH_IN's HIGH basket, unpacked as the unit's loader does (ntg1.firmware.unpack).
Prints the console, then what changed in the flash; FLASH_OUT gets the 4 MB flash at the end ("-" = not kept).
STOP_AFTER_WORDS: cut the power after that many flash words were programmed (an interrupted write).
Files with a changed program are written only under SIMULATOR-ONLY/."""
import hashlib, os, sys
import _paths
import simlib, navbox
from ntg1 import firmware, fldb_crc
disc, fin, fout = sys.argv[1:4]
secs = float(sys.argv[4]) if len(sys.argv) > 4 else 60
cut = int(sys.argv[5]) if len(sys.argv) > 5 else 0
SIM = _paths.SIM
H = 0x30000
def describe(flash, label):
    head = flash[H:H + 4]
    if head != b"\xe5B10":
        print("FLASH %s: no package header at A0030000 (%s)" % (label, head.hex())); return None
    size = int.from_bytes(flash[H + 4:H + 8], "big"); pkg = bytes(flash[H:H + size])
    ok = fldb_crc.update(0, pkg[:-4]) == int.from_bytes(pkg[-4:], "big")
    print("FLASH %s: HIGH package version %s size %d checksum %s sha %s" % (label, pkg[0x12:0x15].hex(), size,
          "valid" if ok else "INVALID", hashlib.sha256(pkg).hexdigest()[:16]))
    return pkg
flash = open(fin, "rb").read()
pkg = describe(flash, "before")
image, _ = firmware.decode_package(pkg)
tmp = os.path.join(SIM, "run-%s.decoded.bin" % hashlib.sha256(pkg).hexdigest()[:16])
if not os.path.exists(tmp): open(tmp, "wb").write(image)
box = navbox.NavBox(tmp, disc, None, echo=lambda t: print(t, flush=True), lib=simlib.lib())
box.lib.sh3_flash_load(box.m, 0, flash, len(flash))
count = lambda: (box.lib.sh3_flash_programs(box.m), box.lib.sh3_flash_erases(box.m))
if cut:
    while box.ms < secs * 1000 and box.stopped is None:
        box.run(2)
        if count()[0] >= cut:
            print("=== POWER CUT at ms %.0f, flash words programmed %d, erases %d" % ((box.ms,) + count()), flush=True); break
else:
    box.run(secs * 1000)
after = simlib.flash(box)
print("flash words programmed %d, erases %d" % count())
print("=== END stopped:", box.stopped, "ms", box.ms)
describe(after, "after")
diff = [i for i in range(0, 0x400000, 0x10000) if after[i:i + 0x10000] != flash[i:i + 0x10000]]
print("flash blocks (64 KB) changed:", " ".join("%06x" % i for i in diff) or "none")
if fout != "-":
    assert "SIMULATOR-ONLY" in os.path.abspath(fout)
    open(fout, "wb").write(after)
