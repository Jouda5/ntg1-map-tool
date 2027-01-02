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
  osm-countries ISO CODE,... OUT [--regions R,...] [--splits PARENT:NEW,...] [--workers N]
                [--cache DIR] [--extracts DIR] [--no-licence-file]
                                 countries rebuilt from OpenStreetMap: routing, map, destination
                                 entry (ntg1/osm_country.py); CODE is the disc's country code;
                                 --regions keeps only these regions (as ``subset``); --splits
                                 splits tiles from the start (else as the build finds them);
                                 the OSM licence notice OSM_LICENSE.TXT goes in the disc's root
                                 (ntg1/odbl.py) unless --no-licence-file
  osm-countries --list           the country codes and the Geofabrik extracts each needs
  build-native                   compile the route search for the long-distance levels (C, optional:
                                 without it the same search runs in Python, about 30 times slower)
  build-modules [--jobs N] [--remove] [MODULE ...]
                                 compile the toolkit's own modules with Cython (optional, for a
                                 computer that builds much: a tile's jobs take about a quarter
                                 less time and write the same bytes; needs Cython and a C
                                 compiler). --remove takes them away again; NTG1_COMPILED=0
                                 runs without them
  osm-regions ISO REGION,... OUT [--workers N] [--cache DIR] [--extracts DIR] [--no-licence-file]
                                 a disc of whole regions (see ``regions``), every country in them
                                 from OpenStreetMap, the other regions left out. A build keeps
                                 the tile splits it made (a small file in ~/.cache/ntg1/splits)
                                 and the next build of the same regions starts with them;
                                 --fresh-splits builds without them
  progress [STATUS.json]         the state of a running (or the last) OSM build: percent, time
                                 left, memory, each stage (default: the newest build cache's
                                 progress.json under ~/.cache/ntg1/build); --watch to repeat
  regions ISO                    the 16 map regions: countries, tiles, XAC size
  subset ISO OUT REGION,... [--keep-gdb] [--keep-lit]
                                 a disc with only these regions: road data (block numbers
                                 compacted), detailed map tiles of other areas blanked, other
                                 countries cut from destination entry (ntg1/subset*.py)
  gdb ISO                        map-display DB: header and layers
  gdb ISO at LON LAT [LAYER]     cluster and tiles covering a position (layer 0 = most detailed)
  gdb ISO geojson LAYER MINLON MINLAT MAXLON MAXLAT OUT
  gdb ISO refs [SOURCE.iso] [--no-lines]
                                 desk check of the route reference tables against the disc's
                                 routing blocks (and the disc it was built from)
  gdb ISO link-refs TILE LON LAT LON LAT
                                 the table entries of the level-1 links between two points;
                                 TILE is the routing tile's code (CZ0E), not a map tile key
                                 export display elements in a rectangle as GeoJSON (never overwrites)
  lit ISO                        destination-entry index: header, schema size, block directory
  lit ISO schema                 the TTD record schema, disassembled
  lit ISO block N [COUNT]        one block: header, tokens and its first records
  lit ISO countries              countries with their names
  lit ISO country NAME [TOWN]    a country's record and towns; with TOWN its streets and house numbers
  osm-match ISO OSM.pbf TILE...  match XAC links to OSM highways; attribute bits per road class
  model ISO OSM.pbf TILE...      road model from XAC tiles and from OSM: summaries and comparison
  local-records ISO TILE...      generate the routing shortcut records of detailed tiles and
                                 compare them with the ones on the disc
  level2 ISO TILE_1...           select the level-2 network of detailed tiles (roads on best
                                 routes between tile borders) and compare with the _2 tiles
  route ISO LINKS.json [OUT.geojson] [--against ISO2 LINKS2.json]
                                 a route the original software calculated on this disc in the
                                 simulator (tools/sh/navbox.py --route FROM TO --links LINKS.json):
                                 its roads by name, the line as GeoJSON (never overwrites), and
                                 with --against where it leaves the route of another disc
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


