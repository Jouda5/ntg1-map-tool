"""Map display (GDB) for a region subset: detailed map tiles of left-out areas are blanked
(ROADMAP M6b).

Every cluster of every layer must stay completely covered by tiles (docs/SUBSETS.md), so
tiles are not removed: a tile of a left-out area is replaced by the native empty tile
(``0006 0008 0000 0000``: string table at 6 with no strings, attribute table at 8, no
elements), which the original already uses in layer 0 for 786 empty areas.

Which ground belongs to whom comes from the XAC tiles: the ``RASTERINFOS`` of every
detailed tile marks the 1 km cells it owns, and the cells of all tiles partition the map
(ntg1/rasterinfos.py). A GDB tile is blanked when it touches ground owned by left-out
tiles and none owned by kept tiles (kept ground widened by ``MARGIN`` cells, so tiles
along the cut keep both sides). Tiles on open sea or outside the map touch no owned
ground and stay, as do the overview layers: only ``LAYERS`` (0 and 1, map scales up to
1:150,000, 98 % of the GDB's 1.17 GB of tiles) are blanked. Zoomed out further, the map
still shows all of Europe.
"""
from __future__ import annotations

from typing import Optional

EMPTY_TILE = bytes.fromhex("0006000800000000")
LAYERS = (0, 1)
CELL = 1000
MARGIN = 1                      # cells of extra kept ground around the kept area


def _grid(gdb) -> tuple:
    h = gdb.header
    return (h.max_y - h.min_y) // CELL + 3, (h.max_x - h.min_x) // CELL + 3


def raster_cells(disc, table, gdb, tiles=None, progress=None) -> dict:
    """{tile number: (gx, gy)}: int32 arrays of the grid cells (1 km, origin at the GDB's
    lower-left corner) a detailed tile owns, from its ``RASTERINFOS``. Tiles with an empty
    raster are left out. ``tiles`` limits the tiles read (all by default);
    ``progress(done, total, tile code)`` is called per tile and may raise to stop.

    This is the slow part of ``ownership`` (every tile's raster is read); the result
    depends only on the disc, so it can be cached (``save_cells``)."""
    import numpy as np
    from . import rasterinfos as ri
    h = gdb.header
    rows, cols = _grid(gdb)
    members = {m.name: m for m in disc.members}
    out, n = {}, len(table.codes)
    for t, code in enumerate(table.codes):
        if progress:
            progress(t, n, code)
        if tiles is not None and t not in tiles:
            continue
        m = members.get("ED722_%s_1.xac" % code)
        if m is None:
            continue
        sec = next((s for s in disc.inspect(m).sections if s.name == "RASTERINFOS"), None)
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


def ownership_from_cells(cells: dict, keep_tiles: set, gdb) -> tuple:
    """(kept, removed): summed-area tables of the 1 km cells owned by kept and by
    left-out tiles (``cells`` from ``raster_cells``), on a grid from the GDB's lower-left
    corner. Kept ground is widened by ``MARGIN`` cells."""
    import numpy as np
    rows, cols = _grid(gdb)
    grids = {True: np.zeros((rows, cols), dtype=bool), False: np.zeros((rows, cols), dtype=bool)}
    for t, (gx, gy) in cells.items():
        g = grids[t in keep_tiles]
        for dx in (0, 1):               # a cell off the grid's alignment touches up to 4
            for dy in (0, 1):
                g[gy + dy, gx + dx] = True
    kept = grids[True]
    for _ in range(MARGIN):
        k = kept.copy()
        k[1:, :] |= kept[:-1, :]
        k[:-1, :] |= kept[1:, :]
        k[:, 1:] |= kept[:, :-1]
        k[:, :-1] |= kept[:, 1:]
        kept = k

    def sat(g):
        s = np.zeros((rows + 1, cols + 1), dtype=np.int32)
        s[1:, 1:] = g.astype(np.int32).cumsum(0).cumsum(1)
        return s
    return sat(kept), sat(grids[False])


def ownership(disc, table, keep_tiles: set, gdb, tiles=None):
    """(kept, removed): summed-area tables of the 1 km cells owned by kept and by
    left-out tiles, on a grid from the GDB's lower-left corner. ``tiles`` limits the tiles
    read (all by default)."""
    return ownership_from_cells(raster_cells(disc, table, gdb, tiles), keep_tiles, gdb)


CELLS_FORMAT = 1


def save_cells(path: str, cells: dict) -> None:
    """Write ``raster_cells`` output to an ``.npz`` file (about 1 MB for the V19 disc).
    Grid coordinates fit in int16 (the grid is about 5,900 x 5,100 cells)."""
    import numpy as np
    tiles = np.array(sorted(cells), dtype=np.int32)
    counts = np.array([len(cells[t][0]) for t in tiles], dtype=np.int32)
    gx = np.concatenate([cells[t][0] for t in tiles]) if len(tiles) else np.zeros(0, np.int32)
    gy = np.concatenate([cells[t][1] for t in tiles]) if len(tiles) else np.zeros(0, np.int32)
    if len(gx) and (gx.max() > 32767 or gy.max() > 32767 or gx.min() < 0 or gy.min() < 0):
        raise ValueError("grid cells do not fit in int16")
    with open(path, "wb") as f:
        np.savez_compressed(f, format=np.array([CELLS_FORMAT], dtype=np.int32), tiles=tiles,
                            counts=counts, gx=gx.astype(np.int16), gy=gy.astype(np.int16))


