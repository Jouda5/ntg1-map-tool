# New streets: position and destination snap to 2017 roads (analysis, Dec 7)

Faults 3 and 5 of the first car test of `czechia-osm` v5
([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm` v5 in the car"). This
note reads the tester's photos, lists what in our build can cause them, and
the checks that tell the causes apart. No code was changed. Place names stay
in the git-ignored `outputs/HOME-TESTS.md`.

## What the photos show

Two photos at the 50 m scale (south up; 50 m is about 90 pixels):

- The **new home street** is drawn: a street that leaves the village's
  through road and runs about 150 m along a row of new houses, with three
  short side branches. It has no name label (the 2017 streets around it
  have one). About 55 m away, and parallel to it, runs a **2017 street**
  with the dark built-up area behind it (fault 4).
- **Fault 3:** the car marker stands on the **through road**, about 20 m
  from where the new street leaves it. The car was parked on the new street
  in front of the house, about 90 m away. GPS alone is rarely that far off.
- **Fault 5:** with guidance to the home address, the **foot of the
  destination flag stands on the new street**, at the middle side branch,
  where the house is. The route (300 m) runs from the marker along the
  through road, turns into the parallel 2017 street and **ends on it at the
  point opposite the flag**, 55 m from it. The new street itself, the
  nearest road to the flag, is not used.

## What this tells us

1. **The new street is in the routing tile.** The map's roads around home
   are drawn from the links of the rebuilt routing tile
   (`gdb_country`, from `report[tile]["roads"]` of `osm_xac.build_group`;
   only pedestrian streets and nothing else are drawn from OSM directly).
   So the unit's routing data has the street; it does not take it.
2. **"2017 road" is not a different source on this disc.** Every link of a
   rebuilt Czech tile comes from OSM. What still differs between a road the
   2017 data had and a new one is what the build carries over
   (`osm_xac.new_tile_input`):
   - a piece that lies on a disc link **keeps that link's attribute word**
     (`attribute_encode.inherit`, changing only one-way and speed); a new
     piece gets a **template** word, learnt per OSM road type in the tile;
   - its names come from the old link; a new street's name is **appended**
     to the tile's name table, its search-tree row, trailer and parent
     copied from the nearest named old link;
   - house numbers move from the old links; a new street's come from OSM;
   - in destination entry (LIT) an old street keeps its record; a new one
     gets a new record at the point of the street nearest its centre, on the
     block's grid (`lit_update`).
   And OSM itself often maps a new development differently: as
   `highway=service`, with `access=private`/`destination`, or not joined to
   the road.
3. Before the checks this note read fault 5 as "the new street is left
   out of the nearest-road search or unreachable", assuming that a failed
   name or number lookup falls back to the nearest road. The checks (below)
   found the street reachable and coded like its neighbours, and a stale
   name-to-block list instead, so that assumption is dropped: what the unit
   does when the lookup fails is not known.
4. Fault 3 has that cause too, plus one of its own (5 below): the photos
   were taken with the car standing still.

## Results of the checks (Dec 7, build Mac)

`tools/snap_check.py` on `test-czechia-osm-v5.iso` and the original, at the
new street's destination-entry position, radius 200 m. OSM tags were read
from the build's saved road report (`report[tile]["roads"]` keeps each
link's tags; the Czech extract is no longer on the build Mac).

- **Cause 1 (island): ruled out.** Every link of the new street and of its
  three side streets is in the tile's largest connected part and in the
  main networks of class ≤ 4 and ≤ 5. One end shares a node with the
  through road (a tertiary road, class 3); the other is a dead end. No
  forbidden turn within 300 m, on either disc.
- **Cause 2 (restricted class): ruled out.** OSM has the street as plain
  `highway=residential` (no `service`, `access`, `motor_vehicle`). Its
  links carry word `0x010110a4`: class 4, two-way, speed category 6, no pair
  words, the same dictionary entry and cost index as the 2017 streets next
  to it.
- **Causes 3 and 4 (tile, block extents): ruled out.** The links are in the
  tile that owns the cell in `ED722.ras` (unchanged from the original), in
  the same vector block as the through road and the parallel 2017 street;
  no node of the tile lies outside its block's band, on either disc.
- **House numbers are there.** The new street's four links carry 13 house
  number groups; its destination-entry record has the even and the odd
  numbers OSM has. The record's position lies 8 m from the street, on the
  same grid point as a side street's record.
- **New: the name-to-block lists are stale in every rebuilt tile.** A
  `ZE-NAMEN` name with bit 7 of its word set has a *trailer*: the list of
  the tile's vector blocks that hold the name's links
  (`address_position._name_blocks`). The firmware reads it when it looks a
  street up by name: the mapped-trailer caller turns its values into tiles
  and blocks ([REA-NAME-MAPPED-TRAILERS](archive/REA-NAME-MAPPED-TRAILERS.md)),
  and the address-position path opens the street's first road through it
  (`address_position` refuses a tile whose first trailer block disagrees
  with the name's first link, [ADDRESS-POSITION-API](archive/ADDRESS-POSITION-API.md)).
  On the original the trailer is exactly the set of the name's link blocks
  for every name (home tile 2,946 of 2,946; the densest Czech tile 4,788 of
  4,788; a Luxembourg tile 428 of 428), and no name without links has one.
  On v5 only 56 of 2,909 names of the home tile match (75 of 4,964 in the
  densest tile), and 201 names without links keep a trailer. The build
  keeps the old trailer for a name the disc had and copies the nearest old
  name's trailer for a new one (`osm_xac`, `name_order.NameRecord`), and
  nothing writes it again after the blocks are laid out. At home: the new
  street's name has trailer [4, 8], its links are in blocks 9, 12 and 14;
  the parallel 2017 street has [4] with its link in block 12 (block 4 is
  where those streets were on the original).
- Other differences in the home tile, perhaps of use for the other faults:
  111 forbidden turns against the original's 2,429; 96 connected parts
  against 21; 147 border nodes against 120.
- Found on the way: `python3 -m ntg1 lit ISO country NAME` lists only the
  first 46 Czech towns (A to AU) of 10,218 names, because `iter_names`
  stops at the end of a block.

So **fault 5** (guidance by address) has a likely cause: the unit looks for
the street's links in the blocks its trailer names, finds none there, and
ends the route by some fallback. It applies to every street of every
rebuilt tile, old names included, so guidance by address should be
unreliable everywhere on the OSM discs. **Fault 3** (the marker) is not
explained by anything decoded: the tile around home looks like the
original's. Left are cause 5 (a car standing still keeps its last matched
position) or something not decoded yet; the car checks below decide.

### Second round: a 2017 copy of the roads in the map database? (Dec 7)

The roads the unit snapped to (the through road, the parallel street) are
2017 roads, the one it ignored is new, yet in the routing tile all of them
are rebuilt the same way. So the second round looked for a copy of the
2017 roads that the build leaves untouched. None was found:

- **GDB layer 0 around home** is rebuilt for every road, the 2017 streets
  included (their polylines carry the new node positions). The new street
  has its name in the tile's strings and label priority 7, so the missing
  label in the photo is the unit's label placement, not missing data
  (a guess). No road element near home has anything besides head byte,
  class, name reference, attribute and points: nothing that could point at
  a routing link. Only the 2017 built-up area polygon is unchanged (fault 4).
- **The undecoded 225 MB region** (GDB-LIT.md, "Not decoded yet") is byte
  for byte the original's on v5. It holds two structures and a blob store:
  structure 9000 is a raster on the `ED722.ras` grid (3,626 × 4,890 cells of
  1,000 units) with run lengths per row that fit a land or coverage mask (a
  guess); structure 9200 (43 KB) is not decoded; then a directory of
  28,383 blobs (median 3,248 bytes), each with seven parts (likely one per
  layer) in a compact byte code that is not the tile element format. No
  absolute 32-bit coordinate pair within 3,000 units of home appears
  anywhere in the region, at any alignment, either byte order.
- **Firmware:** the blob getter (`CISGdbBlobDirectory`, `0c3eb2a8`) is called
  only from the GDB loading jobs (`CISGDBTask`, `CISGDBPrefetchLoadJob`); the
  destination-entry task loads blobs through the same jobs. No static call
  from positioning or route-end code was seen. Beside it the GDB opens *ref
  table* directories (`CISGdbRefTableDirectory`, 128 of them) and has
  `CIsGdbMrd`/`MrdWay` ("MRD_GetSegments") and
  `CIsGdbRouteAdministration`/`RawRoute`: probably the route line on the map
  (route segments to map lines), a lead for fault 6 rather than 3 and 5.
  Positioning lives in `DeadReckoning` (gyro, wheel, Kalman); guidance text
  speaks of "IPD Vektor" and "IPD Area" ("Sind wir im Offroad gestartet und
  befahren jetzt einen IPD Vektor?"); what IPD is is not known.

So the difference between the new street and its 2017 neighbours lies in
data or logic not read yet. Next, in order of cost: the car checks below
(minutes), then the firmware's map matcher (the code that reads
`VEKTORBLOCK` for positioning, from the `DeadReckoning` and IPD strings):
what it requires of a link (several hours).

### Third round: the firmware (Dec 7)

Read with `tools/sh` (`shdis`, `fwindex`, `xref`) on `B00306710.XBD`, base
`0x0c002000`; Rizin was not installed on the build Mac. Addresses are
firmware addresses.

**Fault 5, explained (high confidence).** Guidance to an address walks the
street's vectors with the xaclib street iterator (`get_firstvect_instreet`,
mode 2, `0c2142ae`, reached through the dispatcher `0c214bee`), and that
iterator takes the street name's `ZE-NAMEN` **trailer as the list of blocks
to search**. On v5 the new street's trailer names blocks 4 and 8, its links
are in 9, 12 and 14, so the street's vectors are not found and guidance
falls back to another road. The same holds for almost every street of
every rebuilt tile, 2017 names included (the relayout moved them all):
guidance by address is unreliable on every disc from OSM until the
trailers are rewritten.

**Fault 3, not explained by data.** The position matcher takes another
path, and the new links pass every test in it exactly as the parallel 2017
street does:

| Step | Function | What it requires |
|---|---|---|
| candidate search (`pos/SOB93xx`) | `0c2ae4ac` | links in a rectangle of ± radius around the position, from the xaclib area iterator (`0c214f66`, or `0c214d68` with a level range; next `0c214bee`); stops at 20 accepted candidates |
| area iterator | `0c21471c` | walks the blocks loaded in memory by global block id (`0c209c86`/`0c209d34`, table at `*0x0c4596c8`); skips a block by its bounds (header bytes 4–19) and by its type, `(header byte 37 >> 1) & 3`, against a mask (`0c217600`, the same test in `0c21351c`); skips a group whose 20-byte box misses the rectangle |
| link decode | `0c212d66` → `0c21351c` → `0c213112`, block fields `0c24ab48` | the link record plus its dictionary entry, with header byte 37 folded in |
| candidate test | `0c2ae79c` | class (`word & 7`) ≤ 6 and ≤ the limit; none of the override bits `0x600`, `0x18`, `0x8000000`, `0x1500000`; the `0x1c00` bits; perpendicular distance ≤ radius with the foot inside the link; heading against the one-way bits; then added (`0c2ae2ee`) |
| nearest-vector filter | `0c2e05a0` | the same kind of tests; mandatory: block type `((vinfo + 0x28) >> 9) & 3 == 1` (header byte 37) |

On v5 every block of the home tile has header byte 37 = 2 (type 1), as on
the original; block bounds and group boxes hold every node near home; the
new street's links and the parallel 2017 street's link lie in the same
block (12) and group (10), each with one payload word `0x161` (dictionary
entry 353), so class, attributes and overrides are the same. The global
block numbers moved consistently (the home tile's 4801–4817 became
4843–4860, no overlaps), and links name blocks relative to the tile's
first, so the renumbering does no harm here. The name trailers are not
read on this path.

Left for fault 3, unchecked guesses:
- **Continuity.** The matcher follows connected links; if the new street's
  junction with the through road were two nodes at one place (rather than
  one shared node) in the block, the car would stay on the through road.
  The decoded graph shows one shared node, but whether the reader merges
  co-located nodes, and the reverse entries at that node, are still to be
  checked.
- **A parked car.** At rest the GPS heading means nothing; the heading
  test and continuity keep the last matched road (cause 5).
A short drive into the street with the screen filmed tells them apart.

## Possible causes

The causes as listed before the checks; 1 to 4 are ruled out for the home
street (above).

1. **The new street is not joined to the road network (an island).** OSM
   ways often end a metre short of the road without a shared node,
   especially in new developments; `osm_tile` keeps every shared node (the
   3 m simplification never drops a junction), so a gap in OSM stays a gap
   on the disc. A route cannot reach an island, so the route search ends at
   the nearest road it can reach (fault 5 exactly), and a map matcher that
   follows the network from the through road never moves onto it (fault 3).
   The same happens if the junction node gets different z-levels or a
   forbidden turn into the street. *Check:* the street's links lie in a
   small connected part of the tile; in OSM its end has no shared node.
   *Fix:* in `osm_tile`, join a way's free end to the nearest road within a
   few metres (as `CONNECT_M` does for border nodes), and report the
   islands the build leaves; an island without addresses can be left out.
2. **The new street is coded as a restricted road.** A road the disc lacks
   gets class 6 ("local road with restricted access", speed 11–30 km/h)
   when OSM has it as `highway=service` or with `access` or
   `motor_vehicle` = `private`, `no` or `destination`
   (`attribute_encode.MINOR_CLASS`, `RESTRICTED`; ATTRIBUTES.md, "Service
   roads and tracks"). We assumed "a route may start or end on it"; the unit
   was never asked. If its nearest-road search for the car position and for
   a destination skips class 6 (navigation systems commonly skip private
   roads), both faults follow. *Check:* the class bits of the street's links
   (6 against 4 on the 2017 street) and the OSM tags. *Fix:* a named street
   with addresses on it is a local road (class 4, the template of
   `residential`) whatever its OSM type; class 6 stays for unnamed service
   roads and tracks. Car test: a destination on a service road of the
   original disc that it has as class 6.
3. **The street is in another tile than the one that owns its cell.** A
   position's tile is the owner of its 1 km cell in `ED722.ras`; a rebuilt
   tile keeps its old raster, but an OSM road goes to the tile whose 2017
   roads are nearest (`osm_tile.Sides`, a Voronoi split). Near a tile edge
   the two can disagree, and a unit that searches only the cell's tile
   does not see the street. *Check:* the tile of the street's links against
   the cell owner. *Fix:* put a new road into the tile that owns its cell,
   or give the cell to the tile that has the roads (`tile_add.ras_with_cells`
   and the tiles' `RASTERINFOS`).
4. **The block holding the street does not declare its area.** The unit
   probably finds the blocks for a position by their extents (tile boxes in
   the XAC header and `XAC-STRUKTUR L1`, the bands of each block's metric
   header). The writer computes them from the content, so this is unlikely,
   and it would show on many new roads, not one.
5. **Fault 3 only: the shown position is the last matched one.** A unit
   with dead reckoning keeps the position it matched last while the car
   stands still. If the car reached home with the original disc in, or the
   marker had stayed on the through road during the turn, it stays there.
   *Check in the car:* drive along the new street with the disc in and
   watch the marker and the current-street name.
6. **Fault 5 also needs the name and the house number in the routing
   tile.** Guidance to an address goes LIT (name, position, number) → the
   routing tile's street by name → `HAUSNUMMERN` → the middle of the first
   road of the matching group ([REA-HOUSE-POSITION](archive/REA-HOUSE-POSITION.md)).
   A tile without a `HAUSNUMMERN` section gets no OSM numbers
   (`house_numbers_no_section`). This decides *where* on the street guidance
   ends once the street is usable; it does not explain faults 3 and 5
   alone (point 3 above).

## Checks

On the build Mac, read only, from the repository root:

1. `PYTHONPATH=. python3 tools/snap_check.py outputs/test-czechia-osm-v5.iso LON LAT
   --original <V19 ISO> --osm <czech-republic-latest.osm.pbf>` with the house
   position. It prints the cell's tile, the links within 150 m with names,
   attribute word (class, direction, speed, pair words) and connected part
   (and that part at class ≤ 4 and ≤ 5), the same on the original, and the
   OSM highways around with their tags and free ends. Causes 1–3 are told
   apart by it.
2. `python3 -m ntg1 lit outputs/test-czechia-osm-v5.iso country <country> <TOWN>`:
   the new street's record, its position and house numbers.
3. In the car, independent of the data: drive into the new street with the
   disc in (cause 5); pick a destination **on the map** on the new street,
   away from any 2017 road, rather than by address (bypasses the name
   lookup: if that works and the address does not, the trailers are the
   cause); a map destination on the parallel 2017 street, which moved a few
   metres in the rebuild; guidance by address to a 2017 street in a rebuilt
   tile (its trailer is stale too).

## Fix for fault 5 (Dec 7, commit 7147d3a)

`osm_xac` writes every name's trailer from the blocks of its links once the
blocks are laid out, and none for a name without links
(`name_order.with_trailers`); `osm_xac.check_names` reads a tile back.
Checked:
- On the original disc the new code reproduces every trailer byte for byte
  (10,958,419 names in 2,843 tiles, 10,473,146 with links, exactly those
  with a trailer); `stale_trailers` finds none.
- On `czechia-osm` v5, before the fix: 119,865 of 146,213 names stale in 66
  of the 67 Czech tiles (the untouched `FRCZ` none).
- Test disc `outputs/test-home-osm-trailers.iso` (git-ignored recipe on the
  build Mac): the original with only the home tile rebuilt from OSM with
  the fix, its levels 2–4, the map of its area and the destination entry of
  its streets; one spare block number used, nothing else renumbered. No
  stale trailer on the whole disc; the new home street's trailer names
  blocks 9, 12 and 14, where its links are. In the car: guidance by address
  to the new street from a few km away must end on it; a 2017 street as a
  control. The same drive checks fault 3.

## Proposed fix (before the checks)

- **Name trailers (fault 5):** after a tile's blocks are laid out, write
  each name's trailer from the blocks of its links (in the original's
  order and encoding, `name_order`), and drop it for a name without links.
  Check on every rebuilt tile that trailer equals link blocks, as on the
  original, and add that check to the build's read-back. Small, in
  `osm_xac` / `name_order`; it applies to every disc from OSM.
- The firmware confirms it (third round): the street iterator searches
  only the trailer's blocks. That the route ended on the parallel 2017
  street, whose trailer is stale too, is the fallback's choice.
- **Fault 3:** no data fix until the car test says more. If the marker does
  not follow the new street while driving, compare what the matcher may
  read that is still the original's or not decoded (link order in a block,
  the cost and junction records, the forbidden turns).
- Then rebuild the home tile alone (a home disc, as on Dec 3) and try in the
  car: guidance by address to the new street and to a 2017 street, a
  destination picked on the map on the new street, and driving into it.
- Kept in mind for the ruled-out causes, should they show elsewhere: join
  free ends of OSM ways (cause 1), named streets with addresses as local roads
  (cause 2), new roads in the tile that owns their cell (cause 3).
