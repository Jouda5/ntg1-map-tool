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
- plan routes with the original navigation software ("Route planner", below)

## Route planner

The row "Route planner" on the Map tab asks the navigation software of the open
disc for a route, as the head unit does, and draws what it calculates:

- start and destination: a town as `COUNTRY/TOWN` in the disc's spelling
  (`CZ/BRNO`; accents are dropped when the disc has the name without them), or
  a point as `latitude, longitude`. "◎ pick" and a click on the map fills in the
  point under the mouse; pick it on a road (the software refuses a point it
  cannot place on one). A town starts from the town's centre.
- "also on disc": the path of a second ISO (for example the original V19 disc).
  The same route is calculated there too and drawn as a yellow band under the
  open disc's line; the list of roads then says where the two routes run more
  than 250 m apart for at least 1 km.
- "Calculate". The first route on a disc starts the software in the simulator
  (about half a minute; the software is taken from that disc and stays in a
  temporary folder of the running viewer), then every route takes about a
  minute and a half, four at a time. The list shows each route's progress and
  then the software's length and number of road links (the roads of a long
  route take a few seconds more to find); click a route for its
  roads by name and to zoom to it, ↺ puts its places back into the fields, ✕
  drops it.

It needs macOS or Linux with a C compiler (the simulator is built when a box
starts; routes are calculated in forked copies of it) and runs the V19 software
only (`tools/sh/navbox.py`, tools/README.md); every disc this tool
builds carries that software unchanged. What the simulator does not have: a GPS
position (the route starts at the given place), the car's stored data, the map
screen.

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
(run from the repo root: `node --test viewer/tests/*.mjs`). The planner's
Python side is tested without firmware by `tests/test_route_planner.py`.