def _progress(args: list) -> int:
    """``progress [STATUS.json] [--watch]``: a build's state from its status file."""
    import glob
    import time
    from .osm_country import BUILD_DIR
    from .progress import show
    watch = "--watch" in args
    paths = [a for a in args if a != "--watch"]
    if paths:
        path = paths[0]
        if os.path.isdir(path):
            path = os.path.join(path, "progress.json")
    else:
        found = glob.glob(os.path.join(os.path.expanduser(BUILD_DIR), "*", "progress.json"))
        if not found:
            print(f"no progress.json under {BUILD_DIR}")
            return 1
        path = max(found, key=os.path.getmtime)
    while True:
        text = show(path)
        if not watch:
            print(text)
            return 0
        print("\x1b[2J\x1b[H" + text, flush=True)
        try:
            time.sleep(10)
        except KeyboardInterrupt:
            return 0


def _final_route(path: str) -> dict:
    from .route_links import finished
    with open(path) as f:
        try:
            return finished(json.load(f))
        except ValueError as e:
            sys.exit(f"{path}: {e}")


def _route(disc, rest: list) -> int:
    from . import route_links as RL
    against = None
    if "--against" in rest:
        i = rest.index("--against")
        against, rest = rest[i + 1:i + 3], rest[:i]
        if len(against) != 2:
            sys.exit("--against needs ISO2 LINKS2.json")
    if not rest:
        print(__doc__)
        return 2
    out = rest[1] if len(rest) > 1 else None
    if out and os.path.exists(out):
        sys.exit(f"exists: {out}")
    route = _final_route(rest[0])
    links = RL.resolve(disc, route["links"])
    s = RL.summary(links)
    print(f"{route['start']} -> {route['destination']}: {s['links']} links, {s['resolved']} found on the disc, "
          f"{s['joined'] + 1 if s['resolved'] else 0} in one chain; {s['metres'] / 1000:.1f} km along the links "
          f"(the software: {route['metres'] / 1000:.1f} km); tiles {' '.join(s['tiles'])}")
    problem = s["resolved"] != s["links"] or s["joined"] != s["links"] - 1
    if problem:
        print("PROBLEM: the link numbers do not form one chain on this disc (is it the disc the route was calculated on?)")
    print("roads (stretches under 500 m are counted with the one before):")
    for r in RL.roads(links, shortest=500.0):
        print(f"  {r['at'] / 1000:7.1f} km  {r['metres'] / 1000:6.1f} km  {r['name']}")
    wrong = RL.wrong_way(links)
    print(f"links driven against their one-way bits: {len(wrong)}")
    for w in wrong:
        print(f"  {w['at'] / 1000:7.1f} km  {w['metres']:5.0f} m  {w['name']} ({w['travel']} as stored), "
              f"{w['start'][1]:.5f} N {w['start'][0]:.5f} E -> {w['end'][1]:.5f} N {w['end'][0]:.5f} E")
    features = [({"name": f"{route['start']} -> {route['destination']}", "disc": os.path.basename(disc.path)}, links)]
    if against:
        other_disc = _open(against[0])
        other_route = _final_route(against[1])
        other = RL.resolve(other_disc, other_route["links"])
        o = RL.summary(other)
        print(f"against {os.path.basename(against[0])}: {o['metres'] / 1000:.1f} km, {o['links']} links, {o['resolved']} found")
        features.append(({"name": f"{other_route['start']} -> {other_route['destination']}", "disc": os.path.basename(against[0])}, other))
        for title, a, b in (("this route away from the other", links, other), ("the other route away from this one", other, links)):
            stretches = RL.apart(a, b)
            print(f"{title} (more than 250 m, for at least 1 km): {sum(x['metres'] for x in stretches) / 1000:.1f} km in {len(stretches)} stretches")
            for x in stretches:
                print(f"  km {x['from'] / 1000:.1f} to {x['to'] / 1000:.1f} ({x['metres'] / 1000:.1f} km), "
                      f"from {x['start'][1]:.4f} N {x['start'][0]:.4f} E to {x['end'][1]:.4f} N {x['end'][0]:.4f} E: "
                      f"{', '.join(x['roads'][:8]) or '(no names)'}{' ...' if len(x['roads']) > 8 else ''}")
    if out:
        with open(out, "w") as f:
            json.dump(RL.geojson(features), f)
        print(f"wrote {out}")
    return 1 if problem else 0


