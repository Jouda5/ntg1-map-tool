# Czechia from OpenStreetMap: measurements and plan (Dec 4)

The next step after Luxembourg (ROADMAP M6, "Country, then Europe"): all of
Czechia's routing tiles, its map roads on layers 0–4 and its destination
entry built from one OSM extract, on the full Europe disc, as test disc
`czechia-osm`. Czechia has 22 times as many routing tiles as Luxembourg, so
before building anything this note measures what the existing code will
meet. The scripts behind the figures were run on Dec 3–4 against the V19 disc
and the Geofabrik extract of Dec 2026.

## What the disc has

| | Czechia | Luxembourg, for scale |
|---|---|---|
| Routing tiles | 66 (`CZ00`–`CZ1T`, region 6) | 3 |
| Level-1 blocks | 1,237 (4 to 30 per tile; the disc's largest tile has 34) | 53 |
| Detailed tiles | 43 MB, 2.32 M links, 167,800 km of road | |
| Border nodes | 7,355; neighbours in 32 foreign tiles (Austria 7, Germany 13, Poland 8, Slovakia 4) | |
| Destination entry | blocks 1310–1559 (250 blocks, 5.6 MB, largest 31,259 bytes) | 24 blocks |
| Communes | 6,252; **every street list follows the rules `lit_update` writes** | 106 |
| Streets | 92,066 names, 102,502 street records, 29,978 of them with house numbers (508,224 numbers) | 9,637 records, 164,353 numbers |
| Map tiles in the country's box, layers 0–4 | 2,525, 449, 47, 13, 8 (the box takes in strips of the neighbours) | 125, 25, 5, 2, 1 |
| Fullest map tile | 25,244 bytes, 1,246 elements; 114 layer-0 tiles above 75 % of the cap | 25,199 bytes |

Five tiles (`CZ13`, `CZ17`, `CZ1B`, `CZ1E`, `CZ1M`) have an empty level-4
unit: they have no road of that level. No tile built so far had one.

## What OSM has

The extract (955 MB) reads in 6 minutes with 3.7 GB of memory
(`osm_pbf.read_osm` with roads, addresses and turn restrictions: 2.15 M
ways, 17.3 M nodes); pickled it is 907 MB and loads in 31 s.

- **Roads**, by the `luxembourg-osm` selection: the street network 118,200 km,
  service roads (no parking aisles, no driveways) and paved tracks 42,200 km;
  the original's 167,800 km include unpaved farm tracks that this selection
  leaves out.
- **Addresses**: 2.96 M points. 1.02 M have a street and a plain number;
  **0.52 M have a street and a number written `1234/5`** (Czech conscription
  number / orientation number); **1.41 M have a place but no street**
  (villages without street names); 0.14 M are on buildings.

## Two sample tiles built from OSM

The two densest tiles, built alone (`osm_xac.build`, 3 m simplification,
the `luxembourg-osm` road selection):

| Tile | Links (original) | Blocks (original) | Time | Peak memory |
|---|---|---|---|---|
| `CZ0A` | 61,162 (59,971) | 32 (30) | 28 min | 4.7 GB |
| `CZ06` | 50,993 (49,734) | 27 (26) | 13 min | 2.4 GB |

Both stay within the 34-block limit. Road length is a poor predictor of
blocks (rural tiles have long links); OSM segments are a good one (0.45–0.49
links per segment, about 1,900 links per block). By that measure all 66 tiles
together need about 1,350 blocks, 120–250 more than the original once the
band overhead is counted, and **no tile is expected over 34**: `CZ0A` is the
closest (32 built), then `CZ0V` (about 32, original 18). At most one or two
tiles may need a split, which `tile_split.split_tiles` already does.

## Budgets

- **Block numbers**: global u16, 64,729 in use, 0xFFFF reserved, so **806
  spare for the whole disc**. Czechia takes about 120–250. A second large
  country on the full Europe disc would not fit: beyond this, countries
  from OSM need region subsets (M6b), which free numbers.
- **Disc size**: an original disc leaves 29.7 MB free on a DVD-R. Luxembourg
  grew it by 1.5 MB (routing 1.29 MB, map 0.18 MB, entry 0.03 MB). Czechia:
  routing 3–7 MB (blocks of about 28 KB), map about 4 MB, entry 1–5 MB
  (house-number runs are compact: Luxembourg's 17,766 new numbers and 1,893
  streets added 33 KB). **About 8–16 MB: it fits**, with room for one
  rebuild variant, not for a second country.
- **Entry blocks** grow in place up to the file's largest block (45,807
  bytes); Czech blocks are 22 KB on average, 31 KB at most. A block that
  would pass the cap needs a new block, which `lit_update` cannot make yet.
