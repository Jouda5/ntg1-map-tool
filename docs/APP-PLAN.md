# NTG1 Disc Builder: implementation plan

December 2, 2026. This is the work order for building the app specified in
[APP.md](APP.md). Read APP.md first: it says *what* to build and why; this
file says *how*, in which order, and how to tell that each step is done.
It is written to be executed milestone by milestone by an agent that has not
seen the design discussion.

## 0. Rules for whoever implements this

1. Read `CLAUDE.md` (the repo is on a slow network share: edit files with a
   Python read-modify-write, never `sed -i`; commit with the plumbing recipe;
   never `git add -A`; the source ISOs are read-only; new images go under
   `outputs/` with new names; NAVTEQ data is never committed).
2. **Do not re-implement or change format logic.** The app calls `ntg1`.
   Milestone A0 lists the only changes allowed in `ntg1`, and each must keep
   every existing test green and every output byte-identical. If a step
   seems to need anything else in `ntg1` (new format knowledge, reverse
   engineering, a different result), **stop and ask the user**.
3. `ntg1app` must run on **Python 3.8** (the `python3` on the developer
   machine): `from __future__ import annotations` in every module; no
   `match`; no `X | Y` or `list[int]` evaluated at runtime; no
   `str.removeprefix`, `dict | dict`, parenthesised `with`.
4. No new third-party Python packages besides `numpy` (already used). No
   JavaScript packages, no build step, nothing loaded from the network.
5. Tests: Python with stdlib `unittest` under `tests/` (`python3 -m unittest
   discover -s tests -t .`; tests that need the ISO use
   `tests.support.require_iso()` and are skipped without it); JavaScript with
   `node --test ntg1app/web/tests/*.mjs`.
6. Run the app for checking with the Browser pane, not a shell: add this to
   `.claude/launch.json` and use `preview_start`:
   `{"name": "ntg1app", "runtimeExecutable": "python3", "runtimeArgs":
   ["-m", "ntg1app", "--no-browser", "--port", "5080", "--token", "dev"],
   "port": 5080}`. Open `http://127.0.0.1:5080/?t=dev`. (Dec 6: the preview
   launcher cannot start a process inside the network share; run
   `python3 -m ntg1app --no-browser --stay --port 5080 --token dev` from the
   shell in the background and use the attach-only entry `ntg1app-attach`
   of `.claude/launch.json`. `--stay` keeps the server up when the tab
   closes.)
7. Test images are written to `outputs/app-test-<what>.iso`. Never overwrite;
   pick a new name each time.
8. One commit per milestone, after its acceptance list passes. Update
   `docs/ROADMAP.md` M8 and `README.md` (layout table, quick start) when a
   milestone changes what exists.
9. The cache folder (`~/.cache/ntg1`) holds data derived from the user's
   disc. Tests that write there must use a temporary `NTG1_CACHE_DIR`.

## 1. Facts measured on the V19 image (use them in tests)

Source: `mbndvdca-entg1v19_valid.iso`, 4,670,652,416 bytes, 5,955 members,
2,905 tiles, 16 regions, 38 countries, total 64,729 vector blocks.

| Selection `{0,1,2,3,5,14}` (France, Benelux, Switzerland, Germany) | Value |
|---|---|
| Tiles kept / blocks kept | 941 / 22,340 |
| Countries kept | `AN BE CH DE FR LI LU MO NL` (9), 29 cut, 1,147 names left in the LIT lists |
| GDB tiles blanked, layer 0 / layer 1 | 46,937 / 6,717 |
| GDB bytes in blanked tiles, layer 0 / layer 1 | 672,564,830 / 83,603,366 |
| Image size, defaults | 2,400,593,920 |
| SHA-256, defaults | `2011cd32e5deba6d11033bec7f7362364c9295e75f49357248b8d2f02c08c793` |
| Image size with `gdb=False, lit=False` | 3,156,326,400 |
| SHA-256 with `gdb=False, lit=False` (expected) | `b820ca090ea427bd2d0e5ee4559e8e59a09b632ffc08433d5ea71e1fd85b11fe` |
| Size estimate (§A0.3), defaults / without GDB cut | 2,401,925,120 / 3,157,663,744 |
| Size estimate, all 16 regions | 4,670,652,416 (exact) |

Builds are deterministic: the same selection and options give the same
bytes (checked: a second build reproduced the SHA-256 above).

| Analysis | Value |
|---|---|
| Tiles that own ground / cells | 2,871 / 6,607,552 |
| Tiles with an empty raster (0 × 0 grid) | 34, among them `VA00`, `VA01`: **the Vatican has no cell of its own** |
| Grid (1 km cells) rows × columns | 5,053 × 5,927 |
| Preview image (4 km pixels) | 1,481 × 1,263, PNG about 16 KB |
| Countries with at least one pixel | 37 of 38 |
| Cells cache file | about 1 MB |

| Timing (Apple-silicon Mac, image on a network share; local disks are faster) | Value |
|---|---|
| Read all rasters (once per disc) | 80–180 s |
| Ownership tables for a selection, from cached cells | 1.1 s |
| Scan GDB tiles for a selection | 0.8 s (7 s the first time) |
| Build: prepare road data, map display, destination entry | 331 s |
| Build: write and hash 2.4 GB | 118 s |
| Peak memory of a build | 2.85 GB |

