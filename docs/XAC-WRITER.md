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

## What a tile rebuild still has to do

For a tile with new roads the references above have to be generated rather
than moved: street names, house numbers and POIs per link, the level-2
tile and the level-3/4 units from the hierarchy rules, border nodes kept at
the same coordinates so the neighbours' slots can be pointed at them, and
the blocks ordered in bands.
