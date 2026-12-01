# GDB and LIT

Static work on the V19 application image (`B00306710.XBD`, decoded with
`python3 -m ntg1 firmware`; addresses are in that image, base `0x0c002000`).
These two files make up 47 % of the disc. The GDB is decoded (December 1,
2026; reader `ntg1/gdb.py`). Of the LIT, the container and directories are
decoded (`ntg1/lit.py`), as are the per-block token tables; the records are not.

## Roles (from firmware class and file names)

| File | Size | Firmware component | Role |
|---|---:|---|---|
| `ED722_15_v32a.gdb` (`kN172EUx13G32a.DB_GDB`) | 1.41 GB | `framework/Is/ISGdb` (`ISGDB 34.70`): `gdb_c`, `gdb_ebenen_header_c`, `gdb_cluster_c`, `gdb_kachel_c`, `gdb_kachel_elemente_c`, `CISGdbTileElementPointIterator`; `ISGdbController/CISMapPrefetchTask` etc. | **Map display database**: what the map screen draws. Seven zoom layers of clusters of tiles holding polygons, polylines and labelled points. |
| `ED722a.LIT` (`kN172EUx13La.DB_LIT`) | 797 MB | `framework/Is/ISLIM/CISGdbLit*` (MainDirectory, Directory, LocDescTransform, HNRRange, TryBestMatch, CountrySet, SDSListHandler/FileHelper), `mmiOnLITSpellmMatch` | **Location index for destination entry**: town/street spell matching, house-number ranges, best match, country set, voice-entry (SDS) lists. Location descriptions resolve to XAC country IDs. |

**Consequences** (to be confirmed on hardware with the M1c rename disc):
- The map screen is drawn from the GDB. It carries its own copy of the road
  geometry (it matches the XAC links, see below), street names, area
  polygons (sea, parks, land) and POI labels. Road changes in XAC alone
  would route but not appear on the map.
- Destination entry spells against the LIT. The Vatican rename edits only the
  XAC street name, so the new name probably won't appear when typing an
  address or on the map, though route guidance might use it.
- An updated map needs XAC (routing and names), GDB (display) and LIT
  (address search) rebuilt consistently.

## GDB format

All integers big-endian. Coordinates use the XAC native units
(`lon = x / 72000`, `lat = y * 0.000009`): GDB polylines lie on the XAC road
links (Monaco: 73 % of polyline vertices within 32 units of an XAC node, the
rest are shape points between nodes). Decoded by `ntg1/gdb.py`, checked on
4,856 tiles from all seven layers (1.5 M elements, every tile parses to its
section boundaries exactly) and on the V16 GDB.

### File header (`gdb_c`, `0c3e7f08` and `0c3e8088`)

| Offset | V19 | Meaning |
|---|---|---|
| 0x00 | `DEADBEEF` | magic |
| 0x04 | `00000020` | header length (must be 20…34) |
| 0x08 | `66` | format byte (must be `0x66`) |
| 0x09 | `01` | flag |
| 0x0A | `5A3B85DD` | build time (2017-12-21) |
| 0x0E, 0x10 | `0000`, `0014` | u16 values returned to the caller (not interpreted) |
| 0x12 | `021F` | not consumed |
| 0x14 | `-2424832, 2949120, 3500000, 8000000` | bounding box `min_x, min_y, max_x, max_y` (lon −33.68…48.61, lat 26.54…72.00) |
| 0x24 | `07` | layer count (1…32) |
| 0x25 | `0, 0` | two u32 |
| 0x2D | 7 × `(u32 offset, u16 size)` | layer headers |

At +0xEF: build timestamp `20171202204257` and dataset `ED722`.

### Layers (`gdb_ebenen_header_c`)

| Offset | Field |
|---|---|
| +0x00 | u32 cell width, u32 cell height (native units) |
| +0x08 | u8 `pot_x`, u8 `pot_y`: a cluster is 2^pot × 2^pot cells |
| +0x0A | u32 min scale, u32 max scale (map scale 1:N this layer serves) |
| +0x12 | 16 × u32, all `0x7FFFFFFF` (unknown) |
| +0x52 | u8 coordinate **shift**: native = tile origin + (local << shift) |
| +0x53 | u8 unknown (7, 6, 2, 1, 1, 1, 1) |
| +0x54 | 1,075 bytes not parsed yet (u32-ish values, mostly `00 xx xx 00`) |
| +0x487 | u32 cluster count = `clusters_x × clusters_y` |
| +0x48B | per cluster `(u32 offset, u16 header size)`, then per cluster `(u16 tile count, u16 dictionary size)` |