- **Map tiles**: Luxembourg's fullest tile grew from 25,199 to 31,721 bytes
  with OSM roads. Czech towns will reach the cap (32,000 bytes, 1,400
  elements) more often; there the least roads give way on the map (not in
  routing), as now.

## Time

| Step | Measured or estimated | In one process |
|---|---|---|
| Tile inputs, level 2, blocks (per tile) | 13–28 min for the densest; level 2 alone 2–550 s per tile | 10–15 h for 66 tiles |
| Levels 3 and 4 over the group | 560,113 level-1 links in the level-2 network, 273 outer border nodes at level 3, 9.2 s per border node and search, up to 16 searches (route options × classes) | 6–8 h (estimated from 30 sources; the full run was stopped) |
| Map, layers 0–4 | Luxembourg 30 s for 157 tiles | about 10 min |
| Destination entry | Luxembourg 28 s for 24 blocks | 10–30 min |
| Disc written and read back | as before | 30 min |

`build_group` does all of it in one process: **about a day per build**,
which is too slow to iterate on.

## Problems found

1. **Build time** (above).
2. **House numbers written `1234/5`.** `osm_house_numbers` takes the first
   number, 1234: the conscription number. The number on the street is the
   orientation number (5, also in `addr:streetnumber`). 0.52 M Czech
   addresses are affected, and so are the Czech discs built so far. Which of
   the two the original stores has to be checked on the disc first.
3. **Addresses with a place and no street** (1.41 M) are not used. 3,656 of
   the 6,252 communes have a street record named like the town itself (the
   ones looked at have no house numbers): probably where the original puts
   such addresses. To be checked on the disc, then a rule.
4. **Memory**: one dense tile needs up to 4.7 GB, so 66 tiles cannot stay
   in one process, and a pool of workers is limited to about six on 32 GB.
5. **Borders**: roads that cross into Austria, Germany, Poland or Slovakia
   where the original has no border node end at the edge (Luxembourg: 35–59
   such roads per tile). Routes across the border use the original crossings;
   new crossings need the neighbour tile laid out again (open, M6). Accepted
   for this disc.
6. **Empty level-4 units** in five tiles: check that the builder writes them
   back empty (or with roads if OSM gives the tile some).

## Results (Dec 4)

### 1. Addresses

Checked on the original first (four tiles, `CZ17`, `CZ06`, `CZ0A`,
`CZ1T`): of the house numbers on the disc that match an OSM address of the
same street nearby, **85,272 are the orientation number** (the part after
the slash, or `addr:streetnumber`) and 81 only the conscription number. Roads
in villages without street names carry the **village's name as street
name** (`CZ06`: 6,654 of 26,256 named links; `CZ1T`: 19,197 of 47,936), and
the LIT has 4,363 street records named like their town. The rules:
`osm_house_numbers.house_numbers` gives the orientation number of a Czech or
Slovak `1234/5`; addresses with `addr:place` and no street count as the
street named like the place (routing tiles), and go to the nearest record of
the place's name within 2 km (destination entry, `lit_update`). The Czech
discs built before (home tests) still have conscription numbers.

### 2. A faster build

`build_group(..., workers=N, cache=DIR)` ([XAC-WRITER.md](XAC-WRITER.md)
"Many tiles at once"): each tile's part of the extract cut in one pass, the
per-tile work in worker processes, the searches over the group spread over
them, everything kept in a cache. Luxembourg's five-tile build gives **the
same 39 members byte for byte** serial, with six workers, filling the cache
and from it. The contracted search graph was not needed: computing the
search's turn data once and six workers brought the Czech level-3 search
from an estimated 6–8 h to 51 min.

