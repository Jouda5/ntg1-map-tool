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

## Plan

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
