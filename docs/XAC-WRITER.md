# Writing XAC vector blocks

December 2, 2026. Code: `ntg1/xac_vector.py` (format, exact re-encoding,
layout), `ntg1/xac_tile.py` (a tile's blocks from a road graph), tests
`tests/test_xac_vector.py`. The routing records in the payloads come from
`ntg1/local_records.py` ([XAC-ROUTING.md](XAC-ROUTING.md)).

## Format, as far as a writer needs it

A `VEKTORBLOCK` payload (after the 20-byte frame):

| Bytes | Content |
|---|---|
| 0 | version 3 |
| 2 | horizontal scale (from the Y bounds, [VECTOR-METRICS](archive/VECTOR-METRICS.md)) |
| 4–19 | bounds: the union of the group boxes |
| 20–27 | origin for the node coordinates |
| 28, 30 | number of links (forward entries) and nodes |
| 32 | global block number (numbered through the disc, tile by tile, level 1 then 2…) |
| 34 | number of the tile's first block |
| 36–55 | the same in every block of a tile (tile number at 42); kept |

Then groups: `0xC000 | node count`, the section offset of the next group (0
for the last), and a box that covers the group's nodes **and the far ends
of their links** (true for every group checked). Node records follow, each
ending with a backlink word holding its own word address; a zero word pads
the block to 4 bytes. Word addresses count from the start of the framed
section, so a block is at most 32 KB.

A node record: two coordinate words relative to the origin (x + 16384,
y + 32768), or three with a `0x8000` prefix word (high bits of x and y and
the metadata counts); metadata words (extended nodes only); one entry per
link; an optional border tail (a zero word, then four (block number, node
offset) slots, one per routing level).

| Entry | Words |
|---|---|
| forward, at the link's from node | `0xC000 \| target node word`, then the payload |
| reverse, at the to node, same block | `0x4000 \| forward entry word` |
| reverse, other block | `0x8000 \| forward entry word`, block ordinal of the forward entry |

Payload, first word: bit 15 more words follow (set on all but the last
word); **bit 14 the target node is in another block and the next word is
its block ordinal** (this was called "local scalar word" before; it is set
exactly on the 187 cross-block links of Monaco); bits 13–12 which link ends
have routing records; bit 11 the attribute is shared with an earlier
forward entry of the block, bits 10–0 the distance in words; else bits 10–0
index the `ATTRIBUTE` dictionary. Then override, pair and list words as the
dictionary entry asks, then (levels 2–4) run length and cost, then the
routing records.

## What is checked

- `parse_block` / `encode_block`: **5,658 of 5,658 blocks** of every 20th
  tile (291 tiles, levels 1 and 2) re-encode byte for byte.
- `tile_graph` turns a tile into nodes and links with symbolic references
  (link ids instead of addresses, also inside payloads: shared attributes,
  cross-block words, record targets). `layout_blocks` assigns the addresses
  again: the same 5,658 blocks come out byte for byte, also with group
  boxes and block bounds computed by the rule above.
- `xac_tile.build_blocks` lays out a tile from a road graph: Hilbert-curve
  node order, cut into the tile's block count (block numbers run through
  the disc, so a replaced tile keeps its count) and groups of 64, compact
  coordinates where they fit, the attribute from the dictionary (with
  override words when there is no exact entry; entry 2047 takes any word),
  and the routing records of each link end. Monaco and Luxembourg `LU01`
  rebuilt this way read back with the normal readers: the same links with
  the same attribute words, all border nodes, and every routing record
  where the rules put it.

## References into a tile and the relayout test disc

Code: `ntg1/xac_refs.py` (one function per kind of reference),
`ntg1/xac_relayout.py` (relayout a tile and move every reference; read
everything back), tests `tests/test_xac_relayout.py`.

What points at a detailed tile's link and node addresses, found from the
formats and by scanning every member of the disc for Monaco's block numbers:

