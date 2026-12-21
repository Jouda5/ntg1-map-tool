# NTG1 Map Tool

Reverse-engineering the Mercedes-Benz **COMAND APS NTG1** navigation DVD
(Harman/Becker, NAVTEQ data) in order to build a new, updated map disc,
eventually from OpenStreetMap, that can be burned and used in NTG1 cars.

> **Disclaimer: use at your own risk.** NTG1 Map Tool is still in
> development and bugs are expected. Everything you do with it (making,
> burning and using discs in your car) is at your own risk. Discs built
> with it are experimental: they can make the navigation system or the whole
> head unit restart and may give wrong directions. The tool is **not yet** a
> reliable replacement for the original Mercedes-Benz map DVD: keep your
> original disc and use it whenever you need navigation you can rely on.
> See [docs/LEGAL.md](docs/LEGAL.md) and [LICENSE](LICENSE) (no warranty).

## Making a disc with the app: the short version

The **NTG1 Disc Builder** app makes a new disc image from an image of your
own original DVD. The full walk-through, with the checks to do in the car
and how to report, is the [tester guide](docs/TESTERS.md).

**1. Start the app.** Download the package for your system from
[Releases](https://github.com/Jouda5/ntg1-map-tool/releases) and unpack it.
The packages are not signed yet, so the system blocks the first start:

- **macOS** ("Apple could not verify “NTG1 Disc Builder” is free of
  malware"): click **Done**, open **System Settings → Privacy & Security**,
  scroll to *Security* and click **Open Anyway** next to "NTG1 Disc Builder
  was blocked", then confirm with your password (the button shows for about
  an hour after the blocked start). Or once, in Terminal:

  ```sh
  xattr -dr com.apple.quarantine "/path/to/NTG1 Disc Builder.app"
  ```

  On macOS 14 and older: right-click (or Control-click) the app → **Open**.
- **Windows** ("Windows protected your PC"): **More info** → **Run anyway**.
- **Linux:** run `NTG1 Disc Builder` from the unpacked folder
  (`chmod +x` it if the archive lost the flag).

From source instead: `python3 -m ntg1app` (Python 3.10+, numpy, and
pywebview for the app's own window).

**2. Build.** Choose your disc image, tick the countries to rebuild from
OpenStreetMap, download their extracts, choose where to save, build.

**3. Burn.**

- Burn the file **as an image** (not as a file on a data disc) to a
  **single-layer DVD-R** (or DVD+R with book type DVD-ROM), at a **low
  speed**, and let the software verify it.
- **The burner matters.** Discs burned in cheap portable (slim USB) drives
  gave trouble in our tests; an old, reliable full-size 5.25" desktop drive
  (a Hitachi-LG) burned discs that work.
- **So do the discs.** Use good-quality blank DVDs: Verbatim discs have
  worked well in our tests. Cheap no-name media are more likely to give
  read errors in the car's drive.

**4. The first time in the car.**

1. **Before you insert the disc**, write down the destinations saved in the
   unit (destination memory, last destinations, home address) and delete
   them. They point at roads of the old map. Nobody has tried yet what an
   old saved destination does on a new disc; this is a precaution.
2. Keep the engine running (or the battery on a charger). Insert the disc
   and wait for the **"loading navigation data"** screen. If the unit says
   it can't read the DVD, eject it and put your original back.
3. **Make the first route a long one (over 100 km)**, while parked. The unit
   keeps map data from the previous disc in memory across a disc change; on
   test discs the first short routes made it restart until a long route had
   loaded fresh data, and after that every route worked. Do the same when
   you go back to your original disc.
4. If the navigation or the whole head unit restarts: so far it has always
   come back by itself. Note what you did just before and
   [report it](https://github.com/Jouda5/ntg1-map-tool/issues/new/choose).
   Keep your original DVD in the car.

## Where we are (December 2026)

- **Reader: works.** It opens and verifies the disc and decodes road geometry,
  street, place and house-number names and POIs for all 5,810 map tiles, with
  a geographic projection. It also checks member CRCs and decompresses the
  navigation firmware.
- **Writer:** a general disc builder rebuilds archives and the ISO with
  changed members. It handles new layout, member CRCs and manifest MD5s,
  round-trips V19 and V16 byte-identically, and generates the hardware test
  discs. **First results on the head unit (Dec 4,
  [docs/HARDWARE-TESTS.md](docs/HARDWARE-TESTS.md)):** a burned copy of the
  original loads, a disc with one tile more boots and shows the map, and a
  disc with a street renamed in the destination-entry (LIT) and map (GDB)
  databases shows the new name in both. **First disc with roads from OSM in
  the car (Dec 7):** `czechia-osm` v5 loads, draws the new streets and
  guides a short route; its six faults (roundabout, long routes, snapping to
  2017 roads, no built-up area) were fixed on master the same evening.
  Later discs (v6 Dec 13, v7b Dec 14 and Dec 20) calculate and guide short
  and long routes; the head unit still resets now and then, and not every
  cause is known yet ([docs/HARDWARE-TESTS.md](docs/HARDWARE-TESTS.md)).
- **Map-display database (`.gdb`, 30 % of the disc): decoded for reading**
  (`ntg1/gdb.py`, `python3 -m ntg1 gdb`), shown as an overlay in the viewer.
  Its roads lie exactly on the XAC links.
- **Destination-entry database (`.LIT`, 17 %): decoded for reading**
  (`ntg1/lit_records.py`, `python3 -m ntg1 lit`): it carries its own record
  schema; countries, towns, streets, house numbers and POIs decode
  ([docs/LIT.md](docs/LIT.md)).
- **GDB and LIT writers** re-encode the original files exactly and can
  rename streets and labels (test discs `rename-lit`, `rename-all`).
- **Link attributes** (one-way, speed, class, ramp, roundabout, tunnel…)
  identified by matching to OpenStreetMap ([docs/ATTRIBUTES.md](docs/ATTRIBUTES.md));
  `ntg1/osm_pbf.py` reads OSM extracts.
- **Road model** ([docs/MODEL.md](docs/MODEL.md)): filled from the disc or
  from OSM, with a comparison (`python3 -m ntg1 model`).
- **Routing records** ([docs/XAC-ROUTING.md](docs/XAC-ROUTING.md)): the
  shortcut and junction records of the routing tiles are understood and
  generated from a road graph (`python3 -m ntg1 local-records`).
- **A small country from OpenStreetMap** (Luxembourg, Dec 3): its routing
  tiles with their long-distance levels (the street network, service roads
  and paved tracks; two of the three tiles split in two for them), the
  road lines of the map on five zoom layers and the streets and house
  numbers of destination entry are generated from one OSM extract and
  read back from the built image (test disc `luxembourg-osm`;
  [docs/XAC-WRITER.md](docs/XAC-WRITER.md), [docs/GDB-LIT.md](docs/GDB-LIT.md),
  [docs/LIT.md](docs/LIT.md)).
- **A large country from OpenStreetMap** (Czechia, Dec 4,
  [docs/CZECHIA.md](docs/CZECHIA.md)): 66 routing tiles built in parallel
  worker processes with a cache, the map on five zoom layers, and
  destination entry with 15,000 new streets and 1.9 M house numbers (full
  blocks hand records to their neighbours); about four hours from nothing
  (test disc `czechia-osm`). Tiles built together decide their shared
  edge once for both, so roads cross between them (image v5, Dec 5).
- **Any country by its code** (Dec 6, [docs/COUNTRIES.md](docs/COUNTRIES.md)):
  `python3 -m ntg1 osm-countries ISO CZ OUT.iso` builds the disc's
  countries from their Geofabrik extracts, splits the tiles that need it,
  and with `--regions` keeps only chosen regions in the same build.
- **Whole regions from OpenStreetMap** (Dec 10, build Mac): Benelux
  (regions 1–3, all three countries from OSM, 87 tiles of which 36 are
  split, 123 in all) and Czechia v6 (region 6, Czechia from OSM) are built
  and read back; Czechia takes 2 h 16 min from nothing
  ([docs/COUNTRIES.md](docs/COUNTRIES.md), "Results",
  [docs/PERFORMANCE.md](docs/PERFORMANCE.md)).
- **Big countries from OpenStreetMap** (Dec 18–19, build Mac): Germany
  (4.9 GB extract, 307 tiles, 497 after the splits) and Poland (2.4 GB,
  108 tiles, 149 after the splits) are built from OSM, and both fit the
  memory of a 16 GB computer (checked as one: Germany at most 12.3 GB with
  all its processes, Poland about 8 GB). From nothing on the Mac Pro,
  Germany takes 8 h 41 min and a work folder of 24.1 GB, Poland 3 h 30 min
  and 7.7 GB. The app now
  asks for working space of about 6 times the extracts and memory of
  max(8 GB, 6 GB + 2 × the extracts) ([docs/PERFORMANCE.md](docs/PERFORMANCE.md),
  "Germany and Poland"). Not yet tried on the unit.
- **Windows** (Dec 14): OSM builds run on Windows too, one step after
  another (no `fork`), so they are slower; the image is the same byte for
  byte. Not yet tried on a real Windows PC with a disc.
- **Open:** places, postcodes, POIs, labels and map areas other than
  built-up areas from OSM, all of Europe in one build, and more car tests
  of the discs from OSM (the head-unit resets on v7b).

Read [docs/STATUS.md](docs/STATUS.md) for the full assessment,
[docs/ROADMAP.md](docs/ROADMAP.md) for the plan and
[docs/FORMAT.md](docs/FORMAT.md) for the format overview.

## Layout

| Path | What |
|---|---|
| `ntg1/` | Python package: readers, integrity (`fldb_crc`), firmware unpacker, writer prototypes, CLI (`python3 -m ntg1`) |
| `ntg1app/` | **NTG1 Disc Builder**, the end-user app: a local web UI that turns the user's disc image into a smaller one with chosen regions ([ntg1app/README.md](ntg1app/README.md), [docs/APP.md](docs/APP.md)) |
| `packaging/` | PyInstaller spec and notes for double-click builds of the app; CI in `.github/workflows/app-build.yml` |
| `viewer/` | Flask map viewer on top of `ntg1` ([viewer/README.md](viewer/README.md)) |
| `tests/` | Unit/regression tests (stdlib `unittest`, pytest-compatible); real-data tests read members from the ISO and cache them in `tests/fixtures/` (git-ignored) |
| `legacy/repacker/` | The previous agent's byte-exact member repacker and the fixed rename-ISO writer. Reference for the M2 disc builder, not for extension |
| `tools/sh/` | Small SuperH interpreter for running single firmware routines; `shdis.py` compact disassembly/function map for reading; `fwindex.py` function table, callers and references |
| `docs/` | `STATUS.md`, `ROADMAP.md`, `FORMAT.md`; `archive/` holds the detailed research notes |
| `outputs/` | Generated artefacts (git-ignored): the edited ISO, decoded firmware, old research reports |
| `*.iso` | Source discs: `mbndvdca-entg1v19_valid.iso` (V19, ED722, Q2/2017) and `Comand.NTG1.V16.iso` (ED423). **Read-only** |

## Quick start

Python ≥ 3.10; the package itself needs only the standard library.

```sh
python3 -m ntg1 info mbndvdca-entg1v19_valid.iso            # archives and member counts
python3 -m ntg1 ls mbndvdca-entg1v19_valid.iso 'ED722_MO*'  # members, offsets, stored CRCs
python3 -m ntg1 sections mbndvdca-entg1v19_valid.iso ED722_MO00_1.xac
python3 -m ntg1 decode mbndvdca-entg1v19_valid.iso ED722_MO00_1.xac
python3 -m ntg1 crc mbndvdca-entg1v19_valid.iso 'ED722_*'   # recompute member CRCs
python3 -m ntg1 verify mbndvdca-entg1v19_valid.iso          # full vendor-MD5 check (cached)
python3 -m ntg1 firmware mbndvdca-entg1v19_valid.iso /tmp/fw # decompressed SuperH images
python3 -m ntg1 roundtrip mbndvdca-entg1v19_valid.iso       # rebuild all archives, compare (~80 s)
python3 -m ntg1 build mbndvdca-entg1v19_valid.iso outputs/new.iso --replace ED722_VA01_1.xac=member.bin
python3 -m ntg1 testdisc mbndvdca-entg1v19_valid.iso rename outputs/test-rename.iso
python3 -m ntg1 gdb mbndvdca-entg1v19_valid.iso at 7.4246 43.7384   # map-display tiles at Monaco
python3 -m ntg1 lit mbndvdca-entg1v19_valid.iso country MONACO MONACO  # streets and house numbers
python3 -m ntg1 osm-match mbndvdca-entg1v19_valid.iso monaco-latest.osm.pbf ED722_MO00_1.xac  # attribute bits vs OSM

python3 -m unittest discover -s tests -t .                  # or: pytest
```

From Python:

```python
from ntg1.core import Disc
from ntg1.geometry import GeometryDecoder
from ntg1.names import NameDecoder

disc = Disc("mbndvdca-entg1v19_valid.iso")    # verifies vendor MD5s (cached after the first run)
tile = next(m for m in disc.members if m.name == "ED722_MO00_1.xac")
geo = GeometryDecoder.decode(disc, tile)       # points, edges, POIs, house numbers
names = NameDecoder.decode(disc, tile)         # street / locality name tables
```

Viewer: `pip install -e '.[viewer]'`, then `python3 viewer/app.py` → http://127.0.0.1:5057.

End-user app (needs numpy; pywebview for its own window): `python3 -m ntg1app` opens
the NTG1 Disc Builder in its own window (in the browser when the system has no web
view for it): choose the disc image and the countries to rebuild from OpenStreetMap,
where to save, and it builds and checks the new image. The rest of Europe keeps the
disc's own map; regions are left out only when the disc would not fit
([ntg1app/README.md](ntg1app/README.md), [docs/APP.md](docs/APP.md) §12).
**Testers:** [docs/TESTERS.md](docs/TESTERS.md) covers the image of your DVD, the app,
burning, the checks in the car and how to report.

## Notes

- The project lives on a network drive. IO is slow, so read members by offset
  and keep tests on cached fixtures. Git on this share is fragile when used
  from the Linux VM: avoid `sed -i` (rename races) and bulk porcelain
  commands; see ROADMAP "Working rules".
- Reverse engineering of the firmware uses the REA plugin's Rizin backend on
  the decompressed SuperH images (`python3 -m ntg1 firmware …`).
- Map data: NAVTEQ content on the source discs is proprietary. Never commit
  extracted members. Use OpenStreetMap (ODbL) for new content.
- Legal: work only from your own original disc and never share built images;
  see [docs/LEGAL.md](docs/LEGAL.md) and [LICENSE](LICENSE).
- History up to the hand-over is in git, including the removed Swift app. The
  previous agent's `work/` research tree was taken out of the history on
  Dec 14 before the repository went public, because it held data decoded
  from the disc ([docs/LEGAL.md](docs/LEGAL.md)).

## Licence

Copyright (C) 2026 the NTG1 Map Tool contributors.

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version. It is distributed WITHOUT ANY WARRANTY; see [LICENSE](LICENSE).

The licence covers this project's own code and documentation only. It grants
nothing for the original disc's map data or software, which you need from
your own disc and must not share ([docs/LEGAL.md](docs/LEGAL.md)).