## 2. Files to create

```
ntg1app/
  __init__.py          __version__ = "0.1.0"
  __main__.py          command line, start, open browser
  paths.py             cache folder, settings file, lock file
  jobs.py              Job, JobRunner, JobCancelled
  analysis.py          profile, fingerprint, cells cache, regions, preview, estimate
  pipeline.py          the build job
  service.py           Session: what the API exposes, without HTTP
  fsbrowse.py          folder listing, roots, free space, reveal
  pngio.py             minimal PNG writer
  server.py            HTTP server, router, token, static files
  web/
    index.html
    css/app.css
    js/main.js         boot, polling, render loop
    js/api.js          fetch wrapper (token, errors)
    js/state.js        the UI state and pure helpers (tested in Node)
    js/dom.js          h(tag, props, ...children)
    js/i18n.js         t(key, vars)
    js/strings.en.js   all user-visible text, country names
    js/format.js       bytes, durations, file names (tested in Node)
    js/views/start.js  source.js  regions.js  output.js  build.js  done.js
    js/components/stepper.js  filebrowser.js  regionmap.js  meter.js  progress.js
    tests/*.mjs
tests/test_app_*.py
packaging/ntg1app.spec, packaging/README.md
.github/workflows/app-build.yml
```

`pyproject.toml`: `packages = ["ntg1", "ntg1app"]`; `[tool.setuptools.package-data]
ntg1app = ["web/**/*"]`; `[project.optional-dependencies] app = ["numpy>=1.24"]`;
`[project.scripts] ntg1-disc-builder = "ntg1app.__main__:main"`.

## A0. Backend additions in `ntg1` (do this first)

Additive only. After each change run the full suite; nothing may change.

### A0.1 Progress and cancel hooks

A progress callback is `progress(done: int, total: int, detail: str = "")`.
It may raise any exception to cancel; the function must let it propagate.

- `core.Disc.md5(item, progress=None)` and
  `Disc.verify_full_integrity(use_cache=True, progress=None)`: report bytes
  hashed over all payload files (`total` = sum of payload sizes), `detail` =
  the file name. Cache hits call `progress(total, total)` once.
- `build.DiscBuilder.write(path, keep_trailing=True, progress=None)`:
  report bytes written of `total`. The existing `except BaseException`
  already removes the `.partial` file.
- `subset.builder(disc, keep_regions, progress=None, gdb=True, lit=True,
  cells=None)`: **new callback shape** `progress(phase, done, total,
  detail)` with `phase` in `"xac"`, `"gdb"`, `"lit"`. `xac`: one call per
  rewritten member (`detail` = member name). Update the one caller,
  `ntg1/__main__.py` (`subset` command).
- `subset_gdb.cut(disc, table, keep_tiles, gdb=None, cells=None,
  progress=None)`: when `cells` is `None` it reads them (progress over
  tiles), then reports bytes of the new GDB as `build_gdb` yields chunks.
- `subset.check(view, tiles, table=None, progress=None)`: one call per tile.

Tests (`tests/test_progress_hooks.py`): each callback is called with
non-decreasing `done ≤ total` and ends at `done == total`; a callback that
raises stops `DiscBuilder.write` and leaves neither the file nor
`.partial` (use the `copy` test disc builder from `ntg1.testdiscs` writing
to a temp folder, and raise after the first call).

### A0.2 Ownership in two steps (`ntg1/subset_gdb.py`)

```python
def raster_cells(disc, table, gdb, tiles=None, progress=None) -> dict:
    """{tile number: (gx, gy)}: int32 arrays of the grid cells (1 km, origin at the GDB's
    lower-left corner) a detailed tile owns. Tiles with an empty raster are left out."""

def ownership_from_cells(cells: dict, keep_tiles: set, gdb) -> tuple:
    """(kept, removed) summed-area tables, exactly as ownership() builds them."""

def ownership(disc, table, keep_tiles, gdb, tiles=None):      # unchanged signature
    return ownership_from_cells(raster_cells(disc, table, gdb, tiles), keep_tiles, gdb)

def save_cells(path: str, cells: dict) -> None      # np.savez_compressed: tiles, counts, gx, gy (int16)
def load_cells(path: str) -> dict
```

Reference implementation (validated: it gives the same 53,654 blanked tile
keys as the current `ownership()` for the selection in §1):

```python
def raster_cells(disc, table, gdb, tiles=None, progress=None):
    import numpy as np
    from . import rasterinfos as ri
    h = gdb.header
    cols = (h.max_x - h.min_x) // CELL + 3
    rows = (h.max_y - h.min_y) // CELL + 3
    members = {m.name: m for m in disc.members}
    out, n = {}, len(table.codes)
    for t, code in enumerate(table.codes):
        if progress:
            progress(t, n, code)
        if tiles is not None and t not in tiles:
            continue
        m = members.get("ED722_%s_1.xac" % code)
        sec = m and next((s for s in disc.inspect(m).sections if s.name == "RASTERINFOS"), None)
        if sec is None:
            continue
        r = ri.decode(disc.read(m.offset + sec.offset + 20, sec.size - 20))
        if not r.owned:
            continue
        c = np.array(sorted(r.owned), dtype=np.int64)
        gx = (r.box[0] + CELL * c[:, 0] - h.min_x) // CELL
        gy = (r.box[1] + CELL * c[:, 1] - h.min_y) // CELL
        ok = (gx >= 0) & (gy >= 0) & (gx + 1 < cols) & (gy + 1 < rows)
        out[t] = (gx[ok].astype(np.int32), gy[ok].astype(np.int32))
    if progress:
        progress(n, n, "")
    return out

def ownership_from_cells(cells, keep_tiles, gdb):
    import numpy as np
    h = gdb.header
    cols = (h.max_x - h.min_x) // CELL + 3
    rows = (h.max_y - h.min_y) // CELL + 3
    grids = {True: np.zeros((rows, cols), dtype=bool), False: np.zeros((rows, cols), dtype=bool)}
    for t, (gx, gy) in cells.items():
        g = grids[t in keep_tiles]
        for dx in (0, 1):
            for dy in (0, 1):
                g[gy + dy, gx + dx] = True
    ...   # the MARGIN widening and sat() exactly as in ownership() today
```

