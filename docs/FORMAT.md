# NTG1 disc format: overview

This is the single entry point to what is known about the format. Details,
evidence and edge cases are in the topic notes under [archive/](archive/),
linked below. Those notes were written by the previous agent as a research
diary: their "next step" paragraphs are stale, but the format findings stand.
Integer offsets are file offsets unless marked otherwise. Observations come
from V19 (ED722) unless marked otherwise.

## 1. ISO image

- ISO9660 primary volume descriptor at sector 16 and Joliet at 17. One flat
  root directory; both namespaces point to the same 10 file extents.
- The V19 image is one 2,048-byte sector longer than the declared volume. That
  sector is all zeros and V16 has none, so it's a dump artefact that a builder
  can omit. The volume was built with mkisofs (system ID `Win32`, volume ID
  `CDROM`).
- Files (V19):

| File | Size | Content |
|---|---:|---|
| `W211_High_ECE_E10-40_3067_kN172_18014.md5` | 471 B | Vendor MD5 manifest for the 9 payload files |
| `E10-40_3067_EU.DB` | 5.8 MB | Navigation software (4 packages `B0030671x/9x.XBD/XB1D`) |
| `GPS222.DB`, `GPS7_A412.DB` | ~0.2 MB each | GPS module firmware |
| `SDB_1873b.DB` | 10.4 MB | Voice prompts (`*.SM5`) |
| `kN172EUx13_0/1/2.db_XAC` | 1.18 GB / 1.14 GB / 133 MB | Map tiles and indexes (5,810 `.xac`, `.xah`, `.ort`, `.plz`, `.poi`, `.b`, `.v`, `.tlt`, `.ras`) |
| `kN172EUx13G32a.DB_GDB` | 1.41 GB | `ED722_15_v32a.gdb`, the **map-display** database (see §8) |
| `kN172EUx13La.DB_LIT` | 797 MB | `ED722a.LIT`, the **destination-entry** location index (see §8) |

Notes: [REA-IMAGE-LAYOUT](archive/REA-IMAGE-LAYOUT.md),
[V16-RELEASE-COMPARISON](archive/V16-RELEASE-COMPARISON.md),
[COVERAGE](archive/COVERAGE.md).

## 2. FLDB archive (every `.DB*` file)

Little-endian header: +0 member-table offset (`0x220`), +4 = 1, +8 creation
time (Unix seconds), +12 member count, +16 record size (36), +20 ASCII `FLDB`,
+32 optional `!dbinfo0001` text. In the software archive that text carries the
disc identity (`cdtype navcd`, `cdlabel E10-40_3067_EU`, `cdtitle BR211H V3067 Q3…`,
`model dc211high`). In the XAC archives it reads `skip_db update`,
`PPD XACDB=ED722.db`, `DB=n/3`.

**The creation time is the archive's ID for the unit.** The CD manager
prints it as `label '', ID 5A3A3D0F, 2840 files` and keeps its table of an
archive's members (offsets, sizes, CRCs) in memory that survives disc
changes, warm restarts and a short battery disconnect. A disc whose
archives carry the same IDs and member counts as the disc before is taken
for that disc: no "loading navigation data", and members are read at the
old disc's offsets (`czechia-osm` v7 after v6, Dec 14: the old map for a
second, then "can't read DVD"). So `DiscBuilder` gives every archive whose
member directory differs from the source's a new time
(`fldb.directory_stamp`: the source's plus 1 to 2^24 s from a hash of the
new directory; same content, same time). The software and GPS archives
never change, so they keep theirs.

Member record (36 B): +0 payload offset (relative to the archive), +4 length,
+8 24-byte NUL-terminated name, +32 **member CRC** (little-endian).

Payloads follow in directory order. The first starts at the next 2,048-byte
boundary after the table, and each following one at the next boundary after the
previous payload. The archive ends at the boundary after the last payload, and
all padding is zero. `ntg1/fldb.py` writes exactly this layout, and unchanged
archives rebuild byte-identical.

