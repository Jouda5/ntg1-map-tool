# Country subsets: firmware behaviour with data missing (ROADMAP M6b)

December 1, 2026. Desk check on the V19 application image
(`B00306710.XBD`, base `0x0c002000`), with `tools/sh/shdis.py` and
REA/Rizin. Question: can a disc leave out map data (tiles of unselected
countries), or must every global structure be rebuilt for the subset?
Nothing here has run on a head unit; the test discs below are for that.

## Findings

**1. A missing XAC member is a handled error, not a crash.**
- File driver: opening a member name that isn't in the archive returns −1,
  frees the member object and sets errno 2 (ENOENT); see
  [archive/REA-FLDB-MEMBER-IO.md](archive/REA-FLDB-MEMBER-IO.md). Member
  lookup is a runtime hash index plus a linear first-match scan over the
  directory, so removing a member leaves a valid archive (the builder
  rewrites the directory and layout).
- XAC loader (`0c20f2fa`, builds `%s_%.4s_%d.xac` / `%s_%.4s_%d%s.xac`):
  a failed open (`0c252594` returns 0) logs error 0x1889/0x188A through the
  trace function `0c1ea3e4` and returns −2.
- "load XAC-File" (`0c20f576`) chains the part loads; on any failure it logs
  0x188F, cleans up (`0c251548`) and returns −1.
- Its eight callers (`0c20f082`, `0c210106/110`, `0c2110a8`, `0c24d0ca/0ec`,
  `0c25c680`, `0c264aee`) test the result and propagate an error or skip to
  the next tile. The "fatal error: xac_file is NULL" message in
  `dbm_distribute.c` (`0c2543e0`) is a logged parameter check that returns
  −1.

**2. Assertions don't stop the unit.** `assert_fail` (`0c02dd7c` →
`0c02d580`) formats `assertion <<%s>> failed!` into the trace log and
returns. The GDB, LIT and XAC readers use many assertions; in this release
build they are diagnostics, and execution continues on the code path after
the check (which may still misbehave on bad data).

**3. GDB (map display) needs its full cluster grid, but empty tiles are
native.** Every cluster in every layer is completely covered by tiles (1,149
clusters sampled, no holes): the per-cluster search table maps each cell to
a tile index and asserts that the index is valid. The original disc already
uses empty 8-byte tiles (`0006 0008 0000 0000`: string table at 6 with no
strings, attribute table at 8, no elements) for empty areas. A subset disc
can therefore keep the layer and cluster structure and replace the tiles of
unselected areas with empty tiles. That also shrinks the 1.41 GB GDB
substantially. Writer support for this is straightforward now that the
format is known ([GDB-LIT.md](GDB-LIT.md)).

**4. LIT (destination entry) can be read, not yet cut.** The records are
decoded now ([LIT.md](LIT.md)). Each country's record sits at the start of
its own run of blocks (Albania 23, Andorra 24, Austria 26, … Monaco 12916,
Vatican 20265) and the POI part starts at block 20266. Cutting a country
out means dropping its name entries from the country lists in block 0 and
its blocks, and renumbering the block references in what remains (they are
block numbers, absolute or relative). That needs the LIT writer. Until
then a subset disc keeps the original LIT: destination entry still offers
places in removed countries, and choosing one would fail at the XAC load
(finding 1). Whether the unit shows a clean message there is a hardware
question.

**5. XAH global structures still reference removed tiles.** `XAC-STRUKTUR`,
`NACHBARN`, FE/L3 groups and the `.b`/`.v` hierarchy name tiles that would be
gone. Finding 1 suggests every such access ends in a logged load error
rather than a crash, but routing across a removed area, and the boot-time
database checks, can only be judged on the unit.

## Consequences for the plan

- A cheap first subset: remove XAC tiles of unselected countries, blank their
  GDB tiles, keep XAH/LIT unchanged. Acceptable only if test discs below
  show the unit tolerates it.
- If the unit misbehaves, the global structures (XAH directory and groups,
  `.ort`/`.plz`, `.b`/`.v`, LIT) must be rebuilt for the subset (ROADMAP
  M6b, second item).

## Region subset builder (Dec 2)

`ntg1/subset.py`, CLI `python3 -m ntg1 regions ISO` and
`python3 -m ntg1 subset ISO OUT REGION,...`.

