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
import os
from struct import pack, pack_into, unpack_from
from typing import Optional

from .core import demand
from . import name_order, tile_add
from .subset import OUTSIDE, _sections_of, spare_blocks, tile_table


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
                    if f.tail[1] == OUTSIDE:
                        continue        # towards a left-out region (subset.kept_members)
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


STREET_CLASS = 11                       # low byte of a name's class code: the names that have cross-references
TOWN_CLASS = 8                          # 8 towns, 9 their districts; below 8 the areas above them, 10 and 11 streets


def _names_of(member: bytes) -> tuple:
    """(name records with parents, class codes by catalog row, ZE-NAMEN-MMI payload) of a
    detailed tile member."""
    from . import name_order
    sec = {name: member[at + 20:at + size] for name, at, size in _sections_of(member) if name.startswith("ZE-NAMEN")}
    records = name_order.read_parents(sec["ZE-NAMEN-MMI"], name_order.read_names(sec["ZE-NAMEN"]))
    return records, name_order.catalog(sec["ZE-NAMEN"]), sec["ZE-NAMEN-MMI"]


def _with_section(member: bytes, section: str, payload: bytes) -> bytes:
    """Member bytes with the payload of one section replaced."""
    name, at, size = next(x for x in _sections_of(member) if x[0] == section)
    return member[:at + 16] + pack(">I", len(payload)) + payload + member[at + size:]


def _row_offsets(xah: bytes, tile_number: int, member: bytes) -> bytes:
    """``ED722.xah`` with the tile's ``XAC-STRUKTUR`` row naming where the search sections
    of ``member`` are now."""
    out = bytearray(xah)
    row = next(at for name, at, size in _sections_of(xah) if name == "XAC-STRUKTUR") + 24 + 84 * tile_number
    where = {}
    for name, at, size in _sections_of(member):
        where.setdefault(name, (at, size))
    for off, name in {20: "ZE-NAMEN", 28: "ZE-NAMEN-MMI", 36: "HAUSNUMMERN", 44: "LOCAL POIS", 60: "RASTERINFOS"}.items():
        pack_into(">2I", out, row + off, *where.get(name, (0, 0)))
    return bytes(out)