def main(argv: list[str]) -> int:
    if argv[:2] == ["osm-countries", "--list"]:
        from .osm_country import COUNTRIES, extract_file, extract_url
        for c in COUNTRIES.values():
            have = all(os.path.exists(extract_file(p)) for p in c.extracts)
            print(f"{c.code}  {c.name:24s} {'have ' if have else 'need '}{' '.join(extract_url(p) for p in c.extracts)}")
        return 0
    if argv[:1] == ["progress"]:
        return _progress(argv[1:])
    if argv[:1] == ["build-native"]:
        from . import native
        print("built", native.build(verbose=True))
        print("loaded" if native.library() is not None else "NOT loaded")
        return 0
    if argv[:1] == ["build-modules"]:
        from . import compiled
        rest = argv[1:]
        if "--remove" in rest:
            print("removed" if compiled.remove() else "nothing to remove")
            return 0
        jobs = None
        if "--jobs" in rest:
            i = rest.index("--jobs")
            jobs, rest = int(rest[i + 1]), rest[:i] + rest[i + 2:]
        try:
            result = compiled.build(rest or None, jobs, report=print)
        except RuntimeError as e:
            print(e)
            return 1
        print("%d modules compiled, %d stay Python" % (sum(1 for v in result.values() if v is None),
                                                       sum(1 for v in result.values() if v is not None)))
        return 0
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
    elif command in ("osm-countries", "osm-regions"):
        from .osm_country import EXTRACT_DIR, SPLITS_DIR, WORKERS, build, region_codes
        flags = ("--no-trailing", "--no-licence-file", "--fresh-splits")
        paired = [x for x in rest if x not in flags]
        out, opts = paired[1], dict(zip(paired[2::2], paired[3::2]))
        report = {}
        if command == "osm-regions":
            regions = {int(x) for x in paired[0].split(",")}
            codes = region_codes(disc, regions)
            print(f"regions {sorted(regions)}: countries {' '.join(codes)}")
        else:
            codes = paired[0].split(",")
            regions = {int(x) for x in opts["--regions"].split(",")} if "--regions" in opts else None
        splits = [tuple(x.split(":")) for x in opts["--splits"].split(",")] if "--splits" in opts else ()
        from .osm_country import BUILD_DIR
        from .progress import Tracker
        cache = os.path.expanduser(opts.get("--cache") or os.path.join(BUILD_DIR, "-".join(dict.fromkeys(codes))))
        status = os.path.join(cache, "progress.json")
        print(f"progress: {status}  (python3 -m ntg1 progress --watch)", flush=True)
        tracker = Tracker(status_file=status, every=float(os.environ.get("NTG1_PROGRESS_EVERY", "60")))
        from .memory import watch_stacks
        watch_stacks()                  # NTG1_STACKS=<seconds>: where a silent stage is
        try:
            builder = build(disc, codes, regions, report, progress=tracker,
                            workers=int(opts.get("--workers", WORKERS)), cache=cache,
                            extracts=opts.get("--extracts", EXTRACT_DIR), splits=splits,
                            licence="--no-licence-file" not in rest,
                            remember=os.environ.get("NTG1_SPLITS_DIR") or SPLITS_DIR,
                            fresh_splits="--fresh-splits" in rest)
            tracker(f"splits {report['split_pairs']}, {report['new_border_pairs']} new border pairs, "
                    f"{sum(len(v) for v in report['extra_blocks'].values())} extra blocks")
            if report.get("left_out_members_touched"):
                tracker(f"left-out members the build touched (not written): {report['left_out_members_touched']}")
            tracker.start("write", None, f"writing {out}")
            sized = []

            def written(done, total, _):
                if not sized and total:             # the image's own size, not the source's
                    sized.append(total)
                    tracker.plan("write", total / 1e6)
                    tracker.plan("verify", total / 1e6)
                tracker.update("write", done, total)
            sha = builder.write(out, keep_trailing="--no-trailing" not in rest, progress=written)
            tracker.finish("write", f"wrote {out}  sha256 {sha}")
            tracker.start("verify", None, "reading the image back")
            check = Disc(out, require_full_integrity=False)
            check.verify_full_integrity(use_cache=False,
                                        progress=lambda done, total, _: tracker.update("verify", done, total))
            tracker.finish("verify")
            tracker.close(f"re-opened: {check.verifiedMD5Count} manifest MD5s OK, {len(check.members)} members")
            if report.get("licence_file"):
                from .odbl import SHORT
                print(f"{SHORT} (notice on the disc: {report['licence_file']})")
        except BaseException as e:
            tracker.close(f"stopped: {type(e).__name__}: {e}")
            raise
        return 0
    elif command == "regions":
        from .subset import regions
        for r, e in sorted(regions(disc).items()):
            countries = " ".join(f"{c}:{n}" for c, n in sorted(e["countries"].items()))
            print(f"{r:3d}  {e['tiles']:4d} tiles  {e['xac_bytes'] / 1e6:7.1f} MB  {countries}")
        return 0
    elif command == "subset":
        from .subset import builder as subset_builder
        out, keep = rest[0], {int(x) for x in rest[1].split(",")}
        builder, s = subset_builder(disc, keep, progress=lambda phase, i, n, name: print(f"  {phase} {i}/{n} {name}"[:78].ljust(78), end="\r"),
                                    gdb="--keep-gdb" not in rest, lit="--keep-lit" not in rest)
        print(f"\nkept {len(s.keep)} tiles, {len(s.bmap)} vector blocks (of {s.table.total}), "
              f"countries {' '.join(sorted(s.country_codes()))}")
        for k, v in s.report.items():
            print(f"  {k}: {v}")
        sha = builder.write(out, keep_trailing="--no-trailing" not in rest)
        print(f"wrote {out}  sha256 {sha}")
        check = Disc(out, require_full_integrity=False)
        check.verify_full_integrity(use_cache=False)
        print(f"re-opened: {check.verifiedMD5Count} manifest MD5s OK, {len(check.members)} members")
        return 0
    elif command == "gdb":
        return _gdb(disc, rest)
    elif command == "lit":
        return _lit(disc, rest)
    elif command == "route":
        return _route(disc, rest)
    elif command == "model":
        from .model_compare import compare
        from .model_osm import from_osm_file
        from .model_xac import from_xac
        xac, osm = from_xac(disc, rest[1:]), from_osm_file(rest[0])
        print(json.dumps({"xac": xac.summary(), "osm": osm.summary(), "compare": compare(xac, osm)}, indent=1))
        return 0
    elif command == "local-records":
        from .costs import CostTables
        from .geometry import GeometryDecoder
        from .local_records import compare
        tables = CostTables.decode(disc)
        for name in rest:
            print(name, json.dumps(compare(GeometryDecoder.decode(disc, _member(disc, name)), tables)))
        return 0
    elif command == "level2":
        from .costs import CostTables
        from .higher_levels import compare_level2
        tables = CostTables.decode(disc)
        for name in rest:
            print(name, json.dumps(compare_level2(disc, name, tables)))
        return 0
    elif command == "osm-match":
        from .osm_match import report
        from .osm_pbf import read_osm
        osm = read_osm(rest[0], ways=lambda t: "highway" in t)
        print(report(disc, osm, rest[1:]))
        return 0
    else:
        print(__doc__)
        return 2
    return 0