| Where | What | Change in size |
|---|---|---|
| tile `ZE-NAMEN` | street name → links: per block, name words followed by the links' byte offsets in ascending order | none (re-sorted) |
| tile `HAUSNUMMERN` | house-number group → links: (block, word) front-coded across the section (1-byte delta, 2-byte delta, 3-byte absolute) | grows where a delta no longer fits |
| tile `LOCAL POIS` | POI → link (block, byte offset; 1- or 2-byte offset) and extension lists | none while offsets fit their width |
| `_2` tile, `.v` units | higher-level link → anchors (block, orientation, word) | none: the continuation rule follows the order of entries inside a node, which the relayout keeps |
| neighbour tiles, all levels | border tail slot → our border node (global block number, byte offset) | none |
| `ED722_n.poi` | global POI → link (global block number, byte offset) | none |
| `ED722.xah` `XAC-STRUKTUR` | per tile: block-band byte offsets and the offsets and sizes of `ZE-NAMEN`, MMI, `HAUSNUMMERN`, `LOCAL POIS`, `RASTERINFOS` | rewritten |

Not found holding addresses: `RASTERINFOS` (the cells a tile owns), the LIT,
`ED722.ras`, `.ort`. Not proven for formats still opaque (`FE_MIX_INFO`,
the TMC tables `.tlt`): their counts of Monaco block numbers are at the
level of chance.

**Block numbers are global and nearly used up.** Each `XAC-STRUKTUR L1–L4`
row holds the tile's block count and first global block number (u16 at +16,
+18; MO00: 3 blocks from 40457 at level 1, 1 block at 40460 at level 2).
Numbering runs tile by tile, levels 1 to 4, with no gaps, and the disc uses
**64,729 of the 65,536** u16 numbers (level 1: 56,765 blocks, level 2: 3,121,
level 3: 2,772, level 4: 2,071). A tile can therefore only grow by shifting
the numbers of every later block wherever they are stored. Each tile's
levels are numbered together (LU01: level 1 blocks 40132–40135, level 2
40136, level 3 40137, level 4 40138), so the tile's own higher levels move
too. Holders found:

| Where | Field |
|---|---|
| every vector block (`_1`, `_2`, `.b`) | header +32 (own number), +34 (the tile's first block) |
| tile header (`XAC HEADER`) | u16 at framed +110: first block of this level |
| `ED722.xah` `XAC-STRUKTUR L1–L4` | +16 count, +18 first block |
| border tails, all tiles and levels | slot (global block number, byte offset) |
| `ED722_n.poi` | global POI → (global block number, byte offset) |

Not holders: the `_2` and `.v` references (`LAYER 1 VERWEISE`) use block
ordinals inside the tile (0–15 seen at level 3); the other `ED722.xah`
tables (`FE_MIX_INFO`, `VIA-LISTE`, `NACHBARN`, the group tables, `L4 LOAD
TABLE`) show no excess of block-number values at any level; the 11 TMC
`.tlt` tables show no excess of Luxembourg's numbers.

This matters for OSM, which is denser than NAVTEQ 2017: a Czech suburban
tile has 29,760 nodes on the disc and 34,254 from OSM without field tracks
(54,403 with them). A tile from OSM can need more blocks than the original,
and all of Europe would not fit the u16 numbering at all: a disc has to
leave out the countries the user does not select (M6b), and its blocks are
renumbered in any case.

**A tile that grows** (Dec 2; `xac_tile.build_blocks(spare=…)`,
`osm_xac.build(spare=…)`, `subset.builder(replaced=…, extra=…)`). The
numbering stays as the disc has it, without gaps and in tile order, so the
tile's extra blocks take their place right behind its own and every later
block of the disc moves up. Two steps:

1. `build` lays the tile out in as many blocks as its bands need (at
   `BLOCK_BYTES` a block). Extra blocks get numbers no tile uses
   (`subset.spare_blocks`: from the disc's total up to 0xFFFE; 0xFFFF means
   "no block" in 2-byte global POI references). The neighbours' border
   slots and the global POIs already name them. The result is in the disc's
   old numbering plus those out-of-sequence numbers
   (`report["blocks_added"]`); it is not a valid disc yet.
2. `subset.builder(disc, regions, replaced=members, extra={(tile, 1):
   numbers})` renumbers: the same pass as for a region subset, with the
   added blocks counted in their tile. It rewrites the block headers, tile
   headers, layer rows, border slots and global POI references of the whole
   disc and the block total. Members that come out as they are on the disc
   are left alone (all tiles before the grown one whose border slots don't
   reach behind it).

Limits. A tile takes at most `MAX_TILE_BLOCKS` = 34 blocks, the largest
tile of the disc (`SP4Y`); the format would allow 64 (block lists step by
6 bits; house numbers and POIs name the block in a byte). The unmodified
disc has 806 spare numbers; a subset has as many as it leaves out. Levels
2–4 keep their one block each (a level-2 tile with more blocks than the
original is not supported yet).

Checked: Monaco built with 12 KB blocks (6 blocks for 3; test
`test_monaco_with_more_blocks`) and the Czech suburban tile with service
roads (driveways, car parks) but no field tracks: 34,254 nodes, 37,574
links, 20 blocks for 17 (blocks of 16–29 KB), levels 2–4 with 631, 188 and
120 links; the level-2 network has the original's mix of road classes.
With field tracks too it takes 33 blocks (54,403 nodes), just inside the
limit. Read back on the built image (20-block tile, 64,732 blocks on the
disc): 5,535 members are the original with the block numbers moved (each
one equals the original again after the inverse map) and 395 are
untouched; the tile's rows read 20 blocks, with its levels 2–4 and the
next tile right behind; every path of levels 2–4 expands; all 5,698 border
slots of the tile and its seven neighbours name a node at the same place;
every POI, house-number row and global POI is on a link; software and GPS
archives unchanged. Not tested on the unit.

**Counters the generator has to keep** (found Dec 2). The tile header
mirrors its sections' counters: +140, +144, +148 are the framed +36 words
of `ZF-NAMEN`, `ZE-NAMEN` and `HAUSNUMMERN`, +152 the POI count. `XACDB
HEADER` in `ED722.xah` holds the largest of these on the disc (6,385 ZF
names, 13,411 street names, 28,198 POIs in one tile; table in
[FORMAT.md](FORMAT.md)), most likely to size the unit's buffers. `build`
now mirrors +148 as well (it kept the original's value while adding house
numbers; discs built before that, such as `monaco-osm-routing-v5`, have
the mismatch) and raises a maximum when the new tile exceeds it.

**Block bands** (Dec 2; what the unit does with them comes from the
archived firmware runs, what they hold from the disc). The tile header
stores six block boundaries as byte offsets from the first vector block:
`c0`–`c3` at 124–136 and `s0`, `s1` at 164 and 168, always
`0 ≤ s0 ≤ c0 ≤ c1 ≤ s1 ≤ c2 ≤ c3 ≤ block count`. The tile's `XAC-STRUKTUR`
row repeats them (+4…+16, +68, +72). They cut the blocks into seven bands,
and each band starts a new block:

| Band | Blocks | Holds |
|---|---|---|
| 1 | 0 … `s0` | the level-4 network and the nodes one link away from it |
| 2 | `s0` … `c0` | the rest of the level-3 network, with its neighbours |
| 3 | `c0` … `c1` | the rest of the level-2 network, with its neighbours |
| 4, 5, 6 | `c1` … `s1` … `c2` … `c3` | the middle: local roads near those networks |
| 7 | `c3` … end | every other local road |

Checked on 12 tiles (`MO00`, `LU00`–`LU02`, `AN00`, `LI00`, `CZ00`, a Czech
suburban tile, `FRDX`, `GR0V`, `NL01`, `DE17`):
- Every detailed link under a level-4 path is in band 1, every level-3 one
  in bands 1–2 and every level-2 one in bands 1–3.
- Beyond the networks, these bands hold only nodes one link away (two
  links for a handful).
- In some tiles (`NL01`, `CZ00`) part of the level-3 network sits in band 1
  and band 2 is empty.
- Over the 2,880 tiles with roads, band 4 exists almost only where band 1
  does, 5 where 2 does and 6 where 3 does: each network has its own part
  of the middle.

**What the unit reads.** Only `c1` and `c3`: the `ED722.xah` reader copies
row +8 and +16 and skips +4, +12, +68 and +72
([REA-XAH-BASE-STRUCTURE](archive/REA-XAH-BASE-STRUCTURE.md),
[GENERATED-VECTOR-LOADING-METADATA](archive/GENERATED-VECTOR-LOADING-METADATA.md)).
Along a route corridor it keeps only part of a detailed tile in memory
([REA-CORRIDOR-COMPACTION](archive/REA-CORRIDOR-COMPACTION.md)), by mode:

| Mode | Kept |
|---|---|
| 1 | blocks before `c1` that the path's anchors or class-01 list name |
| 2 | all blocks before `c1` |
| 3 | all blocks before `c1`, and blocks before `c3` that a list names (class 10 included) |
| 4 | all blocks before `c3` |

The lists are the block lists after each path in `LAYER 1 VERWEISE`. The
disc agrees: in the 12 tiles, anchors and class-01 lists only name blocks
before `c1`, class-10 lists only blocks before `c3`, and nothing names the
last band. So a generator must put every link of the higher networks and
the side roads of their junctions before `c1` (guidance needs the side
roads). The middle band is a choice of which local roads stay loaded along
a route.

**What the generator does** (`osm_xac.block_bands`, `xac_tile.build_blocks`):
- Bands 1–3: the level-4, level-3 and level-2 networks it generates, each
  with the nodes one link away.
- Middle: nodes with a road of class 3 or better within 8 links of the
  first bands, and their neighbours. On the disc 99 % of such nodes are in
  the middle band, but the disc's middle band is about five times larger;
  its rule was not found (class, link distance and node degree were tried).
- Class 01 lists the first-band blocks of the path's nodes and of the
  nodes one link away; class 10 the other blocks before `c3` within about
  1 km of the path.
- Each band gets the blocks its size needs; spare blocks go to the fullest
  bands. The tile keeps its block count.

Not known: the rule of the disc's middle band, why level-3 roads are
sometimes in band 1, and whether anything reads `c0`, `c2`, `s0` or `s1`.

**Levels 3 and 4** (`osm_xac.build`). A tile has one unit per level in its
region's `ED722_n_3.b` / `_4.b` (a `SMART XAC HEADER`, the vector block and
`ZF-NAMEN`) and `.v` (the header and `LAYER 1 VERWEISE`, which names
detailed links); `ED722_4.b` holds a second copy of every level-4 block.
The container directory (`VERYSMART XAC HD`: tile, offset, sizes) gives
the place of each unit. The `XAC-STRUKTUR L3`/`L4` row gives the bounding
box and the sizes, with offsets as if the unit were a member of its own
(header 196, names, blocks, references). The generator builds both units
like level 2:
- the through routes between the border nodes that have a slot for the
  level, searched inside the level below so the levels stay nested
  (level 4 without the alternatives for route options);