def link_streets(parent: int, parent_mmi: bytes, halves: dict, others: dict) -> tuple:
    """The street cross-references after a tile's names were divided between two halves.

    A street name's row in the auxiliary table of ``ZE-NAMEN-MMI`` lists every other
    piece of the same street: the same text under another place of the tile, or in a
    neighbouring tile, as ``0x80000000 | tile << 16 | name ID`` in ascending order; the
    row's two flag bits are the union of the pieces' own bits (the top two of the six
    bits above a name's parent). Checked on Luxembourg and Monaco: every row lists the
    whole group, and the flags are that union in all 997 groups that lie in one tile.

    ``parent``: the divided tile's number, ``parent_mmi``: its payload before the split.
    ``halves``: {tile number: (member bytes, {"old": {parent name ID: ID here}, "new":
    {(text, ID of the parent place): [IDs here]}, "twins": {parent name ID: [IDs here of the
    new records of its text and place]}})} for the halves (or the pieces of a tile
    split more than once), whose tables hold their own pieces only (``osm_xac.build``
    with ``half``). ``others``: {tile number: member bytes} of the tiles around, which
    name the parent's streets by the old IDs.

    A street with roads in two halves becomes two pieces that name each other; the
    pieces of one street stay one group over all halves; a neighbour names the pieces
    that exist. Returns ({tile number: new member bytes} for the halves and the
    neighbours that change, the number of street names two halves share)."""
    from . import name_order
    order = sorted(halves)
    maps = {t: halves[t][1] for t in order}
    group = {}                                  # union-find over (tile, name ID)

    def find(x):
        while group.setdefault(x, x) != x:
            group[x] = group[group[x]]
            x = group[x]
        return x

    def union(x, y):
        group[find(x)] = find(y)

    def pieces_of(o):                           # a parent name's pieces in the halves
        return [(t, maps[t]["old"][o]) for t in order if o in maps[t]["old"]]
    bits, recs, payloads, street = collections.Counter(), {}, {}, {}
    for t, (member, _) in halves.items():
        recs[t], classes, payloads[t] = _names_of(member)
        street[t] = [classes[r.row] & 255 == STREET_CLASS for r in recs[t]]
        for k, flags, vals in name_order.aux_table(payloads[t]):
            bits[(t, k)] |= flags >> 30
            for v in vals:
                union((t, k), ((v >> 16) & 0x7FFF, v & 0xFFFF))
    both = 0
    for i, ta in enumerate(order):
        for tb in order[i + 1:]:
            map_a, map_b = maps[ta], maps[tb]
            for mine, theirs in [([map_a["old"][o]], [map_b["old"][o]]) for o in set(map_a["old"]) & set(map_b["old"])] + \
                                [(map_a["new"][key], map_b["new"][key]) for key in set(map_a["new"]) & set(map_b["new"])]:
                if street[ta][mine[0]] and street[tb][theirs[0]]:       # places are in both halves anyway
                    for x in [(ta, k) for k in mine] + [(tb, k) for k in theirs[1:]]:
                        union(x, (tb, theirs[0]))
                    both += 1
    for t in order:                             # streets of one name and place (``street_records``)
        for o, ids in maps[t].get("twins", {}).items():
            for x in pieces_of(o) + [(t, k) for k in ids[1:]]:
                union(x, (t, ids[0]))
    for k, flags, vals in name_order.aux_table(parent_mmi):
        linked = [x for o in [k] + [v & 0xFFFF for v in vals if (v >> 16) & 0x7FFF == parent] for x in pieces_of(o)]
        for x in linked:
            bits[x] |= flags >> 30
            union(linked[0], x)
    members = collections.defaultdict(list)
    for x in list(group):
        members[find(x)].append(x)
    out = {}
    for t, (member, _) in halves.items():
        rows = []
        for xs in members.values():
            if len(xs) < 2:
                continue
            flags = 0
            for x in xs:
                flags |= bits[x] | (recs[x[0]][x[1]].parent >> 22 if x[0] in recs else 0)
            rows += [(k, (flags & 3) << 30, sorted(0x80000000 | t2 << 16 | j for t2, j in xs if (t2, j) != (t, k)))
                     for t1, k in xs if t1 == t]
        out[t] = _with_section(member, "ZE-NAMEN-MMI", name_order.with_aux(payloads[t], rows))
    # the tiles around: a value that names the parent's name names its pieces now
    for t, member in others.items():
        # (only its ZE-NAMEN-MMI is read: with ``_names_of``, which also reads every name,
        # Germany's 70 split tiles with all their pieces around each took 15 minutes here)
        mmi = next((member[at + 20:at + size] for name, at, size in _sections_of(member) if name == "ZE-NAMEN-MMI"), None)
        if mmi is None:
            continue                    # a tile without street names (CS0U, 37 tiles of V19 with roads)
        rows, changed = [], False
        for k, flags, vals in name_order.aux_table(mmi):
            new = set()
            for v in vals:
                if (v >> 16) & 0x7FFF != parent:
                    new.add(v)
                    continue
                for x in pieces_of(v & 0xFFFF):
                    new.update(0x80000000 | t2 << 16 | j for t2, j in members[find(x)] if t2 in halves)
            changed = changed or sorted(new) != vals
            rows.append((k, flags, sorted(new)))
        if changed:
            out[t] = _with_section(member, "ZE-NAMEN-MMI", name_order.with_aux(mmi, rows))
    return out, both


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


_LINES = {}                     # what split_tiles' processes read (inherited by fork)


def _clip_size(clips, root=None):
    """``size`` for ``osm_xac._run`` over parents: the bytes of each one's part of the
    extracts, a piece's that of its tile (``root``: {code: tile code}); None without
    clips: the weight is used."""
    if not clips:
        return None
    from .osm_pbf import part_size
    root = root or {}

    def size(parent):
        tile = "ED722_" + root.get(parent, parent)
        return part_size(clips[tile]) if tile in clips else None
    return size