`load_cells` pitfall: an `NpzFile` decompresses an array **every time it is
indexed**. Read each array once (`gx = z["gx"]`) before slicing per tile
(slicing inside the loop took 28 s instead of 0.1 s).

Tests: `ownership()` and `ownership_from_cells(raster_cells())` give equal
tables for the Luxembourg window of `tests/test_subset_cuts.py`;
`save_cells`/`load_cells` round-trip; the existing subset tests stay green.

### A0.3 Size estimate (`ntg1/subset.py`)

```python
def estimate_size(disc, subset: Subset, gdb_report=None, keep_trailing=True) -> int:
    """Image size for this selection from member sizes alone. ``gdb_report`` is the report
    of subset_gdb.blank_tiles (None: the GDB is kept). The .b containers are counted at their
    old size, so the result is up to about 2 MB high."""
```

Reference implementation (validated against the three sizes in §1):

```python
    from . import fldb
    from .iso import IsoTemplate
    _, remove = subset.member_plan(disc)
    remove = set(remove)
    by_parent = {}
    for m in disc.members:
        by_parent.setdefault(m.parent, []).append(m)
    sizes = {}
    for c in disc.containers:
        ms = by_parent.get(c.name, [])
        has_gdb = gdb_report is not None and any(m.name == GDB_MEMBER for m in ms)
        if not has_gdb and not any(m.name in remove for m in ms):
            continue
        kept = [m for m in ms if m.name not in remove]
        total = fldb.align(fldb.TABLE_OFFSET + fldb.RECORD_SIZE * len(kept))
        for m in kept:
            size = m.size
            if has_gdb and m.name == GDB_MEMBER:
                size -= sum(v["bytes"] - 8 * v["tiles blanked"] for v in gdb_report.values())
            total += fldb.align(size)
        sizes[c.name] = total
    return IsoTemplate(disc.read, disc.size).build(sizes, keep_trailing)[2]
```

Test: the three estimates of §1 (exact values; and within 0.1 % of the real
image sizes).

### A0.4 Disc profile (`ntg1/subset.py`)

```python
def supported(disc) -> tuple:
    """(True, "") when the subset builder can handle this disc, else (False, reason code):
    "not_ntg1" (no FLDB map archives), "unsupported_disc" (not ED722 or an unexpected
    table)."""
```

Supported means: members `ED722.xah`, `ED722_4.b`, `GDB_MEMBER`,
`LIT_MEMBER` exist and `tile_table(disc)` succeeds with 16 regions. Check
the member names **before** calling `tile_table`: on the V16 disc (its
table is `ED423.xah`) `tile_table` raises a bare `StopIteration`. Test:
V19 → `(True, "")`; `Comand.NTG1.V16.iso` (if present) →
`(False, "unsupported_disc")`.

### A0.5 Documentation fix-up

Update `docs/SUBSETS.md` (API names) and the CLI help if the signature
change shows there.

**Acceptance A0:** full suite green; `python3 -m ntg1 subset
mbndvdca-entg1v19_valid.iso outputs/app-test-a0.iso 0,1,2,3,5,14` prints
SHA-256 `2011cd32…08c793`.

## A1. Skeleton: process, server, jobs, file browser

### `paths.py`
- `cache_dir()` → `$NTG1_CACHE_DIR` or `~/.cache/ntg1` (create on demand).
- `load_settings()` / `save_settings(d)` → `app-settings.json`, atomic write
  (`.tmp` + `os.replace`); unreadable file → defaults.

### `jobs.py`

```python
class JobCancelled(Exception): pass

class Job:
    # id, kind, state ("running" | "done" | "error" | "cancelled"), phases [(key, label_key, weight)],
    # phase_index, done, total, message, log (collections.deque(maxlen=200)), result, error,
    # started, finished; _cancel = threading.Event(); _lock
    def set_phase(self, key): ...
    def progress(self, done, total, detail=""):   # raises JobCancelled when cancel was asked
    def log_line(self, text): ...
    def fraction(self) -> float:                   # weights of finished phases + weight * done/total
    def to_json(self) -> dict                      # the shape in APP.md §6.6; eta from elapsed/fraction

class JobRunner:
    def start(self, kind, phases, fn) -> Job       # fn(job) runs in a daemon thread; ValueError("job_running")
    def cancel(self) -> None
    current: Optional[Job]                          # the running or last job
```

