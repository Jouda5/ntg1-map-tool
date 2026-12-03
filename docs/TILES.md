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

## Splitting a tile (design; not built yet)

Luxembourg `LU00` without driveways at full shape detail (2 m): 65,030
nodes, about 36 blocks. A north–south line after cell column 26 leaves
33,737 and 31,293 nodes, about 18 blocks each, with 58 roads crossing; with
driveways 46,062 and 45,575 nodes (about 25 blocks each) and 71 crossings.

1. **Scaffold.** `add_empty_tile` for the new tile; then the parent's data
   is copied into it in the working view (members, rows and units with the
   new number and spare block numbers), so that `osm_xac.build` can rebuild
   it like any tile whose old data serves as the template.
2. **Area.** The parent's cells are divided along a cell line; a point
   belongs to a half when the parent's area estimate holds it and its cell
   is in that half. Both halves then cut each crossing road at the same
   point (the mechanism of `build_group`).
3. **Roads.** Both halves are built together. The parent's old border nodes
   go to the half they lie in; the new tile takes over the neighbours'
   slots for its share (built first, so that old and new addresses cannot
   be confused). Every road crossing the line becomes a new border node
   pair.
4. **Long-distance levels.** They are chosen on the two halves joined, as
   if the tile were whole. A new border node pair gets a slot at every
   level whose network uses the road there. This needs new code: slots at
   levels 2–4 for new pairs, in the level-1 block and in each level's own
   block of both tiles.
5. **What else names the tile.** `ED722.ras` and both `RASTERINFOS` (the
   cells of each half); `NACHBARN` rows of both halves and of their
   neighbours; the `.ort` trailers of places with streets in the new tile;
   global POIs go to the half of their link.
6. **Search data of the new tile.** Street names (`ZE-NAMEN`, MMI): the
   parent's whole table in both halves is the simple form; house numbers
   follow their links. **Local POIs have to be divided**, and there is no
   writer for a `LOCAL POIS` section with POIs removed yet (only their link
   references can be rewritten). This is the largest missing piece.
7. **Numbering.** One renumbering at the end, with the new tile in the
   table (`subset.builder` reads the tile table from the original disc
   today).

Open questions for the unit, besides the two under "Adding a tile": whether
`NACHBARN` has to be complete for routes to cross between two tiles; what
`FE_MIX_INFO` holds per tile (16 of its rows match a tile and a street-name
ID); whether destination entry finds a street whose tile changed (the LIT
does not name tiles, the `.ort` trailers do).