Clusters form a row-major grid from (`min_x`, `min_y`), `clusters_x =
ceil((max_x − min_x) / (cell << pot))`.

| Layer | Cell | Cluster | Grid | Shift | Scale 1:N |
|---|---:|---|---|---:|---|
| 0 | 640 | 2^7 | 73 × 62 | 0 | 0 … 29,900 |
| 1 | 1,984 | 2^6 | 47 × 40 | 3 | … 149,900 |
| 2 | 3,968 | 2^6 | 24 × 20 | 5 | … 350,000 |
| 3 | 7,936 | 2^6 | 12 × 10 | 7 | … 749,900 |
| 4 | 15,872 | 2^5 | 12 × 10 | 8 | … 3,750,000 |
| 5 | 63,488 | 2^3 | 12 × 10 | 10 | … 12,500,000 |
| 6 | 253,952 | 2^3 | 3 × 3 | 12 | above |

### Clusters (`gdb_cluster_c`, tile list parsed at `0c3f54dc`)

A cluster header holds one 18-byte entry per tile, then a token dictionary:

| Tile entry | Field |
|---|---|
| +0 | u32 tile **key** |
| +4 | u16 `pot_x`, u16 `pot_y`: the tile spans 2^pot × 2^pot cells |
| +8 | u8 flag (always 0 here), u8 coordinate **bits** (8, 12 or 16) |
| +10 | u32 data offset (absolute in the file), u32 data size |

Key → (layer, x, y) in cells (`0c3f3b58`): bit 31 clear and bit 15 clear →
layer 0, x = low 16 bits, y = high 16 bits; bit 15 set → layer 1, x = low 15
bits; bit 31 set → layer = low half >> 12, x, y = 12 bits each (with bit 30
also set: 8-bit fields). Tile origin = (`min_x` + x·cell, `min_y` + y·cell).
A search table maps each cell of the cluster to its tile (`0c3f5880`).

Dictionary: 255 u16 cumulative end offsets, then the token text. Byte value
`c` (1…255) is a token if its entry is non-empty (`0c3f6a94`); tokens nest.
The dictionary assigns tokens only to byte values that don't occur as
characters, so plain text passes through.

### Tiles (`gdb_kachel_c`)

`u16 string table offset, u16 attribute table offset, u16 element count`,
the elements, the string table, then the attribute table (u32 entries up to
the end of the tile).

**Elements** (`0c408388` reset, `0c4084e8` next). Each starts with a head
byte. Prefix bytes come first: `0xA0|n` changes a class counter (n = 0: u16
follows; not seen in V19), `0xC0|f` sets the form for this and following
elements (initially 0).

| Form | Head byte | Then |
|---|---|---|
| 0 polygon | bits 0–1 name, 2–3 attribute, 4–6 count (1: u8 follows, 0xFF → u16) | point stream |
| 1 polyline | bits 0–1 name, 2–3 attribute, 4–5 count (0/1/2 → 2/3/4, 3: u8/u16), bit 6 side record | [side record], point stream |
| 2 point | bits 0–5 code (62: u8 follows, 63: u16) | u32 name, one fixed-width point |

Name mode: 0 repeat previous, 1 none (`0x3FFFF`), 2 previous + s16, 3 u32.
Names `0x3FF40000 + i` refer to string i of the tile. Attribute mode: 0
repeat, 1 u8 index into the attribute table, 2 u16 index, 3 literal u32.

**Point stream** (`CISGdbTileElementPointIterator`, `0c3fea74`), MSB-first
bits: 1 flag bit F, 2-bit mode, 5-bit width W, reference point X0, Y0 with
*bits* bits each. Mode 0: each point is (X0 + W bits, Y0 + W bits). Mode 1:
two 5-bit widths A, C, a first point (X0 + W bits, Y0 + W bits), then per
point sign + A bits and sign + C bits as deltas. Mode 2: two-point segment
(W-bit extents and two orientation bits). With F set each point carries 2
more flag bits (polygon edge flags). The stream is padded to a byte.
Single points: 8 bits → u8 x, u8 y; 12 → `b0 + (b2&15)<<8`,
`b1 + (b2&0xF0)<<4`; 16/24/32 → plain.