def _line_of(parent: str) -> tuple:
    """(the tile's sides, its line) for the tile ``parent`` (a code like ``LU00``), the
    line from ``_LINES["lines"]`` or by ``choose_line`` from its roads in OSM; in a
    process of its own when split_tiles has workers. A piece of a tile split before
    (``_LINES["pieces"]``: {code: (the tile it is a piece of, its ``HalfSides``)}) is
    halved within its own sides. With a build cache and the extract's parts, the result
    is kept there (``_line_key``): a build begun again does not search the lines again
    (about 28 min on Benelux)."""
    from . import osm_xac
    if _LINES.get("cache") and _LINES.get("clips") and _LINES["osm"] is None:
        return osm_xac._cached("%s-line-%s" % ("ED722_" + parent, _line_key(parent)), lambda: _find_line(parent),
                               _LINES["cache"])
    return _find_line(parent)


def _line_key(parent: str) -> str:
    """What ``_find_line`` depends on: the parent's sides (its tile and its neighbours
    on the disc), its part of the extracts, the road options and a line given."""
    import hashlib
    from . import osm_xac
    piece = _LINES.get("pieces", {}).get(parent)
    disc, ptile = _LINES["disc"], "ED722_" + (piece[0] if piece else parent)
    with open(_LINES["clips"][ptile], "rb") as f:
        part = hashlib.sha1(f.read()).hexdigest()
    include = _LINES["include"]
    include_key = sorted(include) if isinstance(include, (set, frozenset)) else getattr(include, "__qualname__", include)
    within = (piece[0],) + piece[1].stamp() if piece else ()       # a tile split once: the key as before
    return osm_xac._stamp(osm_xac.CACHE_VERSION, "line", parent, osm_xac.sides_stamp(disc, ptile), part,
                          include_key, _LINES["simplify_m"], None if piece else _LINES["lines"].get(parent), *within)


def _find_line(parent: str) -> tuple:
    from . import osm_tile, osm_xac
    piece = _LINES.get("pieces", {}).get(parent)
    disc, ptile = _LINES["disc"], "ED722_" + (piece[0] if piece else parent)
    kept = (lambda name, make: osm_xac._cached(name, make, _LINES["cache"])) if _LINES.get("cache") else None
    sides = piece[1] if piece else osm_xac.tile_sides(disc, ptile, kept=kept)
    if not piece and _LINES["lines"].get(parent) is not None:
        return sides, _LINES["lines"][parent]
    pm = next(m for m in disc.members if m.name == ptile + "_1.xac")
    raster = tile_add.tile_raster(disc.read(pm.offset, pm.size))     # the cell grid of the whole tile
    border, inward = osm_xac.old_border_nodes(disc, ptile + "_1.xac")
    if piece:
        border = {key: xy for key, xy in border.items() if sides.half(xy)}
    options = {"include": _LINES["include"]} if _LINES["include"] else {}
    if _LINES["simplify_m"] is not None:
        options["simplify_m"] = _LINES["simplify_m"]
    source = _LINES["osm"]
    if source is None:
        from .osm_pbf import load_part
        source = load_part(_LINES["clips"][ptile])
    graph = osm_tile.tile_graph_from_osm(source, sides, border, inward=inward, **options)
    return sides, choose_line(graph, raster.box[:2])


def split(disc, parent: str, code: str, osm, include=None, simplify_m: Optional[float] = None,
          with_tiles=(), line: Optional[tuple] = None, report: Optional[dict] = None, progress=None) -> tuple:
    """Split the tile ``parent`` (a code like ``LU00``) in two, both halves built from OSM:
    ({member: bytes}, {new member: (bytes, member whose archive it joins)}, extra block
    numbers) for ``subset.builder(disc, None, replaced=…, added=…, extra=…)``.

    The new tile ``code`` takes the half east (or north) of the line, the parent keeps the
    other. ``line``: (axis, coordinate), else ``choose_line``. ``with_tiles``: other tiles
    (names like ``ED722_LU01``) built along with them, so that levels 3 and 4 are chosen
    over the group. See docs/TILES.md for what a split does not do yet."""
    report = report if report is not None else {}
    out = split_tiles(disc, [(parent, code)], osm, include, simplify_m, with_tiles, {parent: line} if line else None,
                      report, progress)
    report.update(report["splits"][code])
    return out


