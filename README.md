# NTG1 Map Tool

Reverse-engineering the Mercedes-Benz **COMAND APS NTG1** navigation DVD
(Harman/Becker, NAVTEQ data) in order to build a new, updated map disc,
eventually from OpenStreetMap, that can be burned and used in NTG1 cars.

> **Disclaimer: this project is fully vibe-coded.** The reverse engineering,
> the code, the tests and the documentation were made by AI coding agents
> working under the author's direction, not written by hand. Expect rough
> edges and bugs, read the code before you rely on it, and take the
> documents as working notes that are only as sure as the tests and car
> tests behind them.

> **Disclaimer: use at your own risk.** NTG1 Map Tool is still in
> development and bugs are expected. Everything you do with it (making,
> burning and using discs in your car) is at your own risk. Discs built
> with it are experimental: they can make the navigation system or the whole
> head unit restart and may give wrong directions. The tool is **not yet** a
> reliable replacement for the original Mercedes-Benz map DVD: keep your
> original disc and use it whenever you need navigation you can rely on.
> See [docs/LEGAL.md](docs/LEGAL.md) and [LICENSE](LICENSE) (no warranty).

## What you need

- **Your own original NTG1 Europe map DVD, version V19** (2017/2018,
  database `ED722`, navigation software 3067), as an image file (`.iso`).
  The app builds from V19 only, checks the image against the manufacturer's
  checksums and tells you when a disc is not supported.
  - **V16** (`ED423`) carries byte-identical navigation software, GPS and
    voice archives, so it is the oldest version that could become a source,
    but the builder does not read its map data yet. V17 and V18 have not been
    checked. V19 is the recommended source either way: the countries you do
    not rebuild keep its newer original map.
  - **Europe only.** Discs for other parts of the world (North America and
    others) have their own map releases. Supporting one needs someone who
    owns that disc to help: [open an issue](https://github.com/Jouda5/ntg1-map-tool/issues/new/choose)
    and test the builds in their car.
- **A car whose COMAND runs that DVD.** No particular head unit version is
  needed: the new disc carries the navigation software of the disc it was
  built from, unchanged, so a car that runs your original disc runs the new
  one.

**Every map gets its own disc identity.** The unit recognises a disc by its
database stamp and its archive IDs and keeps the map data it loaded across
a disc change while they stay the same. Early test discs kept V19's: the
unit took them for the disc before, reused its data and then could not read
the disc or restarted on the first routes. Every disc the app builds now
gets a new stamp and new IDs, derived from its map content, so a changed map
always gets a new identity (and the same map built again gets the same one,
which is safe because the data is the same). The build log shows the stamp
("database stamp …"). The new IDs are confirmed in the car (the disc
loads); the stamp's effect on the first routes is not yet, so keep step 4.3
below.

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
- **Windows:** the app is not signed yet (signing is planned once the
  repository is public), so Windows and browsers warn about it:
  - Your browser may call the download unsafe or uncommon. Keep it (Firefox:
    the download list → **Allow download**).
  - "Windows protected your PC" (SmartScreen): **More info** → **Run anyway**.
  - "Smart App Control blocked an app that may be unsafe" (Windows 11) has
    no Run anyway button. Turn it off: Windows Security → **App & browser
    control** → **Smart App Control settings** → **Off**. Recent Windows
    updates let you turn it back on later without reinstalling Windows.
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

**In short:** the tool reads the whole disc and can rebuild chosen countries
from OpenStreetMap while the rest of Europe keeps the original 2017/2018
map. The app does this from start to finish. Discs with a country from
OpenStreetMap load in a real car and guide short and long routes, but the
head unit still restarts now and then, and not every cause is known yet.

| Part | State |
|---|---|
| **Reading the disc** | Done. Opens and verifies the disc and decodes all three databases: routing (`.xac`: roads, names, house numbers, POIs), the map display (`.gdb`) and destination entry (`.LIT`). |
| **Writing a disc** | Done. Rebuilds archives and the ISO (layout, CRCs, manifest), round-trips the original byte for byte; a burned copy of the original loads in the car. |
| **Countries from OpenStreetMap** | Roads and routing (with the long-distance levels), the roads on the map and the streets and house numbers of destination entry. Built so far: Luxembourg, Belgium, the Netherlands, Monaco, Czechia, Germany, Poland, Albania, Bosnia and Herzegovina, Serbia and Montenegro, North Macedonia. |
| **In the car** | Only Czechia from OpenStreetMap so far (Dec 7–20): loads, shows the new streets, guides routes; resets now and then ([docs/HARDWARE-TESTS.md](docs/HARDWARE-TESTS.md)). Other countries are not tried in a car yet. |
| **The app** | macOS, Windows and Linux, in its own window. **Tested by hand on macOS (Apple silicon and Intel) and Windows x64**; the Windows ARM and Linux packages are built and checked by CI only. OpenStreetMap builds on Windows run one step at a time, so they are slower. Big countries need time and memory: Germany about 9 h and 16 GB ([docs/PERFORMANCE.md](docs/PERFORMANCE.md)). |

**Not done yet:** places, postcodes, POIs, map labels and map areas (other
than built-up areas) still come from the original disc; all of Europe from
OpenStreetMap does not fit a single-layer DVD (about 5.7 GB); and the discs
need more car tests.

More: [docs/STATUS.md](docs/STATUS.md) (full assessment),
[docs/ROADMAP.md](docs/ROADMAP.md) (plan), [docs/FORMAT.md](docs/FORMAT.md)
(format overview), [docs/COUNTRIES.md](docs/COUNTRIES.md) (countries from
OpenStreetMap).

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

## Contributing

Anyone can help, and every test brings the tool closer to a fully working
map generator:

- **Try it and report.** Build a disc for your country, try it in your car
  and tell us how it went, good or bad, with the
  [issue forms](https://github.com/Jouda5/ntg1-map-tool/issues/new/choose)
  (car test or build problem). The [tester guide](docs/TESTERS.md) lists
  what to check and what to note.
- **Open an issue** for a bug, a question, an idea or any other feedback.
- **Open a pull request** for a fix or a feature. Changes to `master` go
  through pull requests. Run the tests first
  (`python3 -m unittest discover -s tests -t .`), and never commit data
  from the original disc (members, dumps, decoded tiles) or built images
  ([docs/LEGAL.md](docs/LEGAL.md)).

Contributions are accepted under the project's licence (GPL-3.0-or-later).

## Licence

Copyright (C) 2026 the NTG1 Map Tool contributors.

This program is free software: you can redistribute it and/or modify it under
the terms of the GNU General Public License as published by the Free Software
Foundation, either version 3 of the License, or (at your option) any later
version. It is distributed WITHOUT ANY WARRANTY; see [LICENSE](LICENSE).

The licence covers this project's own code and documentation only. It grants
nothing for the original disc's map data or software, which you need from
your own disc and must not share ([docs/LEGAL.md](docs/LEGAL.md)).
