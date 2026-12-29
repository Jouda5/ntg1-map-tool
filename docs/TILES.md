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
  firmware side has not been read, but the simulator shows the use: when a
  position is set the software reads the cells around it and loads level 1
  of every tile that owns one (docs/SUBSETS.md, Dec 29).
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
  with `FFFF` words. Before a route search the unit loads level 2 of every
  tile in the rows of the trip's first and last tile (docs/SUBSETS.md).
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

Code: `ntg1/tile_split.py` (`split`, `link_streets`), `tile_add.clone_tile`,
the half-tile rules in `osm_xac.build`/`build_group`, `osm_tile.HalfSides`,
`ntg1/poi_table.py`, `ntg1/name_order.py`; tests `tests/test_divide.py`.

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
5. **Search data: each half has its own** (Dec 3 morning; `osm_xac.build`
   with `half`, `name_order`, `poi_table`).
   - **Street names.** A half keeps the names it has a road for, and what
     those need: the places above them up to the country, the other
     spellings of a place (tags), the street whose house numbers an alias
     shares. Every other name is left out; the rest is numbered again in
     search order, and every holder of a name ID follows: links per name,
     the parent table, the search trees (a place with no street left gets
     no tree), house-number records, POI cities. A street the parent had
     that OSM has in neither half is in neither table.
   - **House numbers.** One record per kept name; a group whose old link
     lies in the other half is dropped; an alias of a street that has no
     numbers in this half becomes an empty record.
   - **POIs.** A half keeps the POIs in its area, and `LOCAL POIS` is
     written again for them (below). A half without POIs has no section,
     as 68 tiles of the disc.