**Side record** (polylines with head bit 6, `0c3fde50`): first byte bit 7 →
4 bytes; bit 6 → count-dependent length; else u16 size at +2. Content not
decoded.

**Strings** (`0c3fa5a0`): u16 count; every 256th and 16th string is preceded
by a skip byte (0xFF → u16); header byte = prefix length (from the previous
string) << 5 | new length (31 → u16 follows); then the bytes, which expand
through the cluster dictionary. Point labels can hold extra lines
`0<postcode>`, `1<town>`, `2<street>`, `4<phone>`; road names carry suffixes
such as `~P§A8`.

**Attributes (observed around Monaco, not decoded):** polylines
`0x00XXYYCC` with a road category `CC`: 0 motorway (A8 "La Provençale"),
1–3 main roads, 4 and 6 local streets, 7 lanes, 8 and `0x0C` unnamed lines
(`0x0C` probably the railway);
polygons 0x10 sea, 0x12 park, 0x14 industrial zone, 0x1B hospital, 0x1C
cemetery, 0x1F country land (named `FR`, `MO`). Point codes are POI/label
categories.

### Monaco example

`python3 -m ntg1 gdb ISO at 7.4246 43.7384` → layer 0 cluster 1715
(124 tiles, 202 tokens). Tile `0BA8120C` (2^2 × 2^1 cells, 12-bit) holds 807
elements (25 polygons, 509 polylines, 273 points) and 487 strings
(`PORT DE MONACO`, `BOULEVARD RAINIER III`, …). The viewer draws it with the
"GDB display layer" option on any XAC tile (checked in Chrome on
`ED722_MO00_1.xac`, also over the OpenStreetMap background: 98 polygons,
1,539 polylines and 875 points around the tile, roads and labels aligned
with OSM, layer switching works, no script errors; overlapping labels are
skipped; Node test `viewer/tests/test_gdb_layer.mjs`);
`ntg1 gdb ISO geojson …` exports GeoJSON.

### Not decoded yet (GDB)

- The 1,075-byte block in each layer header and byte +0x53.
- Attribute and point-code meanings; the side records; the class prefix
  (unused in V19).
- How elements tie to XAC links, if at all (needed only if the firmware
  matches displayed roads to routing links, for example for the route
  highlight). `CIsGdbRouteAdministration`/`gdb_route_c` are the places to look.
- Writing: the format is now known well enough to regenerate tiles, but the
  M1c tests should first show whether the display really comes from here.

## LIT container and directories

Reader `ntg1/lit.py`, CLI `python3 -m ntg1 lit ISO [block N]`. From the
application's `CISGdbLitMainDirectory` header parser (`0c1c71a8`) and
`CISGdbLitDirectory` (`0c1d2940`, `0c1d2c4c`); checked on V19 and V16.

| Offset | V19 | Meaning |
|---|---|---|
| 0x00 | `Lit\x02` | magic (the firmware also knows a `0xABADCAFE` variant) |
| 0x04 | `0001` | s16; + 11 = format version 12 (must be 3…12) |
| 0x06 | `0140` | header size (320) |
| 0x08 | `5A253CAF HBIS 5A253CAF NT\0\0` | build time (2017-12-04), tags |
| 0x18 | `07E1` | year 2017; then two bytes `82 00` |
| 0x1C | `0` | u32 |
| 0x20 | `(0x140,1,0x20) (0x160,2,8) (0x170,1,0x10)` | section table: (offset, count, record size) |
| 0x44 | `0x1FF8` | first block directory |
| 0x48 | `0xAD71` | number of LIT blocks (44,401; V16 39,940) |
| 0x4C | `00 04 02 06` | block-directory entry: skip bytes, offset width, size width, entry size |
| 0x50 | `Europa NavTeq Q2/2017 NTG1` | dataset; at 0xA0 `Q2_17 NTG1 ECE`, at 0xF0 the Harman copyright |

Sections: 0 at 0x140 holds `"DVD"` (media); 1 at 0x160 lists components
`TTD` v1 and `HBIS` v1; 2 at 0x170 is the `TTD` record: `TTD\0`, version 1,
offset 0x180, size 7,800 → a table of 3,900 u16 (the firmware byte-swaps it
on little-endian hosts; it starts like 390 records of 10 words, the first
`0, 10, 0, 0, 10, 3900, …`). Its meaning is open; character or column
tables for the speller are candidates.

