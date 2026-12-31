# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""xbtest.py DISC CASE [SECONDS]: what the running program does in its software-comparison phase (PHASE_XBOLO) when the
package in the simulated flash differs from the one on the disc. The flash content is changed in this process's memory
only; no file is written but the console log on stdout.
CASE: same | body (one byte of the packed body) | trailer (last 4 bytes) | version (header version 3067 -> 3066) |
      date (header date byte) | datefix, bodyfix (the same with the trailer checksum recomputed) | nohigh (HIGH basket erased)"""
import os, sys
import _paths
import navbox
disc, case = sys.argv[1], sys.argv[2]
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 60
flash = bytearray(open(_paths.FLASH, "rb").read())
H = 0x30000; size = int.from_bytes(flash[H + 4:H + 8], "big")
assert flash[H:H + 4] == b"\xe5B10", flash[H:H + 4]
if case == "body": flash[H + 0x100000] ^= 0x01
elif case == "trailer": flash[H + size - 1] ^= 0x01
elif case == "version":
    assert flash[H + 0x12:H + 0x15] == bytes.fromhex("003067"), flash[H + 0x10:H + 0x18].hex()
    flash[H + 0x14] = 0x66
elif case == "date": flash[H + 0x17] ^= 0x01
elif case in ("datefix", "bodyfix", "olderfix", "newerfix"):      # a different package that is valid by its own trailer checksum
    from ntg1 import fldb_crc
    assert fldb_crc.update(0, bytes(flash[H:H + size - 4])) == int.from_bytes(flash[H + size - 4:H + size], "big")
    if case == "olderfix": flash[H + 0x14] = 0x66       # version 003066 in flash, 003067 on the disc
    elif case == "newerfix": flash[H + 0x14] = 0x68     # version 003068 in flash
    else: flash[H + (0x17 if case == "datefix" else 0x100000)] ^= 0x01
    flash[H + size - 4:H + size] = fldb_crc.update(0, bytes(flash[H:H + size - 4])).to_bytes(4, "big")
elif case == "nohigh": flash[H:H + size] = b"\xff" * size
elif case != "same": raise SystemExit("unknown case")
box = navbox.NavBox(_paths.FW + "/B00306710.XBD.decoded.bin", disc, None,
                    echo=lambda t: print(t, flush=True))
box.lib.sh3_flash_load(box.m, 0, bytes(flash), len(flash))
box.run(secs * 1000)
print("=== END", case, "stopped:", box.stopped, "ms", box.ms)
