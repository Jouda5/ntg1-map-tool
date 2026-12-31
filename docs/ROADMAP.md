# Roadmap

The goal is a working, updated map DVD for Mercedes-Benz NTG1 COMAND, built
from current open data (OpenStreetMap). The [assessment](STATUS.md) explains
why the plan changed. In short: validate on the real unit early, accept output
that is "consistent and firmware-accepted" instead of "byte-identical to the
vendor compiler", and replace data tile by tile on top of the original disc.

Each milestone ends with something we can check: a test, a disc, or a result
in the car.

## End product

An app that takes the user's original NTG1 DVD (latest OEM release), lets
them pick countries, downloads current open map data for them and builds an
ISO that fits a DVD: roads and routing, road classes, one-way and turn
restrictions, street and place names, addresses and house numbers,
postcodes, POIs, the map display and destination entry, everything the
original map offers that open data can fill.

**First version with OSM data (decided Dec 6):** the user picks **whole
regions** as the original disc has them (the 16 of `python3 -m ntg1
regions`), and every country in them is rebuilt from OSM; the other
regions are left out (`python3 -m ntg1 osm-regions`,
[COUNTRIES.md](COUNTRIES.md)). No disc mixes OSM countries with 2017 ones,
so roads never have to meet unmodified tiles. Single countries inside a
region come after it.

**Changed Dec 21** ([APP.md](APP.md) §12.6): the app keeps the whole of
Europe and rebuilds the countries the user ticks from OSM, next to the
original's other countries; regions are left out only when the disc would
not fit. The builder had done this since Dec 14 (one country rebuilt, the
rest of its region original, APP.md §12.5).

## Current goal (from Dec 1, 2026)

