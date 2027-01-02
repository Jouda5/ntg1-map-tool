# Build speed and memory of the OSM builds

Where the time and memory of a build from OpenStreetMap go (`osm-regions`,
`osm-countries`, [COUNTRIES.md](COUNTRIES.md)), what has been made faster,
and what to work on next. Started Dec 6–7, 2026.

## The computers it has to run on

The app builds discs on the user's own computer: macOS, Linux and Windows,
ARM and x86, from 8 GB of memory up, mostly on a local NVMe SSD, often
without a usable GPU. So the speed has to come from the CPU's cores and
from less work. The work is graphs, dictionaries, priority queues and byte
encoding, nothing a GPU takes over; GPU shortest-path methods pay off only
on far larger graphs and would need platform-specific kernels. **No GPU.**

Rules for every change here:
- **The same image byte for byte.** Each speed-up so far has been checked
  by rebuilding a known disc and comparing its SHA-256 (see "Checking a
  change" below). Where two choices are equally good (equal-cost routes,
  equally near links), the old order of choosing is kept on purpose
  (one exception, where the old order was chance: a group's search, see
  "A group's search right at a link of no length" under Done).
- **The same image in every run.** Python gives each run another seed
  for hashing text, so a set or dictionary keyed by text, or by tuples
  that hold text (a graph's border and cut nodes are `("border", key)`
  and `("cut", n)`), comes in another order each time. Nothing that
  shows in the image may follow such an order: sort, or walk a list or a
  dictionary filled in a fixed order (see "The same graph in every run"
  under Done; where an old result followed a set of numbers, keep that
  order, it is the same every run). A build from the cache does not show such a mistake, only
  one from nothing does, and only sometimes.
- **Works without extras.** Compiled code is optional and has a Python
  path with the same result; no new runtime dependency.
- **Windows has no `fork`.** The build then runs its jobs one after another
  in one process (`memory.can_fork`, `osm_country.default_workers` returns
  1); threads around compiled code work everywhere. `NTG1_NO_FORK=1` builds
  that way on macOS and Linux, to check it.
- **The memory that is free decides how many jobs run at once**
  (`memory.run_forked`: the jobs that hold a tile's roads or a country's
  records); the worker count goes by the cores
  (`osm_country.default_workers`). A pool that does not look at the
  memory may only have small workers.

## Measurements

### M1 Pro, Dec 6 (10 cores, 32 GB, six workers, before the speed-ups)

| Step | Czechia (66 tiles) | Benelux (87 tiles, 25 split) | Cores |
|---|---|---|---|
| read the extracts, cut each tile's part | (cached) | 30 min | 1 |
| roads from OSM per tile | 12 min | 27 min, 11 min for the halves | 6 |
| split lines | — | 58 min | 1 |
| each tile's input and level 2 | 34 min | | 6 |
| levels 3 and 4 over the group | 53 min | | partly 6 |
| layout | 28 min | | 1 |
| destination entry, map | 8 + 20 min | | 1 |

Profile of two Luxembourg tiles (`LU01`, `LU02`) on one core, 986 s under
cProfile: 43 % `attribute_encode.match_segments`, 26 % the level 2–4
searches (`higher_levels`), 15 % layout (of it more than half
`geometry.GeometryDecoder.decode`, 23 calls for two tiles, and
`osm_xac.tile_sides`, 27 s a tile), 9 % roads from OSM.

Memory (Benelux): main process about 5.5 GB, each worker up to 3.4 GB
while it holds a dense tile's roads. The build cache took 15 GB, 13 GB of
it the tiles' parts of the extracts (pickled OSM objects).

### Mac Pro, Dec 7 (Intel, 24 threads, 48 GB, 11 workers, after them)

The Benelux build (`osm-regions … 1,2,3`) as `python3 -m ntg1 progress`
estimates it from this machine's stage rates (`~/.cache/ntg1/timings.json`,
measured on Luxembourg): about 6 h 20 min in all.

| Step | Estimate | Cores |
|---|---|---|
| layout | 2 h 19 min (96 s a tile) | **1** |
| roads from OSM | 1 h 01 min | 11 |
| destination entry | 46 min | **1** |
| levels 3 and 4 | 2 × 22 min | threads |
| cutting the extracts | 41 min | **1** |
| map | 25 min | **1** |
| tile input and level 2 | 25 min | 11 |
| index, assembling, writing, read-back | 13 min | 1 |

The parallel steps are no longer the problem: most of the time left is in
steps that run on one core.

### Mac Pro, Dec 8–10 (real builds, 11 workers)

- **Czechia v6** (`osm-countries … CZ … --regions 6`, no build cache, the
  extract already downloaded): **2 h 16 min** from start to the
  read-back (about 3 h on the M1 Pro before the speed-ups). The progress
  estimate said about 19 h.
- **Benelux** (`osm-regions … 1,2,3`): the last restart, with roads, tile
  inputs, levels and layouts from the cache, took **3 h 26 min**. The
  estimate said 28 h at one point, because it counts each stage at the
  rate of a run that did the work. The whole build from nothing was never
  timed in one piece (about eight restarts, [COUNTRIES.md](COUNTRIES.md)
  "Results (Dec 8–10)").
- Seen on every Benelux restart: the split lines (25–36 tiles) are not
  cached and took about 28 min each time; destination entry ran at about
  33 GB with no memory free and swapped (it runs in the main process, one
  country after another).

### Big countries, Dec 14 (Mac Pro, estimates and one measurement)

Germany, France, Italy and Poland were never built from OSM. Extract sizes
(Geofabrik, Dec 13) and tiles on the V19 disc:

| Country | Extract | Tiles | Region |
|---|---|---|---|
| Germany `DE` | 4.90 GB | 307 | 14 (alone) |
| France `FR` | 5.13 GB | 502 | 0 (with `AN`, `MO`) |
| Italy `IT` | 2.26 GB | 269 | 15 (with `GR`, `SM`, `VA`) |
| Poland `PL` | 2.13 GB | 108 | 6 (with 14 others) |
| Benelux, for scale | 2.16 GB | 87 (124 after splits) | 1, 2, 3 |

