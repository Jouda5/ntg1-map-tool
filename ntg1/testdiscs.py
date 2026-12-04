"""Hardware test discs for ROADMAP M1c, generated on demand from the source ISO.

    python3 -m ntg1 testdisc SOURCE.iso KIND OUT.iso

Kinds (all keep the software and GPS archives byte-identical):

  copy        unchanged rebuild of the source (must equal it; sanity check)
  rename      Vatican street "CENTRO DEL BOSCO, VIALE" -> "... VIALE EXTENSION"
              (needs the member from the legacy rename image under outputs/)
  rename-lit  the rename disc plus the same rename in the destination-entry
              index (LIT): the town's and the postcode area's street lists
  rename-all  rename-lit plus the map label in the display database (GDB):
              "VIALE CENTRO DEL BOSCO" -> "VIALE CENTRO DEL BOSCO EXTENSION"
  gdb-monaco      Monaco's map roads (GDB, most detailed layer) generated from the
                  disc's own road data (XAC tile ED722_MO00_1) by ntg1/gdb_generate.py
  gdb-monaco-osm  the same from OpenStreetMap
                  (~/.cache/ntg1/osm/monaco-latest.osm.pbf, ODbL)
  monaco-osm      gdb-monaco-osm plus Monaco's destination-entry streets (LIT)
                  updated from OpenStreetMap: new streets added, positions,
                  house numbers and crossings updated (ntg1/lit_country.py)
  relayout-monaco  Monaco's detailed road tile laid out again: every node and link
                  after the first group of each block gets a new address, with the
                  same roads, attributes and routing records; every reference follows
                  (names, house numbers, POIs, the level-2 tile, the French neighbour's
                  border nodes, global POIs, ED722.xah). Tests that no reference to
                  road addresses is missing (ntg1/xac_relayout.py)
  monaco-osm-routing  monaco-osm plus Monaco's routing data from OpenStreetMap: the road
                  tile (roads, attributes, routing records, street-name links, house
                  numbers and POIs moved to the new roads), its level-2 tile, the French
                  neighbour's border nodes, global POIs and ED722.xah (ntg1/osm_xac.py)
  luxembourg-osm-routing  the routing data of a whole country from OpenStreetMap
                  (~/.cache/ntg1/osm/luxembourg-latest.osm.pbf): Luxembourg's three road
                  tiles built together with their levels 2-4, new border nodes where a road
                  crosses between them at a new place, and the block numbers of the whole
                  disc moved up behind the tiles that grew (ntg1/osm_xac.build_group,
                  ntg1/subset.py). Map (GDB) and destination entry (LIT) are the original's
  added-tile  one tile more than the original has: a tile without roads (code ZZ00,
              number 2905) in Luxembourg's region and country, in the form the disc's own
              25 empty tiles have. Tile table, group and neighbour tables, containers and
              two new members; nothing else changes (ntg1/tile_add.py)
  luxembourg-osm  a whole country from OpenStreetMap in all three databases. Routing: as
                  luxembourg-osm-routing, and with the service roads and paved tracks that
                  one leaves out; the two large tiles LU00 and LU02 are split for them (new
                  tiles ZZ00 and ZZ01, ntg1/tile_split.split_tiles). Map and destination
                  entry from the same roads: the road lines of map layers 0-4 (GDB) and the
                  streets, house numbers and crossings of destination entry (LIT, 24 blocks
                  updated in place); docs/GDB-LIT.md "A country's roads", docs/LIT.md "A
                  country in many blocks"
  czechia-osm  a large country from OpenStreetMap in all three databases, as luxembourg-osm:
              Czechia's 66 routing tiles (~/.cache/ntg1/osm/czech-republic-latest.osm.pbf)
              built together in worker processes, each tile's work kept in
              ~/.cache/ntg1/build/czechia; map layers 0-4 and destination entry from the
              same roads (docs/CZECHIA.md)
  luxembourg-split  luxembourg-osm-routing at full shape detail (2 m), which needs more
              blocks than a tile can have: Luxembourg's main tile LU00 is split in two along
              a north-south line, the eastern half as a new tile ZZ00 (number 2905). New
              border nodes between the halves at every routing level; each half has its
              own street names, house numbers and POIs; the cell rasters (ED722.ras), the
              neighbour table and the place index follow (ntg1/tile_split.py, docs/TILES.md)
  bad-crc     the rename disc with the stored CRC of ED722_VA01_1.xac inverted
  bad-md5     the rename disc with the manifest MD5 of its XAC archive inverted
  missing-tile     ED722_VA01_1.xac (detailed Vatican tile) removed from its archive (M6b)
  missing-country  all four ED722_VA* tiles removed (M6b)

Only use them after the M1a/M1b checks in docs/ROADMAP.md.
"""
from __future__ import annotations