**Member CRC** (`memblk_calc_crc` in the firmware; `ntg1/fldb_crc.py`):

```
v = 0
for each big-endian u32 word w of the payload (length rounded up to 4,
                                               using the real padding bytes):
    carry = v & 0x80000000
    v = (v << 1) & 0xffffffff
    if carry: v ^= 0x04C11DB7
    v = (v + 0xC7 + w) & 0xffffffff
store v little-endian at record +32
```

The manifest `.md5` lists the MD5 of each whole payload file.
Notes: [REA-MEMBER-CRC](archive/REA-MEMBER-CRC.md),
[REA-FLDB-DIRECTORY](archive/REA-FLDB-DIRECTORY.md),
[REA-FLDB-MEMBER-IO](archive/REA-FLDB-MEMBER-IO.md).

## 3. Sections

Most map members are a chain of `[16-byte ASCII label][u32 BE length][payload]`.
The next section starts at `+20+length`, and the chain covers the member
exactly. A BE u16 at the start of the payload behaves like a version number.

| Member | Sections (in order) |
|---|---|
| detailed tile `ED722_xxxx_1.xac` | `XAC HEADER`, `ZF-NAMEN`, `VEKTORBLOCK`×n, `ZE-NAMEN`, `ZE-NAMEN-MMI`, `HAUSNUMMERN`, `LOCAL POIS`, `RASTERINFOS` |
| sparse tile `ED722_xxxx_2.xac` | `XAC HEADER`, `ZF-NAMEN`, `VEKTORBLOCK`, `LAYER 1 VERWEISE` |
| `ED722.xah` (global) | `XACDB HEADER`, `ATTRIBUTE`, `ZF-TOKEN`, `ZF-LTMAP`, `ETA-KOSTEN`, `MAJOR ROAD`, `BUILD INFOS`, `XAC-STRUKTUR` (+ L1–L4), `FE GRUPPEN`, `L3 GRUPPEN`, `FE_MIX_INFO`, `NACHBARN`, `VIA-LISTE`, `L4 LOAD TABLE` |
| `ED722_n_3/4.b` | `VERYSMART XAC HD`, then repeated `SMART XAC HEADER` + `VEKTORBLOCK` + `ZF-NAMEN` (higher network levels) |
| `ED722_n_3/4.v` | `VERYSMART XAC HD`, then repeated `SMART XAC HEADER` + `LAYER 1 VERWEISE` |
| `ED722_n.ort` / `.plz` / `.poi` | `ORTSNAMEN` / `GR POSTLEITZAHL` / `GLOBAL POIS` |

There are 16 `.ort`/`.plz`/`.poi`, 33 `.b` and 32 `.v` members. Tile codes such
as `MO00` (Monaco), `VA01` (Vatican), `CZ00` and `DE28` group tiles by
country. The `n` of the per-region members is one of **16 regions** (0 France,
1 Belgium, … 14 Germany, 15 Italy/Greece; table in [SUBSETS.md](SUBSETS.md));
every tile belongs to exactly one. `ED722_4.b` holds every tile's level-4
unit. Vector blocks carry global u16 numbers, running tile by tile without
gaps; `XACDB HEADER` holds the total (64,729) and the tile count (2,905).

`XACDB HEADER` (framed offsets) also holds the **largest counts on the
disc** (found Dec 2 by comparing with every tile and region; what the unit
does with them is not known, sizing its buffers is the likely use):

| At | Value | What |
|---|---|---|
| +72 | 2,905 | tiles |
| +76 | 64,729 | vector blocks |
| +80 | 16 | regions |
| +120 | 6,385 | most `ZF-NAMEN` names of a tile (tile header +140) |
| +132 | 13,411 | most street names of a tile (`ZE-NAMEN`, tile header +144) |
| +140 | 28,198 | most `LOCAL POIS` of a tile (tile header +152) |
| +144 | 79,988 | most `ORTSNAMEN` of a region |
| +156 | 3,702 | most `GLOBAL POIS` of a region |