**Block directory:** one directory per 256 blocks (174 directories), entry
*n* at `0x1FF8 + 6n`: u32 offset, u16 size (the firmware masks the size
with `0xF0FFFFFF` and requires < 64 KB). The 44,401 blocks follow the
directory back to back and end exactly at the end of the file.

**Block header:** 12 bytes: u16 (`word0`), u16 kind, two u32 (zero in
the first blocks and the Vatican block, otherwise values such as
`0x000ED95E`, `0x005155D4`). Kinds in V19 (count): `0x0010` (8,582),
`0x0118` (8,656), `0x0518` (4,251), `0x050C` (3,880), `0x0210` (3,317),
`0x040C` (3,297), `0x000C` (2,353), `0x030C` (2,252), `0x010C` (2,008),
`0x0310` (1,461), `0x0018` (1,370), `0x0110` (1,040), `0x020C` (1,020),
`0x0410` (581), `0x0508` (154), `0x0008` (67), `0x0510` (67), `0x0108`
(28), `0x0408` (16), `0x0308` (1). The low byte is 8, 12, 16 or 24 and
the high byte 0…5; kinds are interleaved through the file (not grouped).

**Token table (decoded, `TokenTable` in `ntg1/lit.py`):** at offset 12,
`u8 count`, then per token a head byte `(step << 4) | length`. The code is
the previous code + `step`; `step` 0 means an absolute code byte follows.
`length` 0 means a length byte follows. Then the body. Codes increase
within 1…255: the encoder gives tokens the byte values the block doesn't
use as characters (space, letters, digits and common punctuation stay
literal; the large step-0 jumps skip `A`–`Z`, small steps skip accented
letters). A byte in text that is a token code expands to that token,
recursively; bodies refer to earlier and later tokens (never themselves),
nesting up to 9 deep. Checked on all 44,401 V19 blocks: every table
parses, codes increase, no cycles, longest expansion 111 characters.

Examples: block 0 (kind `0x0518`, 203 tokens) expands to country names
(`LIECHTENSTEIN`, `BOSNIA AND HERZEGOVINA`, `HUNGARY`, …, plus
Hungarian/Czech forms such as `ORSZÁG`); block 100 (kind `0x040C`, Upper
Austria) to street parts (`STRASSE`, `GÜTERWEG`, `LANDESSTRASSE`,
`BAD SCHALLER`, …); the last block (Vatican, kind `0x0518`) to `POSTE SCV`,
`PIAZZA SAN PIETRO`, `BASILICA DI SAN PIETRO`, … (`python3 -m ntg1 lit
ISO block N` prints them).

**Records (not decoded):** the bytes after the table. Text inside them
is a length byte followed by token-coded text: in the Vatican block
`0E` + `CAPP·EL·LA SIS·TI·NA` = `CAPPELLA SISTINA`, then `MUSEI VATICANI`,
`PINACOTECA VATICANA`; in block 100 a list of `01 <len> <text>` entries
expands to Upper Austrian places (`GENSTETTEN`, `HAUNOLDING`,
`PIESDORF`, `SCHWARZMOOS`). Around the text are byte-coded fields whose
high nibble looks like a tag (`F0`/`F1`, `E0`/`E1`, `D1`, `C1`/`C2`,
`B0`/`B1`, `A0`/`A1`/`A8`, `91`, `81`, `FD FF`), but the grammar isn't
self-describing: the record layout per block kind has to come from the
firmware parser (below).

**Where the parser is:** the block contents are read by the `ISLIT`
library (version string `ISLIT 1.95 26.01.06` at `0c448757`), roughly
`0c42c000`…`0c44e000` in the application image, called from the ISLIM
classes (`CISGdbLitTask`, `CISGdbLitDirectory`, …). It reads through
stream objects with virtual calls, so there are no direct offset loads to
search for. Large candidate interpreters: `0c443f80` (7.8 KB),
`0c445ed8` (2.6 KB), `0c44b7e4` (3.4 KB); `0c4473a0` formats house-number
ranges (`%ld-%ld%s`, `e%ld-%ld%s`, `o%ld-%ld%s`: even/odd sides). Rizin
here has no decompiler (`pdg` absent), so this is assembly reading.

## Next steps

1. LIT records: the record layout per block kind (from the `ISLIT`
   parser above), then the Monaco/Vatican town and street entries and how
   they reference XAC (`CISGdbLitLocDescTransform` resolves XAC country
   IDs). The token table is done. The `TTD` table's meaning is still open.
2. GDB leftovers above, when a writer needs them.