The disc's 2,905 tiles fall into **16 regions**, the `n` of the per-region
members (`ED722_n.poi`, `.ort`, `.plz`, `ED722_n_3.b`, `_3.v`, `_4.b`, `_4.v`).
Every tile is in exactly one region, and a region's members refer only to its
own tiles, so a subset of whole regions keeps them consistent.

| Region | Countries (tiles) | XAC |
|---|---|---|
| 0 | France 502, Monaco 1, Andorra 1 | 438 MB |
| 1 | Belgium 35 | 38 MB |
| 2 | Netherlands 49 | 56 MB |
| 3 | Luxembourg 3 | 2 MB |
| 4 | Austria 64 | 60 MB |
| 5 | Switzerland 42, Liechtenstein 1 | 46 MB |
| 6 | Eastern Europe: AB BA BG CS CZ EE HR HU LT LV MK PL RO SI SK (487) | 252 MB |
| 7 | Denmark 35 | 32 MB |
| 8 | Norway 68 | 55 MB |
| 9 | Finland 156 | 119 MB |
| 10 | Sweden 122 | 101 MB |
| 11 | UK 159, Ireland 24 | 188 MB |
| 12 | Spain 338, Gibraltar 1 | 294 MB |
| 13 | Portugal 98 | 85 MB |
| 14 | Germany 307 | 296 MB |
| 15 | Italy 269, Greece 140, San Marino 1, Vatican 2 | 313 MB |

What a subset disc changes:
- Leaves out the `_1`/`_2` tiles of removed regions and their `.b`, `.v` and
  `.poi` members.
- **Compacts the global block numbers** (they run without gaps, tile by tile,
  levels 1–4 together; 64,729 of 65,536 are used on the disc). Rewritten:
  vector block headers (+32, +34) in `_1`, `_2` and `.b`; the tile header
  (framed +108); `XAC-STRUKTUR L1–L4` rows; the total in `XACDB HEADER`
  (+78); the border tails of every kept tile; global POI references.
  Holders are listed in [XAC-WRITER.md](XAC-WRITER.md).
- A removed tile keeps its tile number. Its rows take the form the disc uses
  for a level without roads (empty box, count 0, first block = the next
  number), and its level-4 unit in `ED722_4.b` (which holds every tile's
  level-4 unit) becomes a native empty unit. Border slots that pointed into
  removed tiles become empty slots, as at the edge of the map.
- Blanks the detailed map tiles of left-out areas in the GDB and cuts the
  left-out countries from destination entry's country lists (both below;
  `--keep-gdb`, `--keep-lit` skip them).
- Rewrites `L4 LOAD TABLE` so that its lists name only the kept regions
  (below).
- Rewrites `NACHBARN` and `ED722.ras` so that they name only kept tiles
  (below): the unit loads tiles by these two tables, and a tile that is not
  on the disc ended the route search.
- Unchanged: `.ort`/`.plz`, and the other XAH tables that name tiles by
  number (FE/L3 groups, `FE_MIX_INFO`, `VIA-LISTE`, base `XAC-STRUKTUR`).
- Software and GPS archives are carried unchanged (brick-risk rule).

The same pass places the extra blocks of tiles that grew
(`subset.builder(disc, regions, replaced=…, extra=…)`, see
[XAC-WRITER.md](XAC-WRITER.md), "A tile that grows"): tiles from OSM are
built against the full disc first, then the subset is cut and numbered in
one go. With every region kept it only renumbers.

Checked on the desk: keeping every region gives byte-identical members; the
Luxembourg-only subset reads back with 63 blocks, every block number matching
its row, every border slot inside Luxembourg resolving to the same position,
and the slots into Belgium, France and Germany empty (`tests/test_subset.py`,
`subset.check`). Whether the unit accepts removed tiles that are still named
in the groups is for the `subset-west` disc below; those named in `NACHBARN`
and `ED722.ras` it does not (next section).

### `NACHBARN` and `ED722.ras`: the tiles the unit loads by number (Dec 29)

On a disc of some regions the unit found no route from or to places beside
a left-out region: Serres, Sidirokastro and Promachonas on a disc of Greece
alone (region 15, beside Bulgaria in region 6), Skopje to Bitola and four
Slovenian trips on discs of region 6, Lienz on a disc of Austria. V19
itself cut to the region failed the same trips, so it is the subset step and
not the OSM data. The simulator's console and its disc reads show two
places where the software opens tiles by number without looking at the
border slots, which the subset had emptied:

