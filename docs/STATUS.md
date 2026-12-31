# Project assessment — December 1, 2026 (updated December 22)

"Where we are" is the current state; the rest is the hand-over review of
Dec 1, with its tables kept up to date. This is the hand-over review written when the project moved from the
ChatGPT/Codex agent to Claude. It replaces the old status files
(`CURRENT-STATE.md`, `IMPLEMENTATION-PLAN.md`, `ACTIVE-IMPLEMENTATION-GOAL.md`,
`LATEST-IMPLEMENTATION-STATE.md`, dated goal files and approach reviews). Those
are in git history (the Dec 1 snapshot commit and earlier). The plan forward is in
[ROADMAP.md](ROADMAP.md); the format summary is in [FORMAT.md](FORMAT.md).

## Where we are (updated Dec 13; big countries Dec 21; Dec 22)

- **Dec 21–22: public repository, test releases, every country.**
  - The repository is public since Dec 21, under GPL-3.0
    ([LEGAL.md](LEGAL.md)); changes to `master` go through pull requests.
  - The app was redesigned on Dec 21 ([APP.md](APP.md) §12.6): it builds
    only discs with countries from OpenStreetMap, keeps the whole of
    Europe by default and leaves out regions only to make room, counts the
    extra room the OSM roads take, and runs in its own window. Test
    releases **0.2.0** (Dec 21) and **0.2.1** (Dec 22, a Lithuania fix)
    are published as pre-releases for six targets, with a tester guide
    ([TESTERS.md](TESTERS.md)) and issue forms for car tests and build
    problems.
  - **A build test of all 38 countries** (Dec 21–24, on the Mac Pro;
    [COUNTRIES.md](COUNTRIES.md), "Results (Dec 21–24)"): all 38 build,
    25 of them into the disc of all of Europe. The other 13 (Austria,
    France, Germany, Greece, Ireland, Italy, the Netherlands, Norway,
    Poland, Romania, Serbia and Montenegro, Sweden, the United Kingdom)
    run out of block numbers there, which the build now reports early
    (`NoBlockNumbers`), and build on a disc of their own region. Fixed on
    the way: tiles where neither the disc nor OSM has a road (Croatia),
    street names with no comparison key, tiles without level 2 (Greece's
    Mount Athos), Greek street names written in Latin letters as V19
    spells them, Spain's Canary Islands, which have an extract of their
    own (#11), and a turn restriction that the format cannot hold (#20).
  - **Road numbers on the map** (#14, #15, [GDB-LIT.md](GDB-LIT.md) "Road
    numbers"): in nine countries (Czechia, Slovakia, Hungary, Bulgaria,
    Lithuania, Estonia, Denmark, Norway, Sweden) V19 shows most road
    numbers without letters; these are written so now, with each
    country's own shields, and Czechia's E numbers come from OSM's
    `int_ref`. Czech discs from OSM had lost most of their road numbers
    (v8: 3,093 numbered lines on layer 0, V19: 27,341).
  - **Destination entry:** Lithuanian street names (street types and
    numbers) and records as V19 writes them (#12, #13; these, #14, #16
    and #17 are by an outside contributor, from issue #10;
    [LIT.md](LIT.md), [XAC-WRITER.md](XAC-WRITER.md)); the street lists of
    Denmark, Norway, Sweden and Finland in their own letter order (#17).
  - **POIs** (#16, [XAC-WRITER.md](XAC-WRITER.md)): the original's POIs
    in a rebuilt tile are written as the software reads them (signed
    one-byte numbers, five-bit name prefixes); before, some POIs pointed
    at another road or town or had a garbled name (found on a Lithuanian
    disc, every OSM country was affected). A POI with no road keeps none.
  - Open from issue #10, for every country: ferry routes are not taken
    from OSM, and a second carriageway that meets an old single road at a
    tile border ends there (found in the code, not on a disc). None of
    the Dec 21–22 changes has been tried in a car.

- **Big countries from OSM** (Dec 14–19, [PERFORMANCE.md](PERFORMANCE.md)
  "Germany and Poland"): Germany (4.90 GB extract, 307 tiles, 497 after
  the splits, image 1.45 GB) and Poland (2.44 GB, 108 tiles, 149) are
  built from OSM, the first countries of that size. On the Mac Pro from
  nothing: Germany 8 h 41 min, Poland 3 h 31 min. Both fit a **16 GB
  computer** (checked with `NTG1_PRETEND_MEMORY_GB=16` and seven workers:
  Germany at most 12.3 GB with all processes, in destination entry;
  Poland never short of memory). The work folder is about 5–6 times the
  extracts (Germany 24.1 GB, Poland 7.7 GB; it was 16 times). The jobs
  that run at once follow the free memory, the worker count the cores. The
  app asks for working space of 6 times the extracts and memory of
  max(8 GB, 6 GB + 2 × the extracts), and lists DE and PL as built
  before. Not tried on the unit. OSM builds also run on **Windows** since
  Dec 14 (one job after another, same image; not tried on a real PC).
- **Car tests since Dec 14** ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)):
  `czechia-osm` v7b loads after the archive-ID fix and guides short and
  long routes (drives Dec 14 and Dec 20); open are resets of the nav box
  after a Praha route and one reset of the whole head unit while the map
  was moved, resets on the first routes after a change from v6 (both
  discs had the same database stamp; fixed, v7e), a car marker 5–10 m
  south, and a wrong-way turn into a
  one-way street that OSM has without its `oneway` tag (the data, not the
  build). The next discs (v7c, v7e, v8) wait for the car.

- **Second car test (Dec 13): `czechia-osm` v6**, parked, no drive
  ([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm` v6 in the
  car"). Long routes are now calculated and drawn (home → Praha 10–12 km,
  home → Brno), and the new street has built-up fill: the dead-slot and
  built-up fixes work on the unit. New faults, not analysed yet: the
  unit **crashed about six times** on the first route calculations before
  it settled (analysed Dec 13, cause likely but not proven: a route inside
  Czechia asks for regions 4 and 14, which a region-6 disc lacks, and the
  unit then takes a fallback no other disc had made it take; a subset's
  `L4 LOAD TABLE` now names only its own regions,
  [SUBSETS.md](SUBSETS.md)); the Brno route avoids the D1 between Praha and Želiv (D4,
  D3 and minor roads instead; cause found and fixed Dec 13–14: the
  class-0 links could not be driven as one network, 60 pieces against the
  original's one, [LONG-ROUTES.md](LONG-ROUTES.md); on v7b in the car, Dec 14, every v6 fault checked was gone; v8 also
  lets a motorway opened since 2017 cross a tile edge at levels 2 to 4, not burned yet); a short route loops near its end; the
  route line has gaps at some zoom steps (D8 at 500 m); the built-up
  outline is off (cause found and fixed Dec 13: the fill now takes OSM's
  own outline, [AREAS.md](AREAS.md)); the roundabout's route line still looks wrong (guidance
  there not tried).
  The loop, the gaps and the roundabout are **faults of the route line's
  drawing**, analysed and fixed on master Dec 13
  ([GDB-LIT.md](GDB-LIT.md), "The route line and the reference tables"):
  the map file's route reference tables are found by a numbering the unit
  counts from the disc's tile table, so the original's tables answered for
  the wrong links on every disc with other block numbers (the gaps); at
  the 50 m scale the unit matches a link to the first map line with both
  of its end points, which fails for a closed line (the roundabout) and
  for a side street that leaves a road and comes back (the loop). The
  tables are now written for each disc, with the entries the original has
  for such links, and no road line passes a point twice. Needs v7 in the
  car.

- **Whole countries are built from OpenStreetMap**, in all three
  databases: routing (XAC), map display (GDB) and destination entry
  (LIT). Luxembourg (three tiles, two of them split) and Czechia (66 tiles)
  are built this way, and their test discs read back in full. Tiles built
  together decide their shared edges once for both, so roads cross between
  them (Dec 5). Since Dec 6 one **general step** builds any of the disc's
  38 countries by its code (`ntg1/osm_country.py`, `python3 -m ntg1
  osm-countries`, [COUNTRIES.md](COUNTRIES.md)): its Geofabrik extracts,
  its tiles, the splits it needs (decided by the build), its
  destination-entry blocks; several countries are built as one group, and
  with chosen regions kept in the same build.
- **The first multi-country region from OSM** (Dec 10, [COUNTRIES.md](COUNTRIES.md),
  "Results (Dec 8–10)"): Benelux, regions 1–3 with Belgium, the
  Netherlands and Luxembourg all from OSM (`osm-regions … 1,2,3`): 87
  tiles, 36 of them split once (123 tiles), 1.29 GB, read back with all
  manifest MD5s. It took about eight restarts, each on a fault only a dense
  multi-country build shows (oversized tiles found one at a time, a half
  without level 3/4, unspellable names, the place indexes of Belgium and
  the Netherlands, their street lists already out of order on the disc,
  two countries' updates to shared LIT blocks, a full overview map tile,
  unreadable house-number records); all fixed on master (Dec 7–10). The
  last run took 3 h 26 min with most stages from the cache.
- **The Balkan countries of region 6 from OSM** (Dec 12,
  [LIT.md](LIT.md) "A country moves to new blocks"): Albania, Bosnia,
  Serbia and Montenegro and North Macedonia (`osm-countries AB BA CS MK
  --regions 6`), 99 routing tiles after the splits, image
  `outputs/test-balkans-osm.iso` (1.61 GB, read back with all manifest
  MD5s). Their destination-entry blocks were far too small (one to four
  each): each country moved to **new blocks at the end of the LIT**
  (44,401 → 44,426 blocks), so 27,841 streets and their house numbers are
  in. OSM's Cyrillic names are romanized as V19 spells them
  (`ntg1/latin.py`: Serbian DJ/DZ, Macedonian ZH/CH/KJ); before that most
  of Serbia's and all of North Macedonia's streets had no name. Eight runs:
  a slow side test (11× faster now), a half without level 2, tiles without
  street names, a map tile over 64 KB, one-byte POI references into
  Albania (fixed on the way). Not tried on the unit. That image's map
  leaves many OSM roads out where its tiles are full (layer 0: 358,306
  road pieces, 102,708 of them named; central Belgrade is almost empty):
  a map tile holds 32 KB, and where V19 had few roads its tiles are large.
  **Since Dec 12 a full map tile is divided into smaller tiles**, as
  V19's own are in dense cities ([GDB-LIT.md](GDB-LIT.md) "Dividing a
  tile"): image `outputs/test-balkans-osm-v2.iso` (Dec 13, 1.62 GB, read
  back with all manifest MD5s) leaves nothing out on any layer. Layer 0
  holds 554,230 new road pieces (180,675 before) in 800 tiles made of
  216; the road lines of the area on the closest layer grew from
  167,459 km to 272,009 km, and the Belgrade tile from no road line at
  all to 11,512. Not tried on the unit either
  ([HARDWARE-TESTS.md](HARDWARE-TESTS.md) "`test-balkans-osm` v2").
- **Build machine:** long builds run on a Mac Pro (Intel, 24 threads,
  48 GB) since Dec 7, with the C route search compiled and progress in
  percent (`python3 -m ntg1 progress`); the M1 Pro is for daily work. The
  build runs from a clone on the Mac Pro's local disk; the source ISO,
  extracts and caches are under `~/.cache/ntg1/` there; the images of
  Dec 10 are in `outputs/`. Czechia from nothing: 2 h 16 min
  (about 3 h on the M1 Pro). Left from that work: split lines are not
  cached (about 28 min on each Benelux restart), destination entry reached
  33 GB and swapped, and the time estimate counts cached stages as if they
  ran (it showed 19–28 h) ([PERFORMANCE.md](PERFORMANCE.md)).
- **Region subsets of the original data work** (`ntg1/subset.py`, Dec 2):
  any of the 16 regions, with block numbers compacted, the detailed map
  of left-out areas blanked and their countries cut from destination
  entry.
- **Hardware (Dec 4, Dec 7):** a burned unmodified V19 loads, and so do
  `added-tile` (boot, map) and `rename-all` (the new name in destination
  entry and on the map). **`czechia-osm` v5** (Dec 7), the first disc with
  generated roads tested in the car, loads, draws the new OSM streets and
  guides a short local route. Its six faults were analysed and fixed on
  master the same evening, with Tomas's approval:
  - a new roundabout routed against its direction (ring pieces lost the
    roundabout flag; higher-level runs lost their one-way sense):
    `072fe6a`, `3189b87`, [ROUNDABOUTS.md](ROUNDABOUTS.md);
  - long routes refused or drawn without a route line (2,241 dead border
    slots, naming nodes with no link at that level; V19 has none):
    `278fe08`, [LONG-ROUTES.md](LONG-ROUTES.md);
  - a destination on a new street ending on a 2017 road (stale name
    trailers, the blocks the firmware searches for a street): `7147d3a`,
    [SNAPPING.md](SNAPPING.md);
  - no built-up area behind new streets (map areas were the original's):
    OSM residential land use added as fill on layers 0–1, `3de0219`,
    `3c252dc`, [AREAS.md](AREAS.md);
  - the car's position on a 2017 road next to the new street: no cause
    found at the desk (the matcher sees new links like old ones); to be
    looked at again on v6.
  A desk check of v6 (Dec 11) found every fix on the image (no dead slot,
  no stale trailer, the home roundabout flagged and one-way, the built-up
  fill around the new houses). On the unit (Dec 13, parked): long routes
  and the built-up fill work; the roundabout, the position and address
  guidance still need a drive; new faults above. The integrity checks
  and the subset discs are not tested either.
- **The end-user app** ([APP.md](APP.md), [APP-PLAN.md](APP-PLAN.md);
  since Dec 21 it builds only OSM discs, above):
  version 1 is implemented (Dec 6, `ntg1app/`, `python3 -m ntg1app`): open
  and verify the disc image, choose regions on a map drawn from the disc,
  build and check a smaller image. Its builds equal the CLI's byte for
  byte. The packaged builds (PyInstaller, a manual CI workflow for six
  targets) are green since Dec 7. It also offers, as an experiment, the
  same whole regions with every country rebuilt from OSM, downloading the
  extracts it needs (APP.md §12), with the build's progress (Dec 7); tried
  in the app for region 3 (Luxembourg) only.
- **Left for an app that builds chosen regions from OSM** (ROADMAP M6,
  M6b). Decided Dec 6: the first version with OSM data offers **whole
  regions** (the 16 of the original disc), **every country in them
  rebuilt from OSM**, the other regions left out (`python3 -m ntg1
  osm-regions`); countries inside a region come after it. (Changed Dec 21:
  the app keeps the whole disc and rebuilds the countries the user ticks,
  with the rest of Europe original; regions are left out only to make
  room, [APP.md](APP.md) §12.6.)
  - ~~a general country step~~, ~~a build that keeps chosen regions and
    rebuilds countries from OSM together~~ (Dec 6) and ~~a first
    multi-country region~~ (Benelux, Dec 10), ~~a big country~~ (Germany,
    region 14, and Poland, Dec 18–19), ~~every country on its own~~
    (Dec 21–22, above). Not tried yet: all of region 6 at
    once (15 countries; its four Balkan countries built Dec 12);
  - dense countries: a routing tile holds at most 34 blocks; a tile is
    split as often as it needs since Dec 11 (a half that does not fit is
    split again, [TILES.md](TILES.md) "More pieces"; Benelux needed no
    second split); a
    ~~a destination-entry country that outgrows its blocks needs new
    block numbers~~ (it moves to new blocks at the end of the LIT, Dec 12,
    [LIT.md](LIT.md); the Balkan countries of region 6, not tried on the
    unit); ~~a full map tile drops its least roads~~ (many in the
    Balkans, where V19 had few roads): a full map tile is divided into
    smaller tiles (Dec 12, not tried on the unit);
  - new crossings at routing levels 2–4 between rebuilt tiles;
  - build time and memory (since Dec 19 Germany and Poland fit a 16 GB
    computer, above; before that:) a Czech build peaks at 10.7 GB, the Benelux
    destination entry at 33 GB (23.7 GB on Dec 13; the map, which grew to 31 GB and swapped, stays near 21 GB since Dec 13, [PERFORMANCE.md](PERFORMANCE.md)); restarts repeat uncached work (above; destination entry, the map and level 2 of split tiles are cached since Dec 12, so a restart now recomputes only what changed);
  - ~~ODbL attribution~~: every image from OSM carries the notice
    `OSM_LICENSE.TXT` in its root, and the app shows it (Dec 11,
    [ODBL.md](ODBL.md)); the test disc `licence-file` checks on the unit
    that a root file of ours is accepted.
  POIs, places, postcodes, labels and map areas other than the built-up
  fill stay the original's for now; that limits the content, not the app.

## Short version (hand-over, Dec 1)

- **Reading the disc works well.** The Python reader opens and verifies the V19
  ISO and decodes road geometry, street and place names, POIs and house numbers
  for all 5,810 map tiles, with a geographic projection checked against OSM.
  (A Swift app with the same features was removed on Dec 1.)
- **Writing is at prototype stage.** There is one edited ISO: a single Vatican
  street renamed. Member CRC and manifest MD5 were regenerated, and the edit fit
  into padding that was already there. Separate generator modules exist for
  vector blocks, attributes, street, locality and house-number sections, but they
  have only been run on two real tiles and on small hand-written graphs. At
  hand-over nothing could rebuild a disc whose members change size or position.
  Since Dec 1, `ntg1.build` can (ROADMAP M2); since Dec 3–4 whole countries
  are generated (above).
- **No disc had ever been tested in a car or head unit** at hand-over. Since
  Dec 4 (new burner): a burned unmodified V19 loads, `added-tile` boots and
  shows the map, and `rename-all` shows the new name in destination entry
  (LIT) and on the map (GDB). Still unknown: what the unit checks (CRC,
  MD5), and how it behaves on generated roads and routing
  ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)).
- **About half of the disc had never been looked at.** `ED722_15_v32a.gdb`
  (1.41 GB, 30 %) and `ED722a.LIT` (797 MB, 17 %) were untouched. Firmware
  analysis (Dec 1) shows the GDB is the map-display database and the LIT the
  destination-entry index. An updated map needs both rebuilt, not only the XAC
  routing/name tiles the previous agent worked on ([GDB-LIT.md](GDB-LIT.md)).
  The GDB is now decoded for reading (`ntg1/gdb.py`, viewer overlay); its
  roads lie exactly on the XAC links. The LIT is decoded for reading too
  ([LIT.md](LIT.md)): it describes its own records with a schema, and holds
  towns, streets, house numbers and POIs with positions but no XAC link ids.
- **The process got stuck in a loop.** From mid-October the agent mostly
  reproduced the firmware's internal behaviour one instruction at a time, ending
  with a simulation of the route-search ("native scout"). It produced about 1M
  hash "evidence bindings", 2,745 files in `work/` and 328 docs. Each step added
  rigour but didn't bring a usable map any closer. It stopped on Nov 18, partway
  through modelling one firmware function (`3698072`).

## Inputs

| File | Size | Notes |
|---|---:|---|
| `mbndvdca-entg1v19_valid.iso` | 4,670,652,416 | **Primary.** ED722 = NAVTEQ Q2/2017 Europe, 9 manifest payloads, 5,955 members, 5,810 XAC tiles. All vendor MD5s pass. Fits a single-layer DVD±R (4,700,372,992 B). |
| `Comand.NTG1.V16.iso` | 4,697,147,392 | ED423 (older Europe). Navigation software, GPS and voice archives are byte-identical to V19. Useful as a second dataset for checking decoder and generator rules. |
| `outputs/restricted-rename-2026-10-27/mbndvdca-entg1v19_vatican_rename.iso` | 4,670,652,416 | The only edited image. `CENTRO DEL BOSCO, VIALE` → `… VIALE EXTENSION` (member 11,540 → 12,136 B). 6,860 bytes differ. Never tested on hardware. |
| `outputs/software-unpack-v117/*.decoded.bin` | 1–4.6 MB | Decompressed SuperH (big-endian) navigation firmware, mapped at `0x0c002000`. Used with REA → Rizin (`-a sh -b 32`, `cfg.bigendian=true`). |

## What is established

Validated by the previous agent, and spot-checked again in this review where marked ✔.

**Container and integrity**
- ISO9660 + Joliet, flat root, 10 files including the vendor `.md5` manifest.
  The V19 image has one extra all-zero 2,048-byte sector after the declared
  volume. It's a dump artefact and can be omitted.
- FLDB archives: header, 36-byte member records (offset, length, name, CRC
  word) and sector-aligned payloads. ✔ 5,955 members parse.
- **Member CRC**: the firmware's own `memblk_calc_crc` algorithm is identified
  and implemented in `ntg1/fldb_crc.py`, stored as the little-endian
  word at record +32. The unit verifies it when reading a member, at least in
  some modes.
- Section framing inside members (16-byte label, big-endian length, payload).
  87,659 sections; every section-framed member accounts for its full length.

**Map content (reader side)**
- Vector geometry: nodes, links, cross-block topology, extended coordinates,
  boundary/peer nodes. 98.9M nodes and 107.8M links decode over the whole disc.
  ✔ Vatican 163 points / 178 edges; Monaco 2,105 / 2,332.
- Projection (confirmed in the nav box's GPS conversion, see FORMAT.md):
  `lon = x / 72000`, `lat = y * 0.000009`.
- Link attributes (dictionary and payload structure), local link references,
  endpoint groups and block lists. These are structural only: road-class and
  access meanings are only partly known.
- Street names (`ZE-NAMEN`, token compression), locality names (`ZF-NAMEN`,
  `ZF-TOKEN`), search anchors. ✔ names decode in both ISOs.
- POIs (local and global, categories), house numbers (`HAUSNUMMERN`, linked to
  road links), tile directory and neighbours (`NACHBARN`).
- V16/ED423 decodes with the same readers (sampled tiles).

**Writer side**
- Byte-exact rebuild of unchanged Vatican and Monaco members from decoded
  structures (`legacy/repacker/member_repacker.py`).
- Standalone generators in `ntg1/*_writer.py` and related modules. They
  have been checked by reading the output back with both readers and by running
  the original firmware's reader functions on it:
  - detailed `VEKTORBLOCK` and `ATTRIBUTE` from an authored graph
  - coarse vectors and layer-1 paths
  - street sections, dictionaries and search keys
  - locality sections
  - house numbers
  - ETA weights
- The fixed Vatican rename image (`legacy/repacker/fixed_rename_image.py`). It writes
  four patches, then regenerates the CRC and carrier MD5. The image was read
  back in both viewers and through the original firmware's read path,
  emulated.

**Firmware**
- All four software packages are decompressed (NRV2D-style; two independent
  implementations agree). Many map-data consumers are identified by address:
  member loading and CRC, name lookup, MMI/FBB search trees, vector readers,
  ETA arithmetic, route-search internals. The REA docs in `docs/archive/` hold
  the addresses.

## What is not established

| Area | State | Why it matters |
|---|---|---|
| Hardware acceptance | **First results Dec 4:** with a new reliable burner, a burned unmodified V19 loads and works (M1b passed), `added-tile` (2,906 tiles) boots and shows the map normally, and `rename-all` shows the edited name in destination entry (LIT) and on the map (GDB), so edited LIT and GDB archives are accepted. **Dec 7:** `czechia-osm` v5 loads, shows the new OSM roads and guides a short local route; faults with a new roundabout, long routes, position and destinations on new streets and the built-up area, fixed on master the same evening ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)). **Dec 13:** v6 (parked) calculates and draws long routes on the generated levels 2–4, after about six crashes on the first routes. **Dec 14 and Dec 20:** v7b (new archive IDs) is read and guides short and long routes on drives; open are resets of the nav box after a Praha route, one reset of the whole head unit while the map was moved, and a marker 5–10 m south. The Benelux and Balkan discs, v7c, v7e, v8 and every disc built since Dec 14 wait for the car. Untested: integrity checks, guidance on a renamed street | Every other result rests on assumptions about what the unit accepts; brick risk must be ruled out first (ROADMAP M1a) |
| Brick risk (M1a desk) | Desk traces closed Dec 1, the flash trace corrected Dec 31 from the simulator ([BRICK-RISK.md](BRICK-RISK.md)): the application starts from flash and rewrites its flash copy by itself at start when the software version on the disc differs from its own or its copy is damaged, with no head-unit command; disc identity comes from the unchanged software archive; asserts only log; the nav box persists settings/EEPROM/DTCs, no map geometry; book type only feeds read-error DTCs | Our discs keep the software archive identical, so a unit on version 3067 finds nothing to write. A disc with another software version would start a flash write without asking, which is why the archive is never touched |
| Display data `.gdb` (1.41 GB) | **Decoded for reading** (Dec 1): layers, clusters, tiles, polygons/polylines/points, names, georeference; checked on 4,856 tiles and V16, shown in the viewer. Attribute meanings only observed. **Writer** (Dec 1): tiles and the whole file re-encode (file byte-identical), labels can be renamed; road polylines of the most detailed layer are generated from the road model (Monaco test discs). **A country's roads on layers 0–4** (Dec 3, `ntg1/gdb_country.py`): the roads of rebuilt routing tiles with categories, road-number shields and per-layer simplification; Luxembourg, 157 tiles (test disc `luxembourg-osm`); Czechia, 2,998 tiles (Dec 4, `czechia-osm`). Tiles never pass the original's largest (32,117 bytes, 1,418 elements); a full tile is divided into smaller tiles as the original's are (Dec 12; the cluster header is decoded in full), and only where that is not possible the least roads give way. Built-up areas from OSM residential land use added to the original's on layers 0–1 (Dec 7, [AREAS.md](AREAS.md)). Open: other areas, labels and points from OSM, the route reference tables that go stale in rebuilt tiles ([GDB-LIT.md](GDB-LIT.md)) | Needed to show updated roads on the map |
| `.LIT` (797 MB) | Role from firmware: destination-entry location index (spelling, HNR ranges, voice lists). **Decoded for reading** (Dec 1, [LIT.md](LIT.md)): the file carries its own record schema (`TTD`), which `ntg1/lit_records.py` interprets like the firmware does; countries, towns, postcodes, streets with crossings and house numbers, and POIs all decode. Some field meanings are open. **Writer** (Dec 1): every block re-encodes byte-identically, names can be renamed. **Generation** (Dec 2): street lists of single-block countries from the road model, with all references renumbered (Monaco test disc). **A country in many blocks** (Dec 3, `ntg1/lit_update.py`): its layout and list rules, and an update in place that adds the streets, house numbers and crossings of rebuilt road tiles and renumbers every reference (Luxembourg's 24 blocks: 1,893 streets and 17,766 house numbers added; test disc `luxembourg-osm`). A block that would pass the size limit hands records to its neighbours, with positions and names converted to the new block (Dec 4): Czechia's 250 blocks take 14,951 streets and 1.92 M house numbers (test disc `czechia-osm` v3). **New blocks** (Dec 12, `ntg1/lit_move.py`): a country that outgrows the sum of its blocks moves to new blocks at the end of the file (the four Balkan countries of region 6). Open: postcodes, places and POIs from OSM | Needed for address search of updated data |
| Link attributes | **Meanings established** (Dec 1, [ATTRIBUTES.md](ATTRIBUTES.md)) by matching 86,703 links to OSM: direction of travel, speed category, ramp, controlled access, dual carriageway, class; roundabout/tunnel/bridge/unpaved flags. A few bits open; turn restrictions are in the node records (below) | New roads need correct one-way and class |
| Road model | **Started** (Dec 1, [MODEL.md](MODEL.md)): one model filled from XAC tiles or OSM; on Luxembourg the two agree on 94 % of road length, 83 % of classes, 93 % of directions | Input for all generators |
| Routing quantities (costs/ETA in local records, summaries) | Approximate formula fits about 99.86 % of paths; the original compiler's exact arithmetic is not reproduced | Needed for new roads, but only approximately (see ROADMAP) |
| Road vector blocks (`VEKTORBLOCK`) | **Writer** (Dec 2): every checked block re-encodes byte for byte (5,658 blocks), also after a symbolic relayout; a tile's blocks are built from a road graph with routing records and read back identically ([XAC-WRITER.md](XAC-WRITER.md)). Every reference to road addresses is inventoried and can be moved: a relayout of Monaco keeps them all (test disc `relayout-monaco`). Monaco's routing tile is built from OSM with its level-2 tile and every reference (test disc `monaco-osm-routing`). New street names are sorted into the name table with every name ID renumbered, so search finds them; OSM house numbers are added to the disc's own; level 2 gets routing records. A tile's blocks are sorted into the bands the unit loads along a route, and its level-3/4 units are rebuilt too (Dec 2; a Czech suburban tile of 17 blocks read back with all paths and border slots). A tile can take more blocks than the original (up to 34, the disc's largest): the block numbers of the whole disc move up behind it (the same tile with service roads: 21 blocks). The old border nodes take the OSM road through them (Dec 2 night; before that half of them were left without a road). A whole country builds together (Dec 3, Luxembourg's three tiles: new border nodes between them, levels 3 and 4 chosen over the group). The roads of every class and above are one connected network again, as on the disc (Dec 3 evening, [ATTRIBUTES.md](ATTRIBUTES.md)): before, a rebuilt main road changed class at every piece the disc lacks. A large country builds in parallel worker processes with a cache, the same byte for byte (Dec 4): Czechia's 66 tiles, map and destination entry in about 2 h 55 min, test disc `czechia-osm` read back in full ([CZECHIA.md](CZECHIA.md)). Tiles built together decide the road of every shared border node once for both, so roads cross between them (Dec 5; Czechia image v5, Luxembourg images rebuilt). Open: tiles beyond 34 blocks (tile splitting), new border nodes towards tiles that are not rebuilt and at levels 2–4 | Routing and guidance on new roads |
| Local relationship records | **Understood and generated** (Dec 2): chain shortcuts per routing level and ways through junctions; rules reproduce about 99 % of the disc's records with every field ([XAC-ROUTING.md](XAC-ROUTING.md), `ntg1/local_records.py`). **Turn restrictions** found in the node records (Dec 2, one byte per forbidden turn, plus a z-level word; `ntg1/turn_restrictions.py`), written from OSM relations and respected by the junction-path rule | Routing on new roads |
| Hierarchy (`_2` tiles, `.b`/`.v` smart containers, XAH `XAC-STRUKTUR`, groups) | Structure parsed. **Principle found** (Dec 2): every tile has four nested levels; a higher-level link is a merged run of lower links (`LAYER 1 VERWEISE` read and expanded), and a level keeps the roads on best routes between its border nodes, searched per routing level and per route option; level 2 is reproduced to 94–97 %, levels 3/4 use the same rule over groups of tiles ([XAC-ROUTING.md](XAC-ROUTING.md), `ntg1/higher_levels.py`). Open: the region of level 4, further route options, the tile tables in `ED722.xah`, when the router changes level | Long-distance routing |
| Search indexes (`ZE-NAMEN-MMI`, `.ort`, `.plz`) | MMI storage and lookup understood; a tile's names, parents, search trees and auxiliary table are regenerated after a re-sort (Dec 2, `ntg1/name_order.py`; every prefix of every eligible name found on four tiles). `.ort` refers to tiles only by tile number (no change for a re-sort; needed again for subsets); `.plz` is empty on this disc | Destination entry |
| General disc builder | **Done Dec 1** (`ntg1.build`): round-trips V19 and V16 byte-identically, re-lays out grown members, removes members | Hardware acceptance pending |
| Subsets with tiles missing (M6b) | Desk check done ([SUBSETS.md](SUBSETS.md)): missing XAC members are logged load errors, asserts only log, GDB has native empty tiles; test discs `missing-tile`/`missing-country` built. Region subset builder (Dec 2, `ntg1/subset.py`): any of the 16 regions, block numbers compacted, border slots cut, detailed GDB tiles of left-out areas blanked, left-out countries cut from the LIT country lists; test discs `subset-west`, `subset-west-v3`. LIT blocks and POIs of left-out countries stay (size) | Decides whether country subsets can reuse the original global structures |
| Tile raster `RASTERINFOS` | **Decoded** (Dec 2, `ntg1/rasterinfos.py`): the 1 km cells a tile owns; tiles do not overlap; every tile re-encodes. Kept when a tile's roads are replaced | Which tile a position belongs to |
| Raster `.ras` | **Decoded** (Dec 3, [TILES.md](TILES.md)): `ED722.ras` holds the tile number of every 1 km cell (3,626 × 4,890 cells), the table that gives a position its tile; it agrees with the tiles' own `RASTERINFOS` | Has to change when a tile is split |
| Tile tables (`XAC-STRUKTUR`, `GR`/`LD` groups, `NACHBARN`) | Layouts known; **a tile can be added** (Dec 3, `ntg1/tile_add.py`: appended with a code that sorts last, test disc `added-tile` with one tile without roads). **A tile can be split** (Dec 3, `ntg1/tile_split.py`): two halves built from OSM with new border nodes between them at every routing level; Luxembourg's main tile at full shape detail (test disc `luxembourg-split`). Each half has its own street names, house numbers and POIs, and a street in both halves is cross-referenced (Dec 3 morning). **Several tiles are split in one build** (Dec 3 afternoon, `split_tiles`): Luxembourg with service roads and paved tracks, `LU00` and `LU02` in two each, 96 level-1 blocks in five tiles (test disc `luxembourg-osm` v3). Open: one straight split per tile; nothing tested on the unit | Countries from OSM need more tiles than the original |
| TMC `.tlt` | Untouched | Low priority |
| POIs (writer) | New POIs: parked by user decision (Phase 7). **`LOCAL POIS` with POIs left out or their roads and towns renumbered is written** (Dec 3, `ntg1/poi_table.py`, [XAC-WRITER.md](XAC-WRITER.md)): text stream, anchors, search trees, record blocks and category index; 561 sampled tiles re-written byte for byte | New POIs need the vendor's rule for where a search tree branches (unknown; any tree of the form is readable) |

## Repository state at hand-over

- A Dec 1 snapshot commit took in everything that was uncommitted (3,142 paths:
  756 modified, 2,386 new, about 190 MB, mostly evidence JSON under `work/`;
  `work/` was taken out of git history on Dec 14 because it held data
  decoded from the disc).
- `explorer/`: Swift app plus 30+ audit tools (55 files, about 7.9k lines). To
  be removed (see ROADMAP M0).
- `webapp/`: Flask viewer plus the `ntg` package (57 modules, the actual
  reusable reader/writer code).
- `work/`: 2,060 Python scripts (versioned `run_*`, `verify_*`, `freeze_*` and
  `audit_*` copies per study), 440 evidence JSONs, 282 `test_*` modules. A
  handful are real library code (`member_repacker.py`, `fldb_member_crc.py`,
  `fixed_rename_image.py`, `house_repacker.py`, `locality_repacker.py`, …).
- `outputs/` (git-ignored, several GB): reports, the rename ISO, the decoded
  firmware and app bundles.
- The last recorded full test run was 1,151 passing tests (Oct 20). It was not
  re-run in this review. The Python reader was smoke-tested against both
  V19 and the rename ISO ✔.

### After the December 1 reorganisation

`explorer/` and `work/` are gone (they're in history). The layout is now
`ntg1/` (package and CLI), `viewer/`, `tests/` (32 tests, about 2 s),
`legacy/repacker/` and `tools/sh/`; see the README. Re-checked in the new
layout:
- the package reader on V19 and V16
- member CRCs: all 618 `ED722_[A-C]*` tiles match their directory words
- firmware decompression: all four packages reproduce the earlier decoded
  images byte-for-byte
- legacy repacker tests: 23 pass
- SH interpreter tests: 24 pass
- viewer JS tests: 18 pass

## Lessons for the way forward

1. **Validate against the real unit early.** Months of emulation can't answer
   "does the head unit accept this disc"; one burned DVD can.
2. **"Accepted by the firmware and behaves sensibly" is the bar, not "the same
   bytes Navteq's compiler produced".** The previous agent refused any generator
   that didn't reproduce original values exactly (for example, 1,059 cost "sum
   fits" stopped). For new roads, consistent approximate costs are enough.
3. **Reuse and patch.** Keep everything we don't change byte-for-byte and
   replace data tile by tile. This keeps every step testable.
4. **Light process.** Plain git and pytest on small extracted fixtures. No
   versioned `_v2`/`_v3` script copies, no hash manifests, one current status
   document.
5. **Targeted firmware RE.** Use REA/Rizin to answer specific questions, such
   as what the unit validates at load, how the GDB is parsed, or which fields
   the router reads. Don't emulate whole subsystems.

## Known issues

- The viewer requests `/favicon.ico`, which doesn't exist (harmless 404 in
  the browser console).