def split_tiles(disc, pairs: list, osm, include=None, simplify_m: Optional[float] = None, with_tiles=(),
                lines: Optional[dict] = None, report: Optional[dict] = None, progress=None, workers: int = 1,
                cache: Optional[str] = None, clips: Optional[dict] = None, max_links: Optional[int] = None,
                before_levels=None) -> tuple:
    """``split`` for several tiles at once: ``pairs`` is [(parent code, new code)]; all
    pieces and ``with_tiles`` are built together. Each pair halves the tile ``parent`` as
    it is at that point of the list: a parent may be a tile split before in the list (the
    parent code again, or a new code), so a dense tile is divided into more than two
    pieces, each half split as often as it needs (``LU00:ZZ00, ZZ00:ZZ01`` makes three
    pieces of ``LU00``). ``lines``: {parent code: (axis, coordinate)}, for the first split
    of a tile. ``report["splits"][new code]`` holds what ``split`` reports for one pair.
    ``workers``, ``cache``, ``max_links``: as for ``osm_xac.build_group``; ``clips``: {tile:
    file} of ``osm_xac.write_clips`` for the parents and ``with_tiles`` (``osm`` may then
    be None; a new tile reads the part of the tile it is a piece of)."""
    from . import osm_tile, osm_xac
    from .xac_relayout import overlay
    report = report if report is not None else {}
    table = tile_table(disc)
    spare = spare_blocks(table)
    members = {m.name: m for m in disc.members}
    replaced, added, halves = {}, {}, {}
    parts = report["splits"] = {}
    lines = dict(lines or {})
    # the tile each piece is a piece of, and how deep in the list each pair is: a pair
    # halves what the pairs before it made of its parent
    root, depth, last = {}, [], {}
    for i, (parent, code) in enumerate(pairs):
        demand(code not in root and "ED722_%s_1.xac" % code not in members, "%s is split into twice" % code)
        demand(parent in root or "ED722_%s_1.xac" % parent in members, "%s is split before it exists" % parent)
        root[code] = root.get(parent, parent)
        root.setdefault(parent, parent)
        depth.append(last.get(parent, -1) + 1)
        last[parent] = last[code] = depth[-1]
    # each new piece starts as a copy of its parent (``tile_add.clone_tile``): known to be
    # too many for the disc before the lines are looked for
    number = {c: t for t, c in enumerate(table.codes)}
    need = sum(table.rows[(number[root[p]], lv)][0] for p, _ in pairs for lv in (1, 2, 3, 4))
    if need > len(spare):
        raise osm_xac.NoBlockNumbers(need, len(spare))
    # the parents' sides and lines, all at once at each depth: each depends on its own
    # tile, and on the lines that made the piece it halves
    size = {m.name: m.size for m in disc.members}
    pieces = {}                                     # code -> (its tile's code, its HalfSides)
    _LINES.update(disc=disc, osm=osm, clips=clips, include=include, simplify_m=simplify_m, lines=lines, cache=cache,
                  pieces=pieces)
    from . import progress as P
    if cache and clips and osm is None:              # the lines the build cache has
        from .osm_pbf import part_size
        first = {p: part_size(clips["ED722_" + p]) / 1e6 for (p, _), d in zip(pairs, depth) if d == 0}
        P.plan_units(progress, "split", dict(first, **{"%s/%d" % (p, i): part_size(clips["ED722_" + root[p]]) / 1e6
                                                         for i, ((p, _), d) in enumerate(zip(pairs, depth)) if d}),
                     workers=workers, cached=[p for p in first if os.path.exists(os.path.join(
                         cache, "ED722_%s-line-%s.pkl" % (p, _line_key(p))))])
    P.start(progress, "split", len(pairs))
    bases = [None] * len(pairs)                     # (the parent's sides, (axis, at)) of each pair
    try:
        for level in range(max(depth, default=-1) + 1):
            at_level = [i for i, d in enumerate(depth) if d == level]
            found = osm_xac._run(_line_of, [pairs[i][0] for i in at_level], workers,
                                 lambda p: size["ED722_%s_1.xac" % root[p]],
                                 size=_clip_size(clips, root), report=progress,
                                 done=lambda p, r: P.advance(progress, "split", 1))
            for i, (base, line) in zip(at_level, found):
                bases[i] = base, line
                parent, code = pairs[i]
                pieces[code] = root[parent], osm_tile.HalfSides(base, line[0], line[1], False)
                pieces[parent] = root[parent], osm_tile.HalfSides(base, line[0], line[1], True)
    finally:
        _LINES.clear()

    def current(name):
        if name in added:
            return added[name][0]
        return replaced.get(name) or disc.read(members[name].offset, members[name].size)

    def put(name, data):
        if name in added:
            added[name] = (data, added[name][1])
        else:
            replaced[name] = data
    takes_over, numbers = {}, {}                    # tile code -> the blocks its neighbours name / its number
    for (parent, code), (base, (axis, at)) in zip(pairs, bases):
        rep = parts[code] = {}
        ptile, ntile = "ED722_" + parent, "ED722_" + code
        r, a = tile_add.add_empty_tile(overlay(disc, replaced, added) if replaced else disc, code, parent, rep)
        replaced.update(r)
        # the archive a new piece joins: its tile's (a piece of a new tile is not on the disc)
        added.update({name: (data, "ED722_%s_1.xac" % root[parent]) for name, (data, _) in a.items()})
        clone = tile_add.clone_tile(overlay(disc, replaced, added), parent, code, spare, rep)
        for name, data in clone.items():
            put(name, data)
        used = {i for ids in rep["clone_ids"].values() for i in ids}
        spare = [i for i in spare if i not in used]
        # the neighbours' slots name the blocks of the tile as it is on the disc until its
        # pieces are built: each new piece takes over its share of them
        takes_over.setdefault(root[parent], rep["parent_ids"])
        numbers.setdefault(root[parent], rep["parent_number"])
        numbers[code] = rep["number"]
        rep["root"] = root[parent]
        # the line, and the cells of each half
        line = axis, at
        praw = current(ptile + "_1.xac")
        points = tile_add.owned_points(tile_add.tile_raster(praw))
        high = {p for p in points if p[axis] >= at}
        demand(high and points - high, "The line leaves one half without cells")
        put(ptile + "_1.xac", tile_add.with_raster(praw, tile_add.raster_of(points - high)))
        put(ntile + "_1.xac", tile_add.with_raster(current(ntile + "_1.xac"), tile_add.raster_of(high)))
        replaced["ED722.ras"] = tile_add.ras_with_cells(current("ED722.ras"), high, rep["number"])
        rep.update(line=line, cells=(len(points - high), len(high)))
        if progress:
            progress("%s: line on axis %d at %d; cells %d / %d" % (parent, axis, at, len(points - high), len(high)))
        # the new tile first (it takes over its share of the neighbours' slots while they
        # still hold the parent's old addresses)
        halves[ntile] = {"parent": root[parent], "sides": osm_tile.HalfSides(base, axis, at, False),
                         "takes_over": takes_over[root[parent]]}
        halves[ptile] = dict(halves.get(ptile, {}), parent=root[parent], sides=osm_tile.HalfSides(base, axis, at, True))
    P.finish(progress, "split")
    roots = list(dict.fromkeys(root[p] for p, _ in pairs))
    of_root = {r: ["ED722_" + c for _, c in pairs if root[c] == r] for r in roots}
    order = [t for r in roots for t in of_root[r] + ["ED722_" + r]]     # each tile's new pieces, then the tile
    view = overlay(disc, replaced, added)
    if clips is not None:
        clips = dict(clips, **{"ED722_" + code: clips["ED722_" + root[code]] for _, code in pairs})
    built = osm_xac.build_group(view, order + list(with_tiles), osm, include=include, simplify_m=simplify_m,
                                report=report, spare=spare, progress=progress, halves=halves, workers=workers,
                                cache=cache, clips=clips, max_links=max_links, before_levels=before_levels)
    for name, data in built.items():
        put(name, data)
    # the neighbour table: the tiles each tile's border nodes lead to now
    final = overlay(disc, replaced, added)
    owner = block_owner(tile_table(final), report["extra_blocks"])
    new_tiles = {parts[code]["number"]: "ED722_" + code for _, code in pairs}

    def tile_name(t):
        return new_tiles.get(t) or "ED722_" + table.codes[t]
    xah = bytearray(replaced["ED722.xah"])
    name, sec_at, size = next(s for s in _sections_of(bytes(xah)) if s[0] == "NACHBARN")
    section = bytes(xah[sec_at:sec_at + size])
    before, rows = neighbour_rows(section), neighbour_rows(section)
    touched = []
    final_rows = tile_table(final).rows
    for r in roots:
        touched += [t for t in [numbers[r]] + [numbers[c[6:]] for c in of_root[r]] + before.get(numbers[r], [])
                    if t not in touched]
    for t in touched:
        if all(final_rows[(t, lv)][0] == 0 for lv in (1, 2, 3, 4)):
            continue        # no blocks: a tile without roads, or one a region subset leaves out
            # (on its working view, subset.kept_members, such a tile keeps its old slots)
        now = slot_tiles(final, tile_name(t), owner)
        rows[t] = [x for x in rows.get(t, []) if x in now] + sorted(x for x in now if x not in rows.get(t, []))
    new_section = neighbours_section(section, rows)
    replaced["ED722.xah"] = bytes(xah[:sec_at]) + new_section + bytes(xah[sec_at + size:])

    def member(t):
        name = tile_name(t) + "_1.xac"
        return name, current(name)
    for r in roots:
        number = numbers[r]
        own = [numbers[r]] + [numbers[c[6:]] for c in of_root[r]]
        for c in of_root[r]:
            parts[c[6:]]["neighbours"] = {numbers[c[6:]]: rows.get(numbers[c[6:]], []), number: rows.get(number, [])}
        # the same street in several pieces, in several places or in a tile around: its
        # pieces name each other (the pieces were built with their own names only). The
        # tiles around include the pieces of the other tiles split here.
        pm = members["ED722_" + r + "_1.xac"]
        pm_raw = disc.read(pm.offset, pm.size)
        old_mmi = next(pm_raw[at + 20:at + size] for name, at, size in _sections_of(pm_raw) if name == "ZE-NAMEN-MMI")
        around = [t for t in before.get(number, []) if t not in own]
        around += [t for other in roots if other != r for t in [numbers[other]] + [numbers[c[6:]] for c in of_root[other]]
                   if t not in around]
        linked, both = link_streets(number, old_mmi, {t: (member(t)[1], report[tile_name(t)]["names"]) for t in own},
                                    {t: member(t)[1] for t in around})
        for t, data in linked.items():
            put(member(t)[0], data)
            replaced["ED722.xah"] = _row_offsets(replaced["ED722.xah"], t, data)
        for c in of_root[r]:
            parts[c[6:]]["streets_in_both"] = both
            parts[c[6:]]["street_links_changed"] = sorted(tile_name(t)[6:] for t in linked)
    for r in roots:
        own = [numbers[r]] + [numbers[c[6:]] for c in of_root[r]]
        rep = parts[of_root[r][0][6:]]
        # the place index: a place lists the pieces where it has streets now, which is where
        # it has a street search tree (in the original every town and district of a tile has
        # one); the places above towns are in every piece's table
        places = {}
        for t in own:
            records, classes, mmi = _names_of(member(t)[1])
            at, size = unpack_from(">2I", mmi, 16)
            tree_roots = {root_id for _, root_id in name_order._envelope(mmi[at - 20:at - 20 + size])}
            listed = [(rec.text, classes[rec.row] & 255) for i, rec in enumerate(records)
                      if classes[rec.row] & 255 < TOWN_CLASS or (classes[rec.row] & 255 < 10 and i in tree_roots)]
            places[t] = set(listed) | {text for text, _ in listed}

        def which(rec, places=places, own=own):
            found = [(rec.text, rec.identity.class_code & 255) in places[t] for t in own]
            if not any(found):
                found = [rec.text in places[t] for t in own]
            return tuple(found) if any(found) else (True,) * len(own)
        ort = "ED722_%d.ort" % rep["region"]
        replaced[ort], changed = tile_add.ort_with_tile(current(ort), rep["region"], own[0], own[1:], which)
        for c in of_root[r]:
            parts[c[6:]]["places"] = changed
    return replaced, added, report["extra_blocks"]
