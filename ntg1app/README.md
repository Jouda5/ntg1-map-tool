# ntg1app — NTG1 Disc Builder (developer notes)

The end-user app of ROADMAP M8: open the user's NTG1 Europe disc image, choose the
countries to rebuild from OpenStreetMap (the rest of Europe keeps the disc's map;
regions are left out only to make room), build the new disc image. Specification: [docs/APP.md](../docs/APP.md);
work order: [docs/APP-PLAN.md](../docs/APP-PLAN.md).

## Run from source

```bash
python3 -m ntg1app
```

It prints its address (`http://127.0.0.1:<port>/?t=<token>`) and opens its own window
(pywebview, `pip install pywebview`), or the default browser when there is no web view
(`--browser` asks for the browser). The window runs in a second process
(`--window URL`), so the server process never loads the GUI toolkit and can still fork
its build workers on macOS; closing the window quits the app unless a build runs.
`--check-window` says whether this install can show the window. For development: `python3 -m ntg1app --no-browser --stay --port 5080 --token dev`
and open `http://127.0.0.1:5080/?t=dev` (`--stay` keeps it running when the tab closes).
Needs Python 3.8 or newer and numpy.

## Layout

| File | Role |
|---|---|
| `__main__.py` | command line, single-instance lock (`app.lock`), opens the window process (or the browser) |
| `server.py` | HTTP server: token and Host checks, the route table, static files, quit rules |
| `service.py` | `Session`: the open disc, analysis, settings, estimates, output checks, starting jobs |
| `jobs.py` | `Job` / `JobRunner`: one background job, phases with weights, progress, cancel, log |
| `analysis.py` | disc profile, ownership cells (cached as `analysis-<fingerprint>.npz`), regions, preview raster, estimates, coverage |
| `pipeline.py` | the build job: `ntg1.subset.builder` → `DiscBuilder.write` → checks |
| `osm.py` | the OpenStreetMap build (docs/APP.md §12): plan, size estimate with the OSM growth, a child running `ntg1.osm_country.build` (forked, in its own process group; on Windows spawned, its tree ended with `taskkill /T`), progress lines → phases, cancel |
| `downloads.py` | Geofabrik extract downloads, checked against their MD5 |
| `fsbrowse.py` | folder listing, places, free space, "show in folder" |
| `pngio.py` | greyscale PNG writer |
| `errors.py` | `ApiError(code, status, …)`: the stable error codes of docs/APP.md §8 |
| `web/` | the UI: `index.html`, `css/app.css`, ES modules in `js/` (no build step, no dependencies) |
| `web/js/views/` | one module per step: `start`, `source` (Your disc), `regions` (Countries), `output` (Save as), `build`, `done` |
| `web/js/components/` | stepper, file browser, country map (`countrymap.js`), size meter, progress card, dialogs, OpenStreetMap panel (`osmpanel.js`) |
| `web/js/state.js` | pure UI logic (countries to rebuild, regions kept, painting the map, step after reload, request bodies) |

The UI talks to the backend only through the JSON API (docs/APP.md §6; plus
`POST /api/output/check` for the Save-as screen and `POST /api/cache/clear` for the
About panel). The backend returns error *codes*; all text is in `web/js/strings.en.js`.

## Adding a string

Add the key to `web/js/strings.en.js` under its screen and use `t("screen.key", {vars})`.
A missing key shows as `[screen.key]`. Error codes are looked up as `errors.<code>`.

## Tests

```bash
python3 -m unittest tests.test_app_jobs tests.test_app_server tests.test_app_pipeline tests.test_app_analysis tests.test_app_osm
```

```bash
node --test ntg1app/web/tests/*.test.mjs
```

`tests/test_app_analysis.py` needs the V19 image and either a cached analysis (open the
disc in the app once) or `NTG1_SLOW=1`. A full build is not part of the unit tests; the
acceptance builds are listed in docs/APP-PLAN.md A5 and A9. `tests/test_app_osm.py`
stands in a fake child for the OSM build and a local server for Geofabrik.

## Packaging

See [packaging/README.md](../packaging/README.md).
