# Built-up areas on the map from OSM

Analysis of fault 4 of the first car test of `czechia-osm` v5
([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm` v5 in the car"):
the new home street has no built-up area behind it. Dec 7, 2026; analysis
only, no code changed. Place names stay in the git-ignored
`outputs/HOME-TESTS.md`.

## What the unit shows

Layer 0 at the 50 m scale (photo, kept out of the repository). A dark fill
lies under the 2017 streets of the village and ends just past the last of
them. Its edge is made of straight horizontal and vertical runs of about
15–30 m, with steps between them, not of lines that follow the streets or
plot boundaries. One narrow strip of fill runs along a 2017 street next to
the new one. The new street (drawn from OSM, its houses built after 2017)
and its side streets lie on the plain background.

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
2. **The fill is most likely polygon type `0x13`.** It is the most common
   polygon type on layer 0 (6.2 % of the layer's bytes, [APP.md](APP.md)
   §11.2), unnamed, and its meaning was not established. A built-up area is
   exactly that: no name, and wherever there are houses. To be confirmed on
   the home tile (check below).
3. So every street built after 2017 lies outside the fill. The same holds
   for water, forests, parks and industrial zones, which change more slowly.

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
- **Buildings as a second source.** A new estate often has its buildings
  in OSM before anyone draws its land use. One point per building (the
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
4. Trace the outlines into rings along cell edges (horizontal and vertical
   edges only, runs merged). If the original fill is stepped, as the photo
   suggests, the new fill looks the same.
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

- **Order.** Areas come first in a tile, so they are drawn first. New
  `0x13` polygons go next to the original's `0x13` polygons, so that parks,
  water and industrial zones still paint over them. The check below prints
  the order in the home tile.
- **Attribute.** Copy the full 32-bit attribute of the original's `0x13`
  polygons in the same tile (the upper bytes may carry more than the type);
  no name.
- **Edge flags.** A point stream with header bit F carries 2 flag bits per
  point; for polygons their meaning is not decoded. A likely reading: they
  mark edges that lie on the tile border, which should not be outlined. The
  fill in the photo shows no outline, so polygons without flags may be
  enough; the check counts flagged points on and off the tile border.
- **Layers.** Layer 0 and layer 1 at least (polygons are 29 % of layer 1),
  and layers 2–4 where the original has `0x13` there (the check counts
  them).
- **Tile size.** A stepped outline of a new estate has 10–40 points, about
  2 bytes each in point-stream mode 1: tens of bytes per tile. In the cap
  loop of `rebuild_tile`, new fill gives way before any road.

### Code that would change (after approval)

- `osm_country.road_extract`: also select `landuse` ways and multipolygon
  relations, and building centres.
- A new module (`ntg1/gdb_areas.py`): raster per tile, closing, tracing,
  the difference against the original.
- `gdb_country.rebuild_tile` / `gdb_for_tiles`: take the new polygons per
  tile and place them in the order above.
- Tests on synthetic tiles: a traced ring covers exactly its cells, the
  original elements of a tile stay byte for byte, a tile at the cap drops
  the fill first. The viewer's GDB layer (`0x13` is drawn there already)
  shows the result before a disc is burned.
- Build time: one more raster pass per changed tile; the extract read gets
  the land-use ways and building centres (more memory, to be measured).

## Check before coding (read-only)

On the Mac with the original ISO, `test-czechia-osm-v5.iso` and the Czech
extract, around a point on the new home street:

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

Results go here once the check has run.