def _country_towns(lit, towns) -> list:
    """(name, labels, reference, (lon, lat), number of street names) of every town, in list order.

    The towns of a list and their streets are spread over all the blocks of their country,
    and one decoded block takes about 2 MB, together 6 GB for Germany. So this goes through
    the blocks in file order, does all there is to do in one and lets it go. A reference
    back to an earlier block waits for the next round."""
    from heapq import heappop, heappush
    from .lit import LitError
    from .lit_records import F_LIST, F_POSITION, iter_names

    waiting, order, now = {}, [], (0, -1)       # (round, block) -> what refers to the block
    found, count = [], {}

    def put(ref, *row):
        at = (now[0] + (ref.block < now[1]), ref.block)
        if at not in waiting:
            waiting[at] = []
            heappush(order, at)
        waiting[at].append((ref, *row))

    for i, (name, target, *_) in enumerate(iter_names(lit, towns, {})):
        put(target, (i,), name, (), ())
    while order:
        now, cache = heappop(order), {}
        for ref, key, name, labels, path in waiting[now]:       # grows on the way
            if name is None:
                count[key] = sum(1 for _ in iter_names(lit, ref, cache))
                continue
            if ref in path:
                raise LitError(f"cycle in town qualifiers at {ref}")
            hit = lit.resolve(ref, cache)
            if hit is None or hit[2] is not None or hit[1].type not in (3, 48, 50):
                raise LitError(f"expected a town or qualifier list at {ref}")
            block, town, _ = hit
            if town.type == 3:
                found.append((key, name, labels, ref, block.lonlat(town.get(F_POSITION, default=(0, 0)))))
                streets = town.get(F_LIST, 7)
                if streets:
                    put(streets, key, None, None, None)
            else:
                for i, (label, child, *_) in enumerate(iter_names(lit, ref, cache)):
                    put(child, key + (i,), name, labels + (label,), path + (ref,))
        del waiting[now]
    return [(name, labels, ref, place, count.get(key, 0))
            for key, name, labels, ref, place in sorted(found, key=lambda r: r[0])]


