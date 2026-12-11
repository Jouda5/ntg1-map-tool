"""The OpenStreetMap licence notice of a disc built from OSM data (ROADMAP M6, M8;
docs/ODBL.md).

OpenStreetMap data is under the Open Database License 1.0, which asks that whoever
uses a database made from it, or a work produced from that, be made aware of where the
data came from and of the licence. The head unit shows no text of ours, so the notice
goes where a person who has the disc or the image can find it:

- on the disc, as a text file in its root, ``OSM_LICENSE.TXT`` (``notice`` →
  ``DiscBuilder.add_root_file``). The unit's loader looks only at the root's ``.db``
  archives and skips other files, as it does the vendor manifest; the manifest does
  not list the notice (``core.UNLISTED_KINDS``);
- in the app (the OSM panel and the result screen) and in the command line's output.

The notice names the countries rebuilt from OSM, what of them comes from OSM, and the
extracts with the date of their data, so that the disc's OSM content can be traced to
its source. It holds no build date: the same extracts give the same image.
"""
from __future__ import annotations

import datetime
import os
from typing import Optional

FILE_NAME = "OSM_LICENSE.TXT"
COPYRIGHT_URL = "https://www.openstreetmap.org/copyright"
LICENCE_URL = "https://opendatacommons.org/licenses/odbl/1-0/"
TOOL = "ntg1-map-tool"
SHORT = "Map data (c) OpenStreetMap contributors, ODbL 1.0, " + COPYRIGHT_URL


def extract_date(path: str) -> str:
    """The date of an extract's data (its replication timestamp, UTC), or ""."""
    from .osm_pbf import header
    try:
        stamp = header(path).get("timestamp")
    except (OSError, ValueError):
        return ""
    if not stamp:
        return ""
    return datetime.datetime.fromtimestamp(stamp, datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def notice(codes, extracts: Optional[str] = None, dates: Optional[dict] = None) -> bytes:
    """The text of ``OSM_LICENSE.TXT`` for a disc with the countries ``codes`` (the disc's
    NAVTEQ codes) rebuilt from OSM. The extracts' dates are read from ``extracts`` (the
    folder of the Geofabrik files), or given as ``dates`` ({Geofabrik path: date})."""
    from .osm_country import EXTRACT_DIR, GEOFABRIK, country, extract_file
    codes = list(dict.fromkeys(codes))
    paths = list(dict.fromkeys(p for c in codes for p in country(c).extracts))
    if dates is None:
        directory = extracts or EXTRACT_DIR
        dates = {}
        for p in paths:
            f = extract_file(p, directory)
            dates[p] = extract_date(f) if os.path.exists(f) else ""
    lines = [
        "Map data from OpenStreetMap",
        "===========================",
        "",
        "This disc contains map data (c) OpenStreetMap contributors, available under",
        "the Open Database License (ODbL) 1.0:",
        "",
        "    " + COPYRIGHT_URL,
        "    " + LICENCE_URL,
        "",
        "These countries were rebuilt from OpenStreetMap data: their road network and",
        "routing, the roads and built-up areas of the map display, and the streets and",
        "house numbers of destination entry.",
        "",
    ]
    lines += ["    %s  %s" % (c, country(c).name) for c in codes]
    lines += [
        "",
        "Everything else on this disc (the other countries, points of interest, place",
        "names, the other content of the map display, the navigation software and voice",
        "prompts) is that of the original navigation DVD and is not covered by this",
        "notice.",
        "",
        "OpenStreetMap data used (extracts from Geofabrik, %s):" % GEOFABRIK,
        "",
    ]
    width = max(len(p) for p in paths)
    lines += ["    %s  %s" % (p.ljust(width), ("data as of " + dates[p]) if dates.get(p) else "")
              for p in paths]
    lines += [
        "",
        "Converted to the disc's formats with %s." % TOOL,
        "",
    ]
    return "\r\n".join(line.rstrip() for line in lines).encode("ascii")
