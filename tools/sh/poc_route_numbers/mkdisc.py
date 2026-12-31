# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""mkdisc.py BASE.iso OUT.iso MEMBER=FILE ... : a SIMULATOR-ONLY disc image (see README.md here).
OUT is an APFS clone of BASE (cp -c: no extra disk space) in which members of the software archive
E10-40_3067_EU.DB are overwritten in place by files of the same size; the archive's member checksums and its
creation time (the unit's archive ID, fldb.directory_stamp) are updated as ntg1.build would.
MEMBER>NEWNAME=FILE also renames the member. Env BREAK="MEMBER:OFFSET" to flip one byte of a member AFTER the
checksums were written (a damaged disc), or BREAKCRC=MEMBER to leave that member's archive checksum stale."""
import os, struct, subprocess, sys
import _paths
from ntg1 import fldb, iso
base, out = sys.argv[1], sys.argv[2]
assert "SIMULATOR-ONLY" in os.path.abspath(out) and not os.path.exists(out)
subprocess.check_call(["cp", "-c", base, out]); os.chmod(out, 0o644)
f = open(out, "r+b"); size = os.path.getsize(out)
def read(o, n):
    f.seek(o); return f.read(n)
db = iso.IsoTemplate(read, size).file("E10-40_3067_EU.DB")
A = db.lba * 2048
arc = fldb.parse(lambda o, n: read(A + o, n), db.size)
offs, _ = arc.layout()
old_dir = arc.directory(); source_time = arc.timestamp
stale = os.environ.get("BREAKCRC")
for spec in sys.argv[3:]:
    name, path = spec.split("=")
    name, _, newname = name.partition(">")            # MEMBER>NEWNAME=FILE renames the member (same length)
    i = [m.name for m in arc.members].index(name)
    if newname:
        assert len(newname) == len(name); arc.members[i].name = newname
        if stale == name: stale = newname
    data = open(path, "rb").read()
    assert len(data) == arc.members[i].size, (name, len(data), arc.members[i].size)
    f.seek(A + offs[i]); f.write(data)
    if name != stale:
        arc.members[i].crc = None
new_dir = arc.directory()
if new_dir != old_dir:
    f.seek(A + fldb.TABLE_OFFSET); f.write(new_dir)
    f.seek(A + 8); f.write(struct.pack("<I", fldb.directory_stamp(source_time, new_dir)))
brk = os.environ.get("BREAK")
if brk:
    name, o = brk.split(":"); i = [m.name for m in arc.members].index(name); o = int(o, 0)
    f.seek(A + offs[i] + o); b = f.read(1); f.seek(A + offs[i] + o); f.write(bytes([b[0] ^ 1]))
f.close()
print(out, "archive at", A, "members:", " ".join("%s %d crc %08x" % (m.name, m.size, m.crc) for m in arc.members))
