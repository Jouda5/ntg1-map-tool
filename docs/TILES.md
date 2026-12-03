# Tiles: what one consists of, adding one, splitting one

Why: a routing tile holds at most 34 vector blocks on the disc (about 1 MB),
and OpenStreetMap is denser than the 2017 data. Luxembourg's main tile only
fits with road shapes simplified to 3 m and without driveways
([XAC-WRITER.md](XAC-WRITER.md), "Several tiles"). A country that carries
everything OSM has needs more tiles than the original, so tiles have to be
split.

Code: `ntg1/tile_add.py`, tests `tests/test_tile_add.py`. Nothing here has
run on a head unit.

## What a tile is on the disc

| Where | What | Named by |
|---|---|---|
| `ED722.xah` `XAC-STRUKTUR` | base row, 84 bytes: the 4-letter code, block-band offsets, offsets and sizes of the tile's search sections | row index = **tile number** |
| `ED722.xah` `XAC-STRUKTUR L1–L4` | level row, 44 bytes: box, block count, first global block, section offsets | tile number |
| `ED722.xah` `XACDB HEADER` | +72 the tile count (2,905) | |
| archives | `ED722_<code>_1.xac`, `_2.xac`; the unit builds the names from the code and finds members by name (hash index and linear scan, any order) | code |
| `ED722_<r>_3.b`/`.v`, `_4.b`/`.v`, `ED722_4.b` | one unit per tile and level, directory sorted by tile number | tile number |
| `ED722.xah` `FE GRUPPEN`, `L3 GRUPPEN` | `GR` records: the 16 regions, each a sorted list of tiles; `LD` records (`FE GRUPPEN` only): the 38 countries, each a sorted list of tiles | tile number |
| tile header | +76 tile number, +78 region (`GR` index), +80 country (`LD` key) | |
| `ED722.xah` `NACHBARN` | per tile: its number, the tiles its border nodes lead to, `FFFF` | tile number |
| tile `RASTERINFOS` | the 1 km cells the tile owns | |
| **`ED722.ras`** | **the tile of every 1 km cell** | tile number |
| other tiles | border slots (global block numbers), `ZE-NAMEN-MMI` values `(0x8000 + tile) << 16 + name` | block / tile number |
| `ED722_<r>.ort` | per place: the tiles where it has streets | tile number |

Found Dec 3:

- **Tile numbers follow the codes' alphabetical order** (`AB00` = 0 …
  `VA01` = 2904). Nothing on the disc names a tile by its code except the
  member names.
- **`ED722.ras` (`DB RASTERINFOS`, 35 MB)** is a grid of 3,626 × 4,890 cells
  of 1,000 native units, from (−1330909, 3029900), on the alignment the
  tiles' own `RASTERINFOS` use: one u16 per cell, the owning tile's number
  or `FFFE`, column by column from the west and south to north within a
  column. It agrees with the tiles' own rasters (10,028 cells of seven
  tiles checked). This is the table that gives a position its tile; the
  firmware side has not been read.
- **`GR` and `LD` records.** `GR`: `'GR'`, u16 size, u16 region, u16 count,
  tiles. `LD`: `'LD'`, u16 size, u16 country key, u8 region, u8 flags, u32
  ordinal, u16 count, tiles. `FE GRUPPEN` (version 4): u16 offset and count
  of the `GR` records, u32 offset and u16 count of the `LD` records;
  `L3 GRUPPEN` holds the same 16 `GR` records. Every tile is in exactly one
  of each. The tile header repeats both (+78, +80).
- **`NACHBARN`** lists, for Luxembourg `LU00`, exactly the nine tiles its
  border slots point at, in an order that goes round the tile; over the
  whole disc it is close to, but not the same as, the tiles adjacent in the
  raster. A tile without roads has an empty row. The section is padded
  with `FFFF` words.
- **A tile without roads is a native form**: 25 tiles (`AB0B`, `BA02`, …)
  have no block at any level. Their `_1` member is 364 bytes (header, an
  empty `ZF-NAMEN`, a 0 × 0 raster), their level rows hold an empty box,
  count 0 and the next block number, their units are a smart header (and an
  empty `ZF-NAMEN` in `.b`).

## Adding a tile (test disc `added-tile`)

A new tile is **appended**: number 2905, with a code that sorts after every
other (`ZZ00`). Every existing tile keeps its number, and so do all the
places that hold tile numbers, including tables whose layout is not known
(`FE_MIX_INFO`, `VIA-LISTE`, `L4 LOAD TABLE`). Inserting it in its country's
alphabetical place would renumber every later tile through all of them.

`tile_add.add_empty_tile(disc, code, like)` writes a tile without roads in
the region and country of the tile `like`: rows in the five tables, the tile
count, `GR`/`LD` membership, an empty `NACHBARN` row, units in the five
containers, and the two members (the model tile's bytes with code, name,
number, region, country and next block number changed). It owns no cell, so
`ED722.ras` is unchanged. `DiscBuilder.add_member` puts the members into the
archive of the `like` tile.

`outputs/test-added-tile.iso` (`python3 -m ntg1 testdisc … added-tile`):
read back from the image, 5,957 members (two new), six changed (`ED722.xah`
and the five Luxembourg containers), everything else byte-identical; the
tile table reads 2,906 tiles, the renumbering pass and `subset.check` accept
it.