**Memory: the whole extract in one process.** `road_extract` reads a
country's roads, addresses and turn restrictions into one `OsmData`, twice
per build: in the child that cuts the tiles' parts (`clips`) and in the
child that reads the addresses for destination entry
(`_country_entry_input`). Germany, measured Dec 14
(`read_osm`, 11 reader workers): **27 GB after the ways pass alone, 46 GB
footprint (43 GB of it compressed, swap growing) a few minutes into the
nodes pass**, stopped there at 55 % of the reading. The whole read would
be about 60–70 GB, more than the Mac Pro's 48 GB: **Germany and France
cannot be built at all until this changes**, on any computer we have.
Poland and Italy are Benelux-sized (Belgium's read took 11.7 GB).

Careful when measuring on macOS: `ps` RSS fell from 27 GB to 3–5 GB while
the footprint was 46 GB (the compressor holds the rest).
`memory.footprint` (phys_footprint, what Activity Monitor shows) is the
number to use; `run_forked` already does.

What fills it: in Belgium's densest tile part (`BE06`, 386 MB pickled)
943,836 of 1,291,475 ways are buildings that only carry an address, and
of 8.0M nodes only 1.56M are on roads. The address ways are used for one
thing, the centroid of their nodes (`osm_house_numbers._addresses`,
`model_osm`); they take no part in junctions (`count_uses` counts roads
only, `left_out` needs a `highway` tag).

**Disk.** Benelux's build cache holds 32 GB, of which a clean build uses
18.6 GB (newest file of each tile and kind): the tiles' parts 13.6 GB,
graphs 2.1, layouts 1.5, inputs 0.7, split lines 0.6; the rest are older
keys of earlier code versions, never removed. Beside the extracts the
`.roads.pkl` copies (Belgium 1.6 GB, the Netherlands 1.7 GB) and the
image (1.3–1.6 GB for one region). Parts per MB of extract: Czechia 3.6,
Balkans 5.2, Benelux 6.3. Estimated for a clean build of Germany: parts
18–31 GB, other cache about 12 GB, `.roads.pkl` 5–10 GB, the extract
4.9 GB, the image 2 GB: **about 45–60 GB**, and over 100 GB after a few
restarts with code changes in between (stale keys). A part compresses
2.2× with zlib level 1 (`BE06`: 386 → 177 MB in 7 s).

**Since Dec 14–15 (branch work for "5. Less memory and disk"):**
Germany's extract is cut in 26 min with the main process at 5.4 GB at most
(16 reader processes on a loaded Mac Pro; ways 261 s, nodes 239 s, tiles
401 s, parts 481 s, the tiles' boxes 170 s): 33.3 million ways,
189 million of their nodes (3.0 GB as a table), parts 10.35 GB in 307
files (the largest 88 MB), the address points 755 MB, the map-only ways
4 MB. Poland: 9 min, parts 3.7 GB. Luxembourg's parts take 56 MB where
they took 148 MB.

Poland's first build (Dec 14, 11 workers, other builds beside it) needed
41 splits (149 tiles) and stopped after 5 h in the layout of a split
tile, "Vector block exceeds 32 KB": the blocks of a split tile's piece
are all filled to the 30,000-byte target, and the sizes are estimates
(now such a tile is laid out again with less in each block, see Done).
Its main process stood at 7 GB after the split lines and 9–10 GB through
the levels and the layout, nearly all of it the tiles' areas
(`osm_tile.Sides`): `LU00`'s is 1.29 million points in 141,807 cells,
most of them its neighbours', 258 MB as lists of tuples. A build holds
one per tile for the map, and one per split from the start; Germany's
307 would have taken over 30 GB.

Germany has 20.75 million address points with a street (and 209,332 with
a place only): 4.7 GB as tuples, read in 346 s on one core.

**Dec 16: destination entry of a big country.** Poland's second build
(Dec 15, from the cut) laid out all 149 tiles in 3 h 10 min with the main
process at 2.7–2.9 GB (9.3 GB before the tile areas were packed), and
then stood in destination entry for 8 h 44 min without ending: three
loops that Luxembourg's 1,900 new streets never showed (see Done). Its
entry process held 9.3 GB: the 6.3 million built roads as `build_group`'s
list 2.0 GB, the streets made of them 1.4 GB, the road grid 1.5 GB, and
the session of the country's LIT blocks. A session (`lit_update.Session`,
the blocks decoded into records and fields) is about 170 times its
blocks:

| | LIT blocks | records | names | session |
|---|---|---|---|---|
| Luxembourg | | 26,000 | 7,846 | 0.11 GB |
| Poland | 682 (14.8 MB) | 626,933 | 204,142 | 2.65 GB, 133 s |
| Germany | 2,828 (59.4 MB) | 2,427,214 | 1,261,108 | about 10 GB, 10 min |
| France | 4,317 (84.8 MB) | 3,368,029 | 2,386,690 | about 14 GB, 12 min |

(Sessions as they were on Dec 15. After the changes under Done: Poland
1.18 GB, Germany 5.61 GB measured before the last of them, so about
5.2 GB, France then about 7.5 GB.)

and `check_update` decoded two of them together. Of Poland's 2.65 GB:
6.9 million lists 0.7 GB, 10.7 million `Field` objects 0.85 GB, the
table of the old entries (a dict of tuples) 0.45 GB, 2.8 million `Ref`
0.2 GB, numbers 0.13 GB.

### Germany and Poland, Dec 18–19 (Mac Pro; as itself and as a 16 GB computer)

`NTG1_PRETEND_MEMORY_GB=16` makes the build see a 16 GB computer's
memory (11 GB for the build, 5 GB for the rest of the system; Done, "A
smaller computer's numbers on a large one"); `--workers 7` is what an
eight-core laptop gets. Both countries were never built from OSM before.

| Build | Time | Main process | All processes |
|---|---|---|---|
| Germany from nothing (48 GB, 11 workers) | 8 h 41 min | 7.5 GB | 15.5 GB (destination entry, before its fix) |
| Germany from its cache, as 16 GB, 7 workers | 1 h 31 min + 67 min of destination entry | 5.2 GB | 12.3 GB (destination entry), 9.3 GB elsewhere |
| Poland from nothing (48 GB, 11 workers) | 3 h 31 min | 3.7 GB | |
| Poland from nothing, as 16 GB, 7 workers | 3 h 30 min | 3.9 GB | at least 2.8 GB of the 11 free all along |

- **Germany from nothing** (4.90 GB extract, 307 tiles, 497 after the
  splits; image 1.45 GB, `2a73eda8…980d9d`): the cut 24 min; road graphs
  to 2 h 08 min after it; tile inputs and levels 2 to 4, twice because of
  the second round of splits, to 5 h 29 min; layouts 1 h 12 min;
  destination entry 58 min; the map 24 min; the assembly 11 min. Work
  folder 24.1 GB (10.9 GB of it the tiles' parts), 4.9 times the extract.
- **Germany as a 16 GB computer**, from its cache: the same image. 44 min
  through the cached stages, destination entry 67 min (12.3 GB with all
  processes, 10.2 GB the update's own: no free memory left under the
  pretence, 1.3 GB over, so a real 16 GB computer compresses a little
  there), the map 33 min with up to seven jobs at once (757 s with jobs
  held back for memory), the assembly 13 min.
- **Poland as a 16 GB computer**, from nothing (2.44 GB extract, 108
  tiles, 149 after the splits; image `3ea64132…e417b9`): the cut 16 min;
  graphs to 1 h 00; inputs and level 2 to 1 h 29 (143 jobs of 0.26 to
  2.34 GB, up to four at once, 28 min with jobs held back); levels 3 and
  4 and the second round to 2 h 03; layouts 30 min (149 jobs of 0.3 to
  1.9 GB, mostly three at once); destination entry 31 min; then the map
  and the assembly. Never "memory low". Work folder 7.7 GB.
  Against the build of Dec 16 (`c6674f63…`), stage by stage: all 313
  road graphs, 41 split lines, 163 tile inputs, the sizes, the road
  classes, level 4, destination entry and the map are the same; level 2
  and level 3 differ in `PL07` alone (the twin roads, Done "A group's
  search right at a link of no length"), which is 11 of the image's
  1,126 members: `PL07`'s two halves, two neighbours' border references
  (33 bytes and 1 byte), the region's level 3 container and the content
  stamp in the map file and the index.
- The sum of the processes' footprints overstates where forked readers
  share the parent's node table (the cut: "14.8 GB" by that sum while
  8.2 GB were in use): the free memory is the measure there.

## Done

All give the same image byte for byte (`luxembourg-osm` v5 rebuilt,
SHA-256 `40eb8f0d…2145e`).

- **Road matching** (commit `84cea4a`): `match_segments` files each disc
  link under the small cells it passes through instead of every 600 m cell
  of its box, and computes each link's vector once. 35–75 times faster on
  real tiles (`NL0X` 306 s → 5 s, `LU02` 206 s → 2.7 s). Of two equally
  near links the one first in the old cell order is still taken; the test
  keeps the first version as the reference.
- **Split lines in parallel** (`84cea4a`): the lines and the parents'
  sides of all split tiles are found at once, in the workers (Benelux: 25
  lines took 58 min on one core).
- **Worker count by memory** (`84cea4a`): one core left free, 6 GB for
  the main process, 2 GB for the computer, 3.5 GB a worker: 1 worker on
  8 GB, 2 on 16 GB, 6 on 32 GB, 11 on the Mac Pro. Without `fork` one
  process.
- **Route search in C** (`da04fa9`): `ntg1/route_search.c`, loaded by
  `ntg1/native.py` with ctypes, compiled by `python3 -m ntg1 build-native`
  (the app's CI is set to compile it for each target; not run yet). Every
  step of the Python search kept: the queue's order of equal costs, the
  order of the links at a node, the same floating-point sums with no fused
  multiply-add, Python's float `%` for the bend. Luxembourg's largest tile
  (57k links, 16 searches) 382 s → 14 s on one core, the group's searches
  in threads. `NTG1_NATIVE=0` or no library: the Python search.
- **Extracts decoded in parallel**: `osm_pbf.read_osm(..., workers=N)`
  decodes each pass's blocks in forked processes (runs of 8 blocks a task)
  and joins the parts in file order, so every dictionary has the same
  entries in the same order (test: `test_parallel_reading_is_the_serial_reading`,
  and Luxembourg's whole extract pickles to the same bytes). `road_extract`
  uses `WORKERS`. Luxembourg 33 s → 11 s with 4 workers; the first read of
  Belgium or the Netherlands took 20–25 min on one core. The readers'
  memory is small (one task's blocks), and the parent calls `gc.freeze()`
  before forking so that their garbage collection does not copy its objects.
- **Border slots patched in place**: `subset.patch_block` (the
  renumbering of every vector block on the disc while it is assembled)
  and `xac_refs.remap_border_tails` (the neighbours' slots in each tile's
  layout) parsed and encoded whole blocks to change a few tail words.
  `xac_vector.border_tails` finds the tails (a node record whose ninth
  word from the end is zero is decoded, no other) and the slots are
  written in place. 5.5 times faster on the Netherlands' blocks; the
  assembling of a Luxembourg disc took over 10 min, now 2 min; layout
  about 43 s a tile instead of 70–96 s. The tests keep both first versions
  and compare on all Benelux blocks with shuffled maps. Luxembourg rebuilt
  with the same SHA-256 (`f41e3642…`, the reference since `c0459ac`).
- **All oversized tiles found in one round**: a tile too large for its
  blocks stopped the build only when the serial layout reached it, and each
  such tile cost a full layout of the group before the next one showed up
  (Benelux, Dec 8: BE00, BE02 and BE04 one after the other, about 2 h each).
  Before the layout, `build_group` now estimates every tile's band sizes
  (`build(..., sizes_only=True)`, the same estimate as
  `xac_tile.build_blocks`, in the workers, cached per tile) and
  `osm_xac.too_large` hands out the spare blocks in layout order, so all
  the tiles that cannot fit are split together. The check in the layout
  stays as a fallback. Luxembourg: about 1 min for 5 tiles, same disc.
- **Progress in percent** (`6092644`): `python3 -m ntg1 progress
  [--watch]`, stage rates per computer in `~/.cache/ntg1/timings.json`.
- **Split lines in the build cache** (`1d06ca8`): each parent tile's
  line is kept as `ED722_<parent>-line-<key>.pkl`, keyed by the parent's
  part like the other per-tile caches. Luxembourg with two splits: lines
  2m07s → 3 s on a restart, the build 24m00s → 18m00s; the same image on
  master, on a fresh cache and on the rerun (`f98ead49…`).
- **Estimates from megabytes and the cache** (`7c0b2fd`): the rates came
  from a one-tile run of Dec 7 and a stage under 0.2× its estimate was
  never recorded, so Czechia showed 18h51m (took 2h16m) and Benelux
  24h06m, up to 118 h during the split lines (took 3h26m). Stages are now
  planned in MB of parts, a worker's share, extracts or the image, at
  rates measured on the Mac Pro. Each cacheable stage tells the tracker
  what is cached, which counts at its own small rate; a restart takes what
  the last run finished as cached until the stage says. Rates are
  recorded only from stages wholly computed or wholly cached, and a rate
  in another unit is not read. The app's estimate plans the same way. New
  estimates: Czechia v6 2h32m at the start, Benelux 2h27m for the Dec 10
  restart. The speed factor for the stages not yet run stays within
  0.5–2× (`fce4e7a`): the memory-limited split lines (2 at once instead
  of 11) had pushed Benelux to 12 h.
- **Destination entry's extracts in a child** (`3cd4dde`): the main
  process came to entry with 16.5 GB (routing report, LIT); each country's
  road extract added 11.7 GB (Belgium) or 7.6 GB (Netherlands) and the LIT
  work 5–8 GB, 33.3 and 35.9 GB, swapping. A forked child now reads the
  extracts and gives back only the address and place points and the
  left-out segments. During entry the main process holds 21.4 GB (BE) and
  25.5 GB (NL); with the child, while it reads (about a minute), 29.2 and
  34.6 GB. Entry's time is unchanged (31 and 39 min): it is CPU-bound.
  Benelux on its cache: the same image (`8b823800…0012e5e2`), 2h47m.
- **Sides: only the ring at each distance** (`c1f303b`, Dec 12): for each
  new node `osm_tile.Sides.inside` looked for the nearest NAVTEQ road ring
  by ring, but scanned the whole square of cells at every distance, so a
  node far from the 2017 roads cost O(r³) cells. The Balkan tiles, where
  OSM has many roads NAVTEQ 2017 does not, took 15–25 min each in "roads
  from OSM" (the first Balkans build projected 5 h). It now visits the
  cells of the ring only, in the same order (same results, unit test
  against the old scan); on the same tiles about 11× faster (46 of 72
  tiles in 10 min).
- **The map's area test** (Dec 13): the map asks `gdb_country.Area.inside`
  for every point of every old road in its five layers. `Area` kept an
  answer for each tile and grid cell, and a point outside one tile asked
  every tile (Benelux: 87 tiles' areas), all without a limit: on Benelux
  the map grew from about 21 GB to 30–31 GB over 50–57 min and swapped
  (Dec 10, 11 and again Dec 13 with the old code). It now keeps one answer
  per cell for all tiles (from one index of the tiles' cells, the 7×7
  cells around a point), and empties that and the answers per point at 1M
  entries each; the answers are the same (unit test against the old
  `Area`). The map's names and road numbers are one object each, and
  destination entry's `Area` is not kept through the map. Benelux, Dec 13
  (`tools/map_memory.py --compare-old`, the old map in a forked child
  first): the map takes the main process from 20.76 GB to at most 21.40 GB
  (old: about +9.5 GB) and runs in 32 min (old: 57 min, partly swapping);
  no page went out to swap during it; the tiles of both are the same
  (SHA-256 of all 4,403 tiles `d1852761…`); the image with the licence
  notice `d9453ecc…`, the whole run 7h22m (no layout cache). Luxembourg: the same tiles
  with both (`46bdf691…`), map 56 s, and the image from a fresh cache
  (clips and graphs only, `--no-licence-file`) is still `de5da7c0…`.

- **An extract cut as a stream** (`ntg1/osm_cut.py`, Dec 14): the ways
  pass spools the selected ways to disk and marks their nodes in a bitmap,
  the nodes pass keeps the marked nodes' places in integer arrays (16
  bytes a node), then each run of ways is filed under the tiles its nodes
  are in and the parts are put together tile by tile, each as
  `osm_pbf.split(..., joined=True)` made it. Address buildings are kept
  as one point (their centroid, as `_addresses` computes it), the parts
  are gzip-compressed, and the cut writes the address points and the
  map-only ways beside the parts, so destination entry does not read the
  extract again; no `.roads.pkl` is kept. `NTG1_STREAM_CUT=0`, or an
  extract that is not sorted by id, takes the old way. Tests:
  `tests/test_osm_cut.py` (Monaco; Luxembourg with `NTG1_SLOW_TESTS=1`)
  against `compact(split(read_osm))`.
- **Links matched to roads only** (Dec 14; a change of result, on
  purpose): `osm_match.build_index` filed the outlines of address
  buildings with the roads, so some disc links took their attributes'
  template from a building. Luxembourg `LU00`: 311 links had matched a
  building, 1,460 more match a road now, and the match takes 32 s
  instead of 44. `CACHE_VERSION` 9. The Luxembourg check image is
  `01fe020ac7bd…c7009d` since then.
- **Stale cache files removed** after a build (`prune_cache`: files no
  build read or wrote for two days, `NTG1_CACHE_DAYS`).
- **Layout, destination entry and the map each in a process of its own**
  (`memory.apart`, Dec 15), and a large extract's land use too: what
  they take goes back to the system when they end. The main process of
  Benelux grew by 7 GB over its 123 layouts and came to the map with
  20 GB. A tile's built roads stay in the cache (`osm_xac.KeptRoads`)
  until the map or destination entry reads them.
- **Tile areas packed** (`osm_tile.Sides`, Dec 15): three bytes a point
  and thirteen a cell in sorted arrays, 6 MB for `LU00` instead of
  258 MB, and 5.7 MB instead of 18.4 MB in the cache; a cell is unpacked
  when it is asked for, and the job that reads a tile's roads from OSM
  unpacks the whole (`Sides.open`: looking cells up in the packed form
  cost twice the time there). The map's area test reads the tiles'
  sorted cells instead of a dictionary of every cell of every tile.
  Same answers as the earlier classes on Luxembourg's three tiles
  (106,597 places each) and in `tests/test_osm_xac.py`.
- **Address points in arrays** (`lit_update.Points`, 16 bytes each), and
  a street's house numbers likewise.
- **A block over 32 KB is laid out again** with 2,000 bytes less in each
  block, up to three times (`xac_tile.BLOCK_LESS`), before the tile
  counts as too large. Nothing changes for a tile whose first layout
  fits.

- **The disc's assembly and the image writing** (Dec 15; found by the
  Windows check: "assembling the disc" 1,280 s where it took 133 s before
  Dec 12). Since the route reference tables are written again for every
  disc (Dec 12), a build of any size did three things over the whole
  disc on one core, in Python: it read the links of all 56,765 level-1
  blocks twice (`gdb_refs.forward_offsets` for the member and for the
  original, 2 × 224 s; 107 million links), read and wrote again all
  28,383 reference tables (51 million entries: parsing 179 s, encoding
  66 s, and a lookup per link and layer), and computed the checksum of
  every member written again (4 GB, about 7 MB/s: the 13 minutes of
  "writing the image" before its first byte). Now:
  - a member that is the source's with other block numbers gives its
    link offsets from the source block, once, when its table is written
    (`subset.SourceLayout`): renumbering changes two numbers in a block's
    header and the slots of border tails, and `forward_offsets` reads a
    node record only up to the zero word its tail starts with;
  - `gdb_refs.rebuild(workers=…)` writes the tables in forked processes,
    1,024 tables a process (`TABLES_A_JOB`); the parts are put together
    in the main process as before, so the bytes are the same;
  - the checksum is compiled into the route search's library
    (`ntg1/fldb_crc.c`, `fldb_crc.update`; 1,250 MB/s), Python without it.
    A library built before has no checksum and still serves the search:
    run `python3 -m ntg1 build-native` again for it.
  Luxembourg, same image (`01fe020a…`): assembling 17 min → 5 min (11
  workers), writing 13 min → 51 s with the library; a build with every
  stage in the cache takes 6.5 min where it took 31. Every one of the original's
  28,383 tables is written again to its own bytes (`encode_table` of
  `parse_links`), so a later step could copy the tables whose blocks and
  map tiles are unchanged without reading them; not done, the pairing of
  two blocks to a table shifts with every block count that changes.

- **Destination entry of a big country** (Dec 16; found with
  `NTG1_STACKS`, below). Three loops grew with the square of a country:
  for every street the data lacks, `update_streets` normalised all names
  of the commune and made their collation keys again; `PagedList.insert`
  read every name of the list (token text) for each insert; and for every
  crossing of a new street the list of all new streets was searched.
  Luxembourg has 1,900 new streets in 106 communes; Poland's entry ran
  8 h 44 min without ending. Now a commune's name sets and keys, and a
  list's keys, are made once and kept with the list, and the new streets'
  records are in a dict. Memory:
  - `lit_update.Roads`: the roads' ends and names in arrays, read a
    tile's list after another; `streets()` gives `osm_streets`' streets
    in its order, one name's at a time (the names at a node and each
    name's addresses are found in sorted arrays), `grid()` is `_Roads` in
    two sorted arrays. Poland: 0.4 GB for the roads, the grid and the
    streets as they pass, where the lists took 5.3 GB. `osm_streets` and
    `_Roads` stay as the references: all 287,503 Polish streets (5.7
    million addresses) and 200,000 grid answers are equal;
  - `check_update` decodes the original, keeps what it compares in arrays
    (`_Before`), lets the session go and decodes the result: one session
    in memory where there were two. `check_update_together` is the old
    check; the tests compare the two on Luxembourg and Belgium (equal
    counts) and on three faulty results (the same fault);
  - `Field`, `Struct` and `Ref` have slots, and a session's table of old
    entries is two lists a block (`_Entries`): Poland's session 1.81 GB
    where it was 2.65 (Germany's then about 6.7 GB, France's 9.6).
    `Record` has none: `subset_lit` and `lit_street` hang notes on
    records, and only the whole suite showed it (a Luxembourg build cuts
    no region out of the LIT).
  - `TokenTable` keeps its tokens' expanded texts while its codes stay as
    they are: `encode_text` expanded and sorted all of a block's tokens
    for every name it wrote (a pass over Poland's streets: 27 min → 21).
  - a new street waits for the crossings as `_NewStreet` (its points in
    an array, the names it crosses), not as the street `Roads.streets`
    gave, which holds its nodes three times as tuples: of the 2.1 GB the
    loop over Poland's streets added, 1.0 GB is left (the new records and
    their house numbers); a pass peaks at 4.1 GB where it peaked at 5.0,
    with the same counts.
  - equal house-number items are one list in a session
    (`Session.shared`, for the disc's records as they are decoded and for
    each structure `house_struct` makes). An item is field 139 = 0 and a
    number: Poland's records have 2.28 million of them, 3,385 different,
    and they were two fifths of a session's fields and a third of its
    lists. Sessions measured with it: Poland 1.28 GB (1.81), Germany
    5.61 GB (8.02; 11 min to decode). Nothing changes an item in place;
  - `Session.finish` keeps, for every reference it renumbers, the field
    alone (the field holds its target; the pair beside it was 0.7 GB for
    Germany's 13 million references), and each entry's new place as one
    number (block << 24 | entry) in place of a pair.
    With these three a pass over Poland's streets peaks at 3.1 GB (4.1),
    with the same counts;
  - the decoder keeps one number object for each block and entry number
    its references name (`lit_records._NUMBERS`; Germany's 12.9 million
    references held 19 million of them, 0.5 GB): Poland's session 1.18 GB.
  A country whose new streets need more blocks is entered twice (in
  place, to learn how much room is missing, then in the blocks it moved
  to; `lit_move.move_country`), and checked: Poland 77 min in all on the
  code before the last two points, 7.6 GB at most (in the cache's build,
  with the roads and addresses: 239,383 streets added, 219,393 with house
  numbers, 384,441 crossings, the country 14.8 → 34.2 MB).
  The stage's count moves within a country: the named road pieces done
  (not the names: the first hundred are most of a country), the first
  pass and the later ones three tenths each.
  Luxembourg gives the same image after each of these (`01fe020a…`).
- **The map's lines in arrays** (Dec 16). The map stage held a country's
  built roads as a list, the segments made of them as tuples, and the
  dictionaries `chains` joins them with: Poland's process stood at 5.2 GB
  (6.3 million segments; on their own, with layer 0's lines: 5.7 GB at
  most). Now `gdb_for_tiles` reads the roads a tile's list after another
  into `gdb_country.Segments` (arrays, 29 bytes a segment), and
  `layer_lines` of a `Segments` joins them by numbers (`packed_chains`:
  a segment's kind and its two nodes are numbers, the ends at a node lie
  together in one array, each end's partner is a place in another) and
  gives the layer as `Lines` (8 bytes a point), which `_Index` reads like
  the list. Poland: 0.26 GB for the segments and a layer's lines, 0.8 GB
  at most. `segments`, `chains`, `_without_loose_ends` and the list path
  of `layer_lines` stay as the references: all of Poland's lines are
  equal on the five layers (1,391,882 on layer 0, with road numbers and
  map-only pieces), and tests compare the two forms on random towns.
  Luxembourg: the same image (`01fe020a…`). Layer 0's lines take 130 s
  where the lists took 80; the stage's time is the tiles' (Poland 45 min,
  39 of them layer 0).
- **Poland, built** (Dec 16, from its cache, on the code before the two
  entries above and the new streets kept slim): 2 h 49 min, an image of
  1.43 GB (`--regions 6`), read back. Tile inputs and levels from the
  cache 24 min, destination entry 77 min (its process 7.6 GB at most),
  the map 45 min (5.2 GB), the assembly 18 min, the image under a minute.
  The main process: 2.9 GB at most before the assembly, 4.5 GB in it; all
  processes together 12.3 GB for a moment (the 13 jobs that read the
  built-up areas for the map).
- **Freed memory counted as available** (Dec 16, macOS). A large block
  stays mapped after `free` as "reusable" pages, outside the process's
  footprint but among the system's anonymous pages until it takes them.
  Germany's main process (footprint 1.6 GB) had 14.2 GB of them after
  reading 109 tiles' split lines; `memory.available` said 7 GB where
  21 GB were to be had, and the roads of the 416 split tiles were read one
  job at a time (a tile a minute). `available` now adds the process's own
  reusable bytes (`_darwin_reusable`, `task_info`).
- **A tile's links for the searches over the group** (Dec 16).
  `build_group` keeps of every tile its `_GroupTile` (for a half of a
  split tile: all its links) until levels 3 and 4 are chosen; Germany's
  416 split tiles took the main process from 2.7 to 7.6 GB, about 12 MB a
  tile. `xac_tile.TileLink` has slots (each link's own dict was a third
  of it; a cache's files from before are read as they are), and a
  `_GroupTile` that comes out of a job has one object for a link's id and
  nodes and the keys they equal: one of Germany's tiles 24 MB where it
  was 35.
- **Levels 3 and 4 over the group in arrays** (Dec 17). Germany's level 3
  (832 pieces of 416 split tiles, 17,739 searches) took the main process
  from 7.6 GB to 14 GB, with peaks of 18 to 19 GB, and ran over two
  hours. Replayed on 60 of the pieces: 1,670 bytes a level-2 link, the
  same with the search itself left out. It was the network, not the
  search: a `GLink` and a key tuple a link, the `Graph`'s lists at each
  node, then for each of the up to 16 parts (`transit_links`: a class and
  below, with and without tunnels) a frozenset of its links, a `Graph` of
  them and the compiled search's lookup dicts (`_NativeSearch`), most of
  the time spent making these. Now `group_selection` makes a
  `higher_levels.PackedGraph` (arrays: a link's two node numbers, word
  and tunnel bit; a node's place; names only for the border nodes and the
  places tiles share) and `transit_marks` makes the search's arrays once
  for the whole network. A part is a mask of its links
  (`ntg1_through_kept` in `route_search.c`: a state of a link that is not
  kept is passed over wherever it is listed). On the 60 pieces: the same
  153,676 links chosen, 60 MB where 654 MB, 10 s where 173 s. The object
  form stays (`group_selection(packed=False)`, used without the library
  or with one built before) and `tests/test_group_packed.py` compares the
  two on random groups of tiles.
  The order of a part's links is now the network's. The object form
  takes them out of a frozenset of (tile, link), whose order changes
  from run to run with the hashes of the tiles' names; it matters only
  between two routes of exactly the same cost (two links of one class
  between the same two nodes), where the object form's choice depends on
  the run and the arrays' does not.
  `route_search.c` changed, so a library built before is older than its
  source and `native.library()` does not load it: `build_group` now
  compiles it again first (`native.refresh`, only where a library is
  there) and says so, in place of searching in Python without a word.
  Measured on Germany (Dec 17, 416 tiles, 17,739 searches): level 3 in
  43 min with the main process at 6.2 GB at most, level 4 in a minute.
- **A tile's group data held packed** (Dec 17). With the levels in
  arrays, what the main process held from the inputs to the levels was
  the tiles' `_GroupTile` objects: 5.2 GB for Germany. And after `del
  group` the process stayed at 5.9 GB through the layouts where 2.7 GB
  went in: Python's allocator gives a block of memory back only when it
  is empty, and what the build keeps (the chosen links, the marks) lay
  among the tiles' objects. For the same reason dropping the links a
  chosen level no longer needs gave nothing back (7 MB of 131 MB on eight
  pieces, also with what stays made anew). Now a `_GroupTile` holds the
  pickles of its nodes and links, and a reader makes them anew for the
  tile at hand (`nodes = tile.nodes`, once a tile, then lets them go);
  only the border nodes' tails, which the search marks, stay objects.
  `keep(links)` packs a chosen level's links alone, after level 2 and
  after level 3. On 43 of Germany's pieces: 77 MB where the objects were
  530 MB (1.8 MB a tile where 12.3), the same links chosen at level 3.
  Luxembourg, searched anew: the same level results, the identical image.
- **Where a silent stage is** (Dec 16). `NTG1_STACKS=<seconds>` makes the
  command line and every forked job write the Python stack of all
  threads to `<NTG1_STACKS_FILE>-<pid>.txt` every that many seconds
  (`memory.watch_stacks`, a thread that calls `faulthandler.dump_traceback`).
  Not `faulthandler.dump_traceback_later`: a forked process inherits its
  timer's lock held by a thread that does not exist there, and arming it
  again waits for ever (every worker of a build stood at its first line).
  `sample <pid>` shows only the interpreter loop, and `sys.remote_exec`
  needs root on macOS.

- **Tiles laid out at the same time** (Dec 17). The layout loop of
  `build_group` was serial, a minute a tile on one core: 6.5 h of
  Germany's 11 h from the cache, with the other cores idle. One after
  another, a tile's layout (`osm_xac.build`) does two things with the
  tiles around it. It reads its own old members as the tiles before it
  left them: the border slots that name their nodes and the street links
  (`ZE-NAMEN-MMI`) that name their streets have their new values by then.
  And it writes into members of others: the neighbours' border slots and
  street links, the level-3/4 containers, the global POIs, `ED722.xah`.
  What it reads so it carries into its new members as it is, slot for
  slot (nine fixed words a border tail, four bytes a street link), so the
  same values can be set afterwards. Now:
  - `build(..., own_only=True)` lays a tile out from the disc as it was
    and returns its own two members with what the rest needs (`state`:
    the node remaps of each level, the name permutation, the units, the
    global POI changes, the members that name the tile). The tiles run
    in forked workers (`_run`, as many as the memory holds), each
    result in the cache as `<tile>-<key>-own.pkl` (not chained to the
    tiles before it: a changed tile no longer lays out all that follow).
  - `_merge_layouts` puts them together in the tiles' order in the main
    process: the rest of `build` (`_shared`) on a view of the disc that
    takes each change as it comes (`xac_relayout.Live`; `overlay` copies
    every new byte for every state), while the new members of the tiles
    still to come wait and follow each earlier tile as their old members
    would have (`_follow`). A member that an earlier tile laid out anew
    counts as a neighbour only if it still names the tile, as the scan
    of the changed disc would find; the vector blocks of the containers
    are read once each (their named blocks by digest).
  - Extra block numbers: a tile takes the first spare numbers that the
    tiles before it left, and how many is known only after its layout.
    Every tile is given all of them, and the numbers it took are then
    exchanged for those it has in its turn (`numbers_in_turn`,
    `with_numbers`): how many a tile takes follows from its data alone,
    and a tile holds a block's number only in that block's header, in
    what it gives the members of others and in its report; all else
    addresses a block by its place. (The first version laid such tiles
    out a second time with their numbers: 123 of Poland's 149 tiles,
    18 minutes after the 20 of the first pass.)
  A tile's state (its remaps, megabytes as objects) is read from the
  cache for its turn of the merge and dropped after it; of the tiles
  still to come only the members and units wait, as bytes.
  The serial loop stays: it is the reference of the tests, what one
  worker or `NTG1_LAYOUTS=serial` runs, and `NTG1_LAYOUTS=both` runs
  both and stops the build unless every member, every report entry and
  every tile's roads are the same. Checked: Luxembourg with its two split tiles gives the
  identical image; Monaco's tile and the French tile around it, put
  together in both orders, are what one after another gives
  (`tests/test_layouts_together.py`).
- **The classes over the group kept in the cache** (Dec 17).
  `group_classes` (every class network driven both ways over all the
  tiles) was the one stage of `build_group` that a build from its cache
  did again: all the tiles' inputs read for their views, then the search
  in the main process, 17 minutes at 7.6 GB for Germany in each round of
  splits. Its result is kept as `classes-<key>.pkl`, named by the tiles'
  own inputs and the new border pairs (all it is given); with it and the
  inputs in the cache neither the views nor the search run.
- **The class networks' passes in C** (Dec 17). A build without the
  cache still searched: `attribute_encode.connect_directed` over all the
  main-road links of the group, in Python, once for every round of tile
  splits (Germany, 3.9 million links: 20 minutes a round, three rounds;
  its stack samples: the cheapest ways from the core half of the time,
  the strongly connected parts a quarter). Its three passes over the
  whole network are now also in `ntg1/class_network.c`, in the library
  of the route search (`native.class_network`): the largest strongly
  connected part of a class's links, the cheapest ways from it, and the
  stranded links in parts. The rounds, the choice of a way for a part and
  the sinking stay in Python, over the arrays the passes fill. Poland
  (1.55 million links, in a build): 508 s in Python, 47 s compiled, the
  same classes and report. Checked with 30,000 random networks built to
  have equal costs (`CompiledPassesTests` holds 400), Luxembourg (the
  image) and Poland; `NTG1_CLASSES=both` makes a build search both ways
  and demand the same, `NTG1_CLASSES=python` keeps the passes in Python.
  The library is compiled again when any of its sources is newer
  (`native.refresh`; before, only `route_search.c` counted).
- **Destination entry: one name's records found by place** (Dec 17).
  `lit_update.update_streets` matched each OSM street to the records of
  its name by measuring every one of them (`_nearest_on` over the
  street's segments): thousands of records by thousands of streets for
  a name like "Hauptstraße". Poland's entry took 78 minutes with it;
  Germany's showed a tenth done after 19 minutes and nothing more in the
  next 20, with ten hours forecast, when it was stopped. The streets
  come one name at a time: the name's records go into a grid
  (`_NameGrid`) and only those in the street's box, widened by `MATCH_M`,
  are measured. The same records in the same order
  (`tests/test_name_grid.py` against measuring all, at five latitudes).
- **Assembly: the new tiles' link ends read in worker processes**
  (Dec 18). The first half of the disc's assembly (`subset.builder`)
  renumbers the members in one loop, and for every level-1 tile with new
  links decodes its geometry to find where each link runs
  (`gdb_refs.link_ends`, for the map's route reference tables): most of
  that loop's 45 minutes for Germany's 443 tiles. The loop now only
  collects those tiles; their link ends are read after it in forked
  processes (`memory.run_forked`) and kept in the loop's order. The
  map's preparation reads the road shields' letters from every finest
  tile of the area (`gdb_country.shield_letters`, five minutes for
  Germany): by clusters in forked processes too, the counts added in the
  clusters' order. Luxembourg's image is the same with both.
- **The map's tiles in worker processes** (Dec 17). The map stage rebuilt
  every map tile of the countries' area in one loop: Poland's finest
  layer 4,079 tiles in 30 of the map's 37 minutes, Germany's 10,291 in 81
  of 127. A tile depends on nothing outside its cluster (a cluster's
  tiles share its room for divided tiles), so
  `gdb_country.rebuild_area(workers=)` gives whole clusters, about
  `TILES_A_JOB` tiles together, to forked processes
  (`memory.run_forked`) and puts the results together in the clusters'
  order; the stage's progress now moves inside a layer. Poland's map
  with 11 workers beside two other builds: 15 minutes in all (7 of
  preparation, which is still serial: land use, shields, the roads as
  lines and their index; layer 0 in 5.5, of which 3 with one job alone
  for memory), all 4,904 changed tiles and every count equal to the
  serial loop's, in the same order. A test builds a strip through
  Monaco both ways.
- **Destination entry: a country's blocks decoded and encoded in worker
  processes** (Dec 17). Each block is decoded and encoded by itself
  (Germany's 4,000: 17 minutes to decode, each time, and as long to
  encode). With `lit_update.WORKERS` > 1 (the build sets it in the
  country's process; `NTG1_LIT_WORKERS` for the tests) a session's
  blocks are decoded in forked processes and come back in a plain form
  (`lit_records.plain`: nested tuples of numbers and bytes, which pickle
  fast; a block's objects pickled as they are took half as long to read
  back as to decode), the blocks to write are encoded in forked
  processes and come back as bytes, and so are the copy of a country
  that moves and its check (`lit_move`). Luxembourg's 24 blocks: decoded
  here in 4.5 s; from the plain form 1.4 s in this process, the rest in
  the workers. A forked job freezes its collector's view of what it
  inherited (`memory._child`), so a job of a process that holds a
  country copies none of it.
- **Destination entry: a country's blocks written without tables of
  every record and reference** (Dec 18). `Session.finish` turned each
  of a country's references into an object that names its target
  (`_To`), listed the fields that hold one for every record, and built
  two tables in each round: every record's and every item's new number
  by `id`. For Germany's five million records and 13 million references
  that was about 2 GB on top of a session of 8 GB, the peak of the whole
  build (11.0 GB in the entry's process, Dec 17). Now a reference stays
  as it is until its block is written: an old one names its target
  through the entries as they were decoded (`_Entries`, with each
  entry's number among its record's items), and the target's new number
  is its block (`Session.where`), its record's entry and the item's
  place, which is where it was unless the record's items changed (then
  the record's items are looked up, for that record only). The fields
  with references are one list a block, the numbers one array a block.
  Poland: 0.05 GB over the session in place of 0.39, the same blocks
  and numbers, the same time. `finish_by_tables` is the old way, and
  `NTG1_FINISH=both` runs it after the new one and compares.
- **Destination entry: a country's update in a process of its own**
  (Dec 18). The update and its check ran in one process, one session
  after the other; the check of Germany rose to 10.7 GB again after the
  update's 11, because a freed session leaves its pages with the
  process. `_lit_for_tiles` now runs each `update_streets` through
  `memory.apart` (`lit_update.APART`), so the check's session starts in
  a process that never held the update's. What the check needs of the
  original (`_Kept`) is a named temporary file that the update's process
  hands over; a block too large comes back as a value, not as the
  exception. A process that `apart` forked stays frozen when it forks
  again (`memory._APART`): thawing would hand its collector everything
  it got from its parent.
- **Destination entry: what the check keeps of the original, small**
  (Dec 18). Since Dec 17 the update takes what its check compares with
  (`_Before`) from its own session, which saves decoding the original a
  second time (17 minutes for Germany). Built beside the session it was
  1.9 GB for Germany: the text of every name, the raw names of every
  page read for them, a table of every record's place; the entry's
  process stood at 12.5 GB in the pass of Dec 18 (11.0 before). It keeps
  64 bits of each name now (`_name_mark`), reads a page's names once and
  lets them go, and asks for the place of the communes' records only
  (`_decoded_at`).
- **A smaller computer's numbers on a large one** (Dec 18):
  `NTG1_PRETEND_MEMORY_GB=16` makes `memory.total()` 16 GB and takes a
  fixed amount off `memory.available()`: what was available at the
  start, less the 11 GB such a computer has with 5 GB in use by the rest
  (`NTG1_PRETEND_OTHER_GB`). The worker counts (2 build workers and 13
  readers instead of 11 and 16 on the Mac Pro) and the scheduler then
  act as there, and the "free" of the build's lines is the memory left
  there: where it reaches zero, that computer would compress or swap.
  The processes keep the real memory, so nothing slows down or fails;
  start such a run on a quiet computer.
- **A job's memory estimate: the lowest line over the peaks** (Dec 18).
  `memory.Budget` took the smallest peak as its base and the steepest
  rise above it per byte of input as its slope. Germany's assembly read
  its 443 tiles' link ends one process at a time with 15 GB free: a tile
  of 548 bytes that took 3 MB more than the smallest job had made the
  slope thousands of bytes per byte, and every tile of a MB looked like
  many GB. The estimate is now the line over all peaks that is lowest
  at the jobs' mean size (`_line_over`: an edge of the peaks' upper
  hull), never under the smallest peak. On Germany's tiles: 0.30 GB for
  the largest (it took 0.23) instead of 1.18, and 11 at once.
- **The tiles' areas in a file while destination entry and the map run**
  (Dec 18). The main process only waits then, and what it holds lies
  under the build's largest processes (Germany: 3.0 to 3.6 GB beside the
  entry's 11 to 12.5). A third of it on Poland (0.45 of 1.5 GB) was
  `report["sides"]`, which only the entry's and the map's own processes
  read (`gdb_country.report_area`). `osm_country.map_and_entry` puts it
  in a file meanwhile (`_Aside`, `aside.pkl` in the build cache) and
  gives it back when the two stages are done.
- **Cutting the extract: the parts put together only as the free memory
  holds** (Dec 18). The last step of `osm_cut.cut` holds a whole tile's
  part in each worker; a pool of twelve took 10 GB for Poland whatever
  else ran. It goes through `memory.run_forked` now, the largest parts
  first.
- **Layouts put together: a block's names kept by its place** (Dec 18).
  `_merge_layouts` asks, for every tile in turn, which blocks of the
  members around it name the tile: the level-3/4 files whole, and each
  detailed neighbour (`xac_relayout.names_blocks`, a full parse). The
  blocks' names were kept by a digest of their bytes, so every tile read
  and hashed every block of the big files again, and parsed its
  neighbours: 16 minutes of one loop for Germany's 443 tiles, with the
  stack samples in the digest and in `parse_block`. In the live view the
  bytes at a place never change (a member put anew gets a new place), so
  a block's names are kept by where it is (`names_at`), and the
  neighbours are asked the same way (`names_any`). Luxembourg with
  `NTG1_LAYOUTS=both`: 37 members, none differ.
- **Destination entry: a country's decoded records a tenth smaller**
  (Dec 17). The entry of a country holds all its street records
  decoded (`lit_update.Session`; Germany 8 GB, and 11 GB at the
  update's end beside 3 GB in the main process: the largest of a
  build). What they are made of (Luxembourg): lists 35% (six a
  record), fields 31%, references 14%, the records' own objects and
  their dicts 10%; streets a third, locality sets and name pages a
  fifth each: nothing large that the update never reads. Decoded for a
  session (`lit_records.sharing`), equal references are one object
  (Luxembourg: 120,590 references to 51,343 entries), equal numbers
  one, lists have no spare room, and `Record` has slots (with three
  for the notes writers hang on records). Luxembourg's records: 39 MB
  to 32 MB; Poland's session 1.17 GB to 1.05 GB, decoded in 144 s
  instead of 137. Nothing can tell the difference (references are
  frozen); the images are the same. More than that needs another form
  of the records than objects and lists.
- **Destination entry: a country's records read twice, not four times**
  (Dec 17). Decoding a country's street records is the slow part of
  its entry (Germany: 13 to 17 minutes and 8 GB a time), and they were
  decoded four times: for the update, twice for the final check (the
  original, to compare with, and the result) and once more in the main
  process for the index of references the next country needs.
  `update_streets` now keeps what the check needs of the original
  (`_Before`, from its own session before it changes anything, in a
  temporary file until the check: `_Kept`); the check uses it when the
  blocks it would decode are the same bytes, and decodes as before when
  not (`tests/test_country_map_entry.py`, `tests/test_lit_move.py`: it
  is what a session decoded for it gives, also for a moved country
  that gave its empty last blocks back). The index of references is
  not brought up to date after the last country. Luxembourg's image is
  the same.
- **Destination entry: a new street's nearest record found by place**
  (Dec 17). After the names, the loop over the streets stood in the
  streets the data lacks (Poland: 239,383 of 287,503): to find the
  commune of a new street, every street record in the nine 2 km cells
  around it was measured against every point of the street, a city's
  thousands of records for each of its new streets, and the loop runs
  twice when the country moves to new blocks (Poland: 20 minutes a
  pass, three of three stack samples in that line). `_RecordGrid.nearest`
  measures one record near the street first; no record farther than
  that from the box of the street's points can be nearer, so only the
  records in the box so widened are measured, in the order the old
  search had them (of equal distances the first wins: records share
  places). `nearest_one_by_one` is the old search, the reference of
  `tests/test_name_grid.py`; a dense town of 20,000 records: 170 times
  faster. Luxembourg's image is the same.
- **Street links among the pieces of split tiles** (Dec 17). After the
  layouts `tile_split.link_streets` runs once for each split tile over
  the pieces of all the others, and read every name of each (`_names_of`)
  for the one section it uses. With Germany's 70 split tiles that stage
  stood for 15 minutes without a word; it reads the `ZE-NAMEN-MMI`
  section alone now.
- **A tile's input: the matcher's index holds a segment once** (Dec 18).
  In a build from nothing "tile input" was the slowest stage of the
  routing (Poland: 143 jobs in 34 minutes, 0.5 to 4.9 GB each, five at
  once at most and held back for memory most of the time). On Poland's
  largest tile (`PL24`, 2.6 million road segments) the job took 74 s and
  4.6 GB at its peak, 50 s and 3 GB of it in `osm_match.build_index` for
  `learn_templates`: each segment was filed under every grid cell around
  its box, nine or more. The index files a segment under the cells its
  box touches, as a number, and `get` looks into the nine cells around
  the one asked for: the same segments in the same order
  (`build_index_wide` is the old index, the reference of
  `tests/test_osm_match_index.py`). The job: 58 s and 2.2 GB, its
  result the same bytes; Luxembourg's image built from its parts alone
  is the same. What is left of the 2.2 GB is the tile's part itself
  (1.2 GB as Python objects, 2.9 million nodes and a million ways).
- **A tile's area: each old tile read once, and plainly** (Dec 18).
  `tile_sides` decoded the tile and its neighbours (eight for an inner
  tile) in full, with attributes, names, places and house numbers, for
  their nodes' places and the points along their links: 55 of the 146 s
  of `PL24`'s graph job, and every tile was decoded again for each of
  its neighbours. `GeometryDecoder.decode(..., plain=True)` stops after
  the nodes and links, `osm_xac.side_points` is what one tile gives,
  and a build keeps it in its cache (`side_points_name`,
  `tile_sides(kept=...)`; the split's line search too), so a tile is
  read once. `old_border_nodes` reads plainly as well, and
  `osm_country.roads` no longer imports and subtracts two sets on each
  of a tile's three million calls. `PL24`'s graph job: 122 s with
  nothing kept, 85 s with its neighbours' points kept, the same graph
  byte for byte (`tile_sides_whole` is the old form,
  `tests/test_tile_sides_kept.py`).
- **The side test in C** (Dec 18). Samples of the stack of what was left
  of `PL24`'s graph job (cProfile misleads here: it charges the small
  functions several times their share): 35 % in `Sides.inside`, the
  nearest old point to each of 272,000 nodes, some 300 points measured
  for each. `side_test.c` (in the library of the route search,
  `native.side_test`) does the rings over the packed cells as they are,
  in Python's order and with Python's arithmetic (a float's square is
  the C library's `pow` as in CPython, a whole number's is exact; of
  equal distances the first wins), so `Sides.open` has nothing to
  unpack either. `Sides.inside_plain` is the Python loop, used without
  the library, for cells that are not packed and for numbers that are
  neither int nor float; `tests/test_side_compiled.py` compares the two
  on places made to have equal distances, `NTG1_SIDES=both` checks every
  answer of a build and `NTG1_SIDES=python` turns the compiled test
  off. The shape simplifier (`_simplify`, 17 %) has its distance written
  into its loop, a span's numbers taken once (`_simplify_plain` is the
  reference, `tests/test_simplify_same.py`). `PL24`'s graph job: 67 s
  (146 s before the day's changes) and 1.7 GB at its peak instead of
  1.9, the same graph byte for byte. The map's area test
  (`gdb_country.Area`) asks the same `Sides`.
- **A kind of job's memory estimate lasts for the build** (Dec 18).
  Every run of the scheduler started on the first guess (1 GB + 40 per
  byte of input), on which a stage's largest job, started first, takes
  all the room: "1 at once" until it ends, a minute or two. A build
  from nothing runs the tiles' graphs in the first round, again with the
  border nodes' roads agreed and again for the halves of every round of
  splits (Poland: a dozen such starts in its routing). `osm_xac._run`
  now gives the jobs of one function one `memory.Budget` for the whole
  build (`_budget_of`), so a later run starts on what the earlier ones
  took; the line at a run's end tells that run's jobs only. The first
  guess is 24 per byte (the steepest line seen was 21.5, a tile's input
  before its index was made small).
- **The cut's readers by the memory free at each phase** (Dec 18). The
  cut ran every phase with `osm_country.reader_workers` processes,
  counted from the computer's memory alone (16 GB: 13). Its later
  phases have the node table and the bitmap in the main process
  (Poland 3.1 GB, Germany 4.9 GB), and a reader takes about 0.5 GB of
  its own: on 16 GB, more than is free. `osm_cut.readers_now` starts a
  phase with as many readers as the memory free at that moment holds
  beside the reserve (0.75 GB each; that computer, Germany: 4). The
  parts do not depend on the count (`tests/test_osm_cut.py`).
- **The same graph in every run** (Dec 18). Poland built from nothing
  came out with 91 of 1,126 members other than the reference's. One
  cause was a tile's graph (`PL1A`, built again with its border nodes'
  roads agreed): of the 313 graphs in the two caches, the only one that
  differed (the other cause is the next entry).
  `osm_tile._ways_to_main_part` joins a loose piece of the
  roads at a border node to the rest by the shortest chain of left-out
  ways, and started from the ways at the piece's nodes in the order of
  a set of these nodes. The set holds border and cut nodes beside OSM's
  ids. The ids stand in a set in one order every run; a border or cut
  node (a tuple with a text) sits in another slot each run and now and
  then pushes an id to another place, and with it another way is found
  first among those as near: with `PYTHONHASHSEED` 1 to 6 that graph
  came out as the reference's five times and once as the fresh
  build's.
  The first fix (`7bb86c3`, the ways in the order of their ids) gave
  `PL1A` as the reference has it, and was checked on nothing else: a
  build of Germany from nothing then had 274 of 1,022 graphs other than
  the old cache's, because the ids' order in a set is not the order of
  the ways' ids, on any tile with two chains as short. The fix that
  stands: the piece's nodes in the order a set of their ids has, worked
  out by `osm_tile._set_order` (CPython's table: a slot from the value,
  nine slots in a row and then a jump, four times the count when three
  fifths full) and not read off a set, the border and cut nodes
  counting for the table's size alone. That is the order every build so
  far was made with whenever those nodes were in no id's way, the same
  in every run and on every Python (`tests/test_join_order.py`: the
  worked-out order against real sets of numbers). With it five of
  Germany's changed tiles come out as the old cache has them, and
  `PL1A` as the reference under eight seeds. `CACHE_VERSION` is 12
  (10 and 11 hold graphs of the first fix). The builds that gave the
  same image before had all taken their graphs from a cache (so does
  the check below, as it is written), which is why this never showed.
  The lesson for a fix of this kind: it must give the old result
  wherever the old result was steady, and that is checked on a whole
  country's graphs against a kept cache (digests: the scratch script
  `graph_digests.py`), not on the one case that showed the fault.
  To find such a thing: compare the caches of two builds file by file
  (same names: the keys hold what went in), the first stage whose
  files differ, then that job again under several `PYTHONHASHSEED`.
- **A group's search right at a link of no length, and one choice among
  equal routes** (Dec 18). The rest of that difference was in level 2 of
  the split tiles: 6 of Poland's 41 choices were not the reference's.
  Two things, both in the search over a group of tiles
  (`osm_xac.group_selection`):
  - A mistake in the array form of Dec 17 (`higher_levels.transit_marks`).
    It took a link's heading from its far end as `atan2(-dx, -dy)` of the
    near end's differences. For a link of no length that is -180 degrees,
    where `Graph.heading` (each end's own differences) gives 0, so a
    route through such a link paid for a turn right round and the search
    went a dearer way: in `PL0F` one route of 36 links was missing.
    Links of no length stand where a tile is split (a cut node on a
    road's node). The form's tests and Luxembourg's two split tiles had
    none on a best route; Poland's and Germany's builds after Dec 17
    took their choices from caches made by the object form. Each end's
    own differences now; `tests/test_group_packed.py` has such links.
    With it, of 35 split tiles' level 2 chosen again on a copy of the
    reference's cache, 34 are the reference's to the link, and so are
    levels 3 and 4 over the country but for the tile below.
  - A choice by chance in the object form (`transit_links`), there from
    the start. OSM has roads drawn twice over the same nodes (in `PL07`
    a two-way road and a one-way one), so two routes cost the same to
    the last bit, and which is taken follows the order of the links. The
    object form took each part's links out of a frozenset of `(tile,
    number)`, whose order changes with the run's hash seed: `PL07` came
    out with 6,058 links under one seed and 6,060 under three others,
    and the reference holds a third mix. No code gives that image again
    from nothing. The array form has the links in the network's order
    (the tiles in the group's order, a tile's links in the order of the
    level below); the object form of a group's search has that order too
    now (`in_order`), so both take the same of two equal routes, the
    first link of twins (tested, with names that hash differently each
    run). A tile's own level 2 keeps the frozenset: its links are
    numbers, whose order is the same in every run, and all the tiles'
    inputs so far were chosen with it.
  A tile's new border nodes are walked in sorted order too where its
  data is made (`new_tile_input`; a set of `("cut", n)`).
  `CACHE_VERSION` was 11 with this. Luxembourg from its parts alone gives the same
  image under `PYTHONHASHSEED` 1 and 2, with the same content in every
  file of the two caches. A build from nothing is the same in every run
  from here, and differs from an image made before in such twins alone
  (Poland: `PL07`, a handful of links at levels 2 and 3). To check a
  build against an older cache, compare the stages' files
  (`*-level2.pkl`, `group-*.pkl`: sets of link numbers by tile) and
  look at the links that differ: twins have the same two nodes.

- **A forked worker that could not end** (Dec 19). A build of Germany
  from its cache stood still after twelve minutes: one worker had done
  its job and hung at its last step, where `multiprocessing` flushes the
  standard streams. It had been forked in the second the main process's
  heartbeat thread wrote its line, so its copy of `sys.stdout` had the
  stream's lock held, by a thread that does not exist in the copy. Any
  build could have stopped so: with a fork for each tile's job and one
  heartbeat line a minute it was only unlikely. `progress.py` now takes
  every tracker's lock before a fork (`os.register_at_fork`), so no
  line of ours is being written while the process is copied, and a
  forked worker gets new objects for its standard streams, whatever
  another thread did to the old ones (`tests/test_fork_streams.py`: a
  fork waits for a slow line; a worker forked while a thread is stuck
  in a write to a full pipe still flushes and ends, where the old code
  hangs). A reminder for all code here that forks: a thread that holds
  a lock at the fork leaves it held in the child.

- **Destination entry: less beside and under a country's update** (Dec
  19). Germany's update of its street records is the peak of the whole
  build. As a 16 GB computer would run it (`NTG1_PRETEND_MEMORY_GB=16`)
  all processes together took 15.4 GB there: the main one 1.8, the
  country's (`_entry.one`) 1.9, the update's (`once`) 11.1 and its encode
  jobs. By the step (`"NOTE"` lines of a hook around the steps): blocks
  decoded 7.2 GB, communes and collation 7.8, what the check keeps 8.1,
  records by name and place 8.2, roads by place 8.6, the loop over the
  streets 10.0, blocks written 10.4, the blocks outside the country
  11.1. Three things did not have to be there: the tiles' areas, read
  back from their file for the country's input, stayed in the country's
  process (now the input is made in a process that ends with it:
  `apart`); the tables that only the search needed stayed while the
  blocks were written (let go before `Session.finish`, with
  `Roads.forget`); and the session stayed while the blocks outside were
  decoded (`update_streets` now keeps it in `_streets_in_session`: after
  its return and one `gc.collect`, 4 s, the process falls from 9.2 to
  4.6 GB). Measured the same way after: 12.3 GB together, the update
  10.1 at the end of its loop, the country's process 0.5. The result is
  the same to the byte (Germany: 4,549 blocks, every count; Luxembourg's
  image). What is left is the decoded session itself (7.2 GB): less
  needs another form of the records.
- **A process that waits gives its freed memory back** (Dec 19). macOS
  keeps a process's freed large blocks mapped as "reusable" pages and
  counts them as used until it needs them. `memory.available` takes the
  asking process's own off (Dec 16), but no process can know another's.
  Germany's map as a 16 GB computer would run it: the main process
  waited with 8 GB of such pages (resident 10.4 GB, footprint 2.0), the
  map's process found "0.0 GB available" where the main one's line said
  4.3 GB free, and ran its jobs of 0.2 GB one at a time: a fifth of a
  layer in twenty minutes, where the whole map takes 24.
  `memory.give_back` (`malloc_zone_pressure_relief`) hands them to the
  system at once (2 GB in 0.2 s), and `apart` calls it before it starts
  the other process and waits. That frees the large blocks only: what
  was freed inside regions still partly in use stays (the main process
  still had 2.3 GB so, and the map's process saw 1.0 GB where 3.3 were
  to be had, one job at a time again). So the waiting process also tells
  the other of its count, in a shared cell that it keeps up to date
  twice a second (`memory._Waiting`), and `available` takes off the
  counts of all that wait for the asking process. A measure that only
  one process can take is not a measure for its children.
- **Workers by the cores** (Dec 19). `default_workers` sized every worker
  at 3.5 GB, from before the jobs started by the free memory: a 16 GB
  computer got two, and Germany's cached stages alone took 64 min with
  two where seven take about 40. The jobs that are large run under
  `memory.run_forked`, so the count is now the cores less one, and of the
  memory only 1 GB a worker beside 8 GB for the main process and the
  system (1 on 8 GB, 4 on 12 GB, 7 on an eight-core 16 GB laptop, 16 on
  the Mac Pro). The one pool of forked processes that did not look, the
  Python form of the searches over the group (no compiled library), now
  takes only as many as the free memory holds copies of its process
  (`higher_levels._processes`). Measured with `--workers 7` as a 16 GB
  computer: Germany from its cache and Poland from nothing, above.
- **Without fork, the streamed build** (Dec 19). The Windows work
  (`memory.can_fork`, Dec 14) and this work met in the same places: the
  stages added since (a stage in a process of its own, the cut's
  finishers, destination entry's block jobs, the assembly's link ends,
  the land use reading) now ask `can_fork` too, and without fork the
  extract is cut as a stream in a fresh process that is given the tiles'
  boxes (`osm_country._cut`). Luxembourg from nothing with
  `NTG1_NO_FORK=1`: the same image, 33 min in one process (12 min with
  fork and 16 workers), 6.4 GB at most.
- **The app's needs by the extracts** (Dec 19). Working space 6 times
  the extracts (it was 16), and the memory wanted
  `max(8 GB, 6 GB + 2 × extracts)` instead of 12 GB for everything: 8 GB
  for Luxembourg or Czechia, 10.5 GB for Poland, 15.1 GB for Germany
  (`ntg1app/osm.py`).
- **The collector off in a tile's job** (Dec 24). A job makes millions of
  small objects that live until it ends, and Python's cyclic collector
  went through them thousands of times to free next to nothing (7,168
  young collections in one Polish tile's road job). `osm_xac._run` now
  turns it off for a job: for good in a forked job (`_in_worker`), for
  the time of the job where it runs in the build's own process (one
  worker, Windows). A median Polish tile (`PL0V`) from its roads to its
  members, in one process: 186 s to 158 s (roads 48.8 to 41.3, input 40.8
  to 34.8, level 2 9.4 to 8.3, sizes and layout 79.8 to 69.1), the same
  13 members; its peak 1.55 to 1.67 GB, which the jobs' estimates learn
  from the peaks as before. `NTG1_COLLECTOR=on` leaves the collector on.
  Not measured yet: destination entry, the map and the classes over the
  group, whose jobs do not go through `_run`.
- **The modules compiled with Cython, for a computer that builds much**
  (Dec 24; optional and off until its command is run).
  `python3 -m ntg1 build-modules` compiles the package's own modules as
  they are, with no types added, into `ntg1/_compiled` (not in git; needs
  Cython and a C compiler, about 5 minutes with six at a time). 104 of
  110 compile; `gdb`, `gdb_refs`, `global_locality_index`, `locality_ids`
  and `locality_ids_v2` end Cython 3.3.2 with an error inside itself and
  `higher_levels` with a type error of its own making, and stay Python.
  `core` is left out: compiled code takes a built-in's name from the
  built-ins and not from the module, and a test puts its own `open` into
  `core` (the disc opened once after a fork).
  A module is loaded from there only while its source is the one it was
  compiled from (`compiled._Finder`, by the source's hash), so after an
  update the changed modules run as Python until the command is run
  again; the build's first lines say how many run compiled and which do
  not. `NTG1_COMPILED=0` runs everything as Python, `build-modules
  --remove` takes them away. The build cache's stamps read a compiled
  module's `.py` as before (`compiled.source_path`).
  - One Polish tile (`PL0V`) from its roads to its members, one process,
    collector off, four runs each in turn beside another build: 164 to
    177 s as Python, 128 to 135 s compiled (roads 39–49 to 30–34 s, input
    35–45 to 27–32 s, sizes and layout 68–76 to 56–59 s), the same 13
    members.
  - The Luxembourg check build, four workers, the same tree with and
    without `NTG1_COMPILED=0`, beside another build: 15 min 48 s as
    Python (user 1,958 s), 13 min 33 s compiled (user 1,746 s), peaks
    6.14 and 6.06 GB, the same image (`cc2ec6092f97…f21b70a20`).
  - Memory: a compiled function that holds inner functions keeps what
    they share in a cycle, which only the collector frees. With the
    collector off, one process doing all of a tile's steps peaked at
    2.7 to 2.8 GB against 1.7 GB; with it on 1.64 GB (and 151 s). In a
    build each step is a process of its own that ends, and the jobs'
    estimates learn from the peaks, so the Luxembourg build's peak is no
    higher; a big country is still to be measured.
  - The code compiles with annotations left as Python reads them
    (`annotation_typing=False`: `tail: list = ()` takes a tuple), and
    with no fused multiply-add, as the C search. Two rewordings made
    `osm_xac` and `attribute_encode` compile: a name that inner
    functions use is set to None where it was deleted, and a generator
    inside `tuple()` is a list.
  - Not done: Windows (the command should work there with Visual
    Studio's build tools; not tried), the packaged app (it stays
    Python), and types in the hot loops, which is where Cython's larger
    gains are.
- **The searches over a group: a plan, and threads by the cores** (Dec
  24). Two changes to `higher_levels.transit_marks`:
  - *A plan of each part* (`ntg1_plan_new_1`, `ntg1_plan_search_1` in
    `route_search.c`). The search read nine arrays, five or six places
    far apart at every step. A plan numbers a part's states node by node,
    so the states entered at a node are one run, and keeps what a step
    reads of a state in one record (40 bytes) and what a search writes
    in another (16 bytes, each thread its own). The steps and their order
    are the old search's, so the marks are the same: Poland's level 3
    (1.28 million links, 2.3 million states) 0.57 s to 0.38 s a search,
    1.5 times. Tried and no better: nodes in breadth-first or Hilbert
    order, a heap with four children, the bend without `fmod`.
    `NTG1_SEARCH=both` runs both searches for every call and demands the
    same marks; `NTG1_SEARCH=arrays` is the search as it was.
  - *Threads by the cores* (`higher_levels.THREADS`, `search_threads`).
    The search ran on as many threads as the build has workers, and
    workers go by what a Python job takes: France's level 3 ran on 6 of
    the Mac Pro's 24 threads, 2 h 27 min a round and three rounds, and a
    build without fork (Windows, one worker) on one. A thread of the
    search takes 20 bytes a state, so the searches over a group now run
    on the processors but one (`NTG1_SEARCH_THREADS` sets another
    number): as many as the workers in any case, more as the free memory
    holds them. The result does not depend on the count. One part of
    Poland's level 3 (352 searches) on the free Mac Pro, the whole call
    of `transit_marks`: the arrays on 6 threads 43.8 s (as a build with
    six workers ran it), the plan on 6 threads 34.0 s, on 11 25.3 s, on
    23 21.7 s; the arrays on 23 threads 27.5 s; the plan on one thread
    122 s. Each time twice, within 0.4 s, the marks the same. So the
    searches themselves take about 106 s of one thread and go by the
    threads (about 18 s on 6, 5 s on 23), and about 16 s of every call
    is the part's arrays being made in Python, one thread whatever the
    count: now three quarters of the call, and the next thing to move
    into C (the loop of `transit_marks` over the links: `travel`,
    `primary_index`, the headings).
  Checked on Dec 24 with the Luxembourg build from its clips alone, on
  the free Mac Pro: master `d859f18`, this change, and this change with
  `NTG1_SEARCH=both` under another `PYTHONHASHSEED` wrote the same image
  (`a61e0f14aac7…20f8c6d4`); so did master without its compiled library
  (26 min 27 s, the searches in Python). Master 11 min 58 s (user time
  2,223 s, peak 6.04 GB), this change 11 min 01 s and 11 min 07 s (2,079
  and 2,107 s, 5.99 and 5.93 GB): Luxembourg is the collector's gain
  alone, its group is searched in seconds. The tiles' jobs up to the
  group's levels took 3 min 56 s and 3 min 20 s; entry, the map and the
  assembly after them the same in both. Again after master `23c3128` was
  merged in: master and this change with `NTG1_SEARCH=both` wrote the
  same image (`cc2ec6092f97…f21b70a20`), and the 698 unit tests pass.
- **A tile's size decided before levels 3 and 4** (Dec 24; this one
  changes which tiles are split, and so the image). A tile too large for
  34 blocks was found by the size check after the searches over the
  group, and a split there means the next round searches the whole
  region again: in nearly every country that splits tiles (Germany,
  Poland, Italy, the Netherlands…), once; France's level 3 took 2 h 27 min
  a round. What the searches decide of a tile's size is little: the bytes
  of its level-2 network, its middle band and the rest are known when
  level 2 is, and levels 3 and 4 only cut the network's bytes into up to
  three bands, each of which starts a block. So `build_group` now checks
  every tile before the searches (`build(..., sizes_only="early")`, in
  the workers, kept per tile; `osm_xac.may_be_too_large`) and splits a
  tile that *could* need more than 34 blocks: the blocks its three sums
  need and one more for each of levels 3 and 4 the tile has. A tile that
  passes fits however the levels fall, so the check after the searches
  finds no tile too large any more (it still counts the spare block
  numbers); a tile that is stopped could have fitted, and is split all
  the same. On the kept caches' final rounds that is 14 of Germany's 443
  tiles (3 %), 4 of 124 in Benelux, 2 of 99 in the four Balkan countries
  and none of Czechia's 66. The check after the searches compares its
  bytes with the early ones and says where they differ
  (`report["sizes_before_levels"]`); `NTG1_SIZES=both` stops the build
  there, `NTG1_SIZES=late` is the build as it was, with the old image.
  Checked on Bosnia (Dec 24, a fresh cache each): with the check and
  with `NTG1_SIZES=late` the same two tiles are split (`BA0B`, `BA0E`),
  before the searches and after them, and the same image is written
  (`2f9a9f29f89f…aa520db37`); `NTG1_SIZES=both` found the bytes equal in
  every tile, there and in Luxembourg, whose check image stays
  `cc2ec6092f97…f21b70a20`. The early check took 22 s for 22 tiles on
  four workers.
  **Since PR 33 (Dec 26) the early bytes are an upper limit, no longer
  the bytes themselves**, and what is said above of equal bytes is of the
  code before it: a link's attribute word now says the highest level the
  road is on (`settle_words`), so the words of the roads that levels 3
  and 4 take are known only after the searches. Found on Dec 28 by the
  Luxembourg check on the current master: `NTG1_SIZES=both` stopped the
  build, every tile's bytes differed. What a word costs is its override
  words, none, one or two by what the disc's dictionary holds
  (`xac_tile.attribute_entry`), and nothing else of a node's bytes
  follows the levels. So the early check now counts every link of the
  level-2 network with the word, among those of the levels the tile has,
  that takes the most override words, and the links off it with their
  level-1 word (`osm_xac.costliest_words`): no choice of levels 3 and 4
  needs more bytes, and a tile that passes still fits however the levels
  fall. (A margin on the level-2 bytes was tried first: Czechia's
  networks grew by 0.64 % at most after the searches, Luxembourg's
  largest tile by 1.67 %, too near any margin worth having.) Measured on
  the current master, Dec 28, Luxembourg's 5 tiles and Czechia's 66 built
  up to the check after the searches: no network over its count, the
  middle band and the rest the same to the byte, the networks 1.3 to
  7.2 % under their count (the tiles over 700 KB: 4.5 % at the median).
  That slack is the price: a tile whose network would have just fitted
  is split. Counted on France's 564 tiles of Dec 26 with 4 to 6 % more
  network, about 8 to 12 more tiles are split than the exact check of
  Dec 26 split (an estimate; France has not been built on the current
  master). `NTG1_SIZES=both` stops the build where a network came out
  over its count or another band changed, and says how far under their
  counts the networks are (`beyond_the_early_count`). The Luxembourg
  build writes master's image (`f991f1395028…edb6b6288`), and Czechia
  built whole in 38 min 04 s on 16 workers (no tile of its 66 is split,
  early or late; `54a3ad5ceae1…8808626385`, verified).
  The France measurement below is of the exact check, before PR 33.
  **Poland (Dec 24–25, Mac Pro, region 6, 16 workers, from nothing, each
  once on a free machine): no time gained.** With the check, 10 tiles are
  split before the searches (2 min for 143 tiles), 153 tiles in the end,
  2 h 21 min with the cut (8 min 30 s); with `NTG1_SIZES=late` 6 tiles
  are split after them, 149 tiles, 2 h 10 min on the first build's
  clips. Both reach the layout 54 min after the cut; from there the build
  with four more tiles took about 3 min longer. Poland's levels 3 and 4
  over the group take about 2 min on 23 threads (about 5 min with six
  workers on Dec 22), so a round thrown away after them costs no more
  than the early check does, twice 2 min here.
  Both discs verify.
  **France (Dec 26, Mac Pro, region 0, 16 workers, from nothing, once,
  the machine to itself): about 55 min gained, for 12 more tiles.** The
  check stopped 40 of 523 tiles before the searches, in 7 min; on Dec 23
  the check after them found 28 too large. One round of levels 3 and 4
  over France takes 60 min on 23 threads (58 min for level 3's 21,423
  searches, 2 min for level 4; 2 h 27 min with six workers on Dec 23),
  and the check after them 7 min. The old order was not built again: it
  would have searched 523 tiles, checked, split and searched 563 once
  more, so one round of searches and one late check more, less the
  10 min of the early checks. `NTG1_SIZES=both` found no tile's bytes
  different after the searches. The whole build: 9 h 44 min, 564 tiles,
  1,633,140,736 bytes, `4b7a63fc91db…afc636f667`, verified, peak
  10.0 GB, 25 GB of cache (22 h 05 min, 552 tiles and 1,629,589,504
  bytes on Dec 23, with six workers and the code before the collector
  and the search changes). Its steps: the cut 24 min, roads 28 min, 24
  tiles split for their links at 55 min, the roads agreed and the tiles'
  inputs until 2 h 20 min, the 40 tiles split until 3 h 00 min, searches
  until 4 h 03 min, the layouts until 5 h 07 min, where FR0B was found
  too large (below): split, searched again until 6 h 19 min, laid out
  again and put together until 7 h 35 min; destination entry 80 min, the
  map 35 min, the image 14 min. The Mac Pro held back jobs for memory in
  the roads and at the start of each layout: 18 GB of its 48 were free
  for the build (a virtual machine of another program holds 13 GB).
  Not covered by the check: a tile that passes it and whose layout then
  needs smaller blocks than 30,000 bytes (`BLOCK_LESS`) and more than 34
  of them. That was one tile each in France, Ireland, Sweden and Bulgaria
  on Dec 21 to 24; counting every tile at 28,000 bytes a block would
  catch them and split three times as many tiles (41 in Germany), so it
  is not done. The next two changes are for these tiles.
- **Block sizes between two before a tile is given up as too large**
  (Dec 26; `xac_tile.BLOCK_STEP`). The sizes that cut a tile into blocks
  are estimates, and where a block comes out over the format's 32 KB the
  tile is laid out again with 2,000 bytes less in each. A tile that has
  not the blocks for that was given up there, split, and its whole
  region searched again. France's FR0B: 898,658 bytes in 5 bands, 33
  blocks at 30,000 bytes, one of them too large, 36 at 28,000, and a
  tile may have 34. That one tile cost France's build 2 h 09 min on Dec
  26 (the layouts of all 563 tiles thrown away, FR0B split, 60 min of
  searches, the layouts again), and a round on Dec 23. Now the sizes
  between the two are tried first, 500 bytes apart: FR0B takes its 34
  blocks at 29,500. Tiles that were laid out before are laid out the
  same, so the image changes only where a build split such a tile.
  Checked on France's cache of Dec 26: with this change FR0B is laid out
  whole (10 spare numbers, 34 blocks) and the layouts of the 563 tiles
  go together without the third round. That build was stopped there,
  before entry and the map (the Mac Pro was needed), so France without
  the third round is an estimate: 9 h 44 min less 2 h 09 min, about
  7 h 35 min. Not built: the image with FR0B whole, and Ireland, Sweden
  and Bulgaria, whose tile may or may not fit a size in between.
- **The tiles that can still be too large are laid out first** (Dec 26;
  `osm_xac.at_risk_of_blocks`, `layouts_that_decide`). The tiles are
  laid out at the same time, and a tile with too much data stopped the
  build only when all were done: FR0B was found 13 min into France's
  layouts, the other 562 tiles took 43 min more, and all were laid out
  again after the split. Only a tile whose bands no longer fit at the
  next block size below can end so (34 of France's 564). Those are laid
  out first; when one has too much data,
  only the tiles before it in the tiles' order are laid out as well,
  because they decide whether the spare block numbers run out before it,
  and the build stops with the same tile and the same message as before.
  When none has, the rest follow and nothing else changes. Measured only
  as the 43 min above; with the change before it, France has no such
  tile left.
  Checked on Dec 26 with these two changes and the early size check
  together: the Luxembourg build from its clips alone, with
  `NTG1_SEARCH=both` and `NTG1_SIZES=both`, writes the image of master
  (`cc2ec6092f97…f21b70a20`, 14 min 13 s on four workers), and the 704
  unit tests pass. On the master of Dec 28 (`7ab68f9`): the same build
  with `NTG1_SEARCH=both` writes master's image there
  (`f991f1395028…edb6b6288`, 13 min 06 s), and so does the build with
  `NTG1_SIZES=both` as well on the final code (Dec 29; its networks 1.59
  to 3.63 % under their counts).
- **The searches of levels 3 and 4 with runs of links joined** (Dec 31;
  `route_search.c`, `native.search_joined`, `higher_levels.transit_marks`).
  Since the old disc's junctions are search ends (PR 51, Dec 29) a region
  is searched from ten to twenty times as many nodes: 158,252 searches
  for level 3 of Belgium, the Netherlands, Luxembourg and Denmark, and
  346,588 for Austria with region 6, where level 3 took about 9.5 of the
  build's 20 hours (Mac Pro, 18 threads, Dec 31). The cost is the ends
  times the size of the region, for each of its 14 to 16 parts.
  86 to 93 % of the nodes of such a network are plain: two links of the
  part meet, no search starts or ends there and no turn is forbidden.
  A state entered at a plain node has one state before it, so its cost
  follows from that one alone. The joined plan keeps the states entered
  at the other nodes, each with its run to the next such node, and the
  search walks a run with the same additions in the same order, with no
  queue between: the costs are the old search's to the last bit, on a
  sixth of the records.
  What the costs do not settle is which state comes before one that two
  states reach at exactly the same cost: there the order of the old
  queue decides. That order follows from the costs too (Jan 1). The queue
  gives out states by cost and, at one cost, in the order they were put
  in; a state is put in while the state before it is taken out, the
  states of one node in their order, and a source's own states first of
  all. So of two states that reach a third at one cost, the old search
  kept the one taken out first, and which that is shows when both routes
  are walked back until their costs differ (`first` and `settle` in
  `route_search.c`). The joined search keeps every such tie of a source
  and settles those on the routes it marks, while it traces them. A
  source is given back to the plan search only when that takes more than
  4,000,000 steps or goes 64 ties deep (`higher_levels.JOINED`, and the
  line "level 3 over the group" of the log, count both). So the marks
  are the old search's, link for link. `NTG1_SEARCH=plan` is the search
  without the runs, `NTG1_SEARCH=both` searches on the arrays as well and
  demands the same marks.
  The first version (Dec 31) gave back every source with a tie on a
  route it marks. On the west disc that was 1,446 of 158,252 searches; in
  the large network of the central disc (region 6, 296,162 searches) it
  was all but 64, so that disc gained nothing (Jan 1: 94,731 of 346,590
  searches after 2 h 23 min, master's pace, and the run was stopped).
  Measured on Jan 1 with the ties settled, beside a running build (6
  threads at priority 10, so only the ratios count), on the four
  networks of the west disc's level 3, joined against the plan:
  Luxembourg 2.0 to 2.7 s against 12.0 s, Denmark 20 to 24 s against
  111 s, the Netherlands 233 to 237 s against 1,175 s (69,771 searches,
  150,986 links), Belgium 221 to 237 s against 1,155 s (63,045 searches,
  163,036 links). The marks are the plan's on all four and no source is
  given back.
  The central disc (regions 4 and 6, 698 tiles after ED722_PL23 was
  split), its second round of levels 3 and 4 searched again on a copy of
  the cache of the build of master `02c4a5a`: level 3 in 1 h 43 min and
  level 4 in 4 min, on 8 threads at the lowest priority beside another
  build with 14 workers, against 8 h 05 min and 17 min in the build of
  master with the computer to itself. None of the 346,590 and 47,910
  searches was given back. 696 of the 698 tiles have master's links,
  link for link (those tiles are the same in both of master's rounds).
  The split tile and its new half ED722_ZZ4I were compared by count
  only, because master's last `group-….pkl` was deleted with its cache
  before the run ended: 3,814 and 2,840 links of level 3, 787 and 126 of
  level 4, and 9,502 and 1,678 links of PL23 other than in round 1, as
  in master's. Totals 2,111,349 and 696,065 links.
  Checked on Dec 31 and Jan 1 with the first version, on master
  `02c4a5a`: the Luxembourg build from its clips alone
  (`osm-regions ISO 3`) writes the same image on master and on this
  change with `NTG1_SEARCH=both` (`b14866944f7d…b352a1eb`, 25 min 36 s
  and 25 min 57 s on two workers beside another build). Levels 3 and 4 of
  the whole west disc (regions 1, 2, 3 and 7, 165 tiles), searched again
  on a copy of the cache of that day's build of master, are that
  build's, link for link (the `group-….pkl` of both caches: 411,622
  links of level 3 and 273,856 of level 4).
  773 unit tests pass (`tests/test_search_joined.py`: roads cut into
  runs, one-way and closed links, dead ends, forbidden turns, and
  lattices where many routes cost the same and no source is given
  back). A script outside the repository searched 300 random lattices
  of that kind, 4 to 11 across, a third with every link of one class
  and a third with forbidden turns, joined and on the arrays: the same
  marks on all, 39,322 searches, none given back. Not measured: a whole build of a large disc with the
  computer to itself, and France.
- **A build says when no module runs compiled** (Dec 31;
  `compiled.told`). The compiled modules of PR 54 take about 15 % off a
  build, and a week after they were merged no clone that builds discs on
  the Mac Pro had them (`ntg1/_compiled` empty): a build that runs as
  Python looked like any other in its log. Now its second line says "the
  modules run as Python: none is compiled here", or how many run
  compiled. To have them: `~/.venvs/ntg1-cython/bin/python -m ntg1
  build-modules` in the clone, between builds (a build that is running
  must not have its modules changed under it).
- **A build starts with the splits of the build before** (Jan 2;
  `osm_country.build_routing`, `splits_file`, `read_splits`,
  `write_splits`). A tile that turns out too large is split and the
  group is built again from its road graphs on, in up to three kinds of
  rounds: more links than a tile can hold (known once the roads are
  read), too much data for a tile's blocks (known after level 2), and a
  level's unit over its block (known only after the searches of levels 3
  and 4, which then run again). The central disc made 163 splits that
  way on Dec 31 and Jan 1: the second round took 35 min, and the late
  split of `ED722_PL23` cost the searches a second time (8 h 22 min on
  master, 1 h 47 min with the joined search) with 48 min of layouts and
  20 min of the stages between. Germany with Switzerland made 171, with
  55 min for its second round.
  A build now writes the splits it made, in their order, into a small
  text file outside the build cache (`~/.cache/ntg1/splits`,
  `NTG1_SPLITS_DIR`; 1.6 KB for the central disc, 0.5 KB for the west
  disc), named by the disc's tile table, the countries and the regions
  kept, and the next build of the same selection starts with them
  (`--splits` given to a build comes first; `--fresh-splits` builds
  without the file). The file is written after every round, so a build
  that is stopped leaves what it found. Nothing else has to stay: the
  build cache can go as before.
  With the same extracts and code the build that starts with the splits
  is the build that found them, from its last round on: the same image.
  Where a tile has become smaller since (newer extracts, a change to
  what is kept of OSM), it stays split, which is the same roads in two
  tiles where one would do; a tile that has grown is split as before.
  A list the build cannot go on with (any `InvalidError` before the
  routing is done) is left aside and the build starts again without it.
  The app's builds keep theirs too (`ntg1app/osm.py`, `splits_dir`: the
  folder `splits` beside the build caches); it has no switch to build
  without the file, so there the file is deleted by hand.
  Checked on Luxembourg (`osm-regions ISO 3`, two builds from empty
  caches with an empty splits folder at first, four workers at the
  lowest priority beside another build): the first
  finds `LU00` too large after 2 min 16 s and builds again with it
  split, the second starts with that split and has one round; both
  write the image of master and of the joined search
  (`b14866944f7d…b352a1eb`), in 19 and 18 min. Not measured yet: a
  rebuild of a large disc with its splits (the saving is read from the
  logs above). 968 unit tests pass with the source ISO
  (`tests/test_osm_country.py`: the file, and a build's rounds with and
  without it).
- **Destination entry and the map begin beside levels 3 and 4** (Jan 2;
  `osm_country._Early`, `early_key`, `_stages`, `beside_wanted`;
  `osm_xac.InputRoads`, `roads_print`, `build_group`'s `before_levels`;
  item 2 of the list below). The two stages waited for the routing
  result, and all they read of it is each tile's roads (ends, attribute
  word, pair words, OSM tags) and area. Both are known once the tiles'
  inputs are made and their sizes checked: before the searches of levels
  3 and 4 and before any layout. On the central disc (Dec 31, master)
  destination entry took 103 min and the map 36, after 8 h 50 min of
  searches and 76 min of layouts in which most of the 24 threads were
  idle or busy with one thing.
  Now `build_group` tells what it knows at that point (`before_levels`:
  each tile's input in the cache, what names its roads, its area), and
  the build starts `map_and_entry` on it in a forked process of its own,
  with half the workers. Their results go into the build cache under a
  key made of the inputs (`early_key`), and the build finds them there
  when the routing is done; if the other process is still at work, the
  build waits for it, and if it failed, the build makes the stages
  itself.
  What keeps the image the same:
  - The roads a layout reports are the roads of its input, except for
    bits 25-24 of the attribute word (the highest level the road is on),
    which the searches decide. Neither stage reads those bits
    (`gdb_country.category` and `segments`: the class, the direction,
    ramp, tunnel, bridge, roundabout; `lit_update.Roads` and
    `osm_streets`: no bit of the word). A test holds both to it.
  - Every layout names its roads without those bits (`roads_print`) and
    so does every input; the stages made from the inputs are used only
    where all the tiles agree (`report["input_roads"]["same"]`).
    Otherwise the build says so and makes them from the tiles as laid
    out, under `stage_key`, as before.
  - A round of splits stops what the round before began (the tiles are
    others), and the key of the new round is another.
  Where it is off: without `fork` (Windows), in a daemon process, below
  `BESIDE_MIN_GB` (24 GB) of memory, since the two stages take up to
  11 GB for a large country on top of the searches and the layouts, and
  with `NTG1_BESIDE=0`; `NTG1_BESIDE=1` turns it on whatever the memory.
  Off, a build is as it was (the stages from the tiles as laid out).
  The other process leads a process group of its own, which `stop` ends
  as a whole, and it ends itself within two seconds once the build is
  gone (a build stopped from the app). The time left that a build shows
  does not know of it: it counts both stages until they are found in
  the cache.
  Checked on Luxembourg (`osm-regions ISO 3`, four workers at the lowest
  priority beside another build): the image is master's
  (`b14866944f7d…b352a1eb`) from an empty cache, with both stages done
  beside the searches and the layouts (begun 5 min 03 s into the build,
  done at 6 min 41 s; the layouts ended at 7 min 39 s), again from that
  cache, and with `NTG1_BESIDE=0`. The build took 8 min 24 s with the
  stages beside and 9 min 46 s with them after (one run each).
  The roads of the inputs against the roads of the layouts, in the
  cache of a disc built by master's order (Italy and Greece, Jan 2, 503
  tiles with ferries and 100 splits): the same in every tile, apart from
  those two bits.
  986 unit tests pass with the source ISO (`tests/test_stages_beside.py`:
  18 of them).
  Not measured: a large disc. The saving there is the time of the two
  stages (139 min on the central disc, 95 on Germany's) where the
  searches and layouts last longer than they do, less what the search
  threads lose to them.

## Next, by gain

Where the time of the big countries went on Dec 21 to 24 (the builds of
every country, three at once with six workers each), and what follows
from it, was looked into on Dec 24 (the report "OSM build speed: where
the time goes and what to change"). In short:
roads from OSM are 27 to 45 % of a build and each tile's graph is made
about 2.2 times (the tiles built again with their border nodes' roads
agreed start from nothing); levels 3 and 4 over a region are searched
again in every round of splits (France: three rounds); destination entry
and the map still wait for the layout (item 2 below).

### 0. What the main process carries into entry and the map (Benelux)

The map no longer grows (Done, "The map's area test"), but the main
process comes to destination entry and the map with about 20.7 GB
(Benelux, Dec 13: 124 tiles, 4.66M built roads, 116,665 left-out
segments, 209,403 land-use items), and entry takes it to 23.7 GB (NL).
Measure what of that the map and the disc's assembly still read (the
routing report's roads and sides, the renumbered members, destination
entry's LIT) and free the rest before them. The child that reads an
extract could also run before the earlier countries' blocks grow the main
process. `tools/map_memory.py` prints the sizes (`deep`, slow on
Benelux: use `--no-sizes` there).

### 1. Layout: cheap fixes, then in parallel (up to about 2 h on Benelux)

Where: `osm_xac.build_group`, the loop `for t in tiles: … lay_out()`,
and `osm_xac.build` for one tile.

**1a. Less repeated work in a tile's layout** (partly done). Profiled
Dec 7 (Luxembourg, 5 tiles): the neighbours' border slots were a third of
it (now patched in place, above). `tile_sides` does not run in the layout
(it runs with the roads, `_graph_job`). What is left per tile: the old
tile's geometry decoded twice (`GeometryDecoder.decode`, levels 1 and 2,
plus `geometry.block`/`topology`), `nearest_link` for house numbers and
POIs, `read_back`, `build_blocks`, the POI rebuild. No single large piece;
1b was the real gain (done, below). Under Python 3.14 cProfile also records other
threads (the progress heartbeat): profile one function's calls with its own
`cProfile.Profile` enabled around it, or set `NTG1_PROGRESS_EVERY=0`.
Measured again on a Luxembourg tile (Dec 17, 110 s under the profiler):
house numbers 14 s (`osm_house_numbers.place`), the old tile decoded
13 s, the scan for neighbours 12 s, `build_blocks` 11 s, the neighbours'
border tails 9 s, `xac_tile.read_back` 9 s and `_read_back_at` 9 s (the
first one's result is not used: 8 % for nothing), `min` over the old
named links for each new name 9 s (quadratic), name folding 9 s.

**1b. Tiles laid out at the same time** (done Dec 17, see "Done").

### 2. Map and destination entry beside levels 3/4 and layout (about 70 min)

Done on Jan 2 (above: "Destination entry and the map begin beside levels 3
and 4"). What was planned:

Where: `osm_country.build` → `map_and_entry` after `build_routing`.

Both need only the roads of each tile (`report[tile]["roads"]`: ends,
attribute word, pair words, OSM tags) and the tiles' sides. The roads are
reported inside `osm_xac.build` (layout) but come from the tile's input
(`new_tile_input`), known after the input step. Report them there, start
destination entry and map in a forked process (or the main process while
the layout runs in workers), and join before `subset.builder`. Check that
nothing in the words changes between input and layout (the level-2/3/4
selection should not touch the attribute word). Memory: one more process
holding the extract.

### 3. Cutting the extracts in parallel (about 35 of 41 min; decoding done)

Where: `osm_country.clips` → `osm_xac.write_clips` →
`osm_pbf.split`.

Each extract is read once (`road_extract`, cached as `.roads.pkl`) and
then cut for all its tiles in one child process. Load it once, fork
workers that each cut a share of the tiles (the loaded extract is shared
copy-on-write), write the parts as now. Several extracts (Belgium,
Netherlands) can also be cut at the same time when memory allows. A
further step for every first build: decode the PBF file's blocks in
parallel (`osm_pbf.blocks` / `_parse_block`; each block is compressed on
its own), which today takes 6–11 min per large extract on one core.

- **Destination entry and the map in the build cache** (Dec 12): every
  restart of the Balkans build repeated both (27 and 27 min), also after a
  crash in the assembly. `osm_country.map_and_entry` keeps each stage's
  result in the build cache under `stage_key`: a hash of the routing result
  (the members and every tile's built roads), the countries' extracts
  (size, time), the kept regions, the source ISO and the code of the
  modules they run (`STAGE_MODULES`), so a change anywhere computes them
  again. Progress shows them as cached ("destination entry from the
  cache"). Checked on Luxembourg (two splits, Dec 12): the second build
  took both from the cache in 6 s (1m27s and 57 s the first time), and the
  two images are the same (`de5da7c0…`; not `f98ead49…` any more, because
  of the romanized names and V19's punctuation of the same day).
- **The layout cache after a cold build** (Dec 12): the second Luxembourg
  build laid out every tile again (3m26s). A build that computes levels 3
  and 4 recorded their border marks twice (once in the level search, once
  more after it), one that takes them from the cache once, and the marks
  are part of the size and layout keys: so the keys a cold build wrote were
  never found again. The keys now count each mark once; the keys of warm
  builds are unchanged, so the caches of earlier builds stay valid.
  Checked on Luxembourg from an empty cache: the second build wrote no
  pickle and took 8m54s against 21m13s (the same image); of its 9 minutes,
  8 are assembling and writing the image, 35 s level 2 of the split tiles
  (cached since, below).
- **Level 2 of the split tiles in the build cache** (Dec 12): each parent's
  pieces are searched at level 2 as the tile they were
  (`osm_xac._split_level2`), and that search ran again on every restart
  (Luxembourg 38 s for two splits, about 23 s a split; Benelux has 25–36).
  It is kept per parent as `<parent>-<key>-level2.pkl`, the key made of
  the pieces' input names (`_input_name`) and the joins between them, so
  a changed piece searches its parent again; progress counts it as cached
  and the log says "level 2 of split tiles from the cache". Checked on
  Luxembourg (two splits, clips and graphs only in a fresh cache): both
  builds `de5da7c0…`, 19m58s and 9m09s; the second wrote no pickle and
  took every stage up to the map from the cache, so all of its time is
  assembling, writing and reading back the image.

### 4. Profile "roads from OSM" (1 h even with 11 workers)

Where: `osm_xac._graph_job` → `osm_tile.tile_graph_from_osm`. Not
profiled per tile yet. It may hide another slow search like the road
matching did. Profile one dense tile (`NL0X`) with cProfile first. Partly
done Dec 12: the side test (`Sides.inside`) was one such search (see
Done). Poland's largest tile (Dec 18, `PL24`), after the tile's area,
the side test and the simplifier were dealt with (see Done): 67 s, 8 s
to load the part, 8 s for the tile's kept points and border nodes,
about 50 s in `tile_graph_from_osm`. By samples of the stack that is
`chains_of` (a third: every road of the part and every left-out way is
made a chain and simplified, up to five times over the two passes of
`_graph_once`, for a tile that keeps a tenth of them), `_border_splits`,
the ways' filter over the part's million ways four times, and the
uses' count. No single search is left; the next gain is chains made
once and kept between the passes, and only for the ways near the tile.

### 5. Less memory and disk (for 8 GB laptops and large regions)

Needed before Germany or France can be built (measurements above). Goal:
a big country on a 16 GB computer with about 25 GB of free disk, the same
image byte for byte. Steps 1 to 6 are done (see Done) and measured
("Germany and Poland, Dec 18–19"): Germany builds as a 16 GB computer
with 12.3 GB at most and a work folder of 24.1 GB. What is left of the
peak is destination entry's decoded records (7.2 GB for Germany, in one
process): less needs another form of the records. France (5.13 GB, 502
tiles) is not built yet. As planned:

1. **Cut the extract without holding it** (memory; the blocker). Stream
   the PBF: the ways pass keeps the selected ways (or spools them to disk
   in file order) and the ids of their nodes in a compact sorted array;
   the nodes pass keeps only those nodes' coordinates as integer arrays;
   then each way's tiles are found from its nodes (as `osm_pbf.split`,
   with the `joined` ring) and the parts written tile by tile, each
   dictionary in file order as now. Or cut in a few geographic strips,
   one read each, if the arrays are still too large for 8–16 GB.
2. **Address buildings as one point** (memory and disk, about 3× fewer
   nodes in a dense part). Replace each address-only way by its centroid
   when it is read, keeping its tiles exactly as `split` assigns them
   (any node inside, or in the `joined` ring). Check every reader of
   `osm.nodes` / `osm.ways` (`osm_tile`, `gdb_country`, `osm_match`,
   `model_osm`) before choosing the representation; `sum([x]) / 1 == x`,
   so a one-node way gives the same centroid.
3. **Destination entry from the parts**, not the whole extract again
   (`_country_entry_input`): the address and place points and the
   left-out segments of each tile's part, each OSM object once, in id
   order (Geofabrik files are sorted by id, so id order is file order).
4. **The parts compressed** (zlib level 1, 2.2×) or in the compact form
   of 2.; no `.roads.pkl` kept beside an extract once its parts are cut.
5. **Stale cache keys removed**: after a successful build, the cache
   files it did not read or write go (Benelux 32 → 18.6 GB).
6. **The app checks** free disk and memory against the country's extract
   size before it starts, and says what is needed.
7. **A tile's part smaller in memory** (measured Dec 18, not done). What
   a tile's graph and input jobs hold is mostly the part itself: Poland's
   largest (`PL24`, 72 MB on disk) is 1.2 GB as Python objects, 0.57 GB
   of it the nodes' dictionary (2.9 million entries of an id, a tuple
   and two floats) and most of the rest the ways' tags and node lists.
   The same nodes as three arrays take 70 MB, but a lookup by bisection
   in Python costs seven times a dictionary's (25 s more for that
   tile's graph), so a packed form needs its lookups in C or the ways'
   node lists as positions. Half of the part's highway ways (footways,
   paths, steps, cycleways: 280,000 ways and a third of the nodes) are
   used only where the old links are matched (`osm_match.build_index`),
   where they take links away from the roads; leaving them out of the
   cut would change the templates learned, so it is not a memory-only
   change.

### Suggested order

1a and 3 first (small, safe, about 1.5 h less on Benelux), then 2 (1b is
done); Benelux would then take about 2 h. Profile 4 along the way. 5 when the
app has to run on small computers.

## Checking a change

**Byte for byte.** Rebuild `luxembourg-osm` with the same two splits
and compare its SHA-256 with v5:

```sh
C=~/.cache/ntg1/build/LU-check; mkdir -p $C
cp -R ~/.cache/ntg1/build/LU/clips $C/ && cp ~/.cache/ntg1/build/LU/*-graph.pkl $C/
python3 -m ntg1 osm-countries ISO LU ~/.cache/ntg1/out/lux-check.iso \
    --splits LU00:ZZ00,LU02:ZZ01 --cache $C
```

Copy only what the change does not touch into the fresh cache (above: the
clips and road graphs), so the changed steps really run. For a change to
the graphs, or to be sure, copy the clips alone: a cached file hides
what its step would make now (Dec 18: a graph that depended on the
run's hash seed showed only in a build from nothing). Run it under two
values of `PYTHONHASHSEED` when a change touches an order of choosing,
and compare the two caches file by file. The expected
SHA-256 was `40eb8f0d…2145e` (v5); since `c0459ac` (levels 3 and 4 chosen
per region) it was `f41e3642c422…88c00c59`; since `f7fd877` (unreadable
house-number records dropped) `b8842cdf697c…a13478`; since `b724c02`
(links matched to roads only) it was `01fe020ac7bd…c7009d`. Master of
Dec 24 (`d859f18`; changes merged since did not note theirs here) wrote
`a61e0f14aac7…20f8c6d4`, and since `23c3128` (house numbers by the side
of a link, street records by place) it is `cc2ec6092f97…f21b70a20`.
When the value in this paragraph is in doubt,
build master beside the change, with its library built
(`python3 -m ntg1 build-native`; an export without one searches in
Python, the same image in more than twice the time).
Remove the check image and cache afterwards (disk).

**Same result, two implementations.** For a function rewritten for speed,
keep the old version as a reference in the tests and compare on random
input built to have ties (see `MatchTests` in
`tests/test_attribute_encode.py` and
`test_compiled_search_is_the_python_search` in
`tests/test_higher_levels.py`). A build can check itself on a whole
country: `NTG1_LAYOUTS=both` lays the tiles out at the same time and one
after another and compares every member, `NTG1_CLASSES=both` searches the
class networks compiled and in Python, `NTG1_SEARCH=both` searches every
part of a group with its runs joined (on its plan where a source is
given back, which is rare) and on the arrays.

**Profiling.** cProfile around `osm_xac.build_group` for one or two
tiles, `workers=1`, `cache=None`, with the tiles' clips from a build
cache:

```python
import cProfile, os
from tests import support
from ntg1 import osm_xac, osm_country as oc
from ntg1.subset import spare_blocks, tile_table
d = support.disc()
clips = {t: os.path.expanduser("~/.cache/ntg1/build/LU/clips/luxembourg/%s.osm.pkl" % t)
         for t in ("ED722_LU01", "ED722_LU02")}
cProfile.run("osm_xac.build_group(d, list(clips), None, include=oc.roads, simplify_m=oc.SIMPLIFY_M,"
             " report={}, spare=spare_blocks(tile_table(d)), progress=print, workers=1,"
             " clips=clips, cache=None)", "lux.prof")
```

Run builds and profiles on the build computer (the Mac Pro), not on the
M1 Pro during the working day.
