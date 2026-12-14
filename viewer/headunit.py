"""The head unit app: the car's navigation menus on the original software in the simulator.

Destination entry works as in the car: country, town (or postcode, or a town part), street,
house number or crossing, each spelled letter by letter with only the letters the disc allows,
or picked from the disc's list. Every step is a question the head unit puts to the navigation
software over MOST (navbox.NavBox.entry), answered by a copy of the simulated box of the disc
open in the viewer within a second. Routes go to the viewer's route planner, so they also show
on the viewer's map.

Open http://127.0.0.1:5057/unit while the viewer runs.
"""
from __future__ import annotations

from flask import Blueprint, jsonify, render_template, request

unit = Blueprint("unit", __name__)

ASKS = ("criteria", "spell", "count", "list", "detail")


VIEWER = None                                # the viewer's module (viewer/app.py), set when it registers this


def _viewer():
    return VIEWER


@unit.route("/unit")
def unit_page():
    return render_template("unit.html")


@unit.route("/api/unit/entry", methods=["POST"])
def api_unit_entry():
    """One step of the destination entry: {"ask": criteria|spell|count|list|detail,
    "entry": [[criterion, text], ...], "limit": N}. The answer is the software's (see
    navbox.NavBox.entry), or {"state": "starting"} while the simulated box starts."""
    v = _viewer()
    d = v.disc()
    if d is None:
        return jsonify({"error": "Open a disc in the viewer first."}), 404
    body = request.get_json(force=True, silent=True) or {}
    ask = body.get("ask")
    if ask not in ASKS:
        return jsonify({"error": f"ask must be one of {', '.join(ASKS)}"}), 400
    try:
        pairs = [[int(c), str(t)] for c, t in body.get("entry") or []]
        return jsonify(v.planner().entry(d, d.path, ask, pairs, int(body.get("limit") or 20)))
    except Exception as e:
        return v.error_response(e)


@unit.route("/api/unit/route", methods=["POST"])
def api_unit_route():
    """Calculate a route: {"start": PLACE, "destination": PLACE}, a PLACE being
    {"entry": [[criterion, text], ...], "label": text} or {"lon": .., "lat": .., "label": text}.
    The result is the planner's (GET /api/planner/route/ID)."""
    v = _viewer()
    d = v.disc()
    if d is None:
        return jsonify({"error": "Open a disc in the viewer first."}), 404
    body = request.get_json(force=True, silent=True) or {}
    try:
        for key in ("start", "destination"):
            if not isinstance(body.get(key), dict):
                raise ValueError(f"no {key}")
        plan = v.planner().ask(body["start"], body["destination"], [(d, d.path)])
        return jsonify({"id": plan["id"]})
    except Exception as e:
        return v.error_response(e)