def _lit(disc: Disc, rest: list[str]) -> int:
    from .lit import LitError, LitFile
    from .lit_records import F_LIST, F_POSITION, F_TARGET, format_record, house_numbers, iter_names
    lit = LitFile.from_disc(disc)
    h = lit.header
    if not rest:
        print(f"LIT format {h.format_version}, header {h.header_size} B, built {h.year}: "
              f"{h.dataset!r} / {h.release!r}")
        print(f"sections {h.sections}")
        toff, tsize = lit.ttd()
        print(f"TTD schema at {toff:#x}, {tsize} B: {lit.schema().count} instructions, "
              f"{len(lit.schema().types())} structure types; "
              f"{h.block_count} blocks in {lit.directory_count} directories, entries "
              f"{h.entry_skip}+{h.offset_width}+{h.size_width} B from {h.block_directory_offset:#x}")
        lit.check_tiling()
        sizes = [s for _, s in lit.blocks()]
        print(f"blocks tile {lit.blocks()[0][0]:#x}..end of file; size {min(sizes)}..{max(sizes)} B")
        return 0
    if rest[0] == "schema":
        print("\n".join(lit.schema().disassemble()))
        return 0
    if rest[0] == "block":
        n = int(rest[1])
        count = int(rest[2]) if len(rest) > 2 else 30
        off, size = lit.blocks()[n]
        block = lit.decode_block(n)
        lon, lat = block.lonlat((0, 0))
        print(f"block {n} at {off:#x}, {size} B: {block.entry_count} entries, {len(block.records)} records, "
              f"coordinates {block.coord_bits} bits << {block.shift} from ({block.x0}, {block.y0}) "
              f"= {lon:.5f}, {lat:.5f}")
        print(f"{len(block.tokens.codes)} tokens: " + " | ".join(block.tokens.strings().values()))
        for record in block.records[:count]:
            print("\n".join(format_record(block, record)))
        return 0
    if rest[0] in ("countries", "country"):
        cache: dict = {}
        root = lit.decode_block(0).records[0]
        want = rest[1].upper() if len(rest) > 1 else None
        seen: dict = {}
        for i in range(len(root.items)):                 # one country-name list per language
            for name, target, *_ in iter_names(lit, root.get(F_TARGET, 2, item=i), cache):
                seen.setdefault(target, []).append(name)
        if want is None:
            for target, names in sorted(seen.items(), key=lambda kv: kv[1][0]):
                print(f"{target}: " + ", ".join(sorted(set(names))[:6]))
            return 0
        target = next((t for t, names in seen.items() if want in names), None)
        if target is None:
            print(f"no country named {want!r}", file=sys.stderr)
            return 1
        hit = lit.resolve(target, cache)
        if hit is None:
            raise LitError(f"missing country record at {target}")
        block, country, _ = hit
        print("\n".join(format_record(block, country)))
        town_filter = rest[2].upper() if len(rest) > 2 else None
        if town_filter is None:
            for name, labels, tref, (lon, lat), n in _country_towns(lit, country.get(F_LIST, 4)):
                if labels:
                    name += " (" + ", ".join(labels) + ")"
                print(f"  {name}: {tref}, {lon:.5f} {lat:.5f}, {n} street names")
            return 0

        def towns(ref, qualifiers=(), path=()):
            if ref in path:
                raise LitError(f"cycle in town qualifiers at {ref}")
            hit = lit.resolve(ref, cache)
            if hit is None or hit[2] is not None or hit[1].type not in (3, 48, 50):
                raise LitError(f"expected a town or qualifier list at {ref}")
            tb, town, _ = hit
            if town.type in (48, 50):
                for label, child, *_ in iter_names(lit, ref, cache):
                    yield from towns(child, qualifiers + (label,), path + (ref,))
            else:
                yield qualifiers, ref, tb, town

        def matches():
            for name, tref, *_ in iter_names(lit, country.get(F_LIST, 4), cache):
                if name == town_filter:
                    for labels, ref, _, town in towns(tref):
                        yield name, labels, ref, town

        for name, labels, tref, town in matches():
            if labels:
                print(f"  {name} ({', '.join(labels)}): {tref}")
            for sname, sref, *_ in iter_names(lit, town.get(F_LIST, 7), cache):
                hit = lit.resolve(sref, cache)
                if hit is None or hit[2] is not None:
                    raise LitError(f"missing street record at {sref}")
                sb, street, _ = hit
                line = f"  {sname}: {sref} type {street.type}"
                if street.get(F_POSITION):
                    lon, lat = sb.lonlat(street.get(F_POSITION))
                    line += f", {lon:.5f} {lat:.5f}"
                numbers = street.get(52)
                if numbers is not None:
                    ranges = house_numbers(numbers)
                    line += ", numbers " + " ".join(
                        str(a) if a == b else f"{a}-{b}" + ("" if step == 1 else "/2") for a, b, step in ranges)
                print(line)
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
    if rest[0] == "link-refs":
        # gdb DISC link-refs TILE LON LAT LON LAT: the table entries of the links between two points
        from . import gdb_refs
        if len(rest) != 6:
            print("usage: gdb ISO link-refs TILE LON LAT LON LAT  (TILE: a routing tile's code, such as CZ0E)", file=sys.stderr)
            return 2
        lon1, lat1, lon2, lat2 = (float(v) for v in rest[2:6])
        try:
            found = gdb_refs.link_report(disc, rest[1], (round(lon1 * 72000), round(lat1 / 0.000009)),
                                         (round(lon2 * 72000), round(lat2 / 0.000009)))
        except gdb_refs.GdbError as e:
            print("link-refs: %s" % e, file=sys.stderr)
            return 2
        for link in found:
            print("link block %d offset %d, %s -> %s" % (link["block"], link["offset"], link["from"], link["to"]))
            for layer, refs in enumerate(link["layers"]):
                if not refs:
                    print("  layer %d: no entry" % layer)
                for key, element, first, last, points in refs:
                    line = "not on the map" if points is None else " ".join("%.5f,%.5f" % (y * 0.000009, x / 72000) for x, y in points)
                    print("  layer %d: tile %08x element %d points %d to %s: %s" % (
                        layer, key, element, first, "the end" if last is None else last, line))
        print("%d links" % len(found))
        return 0
    if rest[0] == "refs":
        # the route reference tables against the disc's routing blocks (and the disc it was built from)
        from . import gdb_refs
        source = Disc(rest[1], require_full_integrity=False) if len(rest) > 1 and not rest[1].startswith("--") else None
        res = gdb_refs.check(disc, source, lines="--no-lines" not in rest,
                             progress=lambda i, n, name: print(f"  {i}/{n} {name}".ljust(40), end="\r", file=sys.stderr))
        problems = res.pop("problems")
        print(json.dumps(res, indent=1))
        for line in problems:
            print("PROBLEM:", line)
        print("route reference tables: " + ("OK" if not problems else "%d problems (first 50 shown)" % len(problems)))
        return 1 if problems else 0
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
