# Long routes on discs from OSM: analysis of faults 2 and 6 (Dec 7)

The first car test of `czechia-osm` v5 ([HARDWARE-TESTS.md](HARDWARE-TESTS.md),
"`czechia-osm` v5 in the car") found:

- **Fault 2.** A route from home to a district on the edge of Praha (about
  12 km) is refused with a message like "cannot navigate to this location".
  Several destinations, picked on the map, on old and new streets alike.
- **Fault 6.** Guidance to Brno (about 200 km) starts, but no route line is
  drawn.
- A short route (about 4 km, inside the home area) is calculated and guided.

This note is analysis only: no code changed. It collects what the unit
needs for a route that leaves the start's surroundings, where v5 departs
from V19 there, which of those departures fit the two faults, and how to
tell them apart. The desk checks were then run read-only on the v5 image
and the original ISO the same evening ("Measured", next).

## Measured (Dec 7 evening)

Checks 1, 2, 3, 5 and 6 below, over the 66 Czech tiles and their 32
foreign neighbours (scripts kept on the build Mac, outside the repository).

**Result: candidate 1 holds, candidates 3 and 4 are ruled out, candidate 2
is real at class 0 but does not cut off Praha or Brno.**

- **Dead slots (check 1).** A slot is dead when the node it names has no
  link at that level. V19 has none at any level; v5 has them at every
  level, and every node without links on v5 is an old border node that kept
  its tail:

  | Level | Nodes without links, V19 | v5 | Dead slots of the node's own level, V19 | v5 |
  |---|---:|---:|---:|---:|
  | 1 | 0 of 2,146,291 | 225 of 2,345,004 | 0 of 6,905 | 221 of 9,709 |
  | 2 | 0 of 38,742 | 724 of 37,627 | 0 of 6,196 | 364 of 6,199 |
  | 3 | 0 of 7,150 | 196 of 10,118 | 0 of 1,094 | 34 of 1,095 |
  | 4 | 0 of 3,716 | 69 of 3,459 | 0 of 759 | 68 of 760 |

  The slots of levels 2, 3 and 4 that level-1 border nodes carry (the
  crossings where a route changes level) name a node without links at that
  level in 712, 191 and 68 cases on v5, none on V19 (6,552, 1,257 and 759
  such slots). At levels 2–4 nearly all dead slots lead to a Czech partner
  (364, 34, 68), almost none to a foreign one (9, 1, 1): the crossings
  between two rebuilt tiles are the broken ones. Most per tile: level 2
  `CZ0A` 49, `CZ0F` 47, `CZ19` 40, `CZ09` 37; level 3 `CZ0R` 22, `CZ08` 21;
  level 4 `CZ0B` 36, `CZ10` 20, `CZ07` 20.
- **The tiles of the two faults.** Praha (centre and north edge) is
  `CZ0A`: 25 of its 153 level-2 crossings are dead on v5, 0 on V19. Brno is
  `CZ09`: 20 of 124. The home tile: 13 of 106; of the 9 level-2 crossings
  between the home tile and `CZ0A`, 2 are dead on v5, none on V19.
- **Correction to "What a longer route needs", item 3.** V19 is not
  symmetric on the own side: 355 slot-2 and 163 slot-3 entries of level-1
  border nodes have no node of that level at the same place in their own
  tile (nearly always more than 16 units away). V19's invariant is
  therefore **every set slot names a partner node that has links at that
  level**; v5 breaks exactly that.
- **Class pieces (check 2).** The 66 tiles joined at their level-1 pairs
  (V19 6,682 joins, v5 9,486; crossings abroad left out):

  | Class ≤ | V19 | v5 |
  |---|---|---|
  | 0 | 1 piece, 2,452 km | 34 pieces, 23 over 1 km; largest 1,890, 208, 68, 60, 59 km |
  | 1 | 1 piece, 8,416 km | 25 pieces, 7 over 1 km; largest 9,220 and 55 km |
  | 2 | 1 piece, 22,557 km | 22 pieces, 5 over 1 km; largest 23,834 and 33 km |
  | 3 | 1 piece, 58,671 km | 44 pieces, 9 over 1 km; largest 60,519 and 4 km |

  Praha and Brno are in the largest piece at every class on both discs. The
  class-0 fragments are long motorway stretches whose class changes inside
  a tile, not at an edge: 208 km around Ostrava (`CZ18`, `CZ1Q`–`CZ1T`),
  68 km in `CZ04`/`CZ05`, 58 km of the D3 near České Budějovice (`CZ00`,
  `CZ02`). They do not explain faults 2 and 6, but a router at level 0 far
  from both ends would leave the motorway there: fix them with the rest.
- **Levels joined across tiles (check 3)**, at crossings with the level's
  slot on both sides: level 2 V19 2 pieces, v5 3 (stubs of 0.1 km); level 3
  V19 13 (small islands joined only abroad), v5 2; level 4 one piece on
  both. Each level is connected in itself; Praha and Brno are in the main
  piece. The fault is getting **on and off** a level, at the dead slots.
- **Sizes (check 5).** No Czech tile on v5 exceeds V19's disc-wide maximum
  in any field (level-1 blocks 33 against `SP4Y`'s 34, bytes before `c1`
  277,496 against `SP75`'s 395,604, before `c3` 307,992 against 624,740,
  level-3 units 9,744 bytes against 19,488). Czechia as a whole: bytes
  before `c1` 12.65 → 13.47 MB, before `c3` 17.73 → 15.19 MB, level 3
  183 → 258 KB (×1.4), levels 2 and 4 about equal. Only `CZ0A` is above
  V19's 99th percentile of level-1 blocks (31). Candidate 3 is out.
- **`L4 LOAD TABLE` (check 6)**, 9,952 bytes: a u16 header (1, 0, 0, 49,
  0, 36, 0, 136), 49 tile numbers (1–209: tiles of `AB`, `AU`, `BA`, `BE`,
  `CS`, `CH`, `AN`), then 1,225 lists of region numbers (0–15) ended by
  `FFFF`; 1,225 = 50 × 49 / 2, so probably the level-4 regions to load per
  pair of 50 entries (decoded since: 49 country keys and the lists of the
  1,225 pairs of keys, [SUBSETS.md](SUBSETS.md)). **No offsets or sizes**: no u32 at any alignment
  equals an `ED722_4.b` offset or size. On v5 2,661 of the 2,905 entries of
  `ED722_4.b` moved (mostly by −2,552 bytes), and nothing in the table
  names them. Candidate 4 is out for this table; `FE_MIX_INFO`,
  `VIA-LISTE`, `NACHBARN` and the group tables are the original's bytes
  on v5, as expected.