def load_cells(path: str) -> dict:
    """Read a file written by ``save_cells``."""
    import numpy as np
    with np.load(path) as z:
        if int(z["format"][0]) != CELLS_FORMAT:
            raise ValueError("cells file of another format")
        # read each array once: an NpzFile decompresses an array every time it is indexed
        tiles, counts, gx, gy = z["tiles"], z["counts"], z["gx"], z["gy"]
    if len(tiles) != len(counts) or int(counts.sum()) != len(gx) or len(gx) != len(gy):
        raise ValueError("cells file is inconsistent")
    gx, gy = gx.astype(np.int32), gy.astype(np.int32)
    out, at = {}, 0
    for t, n in zip(tiles.tolist(), counts.tolist()):
        out[t] = (gx[at:at + n], gy[at:at + n])
        at += n
    return out


def _count(s, gdb, box) -> int:
    h = gdb.header
    rows, cols = s.shape[0] - 1, s.shape[1] - 1
    x0 = min(max((box[0] - h.min_x) // CELL, 0), cols)
    y0 = min(max((box[1] - h.min_y) // CELL, 0), rows)
    x1 = min(max(-(-(box[2] - h.min_x) // CELL), 0), cols)
    y1 = min(max(-(-(box[3] - h.min_y) // CELL), 0), rows)
    if x1 <= x0 or y1 <= y0:
        return 0
    return int(s[y1, x1] - s[y0, x1] - s[y1, x0] + s[y0, x0])


def blank_tiles(gdb, kept, removed, layers=LAYERS, box=None) -> tuple:
    """({(layer, cluster, tile key): EMPTY_TILE}, report) for ``gdb_writer.build_gdb``.
    ``box`` (x0, y0, x1, y1) limits the clusters looked at."""
    replace, report = {}, {}
    for L in gdb.layers():
        if L.index not in layers:
            continue
        n = size = 0
        wanted = set(gdb.clusters_in(L, *box)) if box else None
        for c in L.clusters:
            if c.empty or (wanted is not None and c.index not in wanted):
                continue
            entries, _ = gdb.cluster(L, c.index)
            for e in entries:
                if e.size <= len(EMPTY_TILE):
                    continue
                bounds = gdb.tile_bounds(L, e)
                if _count(removed, gdb, bounds) and not _count(kept, gdb, bounds):
                    replace[(L.index, c.index, e.key)] = EMPTY_TILE
                    n += 1
                    size += e.size
        report["layer %d" % L.index] = {"tiles blanked": n, "bytes": size}
    return replace, report


def cut(disc, table, keep_tiles: set, gdb=None, cells=None, progress=None, tiles: Optional[dict] = None,
        refs=None) -> tuple:
    """(new GDB bytes, report). ``cells``: ``raster_cells`` output, read from the disc when
    not given. ``progress(done, total, detail)``: over tiles while the rasters are read,
    then over bytes of the new GDB (the total is computed from the blanked tiles, so it
    can be a few bytes off the final size); it may raise to stop. ``tiles``: other
    replacement tiles (``gdb_writer.build_gdb``'s ``replace``: roads from OSM, for
    example); a tile that is blanked stays blank. ``refs``: the route reference tables
    for the new disc's numbering (``gdb_writer.build_gdb``)."""
    from .gdb import GdbFile
    from .gdb_writer import build_gdb
    gdb = gdb or GdbFile.from_disc(disc)
    if cells is None:
        cells = raster_cells(disc, table, gdb, progress=progress)
    kept, removed = ownership_from_cells(cells, keep_tiles, gdb)
    blank, report = blank_tiles(gdb, kept, removed)
    replace = dict(tiles or {})
    if tiles:
        report["OSM tiles kept blank"] = sum(1 for k in blank if k in replace)
    replace.update(blank)
    if progress is None:
        return b"".join(build_gdb(gdb, replace, refs=refs)), report
    size = gdb.size if gdb.size is not None else 0
    total = max(1, size - sum(v["bytes"] - len(EMPTY_TILE) * v["tiles blanked"] for v in report.values()
                              if isinstance(v, dict)))
    parts, done = [], 0
    progress(0, total, "map display")
    for chunk in build_gdb(gdb, replace, refs=refs):
        parts.append(chunk)
        done += len(chunk)
        progress(min(done, total), total, "map display")
    progress(total, total, "map display")
    return b"".join(parts), report


def check(gdb_new, gdb_old, replace_keys: Optional[set] = None, sample: int = 0) -> dict:
    """Compare a cut GDB with the original: same layers and clusters, every tile either
    unchanged or the empty tile (and empty exactly where ``replace_keys`` says)."""
    res = {"tiles": 0, "empty": 0, "unchanged": 0}
    for Ln, Lo in zip(gdb_new.layers(), gdb_old.layers()):
        if len(Ln.clusters) != len(Lo.clusters):
            raise ValueError("layer %d: cluster count differs" % Ln.index)
        for cn, co in zip(Ln.clusters, Lo.clusters):
            if co.empty:
                continue
            en, _ = gdb_new.cluster(Ln, cn.index)
            eo, _ = gdb_old.cluster(Lo, co.index)
            if [e.key for e in en] != [e.key for e in eo]:
                raise ValueError("layer %d cluster %d: tiles differ" % (Ln.index, cn.index))
            for a, b in zip(en, eo):
                res["tiles"] += 1
                new = gdb_new.read(a.offset, a.size)
                if replace_keys is not None and (Ln.index, cn.index, a.key) in replace_keys:
                    if new != EMPTY_TILE:
                        raise ValueError("tile %x was not blanked" % a.key)
                    res["empty"] += 1
                elif a.size == b.size and (sample == 0 or res["tiles"] % sample == 0):
                    if new != gdb_old.read(b.offset, b.size):
                        raise ValueError("tile %x changed" % a.key)
                    res["unchanged"] += 1
                elif new == EMPTY_TILE and b.size > len(EMPTY_TILE):
                    res["empty"] += 1
                elif a.size != b.size:
                    raise ValueError("tile %x changed size" % a.key)
    return res