There is no such field for the nodes, links or blocks of a tile (largest
tile: 34 blocks) or for house numbers. +136 is 0 and probably counts
`GR POSTLEITZAHL`, which is empty on this disc.

**Database stamp.** `XACDB HEADER` +0x28 (file offset) holds a 14-digit
time, `20171202204257` on V19, followed by two zero bytes and the database
name (`ED722`) at +0x38. The GDB carries a copy of the same 16 bytes plus
the name near its start (V19: +0xef). The firmware treats these 16 bytes
as the database's identity: it compares them (16-byte `memcmp`) before it
reuses data it keeps in memory that survives a disc change and a restart
(the level-4 load check in `dbm_layer234.c`, a distance cache), and the
database manager keeps the map tiles it has loaded in that memory (17 MB).
A disc with other tiles but the same stamp can therefore be routed on the
previous disc's tiles (found Dec 14 in the simulator; see
[HARDWARE-TESTS.md](HARDWARE-TESTS.md), v7b). The builder writes a new
stamp into `ED722.xah` and the GDB whenever any map archive's member
directory differs from the source's: the source's time plus 1 s to
2^24 s, taken from a hash of the directories, so the same build always
gets the same stamp (`DiscBuilder.keep_database_stamp` turns it off).
Tiles have their own `XAC HEADER` times and the LIT its own time; those
are left as they are.

## 4. XAC header and coordinates

- The version-9 XAC header has `ED722` at bytes 28–32 and the tile extents at
  84–96 (signed native minX/minY/maxX/maxY). The extents can overlap and are
  not the actual tile borders.
- Header words +140/+144/+148 mirror the framed +36 words of
  `ZF-NAMEN`/`ZE-NAMEN`/`HAUSNUMMERN`, +152 the POI count (framed +24 of
  `LOCAL POIS`).
- Coordinates are native integers. ED722 projection:
  `lon = x / 72000`, `lat = y × 0.000009` (WGS84 degrees). Confirmed in the
  nav box software (Dec 14 2026): the NMEA handlers (GPRMC 0c3a4ff0, GPGGA
  0c3a5598) keep the GPS fix as truncated WGS84 microdegrees, and the unit
  converter (0c1e8aae–0c1e8ffc) turns them into native units with
  `x = (int)(lon_µdeg × 0.072)`, `y = (int)(lat_µdeg × 1/9)` (doubles at
  0c1e8e68 and 0c1e8e70; the reverse factors 13.8889 and 9.0). The two
  truncations put the car up to about 1 m south (0.5 m on average) on every
  disc. Measured over ~14,000 road points per tile, V19's roads lie within
  0.1–0.3 m of OSM's in Czechia and Luxembourg, and our OSM discs within
  0.0 m, so a car position several metres off is the unit's own (GPS, dead
  reckoning, map matching), not the map data.

Notes: [FORMAT-NOTES](archive/FORMAT-NOTES.md),
[MIX-MEMBER-NODE-CONTEXT](archive/MIX-MEMBER-NODE-CONTEXT.md).

## 5. Road network (`VEKTORBLOCK`, `ATTRIBUTE`)

- Node records are read **backwards** from the block end, with explicit
  metadata length, compact or extended coordinates relative to the block
  origin, and boundary peer-node slots for links across tiles.
