"""Command line: ``python3 -m ntg1 <command> ISO ...``

  info ISO                       containers, member counts, manifest
  ls ISO [PATTERN]               members (name, archive, offset, size, stored CRC)
  sections ISO MEMBER            section chain of one member
  extract ISO MEMBER DEST        copy one member out (never overwrites)
  decode ISO MEMBER              geometry/name/POI summary of a tile as JSON
  verify ISO [--no-cache]        full vendor-MD5 check (cached per path/size/mtime)
  crc ISO [PATTERN]              recompute member CRCs and compare with the directory
  firmware ISO DESTDIR           decompress the four software packages to DESTDIR
  roundtrip ISO                  rebuild every map archive from its members in memory and
                                 check the result hashes to the source image (~1 min)
  build ISO OUT [--replace MEMBER=FILE ...] [--no-trailing]
                                 write a new image with replaced members (new CRCs, layout, MD5s)
  testdisc ISO KIND OUT          hardware test discs (see ntg1/testdiscs.py)
"""
from __future__ import annotations

import fnmatch
import json
import os
import sys

from . import fldb_crc, firmware
from .build import DiscBuilder, PROTECTED_ARCHIVES, stream_sha256
from .core import Disc


def _open(path: str, verify: bool = False) -> Disc:
    disc = Disc(path, require_full_integrity=False)
    if verify:
        disc.verify_full_integrity()
    else:
        disc.verifiedMD5Count = len(disc.expectedMD5)  # decoders only; run `verify` for the real check
    return disc


def _member(disc: Disc, name: str):
    for m in disc.members:
        if m.name == name:
            return m
    sys.exit(f"no member named {name!r}")


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    command, iso, rest = argv[0], argv[1], argv[2:]
    if command == "verify":
        disc = Disc(iso, require_full_integrity=False)
        disc.verify_full_integrity(use_cache="--no-cache" not in rest)
        print(f"OK: {disc.verifiedMD5Count} payload files match the vendor manifest")
        return 0
    disc = _open(iso)
    if command == "info":
        for c in disc.containers:
            n = sum(1 for m in disc.members if m.parent == c.name)
            print(f"{c.name:40s} {c.size:>14,d} B  {n:5d} members")
        print(f"{len(disc.members)} members, {len(disc.expectedMD5)} manifest entries, image {disc.size:,d} B")
    elif command == "ls":
        pattern = rest[0] if rest else "*"
        for m in disc.members:
            if fnmatch.fnmatch(m.name, pattern):
                crc = f"{m.storedWord:08x}" if m.storedWord is not None else "-"
                print(f"{m.name:28s} {m.parent:24s} {m.offset:>12d} {m.size:>11d} {crc}")
    elif command == "sections":
        for s in disc.inspect(_member(disc, rest[0])).sections:
            print(f"{s.offset:>10d} {s.size:>10d} v{s.versionWord:<5d} {s.name}")
    elif command == "extract":
        disc.extract(_member(disc, rest[0]), rest[1])
    elif command == "decode":
        from .geometry import GeometryDecoder
        from .names import NameDecoder
        m = _member(disc, rest[0])
        g = GeometryDecoder.decode(disc, m)
        names = NameDecoder.decode(disc, m)
        print(json.dumps({"member": m.name, "points": len(g.points), "edges": len(g.edges),
                          "pois": len(g.pois), "houseNumbers": len(g.houseNumbers),
                          "coordinateSystem": g.coordinateSystem,
                          "nameTables": [{"section": t["section"], "declaredNames": t.get("declaredNames")}
                                         for t in names],
                          "notes": g.notes}, indent=1))
    elif command == "crc":
        pattern = rest[0] if rest else "*"
        bad = checked = 0
        for m in disc.members:
            if not fnmatch.fnmatch(m.name, pattern) or m.storedWord is None:
                continue
            data = disc.read(m.offset, m.size)
            padding = disc.read(m.offset + m.size, (-m.size) & 3)
            ok = fldb_crc.calculate(data, padding=padding) == m.storedWord
            checked += 1
            if not ok:
                bad += 1
                print(f"MISMATCH {m.name}")
        print(f"{checked - bad}/{checked} member CRCs match")
        return 1 if bad else 0
    elif command == "firmware":
        os.makedirs(rest[0], exist_ok=True)
        for m in disc.members:
            if m.name.upper().endswith((".XBD", ".XB1D")):
                image, pkg = firmware.decode_package(disc.read(m.offset, m.size))
                dest = os.path.join(rest[0], m.name + ".decoded.bin")
                if os.path.exists(dest):
                    print(f"exists, skipped: {dest}")
                    continue
                with open(dest, "wb") as f:
                    f.write(image)
                print(f"{m.name}: {len(image):,d} B, load {pkg.load_address:#010x}, entry {pkg.entry_address:#010x}")
    elif command == "roundtrip":
        import hashlib
        builder = DiscBuilder(disc)
        for c in disc.containers:
            if c.kind != "md5" and not c.name.startswith(PROTECTED_ARCHIVES):
                builder.archive(c.name)
                builder.changed.add(c.name)  # force rebuild from parsed members
        total, chunks = builder.stream()
        h, n = hashlib.sha256(), 0
        with open(iso, "rb") as f:
            for chunk in chunks:
                original = f.read(len(chunk))
                if chunk != original:
                    at = next(i for i, (a, b) in enumerate(zip(chunk, original)) if a != b) if len(original) == len(chunk) else 0
                    print(f"MISMATCH at byte {n + at:,d}")
                    return 1
                h.update(chunk)
                n += len(chunk)
            if f.read(1) or n != disc.size:
                print("MISMATCH: length differs")
                return 1
        print(f"OK: rebuilt image is identical to the source ({n:,d} B, sha256 {h.hexdigest()})")
        return 0
    elif command in ("build", "testdisc"):
        if command == "build":
            out = rest[0]
            builder = DiscBuilder(disc)
            for opt, arg in zip(rest[1:], rest[2:]):
                if opt == "--replace":
                    name, path = arg.split("=", 1)
                    with open(path, "rb") as f:
                        builder.replace_member(name, f.read())
        else:
            from .testdiscs import builder as test_builder
            kind, out = rest[0], rest[1]
            builder = test_builder(disc, kind, repo_root=os.getcwd())
        sha = builder.write(out, keep_trailing="--no-trailing" not in rest)
        print(f"wrote {out}  sha256 {sha}")
        check = Disc(out, require_full_integrity=False)
        check.verify_full_integrity(use_cache=False)
        print(f"re-opened: {check.verifiedMD5Count} manifest MD5s OK, {len(check.members)} members")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
