# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""bootflash.py DISC FLASH START R4 [SECONDS] [FLASH_OUT]: start the simulated unit at a start-up stub IN THE FLASH, the way the
unit's first-stage code enters it, instead of loading an unpacked program into RAM. The stub (the 3,184 bytes of original
code in front of every package) unpacks the program from the flash, checks the unpacked program's checksum and starts it.
START: flash offset of the package whose stub is entered (30000 = HIGH, 350000 = LOW, 0 = a stand-in first stage, see BOOT0).
R4: the stub's start parameter (fffffffe = start my own package, 0 = look for the best package in the flash).
Env BOOT0=1: put a copy of the LOW package's header and stub at flash offset 0 in the simulator's memory only, as a stand-in
for the first-stage code that is not on the disc (it then scans the whole flash as the stub's code does).
RAM starts empty (zeros), as after power-on. Nothing is written unless FLASH_OUT (under SIMULATOR-ONLY/) is given."""
import os, sys
import _paths
import simlib, navbox
disc, fin, start, r4 = sys.argv[1], sys.argv[2], int(sys.argv[3], 16), int(sys.argv[4], 16)
secs = float(sys.argv[5]) if len(sys.argv) > 5 else 30
fout = sys.argv[6] if len(sys.argv) > 6 else None
flash = bytearray(open(fin, "rb").read())
if os.environ.get("BOOT0"):
    keep = bytes(flash[0:5248]); flash[0:5248] = flash[0x350000:0x350000 + 5248]     # header, stub and the 16-byte wrapper (entry address)
dummy = _paths.SCRATCH + "/fw/B00306790.XBD.decoded.bin"
import hashlib
LIB = simlib.lib()
base = int(os.environ.get("AREA", "a0000000"), 16)
entry = int(os.environ.get("ENTRY", "810"), 16)     # fac = after the stub's memory-controller set-up (the simulator has no such controller)
def machine(ram, flashnow, param):
    box = navbox.NavBox(dummy, None if disc == "-" else disc, None, patches=(), echo=lambda t: print(t, flush=True), lib=LIB)
    box.lib.sh3_load(box.m, 0x0c000000, ram, len(ram))
    box.lib.sh3_flash_load(box.m, 0, bytes(flashnow), len(flashnow))
    def started():                                                             # the stub hands over to the unpacked program
        head = box.read(0x0c002000, 16); size = int.from_bytes(head[4:8], "big")
        print("=== PROGRAM ENTRY at ms %.0f: RAM image header %s, unpacked image sha256 %s size %d" % (box.ms, head.hex(),
              hashlib.sha256(box.read(0x0c002000, size)).hexdigest()[:16], size), flush=True)
        if size > 2000000:                                                    # the application: the simulator's console patch
            for address, word in navbox.V19_PATCHES:
                box.lib.sh3_load(box.m, address, word.to_bytes(2, "big"), 2)
    def watchdog():      # the stub's "START NEW IMAGE": it arms the watchdog and waits for the reset
        box.stopped = "watchdog"
    box.at(0x0c002010, started); box.at(0x0cd4624e, watchdog)
    box.lib.sh3_set(box.m, 4, param); box.lib.sh3_set(box.m, 8, param); box.lib.sh3_set(box.m, 16, base + start + entry)
    return box
box = machine(bytes(0x04000000), flash, r4)            # RAM empty, as after power-on
left = secs * 1000
while True:
    try:
        box.run(left)
    except Exception as e:
        print("=== EXCEPTION", repr(e))
    left -= box.ms
    if box.stopped != "watchdog" or left <= 0:
        break
    # The simulator has no watchdog. Its reset is emulated: a new machine (processor and on-chip devices as after a reset)
    # with the RAM and the flash of the old one, entered at the first-stage search again.
    print("=== WATCHDOG RESET emulated after %.0f ms: RAM and flash kept, the search entered again" % box.ms, flush=True)
    ram, flashnow = box.read(0x0c000000, 0x04000000), simlib.flash(box)
    box.close(); box = machine(ram, flashnow, 0)
print("=== END stopped:", box.stopped, "ms %.0f" % box.ms, "pc %08x" % box.lib.sh3_get(box.m, 16))
print("flash words programmed %d, erases %d (since the last restart)" % (box.lib.sh3_flash_programs(box.m), box.lib.sh3_flash_erases(box.m)))
if fout:
    assert "SIMULATOR-ONLY" in os.path.abspath(fout); out = bytearray(simlib.flash(box))
    if os.environ.get("BOOT0"): out[0:5248] = keep            # the stand-in first stage is not part of the result
    open(fout, "wb").write(out)
