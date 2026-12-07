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
3. **Fault 5 is not only a failed name or house-number lookup.** If the
   unit could not find the street in the routing tile by name or number, it
   would fall back to the nearest road, and the nearest road to the flag is
   the new street. The route ends 55 m away instead, so the new street is
   either **left out of the nearest-road search** or **unreachable** for the
   route search.
4. Fault 3 has that cause too, plus one of its own (5 below): the photos
   were taken with the car standing still.

## Possible causes

Ordered by how well they explain both faults and how likely they are.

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
   disc in (cause 5); pick a destination **on the map** on the new street
   rather than by address (bypasses cause 6); the same on another street
   new in OSM away from home, ideally one that is clearly joined to its
   road.

## Proposed fix

Decided by the checks: join free ends (cause 1) and code named streets
with addresses as local roads (cause 2) are small changes in `osm_tile` and
`attribute_encode`, and apply to every country; cause 3 needs a rule for
roads near tile edges. Then rebuild the home tile alone (a home disc, as on
Dec 3) to try it in the car before the next whole-country build.