### 3. Czechia's routing

| Phase (six workers) | Time |
|---|---|
| Extract cut into 66 parts (3.2 GB) | 5 min |
| Tile graphs | 6 min |
| Tile inputs and level 2 | 53 min |
| Level 3 over the country | 51 min |
| Level 4 | 2 min |
| Layout, one tile after the other | 28 min |
| **Total** | **2 h 25 min** |

Image v4 (Dec 5), with the edge between two tiles decided for both: tile
graphs 11 min (each tile's area now reads all tiles around it), agreement
5 min (55 tiles' graphs a second time), inputs 37 min, level 3 50 min,
level 4 2 min, layout 29 min: 2 h 15 min with the extract already cut.
Image v5 (Dec 5), with the final edge rules from the Luxembourg rebuild:
routing 2 h 14 min, destination entry 8 min, map 20 min, disc 12 min.

| | Built | Original |
|---|---|---|
| Level-1 blocks | **1,448** (211 spare block numbers taken) | 1,237 |
| Largest tile | `CZ0A`, 33 blocks (limit 34): no split | 30 |
| Links | 2.53 M | 2.32 M |
| House numbers added from OSM | 1.24 M | |
| New street names | 9,318 (v4: 9,292, v5: 9,293) | |
| New border node pairs between Czech tiles | 1,166 (v4: 1,376, v5: 1,402), level 1 | |
| Road ends at a tile edge | 1,519 (v4: 782, v5: 774) | |

**Roads between two Czech tiles** (found after image v3, fixed in v4):
besides the 1,166 pairs, 1,519 road ends stayed open at tile edges on
images v1–v3. About 1,100 face Germany, Austria, Poland or Slovakia, or
have no road across. The rest should have crossed, main roads among them:
motorway D35 between `CZ15` and `CZ1D`, the D4 south of Praha, a motorway
junction near Olomouc, Wilsonova in Praha. Four causes
([XAC-WRITER.md](XAC-WRITER.md), recipe steps 2 and 3 and "One edge for
two tiles"):

| Cause | Images v1–v3 | v4 |
|---|---|---|
| The two tiles cut a road at two points | 129 crossings lost | paired |
| Each tile chose the road of a shared old border node on its own | 137 of 3,339 pairs on different roads, or on a road in one tile only | 0 of 3,341 |
| Two tiles' areas overlapped | 688 road nodes built into two tiles | 0 |
| Old border nodes without a partner taken as crossings | 451 roads cut there | left out |

Image v4 has 1,376 new border pairs and 782 road ends at tile edges: 596
towards a tile outside the country or nothing, 19 inside the tile's own
area, 160 tracks and service roads that only one of two tiles took in for
a border node, and 7 other minor roads towards a Czech tile. No main road
ends at an edge with a Czech road across it (22 before). The country has
4,436 links fewer than on v3 (the area built twice is built once).

Image v5 has the three rules the Luxembourg rebuild added after v4 (a
second choice before a pair goes off the roads, an agreed track taken in
with the ways that join it, and the nearer-node rule only between tiles
built together; [XAC-WRITER.md](XAC-WRITER.md) "One edge for two tiles").
3,199 of the 3,341 shared pairs are on one road (v4: 3,197), 6 off the
roads by decision (v4: 8), none on a road in one tile only; 1,402 new
border pairs and 774 road ends at tile edges. Its main roads and its
crossings to other countries are the same as on v4.

The tiles that grow most are rural ones with many service roads and paved
tracks (`CZ1B` 16 → 24 blocks, `CZ1G` 17 → 25); none shrinks. Six tiles
have no house-number section on the original (`CZ01`, `CZ0K`, `CZ0S`,
`CZ0T`, `CZ0V`, `CZ0Y`) and keep none: their OSM numbers are in
destination entry only. Two global POI references needed a wider offset.

### 4. Map and destination entry

**Map** (`gdb_for_tiles`, 18 minutes): the road lines of 2,998 map tiles on
five zoom layers are the new roads. None passes the original's largest
tile: the fullest has 29,925 bytes and 1,399 elements.

| Layer | Tiles | Lines | Bytes before → after | Roads left out |
|---|---|---|---|---|
| 0 | 2,481 | 492,994 | 40.2 MB → 37.4 MB | |
| 1 | 449 | 46,285 | 6.48 MB → 6.32 MB | |
| 2 | 47 | 9,109 | 0.69 MB → 0.75 MB | 717 |
| 3 | 13 | 3,370 | 0.20 MB → 0.22 MB | 274 |
| 4 | 8 | 3,244 | 0.11 MB → 0.12 MB | 202 |

**Destination entry** (`lit_for_tiles`, 9 minutes; the numbers are in
[LIT.md](LIT.md), "A country in many blocks"): 14,951 streets added,
1.92 M house numbers added to the records the disc has (2.58 M in all with
those of the new streets, 0.51 M before), none left out for lack of room. Three things the plan did not expect:
- **The Czech lists have their own order**: Ä, Ö, Ü after Z, not as AE,
  OE, UE as in Luxembourg. The first full run failed its read-back on the
  19 communes with such names; the order is now chosen per country.
- **One block came out 138 bytes over the file's largest** (the plan said
  to stop there, as new blocks are an open format task). The growth
  estimate was short, not the format: the update now runs again with that
  block's budget lowered, so it holds a few additions back. Every block
  stays within the original's largest; no new blocks.
- **The blocks of the towns were full** (images v1 and v2: 554,236 house
  numbers and 345 streets not added). With no limit, 18 of the 250 blocks
  would pass it (the largest 58,047 bytes), while the country as a whole
  uses 8.2 MB of the 11.4 MB its blocks may hold. So a full block now
  **hands records to its neighbours** ([LIT.md](LIT.md), "A full block
  hands records to its neighbours"): 3,624 records changed block, each
  with its positions on the new block's grid and its names in the new
  block's tokens; the largest block has 44,820 bytes. No new block
  numbers were needed; they stay open for a country that outgrows the sum
  of its blocks.

### 5. The disc

**Use `outputs/test-czechia-osm-v5.iso`** (4,679,372,800 bytes; sha256
`941a53dc…fa2129`; Dec 5). It is v4 built again with the final edge rules
(above): read back in full (78 min) with the same results as v4 below,
1,488,250 border slots at the same place, 2.35 M nodes and 2.53 M links,
no wrong border pair, no unresolved global POI, 5,574 members changed and
the software and GPS archives the original's byte for byte.

`outputs/test-czechia-osm-v4.iso` (4,679,368,704 bytes, 21 MB
below a single-layer DVD; sha256 `394f26ca…b44fb1`; Dec 5). Roads cross
between the country's tiles on it ("Roads between two Czech tiles" above);
routing, map and destination entry were built again from the new tiles
and read back in full (80 min) like v2 below: the software and GPS
archives are the original's byte for byte, 5,574 members change, every
border slot of the 2,761 changed tiles names a node at the same place
(1,488,198 slots), all 66 tiles have their paths at levels 2–4, 2.34 M
nodes and 2.53 M links, all 84,169 POIs on a link, no wrong border pair,
no unresolved global POI. Motorway D35 at the `CZ15`/`CZ1D` edge has a
border node pair for each carriageway, where v3 had four dead ends.
Destination entry: 14,947 streets and 1.92 M house numbers added, 18
full blocks relieved as on v3.

`outputs/test-czechia-osm-v3.iso` (4,679,456,768 bytes; sha256
`14d81308…ab1968`) has the same destination entry and map content, but
roads between two Czech tiles end at the edge in about 270 places. It is v2 with
the destination entry of all house numbers: the routing tiles and the map
are the same bytes, read back as described below for v2; only the LIT
archive and the manifest differ (compared container by container), its
LIT is the checked one, and its Czech lists read back in order with
2.58 M house numbers (0.51 M on the original).

`outputs/test-czechia-osm-v2.iso` (4,679,096,320 bytes: still a single-layer
DVD, 21 MB to spare; sha256 `2375e8bb…2bab60`), built in steps whose
results were kept in `outputs/czechia/` (routing, entry, map, disc: the
same functions `testdisc … czechia-osm` runs in one go), opened again with all 9 manifest MD5s right, then read back in full (83 min):

- The software and GPS archives are the original's byte for byte; the
  GDB, LIT and three XAC containers change (5,574 members: 5,522 tiles
  whose block numbers move up by 211, 33 region units, 14 global POI
  tables, the GDB and the LIT).
- Every border slot of the 2,761 changed tiles names a node at the same
  place: 1,487,776 slots in 62,534 blocks. (The check now knows the one
  pair of the original that is far apart, `SP39`–`SP3A`, a ferry to the
  Canary Islands: 6 slots, the same on the original.)
- All 66 Czech tiles: levels 2–4 have paths (six tiles have none at level
  4, as on the original), 2.35 M nodes and 2.53 M links, 84,169 POIs all
  on a link, 1.0 M house-number rows, no wrong border pair, no unresolved
  global POI.
- The first image, `test-czechia-osm.iso`, failed this read-back: one slot
  of `CZ0D` named the old address of a node in `CZ0A`, where two level-2
  nodes share a point (see [XAC-WRITER.md](XAC-WRITER.md)). Do not use it.

Ten house-number rows (3 records in `CZ09` and `CZ0A`, 7 rows in `CZ16`)
came out wrong in *our* reader only: OSM has a few numbers above 32,767,
which the single-number form (nibble 5) stores in three bytes. The
firmware reads that form with variable width
([REA-HOUSE-NUMERIC-ENCODER.md](archive/REA-HOUSE-NUMERIC-ENCODER.md));
`HouseNumberDecoder` assumed two bytes until Dec 28. Parsed with the
firmware's grammar, the records end exactly where they should.

Total build time from nothing: about 3 h 50 min (routing 2 h 25 min,
entry 12 min, map 18 min, disc 12 min, read-back 83 min).

## Plan

All five steps are done (Dec 4; "Results" above, test disc `czechia-osm`
v3). The plan as it was made:

Each step ends with a check; a step that turns out harder than planned is
reported before going on.

1. **Czech addresses** (desk, short): compare the original's house numbers
   with OSM's on matched streets to see whether it stores orientation or
   conscription numbers, and where it puts village addresses without a
   street; then the rules in `osm_house_numbers` (XAC tiles) and
   `lit_update` (entry). Check: the share of OSM numbers that agree with the
   disc's on matched streets rises; unit tests with both kinds.
2. **A faster build**: (a) the per-tile phases (tile input, level 2, blocks)
   in a pool of worker processes, each reading only its tile's clip of the
   extract; (b) the level 3/4 search over the group on a contracted graph
   (chains of links without junctions merged, as the level-2 runs already
   are) and with its border-node searches spread over the workers; (c) a
   per-tile cache, so a failed or changed tile does not restart the rest.
   Check: Luxembourg's five-tile build gives the same members byte for byte,
   and the Czech level-3 search runs in minutes, not hours.
3. **Czechia's routing** (66 tiles, a split for any tile over 34 blocks):
   the read-back of `luxembourg-osm` (members, levels, border slots, house
   numbers, POI tables, class networks per class, block numbers). Check
   also the five tiles without level 4.
4. **Map and destination entry** from the built roads (`gdb_for_tiles`,
   `lit_for_tiles`): tiles at the cap and roads thinned out, entry blocks
   within the largest, `check_update`. If an entry block would pass the
   cap, stop: new blocks are an open format task.
5. **The disc** `czechia-osm` (a `testdisc` kind), read back, with its row in
   [HARDWARE-TESTS.md](HARDWARE-TESTS.md): routes inside Czechia and across
   each border, destination entry by street, house number and village
   address, the map at every zoom in Praha and in the country.

If blocks or disc size run short, a variant with the street network only
(about 1,180 blocks, fewer than the original) is the fallback.