- the merged runs as links, with the old border tails by coordinates;
- references and block lists as at level 2.
It then replaces the units in the three containers (later units move, the
directory follows), updates the rows, and moves the level-3 and level-4
border slots of the neighbours. The selection inside one tile keeps more
than the disc's group-wide one (suburban tile: 176 and 109 links against
88 and 70), which costs space but loses no route.

**Relayout test** (`relayout_within_blocks`): each block keeps its nodes,
its group sizes and its byte size; the nodes after the first group of each
block are put in reverse order (the first group keeps its place, because
one-byte POI offsets point into it); attribute sharing is chosen again
(nearest earlier identical record within 0x7FF words, the disc's rule in
99.6 % of cases) and topped up with explicit records to the old size. For
Monaco every reference resolves to the same road, node and coordinates
before and after, on the built image too; the tile grows by 36 bytes
(house-number deltas). House-number alias records (`00 nn`) are copied
unchanged; before Dec 2 evening the remap rewrote them as references, which
pointed them at the wrong street (fixed in `relayout-monaco-v2`). Test disc `relayout-monaco`
([HARDWARE-TESTS.md](HARDWARE-TESTS.md)).

## A tile from OpenStreetMap (test disc `monaco-osm-routing`)

Code: `ntg1/osm_tile.py` (road graph), `ntg1/osm_xac.py` (the whole tile),
reference rebuilders in `ntg1/xac_refs.py`, tests `tests/test_osm_xac.py`.

1. **Roads.** OSM ways of vehicle road types plus pedestrian streets
   (footways, paths and steps are left out, as NAVTEQ mostly did; with them
   Monaco would need three times the space). Shapes are simplified to 2 m;
   every remaining shape point becomes a node, as on the disc.
2. **Area.** A point belongs to the tile when the nearest old road node is
   one of the tile's rather than a neighbour's, which follows the old tile
   boundary (the OSM country boundary does not: only 4 of 53 border nodes
   lay on it). Roads are cut where they leave.