1. **Before the route search** it loads level 2 of every tile in the
   `NACHBARN` rows of the tiles the trip starts and ends in. On V19 a 900 m
   trip south of Serres reads `GR0O`, `GR0P`, `GR0L` and `BG00` level 2:
   the row of its tile `GR05`, in the row's order. On the subset it logged
   `file 'ED722_BG00_2.xac' not found on disc 1`, then
   `DBM:load_layer_234, skip emergency strategie`, reported no route and
   tried again every 32 seconds. 36 of region 15's 412 tiles name a tile
   of another region in their row.
2. **When a position is set** (a start or a destination) it reads the cells
   around it in `ED722.ras` and loads level 1 of every tile that owns one:
   2.8 km at Promachonas, a kilometre from the border, logged
   `file 'ED722_BG00_1.xac' not found on disc 1`, and the software took no
   trip at all ("no road found near the start or the destination").

The subset now writes both tables for the tiles that are there
(`subset.patch_neighbours`, `subset.patch_raster`, through
`Subset.rewrite`, so the `subset` command and the builds from OSM get
them):

- a kept tile's `NACHBARN` row names only kept tiles, in the row's old
  order, and a left-out tile's row is empty, the disc's form for a tile
  without roads. A row is exactly the tiles a tile's level-1 border slots
  name ([TILES.md](TILES.md)), and those slots are empty already. The
  section shrinks (41 KB to 15 KB for region 15); a tile split has always
  made it grow.
- a cell of a left-out tile in `ED722.ras` becomes `FFFE`, a cell no tile
  owns, as at sea and beyond the edge of the map (5.9 of 17.7 million cells
  for region 15; the member keeps its size).

The working view of a build from OSM (`kept_members`) keeps both as they
are, like the crossings' `OUTSIDE` slots: the build still knows the tiles
beyond.

A row may name a tile without roads whose members are on the disc: the
original has two such entries (`GR0U` names `GR3O` and `GR3M`, both with a
308-byte `_2` member). `subset.check` counts what is left
(`neighbours_left_out`, and with `raster=True` `raster_cells_left_out`); a
subset from `builder` has none.

Checked in the simulator on V19 cut to region 15 (`python3 -m ntg1 subset
ISO OUT 15`), 16 trips around Serres, km on full V19 / the subset before /
the subset now: Serres to Promachonas 43.6 / no route / 43.6, to
Sidirokastro 26.9 / no route / 26.9, to Kilkis 75.5 / no route / 75.5, to
Drama 68.3 / no route / 68.3, Thessaloniki to Promachonas 113.2 / no route /
113.2, and the short ones (0.9, 1.6, 2.8 and 3.1 km) alike: all 14 that
full V19 routes are back at its length, the two that never passed near the
border are unchanged (Katerini to Thessaloniki 71.8, Thessaloniki to
Kavala 151.9). The first table alone brought back 13; the trip at
Promachonas needed the raster. On V19 cut to region 6 the trips beside
Greece and Italy are back too: Skopje to Bitola 178.2 km, Bitola to Skopje
174.0, Skopje to Prilep 131.7, Ljubljana to Maribor 127.9, Maribor to
Koper 231.3, each at full V19's length and each without a route on the
subset before.

And on a disc built from OSM: Greece alone (region 15, Dec 29), the same
build assembled without and with the fix. Only `ED722.xah`, `ED722.ras` and
the date stamp in the region's `.gdb` differ between the two images;
`subset.check(view, [], table, raster=True)` counts 57 `NACHBARN` entries
and 5,882,268 raster cells of left-out tiles on the first and none on the
second. Of the same 16 trips the first routes only the two away from the
border; the second routes all 16: Serres to Promachonas 43.6 km (V19
43.6), to Sidirokastro 26.8 (26.9), to Drama 68.2 (68.3), Thessaloniki to
Promachonas 111.1 (113.2), the trip at the crossing 2.3 (2.8). Serres to
Kilkis comes out at 104.5 km against V19's 75.5: a matter of the OSM
roads' classes, not of the subset. Not tested on the unit.

### `L4 LOAD TABLE` (Dec 13)

The section of `ED722.xah` that says which regions' level-3/4 data a route
needs. Read from the firmware (V19 application image: key index `0c3136a8`,
pair lookup `0c31371c`, callers in the level 2/3/4 loader of the routing
task) and the disc. Offsets from the start of the framed section, big-endian:

| At | Size | Value |
|---|---|---|
| 0 | 16 | name `L4 LOAD TABLE` |
| 16 | u32 | payload size (9,932 on the discs, section 9,952) |
| 20 | u16, u16 | 1, 0 |
| 24 | u32 | N, the number of keys (49) |
| 28 | u32 | offset of the keys (36) |
| 32 | u32 | offset of the lists (136) |
| 36 | N × u16 | the keys: the country keys of the `LD` records of `FE GRUPPEN` |
| 136 | | N × (N+1) / 2 = 1,225 lists of region numbers (0–15), each ended by `FFFF`; zeros after the last |

The lists are stored for i = 0 … N−1, j = i, i−1, … 0, and the unit reads
list(max, min) for a pair of key indices: position i(i+1)/2 + (i − j). A
tile's key comes from its country group. The unit only asks whether a region
is in a list: for a route it loads a region's level-3/4 containers if the
region is in list(start, start), list(destination, destination) or
list(start, destination). An empty list (290 of 1,225 on V19) is native.
Examples on V19: Czechia–Czechia `[4, 6, 14]` (Austria, Eastern Europe,
Germany), Slovakia–Slovakia `[4, 6]`, Germany–Germany `[0 … 7]`.

On a subset those lists name regions whose `ED722_n_3.b/.v` and
`ED722_n_4.b/.v` are not on the disc (923 of 1,225 lists on
`test-subset-east` and `test-czechia-osm-v6`, which keep only region 6).
The builder therefore keeps in each list only the kept regions, in their
order; the lists are written again from offset 136 and the rest of the
section is zeros, so the section keeps its size (`compact_l4_load_table`).
With every region kept the bytes are the original's. `subset.check` counts
the lists that still name a region not on the disc
(`l4_absent_region_lists`, 0 on a disc from the builder). Whether the
missing containers are what made the v6 unit restart is open
(HARDWARE-TESTS.md).

### Map display (GDB), `ntg1/subset_gdb.py`

Clusters must stay completely covered by tiles (finding 3), so a tile of a
left-out area becomes the native empty tile (`0006 0008 0000 0000`, 786 of
them on the original, all in layer 0). Ownership of the ground comes from the
`RASTERINFOS` of every detailed XAC tile: the 1 km cells they own partition
the map. A GDB tile is blanked when it touches cells owned by left-out tiles
and none owned by kept tiles (kept ground widened by 1 km), so tiles along the
cut keep both sides and open sea stays. Only layers 0 and 1 (map scales to
1:150,000) are blanked: they hold 98 % of the 1.17 GB of tiles; the overview
layers 2–6 (22 MB) still show all of Europe when zoomed out.

Reading every tile's raster is the slow part (1–3 minutes), and its result
depends only on the disc, so it is a step of its own: `raster_cells(disc,
table, gdb)` returns the owned grid cells per tile (cached by the app with
`save_cells` / `load_cells`, about 1 MB), and `ownership_from_cells(cells,
keep_tiles, gdb)` turns them into the kept/removed tables for one selection
in about a second; `ownership()` is the two together. `subset.builder(…,
cells=…)` takes cached cells.

Without writing anything, `subset.estimate_size(disc, subset, gdb_report)`
gives the image size from member sizes (FLDB layout `align(table) + Σ
align(member)`; `gdb_report` from `blank_tiles`): 2,401,925,120 bytes for
`subset-west-v3` (real 2,400,593,920; the `.b` containers are counted at their
old size). `subset.supported(disc)` says whether the builder handles a disc
(the V16 disc: no). Progress callbacks (`builder(progress=…)` with
`(phase, done, total, detail)`, `DiscBuilder.write`, `Disc.verify_full_integrity`,
`subset.check`) may raise to stop; `write` then leaves no file behind.

`subset-west`: 46,937 of 123,736 layer-0 tiles and 6,717 of 11,146 layer-1
tiles blanked (756 MB of tile data). Keeping every region blanks nothing.
Layer 1 never had empty tiles on the original disc; the unit's tile parser
is the same for every layer, so this is a small risk, for the hardware test.

### Destination entry (LIT), `ntg1/subset_lit.py`

