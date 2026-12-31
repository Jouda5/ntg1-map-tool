# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""xbloader.py DISC FLASH_IN [SECONDS]: the unit's second-stage loader (xbololoader, package B00306790 in the LOW
basket, unchanged original) started in the simulator, as the first-stage loader would do when the flash holds no
valid application. Console to stdout. Nothing is written."""
import os, sys
import _paths
import simlib, navbox
disc, fin = sys.argv[1:3]; secs = float(sys.argv[3]) if len(sys.argv) > 3 else 60
flash = open(fin, "rb").read()
box = navbox.NavBox(_paths.SCRATCH + "/fw/B00306790.XBD.decoded.bin", disc, None, patches=(),
                    echo=lambda t: print(t, flush=True), lib=simlib.lib())
box.lib.sh3_flash_load(box.m, 0, flash, len(flash))
try:
    box.run(secs * 1000)
except Exception as e:
    print("=== EXCEPTION", repr(e))
print("=== END stopped:", box.stopped, "ms", box.ms, "pc %08x" % box.lib.sh3_get(box.m, 16))
print("flash words programmed %d, erases %d" % (box.lib.sh3_flash_programs(box.m), box.lib.sh3_flash_erases(box.m)))