`fn` returning sets `state="done"` and `result`; `JobCancelled` →
`"cancelled"`; any other exception → `"error"` with `error = {"code",
"message", "detail"}` (`detail` = `traceback.format_exc()`, also written to
the log). Tests: phase weights, cancel, error capture, only one job.

### `fsbrowse.py`
`list_dir(path, mode)`, `roots()`, `free_bytes(path)` (`shutil.disk_usage`),
`is_writable(dir)` (`os.access(dir, os.W_OK)`), `reveal(path)`. Shape and
rules in APP.md §6.2. Empty or missing `path` → the last used folder, else
home. Never follow a listing error into a 500: return `fs_unreadable`.
Tests with `tempfile.TemporaryDirectory`.

### `server.py`
- `class App` holds `session`, `token`, `port`, `web_root`.
- `Handler(BaseHTTPRequestHandler)`: route table `{("GET", "/api/state"):
  fn, ...}`; `fn(app, query: dict, body: dict) -> (status, payload)` where
  payload is a `dict` (JSON) or `(content_type, bytes)`. Parse JSON bodies up
  to 1 MB. Map `ApiError(code, status, message, detail)` to the error shape.
  Any other exception → 500 `internal` with the traceback in `detail`.
- Checks on every request, in this order: `Host` header (APP.md §4.3), then
  for `/api/` the token (`X-NTG1-Token` header or `t` query).
- Static files: `GET /` → `index.html`; other paths under `web_root` only
  (`os.path.realpath` must start with the root). **Set content types from a
  fixed table** (`.html`, `.css`, `.js` → `text/javascript`, `.mjs`, `.svg`,
  `.png`, `.json`, `.ico`): `mimetypes` reads the Windows registry and can
  return `text/plain` for `.js`, which makes browsers refuse ES modules.
- Silence `log_message` unless `--verbose`.
- `serve(app)` → `ThreadingHTTPServer(("127.0.0.1", port), Handler)` with
  `daemon_threads = True`.

### `__main__.py`
`python3 -m ntg1app [--port N] [--token T] [--no-browser] [--verbose]`.
Default port 0 (OS picks), token `secrets.token_urlsafe(24)`. Print
`NTG1 Disc Builder is running at <url>`; open `webbrowser.open(url)` unless
`--no-browser`. Run until quit (APP.md §4.4; the single-instance lock comes
in A6).

### Web shell
`index.html` (one `<script type="module" src="js/main.js">`), header with
title, the Advanced switch and the stepper; a `<main>` the views render
into. `api.js`: reads the token from `location.search` once, keeps it in
memory (and `sessionStorage`), removes it from the address bar with
`history.replaceState`; `api.get(path)`, `api.post(path, body)` throw
`ApiError {code, message, detail}`. `dom.js`: `h()`. `i18n.js`: `t("key",
{vars})` over `strings.en.js`, missing key → the key in brackets.
`main.js`: load `/api/state`, pick the view from the state (§A2–A5), poll
`/api/job` every 500 ms while a job runs, `ping` every 10 s.

Design: system font stack; one accent colour; light and dark through
`prefers-color-scheme`; minimum window 1,000 × 700; every control reachable
by keyboard with a visible focus ring; buttons are `<button>`, the stepper
is a list with `aria-current="step"`.

**Acceptance A1:** `tests/test_app_server.py` starts the server on a free
port in a thread and checks: 403 without token, 403 with a wrong `Host`,
`/api/state` shape, `/api/fs/list` on a temp folder, static file with the
right content type, path traversal (`/../pyproject.toml`) → 404. In the
Browser pane the shell renders with the stepper on *Start*, and the file
browser (temporarily on the *Your disc* screen) can walk into `outputs/`.

## A2. Open and verify the disc

`analysis.py`:
- `profile(disc) -> dict`: `supported`, `reason` (from `subset.supported`),
  `label` (`"Europe 2017/2018 (ED722)"` for V19), `software` (digits of the
  container named `E10-40_<n>_EU.DB`), sizes and counts, `fingerprint`
  (SHA-1 of the sorted `"name digest"` lines of `disc.expectedMD5`).

`service.Session.open_disc(path, use_cache=True)` starts job `open` with
phases `parse` (weight 1), `verify` (weight 60), `analyse` (weight 39, see
A3; skipped when cached):
1. `Disc(path, require_full_integrity=False)`. A file that is not an ISO
   raises `ntg1.core.InvalidError` ("Read outside ISO bounds" for a small
   file, "Invalid ISO volume descriptor" otherwise) → `not_iso`; `OSError`
   → `fs_unreadable`. An ISO that opens with no members, or any other
   `InvalidError` from the archive parser → `not_ntg1`.
2. `profile`; unsupported → finish the job with `unsupported_disc` (keep
   the disc info so the UI can show what it found).
3. `disc.verify_full_integrity(use_cache, progress=job.progress)`.
   `InvalidError` with "MD5 mismatch" → `damaged_image` with the file name.
4. Analysis (A3). The session then holds `disc`, `profile`, `analysis`.

A previously opened disc is closed (`disc.close()`) when another opens.

UI `views/source.js`: file browser component (breadcrumb, roots list,
entries, path field with *Go*, *Choose* enabled on an `.iso`), then the
progress card, then the result card of APP.md §3.2. `views/start.js`: the
Start screen with the notice and the help panel.

