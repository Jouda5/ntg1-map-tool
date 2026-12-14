"""NTG1 Explorer — local web app.

Python/Flask port of the macOS SwiftUI Explorer's functionality: browse the
ISO + FLDB archive contents, inspect section framing, hex/strings, decode
experimental node/link map geometry (with neighbor tiles and an optional
OpenStreetMap background), browse street/POI name tables, browse the tile
neighbor directory, verify MD5 checksums, and download internal files.

Run: .venv/bin/python app.py [path/to.iso]
Then open http://127.0.0.1:5057
"""
from __future__ import annotations
import sys as _sys, pathlib as _pl
_sys.path.insert(0, str(_pl.Path(__file__).resolve().parents[1]))  # repo root -> ntg1

import json
import os
import threading
import traceback

from flask import Flask, Response, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from ntg1.core import Disc, InvalidError, pretty
from ntg1.costs import CostTables
from ntg1.directory import TileDirectory, VectorBlockPartitions
from ntg1.gdb import GdbFile
from ntg1.geometry import GeometryDecoder
from ntg1.names import NameDecoder
from ntg1.pois import PoiDecoder

app = Flask(__name__)

STATE_LOCK = threading.Lock()
STATE = {
    "disc": None,
    "items_by_id": {},
    "tile_directory": None,
    "tile_directory_error": "",
    "gdb": None,
    "busy": False,
    "message": "Open a fully verified ISO to begin.",
    "error": None,
}

RESEARCH_TEXT = {
    "whatIsDecoded": ("ISO/FLDB containers, vector records and reciprocal links, complete street names, "
                       "local/global POIs, addresses, categories and cuisines. Road attributes are experimental "
                       "correlations; rest-area subtypes are inferred. Source admission requires vendor MD5 checks."),
    "fldbLayout": ("Little-endian header: +0 table offset (544), +12 member count, +16 entry stride (36), "
                   "+20 FLDB. Each entry holds +0 data offset, +4 byte length, +8 a 24-byte filename, and +32 "
                   "an unidentified 32-bit word. The last word is not assumed to be CRC32."),
    "sectionLayout": ("16 ASCII bytes name the section. A big-endian length at +16 counts the payload after "
                       "the 20-byte header. The next section begins at current offset + 20 + length. The "
                       "first payload halfword is shown as a version word; deeper field semantics remain "
                       "unverified."),
    "milestones": ("1. Complete unchanged-member reconstruction and validate address/integrity dependencies.\n"
                   "2. Decode the local relationship and routing controls needed for new roads.\n"
                   "3. Generate supported quantities, hierarchy, street/search data and addresses for a non-POI map.\n"
                   "4. Validate controlled changes and device behavior. POI work and exact-vendor cost searches are parked."),
    "mapUpdates": ("The Map tab shows partial node/link geometry in database coordinates. The reader cannot "
                    "yet produce a DVD the car can use. OpenStreetMap is a candidate update source under "
                    "ODbL; Google Maps content should not be treated as an exportable database."),
}


def disc() -> Disc | None:
    return STATE["disc"]


def find_item(item_id: str):
    d = disc()
    if d is None:
        return None
    return STATE["items_by_id"].get(item_id)


