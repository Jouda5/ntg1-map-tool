# Countries from OpenStreetMap: the general step

Code: `ntg1/osm_country.py`, tests `tests/test_osm_country.py`. ROADMAP M6
and M6b. Nothing built this way has run on a head unit yet (the
`luxembourg-osm` and `czechia-osm` discs it rebuilds are waiting there).

```sh
python3 -m ntg1 osm-countries --list
python3 -m ntg1 osm-countries mbndvdca-entg1v19_valid.iso CZ outputs/new.iso
python3 -m ntg1 osm-countries mbndvdca-entg1v19_valid.iso LU outputs/new.iso --regions 1,2,3
```

Until Dec 6 each country from OSM was a test-disc function of its own
(Luxembourg's tiles, splits and extract written in code, Czechia's
likewise). The general step takes any of the disc's countries by its code
and decides the rest itself. It is what the app's OSM step will call.

## Countries and extracts

A country is named by its **NAVTEQ code**, the two letters its tile codes
start with. The disc has 38: most are what one expects, a few are not
(`AU` Austria, `SP` Spain, `PO` Portugal, `SW` Sweden, `DM` Denmark, `IR`
Ireland, `AB` Albania, `CS` Serbia and Montenegro with Kosovo, `MO`
Monaco). The destination-entry country table (block 1 of the LIT) holds the
same codes, so a country's entry blocks are found by code too
(`lit_update.country_blocks(lit, "CZ")`).

`COUNTRIES` gives each code the Geofabrik extracts that cover it (checked
against the Geofabrik index, Dec 6). They are read from `~/.cache/ntg1/osm`
under Geofabrik's file names (`czech-republic-latest.osm.pbf`); this step
does not download. A country can need several extracts: `CS` takes Serbia,
Montenegro and Kosovo; `UK` takes the United Kingdom, the Isle of Man and
Guernsey/Jersey (its tiles reach the Channel Islands). Gibraltar, San Marino
and the Vatican have no extract of their own and are taken from Spain's and
Italy's (not checked yet). Each extract is read once, cut into the parts of
its tiles in a process of its own, and a country with several extracts gets
the parts of each tile joined.

## The steps

1. The extracts are cut into tile parts (`osm_xac.write_clips`), kept in the
   build cache (`~/.cache/ntg1/build/<codes>/clips/<extract>/`).
2. The routing tiles of all the chosen countries are built as **one group**
   (`osm_xac.build_group`, six worker processes, the cache), so two
   neighbouring countries built together get roads across their border as
   two tiles of one country do. Tiles without roads on the disc (`AB0B` and
   the other 24) are left as they are.
3. **Tiles that do not fit** are split (`tile_split.split_tiles`), with new
   codes `ZZ00`, `ZZ01` … that sort after the disc's. A tile may have 34
   blocks. How many it needs is known only when it is laid out, after the
   hours of the group's searches; the number of links of its road graph,
   known minutes in, predicts it well enough to catch the clear cases. In
   Czechia's 66 tiles a tile that grew took 1,590 to 1,955 links per block,
   so a tile with more than 34 × 1,950 = 66,300 links cannot fit: the build
   stops there (`osm_xac.TileTooLarge`) and starts again with that tile
   split. A tile under that line that still does not fit stops the build at
   its layout, and is split the same way. A half that does not fit either
   is an error: one split per tile is all `tile_split` does.
4. The map's road layers 0–4 (GDB) over the area of all the countries,
   with the roads the tiles leave out and the map draws taken from each
   extract once; destination entry (LIT) country by country, each from its
   own tiles' roads and its own extracts' addresses
   (`gdb_country.gdb_for_tiles`, `lit_update.lit_for_tiles`).
5. Block numbers renumbered behind the tiles that grew (`subset.builder`).

The roads taken are the street network, service roads other than parking
aisles and driveways, and paved tracks (`osm_country.roads`), with shapes
simplified to 3 m: the settings of the `luxembourg-osm` and `czechia-osm`
discs, which the test-disc kinds now build through this step.