import os

from . import fldb
from .build import DiscBuilder
from .core import Disc

RENAME_ISO = "outputs/restricted-rename-2026-10-27/mbndvdca-entg1v19_vatican_rename.iso"
RENAME_MEMBER = "ED722_VA01_1.xac"
KINDS = ("copy", "rename", "rename-lit", "rename-all", "gdb-monaco", "gdb-monaco-osm", "monaco-osm",
         "relayout-monaco", "monaco-osm-routing", "luxembourg-osm-routing", "luxembourg-osm", "added-tile", "luxembourg-split", "czechia-osm",
         "bad-crc", "bad-md5",
         "missing-tile",
         "missing-country")
CZECH_OSM = "~/.cache/ntg1/osm/czech-republic-latest.osm.pbf"
CZECH_CACHE = "~/.cache/ntg1/build/czechia"                # per-tile work kept between builds
CZECH_SPLITS = ()                                           # (parent code, new code): none needed so far
BUILD_WORKERS = min(6, os.cpu_count() or 1)                 # about 5 GB each for the densest tiles
LUXEMBOURG_OSM = "~/.cache/ntg1/osm/luxembourg-latest.osm.pbf"
LUXEMBOURG_TILES = ("ED722_LU00", "ED722_LU01", "ED722_LU02")
LUXEMBOURG_LEFT_OUT = {"service", "track", "pedestrian"}    # driveways, field tracks, pedestrian streets
LUXEMBOURG_SIMPLIFY_M = 3.0                                 # LU00 needs more than 34 blocks at 2 m
LUXEMBOURG_SPLITS = (("LU00", "ZZ00"), ("LU02", "ZZ01"))    # with service roads and paved tracks: 53 and 36 blocks
MONACO_BOX = (round(7.405 * 72000), round(43.723 / 0.000009), round(7.440 * 72000), round(43.752 / 0.000009))
MONACO_OSM = "~/.cache/ntg1/osm/monaco-latest.osm.pbf"
GDB_MEMBER = "ED722_15_v32a.gdb"
OLD_LABEL, NEW_LABEL = "VIALE CENTRO DEL BOSCO", "VIALE CENTRO DEL BOSCO EXTENSION"
VATICAN_GARDENS = (round(12.4493 * 72000), round(41.9038 / 0.000009))
LIT_MEMBER = "ED722a.LIT"
VATICAN_LIT_BLOCK = 20265
OLD_NAME, NEW_NAME = "CENTRO DEL BOSCO, VIALE", "CENTRO DEL BOSCO, VIALE EXTENSION"
VATICAN_TILES = ("ED722_VA00_1.xac", "ED722_VA00_2.xac", "ED722_VA01_1.xac", "ED722_VA01_2.xac")


def _rename_member(repo_root: str) -> bytes:
    path = os.path.join(repo_root, RENAME_ISO)
    disc = Disc(path, require_full_integrity=False)
    m = next(x for x in disc.members if x.name == RENAME_MEMBER)
    return disc.read(m.offset, m.size)


def renamed_lit(source: Disc) -> bytes:
    """The source LIT with the Vatican street renamed in its block (both name lists)."""
    from .lit import LitFile
    from .lit_writer import encode_block, rename, replace_blocks
    lit = LitFile.from_disc(source)
    block = lit.decode_block(VATICAN_LIT_BLOCK)
    if rename(block, OLD_NAME, NEW_NAME) != 2:
        raise ValueError("expected the Vatican street in two LIT name lists")
    return replace_blocks(lit, {VATICAN_LIT_BLOCK: encode_block(lit.schema(), block)})


def renamed_gdb(source: Disc) -> bytes:
    """The source GDB with the Vatican street's map label renamed (most detailed layer)."""
    from .gdb import GdbFile
    from .gdb_writer import build_gdb, rename_labels
    gdb = GdbFile.from_disc(source)
    x, y = VATICAN_GARDENS
    replace = rename_labels(gdb, 0, (x - 2000, y - 2000, x + 2000, y + 2000), OLD_LABEL, NEW_LABEL)
    if len(replace) != 1:
        raise ValueError(f"expected the label in one tile, found {len(replace)}")
    return b"".join(build_gdb(gdb, replace))