def error_response(exc: Exception, code: int = 400):
    return jsonify({"error": str(exc)}), code


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/open", methods=["POST"])
def api_open():
    with STATE_LOCK:
        if STATE["busy"]:
            return jsonify({"error": "Already opening an image."}), 409
        STATE["busy"] = True
        STATE["error"] = None
        STATE["message"] = "Reading ISO and archive directories…"

    body = request.get_json(force=True, silent=True) or {}
    path = os.path.expanduser((body.get("path") or "").strip())
    map_path = (body.get("mapPath") or "").strip()
    map_path = os.path.expanduser(map_path) if map_path else None

    def worker():
        try:
            if not path:
                raise InvalidError("Enter a path to a .iso file.")
            if not os.path.exists(path):
                raise InvalidError(f"File not found: {path}")
            d = Disc(path, map_path)
            try:
                td = TileDirectory.decode(d)
                td_err = ""
            except Exception as e:
                td = None
                td_err = str(e)
            items_by_id = {it.id: it for it in (d.containers + d.members)}
            with STATE_LOCK:
                STATE["disc"] = d
                STATE["items_by_id"] = items_by_id
                STATE["tile_directory"] = td
                STATE["tile_directory_error"] = td_err
                STATE["gdb"] = None
                STATE["message"] = (f"Verified {d.verifiedMD5Count} MD5-protected ISO files; "
                                     f"loaded {len(d.members)} internal files.")
        except Exception as e:
            with STATE_LOCK:
                STATE["error"] = str(e)
                STATE["message"] = str(e)
        finally:
            with STATE_LOCK:
                STATE["busy"] = False

    threading.Thread(target=worker, daemon=True).start()
    return jsonify({"started": True})


@app.route("/api/state")
def api_state():
    with STATE_LOCK:
        busy, message, error = STATE["busy"], STATE["message"], STATE["error"]
        d = STATE["disc"]
        if d is None:
            return jsonify({"busy": busy, "message": message, "error": error, "disc": None})
        return jsonify({
            "busy": busy, "message": message, "error": error,
            "disc": {
                "path": d.path, "size": d.size, "sizePretty": pretty(d.size),
                "memberCount": len(d.members), "containerCount": len(d.containers),
                "verifiedMD5Count": d.verifiedMD5Count, "descriptor": d.descriptor,
                "mapPath": d.map_path, "mapStamp": d.mapStamp,
            },
        })


@app.route("/api/groups")
def api_groups():
    d = disc()
    if d is None:
        return jsonify([])
    member_parents = set(m.parent for m in d.members)
    return jsonify(sorted(c.name for c in d.containers if c.name in member_parents))


@app.route("/api/items")
def api_items():
    d = disc()
    if d is None:
        return jsonify([])
    group = request.args.get("group", "All internal files")
    search = request.args.get("search", "").strip().lower()
    pool = d.containers if group == "ISO files" else d.members
    out = []
    for it in pool:
        if group not in ("ISO files", "All internal files") and it.parent != group:
            continue
        if search and search not in it.name.lower():
            continue
        out.append(it.to_json())
    out.sort(key=lambda j: j["name"].lower())
    return jsonify(out)