3. **Border nodes.** A cut within 25 m of an old border node ends exactly
   on it and keeps its border tail, so the neighbours' roads still connect.
   A border node no cut reaches is joined to the nearest new node within
   60 m (a connector with the old link's attributes), else kept on its
   own. Monaco: all 53 kept, 49 connected.
4. **Attributes.** The disc link under an OSM piece is inherited (word,
   pair and road-number list), with OSM's explicit `oneway` and `maxspeed`
   applied; other pieces get template words learned from the tile's own
   matched links ([ATTRIBUTES.md](ATTRIBUTES.md)).
5. **Blocks.** The tile keeps its block count; the nodes go into the block
   bands described above ("Block bands"), the higher networks first;
   routing records come from `local_records`.
6. **Level 2.** The transit network between the level-2 border nodes
   (`higher_levels`), merged runs as level-2 links (word: the first link's,
   bits 14 and 11 set, 12, 16, 17, 29, 30 cleared, speed of the mean speed;
   run length and cost as the two extra words), routing records by the
   level-1 rules over the level-2 links ([XAC-ROUTING.md](XAC-ROUTING.md)),
   `LAYER 1 VERWEISE` with anchors where the continuation rule does not
   follow the run, block lists as in "Block bands". All old level-2 border
   nodes stay. Levels 3 and 4 are built the same way where the tile has
   them ("Levels 3 and 4" above).
7. **References.** Street names: inherited from the disc link, else the
   disc name with the same text, else a **new name** appended to the
   tile's name table (`ntg1/street_names.py`, below). House
   numbers: each group moves to the new links on its old link that carry
   the street, else the nearest new link that carries it; where that link
   runs the other way, left and right are exchanged and each range reversed.
   A street with no road of its own (steps, footpaths) puts its numbers on
   the nearest road, which then carries its name too. Then the OSM numbers
   the street does not have yet are added (below). POIs: the nearest new
   link on the old one, else the nearest link. Neighbours' border slots, global POIs and the `ED722.xah`
   rows (tile row, level-1 and level-2 rows) follow.

Monaco from OSM 2026: 2,464 nodes, 2,710 links (1,708 inherited from the
disc), 1,973 named (55 new names), 310 level-2 links; blocks of 20.4, 10.7 and 11.1 KB.
Read back with the normal readers: no decoder notes, every POI and house
number on a link, every level-2 path expands to its run and ends at its
link's nodes, every neighbour border slot (53 at level 1, 50 at level 2)
and global POI resolves to a node or link at the same place.

A Czech suburban tile from OSM 2026 (17 blocks, with levels 3 and 4;
service roads, tracks and pedestrian streets left out): 24,703 nodes and
27,005 links (21,086 inherited), 160 new names, 551, 183 and 115 links at
levels 2, 3 and 4. The bands take 2, 1, 4, 1 and 9 blocks of 14–26 KB
(409 KB; the original fills its 17 blocks with 29,760 nodes). Read back
(`osm_xac.check_levels`, `subset.check`, `xac_relayout.resolved`): no
decoder notes; every path of levels 2–4 expands to its run inside the
first bands; all 5,698 border slots of the tile and its seven neighbours,
at all four levels, name a node at the same place; every POI, house-number
row and global POI is on a link. Luxembourg `LU01` (4 blocks) builds the
same way with shapes simplified to 5 m: its bands come out as on the disc
(cutoffs 1, 2, 3, 3), levels 3 and 4 are identical as on the disc (148
links), and 4,372 border slots resolve, including those of Belgian tiles
in another region's containers. Test: `NTG1_SLOW_TESTS=1`.

**New street names** (`ntg1/street_names.py`, `ntg1/name_order.py`).
`ZE-NAMEN` holds the names front-coded in the firmware's collation order,
read by ID through one anchor per 16 names (8-byte folded key and stream
offset; the first name of a block reuses nothing). The search trees of
`ZE-NAMEN-MMI` lead a typed prefix to a 16-name block, and the firmware
scans forward from there, so a name that search should find has to be
**sorted in**, and every name ID behind it changes. New names get the disc
spelling (upper case, no accents, street type after a comma), the tile's
own 250 tokens, and the catalog row, trailer and search parent of the
nearest old street. Then all names are sorted and every holder of a name
ID is renumbered:

| Where | What |
|---|---|
| `ZE-NAMEN` | the order; tags (a place name's next variant, 2 bytes after the text); links per name |
| `ZE-NAMEN-MMI` | parent per name (3 bytes: upper 6 bits kept, low 18 the parent); one tree per (group, root name), generated (`street_search_writer`); auxiliary rows (name, offset) and values ((0x8000 + tile number) << 16 + name ID: the same street here or in a neighbour) |
| `HAUSNUMMERN` | record *i* is name *i*; alias records `00 nn` recomputed |
| `LOCAL POIS` | each POI's city name ID (1 or 2 bytes) |
| neighbour `ZE-NAMEN-MMI` | auxiliary values with our tile number (Monaco: 30 in `FR9E`) |

Found by reading the formats and scanning the disc for Monaco's
`0x8751xxxx` IDs: only `FR9E`'s MMI holds them (the other hits are chance,
against a neighbouring control prefix). The LIT names towns by global u32
IDs and global POIs carry city ID 3, so neither changes. The global place
index (`ED722_n.ort`, `ORTSNAMEN`) names a place by its own global ID and
lists the **tile numbers** where it has streets in the trailer (every
`MONACO` record: 1873 = `0x751`), not tile name IDs, so it does not change
either; it has to change only when tiles are added or left out (M6b). The
`.plz` postcode indexes are empty on this disc (16 identical 104-byte
members).

Checks: the four tiles tried (Vatican, Monaco, Luxembourg, Nice) are in
exactly this order; re-encoding them gives the same texts, tags, trailers,
rows, anchor keys and even the vendor's reuse counts; the parent table
regenerates byte for byte. The vendor's trees are about half the size of
the generated ones, but both lead every prefix of every eligible name to a
block at or before its first match (2,985 to 75,508 prefixes per tile, no
failure), with the firmware's traversal (docs/archive/REA-FBB-TRAVERSAL.md).

**House numbers from OSM** (`ntg1/osm_house_numbers.py`). A record per
street name holds groups: a flags byte (low nibble the left side, high
nibble the right, of the link's stored direction), the numbers, and a chain
of link references ([archive/HOUSE-NUMBERS.md](archive/HOUSE-NUMBERS.md)).
The disc's groups are kept; OSM adds the numbers a street does not have:
address points (`addr:housenumber` with `addr:street`, on nodes and
buildings; the leading digits, as the disc stores no letter suffixes) go to
the nearest link carrying the street within 80 m, on its left or right;
per link and side, steps of 2 become a run (nibble 3), other numbers stay
single; one group per link, with an absolute reference. Records that start
with `00` are **aliases** of an earlier street (`00 nn`: the street
`nn + 1` names back; Monaco's two are duplicates of the name before them):
they have no links and are copied unchanged. Header +36 has no known
generation rule (the firmware only requires it to be positive); it grows
by the number of sides added. Monaco: 450 OSM address points, 334 placed
on a street, 88 numbers added; the side of a number matches the OSM point
for 340 of 371 single-link groups (the original disc: 267 of 297).

Turn restrictions from OSM are written into the node records at both levels
([XAC-ROUTING.md](XAC-ROUTING.md#turn-restrictions-node-records)).

`RASTERINFOS` is decoded (Dec 2, `ntg1/rasterinfos.py`): the 1 km cells
the tile owns, as column-wise runs over a grid; neighbouring tiles' cells do
not overlap, so it partitions the map between tiles. Every tile re-encodes
byte for byte. A tile whose roads come from OSM keeps its area, so the raster
is kept (Monaco: 86 % of the old nodes and 78 % of the OSM nodes lie in owned
cells; the rest are near the border). A writer for new tile areas exists
(`encode`); the rule that assigns a cell to a tile is not known yet. The box
is signed (negative west of Greenwich; read as unsigned before Dec 2, which
went unnoticed because the values still re-encode). Region subsets use the
rasters to decide which map tiles to blank ([SUBSETS.md](SUBSETS.md)).

Not done: z-levels of new nodes.

## What a tile rebuild still has to do

For tiles that have level-3/4 units (Monaco's are empty), those units have
to be generated from the hierarchy rules over the tile's group.