**What it tests on the unit**: whether one tile more is accepted at all
(table sizes, the tile count, a member the original does not have, a code
out of every country's range), before any road data depends on it. Two
assumptions ride on it: the unit does not need the code's first letters to
be the country's, and it does not need anything in the opaque tables for a
tile to exist.

## Splitting a tile (test disc `luxembourg-split`)

Code: `ntg1/tile_split.py` (`split`), `tile_add.clone_tile`, the half-tile
rules in `osm_xac.build`/`build_group`, `osm_tile.HalfSides`.

Luxembourg `LU00` without driveways at full shape detail (2 m) has 65,000
nodes and would need about 36 blocks. `split` turns it into two tiles: the
parent keeps the western half, the new tile `ZZ00` takes the eastern.

1. **Scaffold.** `add_empty_tile`, then `clone_tile`: in the working view
   the new tile becomes a copy of its parent (members, rows and units with
   the new number and spare block numbers; the street cross-references
   that named the parent's own streets name the copy). `osm_xac.build` can
   then rebuild it like any tile, with the parent's data as its template.
2. **The line.** `choose_line` takes the cell line, north–south or
   east–west, that halves the tile's nodes with the fewest roads crossing
   (`LU00`: x = 441091, 58 roads). `HalfSides` is the tile's area on one
   side of it. The parent's cells are divided along the line: both tiles'
   `RASTERINFOS` and `ED722.ras` (the grid rule of a tile's raster is
   reproduced exactly: the smallest grid that holds the cells, in a box two
   cells wider and higher).
3. **Roads.** Both halves are built together by `build_group`, the new tile
   first. Each half has the parent's old border nodes on its side; the new
   tile **takes over** the neighbours' border slots and the global POIs
   that named the parent's blocks there (first, while the neighbours still
   hold the parent's old addresses, so old and new addresses cannot be
   confused). A half uses only the blocks it needs. Every road crossing the
   line is cut at the same point by both halves and becomes a border node
   pair.
4. **Long-distance levels.** They are chosen on the two halves joined at
   the new pairs, as the one tile they were (level 2), and over the group
   (levels 3 and 4). A new pair exists at every level whose network uses
   its road: its tail gets that level's slot, and the node is a border node
   in the level's own block. The slots of all levels are filled when both
   tiles are laid out (`_slots_in_block`), in the level-1 blocks and in
   each level's own block, the copy in `ED722_4.b` included.
5. **Search data.** Both halves keep the parent's whole street-name table;
   links, house numbers and new names are each half's own (a house-number
   group whose old link lies in the other half is dropped there). **POIs**:
   both halves keep the whole POI table, and a POI on the other side of the
   line has **no road** in this half, in the form 7,874 local POIs of the
   disc have (extra byte `06`, reference 0/0; the original even lists some
   POIs twice in one tile, once with a road and once without).
6. **Tables.** `NACHBARN`: the rows of both halves and of the parent's old
   neighbours are derived again from the border slots (a row is exactly the
   tiles a tile's level-1 border slots name: 16 of 16 tiles checked; the
   order of a row is not understood, new entries are appended). The place
   index `ED722_<r>.ort`: every place that lists the parent among the tiles
   where it has streets lists the new tile as well (`ort_with_tile`).
7. **Numbering.** `subset.builder(replaced=…, added=…, extra=…)` reads the
   tile table from the result and renumbers: the parent's freed numbers
   close up, the new tile's blocks come last.

Result for Luxembourg (OSM 2026, without service roads, tracks and
pedestrian streets, 2 m; all four tiles built together):

| Tile | Nodes | Blocks | Level 2 / 3 / 4 links | Old border nodes | New |
|---|---:|---:|---|---:|---:|
| `LU00` (west) | 33,788 | 21 | 1,021 / 679 / 658 | 103 | 57 |
| `ZZ00` (east) | 31,347 | 18 | 1,034 / 689 / 575 | 78 | 59 |
| `LU01` | 6,819 | 7 | 231 / 110 / 110 | 39 | |
| `LU02` | 39,664 | 27 | 1,955 / 1,094 / 710 | 87 | 2 |

59 new border node pairs: 57 between the halves and 2 between `ZZ00` and
`LU02`; 39 exist at level 1 only, 2 up to level 2, 2 up to level 3 and 16
at all four levels. Read back from the built image (2,906 tiles, 64,752
blocks): 2,469 members are the original with the block numbers moved (each
equals the original again after the inverse map), 3,451 are untouched, 37
were built; every path of levels 2–4 of the four tiles expands to its run;
all 10,279 border slots of the four tiles and their seven neighbours name
a node at the same place, at every level; every house-number row and
global POI is on a link (163 global POIs moved to the new tile); of the
parent's 1,321 POIs 783 have their road in the new tile and 538 in the
old one, the others stored without a road; each half's cells are its own
in `ED722.ras`; the `NACHBARN` rows of all eleven tiles equal the tiles
their border slots name; 413 places list the new tile; software and GPS
archives, the GDB and the LIT unchanged. Not tested on the unit.

**Not done, and what it may cost on the unit:**

- The halves' street-name tables are the parent's, so a street that lies
  wholly in one half is also named (without roads) in the other. If
  destination entry stops at the first tile where it finds the name, a
  street in the new tile may not be found. The name tables have to be
  divided like the roads.
- POIs are not divided either (see 5): a POI is in both halves' tables.
  Its position decides which tile the unit asks, by the raster, so the
  copy without a road should not be reached that way; lists of nearby POIs
  may show it twice. A writer for `LOCAL POIS` with POIs removed needs the
  name stream, the anchors and the prefix trees of the section generated.
- Street cross-references between the two halves (the same street
  continuing in the other tile) are not written; the parent's references
  to its own streets stay each half's own.
- Levels 3 and 4 still have one block each.
- A tile is split once, along a straight line.

Open questions for the unit, besides the two under "Adding a tile": whether
the order of a `NACHBARN` row matters; what `FE_MIX_INFO` holds per tile (16
of its rows match a tile and a street-name ID); whether destination entry
finds a street whose tile changed.