**Acceptance A2:** opening `mbndvdca-entg1v19_valid.iso` in the Browser pane
shows the supported card (first run hashes 4.67 GB; later runs are
instant); opening `README.md` → "not a disc image"; opening
`Comand.NTG1.V16.iso` → "not supported yet"; *Verify again* [adv] re-hashes.
Python tests cover the error mapping with small fake files and the V19
profile.

## A3. Analysis and the preview map

`analysis.py`:
- `load_or_build_cells(disc, table, gdb, fingerprint, progress)`: load
  `analysis-<fingerprint>.npz` from the cache folder, else
  `subset_gdb.raster_cells(...)` and save it. A file that fails to load is
  deleted and rebuilt.
- `class Analysis`: `table`, `gdb` (`GdbFile.from_disc(disc)`, kept open for
  estimates), `cells`, `regions` (from `subset.regions`, plus `blocks` =
  sum of row counts of the region's tiles), `countries` (sorted NAVTEQ
  codes; `index` 1…38 in that order; `region`; `tiles`; `label_px` or
  `null`), `preview` (the country raster).
- `country_raster(cells, table, rows, cols, k=4) -> np.ndarray[uint8]`:

```python
    full = np.zeros((rows, cols), dtype=np.uint8)
    for t, (gx, gy) in cells.items():
        full[gy, gx] = index[table.codes[t][:2]]
    H, W = rows // k, cols // k
    small = full[:H * k, :W * k].reshape(H, k, W, k).max(axis=(1, 3))
    return small[::-1]                      # row 0 = north
```

  (`max` keeps small countries: Monaco owns 11 cells, San Marino 60.)
- `label_px`: mean column and row of the country's pixels, moved to the
  nearest pixel of that country if the mean falls outside it; `null` for a
  country without pixels (the Vatican).
- `pngio.png_gray(a: np.ndarray[uint8]) -> bytes`:

```python
def png_gray(a):
    h, w = a.shape
    raw = b"".join(b"\0" + a[i].tobytes() for i in range(h))
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
```

API: `GET /api/analysis`, `GET /api/preview/countries.png` (APP.md §6.4).

UI `components/regionmap.js`:
- Load the PNG into an `Image`, draw it on an offscreen canvas, read
  `getImageData` once → `Uint8Array country` (the red channel). The browser
  must not smooth or colour-manage it: draw at 1:1 with
  `imageSmoothingEnabled = false`.
- `paint(selection, hoverRegion)`: build an `ImageData` of the same size:
  0 → transparent; else the region colour if its region is selected, light
  grey if not; darker when the region is hovered; border colour when the
  pixel's country differs from the pixel to the left or above. Put it on the
  visible canvas, scaled with CSS (`image-rendering: pixelated` off, normal
  smoothing is fine for display).
- Labels: country code at `label_px` when the country's pixel box is wider
  than the text.
- Events: map canvas coordinates to image pixels (account for CSS scaling
  and `devicePixelRatio`), look up country → region; `click` toggles,
  `mousemove` sets hover and a tooltip with the region's name.
- Keep the pure parts (`regionOfPixel`, `colourFor`, border test) in
  `state.js` or a small module with Node tests.

**Acceptance A3:** after opening the V19 image the Regions screen shows
Europe with country borders; France, Monaco, Andorra highlight together on
hover; clicking Germany toggles region 14; `tests/test_app_analysis.py`
checks the numbers of §1 (cells, raster shape, 37 countries with pixels,
Vatican `label_px` null) and that a second open loads the cache (no call to
`raster_cells`: patch it to raise).

## A4. Region selection, estimate, Advanced

`service.Session.estimate(regions, gdb, lit, keep_trailing, coverage)`:
1. `s = Subset(set(regions), table)`.
2. If `gdb`: `kept, removed = ownership_from_cells(cells, s.keep, gdbfile)`;
   `replace, report = blank_tiles(gdbfile, kept, removed)`.
3. `iso_bytes = subset.estimate_size(disc, s, report if gdb else None,
   keep_trailing)`.
4. If `coverage`: raster of layer-0 tiles on the preview grid, 1 = has data
   and stays, 2 = in `replace`; fill each tile's box (`gdb.tile_bounds`)
   converted to preview pixels; PNG kept in memory under a key.
5. Cache the result per `(frozenset(regions), gdb)`; hold the session lock.

Empty selection → 400 `no_regions`.

UI `views/regions.js` (APP.md §3.3): map left, list and meter right, options
below under Advanced. `components/meter.js`: bar of `iso_bytes` against
`capacity_bytes`, "about 2.4 GB", saved amount; shows a spinner while an
estimate is pending; debounce 400 ms; ignore responses that are not for the
latest request. Selection and options live in the UI state and in
`sessionStorage` (they survive a reload).