- Extended nodes carry turn restrictions (one byte per forbidden turn,
  `(to << 4) | from` over the node's link entries) and a z-level word
  (`(16 + level) << 8`); see [XAC-ROUTING.md](XAC-ROUTING.md#turn-restrictions-node-records).
- `RASTERINFOS` (end of every detailed tile): the 1 km cells the tile owns,
  column-wise runs (bit 15 = not owned) over a grid two cells smaller than its
  box (signed coordinates, negative west of Greenwich); tiles do not overlap
  (`ntg1/rasterinfos.py`).
- Link descriptors: forward/backward payload references, shared attribute
  records (dictionary in XAH `ATTRIBUTE`), a local tail, local link
  references, endpoint groups/modes and reference block lists.
- Local records ([XAC-ROUTING.md](XAC-ROUTING.md)): chain shortcuts per
  routing level (level, direction, speed, cost and length in a base-4
  number format) and ways through junctions (direction, length ratio).
  `ntg1/local_records.py` generates them.
- Sparse `_2` tiles and `.b`/`.v` hold the higher levels, linked through
  `LAYER 1 VERWEISE` path commands. Paths are partly decoded.
- Attribute meanings (direction, speed category, ramp, class, roundabout,
  tunnel…): [ATTRIBUTES.md](ATTRIBUTES.md).

Readers: `ntg1/geometry.py`, `attributes.py`, `layer_reference_paths.py`.
Writer: `xac_vector.py` (exact re-encoding and layout with symbolic
references), `xac_tile.py` (a tile's blocks from a road graph), see
[XAC-WRITER.md](XAC-WRITER.md). Older prototypes: `detailed_vector_writer.py`,
`coarse_vector_writer.py`, `shared_vector_attributes.py`, `eta_weights_writer.py`.
Notes: [PAYLOAD-REFERENCES](archive/PAYLOAD-REFERENCES.md),
[SHARED-ATTRIBUTES](archive/SHARED-ATTRIBUTES.md),
[LOCAL-LINK-REFERENCES](archive/LOCAL-LINK-REFERENCES.md),
[LOCAL-ENDPOINT-GROUPS](archive/LOCAL-ENDPOINT-GROUPS.md),
[LOCAL-SUMMARY-ATTRIBUTES](archive/LOCAL-SUMMARY-ATTRIBUTES.md),
[LOCAL-PATH-SUMMARIES](archive/LOCAL-PATH-SUMMARIES.md),
[LOCAL-COST-FORMULA](archive/LOCAL-COST-FORMULA.md),
[COST-SUFFIXES](archive/COST-SUFFIXES.md),
[VECTOR-PARTITIONS](archive/VECTOR-PARTITIONS.md),
[REFERENCE-BLOCK-LISTS](archive/REFERENCE-BLOCK-LISTS.md),
[HIERARCHY-REFERENCES](archive/HIERARCHY-REFERENCES.md),
[GENERATED-DETAILED-GRAPH](archive/GENERATED-DETAILED-GRAPH.md),
[GENERATED-COARSE-VECTORS](archive/GENERATED-COARSE-VECTORS.md).

## 6. Names and search

- `ZE-NAMEN`: street names, compressed with 250-token dictionaries, plus
  search anchors and street–link associations. It decodes exactly.
- `ZE-NAMEN-MMI`: search trees (FBB nodes, anchors, class/parent
  eligibility). Storage and lookup are understood.
- `ZF-NAMEN` / XAH `ZF-TOKEN`: locality and rule text (road numbers,
  destinations, TMC codes).
- `.ort` / `.plz`: global place-name and postcode indexes.

Writers (prototype): `street_search_writer.py`, `street_block_stream.py`,
`global_locality_writer.py`, `legacy/repacker/locality_repacker.py`.
Notes: [NAME-COMPRESSION](archive/NAME-COMPRESSION.md),
[NAME-STREAMS](archive/NAME-STREAMS.md),
[LOCALITY-NAMES](archive/LOCALITY-NAMES.md),
[LOCALITY-SECTION-GENERATION](archive/LOCALITY-SECTION-GENERATION.md),
[STREET-CLASS-CATALOG](archive/STREET-CLASS-CATALOG.md),
[STREET-SEARCH-KEYS](archive/STREET-SEARCH-KEYS.md),
[STREET-MMI-STORAGE](archive/STREET-MMI-STORAGE.md),
[REA-NAME-LOOKUP](archive/REA-NAME-LOOKUP.md),
[REA-FBB-TRAVERSAL](archive/REA-FBB-TRAVERSAL.md).

## 7. House numbers and POIs

- `HAUSNUMMERN`: one record per street-name ID; ranges and sides tied to
  specific road links. Reader and writer prototype exist.
  Notes: [HOUSE-NUMBERS](archive/HOUSE-NUMBERS.md),
  [GENERATED-ADDRESS-MEMBERS](archive/GENERATED-ADDRESS-MEMBERS.md).
- `LOCAL POIS` / `GLOBAL POIS`: categories, sub-categories, addresses and
  linked roads. The reader is done; the writer is parked.
  Notes: [POI-DECODING](archive/POI-DECODING.md).

## 8. Display data and destination-entry index

Full description in [GDB-LIT.md](GDB-LIT.md) and [LIT.md](LIT.md); reader `ntg1/gdb.py`,
CLI `python3 -m ntg1 gdb ISO [at LON LAT [LAYER] | geojson … | refs [SOURCE] | link-refs TILE LON LAT LON LAT]`.

- `.gdb` (map display, firmware `ISGdb`): **decoded for reading.** Header
  `DEADBEEF` with the bounding box in XAC units, 7 zoom layers (scale ranges
  1:29,900 … ∞), each a grid of clusters; a cluster holds tiles (key, size as
  powers of two, coordinate bits 8/12/16) and a token dictionary for its
  strings. A tile holds polygons, polylines and labelled points with a name
  reference and a u32 attribute; points are bit-packed (reference point plus
  fixed offsets or signed deltas), shifted by a per-layer amount. Same
  coordinates as XAC; the high entropy is bit packing, not compression.
  Attribute meanings are only observed (road category, area type).
  Writer: `ntg1/gdb_writer.py` (tiles, whole file, label renames).
- `.LIT` (destination entry, firmware `ISLIM`/`ISLIT`): **decoded for
  reading** ([LIT.md](LIT.md), `ntg1/lit.py`, `ntg1/lit_records.py`).
  Header `Lit\x02` with a section table, 174 block directories for 44,401
  blocks, and a `TTD` schema (390 ten-word instructions) that defines
  every record. A block: 12-byte header (entry count, coordinate shift and
  bits, origin), a token table, then records for countries, towns,
  postcodes, streets (crossings, house-number ranges) and POIs, linked by
  delta-coded (block, entry) references. Writer: `ntg1/lit_writer.py`
  (re-encodes every block exactly; renames).
- `.ras`: `DB RASTERINFOS`, the tile number of every 1 km cell of the map (u16, `FFFE` for none; [TILES.md](TILES.md)).

## 9. Firmware

- The four packages in `E10-40_3067_EU.DB` share a 3,184-byte loader and an
  NRV2D-style compressed body. `ntg1/firmware.py` splits and decompresses
  them (`python3 -m ntg1 firmware ISO DIR`). Earlier decodes are in
  `outputs/software-unpack-v117/`: raw SuperH, big-endian, base
  `0x0c002000`.
- The `docs/archive/REA-*`, `SOFTWARE-*` and `NATIVE-*` notes give
  addresses of map consumers: member load/CRC, name lookup, vector readers,
  ETA arithmetic and route search.

- Package roles, the boot path (the application starts from the unit's
  flash; the loader takes it from the disc only when the flash copy is not
  valid), update hooks and the media-type check are in
  [BRICK-RISK.md](BRICK-RISK.md).

Notes: [SOFTWARE-DECOMPRESSION](archive/SOFTWARE-DECOMPRESSION.md),
[REA-NTG1-RESULTS](archive/REA-NTG1-RESULTS.md).