Work through the roadmap **without hardware**. Skip, and leave open, every
step that needs manual verification on a real NTG1 head unit (M1b, M1c and the
hardware-test items of M2/M4/M5/M6b). Prepare their test discs and checklists
so they are ready when the user runs them. Since Dec 4 the user has a
reliable burner and runs the real-unit tests in parallel, a few discs at a
time ([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "Log").

Done so far: **M1a** brick-risk desk analysis and the trailing-sector check,
**M2** disc builder and the M1c test discs, the **M6b** missing-tile desk
check ([SUBSETS.md](SUBSETS.md)), and **M3** GDB and LIT both decoded for
reading (all Dec 1). Since then: region subsets of the original data
(Dec 2, M6b); attribute meanings, routing records and turn restrictions
(M4); the XAC, GDB and LIT writers and Monaco's tile from OSM (M3, M5); the
routing hierarchy per tile and over a group, tiles that grow, tile
splitting, and whole countries from OSM in all three databases, Luxembourg
and Czechia (Dec 3–5, M6); on the unit, M1b and the `added-tile` and
`rename-all` discs (Dec 4).

**Next** ([STATUS.md](STATUS.md) "Where we are" has the list): the app's
version 1 is done (M8, Dec 6). For an app that builds chosen regions from
OSM, the general country step, regions with OSM countries in one build
(Dec 6, [COUNTRIES.md](COUNTRIES.md)) and a first multi-country region
(Benelux, Dec 10) are done; the first version offers whole regions, all
from OSM (above). Left for that: the car tests of the discs from OSM
(below), restarts that repeat uncached work and the memory of destination
entry ([PERFORMANCE.md](PERFORMANCE.md)), a region larger than Benelux,
and denser tile splitting (ODbL attribution: on every disc from OSM since
Dec 11, [ODBL.md](ODBL.md); new LIT blocks for a country that outgrows its
own, and Cyrillic names, since Dec 12: the Balkan countries of region 6,
[LIT.md](LIT.md)).

**First car test of a country from OSM (Dec 7):** `czechia-osm` v5 loads,
draws the new streets and guides a short local route, but showed six
faults ([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm` v5 in the
car"): (1) a new roundabout routed against its direction; (2) longer
routes fail with "cannot navigate" and (6) a long one starts without a
route line; (3) the car's position and (5) a destination on a new street
snap to 2017 roads; (4) new streets have no built-up area behind them.
Faults 1, 2/6, 5 and 4 were analysed and **fixed on master the same
evening** (M6, "Car-test fixes"); fault 3 has no cause found at the desk.
**`czechia-osm` v6** (Dec 10) carries the fixes.

**Second car test (Dec 13, `czechia-osm` v6, parked, no drive):** long
routes are calculated and drawn and the new street has built-up fill, so
the fixes for faults 2/6 and 4 work on the unit. New faults
([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "`czechia-osm` v6 in the car"):
(1) the unit crashed about six times on the first route calculations,
then settled; (2) the Brno route avoids the D1 between Praha and Želiv;
(3) the built-up outline is off; (4) a short route loops near its end;
(5) the route line has gaps at some zoom steps; (6) the roundabout's route
line still looks wrong. To be analysed, crash first.
(1) analysed Dec 13: no defect in the map data; likely the region-only
form (`L4 LOAD TABLE` named regions the disc lacks; rewritten for
subsets, to be confirmed on the unit), with the stale route reference
tables as a second candidate.
Faults 4, 5 and 6 are faults of the route line's drawing, with their
causes found and fixed on master Dec 13 (M3, the route reference tables;
[GDB-LIT.md](GDB-LIT.md), "The route line and the reference tables";
[ROUNDABOUTS.md](ROUNDABOUTS.md), "v6 in the car"). To check on v7.
(2) analysed and fixed Dec 13–14: the D1 is right on v6, but the class-0
links around it could not be driven as one network (60 pieces; the
original: one), so the long-distance search could not reach the D1 from
Praha. Class rules over all tiles of a build
([LONG-ROUTES.md](LONG-ROUTES.md), "The Brno route that avoids the D1";
[ATTRIBUTES.md](ATTRIBUTES.md)) and a rebuilt image on which every desk
search takes the D1. To check on v7.

**From Dec 7** long builds run on a second computer, an older Intel Mac
Pro kept for them (the M1 Pro is needed for daily work). Done there:
progress in percent for the OSM build (M6, "Country, then Europe"), the
Benelux build from OSM (Dec 10, all three countries, 36 tiles split) and
`czechia-osm` v6 (Dec 10, 2 h 16 min from nothing).

**Dec 14–20:** OSM builds run on Windows (one job after another, the same
image); the repository got its licence (GPL-3.0) and legal notes
([LEGAL.md](LEGAL.md)), a tester guide ([TESTERS.md](TESTERS.md)) and
draft app releases on `app-v` tags. **Big countries** are built from OSM:
Germany (307 tiles, 8 h 41 min from nothing on the Mac Pro) and Poland
(108 tiles, 3 h 31 min), both within a 16 GB computer's memory and with a
work folder of about 6 times the extracts
([PERFORMANCE.md](PERFORMANCE.md), "Germany and Poland"; not tried on the
unit). In the car, `czechia-osm` v7b guides short and long routes (Dec 14
and Dec 20); resets of the nav box and once of the head unit are still
open ([HARDWARE-TESTS.md](HARDWARE-TESTS.md), "Next car tests").

**Dec 21–22:** the repository is public; the app builds only OSM discs, of
the whole of Europe by default, in its own window (APP.md §12.6); test
releases 0.2.0 and 0.2.1 are out for testers. A build test of all 38
countries found and fixed faults that only some countries show (block
numbers that run out on the whole disc, tiles with no road or no level 2,
Greek names, the Canary Islands); on Dec 22, 32 countries had built, 10 of
them only with regions left out ([STATUS.md](STATUS.md) "Where we are").
Road numbers without letters, as V19 shows them in nine countries
(Czechia among them), and an outside contributor's fixes (Lithuania's
names, records and road numbers, the Nordic street lists, the POI records;
#12–#14, #16, #17) are on master.

The all-country test ended on Dec 24: all 38 build, 13 of them only with
regions left out ([COUNTRIES.md](COUNTRIES.md)).

**Next:** the car tests that wait (v7c, v7e, v8,
then a disc from the current master with the road numbers); testers'
reports from the 0.2.x releases; ferries from OSM and the other open
points of issue #10.

### What needs the unit, and what doesn't

Only these questions need the head unit: does a burned disc load (M1b,
**yes**, Dec 4), which database each screen reads (M1c rename discs:
destination entry the LIT and map labels the GDB, Dec 4; guidance not yet
reported), does the unit tolerate
missing tiles and changed global structures (M6b discs), the software version
and dual-layer support, and whether it accepts generated data and behaves
sensibly on it (**accepts it**, Dec 7, `czechia-osm` v5; v6 on Dec 13
calculates long routes, with new faults). These answers lower risk or choose between options; they
don't block desk work. Replacing whole countries with OSM means XAC, XAH, GDB
and LIT all have to be regenerated anyway, and we always write correct CRCs
and MD5s whether or not the unit checks them.

The real risk is building a lot before M1b passes. So desk work is ordered to
produce a **series of test discs, each riskier than the last**, each ready to
burn as soon as the drive works:

| # | Disc | Depends on | State |
|---|---|---|---|
| 1 | Burned unmodified copy (M1b) | — | **passed Dec 4** (new burner; loads and works) |
| 1b | `added-tile` | — | **passed Dec 4** for boot and map ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)) |
| 1c | `rename-all` | — | **passed Dec 4**: new name in destination entry (LIT) and on the map (GDB) |
| 2 | `rename`, `bad-crc`, `bad-md5`, `missing-tile`, `missing-country` (M1c, M6b) | — | ready |
| 3 | Monaco tile recompiled from decoded NAVTEQ data through our writers | M5 model + semantic round-trip | open |
| 4 | Monaco GDB road tiles regenerated (`gdb-monaco`, `gdb-monaco-osm`) | GDB meanings + GDB writer | ready |
| 4b | Monaco's road tile laid out again, all references moved (`relayout-monaco`) | XAC writer, reference inventory | ready |
| 5 | Monaco from OSM: XAC, GDB and LIT entries | LIT, attribute meanings, OSM importer | ready (`monaco-osm`: map and destination entry; `monaco-osm-routing`: also routing) |
| 6 | One small country from OSM (`luxembourg-osm-routing`: routing; `luxembourg-osm`: also map and destination entry) | hierarchy and global writers, M6b | ready; as a country-subset disc: open |
| 6b | A large country from OSM (`czechia-osm`: routing, map and destination entry) | parallel build | **v5 tested Dec 7**: loads, new streets on the map, short route guided; six faults, fixes on master Dec 7, fault 3 open ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)); **v6 tested Dec 13** (parked): long routes found and drawn, built-up fill shown; crashes on the first route calculations, D1 avoided on Praha → Brno, route-line gaps, a loop on a short route; **v7 not read** (Dec 14, same archive IDs as v6); **v7b driven Dec 14 and Dec 20**: short and long routes guided, resets after a Praha route and once while moving the map; v7c, v7e and v8 ready |
| 6c | A whole region from OSM (`benelux-osm`: regions 1–3, every country from OSM) | general country step, M6b | **ready** (Dec 10); the form of the first app version with OSM data |
| 6d | The Balkan countries from OSM (`test-balkans-osm`: region 6 with Albania, Bosnia, Serbia and Montenegro, North Macedonia from OSM) | new LIT blocks, romanized names, divided map tiles (v2) | **ready** (Dec 12; v2 Dec 13): checks that a moved country is found in destination entry and, on v2, that clusters with more map tiles draw |

### Order of desk work

1. **The biggest unknowns:**
   - ~~LIT block contents~~ (M3): *done Dec 1*, the LIT reads out
     ([LIT.md](LIT.md)). Left: some field meanings, the link from a LIT
     street to XAC, and a writer.
   - ~~Road attribute meanings~~ (M4): *done Dec 1* for direction, speed,
     ramp, class and the physical flags ([ATTRIBUTES.md](ATTRIBUTES.md));
     some bits open; turn restrictions found in the node records (Dec 2).
   Method for the attributes, and for GDB codes, POI categories and the
   open LIT fields: **match against OSM**. The projection is accurate to 2–4 m, so XAC links, GDB elements and
   LIT strings can be matched to OSM over whole regions and NAVTEQ bit fields
   compared statistically with OSM tags. Firmware RE then only confirms which
   fields the router and readers use. (Needs small OSM extracts; ask the user
   before downloading.)
2. **Source-neutral model and semantic round-trip** (M5; the model and the
   XAC/OSM importers are done Dec 1, [MODEL.md](MODEL.md)): fill the model from
   decoded NAVTEQ data, compile it back with our writers and compare
   structurally. This is the strongest check without hardware, and gives
   test disc 3.
3. **GDB writer**: re-encoding, file rebuild, label edits and road
   polylines from the model at the most detailed layer *done Dec 1* (test
   disc 4); coarser layers 0–4 with simplification *done Dec 3*; left:
   areas and labels.
4. **OSM importer** and Monaco end to end (M5) → test disc 5 (*done Dec 2*).
5. **Hierarchy and global writers, country subsets** (M6, M6b) → test disc 6
   (*done Dec 3–5* for Luxembourg and Czechia, region subsets Dec 2; left:
   the items under M6 and M6b).
6. **End-user app** (M8) can be built in parallel at any point: it wraps the
   `ntg1` builder.

POIs (M7) fit after step 1. The LIT turned out to hold the searchable POI
database (names, 52 categories with symbolic names such as `POI_AIRPORT`,
positions, phone text), so a POI writer is mostly a LIT writer; un-parking
it is the user's decision.

### Which steps need which model (note of Dec 1)

The LIT record layouts needed the strongest model: the layouts are not in
the code but in a schema inside the file, and finding that meant reading
an interpreter in unoptimised SuperH assembly without a decompiler. That
is done. What follows is work with a clear method and a test to run
against, suited to the lighter model:
- LIT field meanings: compare decoded records with XAC and OSM.
- LIT and GDB generation (writers for existing data are done Dec 1):
  builders per record type and per tile, checked by decoding the output.
- OSM importer, attribute matching against OSM, the app.

The generation rule for XAC local relationship records was settled on
Dec 2 with the stronger model (routing levels, [XAC-ROUTING.md](XAC-ROUTING.md)).
The build rule of the routing hierarchy (`_2`, `.b`/`.v`) was settled the
same day. What is left there is engineering with a compare-against-disc
test: assembling detailed tiles, running the level selection over tile
groups, the block lists and the tile tables in `ED722.xah`. Steps that may
need the stronger model again: when the router changes level (firmware),
the remaining route-option flags, and any other question that can only be
answered by reading large firmware routines. `tools/sh/fwindex.py` (function table,
callers, references) is the tool that found the LIT interpreter.

A cross-reference validator (every reference between XAC, XAH, GDB and LIT
resolves; CRCs and sizes consistent) grows alongside the writers. Running the
firmware's own reader functions on generated members with `tools/sh` is
allowed as a targeted conformance check, not as subsystem emulation.

---

## M0 — Groundwork

- [x] Commit all uncommitted work (the Dec 1 snapshot commit).
- [x] Assessment, roadmap and format overview; obsolete process and status
      docs removed; technical notes moved to `docs/archive/`.
- [x] **Remove the Swift app** (`explorer/`, Swift probes, `outputs/*.app`).
      Python is the only implementation.
- [x] **One Python package `ntg1/`** (was `webapp/ntg`), stdlib only, plus a
      CLI (`python3 -m ntg1 info|ls|sections|extract|decode|verify|crc|firmware`).
      New modules: `fldb_crc` (member CRC) and `firmware` (software package
      split and decompression, hash-checked against the earlier decodes).
- [x] **Viewer** moved to `viewer/` and imports `ntg1`.
- [x] **Triage of `work/`.** Kept: the repacker/rename-ISO family
      → `legacy/repacker/`, the SH interpreter → `tools/sh/`, and the tests
      that exercise `ntg1` directly → `tests/`. Everything else (about 2,700
      versioned run/verify/freeze/audit scripts, evidence JSON, studies) was
      removed, and on Dec 14 taken out of git history as well (it held data
      decoded from the disc).
- [x] **Tests on cached fixtures.** `tests/support.py` extracts members from
      the ISO once into `tests/fixtures/` (git-ignored, because NAVTEQ data must
      not be committed). The suite runs in about 2 s.
- [x] **Cached ISO verification** (`~/.cache/ntg1/verified.json`, keyed by
      path, size and mtime).
- [x] Fix the failing test run: the two address-viewer variants registered
      the same Flask endpoint when loaded together; each now swaps its views
      in with `install()` (77 tests pass).
- [ ] Split `ntg1` into sub-packages (`iso`, `fldb`, `xac/…`, `writers/…`)
      as modules get touched. There's no value in a big-bang move.
- [ ] Clean `outputs/` (git-ignored, several GB). Keep
      `restricted-rename-2026-10-27/` and `software-unpack-v117/`. The rest
      are old study reports; deletion needs the user's OK.
- [ ] Delete `.trash/` (the old `work/` and `webapp/` trees, already in git
      history). Deleting thousands of files over the share from the Linux VM
      is very slow; doing it in Finder is faster.

## M1 — Hardware truth (most important, do as early as possible)

An NTG1 unit is available. Until Dec 3 no burned copy of the unmodified
disc loaded; with a new burner it does (Dec 4), so the earlier failures were
the burning setup, not the unit's drive. **Avoiding bricking the unit is a
hard constraint.**

### M1a — Brick-risk analysis (desk work, before any modified disc)

The map data is read from the DVD; we have no evidence that it is copied to
flash. The realistic flash-write path is the **software update** carried on
the same disc: `E10-40_3067_EU.DB` (nav software) and `GPS*.DB`.
- [x] Use REA to locate the firmware's update and installation path
      ([BRICK-RISK.md](BRICK-RISK.md)): boot path, baskets, update hooks and
      media type mapped; second pass (Dec 1): the head unit can start a flash
      update with `acr_nav_updatestart`; corrected Dec 31 from the simulator:
      the application also rewrites its flash copy by itself at start, when
      the software version on the disc differs from its own or its copy is
      damaged; disc identity comes from the software archive's dbinfo; asserts
      only log; the disc-table CRC is RAM-cache bookkeeping and a separate
      watcher treats a changed tile set as a new database; destinations
      live in the head unit and are re-resolved; the book type only feeds
      read-error DTCs.
- [x] Rule: **generated discs always carry the software/GPS archives
      byte-identical to an original disc whose software version matches the
      unit**. They can't be omitted: the unit compares them with its flash at
      every start, and they are the loader's only source when the flash copy
      is not valid (corrected Dec 31; the application starts from flash, not
      from the disc). Our tool never modifies, creates or "upgrades" software
      packages.
- [ ] Read the unit's current software version (service menu) and compare it
      with `3067` on V19. In the simulator a unit on another version takes
      the disc's software without asking (BRICK-RISK, third pass); whether
      the real unit does is not tested. The V16 disc carries identical
      software, so whichever disc first loaded in that unit also tells us
      something.
- [x] Confirm from the firmware that malformed map data can only produce a
      runtime error or reboot (no persistent writes), or find where it can.
      Desk answer (Dec 1): asserts only log; the navigation box persists
      settings (`sysconfig` in IS-FFS), EEPROM data and DTCs, no map
      geometry; destinations live in the head unit. Hardware confirmation
      comes with the M1c tests.

### M1b — A burned unmodified disc that loads (diagnose the chain)

**Passed Dec 4** with a new burner (media and speed not recorded). The
steps below stay as the checklist for a burn that fails.

Each step isolates one link:
1. **Unit drive:** does an original pressed NTG1 DVD (if available) or a
   commercial DVD-ROM read in the unit? An NTG1 drive that won't read audio
   or MP3 discs either points to a worn laser.
2. **Burn is exact:** after burning, read the disc back on a PC and compare
   SHA-256 with the ISO (`ntg1 verify-disc` can do this later). Burn as an
   *image*, not as files. Check that the extra trailing 2,048-byte sector
   survives. (Desk check done: the sector is all zeros and V16 has none, so
   it doesn't matter.)
3. **Media:** community experience with Harman/Becker-era nav units favours
   good-quality **DVD-R** (Verbatim, Taiyo Yuden). If DVD+R is used, set the
   book type to DVD-ROM. Burn at a speed the media supports (often 4×), not
   necessarily the minimum.
4. **Variants:** V16 vs V19 (different map but identical software) on the same
   media and burner.

The checklist and log are in [HARDWARE-TESTS.md](HARDWARE-TESTS.md).

### M1c — Modified-disc tests (only after M1a and M1b pass)

| Test disc | Question it answers |
|---|---|
| 1. Vatican rename ISO (already built) | Does an edit with a correct CRC and MD5 load? Where does the new name show: **destination entry**, **map labels**, guidance? Firmware analysis predicts entry comes from LIT and the map from GDB, so the XAC-only rename may show up only in guidance. |
| 2. Same as 1 but with a deliberately wrong member CRC | Is the CRC checked? What happens: error, skipped tile, crash? |
| 3. Same as 1 but with a wrong manifest MD5 | Is the manifest checked on insert, or only by the update tool? |
| 4. A tile with a visible geometry change (move a node in Monaco) | Is the display drawn from XAC vectors or from GDB? |

You don't need to drive to Monaco or the Vatican: destination entry, map
scrolling and route calculation all work from anywhere.

The results decide what integrity data a writer has to produce and whether
GDB work is on the critical path. **Test 1, Dec 4** (`rename-all`, which
has the rename in XAC, LIT and GDB): destination entry and the map label
show the new name, so entry reads the LIT and labels the GDB; which name
guidance uses (XAC) was not reported. GDB work is on the critical path.
Tests 2 and 3 (`bad-crc`, `bad-md5`) are next.

## M2 — General disc builder

- [x] FLDB archive writer (`ntg1/fldb.py`): re-layout with sector
      alignment, directory, CRCs, header. Unchanged archives rebuild
      byte-identical; recomputed CRCs match all 256 stored ones in
      `kN172EUx13_2`.
- [x] ISO writer (`ntg1/iso.py`), template-based: keeps mkisofs metadata and
      patches extents and sizes in both trees plus the volume size.
      `ntg1/build.py` regenerates the vendor `.md5` manifest and refuses to
      modify the software and GPS archives.
- [x] Round-trip (`python3 -m ntg1 roundtrip`): every map archive is rebuilt
      from its members and the manifest is regenerated. The result is
      **identical to the source for both V19 and V16** (about 80 s each).
- [x] Grow-a-member test: `ED722_MO00_1.xac` grown by 5,000 bytes. 1,808
      members moved, all 2,840 CRCs in the archive are valid, all 9 manifest
      MD5s verify, and the tile still decodes. The builder also reproduces the
      legacy rename image byte for byte.
- [x] Test discs for M1c on demand (`python3 -m ntg1 testdisc`, see
      [HARDWARE-TESTS.md](HARDWARE-TESTS.md)).
- [x] Hardware test (user): a disc where members moved inside their archive.
      Passed Dec 4 with `rename-all` (the Vatican tile grows by 596 bytes,
      so the members behind it move; the LIT and GDB archives are
      rewritten) and `added-tile` (new members, tile tables grown).
- [ ] Later: a from-scratch ISO writer, needed only if the file set changes
      (for example dropping archives for country subsets). Files must stay
      under 4 GiB.

## M3 — Display database reconnaissance (GDB / LIT)

[GDB-LIT.md](GDB-LIT.md): **GDB is the map-display database** (7 zoom
layers of clusters and tiles with polygons, polylines and labelled points,
now decoded for reading) and **LIT is the destination-entry location index**
(spell matching, house-number ranges, voice lists). Both are on the critical
path for an updated map.
- [x] GDB: header, layers, cluster index, tiles, elements, bit-packed
      points, strings and token dictionaries (`ntg1/gdb.py`, `ntg1 gdb` CLI).
      The Monaco cluster overlays the XAC geometry exactly in the viewer
      ("GDB display layer"). *Done Dec 1.* Open: attribute meanings, side
      records, the unparsed layer-header block, the 225 MB region after
      the layer headers.
- [x] LIT: header, section table, TTD table and block directories
      (`ntg1/lit.py`, `ntg1 lit` CLI): 44,401 blocks tile the file. *Done Dec 1.*
- [x] LIT token tables: the per-block string dictionary (codes on unused
      byte values, nested), checked on all 44,401 blocks (`TokenTable`).
      *Done Dec 1.*
- [x] LIT records ([LIT.md](LIT.md)): the `TTD` table is a schema that
      defines every record; `ntg1/lit_records.py` ports the firmware's
      interpreter (`0c44b7e4`) and decodes all blocks. Countries, towns,
      postcodes, streets (crossings, house-number ranges) and POIs read
      out with positions; checked on Monaco and the Vatican. *Done Dec 1.*
- [ ] LIT leftovers: the open field meanings and the link to XAC (list in
      LIT.md), by comparing with XAC and OSM.
- [x] LIT writer, re-encoding and edits (`ntg1/lit_writer.py`, LIT.md
      "Writer"): the interpreter run with a byte writer; every V19 and V16
      block re-encodes byte-identically, the whole file rebuilds with the
      same SHA-256; name pages can be rewritten and names renamed.
      *Done Dec 1.*
- [x] LIT records from content (`ntg1/lit_build.py`, Dec 2): controls
      computed from fields for every country-block record type (280,794
      records checked).
- [x] LIT country streets from the road model (`ntg1/lit_country.py`,
      Dec 2): street lists and records regenerated, other records kept and
      renumbered, referring blocks patched (reverse index); Monaco
      round-trip exact in content, OSM merge (63 streets added) with all
      outside references intact. Test disc `monaco-osm`.
- [x] LIT streets of a country in many blocks (`ntg1/lit_update.py`, Dec 3,
      [LIT.md](LIT.md) "A country in many blocks"): the layout of such a
      country (communes, their lists with letter indexes, groups and
      name-level sets, localities and their street sets, postcodes) and
      the rules of its lists (order, indexes, last-name references),
      checked on Luxembourg's 24 blocks; streets of rebuilt road tiles
      brought in with the smallest change (new names, records, house
      numbers, crossings, locality members), every reference renumbered,
      and a read-back check. Test disc `luxembourg-osm`.
- [ ] LIT, rest: postcodes of new streets, a street name that a commune
      already has for another street (needs a group or a name-level set),
      new places outside Lithuania and Latvia (`ntg1/lit_places.py`),
      postcode areas, POIs (spatial trees, category sets),
      a token-table builder and whole new blocks.
- [x] GDB writer, re-encoding and edits (`ntg1/gdb_writer.py`, GDB-LIT.md
      "Writer"): tiles (elements, point streams, strings), whole file with
      tiles replaced, label renames; 1,137 of 1,139 sampled tiles
      byte-identical (all content-identical), unchanged rebuild of the
      1.4 GB file byte for byte. *Done Dec 1.*
- [x] GDB road polylines from the road model, most detailed layer
      (`ntg1/gdb_generate.py`, Dec 1): polyline attribute decoded
      (category, one-way, tunnel, label priority), roads the model covers
      replaced, the rest kept; Monaco from the disc's own data matches the
      original within 1 % per category. Test discs `gdb-monaco`,
      `gdb-monaco-osm`.
- [x] GDB road lines of a country on layers 0–4 (`ntg1/gdb_country.py`,
      Dec 3, [GDB-LIT.md](GDB-LIT.md) "A country's roads"): which
      categories and labels each layer has, motorways (category 0 without
      the road bit), bridges, road-number shields (`ROUTE D'ARLON~W§N6`,
      the shield letter per country), lines joined across junctions and
      simplified per layer; the old roads of the area are taken out by the
      rule that gives OSM roads to tiles. Test disc `luxembourg-osm`.
- [x] Built-up areas from OSM residential land use, added to the
      original's fill on layers 0 and 1 (Dec 7, [AREAS.md](AREAS.md);
      car-test fault 4). Hardware test with `czechia-osm` v6: shown;
      its outline was off (v6 fault 3), so since Dec 13 the fill takes
      OSM's own outline instead of the raster's.
- [x] A map tile that needs more than the original's largest (32,117
      bytes, 1,418 elements) **is divided into smaller tiles** (Dec 12,
      [GDB-LIT.md](GDB-LIT.md) "Dividing a tile"): the cluster header is
      decoded in full (tile entries and the dictionary, nothing else; the
      unit builds its cell table itself), and a full tile becomes halves
      as the original's tiles are. Found on the Balkans build, which left
      358,306 road pieces of layer 0 out. Roads give way only where a
      cluster is as full as the original's fullest or a tile is a single
      cell. Hardware test with `test-balkans-osm` v2.
- [x] The map's **route reference tables** (the 225 MB region after the
      layer headers): decoded Dec 13, and written for each disc
      (`ntg1/gdb_refs.py`; [GDB-LIT.md](GDB-LIT.md), "The route line and
      the reference tables"). The unit finds a link's entry by a numbering
      of the disc's blocks, so the original's tables were wrong for every
      link of a subset disc, not only on rebuilt tiles (v6 car test: gaps
      in the route line). Links of untouched tiles keep their entries;
      links of rebuilt tiles get the layer-0 entries the unit's own
      matching needs (two road lines between the same two points). Desk
      check `python3 -m ntg1 gdb DISC refs SOURCE`. Hardware test with
      `czechia-osm` v7.
- [ ] Route reference tables, rest: entries on layers 1 to 6 for rebuilt
      tiles (the original has them for 29 % of links on layer 1; without
      one the unit paints the link from the route's points); entries with
      two references for links that cross a map tile edge where the unit's
      own matching finds no line (20 links in the home tile of v6); what
      the unit paints after a failed match.
- [ ] GDB generation, rest: other areas (water, forests, parks), labels
      and POI points from the model; layers 5 and 6; side records of road
      lines (most main roads of the original have one, a rebuilt road
      none).
- [x] Test discs `rename-lit` and `rename-all` (hardware: `rename-all` passed
      Dec 4, both screens show the new name): the Vatican rename also in
      the LIT, and also on the map label ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)).
- [x] Decide with the M1c results (Dec 4): destination entry comes from
      the LIT and map labels from the GDB, and the unit loads both rewritten,
      so both are generated from OSM along with the routing tiles (as the
      Luxembourg and Czechia discs do).

## M4 — Edits on existing roads

Built on the M2 builder and validated in the car:
- [x] **Attribute meanings** ([ATTRIBUTES.md](ATTRIBUTES.md), Dec 1): 86,703
      links of Monaco and Luxembourg matched to OSM. Established: direction
      of travel (bits 3/4), speed category (7–5), ramp, controlled access,
      multiply digitised, multi-lane, class patterns; roundabout, tunnel,
      bridge, unpaved in the pair words. `ntg1/link_attributes.py`,
      `ntg1/osm_match.py`, `ntg1/osm_pbf.py`, CLI `ntg1 osm-match`.
- [x] **Routing records** ([XAC-ROUTING.md](XAC-ROUTING.md), Dec 2): the
      low three attribute bits are the routing class and the router works at
      a level (checked in the firmware); wide records are chain shortcuts
      per level, short records are ways through junctions; bit 8 and all
      other fields explained. `ntg1/local_records.py` generates them (about
      99 % of the disc's records reproduced), CLI `ntg1 local-records`.
- [x] **Attributes for OSM roads** (`ntg1/attribute_encode.py`, Dec 2): word
      and pair words from OSM tags with templates learned from matched disc
      links (class 77 %, speed 78 %, direction 97 % within Luxembourg),
      or inherited from the disc link under an OSM road.
- [x] **Turn restrictions** (Dec 2, [XAC-ROUTING.md](XAC-ROUTING.md#turn-restrictions-node-records)):
      node-record metadata, one byte `(to << 4) | from` per forbidden turn,
      plus a z-level word; `ntg1/turn_restrictions.py` reads them and writes
      them from OSM relations, and the junction-path rule respects them.
- [ ] Attribute leftovers: list words, bit 11, a firmware check of the
      one-way test and of the restriction reader. Bits 8 and 9 mark links
      inside a junction.
- [ ] Renames at scale (any length; dictionary, search keys and MMI regenerated).
- [ ] Attribute edits: one-way flips, road class or speed changes on existing
      links, with approximate cost recomputation.
- [ ] Add or remove a link inside one tile, with consistent local relationship
      records and costs.

Approximate cost model: start from `docs/archive/LOCAL-COST-FORMULA.md`
(fits about 99.86 % of original paths). Plausible and consistent is the target,
not bit-exact.

## M5 — Tile replacement from OSM

- [x] Source-neutral road model plus an OSM PBF importer (see the M5 model
      item above; turn restrictions still open).
- [x] **Road model** ([MODEL.md](MODEL.md), Dec 1): `ntg1/model.py` with
      XAC (`model_xac`) and OSM (`model_osm`) importers and a geometric
      comparison (`model_compare`, CLI `ntg1 model`). Luxembourg: 94 % of
      the disc's roads are in OSM, class agreement 83 % (98 % within one),
      direction 93 %.
- [x] **Vector-block writer** ([XAC-WRITER.md](XAC-WRITER.md), Dec 2):
      exact re-encoding of every block checked (5,658 blocks), layout with
      symbolic references, and a tile's blocks built from a road graph with
      its routing records (Monaco, Luxembourg read back identically).
- [x] **Relayout test disc** (`relayout-monaco`, Dec 2): Monaco's road tile
      laid out again with every reference moved ([XAC-WRITER.md](XAC-WRITER.md));
      checks in the car that no reference to road addresses is missing.
- [x] **Monaco's routing tile from OSM** (`monaco-osm-routing`, Dec 2): roads,
      attributes, routing records, level 2, and every reference moved
      ([XAC-WRITER.md](XAC-WRITER.md)), new street names appended to the
      tile's name table in search order with every name ID renumbered
      (`ntg1/name_order.py`), OSM house numbers added to the disc's own
      (`ntg1/osm_house_numbers.py`), routing records at level 2, turn
      restrictions from OSM at both levels; `RASTERINFOS` decoded and kept
      (the tile's area does not change). Open: z-levels of new nodes, the
      level-2 summary speed rule.
- [ ] **Semantic round-trip** (desk): compile the model back with our
      writers and compare. Needs the compilers: LIT and GDB generation
      first, then XAC road blocks (relationship records and costs are
      generated since Dec 2; left: lay out the vector blocks with the
      records in them, names and house numbers per tile, then the `_2`
      level). Gives test disc 3 (Monaco recompiled from known-good data).
- [ ] Model leftovers: join XAC tiles at boundary nodes, places and
      postcodes, interpolation lines (OSM turn restrictions: done in the
      tile writer).
- [ ] Data sources: OSM (Geofabrik extracts) for roads. Address coverage in
      OSM varies by country; evaluate supplements (Overture Maps,
      OpenAddresses, national open registers such as RÚIAN, BAN, BAG) and
      check each licence. Commercial sources (HERE, TomTom) can't be
      redistributed this way.
- [ ] Decide what OSM can't fill and is left empty or kept from the original:
      TMC (`.tlt`), signposts and road numbers (`ZF-NAMEN` rule text, OSM
      `destination`/`ref` tags), voice-entry lists in the LIT.
- [x] Compile one detailed tile (`_1`) and its sparse tile (`_2`) from OSM for
      Monaco, compatible with the untouched surrounding tiles (done by
      `monaco-osm-routing`, Dec 2).
- [x] Regenerate the tile's search data (ZE-NAMEN, MMI, house numbers; Dec 2)
      and the global entries that reference it: XAH rows rewritten, the
      neighbour's MMI values renumbered; `.ort` names tiles only by tile
      number and `.plz` is empty on this disc, so neither changes.
- [ ] Hardware test: search for an OSM-only street, route through it, and
      route across the boundary to an original tile.
- [x] **Tiles that grow** (Dec 2, [XAC-WRITER.md](XAC-WRITER.md), "A tile
      that grows"): a tile from OSM can need more vector blocks than the
      original. Block numbers are global u16, run without gaps and are
      nearly used up (64,729), so the tile's extra blocks take their place
      behind its own and every later block of the disc moves up
      (`osm_xac.build(spare=…)`, then `subset.builder(replaced=…, extra=…)`,
      the renumbering pass of the region subsets). Checked on Monaco with
      small blocks and on a Czech suburban tile with service roads (20
      blocks for 17; 33 with field tracks too), read back from a built
      image; Luxembourg's three tiles together (Dec 3). Open:
  - [ ] a tile that needs more than 34 blocks (the largest on the disc;
        the format allows 64): split the tile or drop detail;
  - [x] a level-2 tile that needs more blocks than the original (Dec 3,
        `LU02`: 2 for 1); levels 3 and 4 keep their one block;
  - [x] service roads and tracks (Dec 3 afternoon,
        [ATTRIBUTES.md](ATTRIBUTES.md) "Service roads and tracks"): the
        disc has the paved ones as ordinary local roads, and a rebuilt tile
        keeps those; one the disc lacks is a restricted local road (class
        6) at 11–30 km/h, so it is no short cut for the router or for the
        long-distance levels. Before, such roads took the class of small
        local roads, and a tile with all tracks put 1,378 small roads into
        level 2 (original 625);
  - [ ] hardware test of a disc with a grown tile (after the subset discs,
        which test the renumbering alone).
- [x] **Counters of a tile** (Dec 2): the tile header mirrors its sections'
      counts and `XACDB HEADER` holds the largest counts of the disc
      ([FORMAT.md](FORMAT.md)); `build` keeps both. Discs built earlier
      the same day kept the original's house-number counter in the tile
      header: `monaco-osm-routing` is rebuilt as v6.
- [x] **Block bands and levels 3/4 of a tile** (Dec 2,
      [XAC-WRITER.md](XAC-WRITER.md), "Block bands"): the unit keeps only
      the first bands of a detailed tile along a route, so the higher
      networks and their side roads go first; the generator fills the bands,
      writes both block lists, and rebuilds the tile's level-3 and level-4
      units in the region containers. Read back on Monaco and on a Czech
      suburban tile (all paths of levels 2–4, 5,698 border slots with seven
      neighbours).

## M6 — Regions, hierarchy, scale

- [x] **How the hierarchy is built** ([XAC-ROUTING.md](XAC-ROUTING.md), Dec 2):
      four nested levels per tile; a higher-level link is a merged run of
      lower links; a level keeps the roads on best routes between its
      border nodes, searched per routing level and without tunnels.
      `ntg1/higher_levels.py` reads the references and selects level 2
      (94–97 % of the disc's selection on four tiles). Levels 3 and 4 use
      the same rule over the 16 tile groups.
- [ ] Generate the routing hierarchy (`_2`, `.b`/`.v` smart containers, XAH
      `XAC-STRUKTUR`, `MAJOR ROAD`, FE/L3 groups) from the detailed network.
      Per tile, with the old border nodes of each level kept: done Dec 2
      (`osm_xac.build`). Levels 3 and 4 chosen over all tiles built together:
      done Dec 3 (`osm_xac.group_selection`; on the original Luxembourg
      tiles it is exact for one tile and 9–16 % over for the other two).
      Open: new border nodes at levels 2–4 (the crossings of each level
      stay the original's), the excess of the group rule, `MAJOR ROAD`, the
      FE/L3 groups.
- [x] **A whole country** (Dec 3, [XAC-WRITER.md](XAC-WRITER.md), "Several
      tiles"): Luxembourg's three routing tiles from OSM, built together
      (`osm_xac.build_group`, test disc `luxembourg-osm-routing`): new
      border node pairs where a road crosses between rebuilt tiles at a new
      place, levels 3 and 4 over the group, a level-2 tile with several
      blocks, 9 extra blocks placed by one renumbering. Routing data only:
      map (GDB) and destination entry (LIT) of the country are the
      original's. Open before larger countries:
  - [ ] the largest tile needs shapes simplified to 3 m to stay within 34
        blocks, and that is without service roads: tiles have to be split
        before a country can carry everything OSM has ([TILES.md](TILES.md)):
    - [x] what a tile consists of and where its number is held; the
          database raster `ED722.ras` (the tile of every 1 km cell), the
          `GR`/`LD` group records and `NACHBARN` decoded (Dec 3);
    - [x] a tile added to the disc: appended with a code that sorts last,
          so every tile keeps its number (`tile_add.add_empty_tile`, test
          disc `added-tile`: one tile without roads more, Dec 3);
    - [x] hardware test of `added-tile` (Dec 4, user): the unit boots and
          shows Luxembourg at the closest zoom. Accepts 2,906 tiles and a
          code outside every country. Routes, destination entry and POI
          search there not tried yet;
    - [x] the split itself (Dec 3, `tile_split.split`, test disc
          `luxembourg-split`): the parent's data as the new tile's
          template, the area divided along a cell line, new border node
          pairs at every level whose network uses the road,
          `ED722.ras`/`RASTERINFOS`/`NACHBARN`/`.ort` for both halves, the
          renumbering with a tile more. Luxembourg's main tile at full
          shape detail: 21 and 18 blocks, read back from the built image;
    - [x] the search data divided (Dec 3 morning): each half has its own
          street-name table (the names it has a road for, with their
          places), house-number records and POI table; a street in both
          halves is two entries that name each other, and the tiles around
          and the place index follow (`name_order`, `poi_table`,
          `tile_split.link_streets`; test disc `luxembourg-split`, image
          v2). `LOCAL POIS` has a writer now (text stream, anchors, search
          trees, record blocks, category index: 561 of 561 sampled tiles
          byte for byte). **Found on the way:** every tile built from OSM
          so far kept the POI search trees under the old place name IDs;
          fixed, and the test images with a tile from OSM built again
          (`monaco-osm-routing` v8, `luxembourg-osm-routing` v2, the home
          discs; [HARDWARE-TESTS.md](HARDWARE-TESTS.md));
    - [x] several tiles split in one build (Dec 3 afternoon,
          `tile_split.split_tiles`): Luxembourg with service roads and
          paved tracks needs 53 and 36 blocks for `LU00` and `LU02`; both
          are split (new tiles `ZZ00`, `ZZ01`: 26, 28, 17 and 18 blocks,
          `LU01` 7), 202 new border node pairs (image v5: 205), test disc `luxembourg-osm`
          (images v2 and v3);
    - [x] more than one split per tile (Dec 11, [TILES.md](TILES.md)
          "More pieces"): a half that does not fit is split again;
          Luxembourg with `LU00` in three pieces built and read back;
    - [ ] a tile split along something other than a straight cell line;
          hardware test;
  - [ ] (not needed for the first version with OSM data, Dec 6: every kept
        tile is rebuilt) roads that cross towards a tile that is not rebuilt end at the
        tile edge unless the original has a border node there (a new
        border node needs the neighbour laid out again);
  - [x] roads that cross between two rebuilt tiles (found on `czechia-osm`
        v3, Dec 4: motorway D35 ends on both sides of the `CZ15`/`CZ1D`
        edge, the D4 south of Praha likewise). Four causes, all in
        [XAC-WRITER.md](XAC-WRITER.md) (recipe steps 2 and 3, "One edge
        for two tiles"):
        - the two tiles cut a road apart: such ends pair too (`_pair_ends`);
        - each tile chose the road of a shared old border node on its own
          (137 of 3,339 pairs differed): decided once for both (`_agree`),
          and the tiles that had chosen otherwise are built again;
        - two tiles' areas were not each other's reverse (neighbours
          without a shared border node; points both tiles have): 688 road
          nodes were in two tiles, now none;
        - 451 old border nodes without a partner were taken as crossings
          and cut today's roads: left out.
        Czechia: 1,376 new border pairs (1,166 before), no main road ends
        at an edge with a Czech road across it (22 before). Image v4;
        image v5 with the final rules of the Luxembourg rebuild: 1,402;
  - [x] the LIT streets of a country with more than one block, and its
        GDB tiles on layers 0–4, from the roads the tiles were built with
        (Dec 3, `lit_update`, `gdb_country`, test disc `luxembourg-osm`):
        1,893 streets added to destination entry, 17,766 house numbers,
        157 map tiles; M3 has the details and what is left;
  - [x] the roads the first whole-country build left out (Dec 3
        afternoon): without service roads and tracks the rebuilt tiles
        held 3,127 km of local roads for the original's 5,416 km, which has
        paved farm roads and yard roads that OSM tags as tracks and service
        roads. With service roads (no parking aisles, no driveways) and
        paved tracks (`osm_tile.minor_roads`) they hold 6,410 km, 160,624
        links in five tiles;
  - [x] the class of a rebuilt road changed along its length where a piece
        had no old road under it, or a wrong one (Dec 3 evening,
        [ATTRIBUTES.md](ATTRIBUTES.md) "The network of a class is one
        piece"). Found: on the disc the links of class ≤ k are one
        connected network for every k, which is what the router's levels
        rely on; the rebuilt tiles had them in 44 to 151 pieces. Two rules
        restore it when a tile's links are prepared: a piece of a numbered
        road takes the class of the nearest piece of that road that has
        the disc's (`even_classes`), and every stray part of a class
        network is joined over a short gap or sinks to the class around it
        (`connect_classes`). Test disc `luxembourg-osm`, image v3; the
        Monaco and home discs built again with the rules (Dec 3 night:
        `monaco-osm-routing` v9 and the home discs);
  - [ ] hardware test.
- [x] **Border nodes of a tile from OSM** (Dec 2 night; a fault in every
      OSM routing tile built before): the old border nodes were matched
      only where the estimated tile edge happened to cut the road within
      25 m of them, which left half of them without a road (a Czech
      suburban tile: 61 of 120, with both motorway crossings). They now
      take the road through them, by the old road's direction
      ([XAC-WRITER.md](XAC-WRITER.md), recipe step 3): 114 of 120 there,
      all 87 in `LU02`. `report["border_joined"]` and
      `osm_xac.check_borders` show it for every build. The routing discs
      built before are replaced (`monaco-osm-routing` v7, the home discs).
- [x] **The general country step** (Dec 6, `ntg1/osm_country.py`,
      [COUNTRIES.md](COUNTRIES.md)): any of the disc's 38 countries by its
      code (`python3 -m ntg1 osm-countries ISO CZ,SK OUT`), with the
      Geofabrik extracts each needs, several countries built as one group,
      a tile split when it cannot fit (found from its link count right after
      the roads are read, or at its layout, then built again), the map over
      all of them and destination entry per country. The `luxembourg-osm`
      and `czechia-osm` kinds go through it. With `--regions`, chosen
      regions are kept in the same build (M6b).
- [x] **Car-test fixes** (Dec 7, approved by Tomas; first car test of
      `czechia-osm` v5, [HARDWARE-TESTS.md](HARDWARE-TESTS.md)). On master
      the same evening, on discs from `czechia-osm` v6 (Dec 10); tried
      parked on Dec 13: long routes and built-up fill work, the rest
      needs a drive:
  - [x] roundabouts keep their flag, and higher-level runs keep the
        one-way sense of their one-way pieces (`072fe6a`, `3189b87`,
        [ROUNDABOUTS.md](ROUNDABOUTS.md); `CACHE_VERSION` 5);
  - [x] no border slot names a node without links at its level
        (`osm_xac.clear_dead_slots`, `278fe08`, and the `dead slots` count
        of the read-back; [LONG-ROUTES.md](LONG-ROUTES.md));
  - [x] name trailers written from the links' blocks, so address guidance
        ends on a new street (`7147d3a`, [SNAPPING.md](SNAPPING.md));
  - [x] built-up fill (polygon `0x13`) from OSM residential land use on map
        layers 0–1 (`3de0219`, `3c252dc`, [AREAS.md](AREAS.md));
  - [ ] the car's position on a 2017 road next to a new street (fault 3):
        no cause found at the desk; look again after the v6 drive;
  - [x] the class networks can be driven both ways, over all tiles of a
        build (Dec 13–14, after the v6 car test: the Brno route avoided
        the D1; `attribute_encode.connect_directed`,
        `osm_xac.group_classes`, [LONG-ROUTES.md](LONG-ROUTES.md)). This
        closes the class-0 motorway breaks (Ostrava, D3) noted before;
  - [x] **new border pairs with slots at levels 2–4** (Dec 14): a road
        that crosses a tile edge where the 2017 disc has no border node
        existed there at level 1 only, so a long route left a new
        motorway before the edge (D11 at Hradec Králové in the original
        software). New pairs, and old pairs whose road changed, now get
        the levels their road is chosen for
        ([LONG-ROUTES.md](LONG-ROUTES.md), "A road that crosses a tile
        edge at a new place"; `czechia-osm` v8);
  - [ ] what the disc's levels 3 and 4 hold beyond the through routes of
        a group (the search with every crossing open drops a third of the
        original's own level 3; [XAC-ROUTING.md](XAC-ROUTING.md));
  - [ ] follow-ups: a road that reaches the country's border at a new
        place (no border node there: it ends at the border), whether the
        unit applies the one-way bits of generated links.
- [x] **A first multi-country region from OSM** (Dec 8–10, Benelux,
      `osm-regions … 1,2,3`, [COUNTRIES.md](COUNTRIES.md) "Results (Dec
      8–10)"): Belgium, the Netherlands and Luxembourg from OSM, 87 tiles,
      36 split once, levels 3 and 4 chosen per region. Faults it found,
      fixed on master: every oversized tile is found before the layout
      (`699b51a`), a split half without level 3 or 4 has no unit there
      (`9074da6`), unreadable house-number records (`f7fd877`), OSM names
      the disc cannot spell (`05c403d`), the place index of every region
      (`e9a5eb6`), street lists out of order on the disc (`a9c6507`,
      `be0d326`), countries updated one on another's LIT (`de8c403`), a
      full map tile at layer 4 (`269d855`). Hardware test open.
- [ ] Country, then Europe. Performance: streaming builds, local scratch disk
      for temporaries, keep only final images on the network drive.
  - [ ] **Progress in percent for every long-running task** (decided Dec 7,
        the first task on the build Mac; **done Dec 7 for the OSM build, its
        image and read-back**: `ntg1/progress.py`, [COUNTRIES.md](COUNTRIES.md)
        "Build time and memory"; the app shows it too (Dec 7): the build screen's
        percentage, time left and finish time, the running step's count, memory
        and every step come from `job.backend`, About lists this computer's
        measured speed, and the OSM panel's time estimate uses it; left: subset
        builds). A build of several countries
        runs for hours and today prints only stage lines. Every long task
        (the OSM build `osm-countries` / `osm-regions` /
        `osm_country.build`, the cutting of the extracts, subset builds,
        writing the image, the read-back checks) reports work done of the
        total, as a percentage and an estimate of the time left, on the
        CLI and through the app's progress hooks (M8 A0, the `ntg1app`
        meter). Each stage counts its own units (tiles, split lines, border
        searches, blocks, map tiles, LIT blocks, bytes written); the stages
        are weighted by their measured times ([COUNTRIES.md](COUNTRIES.md),
        "Build time and memory") and the weights refined from a run's own
        timings. Stages that resume from the build cache count as done.
  - [ ] **Restarts and memory** (seen on Benelux, Dec 8–10,
        [PERFORMANCE.md](PERFORMANCE.md)): the split lines were not cached
        (about 28 min on every restart; cached since Dec 11, and since
        Dec 12 every stage up to the map is: destination entry, the map,
        level 2 of split tiles), destination entry reached 33 GB
        on the 48 GB Mac Pro and swapped (23.7 GB on Dec 13), the map grew
        to 31 GB and swapped (stays near 21 GB since Dec 13), and the time estimate counts
        stages that come from the cache as if they ran (it showed 19 h for
        a 2 h 16 min Czech build and 28 h for a 4–5 h Benelux restart);
  - [x] Czechia measured (Dec 4, [CZECHIA.md](CZECHIA.md)): 66 tiles; two
        dense tiles built from OSM stay within 34 blocks (32 and 27), the
        whole country needs about 120–250 of the disc's 806 spare block
        numbers and 8–16 MB of its 29.7 MB free; destination entry has the
        layout `lit_update` writes. Found: a build in one process takes
        about a day (levels 3/4 over the group alone 6–8 h), Czech house
        numbers `1234/5` are read as the conscription number, and 1.41 M
        village addresses without a street are not used;
  - [x] Czechia from OSM (Dec 4, [CZECHIA.md](CZECHIA.md) "Results"): Czech
        address rules (orientation numbers, village addresses); a parallel
        build with a cache (Luxembourg the same byte for byte, the Czech
        level-3 search 51 min); 66 routing tiles (1,448 blocks, no split);
        map; destination entry (14,566 streets and 1.36 M house numbers
        added, the country's own list order, a block budget); test disc
        `czechia-osm` v2, read back in full. About 3 h 50 min from nothing.
        Image v3 (Dec 4): full destination-entry blocks hand records to
        their neighbours ([LIT.md](LIT.md)), so all 1.92 M house numbers
        are in (554 k were left out before). Open from it: new LIT block
        numbers for a country that outgrows the sum of its blocks, and the
        old house-number reader's nibble 5.
        Image v4 (Dec 5): roads cross between the country's tiles (the M6
        item "roads that cross between two rebuilt tiles"): routing, map
        and destination entry built again, 2 h 55 min with the extract
        already cut, read back in full. Image v5 (Dec 5): the same with
        the final edge rules (1,402 new border pairs), read back in full.
        Image v6 (Dec 10, build Mac): region 6 with Czechia from OSM and
        the car-test fixes, the rest of the region the original's,
        2 h 16 min from nothing, read back (9 manifest MD5s, 1,044
        members); no tile needed a split;
- [ ] ODbL attribution and share-alike obligations for distributed images
      ([ODBL.md](ODBL.md)):
  - [x] the notice `OSM_LICENSE.TXT` in the root of every disc from OSM
        (countries, what of them is from OSM, the extracts and the date of
        their data; `ntg1/odbl.py`, `IsoTemplate.add_file`), the app's
        result and About screens, the CLI's last line (Dec 11);
  - [ ] hardware test: `licence-file` (the unchanged V19 plus the notice);
  - [ ] share-alike and the offer of the OSM-derived data, if images are
        ever shared (they hold the original disc's content, so not now).

## M6b — Country selection and disc budget

Updated maps will probably be larger than the original, and most users don't
need all of Europe. The final tool lets the user **pick countries or areas**
and builds a disc that fits.
- [ ] Per-country size estimates, and a selector that shows the remaining
      capacity (single layer 4,700,372,992 B; dual layer only if shown to work
      in the unit).
- [x] GDB subset (desk, Dec 2, `ntg1/subset_gdb.py`): tiles of layers 0–1
      over ground owned only by left-out tiles (from `RASTERINFOS`) replaced
      with the native empty 8-byte tile; layer and cluster grid kept.
- [ ] Build subsets consistently: tile set, neighbour/boundary references
      (cut cleanly at the selection border), XAH directory/groups, global
      indexes (`.ort`, `.plz`, `.b`/`.v` levels) and the GDB display data, all
      restricted to the selection.
      - [x] **Region subsets** (Dec 2, `ntg1/subset.py`, CLI `regions` and
        `subset`, [SUBSETS.md](SUBSETS.md)): whole regions of the 16; removed
        tiles, `.b`/`.v`/`.poi` left out, global block numbers compacted in
        every holder, border slots into removed tiles emptied. Test disc
        `subset-west`.
      - [x] **Regions and countries from OSM in one build** (Dec 6,
        [COUNTRIES.md](COUNTRIES.md)): the kept regions are renumbered
        first (`subset.kept_members`), the countries are built on that
        numbering, so every block number of the left-out regions is free
        for their tiles, and the subset renumbers again from it
        (`subset.builder(base=…)`); map tiles the subset blanks stay blank,
        and the country lists are cut from the countries' new entry blocks.
      - [ ] Country selection inside a region (eastern Europe, UK/Ireland,
        Italy/Greece…): filter `.poi`, `.ort` and the region's `.b`/`.v`.
        After the first version with OSM data (decided Dec 6).
      - [x] Blank the GDB and cut the LIT country lists for removed
        countries (Dec 2, [SUBSETS.md](SUBSETS.md)); test disc
        `subset-west-v3`.
      - [ ] Shrink the LIT: drop left-out countries' blocks and POIs (needs
        the POI part rebuilt: spatial tree, category indexes, name links).
      - [ ] Rebuild `NACHBARN` and the FE/L3 groups if the unit needs it.
- [ ] Hardware test (user): the `subset-west`, `subset-west-v3` and
      `subset-east` discs
      ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)).
- [x] Early desk check: can the firmware cope with tiles **missing** from
      the disc? ([SUBSETS.md](SUBSETS.md), Dec 1): a missing XAC member is a
      logged load error that callers propagate, asserts only log, the GDB
      needs its full cluster grid but has native empty tiles, the LIT can't
      be cut yet. Test discs `missing-tile` / `missing-country` prepared.
- [ ] Hardware test (user): the two missing-tile discs
      ([HARDWARE-TESTS.md](HARDWARE-TESTS.md)).

## M6c — Optional content inside kept regions (planned Dec 4)

The user leaves out kinds of data, not only regions: POIs (all, none, or
chosen categories) first. Catalogue, measured sizes, rules and what is not
offered (ferries: the unit has its own route setting) are in
[APP.md](APP.md) §11. Most useful when OpenStreetMap data has to fit.
- [ ] Map-display point codes → POI categories (match names and positions
      against `LOCAL POIS`); identify polygon type `0x13` (the built-up area, Dec 7,
      [AREAS.md](AREAS.md)) and line
      categories `0x08` / `0x0c`.
- [ ] `LOCAL POIS` with no POIs left; filter of the 16 `GLOBAL POIS`
      members; `XAH` maxima checked.
- [ ] Map-display filter: drop elements by point code, polygon type or line
      category from layers 0–1 and re-encode the tiles; run time measured.
- [ ] Destination entry, stage 1: cut POI categories from the category
      directory and the per-town and per-country category items (hidden, not
      removed).
- [ ] `ntg1/content.py` (`catalogue`, `ContentPlan`, `poi_counts`,
      `estimate`), `subset.builder(content=)`, read-back checks, tests;
      default plan byte-identical to today's builder.
- [ ] Test discs `subset-west-nopoi` and `subset-west-essentials`; hardware
      test (user). Then app milestone A8 ([APP-PLAN.md](APP-PLAN.md)).
- [ ] Stage 2: shrink the LIT POI part (the open M6b item above); house
      numbers off; import settings of the OSM step (minor roads, ferry
      routes).
- [ ] Research, after the missing-tile disc was tried: transit-only regions
      (levels 2–4 without detailed tiles).

## M7 — POIs (parked)

Readers exist. Generation is deferred until the road map works. POI
categories can be mapped to OSM tags as part of the M4/M3 OSM matching;
POIs also appear as GDB point labels and in LIT blocks.

## M8 — End-user app

Wraps the `ntg1` builder; can be built in parallel with M3–M6.
**Designed Dec 2:** [APP.md](APP.md) (specification) and
[APP-PLAN.md](APP-PLAN.md) (implementation plan, milestones A0–A7). Version 1
is a region picker for the original map data (`ntg1/subset.py`); the
OpenStreetMap step joins when M5/M6 can generate whole regions. Options for
the content of kept regions (POIs and others) are planned in APP.md §11 and
wait for M6c.
- [x] **Version 1 implemented (Dec 6, `ntg1app/`)**: milestones A0–A7 of
      APP-PLAN.md. Open and verify a disc image (vendor MD5 manifest,
      supported release, software version), a region map drawn from the
      disc with a size meter, Advanced options, build with progress and
      cancel, checks, result screen; PyInstaller spec and a CI workflow for
      six targets (the workflow not run yet: needs a push). The app's build
      of regions 0,1,2,3,5,14 gives the same SHA-256 as `python3 -m ntg1
      subset`, also from the packaged macOS app (Dec 6: PyInstaller 6.22,
      Python 3.12, numpy 2.5; a 31 MB `.app`, built in 20 s).
- [x] **Whole regions from OpenStreetMap in the app** (Dec 6, APP.md §12,
      APP-PLAN A9): an experimental *Map data* choice; every country in the
      chosen regions rebuilt by `osm_country.build_regions` in a child
      process that cancels at once; the Geofabrik extracts downloaded on
      the user's click and checked against their MD5. Tried for region 3
      (Luxembourg); any other region is an attempt (hours, memory; region 6's
      Balkan countries built Dec 12 with new destination-entry blocks).
- [ ] Read the DVD in the app (raw drive read per OS); today the user makes
      an `.iso` first (help text in the app).
- [x] **One country inside a region** (Dec 14, APP.md §12.5) and **OSM
      only, whole Europe, own window** (Dec 21, APP.md §12.6): the user
      ticks countries; the rest of Europe keeps the original map, and
      regions are left out only to make room. Test releases 0.2.0
      (Dec 21) and 0.2.1 (Dec 22) on GitHub, packages for six targets,
      tested by hand on macOS and Windows x64; tester guide
      [TESTERS.md](TESTERS.md).
- [ ] A streaming build that runs on ordinary consumer hardware (an
      all-Europe build is large); the download manager exists (A9).
- [x] Burning guide (Dec 21: as an image, single-layer DVD-R, low speed,
      verify; a good burner and media; README, TESTERS.md and the app's
      Done step).
- [ ] Read-back check of a burned disc.
- [ ] Packaged builds run on each target (CI, done; windows-arm64 and
      Linux checked by CI only), signing and notarisation (not yet);
      ODbL attribution in the app and on the disc when OSM data is used
      (done Dec 11, [ODBL.md](ODBL.md)).

---

## Working rules

- The source ISOs are read-only. Write new images under `outputs/` and never
  overwrite an existing one.
- Heavy IO happens on the network drive. Read members by offset, never load
  whole ISOs into memory, and keep tests on small fixtures.
- Git on the share, when run from the Linux VM: freshly written files can
  read back stale or empty for a moment. The index got wiped once and a
  freshly written object showed as corrupt. Use a local index
  (`GIT_INDEX_FILE` outside the share) with plumbing (`write-tree`,
  `commit-tree`, `update-ref`), avoid `sed -i` (rename races) and avoid bulk
  `git rm`/`git commit` porcelain that can exceed the tool timeout. On the
  Mac itself, normal git is fine.
- One status doc ([STATUS.md](STATUS.md)), updated in place. Findings go into
  [FORMAT.md](FORMAT.md) or a focused topic doc, not into dated diaries.
- Use REA (Rizin backend for the raw SuperH firmware) for targeted questions.
  Example:
  `execute_rizin_command(path=…/B00306710.XBD.decoded.bin, asm_arch=sh,
  asm_bits=32, base_address=0x0c002000, command="e cfg.bigendian=true; b 256; pd 40 @ <addr>")`.
  Set the block size explicitly, because Rizin's 256-byte default truncates
  long listings.
