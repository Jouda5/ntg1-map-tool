# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""mkpkg.py: the changed package, for the SIMULATOR ONLY (see README.md here and docs/POC-ROUTE-NUMBERS.md).
Takes the application package as on the disc, changes the one literal byte of the packed body that the waiting
counts of stages 1 to 4 come from (8 -> N), sets the checksum of the unpacked program (four more literal bytes;
without it the unit installs the package and then cannot start), the header version and the trailer checksum.
Refuses to write outside a folder named SIMULATOR-ONLY. Never put its output on a disc for a real unit.
Usage: mkpkg.py XBD|XB1D N VERSION(hex digits, e.g. 3068) OUT"""
import os, sys
import _paths
from ntg1 import firmware, fldb_crc
kind, n, version, out = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
assert "SIMULATOR-ONLY" in os.path.abspath(out)
LIT = {"XBD": 0x1d5609, "XB1D": 0x1d5607}[kind]          # offset in the packed body (littrace.py)
src = {"XBD": _paths.FW + "/B00306710.XBD.raw", "XB1D": _paths.SCRATCH + "/fw/B00306710.XB1D.raw"}[kind]
raw = bytearray(open(os.path.expanduser(src), "rb").read())
size = int.from_bytes(raw[4:8], "big")
assert raw[:4] == b"\xe5B10" and size == len(raw), (raw[:8].hex(), len(raw))
assert fldb_crc.update(0, bytes(raw[:-4])) == int.from_bytes(raw[-4:], "big")
old, _ = firmware.decode_package(bytes(raw))
at = firmware.LOADER_END + 16 + LIT
assert raw[at] == 8, raw[at]
raw[at] = n
# the unpacked image carries its own checksum in its last word (the start-up stub checks it before it starts the
# image, routine at stub+0xa94): its four bytes are four literals of the packed body, used nowhere else
import origin
mid, org, fan, _ = origin.trace(bytes(raw))
size = int.from_bytes(mid[4:8], "big"); assert size == len(mid)
want = fldb_crc.update(0, mid[:size - 4]).to_bytes(4, "big")
for i in range(4):
    o = org[size - 4 + i]; assert fan[o] == 1, (i, fan[o])
    raw[firmware.LOADER_END + 16 + o] = want[i]
assert raw[0x12:0x15] == bytes.fromhex("003067"), raw[0x10:0x18].hex()
raw[0x12:0x15] = bytes.fromhex(version.rjust(6, "0"))
raw[-4:] = fldb_crc.update(0, bytes(raw[:-4])).to_bytes(4, "big")
new, _ = firmware.decode_package(bytes(raw))
diff = [i for i in range(len(old)) if old[i] != new[i]]
print(kind, "decoded size", len(new), "equal size", len(new) == len(old), "changed bytes:",
      " ".join("%08x:%02x>%02x" % (0x0c002000 + i, old[i], new[i]) for i in diff))
assert len(new) == len(old) and 5 <= len(diff) <= 9 and all(i >= len(old) - 4 for i in diff[5:])
assert fldb_crc.update(0, new[:-4]) == int.from_bytes(new[-4:], "big")
open(out, "wb").write(raw)
open(out + ".decoded.bin", "wb").write(new)
print("wrote", out, len(raw), "trailer", raw[-4:].hex(), "header", raw[:0x20].hex())