@app.route("/api/item/<path:item_id>")
def api_item(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    return jsonify({
        "item": item.to_json(),
        "verifiedMD5Count": d.verifiedMD5Count,
        "sizePretty": pretty(item.size),
        "offsetHex": "0x%08X" % item.offset,
        "lba": item.offset // 2048,
    })


@app.route("/api/item/<path:item_id>/structure")
def api_structure(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    try:
        inspection = d.inspect(item)
        return jsonify({"sections": [s.to_json() for s in inspection.sections], "note": inspection.explanation})
    except Exception as e:
        return error_response(e)


@app.route("/api/item/<path:item_id>/page")
def api_page(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    text = request.args.get("offset", "0").strip()
    try:
        p = int(text, 16) if text.lower().startswith("0x") else int(text)
    except ValueError:
        p = None
    if p is None or not (0 <= p < item.size):
        return jsonify({"error": f"Enter a file offset between 0 and {max(0, item.size - 1)}, "
                                  "in decimal or 0x hex."}), 400
    try:
        length = min(512, item.size - p)
        data = d.read(item.offset + p, length)
        lines = []
        for row in range(0, len(data), 16):
            chunk = data[row:row + 16]
            hexparts = []
            ascparts = []
            for i, b in enumerate(chunk):
                miss = d.missing(item.offset + p + row + i, 1) > 0
                hexparts.append("??" if miss else "%02X" % b)
                ascparts.append("?" if miss else (chr(b) if 32 <= b <= 126 else "."))
            hx = " ".join(hexparts).ljust(47)
            lines.append("%08X  " % (p + row) + hx + "  " + "".join(ascparts))
        hex_text = "\n".join(lines)
        strings = [{"offset": s.offset, "text": s.text} for s in d.strings(item, offset=p)]
        return jsonify({"offset": p, "hexText": hex_text, "strings": strings})
    except Exception as e:
        return error_response(e)


@app.route("/api/item/<path:item_id>/names")
def api_names(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    try:
        tables = NameDecoder.decode(d, item)
        return jsonify({"tables": tables, "note": ""})
    except Exception as e:
        return jsonify({"tables": [], "note": str(e)})


@app.route("/api/item/<path:item_id>/geometry")
def api_geometry(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    try:
        m = GeometryDecoder.decode(d, item)
        out = m.to_json()
        out["name"] = item.name
        return jsonify(out)
    except Exception as e:
        return error_response(e)


@app.route("/api/geometry-by-name/<path:name>")
def api_geometry_by_name(name):
    d = disc()
    if d is None:
        return jsonify({"error": "No ISO open"}), 404
    item = next((m for m in d.members if m.name == name), None)
    if item is None:
        return jsonify({"error": f"No such member: {name}"}), 404
    try:
        m = GeometryDecoder.decode(d, item)
        out = m.to_json()
        out["name"] = name
        out["sparse"] = name.endswith("_2.xac")
        return jsonify(out)
    except Exception as e:
        return error_response(e)


@app.route("/api/gdb/features")
def api_gdb_features():
    """Map-display (GDB) elements in a native rectangle: ?minX&minY&maxX&maxY[&layer=0]."""
    d = disc()
    if d is None:
        return jsonify({"error": "No ISO open"}), 404
    try:
        if STATE["gdb"] is None:
            STATE["gdb"] = GdbFile.from_disc(d)
        g = STATE["gdb"]
        q = request.args
        box = [int(float(q[k])) for k in ("minX", "minY", "maxX", "maxY")]
        layer = int(q.get("layer", 0))
        if not 0 <= layer < g.header.layer_count:
            raise ValueError(f"layer must be 0..{g.header.layer_count - 1}")
        feats = g.features(layer, *box)
        if len(feats) > 60000:
            raise ValueError(f"{len(feats)} elements; zoom in or choose a coarser layer")
        return jsonify({"layer": layer, "features": feats, "coordinateSystem": "ED722-angular-v1"})
    except Exception as e:
        return error_response(e)


@app.route("/api/route")
def api_route():
    """A route the original software calculated on the open disc in the simulator: ?path= a
    file written by ``tools/sh/navbox.py --route FROM TO --links FILE``. Returns the finished
    route's line in native coordinates, its tiles in order and its roads by name."""
    d = disc()
    if d is None:
        return jsonify({"error": "No ISO open"}), 404
    try:
        from ntg1 import route_links
        with open(os.path.expanduser(request.args.get("path", ""))) as f:
            route = route_links.finished(json.load(f))
        links = route_links.resolve(d, route["links"])
        s = route_links.summary(links)
        if not s["resolved"]:
            raise ValueError("none of the route's links is on this disc: open the disc the route was calculated on")
        return jsonify({"name": f"{route['start']} \u2192 {route['destination']}", "softwareMetres": route["metres"],
                        "links": s["links"], "resolved": s["resolved"], "chain": s["joined"] == s["links"] - 1,
                        "metres": s["metres"], "tiles": s["tiles"], "pieces": route_links.line(links),
                        "roads": route_links.roads(links, 500.0), "coordinateSystem": "ED722-angular-v1"})
    except Exception as e:
        return error_response(e)


# ---------- route planner: routes the original software calculates in the simulator ----------

PLANNER = None
OTHER_DISCS: dict = {}


def planner():
    global PLANNER
    with STATE_LOCK:
        if PLANNER is None:
            from viewer.planner import Planner
            PLANNER = Planner()
            import atexit
            atexit.register(PLANNER.stop)
        return PLANNER


def disc_at(path: str) -> Disc:
    """The open disc if it is at `path`, else another disc opened for the planner (decoders only)."""
    d = disc()
    if d is not None and os.path.realpath(d.path) == os.path.realpath(path):
        return d
    with STATE_LOCK:
        other = OTHER_DISCS.get(os.path.realpath(path))
        if other is None:
            if not os.path.exists(path):
                raise InvalidError(f"File not found: {path}")
            other = Disc(path, require_full_integrity=False)
            other.verifiedMD5Count = len(other.expectedMD5)
            OTHER_DISCS[os.path.realpath(path)] = other
        return other


_POOL = None


def _resolve_links(path: str, numbers: list) -> list:
    """Road links of a route on the disc at `path`, the tiles decoded side by side in worker processes."""
    global _POOL
    from ntg1 import route_links
    d = disc_at(path)
    if getattr(d, "map_path", None):              # a separate map file: decode here, as the viewer does
        return route_links.resolve(d, numbers)
    with STATE_LOCK:
        if _POOL is None:
            import multiprocessing
            from concurrent.futures import ProcessPoolExecutor
            _POOL = ProcessPoolExecutor(max_workers=min(8, os.cpu_count() or 2),
                                        mp_context=multiprocessing.get_context("spawn"))
    return route_links.resolve_parallel(d.path, numbers, _POOL)


def _resolved(plan: dict, path: str, numbers: list) -> list:
    """The road links of a plan's finished route on one disc, found once."""
    cache = plan.setdefault("resolved", {})
    lock = plan.setdefault("lock", {}).setdefault(path, threading.Lock())
    with lock:
        if path not in cache:
            cache[path] = _resolve_links(path, numbers)
    return cache[path]


def _resolve_soon(p, plan: dict):
    """Find a finished route's roads in the background, so that drawing it waits less."""
    started = plan.setdefault("resolving", set())
    for path in plan["discs"]:
        outcome = p.outcome(plan, path)
        final = _final(outcome) if outcome.get("state") == "done" else None
        if final and path not in started:
            started.add(path)
            threading.Thread(target=_quietly, args=(_resolved, plan, path, final["links"]), daemon=True).start()


def _quietly(f, *args):
    try:
        f(*args)
    except Exception:
        traceback.print_exc()


def _final(outcome: dict) -> dict | None:
    good = [r for r in outcome.get("routes") or () if r.get("state") == 1 and r.get("links")]
    return good[-1] if good else None


def _outcome_summary(outcome: dict) -> dict:
    out = {k: outcome.get(k) for k in ("state", "seconds", "error", "note")}
    final = _final(outcome) if outcome.get("state") == "done" else None
    if final:
        out.update(metres=final["metres"], links=len(final["links"]) if isinstance(final["links"], list) else final["links"],
                   eta=final.get("eta"))
    elif outcome.get("routes"):
        r = outcome["routes"][-1]
        out["found"] = {"metres": r.get("metres"), "links": r["links"] if isinstance(r.get("links"), int) else len(r.get("links") or ())}
    return out


@app.route("/api/planner")
def api_planner():
    """The simulated boxes and the routes asked for, with their state."""
    p = planner()
    p.send_waiting()
    for plan in p.plans:
        _resolve_soon(p, plan)
    return jsonify({
        "boxes": [{"disc": path, "name": os.path.basename(path), "state": b.state, "message": b.message}
                  for path, b in p.boxes.items()],
        "plans": [{"id": plan["id"], "start": plan["start"], "destination": plan["destination"],
                   "results": [dict(_outcome_summary(p.outcome(plan, path)), disc=path, name=os.path.basename(path))
                               for path in plan["discs"]]} for plan in p.plans]})


@app.route("/api/planner/route", methods=["POST"])
def api_planner_route():
    """Ask for a route: {"start": text, "destination": text, "compare": path of a second disc or ""}.
    A place is COUNTRY/TOWN or "latitude, longitude"."""
    d = disc()
    if d is None:
        return jsonify({"error": "No ISO open"}), 404
    body = request.get_json(force=True, silent=True) or {}
    try:
        discs = [(d, d.path)]
        compare = os.path.expanduser((body.get("compare") or "").strip())
        if compare and os.path.realpath(compare) != os.path.realpath(d.path):
            discs.append((disc_at(compare), compare))
        plan = planner().ask(body.get("start") or "", body.get("destination") or "", discs)
        return jsonify({"id": plan["id"]})
    except Exception as e:
        return error_response(e)


@app.route("/api/planner/route/<int:plan_id>")
def api_planner_route_result(plan_id):
    """A planned route on each of its discs: state, and once calculated its line (native
    coordinates), roads and the places it was asked between; with two discs, where the
    routes part (more than 250 m apart for at least 1 km)."""
    from ntg1 import route_links
    from ntg1.geometry import ED722Projection
    p = planner()
    plan = p.find(plan_id)
    if plan is None:
        return jsonify({"error": "no such route"}), 404
    cache = plan.setdefault("resolved", {})
    out = []
    try:
        for path in plan["discs"]:
            outcome = p.outcome(plan, path)
            item = dict(_outcome_summary(outcome), disc=path, name=os.path.basename(path))
            item["positions"] = [ED722Projection.native_lonlat(lon, lat) for lon, lat in outcome.get("positions") or ()]
            item["described"] = outcome.get("described")
            final = _final(outcome) if outcome.get("state") == "done" else None
            if final:
                links = _resolved(plan, path, final["links"])
                s = route_links.summary(links)
                item.update(softwareMetres=final["metres"], resolved=s["resolved"], chain=s["joined"] == s["links"] - 1,
                            metresAlong=s["metres"], tiles=s["tiles"], pieces=route_links.line(links),
                            roads=route_links.roads(links, 500.0))
            out.append(item)
        if len(out) == 2 and all(path in cache for path in plan["discs"]):
            a, b = (cache[path] for path in plan["discs"])
            out[0]["apart"] = route_links.apart(a, b)
            out[1]["apart"] = route_links.apart(b, a)
        return jsonify({"id": plan_id, "start": plan["start"], "destination": plan["destination"], "results": out,
                        "coordinateSystem": "ED722-angular-v1"})
    except Exception as e:
        return error_response(e)


@app.route("/api/planner/route/<int:plan_id>/forget", methods=["POST"])
def api_planner_forget(plan_id):
    planner().forget(plan_id)
    return jsonify({"forgotten": plan_id})


@app.route("/api/item/<path:item_id>/neighbor-names")
def api_neighbor_names(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    td = STATE["tile_directory"]
    if td is None:
        return jsonify({"names": [], "note": "Neighbors unavailable: " + STATE["tile_directory_error"]})
    names = td.direct_members(item.name)
    ordered = [n for n in names if n.endswith("_2.xac")] + [n for n in names if not n.endswith("_2.xac")]
    return jsonify({"names": ordered, "note": ""})


@app.route("/api/item/<path:item_id>/tile")
def api_tile(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    td = STATE["tile_directory"]
    if td is None:
        return jsonify({"available": False, "note": STATE["tile_directory_error"]})
    tid = td.memberTiles.get(item.name)
    result = {
        "available": True,
        "neighborTileCount": len(td.neighbors),
        "asymmetricCount": len(td.asymmetricPairs),
        "selected": None,
    }
    if tid is not None:
        neighbors = []
        for other in td.neighbors.get(tid, []):
            neighbors.append({
                "tileID": other,
                "oneSided": tid not in td.neighbors.get(other, []),
                "members": td.tileMembers.get(other, []),
            })
        result["selected"] = {"tileID": tid, "neighbors": neighbors}
    return jsonify(result)


@app.route("/api/member-id/<path:name>")
def api_member_id(name):
    d = disc()
    if d is None:
        return jsonify({"id": None})
    item = next((m for m in d.members if m.name == name), None)
    return jsonify({"id": item.id if item else None})


@app.route("/api/item/<path:item_id>/md5", methods=["POST"])
def api_md5(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    try:
        h = d.md5(item)
        if item.parent == "":
            expected = d.expectedMD5.get(item.name.lower())
            if expected is not None:
                return jsonify({"name": item.name, "hash": h, "expected": expected,
                                 "result": "MATCH" if h == expected else "MISMATCH"})
        return jsonify({"name": item.name, "hash": h, "expected": None, "result": "NO_REFERENCE"})
    except Exception as e:
        return error_response(e)


@app.route("/api/item/<path:item_id>/download")
def api_download(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404

    def generate():
        p = 0
        while p < item.size:
            n = min(4 * 1024 * 1024, item.size - p)
            yield d.read(item.offset + p, n)
            p += n

    filename = os.path.basename(item.name) or item.name
    resp = Response(generate(), mimetype="application/octet-stream")
    resp.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
    resp.headers["Content-Length"] = str(item.size)
    return resp


@app.route("/api/item/<path:item_id>/vector-partitions")
def api_vector_partitions(item_id):
    d = disc()
    item = find_item(item_id)
    if d is None or item is None:
        return jsonify({"error": "No such item"}), 404
    try:
        parts = VectorBlockPartitions.decode(d, item)
        return jsonify({"available": True, "partitions": parts.to_json()})
    except Exception as e:
        return jsonify({"available": False, "note": str(e)})


@app.route("/api/cost-tables")
def api_cost_tables():
    d = disc()
    if d is None:
        return jsonify({"error": "No ISO open"}), 404
    try:
        tables = CostTables.decode(d)
        return jsonify({"available": True, "tables": tables.to_json()})
    except Exception as e:
        return jsonify({"available": False, "note": str(e)})


GLOBAL_POI_KEYS = ("poiID", "name", "fields", "category", "categoryName", "subcategory", "x", "y", "source")


@app.route("/api/global-pois")
def api_global_pois():
    d = disc()
    if d is None:
        return jsonify({"error": "No ISO open"}), 404
    try:
        with STATE_LOCK:
            cached = STATE.get("global_pois")
            if cached is None or cached[0] is not d:
                pois = [{k: p[k] for k in GLOBAL_POI_KEYS} for p in PoiDecoder.decode_global(d)]
                cached = (d, pois)
                STATE["global_pois"] = cached
        return jsonify({"available": True, "pois": cached[1]})
    except Exception as e:
        return jsonify({"available": False, "note": str(e)})


@app.route("/api/research")
def api_research():
    d = disc()
    out = dict(RESEARCH_TEXT)
    if d is not None:
        out["descriptor"] = d.descriptor
        out["mapPath"] = d.map_path or "none"
        out["mapStamp"] = d.mapStamp
    item_id = request.args.get("item")
    if item_id:
        item = find_item(item_id)
        if item is not None and item.storedWord is not None:
            out["storedWord"] = "0x%08X" % item.storedWord
            out["directoryOffset"] = "0x%08X" % item.directoryOffset
    return jsonify(out)


# ---------- the head unit app (viewer/headunit.py) at /unit ----------

from viewer import headunit as _headunit  # noqa: E402
_headunit.VIEWER = _sys.modules[__name__]
app.register_blueprint(_headunit.unit)


@app.errorhandler(Exception)
def handle_error(e):
    if isinstance(e, HTTPException):
        return e
    traceback.print_exc()
    return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    import sys
    port = int(os.environ.get("PORT", "5057"))
    print(f"NTG1 Explorer (web) starting on http://127.0.0.1:{port}")
    app.run(host="127.0.0.1", port=port, debug=False, threaded=True)
