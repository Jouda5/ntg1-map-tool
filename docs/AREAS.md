# Built-up areas on the map from OSM

Analysis of fault 4 of the first car test of `czechia-osm` v5
([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm` v5 in the car"):
the new home street has no built-up area behind it. Dec 7, 2026; analysis
only, no code changed. Place names stay in the git-ignored
`outputs/HOME-TESTS.md`.

## What the unit shows

Layer 0 at the 50 m scale (photo, kept out of the repository). A dark fill
lies under the 2017 streets of the village and ends just past the last of
them; one narrow strip of it runs along a 2017 street next to the new one.
The new street (drawn from OSM, its houses built after 2017) and its side
streets lie on the plain background.

## Cause

1. **The map keeps the original's areas.** `gdb_country.rebuild_tile`
   replaces only road lines (`is_road`). Every polygon of the original tile
   is copied unchanged and written first (`assemble`: polygons, then non-road
   lines, then roads, then points). Nothing in the build reads land use from
   OSM: `osm_country.road_extract` selects `highway` and
   `addr:housenumber` ways only, and `left_out_segments` skips `area=yes`.
   So every area on a rebuilt country's map is NAVTEQ's from 2017. This is
   the open item "areas, labels and points from OSM" (STATUS, ROADMAP M6),
   not a fault of the writer.
2. **The fill is polygon type `0x13`, the built-up area** (confirmed Dec 7). It is the most common
   polygon type on layer 0 (6.2 % of the layer's bytes, [APP.md](APP.md)
   §11.2; 900 of 2,500 polygons within 20 km of home), never named, and its
   meaning was not established. A built-up area is exactly that: no name,
   and wherever there are houses. Matched against the photo: the five
   2017 streets drawn on the dark fill all lie inside one `0x13` polygon of
   the home tile (42 points, about 1 km across, the same on the original
   and on v5); its edge passes about 100 m from the new street, which lies
   in no `0x13` polygon.
3. So every street built after 2017 lies outside the fill. The same holds
   for water, forests, parks and industrial zones, which change more slowly.

Confirmed on the discs (check below): the original has no `0x13` polygon
over the new street on any layer, and v5 has the same polygons around home
as the original, one for one. So this is not a regression of the build.
Ruled out from the code: the rebuild drops or cuts no polygon, and the tile
cap (the least roads give way) only removes road lines. The GDB is display
data, so the missing fill should not affect routing or positioning (faults
3 and 5 have their own analysis).

## Proposed fix

### Source in OSM

- `landuse=residential` ways and multipolygon relations: the main source.
  To decide on the original: whether `0x13` also covers commercial and
  retail land (`landuse=commercial`, `retail`), and whether it lies under
  industrial zones (`0x14`).
- **Buildings as a second source, if needed.** Around home, land use
  alone is enough (check, item 4); elsewhere a new estate may have its
  buildings in OSM before anyone draws its land use. One point per building (the
  centre of its outline), grown by about 25 m, marks built-up land.
  Czechia has millions of buildings in OSM, so read only their centres,
  during the same pass over the extract.
- Not `place` or administrative boundaries: they include fields and woods.

### Geometry: a raster per tile

The package uses the standard library only, so there is no polygon union or
clipping library. The OSM pieces have to be merged (many small land-use
polygons and buildings into one fill) and cut to each map tile. A raster
does both simply:

1. For each map tile and layer, a grid of cells: on layer 0 about 16 native
   units (15 m); coarser on the higher layers, in step with the layer's
   coordinate shift.
2. Burn in the original's `0x13` polygons of the tile and the OSM sources
   inside the rebuilt area.
3. Close small gaps (grow by one or two cells, then shrink by as many) and
   drop specks below a minimum size.
4. Trace the outlines into rings along cell edges, then simplify them
   (Douglas-Peucker, as for road lines) so they do not look stepped: the
   original `0x13` outlines are irregular, only 7 % of their edges run
   exactly north–south or east–west, with a median edge of 40–60 m.
5. Holes: the decoded format has one ring per polygon element; no hole was
   seen so far. Small holes are filled by step 3. A large one, such as a
   park in a town, needs nothing: the park polygon is drawn above the fill,
   as on the original.

Two ways to write the result:

- **A. Add only the difference (recommended first).** Every original
  element stays byte for byte. New `0x13` polygons cover only the cells
  that OSM adds (the OSM raster minus the original raster). The map cannot
  get worse, and tiles grow by little. Areas that the original has and OSM
  lacks stay, which for built-up land is rare and harmless.
- **B. Replace `0x13` inside the rebuilt area** with OSM's fill alone.
  It matches OSM exactly, but loses the fill where OSM has no land use or
  buildings, and needs the original polygons cut at the area's edge (the
  `Area` rule decides per point, by the nearest road). Worth it only if A
  looks wrong.

### In the tile

- **Order.** Areas come first in a tile, so they are drawn first. In the
  home tile the tile's background (`0x1f`, the country land, a rectangle
  on the tile border) comes first, then built-up areas, industrial zones
  (`0x14`) and forests (`0x11`) mixed, then water (`0x10`) last. New `0x13`
  polygons go right after the background, so everything else still paints
  over them.
- **Attribute.** Exactly `0x13`: every polygon type has a single attribute
  value, the type itself. No name.
- **Edge flags.** Points carry 2 flag bits when the stream's header bit F
  is set. Within 20 km, `0x13` points have flag 0 inside the tile (33,815)
  and flag 2 on the tile border (1,450; 208 inside), and every point of the
  background rectangle has flag 2. So flag 2 most likely marks an edge
  along the tile border that is not to be outlined. Measured on the whole
  file (Dec 12, [GDB-LIT.md](GDB-LIT.md) "Dividing a tile"): the flag of a
  point is that of the **edge from it to the next point**; of the edges
  along a tile border 99.8 % carry flag 2, and the other flagged edges are
  cuts between the pieces of an area. New polygons clipped to a tile set
  flag 2 on the first point of each edge along the tile border and 0
  elsewhere (until Dec 12 on every point on the border, so the edge from
  the border into the tile was flagged too).
- **Layers.** Layers 0 and 1 only: around home `0x13` is on layer 1 too
  (1,024 polygons within 20 km) and on no higher layer, where only water
  and the background remain.
- **Tile size.** A stepped outline of a new estate has 10–40 points, about
  2 bytes each in point-stream mode 1: tens of bytes per tile. In the cap
  loop of `rebuild_tile`, new fill gives way before any road.

### Built (Dec 7, `ntg1/gdb_areas.py`)

Variant A, residential land use only (buildings were not needed around
home, see the check). What differs from the plan above:
- **Reading.** `osm_country.land_use_extract`: the multipolygon relations
  with `landuse=residential` first, then their member ways together with
  the tagged ways (`read_osm(way_ids=…)`), kept pickled beside the extract
  (`.landuse.pkl`). It runs before the road extracts are loaded, so its
  forked readers stay small. Czechia: 59,694 items, 2.8 M points, 221 s
  with 3 workers, 1.3 GB, a 59 MB pickle. A relation whose members do not
  close (a member outside the extract) is left out.
- **Raster.** Cells of 16 native units on layer 0 and 32 on layer 1 (60 m
  first: the one-cell opening took the new estate's strip away on layer 1).
  A window larger than 2 M cells takes coarser cells.
- **Outlines.** Outer outlines only (holes are filled, as in the
  original's coarse outlines), Douglas-Peucker with one cell, points on the
  tile border kept and the edges along it flagged 2. No point repeats the first at the end
  (none of 2,507 original polygons around home does).
- **In the build.** `map_and_entry(built_up=True)` (the default, also for
  the app) passes the land use to `gdb_for_tiles`; `rebuild_tile` adds the
  fill on layers 0 and 1 and drops it first, smallest pieces first, when a
  tile would pass the cap. Counts are in the map report (`fill_polygons`,
  `fill_points`, `fill_left_out`, `fill_specks`).
- Tests: `tests/test_gdb_areas.py` (raster, outlines, land use,
  `rebuild_tile` with fill, cap).

Checked on the Mac Pro with the original disc and the Czech extract (no
disc built): the 8 layer-0 tiles within 5 km of home get 177 polygons
(1,185 points, at most 943 bytes more per tile, nothing left out for
room); home and all 74 houses within 200 m now lie in `0x13` (33 before).
On layer 1 (4 tiles): 263 polygons, at most 1,255 bytes more per tile,
home and 66 of the 74 houses in the fill. Over Czechia's box the fill
takes 134 s on layer 0 (2,525 tiles, 66,427 polygons) and 29 s on layer 1
(449 tiles, 20,751 polygons).

## Check before coding (read-only)

Run Dec 7 on the Mac Pro (script kept out of the repository, it needs the
home position) with the original ISO, `test-czechia-osm-v5.iso` and the
Czech extract, around a point on the new home street:

1. The polygons of the home tile on layer 0, in draw order: type, point
   count, share of horizontal and vertical edges, edge length, flags.
   Expected: a `0x13` polygon under the 2017 streets that ends where the
   photo shows, mostly horizontal and vertical edges.
2. The same polygons on the original and on v5 (expected identical,
   which confirms that the rebuild kept them).
3. Polygon types within 20 km on layers 0–6: which layers carry `0x13`,
   whether it is named, its edge shapes, and where flagged points lie.
4. OSM within 1 km: land-use ways and relations, buildings near the new
   street, and how many of them lie in `landuse=residential` and in the
   original fill. This decides whether land use alone would have fixed the
   home street, or buildings are needed.

Results (Dec 7):
- 1–3: the street lies in no polygon but the tile background (`0x1f`) on
  any of layers 0–4, on both discs; the nearest `0x13` is 111 m off; the
  home tile's 25 polygons are the same on v5 (its element count fell from
  632 to 567, the road lines alone). The rest is folded into the sections
  above.
- 4: an OSM `landuse=residential` way (117 points) covers the new street.
  All 74 buildings within 200 m (nearly all houses) lie in residential
  land use; the original's `0x13` fill lies under 33 of them and misses
  the other 41, among them the 21 nearest (within 63 m). Within 1 km OSM
  has 998 buildings, 2 residential areas, 31 farmland and a few grass,
  forest, orchard, meadow and recreation areas. So `landuse=residential`
  alone, added to the original fill (variant A), would cover the street
  and every new house around it; buildings are not needed here.