Region names: `strings.en.js` has `countries: {AB: "Albania", AN:
"Andorra", AU: "Austria", BA: "Bosnia and Herzegovina", BE: "Belgium", BG:
"Bulgaria", CH: "Switzerland", CS: "Serbia and Montenegro", CZ: "Czech
Republic", DE: "Germany", DM: "Denmark", EE: "Estonia", FI: "Finland", FR:
"France", GI: "Gibraltar", GR: "Greece", HR: "Croatia", HU: "Hungary", IR:
"Ireland", IT: "Italy", LI: "Liechtenstein", LT: "Lithuania", LU:
"Luxembourg", LV: "Latvia", MK: "North Macedonia", MO: "Monaco", NL:
"Netherlands", NO: "Norway", PL: "Poland", PO: "Portugal", RO: "Romania",
SI: "Slovenia", SK: "Slovakia", SM: "San Marino", SP: "Spain", SW:
"Sweden", UK: "United Kingdom", VA: "Vatican City"}`. A region's title is
its countries by tile count, largest first; more than four →
`"<largest> and N more"` with the full list on expand. Never hard-code
which countries a region has: take them from `/api/analysis`.

Advanced switch: `PUT /api/settings`; a class on `<body>` shows `.adv`
elements.

Keep the flow's steps as one ordered list in `web/js/steps.js`, and make
`/api/estimate` and `/api/build` answer 400 `bad_request` for request keys
they do not know (preparation for A8).

**Acceptance A4:** for `{0,1,2,3,5,14}` the meter shows about 2.4 GB and
`/api/estimate` returns the numbers of §1; unticking "Blank the detailed
map" gives about 3.16 GB; all regions gives the source size and the
"plain copy" note; the coverage overlay matches
`outputs/subset-west-gdb-layer0.png` in shape. Node tests cover the
selection reducer, the region title rule and formatters.

## A5. Build, progress, result

`pipeline.build(job, session, regions, output_path, options)`; phases and
starting weights (recalibrate from the timings of the first real run, which
the log prints): `xac` 35, `gdb` 8, `lit` 4, `write` 28, `verify` 25,
`deep` 0 or 100 (when enabled, scale the others down). (Dec 6, first run from
the app: road data 134 s, map display 23 s, destination entry 10 s, writing
142 s, checking 4 s, 314 s in all; the weights are now 40/7/3/42/8, thorough
check 300.)

```python
checks first (ApiError before the job starts): no_regions, output_exists, output_is_source,
    output_not_writable, not_enough_space (free < estimate * 1.05)
builder, s = subset.builder(disc, regions, progress=phase_progress, gdb=opt.gdb, lit=opt.lit,
                            cells=analysis.cells)
sha = builder.write(output_path, keep_trailing=opt.keep_trailing, progress=job.progress)   # phase "write"
if opt.verify:
    out = Disc(output_path, require_full_integrity=False)
    out.verify_full_integrity(use_cache=False, progress=job.progress)
if opt.deep_check:
    subset.check(out, sorted(s.keep), subset.tile_table(out, strict=False), progress=...)
    subset_gdb.check(GdbFile.from_disc(out), analysis.gdb)                  # only if opt.gdb
    lit = LitFile.from_disc(out)
    subset_lit.check({0: lit.block(0), 1: lit.block(1)}, lit, s.country_codes())   # only if opt.lit
result = {path, bytes, sha256, verified_files, tiles, countries, report: s.report, seconds: {...}}
```

- `phase_progress(phase, done, total, detail)` calls `job.set_phase(phase)`
  when the phase changes, then `job.progress(...)`.
- On cancel or error after the file was renamed into place (during `verify`
  or `deep`): a failed check **keeps** the file but renames it to
  `<name>.failed.iso` and reports the error; a cancel during the checks
  keeps the file and says it was not checked. A cancel before that leaves
  nothing (the library removes `.partial`).
- Write the full log to `logs/build-<yyyymmdd-hhmmss>.log` in the cache
  folder; put its path in the result.
- Memory: the build holds the rewritten archives in memory (2.85 GB peak
  for the selection in §1). Before starting, compare with physical memory
  where it can be read (`os.sysconf("SC_PHYS_PAGES") * os.sysconf
  ("SC_PAGE_SIZE")` on macOS/Linux; skip on Windows) and warn under 8 GB.
  Do not try to stream archives in this version.

UI: `views/output.js` (APP.md §3.4), `views/build.js` (§3.5; the cancel
button asks first), `views/done.js` (§3.6; *Save report* downloads the
result JSON through a `Blob`; *Show in folder* → `/api/fs/reveal`;
*Make another* returns to Regions with the disc still open).

**Acceptance A5 (the main one):**
1. Build `{0,1,2,3,5,14}` with defaults from the UI to
   `outputs/app-test-west.iso`. The Done screen shows 2.40 GB and SHA-256
   `2011cd32e5deba6d11033bec7f7362364c9295e75f49357248b8d2f02c08c793`.
2. Build the same with both Advanced map options off →
   3,156,326,400 bytes, SHA-256 `b820ca09…5b11fe` (if this one differs,
   compare the image with `outputs/test-subset-west.iso` before assuming an
   error in the app).
3. Cancel a build during `xac` and during `write`: no file and no
   `.partial` remain, the UI returns to *Save as* with "Stopped".
4. Choosing an existing file name is refused before the build starts.
5. Reload the page mid-build: the Building screen comes back with the
   running job.
6. `tests/test_app_pipeline.py`: the precondition errors, with a temp
   folder; a full build is **not** part of the unit suite (too slow).

## A6. Finish

- Lifecycle of APP.md §4.4: ping/bye/quit, idle exit, lock file with
  single-instance hand-over (`app.lock`: `{"pid", "port", "token"}`; stale
  when the port does not answer `/api/ping`).
