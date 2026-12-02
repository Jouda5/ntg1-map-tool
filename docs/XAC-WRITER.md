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

Not found holding addresses: `RASTERINFOS` (a coverage raster), the LIT,
`ED722.ras`, `.ort`. Not proven for formats still opaque (`FE_MIX_INFO`,
the TMC tables `.tlt`): their counts of Monaco block numbers are at the
level of chance.

**Blocks come in bands** (tile header bytes 124–136, 164, 168 and the
`XAC-STRUKTUR` row): the first blocks hold every link of the level-2
network (and the links near it), the later ones the rest (Monaco: block 0;
Luxembourg `LU01`: blocks 0–1; Czech `CZ00`: blocks 0–6). The block lists
after each level-2 path name blocks of the path's nodes. A generator has to
put the level-2 network first.

**Relayout test** (`relayout_within_blocks`): each block keeps its nodes,
its group sizes and its byte size; the nodes after the first group of each
block are put in reverse order (the first group keeps its place, because
one-byte POI offsets point into it); attribute sharing is chosen again
(nearest earlier identical record within 0x7FF words, the disc's rule in
99.6 % of cases) and topped up with explicit records to the old size. For
Monaco every reference resolves to the same road, node and coordinates
before and after, on the built image too; the tile grows by 36 bytes
(house-number deltas). Test disc `relayout-monaco`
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
   run length and cost as the two extra words), no routing records,
   `LAYER 1 VERWEISE` with anchors where the continuation rule does not
   follow the run, block lists: the blocks of the path's nodes (class 01)
   and every other block (class 10, a superset). All old level-2 border
   nodes stay.
7. **References.** Street names: inherited from the disc link, else the
   disc name with the same text, else a **new name** appended to the
   tile's name table (`ntg1/street_names.py`, below). House
   numbers: each group moves to the new links on its old link, else the
   nearest new link. POIs: the nearest new link on the old one, else the
   nearest link. Neighbours' border slots, global POIs and the `ED722.xah`
   rows (tile row, level-1 and level-2 rows) follow.

Monaco from OSM 2026: 2,464 nodes, 2,710 links (1,708 inherited from the
disc), 1,973 named (55 new names), 310 level-2 links; blocks of 20.4, 10.7 and 11.1 KB.
Read back with the normal readers: no decoder notes, every POI and house
number on a link, every level-2 path expands to its run and ends at its
link's nodes, every neighbour border slot (53 at level 1, 50 at level 2)
and global POI resolves to a node or link at the same place.

**New street names.** `ZE-NAMEN` holds the names front-coded in sorted
order, read by ID through one anchor per 16 names (8-byte folded key and
stream offset; the first name of a block reuses nothing). New names are
appended after the old ones (old IDs stay, so house-number records and the
search trees of `ZE-NAMEN-MMI` stay valid): disc spelling (upper case, no
accents, street type after a comma), compressed with the tile's own 250
tokens (every disc name re-encodes to its text), anchors for new blocks,
catalog row and trailer of the nearest old street. `ZE-NAMEN-MMI` gets the
new name count and a per-name entry (3 bytes, copied from that street);
`HAUSNUMMERN` an empty record per new name; the tile header (+144) the
count. The new names are read by ID (guidance, current street) but are not
in the text search trees.

Not done: OSM house numbers (the disc's are moved, not replaced), routing
records at level 2, `RASTERINFOS` (kept), turn restrictions.

## What a tile rebuild still has to do

For tiles that have level-3/4 units (Monaco's are empty), those units have
to be generated from the hierarchy rules over the tile's group. OSM house
numbers need a writer for house-number records, and new names a place in
the search trees.
