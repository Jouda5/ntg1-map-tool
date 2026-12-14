# NTG1 viewer (web)

Local Flask app on top of the `ntg1` package. You can:

- browse the ISO, its FLDB members, sections, bytes and strings
- verify MD5s and extract members
- view decoded road geometry, with neighbour tiles and an optional
  OpenStreetMap background
- browse street/locality names and POIs and the tile directory
- overlay the map-display database (`.gdb`: areas, roads as drawn on the
  head unit, labelled points) on any tile ("GDB display layer", layer 0–6)
- draw a route the original navigation software calculated in the simulator
  ("Show route": the path of a file written by `tools/sh/navbox.py --route
  FROM TO --links FILE` for the open disc; see tools/README.md). The line is
  drawn over whatever tile is open; zoom out to see all of it, the note beside
  the button lists the tiles it passes

## Run

```sh
python3 -m venv .venv && .venv/bin/pip install -e '.[viewer]'   # from the repo root
.venv/bin/python viewer/app.py                                  # http://127.0.0.1:5057
```

Paste the path to a verified ISO into "Open ISO". The first open hashes the
whole image against the vendor MD5 manifest, which is slow on the network
drive. Later opens of the unchanged file reuse the cached result
(`~/.cache/ntg1/verified.json`).

Variants with address queries: `viewer/address_app.py` (port 5059) and
`viewer/address_numeric_app.py` (port 5061).

`viewer/tests/*.mjs` are Node tests for `static/app.js`
(run from the repo root: `node --test viewer/tests/*.mjs`).
