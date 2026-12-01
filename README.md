# NTG1 Map Tool

Reverse-engineering the Mercedes-Benz **COMAND APS NTG1** navigation DVD
(Harman/Becker, NAVTEQ data) in order to build a new, updated map disc,
eventually from OpenStreetMap, that can be burned and used in NTG1 cars.

## Where we are (December 2026)

- **Reader: works.** It opens and verifies the disc and decodes road geometry,
  street, place and house-number names and POIs for all 5,810 map tiles, with
  a geographic projection.
- **Writer: prototype.** One edited image exists: a single Vatican street
  renamed, with member CRC and manifest MD5 regenerated. It has **not** been
  tested on a head unit yet.
- **Not started:** a general disc builder, the display database (`.gdb`,
  `.LIT`, about half the disc), and generating routing data for new roads.

Read [docs/STATUS.md](docs/STATUS.md) for the full assessment,
[docs/ROADMAP.md](docs/ROADMAP.md) for the plan and
[docs/FORMAT.md](docs/FORMAT.md) for the format overview.

## Layout

| Path | What |
|---|---|
| `webapp/ntg/` | Python reader/writer package (the reusable core) |
| `webapp/app.py` | Flask map viewer (`python3 app.py`, then open http://127.0.0.1:5057) |
| `work/` | Research scripts and tests from the previous agent. Being triaged (ROADMAP M0) |
| `explorer/` | Swift macOS viewer. **Scheduled for removal**; Python is the only maintained implementation |
| `docs/` | `STATUS.md`, `ROADMAP.md`, `FORMAT.md`; `archive/` holds the detailed research notes |
| `outputs/` | Generated artefacts (git-ignored): edited ISOs, decoded firmware, reports |
| `*.iso` | Source discs: `mbndvdca-entg1v19_valid.iso` (V19, ED722, Q2/2017) and `Comand.NTG1.V16.iso` (ED423). **Read-only** |

## Quick start

```sh
cd webapp
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python app.py          # viewer at http://127.0.0.1:5057
```

From Python:

```python
import sys; sys.path.insert(0, "webapp")
from ntg.core import Disc
from ntg.geometry import GeometryDecoder
from ntg.names import NameDecoder

disc = Disc("mbndvdca-entg1v19_valid.iso")   # verifies all vendor MD5s (slow on the network drive)
tile = next(m for m in disc.members if m.name == "ED722_MO00_1.xac")
geo = GeometryDecoder.decode(disc, tile)      # points, edges, POIs, house numbers
names = NameDecoder.decode(disc, tile)        # street / locality name tables
```

## Notes

- The project lives on a network drive. IO is slow, so read members by offset
  and keep tests on small extracted fixtures.
- Reverse engineering of the firmware uses the REA plugin's Rizin backend on
  the decompressed SuperH images in `outputs/software-unpack-v117/`; see
  ROADMAP "Working rules".
- Map data: NAVTEQ content on the source discs is proprietary. Use
  OpenStreetMap (ODbL) for new content. Google Maps terms don't allow this use.
- History up to the hand-over is in git; commit `94bd719` snapshots the
  previous agent's final state.
