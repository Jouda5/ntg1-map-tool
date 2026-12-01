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
  gdb ISO                        map-display DB: header and layers
  gdb ISO at LON LAT [LAYER]     cluster and tiles covering a position (layer 0 = most detailed)
  gdb ISO geojson LAYER MINLON MINLAT MAXLON MAXLAT OUT
                                 export display elements in a rectangle as GeoJSON (never overwrites)
  lit ISO [block N]              destination-entry index: header, directories; one block's header, tokens, record bytes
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
    elif command == "gdb":
        return _gdb(disc, rest)
    elif command == "lit":
        return _lit(disc, rest)
    else:
        print(__doc__)
        return 2
    return 0


def _lit(disc: Disc, rest: list[str]) -> int:
    from .lit import LitFile
    lit = LitFile.from_disc(disc)
    h = lit.header
    if not rest:
        print(f"{h.dataset} / {h.release}: format {h.format_version}, header {h.header_size} B, year {h.year}")
        for i, (off, count, size) in enumerate(h.sections):
            print(f"section {i}: offset {off:#x}, {count} x {size} B")
        toff, tsize = lit.ttd()
        print(f"TTD table at {toff:#x}, {tsize} B; block directory at {h.block_directory_offset:#x}: "
              f"{h.block_count} blocks in {lit.directory_count} directories, entries "
              f"{h.entry_skip}+{h.offset_width}+{h.size_width} B")
        lit.check_tiling()
        sizes = [s for _, s in lit.blocks()]
        print(f"blocks tile {lit.blocks()[0][0]:#x}..end of file; size {min(sizes)}..{max(sizes)} B")
        return 0
    if rest[0] == "block":
        n = int(rest[1])
        data = lit.block(n)
        off, size = lit.blocks()[n]
        print(f"block {n} at {off:#x}, {size} B: {lit.block_header(data)}")
        from .lit import TokenTable
        tokens = TokenTable.parse(data)
        print(f"{len(tokens.codes)} tokens, records from {tokens.end:#x}:")
        print("  " + " | ".join(f"{c:02x} {t}" for c, t in tokens.strings().items()))
        for i in range(tokens.end, min(len(data), tokens.end + 256), 16):
            chunk = data[i:i + 16]
            print(f"{i:04x}  {chunk.hex(' '):<48}  " + "".join(chr(c) if 32 <= c < 127 else "." for c in chunk))
        return 0
    print(__doc__)
    return 2


def _gdb(disc: Disc, rest: list[str]) -> int:
    from .gdb import GdbFile, geojson
    g = GdbFile.from_disc(disc)
    h = g.header
    if not rest:
        print(f"format {h.format:#x}, built {h.build_time} (unix), bounds x {h.min_x}..{h.max_x} "
              f"y {h.min_y}..{h.max_y} (lon {h.min_x / 72000:.3f}..{h.max_x / 72000:.3f}, "
              f"lat {h.min_y * 0.000009:.3f}..{h.max_y * 0.000009:.3f})")
        for L in g.layers():
            print(f"layer {L.index}: cell {L.cell_w}x{L.cell_h}, cluster 2^{L.pot_x}x2^{L.pot_y} cells, "
                  f"grid {L.clusters_x}x{L.clusters_y}, shift {L.shift}, scale {L.scale_min}..{L.scale_max}")
        return 0
    if rest[0] == "at":
        lon, lat = float(rest[1]), float(rest[2])
        layer = g.layer(int(rest[3]) if len(rest) > 3 else 0)
        x, y = round(lon * 72000), round(lat / 0.000009)
        ci = g.cluster_index_at(layer, x, y)
        ref = layer.clusters[ci]
        entries, dictionary = g.cluster(layer, ci)
        print(f"layer {layer.index} cluster {ci} at {ref.offset:#x} (+{ref.header_size} B header), "
              f"{len(entries)} tiles, {len(dictionary)} dictionary tokens")
        for e in entries:
            x0, y0, x1, y1 = g.tile_bounds(layer, e)
            if x0 <= x < x1 and y0 <= y < y1:
                t = g.tile(layer, e, dictionary)
                forms = {}
                for el in t.elements:
                    forms[el.form_name] = forms.get(el.form_name, 0) + 1
                print(f"tile {e.key:08x} cells {e.cell} 2^{e.pot_x}x2^{e.pot_y} bits {e.bits} "
                      f"at {e.offset:#x} {e.size} B: {forms}, {len(t.strings)} strings")
                print("  names: " + ", ".join(s for s in t.strings[:12] if s))
        return 0
    if rest[0] == "geojson":
        layer = int(rest[1])
        lon0, lat0, lon1, lat1 = (float(v) for v in rest[2:6])
        out = rest[6]
        if os.path.exists(out):
            sys.exit(f"exists: {out}")
        feats = g.features(layer, round(lon0 * 72000), round(lat0 / 0.000009),
                           round(lon1 * 72000), round(lat1 / 0.000009))
        with open(out, "w") as f:
            json.dump(geojson(feats), f)
        print(f"wrote {len(feats)} features to {out}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
