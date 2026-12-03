"""Splitting a tile that outgrows its blocks (ROADMAP M6, docs/TILES.md).

``split`` turns one tile into two: the parent keeps the part of its area on one side of a
cell line, a new tile (``tile_add``) takes the rest. Both halves are built from OSM with
the parent's data as their template (``osm_xac.build_group``), cut every road that
crosses the line at the same point and get a border node pair there, at every routing
level whose network uses the road. The neighbours' border slots, the global POIs, the
cell rasters and the neighbour table follow. The result is in the disc's numbering with
out-of-sequence block numbers; ``subset.builder(replaced=…, added=…, extra=…)`` renumbers.
"""
from __future__ import annotations

import collections
from struct import pack, unpack_from
from typing import Optional

from .core import demand
from . import tile_add
from .subset import _sections_of, spare_blocks, tile_table


def slot_tiles(view, tile: str, owner: dict) -> list:
    """Tile numbers a detailed tile's border nodes lead to at level 1, by block owner."""
    from . import xac_vector as xv
    m = next(m for m in view.members if m.name == tile + "_1.xac")
    raw = view.read(m.offset, m.size)
    found = []
    for name, at, size in _sections_of(raw):
        if name != "VEKTORBLOCK":
            continue
        payload = raw[at + 20:at + size]
        origin = unpack_from(">2i", payload, 20)
        for g in xv.parse_block(payload).groups:
            for rn in g.nodes:
                f = xv.node_fields(rn.words, origin)
                if f.tail and (f.tail[1] or f.tail[2] & 0x7FFF):
                    t = owner.get(f.tail[1])
                    demand(t is not None, "Border slot names block %d, which no tile has" % f.tail[1])
                    if t not in found:
                        found.append(t)
    return found


def block_owner(table, extra: Optional[dict] = None) -> dict:
    """{global block number: tile number} of the level-1 blocks, from a table read from a
    working view (``extra``: the out-of-sequence numbers its rows count)."""
    extra = extra or {}
    owner = {}
    for t in range(len(table.codes)):
        count, first = table.rows[(t, 1)]
        more = list(extra.get((t, 1), ()))
        for i in range(count - len(more)):
            owner[first + i] = t
        for i in more:
            owner[i] = t
    return owner


