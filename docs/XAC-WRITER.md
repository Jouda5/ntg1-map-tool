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

This matters for OSM: Luxembourg `LU01` from OSM (without tracks, driveways
and parking aisles) needs about 161 KB of vector blocks, the original has 4
blocks (74 KB used, about 120 KB usable). OSM is about twice as dense as
NAVTEQ 2017, so a country from OSM needs more blocks than the original, and
all of Europe would not fit the u16 numbering at all: a disc has to leave out
the countries the user does not select (M6b), and its blocks are renumbered
in any case.

**Blocks come in bands** (tile header bytes 124–136, 164, 168 and the
`XAC-STRUKTUR` row): the first blocks hold every link of the level-2
network (and the links near it), the later ones the rest (Monaco: block 0;
Luxembourg `LU01`: blocks 0–1; Czech `CZ00`: blocks 0–6). The block lists
after each level-2 path name blocks of the path's nodes. A generator has to
put the level-2 network first.

**Five bands, by road class (observed Dec 2, open).** The four cutoffs at
header 124–136 (block ordinals after `_ordinals`) split the vector blocks
into five bands A–E; each band starts a new block, so the block before a
cutoff is usually short. Across the disc 2,867 tiles have more than one
block, and in 2,385 of them band A spans more than one block. Examples:

| Tile | Blocks | Cutoffs | Bands (A, B, C, D, E) |
|---|---|---|---|
| `MO00` | 3 | 0, 1, 1, 2 | none, 0, none, 1, 2 |
| `LU01` | 4 | 1, 2, 3, 3 | 0, 1, 2, none, 3 |
| `CZ00` | 20 | 3, 7, 9, 9 | 0–2, 3–6, 7–8, none, 9–19 |
| a Czech suburban tile | 17 | 2, 7, 8, 10 | 0–1, 2–6, 7, 8–9, 10–16 |

Content by the experimental `roadTier` of each block's links (same pattern
in `LU01` and the suburban tile):
- A is mostly tier 2 in its first block, then tier 3;
- B is tiers 0, 1 and 3;
- C and D are tiers 0 and 2 only;
- E is almost only tier 0 (minor roads).

The bands look like a road-class hierarchy that the unit may read
selectively (only the first bands for coarse routing or drawing). The
generator (`xac_tile.build_blocks`) knows only "level-2 network first":
- it puts that network into block 0 and shares the rest out evenly;
- it keeps the old cutoffs, so bands B–E hold arbitrary roads;
- it refuses a first band larger than one block.
This is harmless for Monaco (its routing band starts at block 0) but wrong
for larger tiles.

**Open:**
1. Which link property puts a link into a band. Candidates: routing level
   (`XAC-ROUTING.md`), the class bits behind `roadTier`, or both.
2. How the firmware uses the cutoffs. Look for the reader of header
   offsets 124–136 and 164/168 next to the `XAC-STRUKTUR` reader.

Measured on the suburban tile from OSM 2026 (service roads, tracks and
pedestrian streets left out, `simplify_m=5`): the total now fits the tile's
17 blocks, but the level-2 band needs more than one block. It is not built
until the band rule is known.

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
5. **Blocks.** The tile keeps its block count; the level-2 network goes into
   block 0 (the first band), the rest is shared out; routing records come
   from `local_records`.
6. **Level 2.** The transit network between the level-2 border nodes
   (`higher_levels`), merged runs as level-2 links (word: the first link's,
   bits 14 and 11 set, 12, 16, 17, 29, 30 cleared, speed of the mean speed;
   run length and cost as the two extra words), routing records by the
   level-1 rules over the level-2 links ([XAC-ROUTING.md](XAC-ROUTING.md)),
   `LAYER 1 VERWEISE` with anchors where the continuation rule does not
   follow the run, block lists: the blocks of the path's nodes (class 01)
   and every other block (class 10, a superset). All old level-2 border
   nodes stay.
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