Also found by the roundabout analysis (`docs/ROUNDABOUTS.md` on its
branch, `claude/project-thread-1bvkj4`): runs of levels
2–4 can merge one-way and two-way pieces and take the first piece's
direction (`higher_levels.kept_nodes` keeps no node where the direction of
travel changes; `level2_tile` copies the first link's word). The home tile
has 11, 2 and 3 such two-way links at levels 2, 3 and 4; V19's has none. A
wrong direction is not a failed route, but it belongs to the same fix.

Two more leads from the snapping analysis (`docs/SNAPPING.md` on branch
`claude/project-thread-734lg9`), not measured here:
- **How the route line is drawn.** The firmware's GDB component has "ref
  table" directories (`CISGdbRefTableDirectory`, "loaded %d of 128
  directories"), `CIsGdbMrd`/`MrdWay` with 128-bit ids and
  `MRD_GetSegments`, and `CIsGdbRouteAdministration` with `RawRoute`: very
  likely the path that maps a calculated route onto GDB lines to draw it.
  Czechia's road lines on the map are all new on v5, and those tables
  (possibly in the undecoded structure 9200 or the blobs of the GDB) are
  the original's. The short route's line was drawn (the roundabout photo
  shows it), so the detailed route may be drawn another way; but for the
  missing Brno line this is a second candidate beside the dead slots.
  Telling them apart: does the Brno line appear once the dead slots are
  fixed, or does a long route on `luxembourg-osm-routing` (new routing,
  original map) draw its line?
  **Confirmed from the firmware (Dec 12, [GDB-LIT.md](GDB-LIT.md) "Not
  decoded yet"):** the 225 MB region of the map file after the layer
  headers holds those reference tables, records of a tile key and an
  element number in that tile, read by `gdb_verweise_c` (`0c40b608`) for
  `gdb_route_c` and `CISGdbRouteMatcher`. A rebuilt map tile numbers its
  elements anew, so the records of every rebuilt tile are stale; the
  unit only logs a failed check. What that does to the route line is
  still to be seen on the unit (v6: is the line there on a short and a
  long route over OSM roads?).
- **The home tile's level 1** has 96 connected parts on v5 against 21 on
  V19 (147 border nodes against 120), and 111 forbidden turns against
  2,429. Small cut-off parts can make a picked destination unreachable;
  worth a look with the dead slots.

## What a longer route needs

From the firmware work so far ([XAC-ROUTING.md](XAC-ROUTING.md),
[archive/NATIVE-LEVEL-ACQUISITION-PRIORITY.md](archive/NATIVE-LEVEL-ACQUISITION-PRIORITY.md),
[archive/REA-CORRIDOR-COMPACTION.md](archive/REA-CORRIDOR-COMPACTION.md),
[archive/REA-LAYER1-PATH-EXPANSION.md](archive/REA-LAYER1-PATH-EXPANSION.md)):

1. **Road classes.** The router has a current level and expands only links
   whose class (attribute bits 2–0) is not above it. Far from start and
   destination the level is low, so only main roads are searched. On V19
   the links of class ≤ k form **one connected network** for every k
   ([ATTRIBUTES.md](ATTRIBUTES.md), "The network of a class is one piece").
2. **One level per tile.** Each tile (area) has one vector owner; a resident
   detailed tile is kept when its level 2 is read. So a route search works
   on tiles held at different levels (detailed near start and destination,
   levels 2–4 farther away), and it passes from one tile to the next at
   **border nodes**.
3. **Crossings.** A border node's tail has four slots, one per level, each
   naming the same node in the neighbouring tile at that level. On V19
   **every set slot of level k names a node that has links at level k**
   (measured: "Measured" above; on its own side a level-1 border node may
   carry a slot k with no level-k node at its place). A route can only
   change from a tile at one level to a tile at another where the crossing
   has the slot.
4. **Presentation.** A route found on levels 2–4 is expanded to detailed
   links through `LAYER 1 VERWEISE` (anchors and the continuation rule), and
   along the route the unit keeps only the first block bands of each
   detailed tile (up to `c1` or `c3`, by a memory profile it chooses from
   the free memory) plus the blocks the paths' lists name.
5. **Not known:** when the router changes level (by distance? by tile?),
   which message belongs to which failure, and what `L4 LOAD TABLE`,
   `FE_MIX_INFO` and `VIA-LISTE` in `ED722.xah` hold. These have never been
   read in the firmware.

A 4 km route inside the home area can be found on detailed data at a high
router level, where none of 1–4 matters. A 12 km route to Praha very likely
crosses at least one tile edge and runs part of the way at a lower router
level; a 200 km route certainly uses levels 2–4 and their expansion. That
is where the faults start, so the candidates are below.

## What the v5 read-back checks, and what it does not

The full read-back of v5 ([CZECHIA.md](CZECHIA.md), "The disc") is
structural: every border slot of every changed tile names a node **at the
same place**, every path of levels 2–4 expands over detailed links from one
end of its link to the other inside the first bands, POIs and house numbers
sit on links, members, CRCs and MD5s are right.

Not checked anywhere:
- whether the node a slot names **has a link** at that level;
- whether the class ≤ k networks are connected **across the 66 tiles**
  (only inside Luxembourg's three tiles and inside single tiles,
  [ATTRIBUTES.md](ATTRIBUTES.md));
- whether a route between two places in different tiles exists on the
  built data at all (no route search runs on the built image);
- how much the unit has to hold along a route compared with V19's largest
  tiles and units;
- the `ED722.xah` tables that were never decoded.

## Candidates, most likely first

### 1. Crossings at levels 2–4 keep V19's slots on a new network

`osm_xac.build_group` keeps the **old** crossings at the long-distance
levels: new border pairs between Czech tiles exist at level 1 only (1,402
on v5), and every old border node keeps the slots it had on V19. The roads
behind those slots are chosen anew:

- **Level 2**, per tile (`level_selection`): through routes between the
  tile's old level-2 border nodes. An old level-2 border node that the new
  network does not reach (its OSM road is off, cut off, or one-way the wrong
  way) is still written, as a node **without links**: `level2_tile` adds
  every old border tail that is not on a run as an isolated node
  ("every old level-2 border node stays"). The same code writes levels 3
  and 4.
- **Levels 3 and 4**, over the region (`group_selection`): through routes
  between the group's **outer** border nodes only. A crossing between two
  Czech tiles that has a level-3 slot is joined, but it is not a terminal of
  the search, so it is on level 3 only if some route between two foreign
  crossings happens to pass it. On V19 the slot would not exist then. On v5
  the slot stays, and the node is isolated at level 3 (and 4) on both sides.
  The group itself also differs: V19 chose region 6 (Czechia, Slovakia,
  Poland, Hungary, the Baltic states, the Balkans) as one group, v5 the
  Czech tiles alone, so every crossing into Slovakia and Poland became an
  outer node.

So on v5 a slot of level k can lead to a node that has no link at level k:
a dead end that V19 never has. If the router changes from a detailed tile
to a level-2/3 tile (or back down near the destination) at such a crossing,
that way is closed; if all crossings it considers around one end are like
that, the route fails. This fits fault 2 (a medium route that has to climb
from the detailed start area to the next level) and fault 6 (a long route
whose higher-level part reaches the destination area but cannot come down
to the detailed tiles, or the other way round). How many crossings are
affected is unknown; nothing counts isolated nodes per level.

**Fix direction:** restore V19's rule that slot k is set exactly where the
crossing road is in level k, on both sides. Either make every crossing that
keeps a slot a terminal of the level's search (level 2 already does that;
levels 3/4 would search between all crossings of the level, inner ones too,
which makes them larger), or choose the levels first and then **clear the
slots** of crossings whose road is not in the level, in both tiles
(`set_border_slots` already writes all four slots of a node). The second is
closer to V19 and keeps the levels small. Then let new border pairs take
the slots of the levels their road is in (today they are level 1 only), so
that a bypass or a rebuilt junction on a main road can carry levels 2–4.

### 2. Class networks are made whole per tile, not across tiles

`attribute_encode.connect_classes` runs inside each tile when its links are
prepared. A part of the class ≤ k network that reaches a border node never
sinks and is not joined further, because "it may be the network coming in
from the next tile". Nothing checks that it is: each tile classes its side
of a crossing on its own, so the same road can be class 1 on one side of a
tile edge and class 3 on the other, or a main-road stub can run up to a
crossing whose other side is a local road. Luxembourg was measured across
its three tiles (1–4 pieces per class, the largest holding almost all
length); Czechia's 66 tiles together were never measured.

Where the class ≤ k network is cut, the router at level k cannot get
through, although every road is there: the same kind of failure as the
roads that dropped out of level 2 before the class rules
([HARDWARE-TESTS.md](HARDWARE-TESTS.md), `luxembourg-osm`: "a long route ...
may leave the main road for no reason or fail"). This fits fault 2 if the
destination's main roads in Praha, or the home area's, form a piece that is
not joined to the country's network at the level the router uses there. It
also feeds candidate 1: the level searches run per class level, so a class
break moves roads out of levels 2–4.

**Fix direction:** after the tiles have agreed their edges (`_agree`), run
the class rule once more over the joined graph of all tiles of the group
(border pairs joined, as `group_selection` does), and make the two sides of
every crossing agree on the class; then check, as the read-back does for
slots, that every class ≤ k network has as many pieces as on V19.

### 3. More to hold along a route than V19 ever needs

The unit keeps only parts of each tile along a route, chosen from a memory
profile it computes from the free memory
([archive/REA-CORRIDOR-LOADING-SCHEDULE.md](archive/REA-CORRIDOR-LOADING-SCHEDULE.md)).
Built tiles are larger in exactly what it keeps:
- level-1 blocks: 1,448 for V19's 1,237 in Czechia; `CZ0A` 33 blocks;
- the first bands (levels 2–4 and the nodes one link away): the home tile
  built alone filled 8 of its 17 blocks before `c1` (3 + 1 + 4);
- levels 3 and 4: about 1.5 times V19's links in Luxembourg even with the
  group rule (`LU00` level 3 1,381 nodes for 844); Czech figures were not
  reported;
- `ED722_4.b`, the file that holds every tile's level-4 unit, grows by the
  difference.

None of these is checked against V19's largest values. A route that needs
more than the unit can hold may be calculated on the coarse levels and then
not expanded or drawn, which fits fault 6 better than any other candidate
(guidance starts, the line is missing). It fits fault 2 less well (12 km).

**Fix direction:** measure first. If v5 exceeds V19's maxima, trim the
levels toward V19's size (the group rule's excess, see
[XAC-ROUTING.md](XAC-ROUTING.md); "the nodes one link away" in the bands)
and keep each tile's bands and units within the largest V19 has.

### 4. Global tables that were never rebuilt

`ED722.xah` holds `L4 LOAD TABLE`, `FE_MIX_INFO` and `VIA-LISTE`, which no
builder touches ([TILES.md](TILES.md), [XAC-WRITER.md](XAC-WRITER.md)). They
were searched for block numbers only, not for offsets or name IDs:
- **`L4 LOAD TABLE`**, by its name, tells the unit how to load level 4.
  v5 replaces Czechia's level-4 units in `ED722_4.b`, so every later unit
  in that file moves. If the table holds offsets or sizes in that file, the
  level 4 of every tile after Czechia is read from the wrong place, and
  long routes fail anywhere on any disc from OSM.
- **`FE_MIX_INFO`** appears to pair tile numbers with `ZE-NAMEN` record
  IDs (16 rows checked, [archive/MIX-NAME-IDENTITY.md](archive/MIX-NAME-IDENTITY.md));
  new street names renumber those IDs in every rebuilt tile. Likely a name table for
  long-distance guidance; a wrong name is a display fault, not a failed
  route.

**Fix direction:** decode `L4 LOAD TABLE` against the `ED722_4.b` directory
(offsets, sizes, tile numbers) on the original; if it holds offsets, rewrite
it with every level-4 change. `FE_MIX_INFO` follows the name renumbering.

### 5. A destination picked on the map

Faults 3 and 5 (position and destination snap to 2017 roads near home) are
analysed apart. If the unit cannot snap a map point in Praha to a link of
the rebuilt tile at all, the message of fault 2 could also be "no road at
the destination" rather than "no route". Old streets failed too, so this is
less likely, but the wording of the message would tell (below).

## How to tell them apart at the desk

All read-only, on the v5 image and the original ISO, with the existing
readers (`GeometryDecoder`, `higher_levels`, `xac_relayout.overlay`):

1. **Dead slots** (candidate 1). For every border node of every Czech tile
   and level k = 1–4 with a slot set: does the node have a link at level k
   in this tile, and does the node the slot names have one in the
   neighbour? Count per level, v5 against the original. V19 is expected to
   have none.
2. **Class pieces** (candidate 2). Join the level-1 links of all 66 tiles at
   their border pairs; for k = 0–3 count the connected pieces of class ≤ k,
   their lengths, and which piece holds the home area, the Praha district
   and Brno. The same on the original.
3. **Levels joined across tiles** (candidates 1 and 2). Join each level's
   links of all tiles at the crossings that have that level's slot; count
   pieces per level and the tiles each piece covers.
4. **A route on the built data** (all of the above). Run the project's own
   search (`higher_levels`, `route_search.c`) from the home area to the
   Praha district and to Brno: first on detailed data only, then with
   tiles beyond the start's and destination's at level 2, 3 or 4, changing
   level only at crossings with both slots. If it fails on v5 and not on
   the original, the failing crossing or class break names the cause.
5. **Sizes** (candidate 3). Per tile and level: nodes, links and bytes of
   the level-2/3/4 units; bytes before `c1` and `c3`; the size of
   `ED722_4.b` and of the region containers; each against the largest value
   on the original disc.
6. **`L4 LOAD TABLE`** (candidate 4). Its bytes on the original, read
   against the `ED722_4.b` directory; and whether any of its values equals
   an offset that moved on v5.

1–3 and 5 are counts over decoded data (minutes each); 4 needs a small
driver around the existing search; 6 is format work.

## What to note in the next car test

- The exact wording of the message of fault 2 (a photo), and whether it
  comes at once or after a calculation.
- For the Brno route: are turns announced, are the distance and arrival
  time shown, does the line appear after a few minutes, or at another zoom?
- Routes from home of growing length, to find where they start to fail:
  a village in the next tile, a town 8–10 km away, the edge of Praha by a
  main road, Praha centre, then 50 km. (The tile of each place can be read
  from `ED722.ras` at the desk; a list can be prepared.)
- The failing destination entered by address instead of on the map.
- A route that stays far from home (Praha → Brno, picked as start and
  destination if the unit allows a chosen start).
- The same two routes on the original disc, as the baseline for timing and
  messages.

If the desk checks find nothing, discs that isolate the parts help: the
home-tile disc (one tile from OSM, levels 3/4 chosen inside it) and
`subset-east` (renumbering only) for the same routes.

## Order of work proposed

1. ~~Desk checks 1, 2, 3, 5 and 6~~ (done Dec 7 evening, "Measured").
2. Check 4, the route search on the built data from the home tile to
   `CZ0A` and `CZ09`, changing level only at live crossings: does
   avoiding the dead slots alone still find both routes, and does using
   them fail as the unit did?
3. **The fix (approved Dec 7, done for the dead slots).**
   `osm_xac.clear_dead_slots` runs at the end of `build_group`: it finds
   every node with a border tail and no link at its level in the built
   tiles (levels 1–4, both copies of level 4), and empties every slot
   that names one, in the built tiles and in every tile their slots name
   (foreign neighbours included). That restores V19's invariant without
   laying out a block again; the link-less nodes stay where they are, with
   nothing naming them. The build reports it as `report["dead_slots"]`.
   `subset.check` (the read-back) now counts `dead slots`, which must be 0
   on a build (counted, not refused, so v5 and older can still be read).
   Tests: `tests/test_dead_slots.py`; on the ISO, the original's
   Luxembourg tiles and neighbours have no dead node and no dead slot.
   Not in this fix, as follow-ups: new border pairs with slots at the
   levels their road is in (more crossings, not needed for the faults:
   each level is connected and live crossings remain on every edge), and
   the motorway class breaks (Ostrava, D3; a class-0 rule over the joined
   tiles). Keeping a node where a run's direction of travel changes is in
   the roundabout fix (branch `claude/project-thread-1bvkj4`). Then:
   rebuild Czechia's routing from the cache, run check 1 on the image
   (expected: no dead slot at any level), and a new image for the car.
4. If the car still fails long routes after that: read in the firmware when
   the router changes level and what each failure message means (REA,
   Rizin; the step ROADMAP marks for the stronger model).

## The Brno route that avoids the D1 (`czechia-osm` v6, Dec 13)

The second car test ([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm`
v6 in the car", fault 2): home (north of Praha) → Brno is calculated, but
not over the D1 from Praha. The unit took the D4 south, minor roads east
over the Vltava to road 3, the D3 south, minor roads east again, and joined
the D1 only near Želiv (about km 80–90). The checks below were run on the
v6 image and on the original, over the 66 Czech tiles (scripts on the build
Mac, outside the repository).

### What is right on v6

- **The D1 itself.** Both carriageways from the Praha ring (D0) to Brno at
  level 1: 892 links towards Brno, 885 towards Praha, no gap, all class 0,
  one-way the right way, speed category 2, nothing closed; cost per metre
  as on V19.
- **The tile edges.** The D1 crosses seven edges each way; every crossing
  is an old border pair with all four slots set, on both sides, each
  naming a node with links at its level, as on V19. No new (level-1-only)
  pair.
- **Levels 2–4.** The D1 is in every level, class 0, without a hole, in
  both directions, joined at the slots; the stored run costs are 1.04
  times the sum of the detailed links' costs; the chain records agree with
  their chains. (v6 cuts it into 85 level-2 links towards Brno, V19 51.)
- **Cost alone.** The project's own search with the unit's cost tables,
  on level 1 of all tiles and on the tiles at levels 2, 3 and 4 joined at
  their slots, takes D8 → Praha → D1 every time (232 km).

### What is wrong: the class networks cannot be driven

The router's level k drives only links of class ≤ k
([XAC-ROUTING.md](XAC-ROUTING.md)). "Measured" above counted the pieces of
those networks without the direction of travel. With it (one-ways
respected, closed links left out, every crossing abroad joined to one
outside place):

| Links of class | V19: strongly connected pieces | v6 |
|---|---|---|
| 0 | **1**, 2,444 km, all of the length | 60; the largest holds 239 of 2,633 km (9 %) |
| ≤ 1 | **1**, 8,399 km | 142; the largest 82.6 % |
| ≤ 2 | **1**, 22,500 km | 165; the largest 97.0 % (707 km outside) |
| ≤ 3 | **1**, 58,548 km | 188; the largest 99.1 % (533 km outside) |

On V19 every link of a class network is reached from every other over
that network, for every class. On v6 a motorway is a pair of one-way
chains that nothing of class 0 joins to the next motorway: at class 0
nothing on the Praha side reaches the D1 (only 2,253 nodes do at all,
none of them on the D0, D4, D5, D8, D10 or D11), while the D1's piece does
reach road 3, the D3 and Brno. That is the route the unit found: it could
meet the D1 only from there. A search whose class limit falls with the
distance from both ends finds no route on v6 once class 0 is asked for
beyond 20 km (V19: 234 km over the D1), and the D1 again at class ≤ 1; it
does not give the unit's exact route, whose level rule is still not read
in the firmware.

Three sources, measured:

1. **A main road that inherits a closed 2017 link.** 667 pieces of
   motorways, trunk and primary roads (93 km) carry a class two or more
   below their road: 278 motorway, 175 trunk and 106 primary pieces of
   class 6. They lie on 2017 links that were under construction, closed
   carriageways or side roads (`attribute_encode.match_segments` takes the
   nearest link). Three are on the Praha ring at the D1 junction (568 m,
   142 m and 117 m), where V19 had extra class-6 carriageway links 14–16 m
   beside its class-0 ring and OSM's ring now runs on them; 2.5 km pieces
   of the D1 near Přerov, 1.9 km of the D3, 1.2 km of the D4.
2. **Slip roads.** On V19 a chain of slip roads between two roads of
   class k has class k (300 of 304 chains with equal ends), and between
   roads of two classes it is never below the less important one. On v6
   the chains that inherit a word mostly keep that (80 of 86 between
   class-0 roads); those coded from the templates do not (36 % at the
   less important end's class; between two class-0 roads 4 of 11 are
   class 0). In Praha 4.6 km of V19's class-0 motorway slip roads and
   4.6 km of its trunk slip roads are class 1–6 on v6; the through roads
   themselves (ring, Jižní spojka, Štěrboholská, 5. května, Brněnská) kept
   class 0.
3. **No rule over the tiles.** `connect_classes` makes each class network
   one piece per tile, without the direction of travel and without the
   neighbours: a part that reaches a border node is taken for the network
   coming in from the next tile.

### The fix (Dec 13)

Rules in `attribute_encode`, run from `osm_xac`; tests in
`tests/test_attribute_encode.py` and `tests/test_osm_xac.py`:

1. **`may_inherit`** (`far_below`): a main road (motorway to tertiary,
   slip roads apart) does not take the word of a disc link of class 6 or 7
   unless OSM restricts the road, and a motorway, trunk or primary road not
   that of a link two or more classes below it. The piece is coded as a new
   road (the nearest matched piece of its way, or the templates).
2. **`ramp_classes`**: a slip road that is below both roads it joins
   rises to the less important of them, chain by chain, per tile
   (`osm_xac.new_tile_input`, after `even_classes`).
3. **`connect_directed`**, run once over the main roads of all tiles of a
   build (`osm_xac.group_classes` in `build_group`, between the tiles'
   inputs and their level 2). The tiles are joined at their old border
   pairs and new border pairs. An old border node without a partner in
   the build leads outside; the nodes within 300 m of each other are one
   crossing (the two carriageways of a motorway at the border), and every
   crossing is its own outside place. For k = 0…3: the core is the largest
   strongly connected part of the class ≤ k links. Every stranded part
   looks for the cheapest way from the core to one of its links and back
   over lower pieces, which rise to k. Length counts a twentieth for a
   road that is of class k or better by OSM's type (a motorway at k = 0),
   once for a main road one class below, twice for other main roads, four
   times for the rest; the way may cost up to half the part's own length
   (at least 300 m, at most 40 km). A part still stranded sinks a class
   and is looked at again one level down, unless it touches a crossing or
   is longer than a tenth of the core.

   One outside place for all crossings is wrong here: with it the D3 and
   road 3 south of Praha (306 km) counted as joined to the rest through
   Austria, and a 55 m gap in it stayed.

The tile's input is cached as the tile made it (`-base`), and the
classes chosen over the group go in when it is loaded; the level-2 links
and every later stage are named by them.

**V19 is the rule's fixed point.** The 66 original tiles (2.3 million
links, 223 border nodes abroad in 197 crossings) go through
`connect_directed` with no change at any level. With one place per
crossing V19 still has one piece per class; the only part outside it is
80 m of class 2 at one border bridge.

On the Czech tiles from OSM (measured on the tiles' inputs, before and
after the rule, one place per crossing):

| Links of class | before: pieces, km outside the largest | after |
|---|---|---|
| 0 | 36, 1,256 km | 3, 10.1 km of 3,006 |
| ≤ 1 | 78, 563 km | 3, 17.7 km of 9,848 |
| ≤ 2 | 113, 277 km | 3, 3.2 km of 24,166 |
| ≤ 3 | 139, 230 km | 9, 8.1 km of 60,447 |

What is left outside are stubs at border crossings whose road is more
important at the border than inland (the D3's last 9 km before Austria
the longest), which the disc has too. 8,709 of the 773,294 main-road
links change. No road that is not a motorway or its slip road rises to
class 0, and roads that are neither motorways nor trunk roads rise only
in short pieces (slip roads, junctions). What sinks from class 0 are carriageways of motorways opened since
2017 that no class-0 road reaches yet (D35 east of Hradec Králové to
class 1), the old main road beside a new motorway, and dead ends.

**A motorway with a lower class is a gap, however short the part
beyond.** The third build still had one carriageway of the D11 north of
Hradec Králové at class 1 for 5 km (pieces lying on an old trunk road's
links, and pieces numbered D11;D35 that `even_classes` gave the D35's
class), between a short class-0 stub after the last exit and the new
motorway. Half the stub's length did not pay for 5 km, so stub and gap
stayed class 1 while the old road beside the motorway is class 0, and a
search limited to class 0 left the motorway there. Hence the twentieth
above. It also makes the D1 between Vyškov and Hulín class 0 (V19: class
1, when the D1 ended there; OSM has it complete, and its new class-0
pieces towards Přerov were stranded): 112 km of motorway rise from class
1 to 0 by it. V19's other class-1 motorways (D4, D6, D7, D10, 1,049 km
in all) stayed as they are, as nothing of class 0 is stranded on them;
since Dec 23 they rise too (next paragraph).

**Every motorway enters the rule with class 0 (Dec 23).** The rule joins
what is stranded; a motorway of class 1 between two parts that are
joined another way stays a gap. Poland's S61 (opened to 2025 from Łomża
to Ełk) had class 1 in three tiles without a motorway on the disc, and
Suwałki → Warszawa went via Białystok, 325 km instead of 294.
`osm_xac.low_motorways` therefore gives every motorway of class 1–5
that OSM does not restrict class 0 before the rule runs, whether the disc
has a road under it or not. To raise only the pieces without a disc road is not enough:
one motorway then has two classes, and in Czechia the new pieces of other
motorways joined the D1 beyond Hulín to the network, so the D1 from
Vyškov to Hulín was not needed and stayed at class 1. What joins no
class-0 road still sinks. Czech motorways, km of links (both
carriageways) at class 0, on the inputs of the v9 build:

| | v9 | only pieces without a disc road | every motorway |
|---|---|---|---|
| D1 (737) | 737 | 663 | 737 |
| D4 (152) | 0 | 0 | 150 |
| D6 (221) | 0 | 125 | 125 |
| D7 (125) | 0 | 0 | 77 |
| D10 (141) | 0 | 0 | 132 |
| D35 (254) | 57 | 138 | 194 |
| D48 (131) | 34 | 34 | 131 |
| D49 (33) | 0 | 33 | 33 |
| D55 (100) | 42 | 99 | 99 |

The parts of the D6, D7 and D35 left at class 1 are sections no class-0
road reaches yet.

On a full Czech image with the rule (Dec 24) the original software, in
the emulator, calculates 16 long routes over exactly the roads it takes
on v9, link for link: Praha to Ostrava, Olomouc, Brno, Trutnov, Liberec,
Chomutov, Karlovy Vary, Cheb, Strakonice and České Budějovice, Brno to
Ostrava and Zlín, Plzeň to Ostrava, Hradec Králové to Olomouc, Liberec to
Brno and Strakonice to Chomutov. So in Czechia the rule breaks none of
them and improves none either.

In Poland it does what it was made for. On an image of master 23c3128 with
the rule (Dec 24), against the Polish image of Dec 16 without it, both in
the emulator:

| | Dec 16 | with the rule |
|---|---|---|
| Suwałki → Warszawa | 324.6 km | 287.8 km |
| Warszawa → Suwałki | 325.3 km | 289.2 km |
| Suwałki → Kraków | 624.0 km | 587.2 km |

The other nine routes take the same roads on both: Ełk and Białystok to
Warszawa, Warszawa to Gdańsk, Kraków, Wrocław, Lublin and Rzeszów, Katowice
to Gdańsk and Lublin to Rzeszów. No route has a link against its one-way
direction. Not yet checked: the car.

**Not solved: a new border crossing.** A road that reaches the border
where the disc has no border node (the D11 at Královec, the I/6's new
carriageway at Pomezí) ends there: the region beyond is not rebuilt, so
there is no border pair. Its last stretch is a dead end for the router
and sinks to class 4. Routes abroad use the 2017 crossings.

### New motorways coded as restricted roads (found by the same check)

After the rule, 137 km of motorways and trunk roads were still class 2 or
lower, among them **19 km of open motorway at class 6**: the D11 north of
Hradec Králové and the D55 at Otrokovice, every link a plain template
piece, one-way and open. The cause is the tile's learned templates
(`Templates.learn`, from every disc link matched to an OSM way). In a
tile whose only motorway in OSM was opened after 2017, the disc links
under it are the building site's class-6 roads, so "motorway" learned
class 6 there. Five Czech tiles had learned such a class for a main road
type OSM does not restrict. No route could use these sections at any
level above the lowest, and the motorway beyond them was cut off and
sunk.

Fix: `Templates.learn` takes neither class nor speed from a link
`far_below` the OSM road (the `may_inherit` rule, slip roads included for
classes 6 and 7). In the other direction, a main road that OSM restricts
(`access` or `motor_vehicle` = no, private, destination: a section not
yet opened) may keep a class-6 disc word, is class 6 by the tag rule
when it is new (before: class 0, later sunk to 4), and stays out of
`even_classes`, `ramp_classes`, `connect_classes` and the group's rule,
so nothing raises it into a class network (`CACHE_VERSION` 8).

### On the image (Dec 14, the build that becomes `czechia-osm` v7)

Four Czech builds carried the rules as they grew (2 h 26 min to 2 h 53
min each on the build Mac; the tiles' inputs come from the cache when
only the group's rule changes). Read from the last image, against v6 and
the original:

- **Read-back.** 9 manifest MD5s, 1,044 members; `subset.check`: 0 dead
  slots, no `L4 LOAD TABLE` list names an absent region.
- **Class networks**, level 1 of the 66 tiles, nothing joined abroad:
  class 0 has 4 pieces, 2,830 km (94.4 %) in the largest; ≤ 1: 99.2 %;
  ≤ 2: 99.8 %; ≤ 3: 99.9 %. Every part outside is a carriageway or stub at
  a border crossing (the D5's carriageway from Germany is 148 km of them:
  one-way, entered only at the border). v6: 60 pieces at class 0, 9 % in
  the largest.
- **Class 0 from anywhere to anywhere.** 16 places on the D0, D1, D3, D4,
  D5, D8, D10, D11 and road 3 all reach each other over class-0 links
  (v6: nothing on the Praha side reached the D1).
- **The D1.** Class 0, drivable and without a hole in both directions at
  levels 1 to 4, the same spans as on v6 (level 2 now 67 links towards
  Brno; v6 85, V19 51).
- **Home → Brno**: 232.1 km over D8, Praha and 175 km of the D1, in the
  plain cost search, with class 0 only beyond 20 km from both ends, with
  class ≤ 1, and in the search whose class limit falls at 2, 5, 10 and
  20 km (v6: no route in that one; V19: 233.8 km).
- **The new motorways.** Praha → Trutnov and Praha → Jaroměř stay on the
  D11 to its end, also in the falling-class search (on the third build
  it left the motorway at Hradec Králové for the old road); Hradec
  Králové ↔ Jaroměř over the D11; Otrokovice ↔ Uherské Hradiště over the
  open pieces of the D55.
- **Slip roads.** A template slip road has the class of its less
  important end in 80 % of the chains (v6: 36 %).
- **Totals.** Level-1 links of class 0: 21,809 (v6 18,276), class 1:
  70,358 (67,392); the long-distance levels are smaller, as fewer class
  changes cut the runs: level 2 46,503 links (48,261), level 3 11,490
  (12,878), level 4 3,372 (4,105). On the image 120 km rose to class 0
  and 70 km sank from it.
- **Route line.** `gdb … refs`: route reference tables OK; the link of
  the short-route loop (fault 4 of the same test) resolves to the through
  road's map element.

**The original software agrees.** The disc's own navigation program,
run on the image in the emulator of `tools/sh`
([tools/README.md](../tools/README.md)), calculates home → Brno as
235.2 km: D8, Praha, 176 km of the D1.
On the original it gives 233 km over the same roads, and on v6 it gives
the car's detour road by road (317.7 km). So the desk now has the search
the plain cost searches could not reproduce, and it takes the D1. The
car has the last word.

### A road that crosses a tile edge at a new place (Dec 14)

The same emulator run found what the class rules cannot repair. Praha →
a town north of Hradec Králové leaves the D11 at the D35 junction, goes
through the city on roads 37, 31 and 11 and joins the D11 again at the
next junction north (146 km; the original, which has no motorway there,
140 km over the old road). Level 1 is right there: 27 km of class 0 in
both directions. But the D11 crosses the edge between two tiles where
the 2017 disc has no border node, and a new border pair has a slot only
at level 1 (`osm_xac.NEW_BORDER_TAIL`). At levels 2 to 4 the motorway ends
at the tile edge on both sides, so it is no through route of those levels
between its last junction before the edge and the first after it, and the
long-distance search crosses on the old roads.

Counted on the image: 1,396 new crossings, all with a level-1 slot only.
26 of them carry a class-0 road (the D11 here, the D1 at Hulín, the D3
twice, D5, D46, D48, D55), 44 a class-1 road (D35, D10, D7, D4, D48,
roads 8, 16, 20, 34, 6), 25 class 2, 18 class 3. A second kind: an old
crossing on a link that was class 6 in 2017 (a motorway not yet open)
keeps that link's slots, levels 1 and 2 only, though the road is class 0
now.

What the original gives its border nodes, by the class of the link there
(Czech tiles, level 1):

| Class | levels 2, 3 and 4 | 2 and 3 | 2 only | none |
|---|---|---|---|---|
| 0 | 240 | 12 | | |
| 1 | 371 | 123 | 22 | |
| 2 | 80 | 326 | 615 | |
| 3 | 64 | 37 | 2,328 | |
| 4 and lower | 4 | | 2,330 | 353 |

So nearly every crossing exists at level 2, and a motorway's at every
level.

**The fix** (`osm_xac.build_group`). The mechanism existed for the new
pairs between the halves of a split tile; it now serves every pair:

- A new border node is a border node of **level 2** in its tile's own
  search (`level_selection`, `also`), as nearly every one of the disc's
  is.
- At **levels 3 and 4** a new pair is one place in the search over the
  tiles (`group_selection`, `joins`).
- So is an old pair **whose road has changed** (`_changed_at`): a link at
  the node has no disc link under it (a road built since, or one that may
  not take the disc link's attributes, `attribute_encode.may_inherit`), or
  a class rule gave it another class. 275 of the 3,339 old pairs between
  two Czech tiles: 250 with a new link, 43 with a class from the rule over
  the group.
- A pair whose road is chosen at a level on both sides gets its slots for
  that level (`mark`, the placeholder in the tail, the last pass of
  `build_group`); an old pair is then written like a new one.

**Why not every old pair.** The first build joined every old pair at
levels 3 and 4, since the slots of 2017 say nothing about today's roads.
Level 3 came out 47 % smaller in links, and 115 old crossings lost a
level, main roads between towns among them (I/12 Praha–Kolín, I/16, I/27,
I/38: no level-3 road within 6 km). The same search run on the original
itself (66 Czech tiles, level 3 inside the disc's own level 2, 56 min)
shows that this is the rule and not the build:

| Level 3 on the original (173,815 detailed links) | pairs joined where both have the slot | every old pair joined |
|---|---|---|
| chosen | 220,802 | 140,485 |
| in both | 151,333 | 123,487 |
| extra | 69,469 | 16,998 |
| missing | 22,482 | 50,328 |
| of the 492 pairs the disc has at level 3: kept | 478 | 379 |

So the disc's level 3 is **not** only the through routes between the
outer border nodes of the group: with every crossing open, that search
drops 113 of the disc's own crossings and 29 % of its level 3. The rule
with the disc's slots fits only because it is circular (routes must cross
where the disc crosses). What else feeds the disc's level 3 is open
([XAC-ROUTING.md](XAC-ROUTING.md), "The group rule, checked"); at level 4
both variants miss about 55 of the disc's 335 pairs. Until that is
known, the disc's own choice stands wherever the road is still the
disc's road, and only changed roads are decided again. The original run
through this rule is unchanged, since none of its roads has changed.

A fault found on the way: `build()` reads every old border node's slots
again before the layout (the neighbours laid out earlier have moved) and
dropped the marks with them, so an old pair that gained a level got no
tail there and the road was cut at that edge (118 nodes at level 3, 128
at level 4 on the first build; `_with_marks`).

And a property of the disc met on the way: a slot need not have a twin.
163 old Czech border nodes have a level-3 slot on their level-1 tail but
no level-3 node of their own at the place (all with slots for levels 1 to
3; none at level 4): the slot leads from the tile's level 1 into the
neighbour's level 3, whose node there has a tail without a level-3 slot
back. Where the road of such a pair changed and both tiles now take it at
level 3, the node without a twin gets a level-3 node with a tail too, and
the pair its slots on both sides (5 places on the Czech build;
`build_group`, `tails`).

**On the image** (Dec 14, the build that becomes `czechia-osm` v8;
against the v7 build):

- 0 dead slots; level 1 identical to v7 link for link (2,527,102 links),
  so the class networks are the same.
- New crossings (1,396 places, 2,802 nodes), by the node's slots: levels
  1–4 86, 1–3 150, 1–2 1,632, level 1 only 934 (v7: all level 1 only). Of
  the 26 class-0 crossings 19 have every level and 7 levels 1–3; the six
  of the D11 at Hradec have every level.
- Old crossings: 100 places gained a level, among them the 8 of the D11
  at Hradec (levels 1–2 → 1–4) and the 12 of the D1 Vyškov–Hulín (1–3 →
  1–4); 33 lost one, nearly all a class-1 road's level-4 slot that the
  search does not keep on the original either. Old places on a main road
  with fewer levels than the original gives its class: 42 (v7: 65).
- The D11 from Praha has every tile edge at all four levels in both
  directions; the D1 has no hole at any level.
- Size and pieces of the long-distance levels (km of links, strongly
  connected pieces with the tiles joined at slotted pairs):

| | level 3 links | km | pieces | largest | level 4 links | km | pieces | largest |
|---|---|---|---|---|---|---|---|---|
| original | 8,494 | 14,696 | 22 | 98.2 % | 4,208 | 8,826 | 10 | 95.1 % |
| v7 | 11,490 | 20,525 | 2 | 99.7 % | 3,372 | 9,057 | 2 | 95.7 % |
| v8 | 12,104 | 21,554 | 2 | 99.7 % | 3,356 | 9,053 | 2 | 97.9 % |

  Level 2: 52,597 links (v7 46,503, the original 49,943), since the new
  border nodes are ways into their tiles now.

**The original software agrees** (emulator, [tools/README.md](../tools/README.md)):

| request | v7 | v8 |
|---|---|---|
| Praha → a town north of Hradec Králové | 146.6 km, through the city | 139.6 km, on the D11 (the original: 140.5 km on the old road) |
| Praha → Trutnov | 145.6 km over Jičín | 153.6 km, D11 for 113 km to its end, then road 37 |
| Brno → Ostrava | 173.3 km over Olomouc, as the original | 171.8 km, all on the D1 over Hulín and Přerov |
| home → Brno | 235 km over the D1 | the same route |

Seven more requests give v7's route link for link (Praha → České
Budějovice, Plzeň → Praha, Praha → Kolín, Kolín → Jihlava among them);
Mladá Boleslav → Slaný differs on its last 9 km.

**Still open.** 150 level-3 links end at an old crossing that has no
level-3 slot (157 on v7): dead ends of a tile's own level 3, as the
searches leave them. A road that reaches the country's border at a new
place still ends there. And the rule itself: what the disc's levels 3 and
4 hold beyond the through routes of the group.

## Two detours on the Czech, Slovak and Hungarian disc (Dec 25)

A check of long routes between large towns, run in the emulator on an OSM
disc of Czechia, Slovakia and Hungary against V19, found most routes
within 3 % of V19's length (the new D1 tunnels at Žilina and the R4/M30 at
Košice–Miskolc are improvements). Two were not.

**Ostrava → Žilina, 132.6 km against 108.8.** From about 2 km away the unit
would not drive road 11 south of Brodno into Žilina: a route from Brodno
to the town took side streets or a 24 km loop over the D3, and a start
1.5 km before the junction gave a 28 km route. Short routes near the place
were direct. The unit's own search was tested on copies of the image with
single words changed: the link of road 11 into the town (2017's class-6
slip road there, whose words the new road inherited and kept at class 0)
carries **pair word 0 bit 12**; with that bit cleared every route is direct.
V19 sets the bit only on roads of class 3 to 6 (13 tiles of eight
countries: none of 11,753 links of class 0–2 with pair words, 1,013 of
25,549 of class 3–6, most class-6 slip roads among them), and the unit
avoids such a link far from start and destination, as a road for local
traffic. The tile writer now leaves the bit off a link of class 0–2
(`attribute_encode.pair_for_class`); the image had 67 such links in the
Žilina tile alone.

**Szeged → Debrecen, 251.2 km against 217.6**, with an 11 km out-and-back
at Hódmezővásárhely. The junction of the new road 47 bypass and road 45
(not in V19) is legal at level 1, and short routes through it are direct.
But the level-2 network had only the slip road from road 47 westbound to
road 45: the selection of the long-distance levels
(`higher_levels.transit_links`, `transit_marks`) ignored turn
restrictions, so for traffic from the west it took the forbidden U-turn
onto that slip road (OSM `only_straight_on`) and left out the legal slip
road to the south roundabout. The unit knows the restriction and turned
at the next roundabout east. The searches (Python and compiled,
`ntg1_through_turns_1`) now skip forbidden turns at every level; with
them the same search takes the legal slip road.

## Islands and ferries (Dec 28)

**Crete had no route of 80 km.** On the Greek images up to `lv4f-GR` the unit
found no route from Iraklio to Rethymno (V19: 81.8 km): its search gave up
after about 17,800 expansions. Far from the ends of a trip the unit drives
only links of class 0–3, and Crete had none, at any level: V19 has 359 km
of class 1, 725 km of class 2 and 3,470 km of class 3 there.

The cause is the search over the group's class networks
(`attribute_encode.connect_directed`). A part of a class network that no
road joins to the largest one sinks by a class, level after level, unless
it leads outside the build or is longer than a tenth of the core. On V19
an island's network leads outside by its ferries. A build writes none
(OSM's extracts hold roads alone), so every island was a stranded part and
all its main roads ended at class 4.

**The rule.** Where a ferry of the old disc landed, the roads lead
outside too:

- `osm_xac.ferry_landings`: the places where a ferry or car train of the
  old tile (pair word 1, bits 10 and 9) meets a road, and its ends at
  border nodes, each with the ferry's routing class. V19's Greek tiles
  have 205 landings; Iraklio's is of class 1, Souda's of class 2.
- `osm_xac.port_landings`: an end at a border node that the neighbouring
  tile has as a road is a port too. The ferries lie in large tiles of the
  sea: Iraklio's ends at a border node between the Aegean's tile `GR0U`
  and the town's `GR3E`.
- `osm_xac.landing_nodes`: the nodes of the main roads within 2 km of a
  landing.
- `connect_directed(landings=…)`: at each level from the ferry's class on,
  the longest stranded part with a node at a landing counts as leading
  outside, unless the core itself has a node there (the mainland's end of
  the ferry). The nearest road alone will not do: at Iraklio that is a
  connector of 19 m.

On the eleven tiles around Crete, made from the extract of Dec 2026 and
searched with a stand-in for the mainland, all 6,560 km of main roads end
at class 4 without the rule; with it 305 km stay at class 1, 628 km at
class 2 and 3,227 km at class 3.

The rule keeps the classes; it does not make the island's networks whole.
Its fragments are not joined to each other as the mainland's are, because
raising looks for a way to the core, and there is none without the ferry.

### The disc's own ferries, carried over

The island rule keeps an island's classes, but the unit still cannot
drive to the island. V19 stores a ferry as an ordinary link of level 1
with **pair word 1 bit 10** (a car train: bit 9), of any routing class,
with level marks like a road's; the tiles of the sea hold little else. A
build now takes these links over as they are.

- `osm_xac.add_ferries`: each ferry or car-train link of the old tile
  joins the new tile's input with its attribute word, pair words,
  road-number list and names. An end at an old border node is the tile's
  node for it, so a ferry still crosses to the next tile at sea. A node at
  sea, where ferries meet or bend, is a node of its own at its old place.
  A landing, where the ferry met a road or ended on its own, is tied to
  the nearest node of a road cars may use, at most 2 km away: the ferry's
  last leg ends there. The node must lead on, there and back (500 m of
  road or a border node): at Patra and Kyllini the nearest node was the
  dead end of a one-way service road. No road takes a ferry's word any
  more (`attribute_encode.may_inherit`: 80 quay links of `lv4f-GR` carried
  the ferry bit).
- `osm_xac.quays`: in a tile of the sea V19 often ends the ferry on a few
  metres of quay road that lead to a border node, and the port's roads are
  the next tile's (32 of Greece's 140 landings; 17 of `GR0U`'s 34 border
  nodes). Such a ferry lands at that border node, whatever roads the new
  tile has there. The ferry from Souda is west Crete's (`GR18`) all the
  way, and its end at Piraeus is such a quay.
- `osm_xac.port_ways`: the way out of a port has its ferry's class, as on
  the disc. OSM maps a port's roads as service roads, class 6 here, which
  no long route may take; and the class networks work on main roads
  alone, so nothing raised them. From each landing the shortest way out
  to a road of the ferry's class and the shortest way back, each at most
  3 km and each looked for on its own (a quay's roads are often one-way),
  rise to that class. For a ferry of class 0-3 that road is a main road by
  OSM's type: a street that took the old port road's class is not the
  network. `border_ports`, `port_view`: the same where the ferry is one
  tile's and the port another's. A tile without a road of the ferry's
  class passes the way on at its nearest border nodes, old and new, for
  the next tile to take up (at most four tiles in a row).
- `attribute_encode.connect_directed`: a piece says whether it is a ferry.
  The island rule then asks how far the core's roads go from the landing
  without the ferries, and a ferry's length is no part's size.
- `osm_xac.ferry_cuts`, `ferry_span`: a tile that is split takes its
  ferries in pieces. Each piece gets a cut node where a ferry crosses one
  of its lines, at one place and with one key in both pieces, so they
  become a new border node pair like a road's ends. The Aegean's tile
  `GR0U` is split at 37.1° north in every build of Greece, and the
  ferries from Piraeus to Crete cross that line.
- The map: a ferry's line has attribute bit 13 and its ports as its name
  ("PEIRAIAS-IRAKLEIO"). `gdb_country.is_road` no longer counts it as a
  road, so the disc's lines stay as they are, and the ferries are not
  among the roads drawn anew.

The unit's route option for ferries and car trains reads the two pair-word
bits. In the simulator on V19 (the option's byte set where the software
copies the route settings): Stylida to Istiaia is 61.3 km with the Glyfa
ferry and 290.0 km by road with "exclude"; "avoid" still takes that ferry.
Chania to Athens is 317.5 km by the Souda ferry and 508 km with either
option, by the shortest crossing to the Peloponnese.

Read back from a build of the twelve tiles around Crete (the eleven and
the new half of `GR0U`; extract of Dec 2026): 1,130 ferry links, 5,604 km,
24 landings tied to roads at most 306 m away. At Iraklio 723 m of
port roads rise to class 1. From the quay at Piraeus the links of class 0
and 1 reach every class-1 road of Crete in the direction of travel (Sitia
after 452 km), and the same holds for classes 2 and 3.

#### The first build of Greece with the ferries, and what it missed

`fer-GR` (Dec 28, 63 minutes) routes Athens to Iraklio over the ferry in
341.6 km (V19: 339.9), Iraklio to Thessaloniki in 837.0 km (836.5) and
Patra to Argostoli in 157.1 km (157.6); Crete and the mainland are as on
the build with the island rule alone. But Athens to Chania went by the
Iraklio ferry (477 km, V19 319 by Souda), Athens to Aegina made a detour
of 305 km, and Naxos, Andros and Corfu had no route.

The measure that showed why: from the quay at Piraeus, the links of class
k or better that can be driven there and back, over every level-1 tile of
Greece. On V19 each class is **one network over the ferries** (roads
outside it: 1, 1, 2 and 60 km for classes 1 to 4, no ferry outside). On
`fer-GR` 861 km of class-2 roads and 13,574 km of class-4 roads were
outside: Lesbos, Rhodes, Kefalonia and Zakynthos, Corfu, Paros, Andros,
Kythira. And on Chios the roads of classes 2 and 3 had sunk to 4.

| Cause | Where | Now |
|---|---|---|
| The ferry ends on a quay stub whose roads are the next tile's | 32 ports; Souda's ferry at Piraeus | `quays` |
| A street at the quay carried the old port road's class, so the way out stopped there and the island rule saw the core at the landing | Chios | main road as the target; the rule without the ferries |
| The quay's roads are one-way, in from one tile and out through another | Mytilini | each direction on its own; the way passed on at border nodes |
| The landing tied to a dead end | Patra, Kyllini | a node that leads on |

Rehearsed on the tiles of the Aegean (ten), of Lesbos and Chios, and of
the Ionian islands and Rhodes: each island V19 has roads for is in its
ferry's network at every class.

#### The build with these fixes, and the ferries' levels

`fer2-GR` (Dec 29, 60 minutes): classes 1 to 3 are one network over the
ferries, 4 km of road outside it at each (V19: 1, 1, 2 km), and 3,122 km at
class 4, of which 860 km are the islands V19 has no roads for and 528 km
were roads stored twice (below). The unit takes the ferry at V19's length
to Crete, Aegina, Andros, Paros, Mykonos, Syros, Rhodes, Kos, Samos,
Chios, Zakynthos, Kefalonia, Corfu's port and the quays of Mytilini and
Naxos; Crete and the mainland are unchanged.

It found no route from Athens to Naxos town, Santorini or Skiathos, and
drove to Kalloni on Lesbos by Kavala (1,005 km; V19 450 by Piraeus). Level
1 was whole in each case; the higher levels were not:

- A level of a build is the through routes between its border nodes. A
  ferry that ends on an island is on none: Skiathos' ferry from Volos had
  no level above 1, and its border node at sea was a dead end of level 2.
  The ferry from Piraeus to Chios was on level 2 where V19 has it on 3, so
  level 3 reached Lesbos from Kavala alone.
- Where the through routes did include the ferry, the landing was a node
  of level 2 that no road of the level reached. V19 has a short piece of
  road there at every landing: Skiathos' level 2 is the ferry, 190 m of
  road and a loop of three one-way links; Paros' the same in the island's
  tile, 90 m from the quay's border node; Naxos' a loop of 130 m.

`osm_xac.ferry_levels`: a carried ferry link is on the levels V19 had it
on (`add_ferries` notes the level), and where it lands the shortest way a
car has over the roads and back without turning on the spot
(`landing_loop`: out, round a roundabout or a block, and back, at most
3 km) is on those levels too. Two nodes inside the round stay nodes of the
level, so no link of it starts and ends at one node (V19 stores a loop as
three links). `ferry_quays`: where the ferry is the sea tile's and ends at
a quay's border node, the tile with the roads has the loop. That tile
learns of the ferry from the sea's tile in the same build; with the sea's
tile left as V19 has it (a build of some tiles only) the quay gets no loop.

**Roads stored twice.** A tile takes the OSM roads within 0.1 degrees of
its old roads, and a road there is its own unless a neighbour's old road
is nearer (`Sides`). The neighbours were the tiles whose boxes come within
3 km. Two tiles 5 km apart over a strait were no neighbours, yet each
one's roads lay within the other's 0.1 degrees: north Evia was built in
its own tile and again in the Sporades' (285 km), Skopelos in Evia's
(142 km), Thasos' coast near Kavala twice (101 km). The copies had no
ferry and no way to the network. `side_pad`: the neighbours are the tiles
within the clip margin and 3 km. Counted from V19's roads under the old
rule: 261 km in Greece (OSM has about twice that), none in Czechia.

#### The fourth build: a slot across a missing level, and Santorini's quay

`fer3-GR` (Dec 29, with the compiled search 42 minutes): the copies are
gone (class 4 outside the network 3,122 to 2,564 km), and Athens to Naxos
(245.5 km, V19 247.7), to Mytilini (409.7) and to Kalloni (447.3, V19
449.7; was 1,005) route as on V19, as do Naxos to Mykonos and Syros. Still
without a route: everything to Santorini, and Athens to Skiathos and
Skopelos.

**A border node names every level the node across has.** Volos to Skiathos
routed, Athens to Skiathos did not. West of Volos the road is level 3 in
GR3B up to the border, and Volos' tile GR20 has no level-3 unit. The unit
holds GR3B at level 3 and GR20 at level 2 on such a trip and changes at the
border node, through slot 3 of GR20's node, which names GR3B's level-3
node. V19 has 148 level-3 crossings in Greece with a node on one side only,
and at every one the other side's slot 3 names it. The build wrote, for a
pair whose node gains a level, the levels both nodes have, and so emptied
GR20's slot 3 (the one such place in Greece: of 75 one-sided crossings 73
kept V19's slot). `pair_slots`: each node of a pair gets a slot for every
level the node across exists at. Rehearsed on GR3B, GR20 and GR1Z: GR20's
slots are V19's again.

**Santorini's quay: the landings stay beside the road.** From Santorini's
port every trip routed (to Athens 337 km), none arrived, and none passed
between the ferry and the island's roads: Fira to the port 7.6 km, the port
to Fira no route, Naxos to the road 200 m above the quay no route. V19 has
two landings there, 40 m apart, with six and seven links, each joined to
the quay's road by 20 to 40 m of road. `add_ferries` tied both to the
nearest road node: eleven ferry links and two roads at one node.

The number of links alone is not what stops the unit. On the same build
routes pass from the ferry to the road through Kos' quay node of 12 links
(8 ferries) and Skiathos' of 10 (7 ferries), and on a Czech build through
road nodes of 10 links. Two things are outside V19's range at Santorini's
node and nowhere else on the build: 13 links (V19 has seven at most in
Greece, at 13 nodes) and a node record of 118 words (V19 75 at most in
Greece; Kos' node 68). Which of them it is, or a third thing, is not known.

The rule gives the quay V19's shape, which brings both back into its
range. Where the ferries of the landings tied to a road node would make
more than `MAX_NODE_LINKS` (seven) there, each landing stays a node at its
old place, and one leg, a link like the landing's main ferry on its highest
level, joins it to the road node. Rehearsed on the Aegean's tile: the
landings have six and seven links and records of 70 and 73 words, the road
node four links. The fifth build has to show that the routes pass.

Open after the fourth build: Rafina to Naxos takes Piraeus' ferry (282 km,
V19 231); a start at Mytilini's quay snaps to the ferry at the quay's
border node and sails to Chios and back (249 km, V19 39; from the town
38 km as on V19): V19 has a few metres of road in the sea's tile before the
border node.

The fifth build (Dec 29, 66 minutes, before #57 and #62 were merged in)
confirms both: Santorini port to Fira 8.8 km (V19 8.6), Fira to Naxos port
101.9 (101.7), Iraklio to Fira 135.8 (135.6), Syros to Santorini port 173.4
(173.3), Athens to Santorini 350.2 (366.3), Athens to Skiathos 400.4
(399.7) and to Skopelos 442.2 (435.8), Skiathos port to Athens 403.9
(403.4); none of these found a route on the fourth build. Of the 101 test
routes 97 find a route (83 before, 96 on V19) and none is lost; the four
without one are at Kerkyra's old town. Mykonos to Naxos port finds no
route on V19 either. So what stopped the unit at Santorini was at that one
quay node (13 links, a record of 118 words); which of the two it is stays
unknown, as each alone is passed elsewhere. Rafina to Santorini port takes
Piraeus' ferry like Rafina to Naxos (374.7 km, V19 323.7).

Not carried: ferries that OSM has and V19 has not (`route=ferry` is not
read), and a landing whose port has no way out over roads open to cars
within 3 km, which keeps its ferry and the island rule's classes. V19 has
no roads at all on some islands whose ports its ferries pass (Kea,
Serifos, Sifnos, Astypalaia, Kasos, Anafi, Kimolos, Folegandros, Leros):
the line has a bend there and no landing, so the new roads of these
islands, some 860 km, have no ferry yet.

## Search stages (Dec 29)

The Hradec Králové → Olomouc/Přerov detour (392 km against V19's 166) is
not caused by a missing road. It comes from how the unit's route search
spends its effort. Everything below was read from the V19 firmware
(`B00306710.XBD`) in the emulator (`tools/sh`).

**Stages.** The search runs in stages, each with a class limit. The
stage index is the word at `0x0c646520`, and the class limit of each
stage is in the table at `*(0x0c5e9ee8)` = `0x0c388150`: 4, 3, 2, 1,
0. The current limit is the word at `0x0c657918`. It is set at
`0x0c340300`/`0x0c340312`, called from `0x0c33fea0`. The search runs
from both ends at once. It climbs to a higher level only at tile-edge
crossings that carry that level's slot.

**Budgets.** A stage ends when its expansion counters pass a budget. The
decision is at `0x0c33fcd8`–`0x0c33fe30`. It reads the queue size
(`0x0c38301c`) and the counters `0x0c6ab322` + (`0x0c657b0c` >> 1) and
`0x0c657b0e` + (`0x0c6524a2` >> 1), and compares them with three tables
indexed by stage:

| Table | Values |
|---|---|
| `0x0c5e9f00` | 120, 120, 200, 340, 500, 400 |
| `0x0c5e9f10` | 350, 350, 450, 740, 880, 2520 |
| `0x0c5e9ef0` (queue, stage + 1) | 0, 10, 8, 8, 8, 8 |

The unit changes a few entries a little during a route (stage 1: 340 →
388, 740 → 788). Its expansion loop is at `0x0c3843e2`–`0x0c38442e`. A
breakpoint at `0x0c3843e6` fires once per expanded link, with the link
number (disc block × 65536 + offset, low bit the direction) in word 0 of
`*(0x0c6427a8)`.

**What goes wrong.** On V19, both ends of Hradec → Přerov reach level 3
by stage 1 (class ≤ 1): Hradec climbs to level 2 on I/37 south of the
town in stage 2, and to level 3 at Litomyšl and Chrudim in stage 1. On
the OSM disc, both ends use up stages 2 and 1 on level 1. They reach
level 3 only in stage 0, which allows motorways alone, so the route goes
D11 → Prague → D1. The proof: when only the stage-1 budget is doubled in
RAM (`0x0c5e9f00`[3] = 680, `0x0c5e9f10`[3] = 1480), Hradec → Přerov
drops to 173.6 km, Hradec → Olomouc to 149.3, Trutnov → Olomouc to 198.5
and Hradec → Brno to 151.5. V19 with the same patch stays at 166. The
budget lives in the firmware, so the fix has to make the data cheaper to
search.

**Where the extra expansions go.** Over the 28 ends of 14 Czech trips,
stages 2 and 1 expand level-1 links 25,403 times on the OSM disc
(`pr62-CZ`) and 18,949 times on V19. The extra expansions, by kind:

| Kind | Extra |
|---|---|
| One-way class 0–1 carriageways (dual carriageways drawn as two roads) | +2,672 |
| Roads in chains of 1–4 links, which get no wide record | +1,765 |
| Roads in no chain (rings, tile edges, access near the ends) | +1,393 |
| Junction pieces and slip roads (net) | +382 |

**Bridges.** Bridges were the largest single break in our chains. A
bridge link carries pair words (bit 30) and its neighbours do not, and
the chain rule used to stop at every change of bit 30. V19's records run
across such changes: 228 crossings at bridges in seven Czech tiles. They
never run across a change of bits 10–12, so the rule keeps those bits.
Without bit 30, the rule finds 54 more of V19's own records in those
tiles, and its share of wrong chains does not grow (`local_records.CHAIN_MASK`).

**Hradec Králové is still open.** The bridge fix brought Pardubice → Ostrava
back to 234 km (V19 236), but not the Hradec trips: Hradec → Přerov is
still 392 km. On the bridge-fix disc, Hradec → Přerov stays at 392 km
with the stage-1 budget raised ×1.25, ×1.5 or ×1.76. ×2 fixed it on the
disc before the bridge fix and was not repeated after it. So the search
work in that stage must drop by at least about 43%.

Two smaller fixes were ruled out:

- **More climb points.** A search climbs only at crossings on V19's tile
  grid that carry the slot of the higher level, and the grid is fixed.
  Around Hradec our disc has more such crossings than V19 (`CZ1J`:
  slot 2 on 168 against 123, slot 3 on 49 against 17). At every slow end
  checked, the first crossing a class ≤ 2 search reaches already carries
  slots 2 and 3. So no added slot would come sooner.
- **A leaner level 2.** Our level 2 is bigger in the number of links
  (`CZ1D_2`: 1,523 links against 1,120), but only a little bigger in
  length (1,070 km against 890). The extra links are short one-way pieces
  from dual carriageways and junctions. Making it as cheap to search as
  V19's would save about 25%.

The rest is the cost of the level-1 network, above all main roads drawn
as two one-way carriageways (`CZ1J`: 38% of class 1 is one-way, V19 20%;
`CZ18` at Přerov: 62% against 16%). Merging them into one two-way road is
the remaining fix. It brings risks for turns across the median and for
the map display, and is left for a decision.

**Measuring.** A fix can be judged without a car. For each end, note the
expansion count and the stage at which that side first expands a
level-3 link. On V19 every end reaches level 3 by stage 1. On `pr62-CZ`,
5 of 28 do so only in stage 0: Hradec, Přerov, Ostrava, Brno and
Frýdek-Místek.

## Slip roads by what they join (Dec 30)

From Hradec Králové the OSM disc went to Olomouc, Brno and Prostějov over
Prague (385, 312 and 368 km, against 140, 141 and 156 km on V19). No road
was missing.

The unit searches a long route from both ends in stages, each with fewer
classes than the one before. The stage of the classes 0 and 1 has a budget
of steps. When it is spent, the stage ends as soon as **both ends have
eight or more pieces of class 0 waiting** in their queues, and from then
on only those pieces go on, over class 0 alone. Below eight at either end
the stage runs on to a second, larger budget. This was read in the
emulator: with the count of waiting pieces held under eight, the same
disc gives the short routes.

V19 keeps the count low. Its class 0 is a sparse network, and a slip road
has the class that both roads it joins can use: of the branching places of
its class-0 network in Czechia, 324 are left at level 1. An OSM build gave
a slip road the class of the better road it touches. Every exit of a
motorway was a piece of class 0 waiting at the route's end and a branch of
the class-0 network (1,081 branching places), and near a town with a few
motorway junctions both ends held more than eight pieces before the main
roads had met.

**The rule** (`slip_class.slip_classes`, in `osm_xac.group_classes`). A
slip road takes the best class *c* at which it lies on a way, one-ways
respected and over slip roads alone, from a road of class ≤ *c* to a
different road of class ≤ *c*. A way back onto the road it left does not
count, on either carriageway. The slip roads between two motorways keep
class 0; the exit from a motorway to a class-2 road has class 2. A slip
road is a link with attribute bit 10 or OSM's `*_link` type. No slip road
rises, none sinks below class 5, and one that joins no two roads keeps
its class. Counted over V19's slip road links in Czechia, 69 % have
exactly the class the rule gives, 24 % a less important one and 6 % a
more important one.

**Before the networks are made drivable.** The rule runs before
`connect_directed`, which raises again what a class network needs. The
first two builds had it after that step (each with one more rule beside
it), and it cut the networks apart: a motorway's end turns round over its
slip roads, the largest part of class 0 that can be driven both ways fell
from 2,899 km to 1,546 km, and 22 and 25 of 37 routes were longer than
V19's (11 before). In the right order Czechia has 7,500
slip road links lowered, about 6,300 of them still after the drivable
step, class 0 in one piece of 3,758 km (3,848 km before: the difference
is the lowered slip roads), and 629 branching places of class 0.

**Measured** in the emulator on a Czech build with this rule, on top of
the chain records across bridges (#63) and the faster short joins (#65),
against the same build without it:

| Route | V19 | Without | With |
|---|---|---|---|
| Hradec Králové → Olomouc | 140 | 385 | 149 |
| Hradec Králové → Brno | 141 | 312 | 151 |
| Hradec Králové → Prostějov | 156 | 368 | 162 |
| Trutnov → Olomouc | 188 | 428 | 198 |
| Hradec Králové → Přerov | 166 | 392 | 392 |
| Jičín → Zlín | 254 | 392 | 392 |
| Trutnov → Znojmo | 240 | 350 | 350 |
| Frýdek-Místek → České Budějovice | 379 | 456 | 456 |
| Ústí nad Labem → Zlín | 387 | 388 | 396 |
| Teplice → Frýdek-Místek | 460 | 486 | 494 |

Of 45 routes compared link by link with V19's, 6 are more than 10 km
longer (12 without the rule), and no link is driven against its one-way
direction. The 16 Czech routes of the usual list stay within 3 km of
V19's, except Hradec Králové → Olomouc. No route of 37 is more than 8 km
longer than without the rule, and the search takes 5 % fewer steps on the
usual list (24,252 against 25,467; V19 20,990). Only Czechia was built.

**What is left.** Hradec Králové → Přerov still ends its main-roads stage
early: the Hradec end has nine waiting pieces of class 0 (four on the D35
towards Ostrov, four where the D11 ends, one on the D11 westwards), the
Přerov end fourteen. V19 has such motorways that end in the country one
class lower (today's D10, the D35 between Mohelnice and Olomouc, the D55,
D6, D4 and D7). The same on our disc gives Hradec Králové → Přerov in
174 km, but Pardubice → Ostrava then takes 486 km (234) and Turnov → Brno
331 km (292): our main-roads stage reaches about 35 km from each end in
400 steps, V19's about 70 km, because our main roads have about twice as
many branching places around a town (two one-way roads for a four-lane
road, with their slip roads, islands and roundabouts). That stage has to
get cheaper first.