A country's towns, streets and names sit in its own run of blocks (Albania
23, Andorra 24, … Vatican 20265), and the POI part (blocks 20266–44400, 358 MB)
follows. From outside the POI part only blocks 0 and 1 point into a country's
run: the **country-name lists**. Block 0 holds the root record, whose 117
language items each point at that language's list (field 60.2) and give its
length (field 64: 38, or 0 for 29 lists that are not counted), 68 of the
38-name pages and the all-language list (505 names, a letter index and a
second-level index for `S`, by second letter); block 1 holds 48 more pages and
the country table (raw tables with id 7000, one row per country: first LIT
block, vehicle code, NAVTEQ code at byte 14, ISO codes, native name).

The cut removes the names of left-out countries from every page, drops pages
left empty, points each letter item at the first remaining name whose letter
(at its depth) matches (the page when that name opens a page), drops letter
items left without names, updates the counts, and renumbers the entries of
both blocks. Names are sorted without accents, so an index item stands for
the names with exactly its letter (`Í` names lie among the `I` names), not
for a range of the list. Keeping every country rebuilds both blocks byte for
byte; `subset-west` keeps 9 countries (1,147 names).

Not cut: the country table, the root's other fields (64 = 3388, 134 = 37,
535 = 350, meanings open), the left-out countries' blocks and their POIs.
POI records point back at their names in the country blocks and 9,000 POI
blocks (spatial tree, category indexes) span countries, so removing those
blocks needs the POI part rebuilt. Until then the LIT keeps its size, and a
POI near the route in a left-out country can still be found (its record is
intact; routing to it ends at the cut, as at any unreachable destination).

## Hardware test discs (prepared)

```sh
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso missing-tile    outputs/test-missing-tile.iso
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso missing-country outputs/test-missing-country.iso
```

- `missing-tile`: `ED722_VA01_1.xac` (detailed Vatican tile) removed;
  its sparse `_2` tile, the GDB and LIT stay.
- `missing-country`: all four `ED722_VA*` tiles removed.
- `subset-west` (Dec 2): regions 0, 1, 2, 3, 5 and 14 (France with Monaco and
  Andorra, Benelux, Switzerland with Liechtenstein, Germany), built with
  `python3 -m ntg1 subset mbndvdca-entg1v19_valid.iso outputs/test-subset-west.iso 0,1,2,3,5,14 --keep-gdb --keep-lit`.
  941 tiles, 22,340 of 64,729 vector blocks, 3.16 GB (original 4.67 GB);
  sha256 `b820ca09…5b11fe`. Read back from the written image with
  `subset.check` (33 min): every block number matches its row, 643,184
  border slots name a node at the same position, 451,824 are empty. Four slots
  name a node 5–6 units away; the original disc has the same four
  (`DE17`/`DE2D` level 2, `FR8I`/`FRAM` level 3), so `check` allows a small gap.
  Built before the GDB and LIT cuts: map and destination entry are the
  original's.
- `subset-west-v3` (Dec 2): the same regions, plus the GDB blanked and the
  LIT country lists cut (`python3 -m ntg1 subset … outputs/test-subset-west-v3.iso 0,1,2,3,5,14`).
  2.40 GB (`subset-west` 3.16 GB, original 4.67 GB); sha256
  `2011cd32…08c793`. Read back: every member besides the GDB and LIT is
  identical to `subset-west`; 44,399 of 44,401 LIT blocks are unchanged and
  blocks 0 and 1 list only the 9 kept countries; of the GDB's 137,132 tiles,
  53,654 are the empty tile exactly where intended and the other 83,478 are
  identical to the original.
  Test it after `subset-west`, so a problem can be put down to XAC or to
  GDB/LIT. (`test-subset-west-v2.iso`, built earlier the same day, blanked
  layer 0 only: a bug skipped layer 1. Don't use it.)
- `subset-east` (Dec 2): region 6 only (Czechia, Slovakia, Poland, Hungary,
  the Baltic states, the Balkans), with map and country lists cut
  (`python3 -m ntg1 subset mbndvdca-entg1v19_valid.iso outputs/test-subset-east.iso 6`).
  487 tiles, 7,854 vector blocks, 15 countries; 58,678 layer-0 and 7,970
  layer-1 map tiles blanked; 1.54 GB. Read back: every block number matches
  its row, 158,756 border slots resolve, 122,600 are empty at the cut. For
  home-location tests in that region (HARDWARE-TESTS.md).

Checklist entries are in [HARDWARE-TESTS.md](HARDWARE-TESTS.md).