def monaco_gdb(source: Disc, from_osm: bool) -> bytes:
    """The source GDB with Monaco's most detailed road layer generated from a road model."""
    from .gdb import GdbFile
    from .gdb_generate import regenerate_area
    from .gdb_writer import build_gdb
    if from_osm:
        from .model_osm import from_osm_file
        model = from_osm_file(os.path.expanduser(MONACO_OSM))
    else:
        from .model_xac import from_xac
        model = from_xac(source, ["ED722_MO00_1.xac"])
    gdb = GdbFile.from_disc(source)
    replace = regenerate_area(gdb, 0, MONACO_BOX, model.merge_chains())
    if not replace:
        raise ValueError("no Monaco tiles changed")
    return b"".join(build_gdb(gdb, replace))


MONACO_LIT_BLOCK = 12916


def _lit_from_iso(path: str):
    from .lit import LitFile
    return LitFile.from_disc(Disc(path, require_full_integrity=False))


def monaco_lit(source: Disc) -> bytes:
    """The source LIT with Monaco's streets updated from OpenStreetMap."""
    import functools
    from .lit import LitFile
    from .lit_country import default_index_cache, incoming_index, rebuild_country
    from .lit_writer import replace_blocks
    from .model_osm import from_osm_file
    lit = LitFile.from_disc(source)
    incoming = incoming_index(functools.partial(_lit_from_iso, source.path), cache=default_index_cache(lit))
    model = from_osm_file(os.path.expanduser(MONACO_OSM))
    blocks, _ = rebuild_country(lit, MONACO_LIT_BLOCK, model, incoming)
    return replace_blocks(lit, blocks)


def monaco_routing(source: Disc) -> dict:
    """New bytes of the members that make Monaco's routing data come from OSM."""
    from .osm_pbf import read_osm
    from .osm_xac import build, tile_sides
    osm = read_osm(os.path.expanduser(MONACO_OSM), ways=lambda t: "highway" in t or "addr:housenumber" in t,
                   relations=lambda t: t.get("type") == "restriction",
                   node_tags=lambda t: "addr:housenumber" in t)
    return build(source, "ED722_MO00", osm, tile_sides(source, "ED722_MO00"))


