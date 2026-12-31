# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""origin.py: for a package file, the packed-body position each decoded byte derives from (see littrace.py)."""
import os, sys
import _paths
from ntg1 import firmware
MASK = 0xFFFFFFFF
def trace(raw):
    data = firmware.split_package(raw).body
    st = {"pos": 0, "buffer": 0}
    out = bytearray(); origin = []; previous = 1
    def byte():
        v = data[st["pos"]]; st["pos"] += 1; return v
    def bit():
        st["buffer"] = (st["buffer"] * 2) & MASK
        if st["buffer"] & 255 == 0: st["buffer"] = byte() * 2 + 1
        return (st["buffer"] >> 8) & 1
    while True:
        while bit():
            origin.append(st["pos"]); out.append(byte())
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
    fan = {}
    for o in origin: fan[o] = fan.get(o, 0) + 1
    return bytes(out), origin, fan, len(data)
if __name__ == "__main__":
    for p in sys.argv[1:]:
        out, origin, fan, n = trace(open(os.path.expanduser(p), "rb").read())
        print(p.split("/")[-1], "decoded", len(out), "packed body", n)
        for i in range(len(out) - 8, len(out)):
            print("   decoded +%x = %02x  from packed %x  fan-out %d  users %s" % (i, out[i], origin[i], fan[origin[i]],
                  " ".join("%x" % j for j in range(len(out)) if origin[j] == origin[i]) if fan[origin[i]] < 6 else "many"))