def neighbour_rows(section: bytes) -> dict:
    """{tile: [neighbours]} of a framed ``NACHBARN`` section, in stored order."""
    words = unpack_from(">%dH" % ((len(section) - 24) // 2), section, 24)
    rows, cur = {}, []
    for w in words:
        if w == 0xFFFF:
            if cur:
                rows[cur[0]] = cur[1:]
            cur = []
        else:
            cur.append(w)
    return rows


def neighbours_section(section: bytes, rows: dict) -> bytes:
    """``NACHBARN`` with these rows (tile order), padded as on the disc."""
    body = bytearray(section[20:24])
    for t in sorted(rows):
        body += pack(">%dH" % (len(rows[t]) + 2), t, *rows[t], 0xFFFF)
    body += b"\xff\xff" * (len(body) % 4 // 2)
    return section[:16] + pack(">I", len(body)) + bytes(body)


def choose_line(graph, origin: tuple, cell: int = 1000) -> tuple:
    """(axis, coordinate) of the cell line that halves a tile's nodes with the fewest
    roads crossing: axis 0 is a north-south line at that x, axis 1 an east-west line at
    that y. ``graph``: the whole tile's ``osm_tile`` graph; ``origin``: a corner of the
    cell grid."""
    best = None
    for axis in (0, 1):
        counts = collections.Counter((xy[axis] - origin[axis]) // cell for xy in graph.nodes.values())
        acc, half = 0, len(graph.nodes) / 2
        for k in sorted(counts):
            acc += counts[k]
            if acc >= half:
                break
        at = origin[axis] + cell * (k + 1)
        crossing = sum(1 for _, a, b, _, _ in graph.links if (graph.nodes[a][axis] < at) != (graph.nodes[b][axis] < at))
        if best is None or crossing < best[0]:
            best = (crossing, axis, at, acc)
    return best[1], best[2]


def split(disc, parent: str, code: str, osm, include=None, simplify_m: Optional[float] = None,
          with_tiles=(), line: Optional[tuple] = None, report: Optional[dict] = None, progress=None) -> tuple:
    """Split the tile ``parent`` (a code like ``LU00``) in two, both halves built from OSM:
    ({member: bytes}, {new member: (bytes, member whose archive it joins)}, extra block
    numbers) for ``subset.builder(disc, None, replaced=…, added=…, extra=…)``.

    The new tile ``code`` takes the half east (or north) of the line, the parent keeps the
    other. ``line``: (axis, coordinate), else ``choose_line``. ``with_tiles``: other tiles
    (names like ``ED722_LU01``) built along with them, so that levels 3 and 4 are chosen
    over the group. See docs/TILES.md for what a split does not do yet."""
    from . import osm_tile, osm_xac
    from .xac_relayout import overlay
    report = report if report is not None else {}
    table = tile_table(disc)
    spare = spare_blocks(table)
    ptile, ntile = "ED722_" + parent, "ED722_" + code
    replaced, added = tile_add.add_empty_tile(disc, code, parent, report)
    clone = tile_add.clone_tile(overlay(disc, replaced, added), parent, code, spare, report)
    for name, data in clone.items():
        if name in added:
            added[name] = (data, added[name][1])
        else:
            replaced[name] = data
    used = {i for ids in report["clone_ids"].values() for i in ids}
    spare = [i for i in spare if i not in used]
    # the line, and the cells of each half
    members = {m.name: m for m in disc.members}
    pm = members[ptile + "_1.xac"]
    raster = tile_add.tile_raster(disc.read(pm.offset, pm.size))
    base = osm_xac.tile_sides(disc, ptile)
    if line is None:
        border, inward = osm_xac.old_border_nodes(disc, ptile + "_1.xac")
        options = {"include": include} if include else {}
        if simplify_m is not None:
            options["simplify_m"] = simplify_m
        line = choose_line(osm_tile.tile_graph_from_osm(osm, base, border, inward=inward, **options), raster.box[:2])
    axis, at = line
    points = tile_add.owned_points(raster)
    high = {p for p in points if p[axis] >= at}
    demand(high and points - high, "The line leaves one half without cells")
    replaced[ptile + "_1.xac"] = tile_add.with_raster(disc.read(pm.offset, pm.size), tile_add.raster_of(points - high))
    added[ntile + "_1.xac"] = (tile_add.with_raster(added[ntile + "_1.xac"][0], tile_add.raster_of(high)),
                               added[ntile + "_1.xac"][1])
    ras = members["ED722.ras"]
    replaced["ED722.ras"] = tile_add.ras_with_cells(disc.read(ras.offset, ras.size), high, report["number"])
    report.update(line=line, cells=(len(points - high), len(high)))
    if progress:
        progress("line: axis %d at %d; cells %d / %d" % (axis, at, len(points - high), len(high)))
    # both halves, the new tile first (it takes over its share of the neighbours' slots
    # while they still hold the parent's old addresses)
    view = overlay(disc, replaced, added)
    halves = {ntile: {"parent": parent, "sides": osm_tile.HalfSides(base, axis, at, False), "takes_over": report["parent_ids"]},
              ptile: {"parent": parent, "sides": osm_tile.HalfSides(base, axis, at, True)}}
    built = osm_xac.build_group(view, [ntile, ptile] + list(with_tiles), osm, include=include, simplify_m=simplify_m,
                                report=report, spare=spare, progress=progress, halves=halves)
    for name, data in built.items():
        if name in added:
            added[name] = (data, added[name][1])
        else:
            replaced[name] = data
    # the neighbour table: the tiles each tile's border nodes lead to now
    final = overlay(disc, replaced, added)
    owner = block_owner(tile_table(final), report["extra_blocks"])
    xah = bytearray(replaced["ED722.xah"])
    name, sec_at, size = next(s for s in _sections_of(bytes(xah)) if s[0] == "NACHBARN")
    section = bytes(xah[sec_at:sec_at + size])
    rows = neighbour_rows(section)
    number, pnumber = report["number"], report["parent_number"]
    for t in [number, pnumber] + rows[pnumber]:
        now = slot_tiles(final, "ED722_" + table.codes[t] if t != number else ntile, owner)
        rows[t] = [x for x in rows.get(t, []) if x in now] + sorted(x for x in now if x not in rows.get(t, []))
    new_section = neighbours_section(section, rows)
    replaced["ED722.xah"] = bytes(xah[:sec_at]) + new_section + bytes(xah[sec_at + size:])
    report["neighbours"] = {number: rows[number], pnumber: rows[pnumber]}
    # the place index: a place with streets in the parent may have them in the new tile now
    ort = members["ED722_%d.ort" % report["region"]]
    replaced[ort.name], report["places"] = tile_add.ort_with_tile(disc.read(ort.offset, ort.size), report["region"], pnumber, number)
    return replaced, added, report["extra_blocks"]