- All texts through `t()`; no string literals for users in views. Help
  panel "How do I make an image of my DVD?" with three short per-OS
  recipes (macOS: Disk Utility → New Image from the disc, format "DVD/CD
  master", rename `.cdr` to `.iso`; Windows: any imaging tool that makes an
  `.iso`; Linux: `dd if=/dev/sr0 of=disc.iso bs=2048`). The app verifies
  the result, so a bad copy is caught.
- Error screens for every code of APP.md §8; the technical detail only
  under Advanced.
- Keyboard pass (Tab order, Enter on the primary button, Esc closes
  panels), focus moves to the screen heading on every step change,
  `aria-live="polite"` on progress text.
- About panel: version, licences (the app's own; "contains no map data"),
  cache folder with *Open* and *Clear analysis cache*.
- Docs: `README.md` (layout row, how to run), `docs/ROADMAP.md` M8 ticks,
  `ntg1app/README.md` (developer notes: layout, API, how to add a string).

**Acceptance A6:** closing the tab ends the process within 20 s when idle
and not during a build; a second `python3 -m ntg1app` opens the first
instance; the whole flow can be done with the keyboard only.

## A7. Packaging and CI

- `packaging/ntg1app.spec`: entry `ntg1app/__main__.py`, `datas=[("ntg1app/
  web", "ntg1app/web")]`, `console=False`, name `NTG1 Disc Builder`,
  excludes `tkinter`, `unittest`, `pydoc`, `numpy.tests`; macOS `BUNDLE`
  with `bundle_identifier`. `server.py` must find `web/` both from source
  and frozen (`sys._MEIPASS`).
- Windowed builds have no console: `sys.stdout` may be `None`; never
  `print` without a guard, log to `logs/app.log` in the cache folder.
- `packaging/README.md`: build commands per OS (`python -m pip install
  pyinstaller numpy`, `pyinstaller packaging/ntg1app.spec`), the unsigned
  app warnings and how users get past them.
- `.github/workflows/app-build.yml`: on tags `app-v*` and manual dispatch;
  matrix of the six targets in APP.md §10 (**check the current runner
  labels in GitHub's documentation first; they change**, and the Intel
  macOS label in particular); steps: checkout, set up Python 3.12, install,
  run the unit tests (ISO tests skip themselves), build, smoke test
  (`<binary> --no-browser --port 5099 --token ci &` then
  `curl -H "X-NTG1-Token: ci" http://127.0.0.1:5099/api/state`), zip/tar,
  upload artefact.
- **Ask the user before pushing workflows or tags**: publishing is their
  decision.

**Acceptance A7:** on this Mac, `pyinstaller packaging/ntg1app.spec` in a
Python 3.12 virtual environment produces `dist/NTG1 Disc Builder.app`;
started by double-click it opens the browser and completes acceptance A5.1.

## A8. Optional content (do not start: waits for the backend and a hardware test)

Specification: APP.md §11. The user chooses which kinds of data go on the
disc: POIs (all, the *Essentials* preset, none, or chosen groups), later
house numbers and map-display detail.

**This milestone is not part of the first implementation run.** It starts
only when all three are true:

1. `ntg1/content.py` exists with `catalogue`, `ContentPlan`, `poi_counts`
   and `estimate`, and `subset.builder` accepts `content=` (ROADMAP M6c).
   That is format work (new writers for `LOCAL POIS` with no POIs, global
   POIs, the map-display filter, the destination-entry category cut). **Do
   not write it as part of the app.** If it is missing, stop and tell the
   user: it needs its own session, and by the user's escalation rule
   probably a higher-tier model.
2. `python3 -m unittest tests.test_content` passes, including the test that
   `content=None` gives the byte-identical image of acceptance A5.
3. docs/HARDWARE-TESTS.md records a passed test of a disc built with the
   option. Without it, `catalogue()` reports the option as not available and
   the app shows nothing.

Until then, version 1 only keeps the door open (two small things, part of A4
and A5):

- The steps of the flow are **one ordered list in one place**
  (`web/js/steps.js`: `start, disc, regions, save, building, done`), and
  *Back* / *Continue* walk that list. A8 inserts `contents` after `regions`
  when `GET /api/content` returns an available option.
- `POST /api/estimate` and `POST /api/build` **reject unknown keys** with 400
  `bad_request` instead of ignoring them, so a later `"content"` key cannot
  be dropped silently by an old backend.

What A8 then adds:

| Part | Work |
|---|---|
| `ntg1app/analysis.py` | store `poi_counts` (tiles × categories, `uint32`) in the analysis cache; bump the cache format number so old caches are rebuilt |
| `ntg1app/service.py` | `content_catalogue()`: backend catalogue plus counts and estimated bytes for the current region selection; `estimate` and `build` take a validated `ContentPlan` |
| `ntg1app/server.py` | `GET /api/content`; `"content"` in `/api/estimate` and `/api/build`; error `bad_content` |
| `ntg1app/pipeline.py` | pass the plan to `subset.builder`; log every option that differs from the default; measure the phase weights again with the POI filter on (the `gdb` phase re-encodes tiles) |
| `web/js/views/contents.js` | the screen of APP.md §11.6, rendered **from the catalogue** (kinds `choice`, `groups`, `toggle`); no option id is hard-coded in the UI except for its strings |
| `web/js/strings.en.js` | labels, the one-line consequence of each option, group and category names (category names from `ntg1/pois.py: CATEGORY_NAMES`, served by the backend, not copied) |
| `views/done.js` | list of options that differ from the default |
| Tests | reducer for the content selection; catalogue with nothing available hides the step; preset *Essentials* equals groups `fuel, parking, emergency, car`; unknown id → 400 |

**Acceptance A8:** with a backend whose catalogue is empty, the app behaves
exactly as after A7 (same screens, same image SHA-256). With the POI option
available: *None* and *Essentials* build, verify, and the result screen
lists the choice; the size meter moves when the choice changes; the same
choices give the same SHA-256 twice.

Ferries are **not** an option of this milestone or any other for the
original map data: the unit has its own route setting for them, and
removing them would cut off islands (APP.md §11.5). Do not add one.

## A9. Whole regions from OpenStreetMap (first version with OSM data)

Specification: APP.md §12. Decided Dec 6: the MVP with OSM data offers the
16 regions of the original disc, every country in a chosen region rebuilt
from OSM. Done Dec 6 as an experimental *Map data* choice; the original
data stays the default.

| Part | Work |
|---|---|
| `ntg1app/osm.py` | `plan` (countries, extracts, tiles, rough time, tested), `Progress` (backend lines → phases), `run` (forked child in its own process group, pipe, cancel kills the group), `build` (log, verify, result with `source: osm`) |
| `ntg1app/downloads.py` | `fetch`: Geofabrik extract + its MD5, `.download` then rename |
| `service.py`, `server.py` | `source` in `/api/build`; `/api/osm/plan`, `/api/osm/download`; `osm_available` in the app info |
| `web/js/components/osmpanel.js`, `views/regions.js` | the *Map data* choice and the OpenStreetMap panel; *Continue* only with every extract present |
| `views/output.js`, `views/done.js`, `state.js`, `format.js`, strings | `-OSM` file names, time and memory lines, phase names, attribution, request fields |
| Tests | `tests/test_app_osm.py` (progress lines, phase times, the child's result, cancel of the child and its worker, an error, downloads with good and bad MD5, missing file and cancel against a local server, the plan of regions 3 and 6, request checks); `state.test.mjs` and `format.test.mjs` |

Nothing in `ntg1/` changed: the app calls `osm_country.build_regions` and
reads its progress lines. If the backend's progress wording changes,
`osm.Progress` and its test follow.

**Acceptance A9:** region 3 built through the app's backend gives the same
SHA-256 as `python3 -m ntg1 osm-regions ISO 3 OUT` with the same code and
cache; a cancel during the road phase ends the child and its workers within
seconds and leaves no file; a region whose extracts are missing cannot
continue past *Regions*.

**Status (Dec 6):** passed.
- Region 3 through the app's backend (`osm.build`, the child process):
  1,124,214,784 bytes, SHA-256 `5f962672…74487a`, 9 of 9 checksums, 759 s
  with a warm build cache (`LU00` split as `ZZ00` on the way, 110 new border
  pairs, 18 extra blocks). `python3 -m ntg1 osm-regions … 3` right after:
  the same SHA-256 (also the one of `test-region3-osm.iso` in COUNTRIES.md).
- Cancel through the running app at "roads 4/14" (103 s in): the job was
  `cancelled` 0.5 s later, the child and its workers were gone, no file.
- Belgium with Luxembourg (regions 1 and 3): the panel lists
  `belgium-latest.osm.pbf` as missing and *Continue* stays off; with region
  3 alone it is on. The Belgian extract was not downloaded.

Open: a download through the app has not been run against Geofabrik (only
against a local server; each real download needs the user's go-ahead), a
second region has not been tried. Windows builds since Dec 14 (a spawned
child, its jobs one after another; `.github/workflows/windows-check.yml`),
not yet tried with a real disc there.

## 3. Known pitfalls (collected while planning)

- `NpzFile` re-reads an array on every index (§A0.2).
- `mimetypes` on Windows can break ES modules (§A1).
- `RASTERINFOS` boxes are **signed**; 34 tiles have an empty raster with a
  placeholder box and own nothing. A country can have no pixel.
- `GdbFile` caches parsed clusters and is not thread-safe: every use of
  `analysis.gdb` holds the session lock; a build and an estimate never run
  together.
- `Disc.read` is locked and safe across threads; `Disc.file` stays open:
  close the old disc when another opens (Windows keeps the file locked).
- Background tabs throttle timers: never treat a late ping as "the user
  left" (§4.4 uses `bye` plus a grace period).
- `webbrowser.open` can return before or without opening anything; always
  print the URL, and on Linux without a desktop do not fail.
- The first estimate after opening scans all GDB clusters (several seconds
  from a slow disk); later ones take about 2 s. Show the spinner.
- Never build the output path by string concatenation in the UI: send
  folder and name, join with `os.path.join` in the backend, and refuse
  names with path separators.
- `outputs/` holds many GB; never list it recursively.

## 4. Not in this plan

Everything in APP.md §9: native window, reading the DVD drive, zoom and
pan, translations, burn check, the OpenStreetMap step, other disc versions.

Optional content (APP.md §11, milestone A8 above) is planned but **not part
of the first implementation run**: only the two preparations named in A8
(one step list, unknown request keys rejected) belong to A4 and A5.
Do not start them without the user asking.