6. **The same street in both halves** (`tile_split.link_streets`). In the
   auxiliary table of `ZE-NAMEN-MMI` a street name's row lists every other
   piece of the same street: the same text under another place of the tile,
   or in a neighbouring tile (`0x80000000 | tile << 16 | name ID`, ascending;
   every row lists the whole group; the row's two flag bits are the union of
   the pieces' own bits, the top two of the six bits above a name's parent:
   all 997 one-tile groups of Luxembourg and Monaco). After the split a name
   with roads in both halves is two pieces that name each other, the pieces
   of one street stay one group over both halves, and the tiles around name
   the pieces that exist (they named the parent's). New streets of one name
   and place are one group as well, with the parent's record of that name
   and place.
7. **Tables.** `NACHBARN`: the rows of both halves and of the parent's old
   neighbours are derived again from the border slots (a row is exactly the
   tiles a tile's level-1 border slots name: 16 of 16 tiles checked; the
   order of a row is not understood, new entries are appended). The place
   index `ED722_<r>.ort`: a place's record lists the tiles where it has
   streets, and the unit finds the place in a tile by its text (all 413
   records that list `LU00` have a place name of that text there, and every
   place name of `LU00` is listed). After the split a town or district
   lists the half or halves where it has a street search tree (in the
   original every town of a tile has one; a town that only has POIs in a
   half is not listed for it), and the areas above towns list both
   (`ort_with_tile(which=…)`).
8. **Numbering.** `subset.builder(replaced=…, added=…, extra=…)` reads the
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
at all four levels. (Image v4, Dec 5, with the roads at the tiles' shared
edges decided for both tiles, [XAC-WRITER.md](XAC-WRITER.md) "One edge
for two tiles": 60 pairs.)

The search data of the two halves (the parent: 5,495 names, 1,321 POIs):

| | `LU00` (west) | `ZZ00` (east) |
|---|---:|---:|
| Street and place names | 3,018 | 3,175 |
| of the parent's / new from OSM | 2,683 / 335 | 2,899 / 276 |
| Places with a street search tree | 298 | 263 |
| Streets with house numbers | 2,218 | 2,442 |
| POIs (all with a road) | 538 | 783 |
| POI search trees | 512 | 583 |
| Names tied to the other half | 208 | 210 |

Of the parent's names 2,340 are in `LU00` only, 2,556 in `ZZ00` only and
343 in both: 150 places and 193 street names, which are tied across the
line. 256 street names are in neither half, because OSM has no road for
them there (an unsplit rebuild keeps such names without roads). The place
index lists 147 places for `LU00` only, 110 for `ZZ00` only and 156 for
both. Five tiles around (`BE0N`, `BE0Y`, `DE0I`, `DE1E`, `FR0B`) name
streets of the halves.

Read back from the built image `outputs/test-luxembourg-split-v2.iso`
(2,906 tiles, 64,752 blocks): 2,469 members are the original with the
block numbers moved (each equals the original again after the inverse map),
3,451 are untouched, 37 were built; every path of levels 2–4 of the four
tiles expands to its run; all 10,279 border slots of the four tiles and
their seven neighbours name a node at the same place, at every level; every
house-number row and global POI is on a link (163 global POIs moved to the
new tile). The divided tables: both name tables are in search order with
every parent and spelling variant present, and only places are without a
road; one house-number record per name; the halves' POIs together are the
parent's 1,321, each with a road and its town's name as before; every
anchor is the key and offset of its block's first POI, and every POI is
reached in the search trees of its place, with and without a category, at
or before its block; every cross-reference between the two halves and the
nine tiles around is mutual and joins names of the same text; the
`XAC-STRUKTUR` rows name the sections where they are; each half's cells
are its own in `ED722.ras`; the `NACHBARN` rows of all eleven tiles equal
the tiles their border slots name; software and GPS archives, the GDB and
the LIT unchanged. Not tested on the unit.

**Several tiles at once** (`split_tiles`, Dec 3 afternoon). With service
roads and paved tracks Luxembourg's `LU00` needs about 53 blocks and `LU02`
about 36, so both are split in one build (test disc `luxembourg-osm`):

- The scaffold (steps 1 and 2) is made tile after tile, each on the view
  the one before left: `ZZ00` (number 2905) beside `LU00`, `ZZ01` (2906)
  beside `LU02`; each clone takes its own spare block numbers.
- All four halves and `LU01` are one `build_group`. Each parent's two
  halves are searched as the one tile they were at every level; levels 3
  and 4 are chosen over the five tiles.
- The neighbour table is written again for every tile that had a parent as
  a neighbour. The street cross-references are tied parent after parent;
  the "tiles around" of one parent include the halves of the other, which
  still name it by its old name IDs at that point. (Luxembourg's three
  original tiles do not name each other's streets at all, only their own
  and those of the foreign tiles around.)
- The place index takes one new tile after the other.

| Tile | Blocks, level 1 | Links | Names (new from OSM) | POIs | Paths of levels 2, 3, 4 |
|---|---:|---:|---:|---:|---|
| `ZZ00` (east of `LU00`) | 26 | 45,126 | 3,170 (338) | 760 | 930, 602, 474 |
| `LU00` | 28 (original 29) | 49,130 | 3,241 (414) | 561 | 1,167, 753, 712 |
| `ZZ01` (north of `LU02`) | 17 | 27,720 | 2,405 (218) | 1,546 | 840, 331, 165 |
| `LU02` | 18 (original 20) | 30,061 | 2,475 (250) | 932 | 1,014, 629, 498 |
| `LU01` | 7 (original 4) | 8,587 | 538 (64) | 112 | 246, 109, 109 |

(Image v3, with the class rules of [ATTRIBUTES.md](ATTRIBUTES.md); v2 had
`LU01` in 8 blocks and about 9 % more level-2 paths.) The three old tiles
together take one block fewer than before, so the block numbers of every
later tile move down by one, and the 49 blocks of the two new tiles follow
the disc's last.

`LU00` is cut along x = 442,091 (cells 1,004 / 802), `LU02` along
y = 5,509,900 (cells 294 / 319). 202 new border node pairs join the halves:
140 at level 1 only, 17 up to level 2, 16 up to level 3, 29 up to level 4
(image v5, Dec 5, with the shared edges decided for both tiles: 205).
195 street names are in both halves of `LU00`, 207 in both of `LU02`.

**Not done, and what is not known:**

- What the unit reads from these tables. Destination entry lists towns,
  streets and POIs from the LIT, which is unchanged; the tile's own name
  and POI search trees are read by the firmware's name lookup
  ([archive/REA-FBB-TRAVERSAL.md](archive/REA-FBB-TRAVERSAL.md)), but for
  which function is not established. The division keeps every table true
  to its tile, whatever reads it.
- Street names new from OSM are tied across the line only when both
  halves hang them under the same place (1 of 5 here).
- Where a POI search tree branches follows the parent's tree; the vendor's
  rule is not known ([XAC-WRITER.md](XAC-WRITER.md), "The POI table").
- Levels 3 and 4 still have one block each.
- A piece is cut along straight cell lines only (below, "More pieces").

Open questions for the unit, besides the two under "Adding a tile": whether
the order of a `NACHBARN` row matters; what `FE_MIX_INFO` holds per tile (16
of its rows match a tile and a street-name ID; if that is no coincidence, it
is stale in every tile whose names were renumbered); whether destination
entry finds a street whose tile changed.

**A half without a level (Dec 8).** A half can have nothing at level 3 or 4:
no through route of that level on its side and none of the parent's
crossings (`ZZ0N` in the Benelux build, level 4). It is then stored as
the disc stores a tile without that level (`NL14` level 4, `NL18` levels 3
and 4): the level row in `ED722.xah` with the empty box, count 0 and the
sizes of an empty unit; in the `.b` containers (the region's and
`ED722_4.b`) the smart header and the empty `ZF-NAMEN`; in `.v` the smart
header alone (`osm_xac.empty_unit`, `report[tile]["levels_emptied"]`). The
block number the clone had is not used; the renumbering closes the gap.

**A half without level 2 (Dec 12).** The Balkans build split `CS0G` into
four pieces, and one of them (`ZZ0C`, west of the second line) had no road of
level 2 and no crossing of the parent's at that level. V19 has 44 tiles
without level 2 (19 of them with level 1, such as `DE4W`, `FI1X`, `NO1V`,
`SP0C`). Each still has a `_2.xac` of 308 bytes: the XAC HEADER and an empty
`ZF-NAMEN` (the same in all of them), no `VEKTORBLOCK` and no
`LAYER 1 VERWEISE`. In its header the box (+84) is the empty box, nodes
(+100), links (+104), vector blocks (+112), size (+120) and level-1
references (+160) are 0, the first vector block (+116) is `0xFFFFFFFF` and
+140 is 2 (4 with blocks: probably the number of sections). The block number (+108)
stays: it is the number after the tile's level-1 blocks once the disc is
renumbered. The `ED722.xah` level-2 row is the empty row of levels 3 and 4
(empty box, count 0, the native tail). `osm_xac.empty_level2` writes the
member from the half's own header; `report[tile]["levels_emptied"]` then
lists 2. Only a half may be written so (a whole tile without level 2 is
still refused), and only when no new border node of the half is at level 2.
A unit test compares the member with `DE4W`'s.

**A tile the disc has without level 2 (Dec 17).** Germany's build was the
first to replace such tiles (`DE4W`, `DE8H`, `DE8I`: a few roads at level 1,
no through route) and stopped in the layout of `DE4W`, which read the old
level-2 vector block that is not there. Such a tile now stays without
level 2: its `_2.xac` comes out as the disc has it (`empty_level2` from its
own header gives the member byte for byte, tested for all 44). If its new
roads did have a through route or a crossing at level 2 the layout refuses
it by name: a level where the disc has none (blocks, row, references) is
not made. Since Dec 22 `build_group` chooses no road of such a tile for level 2
(`osm_xac.without_level2`), so its roads are all at level 1 and nothing is left
to refuse: Greece's `GR35` (Mount Athos) has no road on the disc and 1002
links in OSM, and the refusal had stopped the build.

## More pieces (Dec 11)

A dense tile may not fit in two halves. `split_tiles` takes pairs whose
parent is a piece made earlier in the list: `LU00:ZZ00, ZZ00:ZZ01` cuts
`LU00` in two and then the eastern half in two (the parent code may repeat
too: `LU00:ZZ00, LU00:ZZ01` halves the western half again). Each pair
halves the piece as it is at that point:

- `HalfSides` nests: a piece of a half lies on its side of every line
  above it (`half()` tests them all; `stamp()` names them for the caches).
  The lines are searched depth by depth: every first split at once, then
  each half within its own sides, border nodes and cells, on the tile's
  cell grid.
- Every piece names the tile it came from as its `parent`: the pieces of a
  tile are searched as the one tile they were at every level, with new
  border pairs where roads cross their lines. Each new piece takes over the
  tile's **original** blocks in the neighbours' slots and global POIs (the
  neighbours still name those until the pieces are built), on its own side;
  the tile's new pieces are built before it. A new piece joins the archive
  of the tile (a piece of a new piece is not on the source disc).
- The street cross-references (`link_streets`) tie a street over all the
  pieces of its tile; the place index lists every piece a place has
  streets in (`ort_with_tile` with a list of tiles).
- `osm_country.build_routing` splits a piece that is still too large
  again, up to `MAX_PIECES` (8) pieces of one tile, instead of stopping.
- Which tiles are too large is decided before levels 3 and 4 are
  searched (`osm_xac.may_be_too_large`, Dec 24): every tile that could
  need more than `MAX_TILE_BLOCKS` blocks, whatever the levels take. A
  link's word says the highest level the road is on, so the network's
  links are counted with the costliest word the levels can give them
  (`costliest_words`, Dec 28); the check after the searches is still
  made.

A tile split once gives the same pairs, order, cache keys and image as
before: Luxembourg `--splits LU00:ZZ00,LU02:ZZ01` gave `f98ead49…` again
(Mac Pro, fresh cache, 25 min). Luxembourg with `LU00` in three pieces
(`--splits LU00:ZZ00,ZZ00:ZZ01,LU02:ZZ02`; image
`check-lu-nested.iso` on the build Mac, sha256 `21d1771d…`): `LU00` cut
at x = 442,091 (cells 1,004 / 802), its eastern half at y = 5,524,900
(355 / 447), `LU02` at y = 5,509,900 (294 / 319); blocks `LU00` 28,
`ZZ00` 15, `ZZ01` 14, `LU02` 18, `ZZ02` 17, `LU01` 8; 260 new border pairs
(205 with two pieces of `LU00`); read back with all 9 manifest MD5s. Found
on the way: the halves of every split tile had been searched for levels 3
and 4 as a group of their own, outside their region (`_level_groups`
looked the parent up by the wrong name); fixed, so images with split tiles
built before Dec 11 (Luxembourg, Benelux) choose levels 3 and 4
differently from a build now. Not tried on the unit.
