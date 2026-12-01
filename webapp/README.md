# NTG1 Explorer (web)

A from-scratch Python port of the macOS SwiftUI **NTG1 Explorer** app, built to
run natively on Linux. The ISO9660/Joliet + FLDB archive parsing, MD5 manifest
verification, section framing, vector-block node/link geometry decoding
(including cross-block topology, link attributes, and the ED722 geographic
projection), street/POI name tables, and tile neighbor directory are all
reimplemented in pure Python (stdlib only, `ntg/` package) from the original
Swift decoder logic in `../explorer/Sources/`. The UI is a local Flask app
with a canvas-based map viewer, browsed from any web browser — same
core functionality of the original app (browse the ISO, inspect sections/bytes/
strings, view experimental map geometry with neighbor tiles and an optional
OpenStreetMap background, browse name tables and the tile directory, verify
MD5s, download files), different look.

## Run it

The street-name and POI discoveries from this port are also implemented in the
native Swift viewer. Both implementations are retained while the final app and
platform approach is evaluated. See [reader parity and validation](../docs/READER-PARITY.md).
The web app also decodes house numbers linked to street names and road records;
this feature has not yet been added to the native viewer.

```sh
cd webapp
python3 -m venv .venv        # first time only
.venv/bin/pip install -r requirements.txt   # first time only
.venv/bin/python app.py
```

Then open http://127.0.0.1:5057 and paste the path to a verified `.iso` in
the "Open ISO" field (e.g. the NTG1 navigation DVD image). The app requires
full-content MD5 verification against the vendor manifest embedded on the
disc before it will open, exactly like the original.

## Layout

- `ntg/core.py` — ISO9660/Joliet + FLDB parsing, damage/`.map` handling, MD5 manifest, hex/string reads.
- `ntg/geometry.py` — ED722 projection, vector-block node/link decoding, cross-block topology.
- `ntg/attributes.py` — link attribute dictionary/payload decoding.
- `ntg/names.py` — street/POI name tables and street/link associations.
- `ntg/housenumbers.py` — street-indexed house-number records and link references.
- `ntg/directory.py` — tile neighbor directory.
- `app.py` — Flask routes (JSON API + the page itself).
- `templates/index.html`, `static/app.js`, `static/style.css` — the browser UI.

No native build step, no Swift toolchain required — just Python 3 and Flask.