## Regions and OSM countries in one build

Block numbers are one u16 range for the whole disc with 806 spare, and the
extra blocks of a grown tile take temporary numbers from them until the
renumbering. Czechia alone took 211. A larger country, or several, needs
the numbers that left-out regions free.

With `--regions` (`build(..., keep_regions=…)`) the kept regions are
renumbered first, as the subset numbers them (`subset.kept_members`): a
working view in which every kept tile already has its final place and
every number the left-out regions used is free. The countries are built
on that view, and the subset builder then renumbers again from it
(`subset.builder(..., base=…)`). Renumbering twice is safe: slots the first
pass emptied stay empty. The cuts and the countries' new data go in
together:

- **map**: a map tile the subset blanks (only left-out ground under it)
  stays blank, even if the countries' roads touched it; all other new map
  tiles go in (`subset_gdb.cut(..., tiles=…)`);
- **destination entry**: the countries' new blocks first, then the
  left-out countries are cut from the country lists of the result
  (`subset_lit.cut_countries` on the patched file).

A country must lie in the kept regions.

## Results (Dec 6)

- **Luxembourg through the general step** with the splits of the
  `luxembourg-osm` images (`--splits LU00:ZZ00,LU02:ZZ01`): the image is
  `test-luxembourg-osm-v5.iso` byte for byte (SHA-256 `40eb8f0d…2145e`),
  built with six workers, the cache and the clips where v5 used one
  process and none.
- **Luxembourg with the splits the step finds itself**: `LU00` has 94,135
  links, more than any tile holds, and is split as soon as its roads are
  read; `LU02` (57,756 links) is laid out in 33 blocks and needs no split.
  The note of Dec 3 that it needs 36 dates from before the class and edge
  rules. One new tile (`ZZ00`) instead of two, 18 extra blocks, 110 new
  border pairs. Read back in full: 649,218 border slots of 1,231 changed
  tiles, every level of the four tiles expands, all 36,347 house-number
  rows and 3,911 POIs on a link, no error. The `luxembourg-osm` test disc
  keeps v5's two splits, so that it stays the disc being tested.
- **Czechia**: the 66 tiles' parts of the extract, cut by the new step,
  are the ones image v5 was built from byte for byte, and the build is
  called as before (no Czech tile passes the early limit; `CZ0A` has
  61,165 links). Not built again end to end (3 h).
- **Benelux with Luxembourg from OSM** (`--regions 1,2,3`, image
  `outputs/test-benelux-lu-osm.iso`, 1,260,736,512 bytes, SHA-256
  `f05b48df…6df60b`): Belgium and the Netherlands as on the original,
  Luxembourg from OSM with `LU00` split, everything else left out. 88
  tiles and 2,254 blocks on the disc; all 76,988 border slots of the kept
  tiles name a node at their place, every level of the Luxembourg tiles
  expands, house numbers and POIs all on links, no error. Destination
  entry lists Belgium, Luxembourg and the Netherlands; 59 blocks differ
  from the original (the two country-list blocks, Luxembourg's 24 and the
  33 that point into them). Two faults found on the way and fixed: a new
  tile took a left-out tile as its pattern (`tile_add.empty_model` now
  reads the tile's own header), and the neighbour table of a split read
  the border slots of left-out neighbours, which the working view leaves
  in the old numbering. The build also touches left-out members through
  global POI references; those changes are dropped, as the members are.

## Open

- More than one split per tile, or a split along another line than a
  straight cell line (a dense capital's tile).
- Roads towards tiles that are not rebuilt end at the tile edge unless the
  original has a crossing there (ROADMAP M6).
- A country whose destination entry outgrows its blocks (new LIT blocks).
- Downloads of the extracts (the app), build time and memory for large
  countries (Czechia: about 3 h with six workers, 10.7 GB at the peak).
- ODbL attribution before any image is distributed.