def road_extract(path: str):
    """Roads, addresses and turn restrictions of an OSM extract. A large extract is read
    once (minutes) and kept pickled beside it (half a minute to load)."""
    import pickle
    from .osm_pbf import read_osm
    path = os.path.expanduser(path)
    kept = path + ".roads.pkl"
    large = os.path.getsize(path) > 200 << 20
    if large and os.path.exists(kept) and os.path.getmtime(kept) > os.path.getmtime(path):
        with open(kept, "rb") as f:
            return pickle.load(f)
    osm = read_osm(path, ways=lambda t: "highway" in t or "addr:housenumber" in t,
                   relations=lambda t: t.get("type") == "restriction",
                   node_tags=lambda t: "addr:housenumber" in t)
    if large:
        with open(kept + ".new", "wb") as f:
            pickle.dump(osm, f, protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(kept + ".new", kept)
    return osm


def luxembourg_extract():
    return road_extract(LUXEMBOURG_OSM)


def luxembourg_routing(source: Disc, report=None, progress=None, osm=None) -> tuple:
    """(new bytes of the members that make Luxembourg's routing data come from OSM, the
    spare block numbers its tiles took): for ``subset.builder(replaced=…, extra=…)``."""
    from .osm_tile import VEHICLE
    from .osm_xac import build_group
    from .subset import spare_blocks, tile_table
    osm = osm or luxembourg_extract()
    report = report if report is not None else {}
    members = build_group(source, list(LUXEMBOURG_TILES), osm, include=VEHICLE - LUXEMBOURG_LEFT_OUT,
                          simplify_m=LUXEMBOURG_SIMPLIFY_M, report=report, spare=spare_blocks(tile_table(source)),
                          progress=progress)
    return members, report["extra_blocks"]


def luxembourg_selection(tags: dict) -> bool:
    """The roads of the ``luxembourg-osm`` disc: the street network, service roads other
    than parking aisles and driveways, and paved tracks."""
    from .osm_tile import VEHICLE, minor_roads
    return tags.get("highway") in VEHICLE - LUXEMBOURG_LEFT_OUT or minor_roads(tags)


def luxembourg_with_minor_roads(source: Disc, report: dict, progress=None, osm=None) -> tuple:
    """(replaced members, added members, extra block numbers) for ``subset.builder``:
    Luxembourg's routing data with service roads and paved tracks, the two large tiles
    split in two each."""
    from .tile_split import split_tiles
    return split_tiles(source, list(LUXEMBOURG_SPLITS), osm or luxembourg_extract(), include=luxembourg_selection,
                       simplify_m=LUXEMBOURG_SIMPLIFY_M, with_tiles=["ED722_LU01"], report=report, progress=progress)


def luxembourg_map_and_entry(source: Disc, report: dict, osm, progress=None, include=None) -> dict:
    """The GDB and the LIT with Luxembourg's roads from a build report (``build_group``'s,
    also through ``split_tiles``): the map's road layers 0-4 and the streets of
    destination entry. ``include``: the selection the tiles were built with."""
    return country_map_and_entry(source, report, osm, "LUXEMBOURG", progress, include)


def czech_tiles(source: Disc) -> list:
    """Czechia's 66 routing tiles (ED722_CZ00 to ED722_CZ1T)."""
    return sorted(m.name[:-6] for m in source.members if m.name.startswith("ED722_CZ") and m.name.endswith("_1.xac"))


def czechia_routing(source: Disc, report: dict, progress=None, workers: int = BUILD_WORKERS) -> tuple:
    """(replaced members, added members, extra block numbers) for ``subset.builder``:
    Czechia's routing data from OSM with the roads of ``luxembourg_selection``, its 66
    tiles built together in ``workers`` processes, the work of each tile kept in
    ``CZECH_CACHE``; the tiles of ``CZECH_SPLITS`` split in two."""
    from .osm_xac import build_group, write_clips
    from .subset import spare_blocks, tile_table
    from .tile_split import split_tiles
    cache = os.path.expanduser(CZECH_CACHE)
    tiles = czech_tiles(source)
    options = dict(include=luxembourg_selection, simplify_m=LUXEMBOURG_SIMPLIFY_M, report=report, progress=progress,
                   workers=workers, cache=cache)
    if CZECH_SPLITS:
        parents = {"ED722_" + p for p, _ in CZECH_SPLITS}
        return split_tiles(source, list(CZECH_SPLITS), road_extract(CZECH_OSM),
                           with_tiles=[t for t in tiles if t not in parents], **options)
    # the tiles' parts of the extract, cut in a process of their own: a process that has
    # held the whole extract keeps its memory, and the workers would share less
    directory = os.path.join(cache, "clips")
    clips = {t: os.path.join(directory, "%s.osm.pkl" % t) for t in tiles}
    extract = os.path.expanduser(CZECH_OSM)
    if not all(os.path.exists(p) and os.path.getmtime(p) > os.path.getmtime(extract) for p in clips.values()):
        import multiprocessing
        child = multiprocessing.get_context("fork").Process(
            target=lambda: write_clips(source, tiles, road_extract(CZECH_OSM), directory))
        child.start()
        child.join()
        if child.exitcode != 0:
            raise RuntimeError("cutting the extract into the tiles' parts failed")
    members = build_group(source, tiles, None, spare=spare_blocks(tile_table(source)), clips=clips, **options)
    return members, {}, report["extra_blocks"]


def country_map_and_entry(source: Disc, report: dict, osm, country: str, progress=None, include=None) -> dict:
    """The GDB and the LIT with a country's roads from a build report: see
    ``luxembourg_map_and_entry``; ``country`` as the LIT names it."""
    import functools
    from .gdb import GdbFile
    from .gdb_country import gdb_for_tiles
    from .gdb_writer import build_gdb
    from .lit import LitFile
    from .lit_country import default_index_cache, incoming_index
    from .lit_update import lit_for_tiles
    from .lit_writer import replace_blocks
    gdb = GdbFile.from_disc(source)
    tiles = gdb_for_tiles(gdb, report, osm, progress, include)
    lit = LitFile.from_disc(source)
    incoming = incoming_index(functools.partial(_lit_from_iso, source.path), cache=default_index_cache(lit))
    blocks = lit_for_tiles(lit, country, report, osm, incoming)
    if progress:
        progress("destination entry: %s" % {k: v for k, v in report["entry"].items() if k != "renumbered"})
    return {GDB_MEMBER: b"".join(build_gdb(gdb, tiles)), LIT_MEMBER: replace_blocks(lit, blocks)}


def relayout_monaco(source: Disc) -> dict:
    """New bytes of every member touched by relaying out Monaco's detailed tile."""
    from .xac_relayout import relayout_members
    global_pois = [m.name for m in source.members if m.name.endswith(".poi")]
    return relayout_members(source, "ED722_MO00", extra_members=global_pois)


def builder(source: Disc, kind: str, repo_root: str = ".") -> DiscBuilder:
    if kind not in KINDS:
        raise ValueError(f"unknown test disc kind {kind!r}; choose from {', '.join(KINDS)}")
    b = DiscBuilder(source)
    if kind == "copy":
        return b
    if kind in ("gdb-monaco", "gdb-monaco-osm", "monaco-osm", "monaco-osm-routing"):
        b.replace_member(GDB_MEMBER, monaco_gdb(source, kind != "gdb-monaco"))
        if kind in ("monaco-osm", "monaco-osm-routing"):
            b.replace_member(LIT_MEMBER, monaco_lit(source))
        if kind == "monaco-osm-routing":
            for name, data in monaco_routing(source).items():
                b.replace_member(name, data)
        return b
    if kind == "added-tile":
        from .tile_add import add_empty_tile
        replaced, added = add_empty_tile(source, "ZZ00", "LU00")
        for name, data in replaced.items():
            b.replace_member(name, data)
        for name, (data, beside) in added.items():
            b.add_member(name, data, beside)
        return b
    if kind == "luxembourg-split":
        from .osm_pbf import read_osm
        from .osm_tile import VEHICLE
        from .subset import builder as renumbered
        from .tile_split import split
        osm = read_osm(os.path.expanduser(LUXEMBOURG_OSM), ways=lambda t: "highway" in t or "addr:housenumber" in t,
                       relations=lambda t: t.get("type") == "restriction",
                       node_tags=lambda t: "addr:housenumber" in t)
        replaced, added, extra = split(source, "LU00", "ZZ00", osm, include=VEHICLE - LUXEMBOURG_LEFT_OUT, simplify_m=2.0,
                                       with_tiles=[t for t in LUXEMBOURG_TILES if t != "ED722_LU00"], progress=print)
        return renumbered(source, None, replaced=replaced, extra=extra, added=added)[0]
    if kind == "luxembourg-osm-routing":
        from .subset import builder as renumbered
        members, extra = luxembourg_routing(source, progress=print)
        return renumbered(source, None, replaced=members, extra=extra)[0]
    if kind == "luxembourg-osm":
        from .subset import builder as renumbered
        osm, report = luxembourg_extract(), {}
        replaced, added, extra = luxembourg_with_minor_roads(source, report, progress=print, osm=osm)
        b = renumbered(source, None, replaced=replaced, extra=extra, added=added)[0]
        for name, data in luxembourg_map_and_entry(source, report, osm, print, luxembourg_selection).items():
            b.replace_member(name, data)
        return b
    if kind == "czechia-osm":
        from .subset import builder as renumbered
        report = {}
        replaced, added, extra = czechia_routing(source, report, progress=print)
        b = renumbered(source, None, replaced=replaced, extra=extra, added=added)[0]
        for name, data in country_map_and_entry(source, report, road_extract(CZECH_OSM), "CZECH REPUBLIC", print,
                                                luxembourg_selection).items():
            b.replace_member(name, data)
        return b
    if kind == "relayout-monaco":
        for name, data in relayout_monaco(source).items():
            b.replace_member(name, data)
        return b
    if kind == "missing-tile":
        b.remove_member(RENAME_MEMBER)
        return b
    if kind == "missing-country":
        for name in VATICAN_TILES:
            b.remove_member(name)
        return b
    b.replace_member(RENAME_MEMBER, _rename_member(repo_root))
    if kind in ("rename-lit", "rename-all"):
        b.replace_member(LIT_MEMBER, renamed_lit(source))
        if kind == "rename-all":
            b.replace_member(GDB_MEMBER, renamed_gdb(source))
        return b
    container = b.container_of(RENAME_MEMBER)
    if kind == "bad-crc":
        archive = b.archive(container)
        member = next(m for m in archive.members if m.name == RENAME_MEMBER)
        member.crc = member.compute_crc() ^ 0xFFFFFFFF
    elif kind == "bad-md5":
        good = b._archive_md5(container)
        b._md5_cache[container] = "%032x" % (int(good, 16) ^ (2**128 - 1))
    return b
