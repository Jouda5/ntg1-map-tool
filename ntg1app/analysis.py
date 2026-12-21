"""What the app knows about an opened disc: its profile, regions and countries, which
ground each tile owns (cached per disc), the preview map and size estimates.

Everything here reads the user's disc through ``ntg1``; nothing is computed from data
shipped with the app (the app contains no map data)."""
from __future__ import annotations

import hashlib
import os
import re
from typing import Optional

from ntg1 import subset as ss
from ntg1 import subset_gdb as sg

from . import paths

K = 4                                   # preview pixel = K x K cells of 1 km
LABELS = {"ED722": "Europe V19, 2017/2018 (ED722)", "ED423": "Europe V16 (ED423)"}
CAPACITY = 4700372992                   # single-layer DVD+-R


def release(disc) -> str:
    """The map release code from the tile table's name (``ED722.xah`` -> ``ED722``)."""
    for m in disc.members:
        if m.name.endswith(".xah") and re.match(r"^ED\d+\.xah$", m.name):
            return m.name[:-4]
    return ""


def software(disc) -> str:
    """Digits of the navigation software archive ``E10-40_<n>_EU.DB``."""
    for c in disc.containers:
        m = re.match(r"^E10-40_(\d+)_", c.name)
        if m:
            return m.group(1)
    return ""


def fingerprint(disc) -> str:
    """SHA-1 of the sorted manifest lines: the same for every copy of the same disc."""
    lines = sorted("%s %s" % (k, v) for k, v in disc.expectedMD5.items())
    return hashlib.sha1("\n".join(lines).encode("utf-8")).hexdigest()


def profile(disc) -> dict:
    ok, reason = ss.supported(disc)
    code = release(disc)
    manifest = next((c.name for c in disc.containers if c.kind == "md5"), "")
    return {"path": disc.path, "size": disc.size, "supported": ok, "reason": reason,
            "release": code, "label": LABELS.get(code, code or "unknown"),
            "software": software(disc), "manifest": manifest,
            "manifest_files": len(disc.expectedMD5), "members": len(disc.members),
            "tiles": sum(1 for m in disc.members if m.name.endswith("_1.xac")),
            "fingerprint": fingerprint(disc) if disc.expectedMD5 else ""}


def load_or_build_cells(disc, table, gdb, fp: str, progress=None) -> dict:
    """The ownership cells of every tile: from the cache folder when there, else read
    from the disc (the slow part, 1-3 minutes) and saved."""
    path = paths.analysis_path(fp) if fp else None
    if path and os.path.exists(path):
        try:
            return sg.load_cells(path)
        except Exception:
            try:
                os.remove(path)
            except OSError:
                pass
    cells = sg.raster_cells(disc, table, gdb, progress=progress)
    if path:
        tmp = path + ".tmp.npz"
        try:
            sg.save_cells(tmp, cells)
            os.replace(tmp, path)
        except OSError:
            pass
    return cells


def country_raster(cells: dict, codes: list, index: dict, rows: int, cols: int, k: int = K):
    """uint8 image, one pixel per k x k cells, value = the highest country index there
    (so small countries keep a pixel), 0 = no ground; row 0 = north."""
    import numpy as np
    full = np.zeros((rows, cols), dtype=np.uint8)
    for t, (gx, gy) in cells.items():
        full[gy, gx] = index[codes[t][:2]]
    h, w = rows // k, cols // k
    small = full[:h * k, :w * k].reshape(h, k, w, k).max(axis=(1, 3))
    return np.ascontiguousarray(small[::-1])


def label_positions(img, n: int) -> dict:
    """{country index: [x, y]}: the mean pixel of each country, moved to the nearest pixel
    of that country when the mean falls outside it; countries without a pixel are left
    out."""
    import numpy as np
    out = {}
    for i in range(1, n + 1):
        ys, xs = np.nonzero(img == i)
        if not len(xs):
            continue
        mx, my = int(round(xs.mean())), int(round(ys.mean()))
        if img[my, mx] != i:
            j = int(np.argmin((xs - mx) ** 2 + (ys - my) ** 2))
            mx, my = int(xs[j]), int(ys[j])
        out[i] = [mx, my]
    return out


class Analysis:
    """Regions, countries, ownership cells and the preview of one disc."""

    def __init__(self, disc, table, gdb, cells: dict):
        import numpy as np
        self.table, self.gdb, self.cells = table, gdb, cells
        self.rows, self.cols = sg._grid(gdb)
        codes = sorted({c[:2] for c in table.codes})
        self.index = {c: i + 1 for i, c in enumerate(codes)}
        self.preview = country_raster(cells, table.codes, self.index, self.rows, self.cols)
        labels = label_positions(self.preview, len(codes))
        info = ss.regions(disc, table)
        blocks = {}
        for (t, _lv), (count, _first) in table.rows.items():
            r = table.region.get(t)
            if r is not None:
                blocks[r] = blocks.get(r, 0) + count
        self.regions = []
        for r in sorted(info):
            e = info[r]
            by_size = sorted(e["countries"].items(), key=lambda kv: (-kv[1], kv[0]))
            self.regions.append({"id": r, "countries": [c for c, _ in by_size],
                                 "country_tiles": dict(by_size), "tiles": e["tiles"],
                                 "road_bytes": e["xac_bytes"], "blocks": blocks.get(r, 0)})
        region_of = {c: r["id"] for r in self.regions for c in r["countries"]}
        tiles_of, bytes_of = {}, {}
        sizes = {m.name: m.size for m in disc.members}
        for c in table.codes:
            tiles_of[c[:2]] = tiles_of.get(c[:2], 0) + 1
            bytes_of[c[:2]] = bytes_of.get(c[:2], 0) + sum(sizes.get("ED722_%s_%d.xac" % (c, k), 0) for k in (1, 2))
        # the original road data of each country (its routing members), for the size
        # estimate of an OpenStreetMap build (osm.growth)
        self.road_bytes = bytes_of
        self.countries = [{"code": c, "index": self.index[c], "region": region_of.get(c),
                           "tiles": tiles_of.get(c, 0), "road_bytes": bytes_of.get(c, 0),
                           "label_px": labels.get(self.index[c])}
                          for c in codes]
        self.pixels = {i: int(n) for i, n in enumerate(np.bincount(self.preview.ravel(), minlength=len(codes) + 1))}
        self.layer0 = None              # [(cluster, key, bounds)] of layer-0 tiles, on demand

    @property
    def all_regions(self) -> set:
        return {r["id"] for r in self.regions}

    def to_json(self) -> dict:
        h, w = self.preview.shape
        return {"ready": True, "regions": self.regions, "countries": self.countries,
                "preview": {"width": int(w), "height": int(h), "km_per_px": K,
                            "url": "/api/preview/countries.png"}}

    # -- estimate ------------------------------------------------------------------------
    def blanking(self, keep_tiles: set):
        """(replace, report) of ``subset_gdb.blank_tiles`` for a selection."""
        kept, removed = sg.ownership_from_cells(self.cells, keep_tiles, self.gdb)
        return sg.blank_tiles(self.gdb, kept, removed)

    def estimate(self, disc, regions: set, gdb: bool, keep_trailing: bool) -> tuple:
        """(estimate as in docs/APP.md section 6.5, replace dict or None)."""
        s = ss.Subset(set(regions), self.table)
        everything = set(regions) == self.all_regions
        replace, report = None, None
        if gdb and not everything:
            replace, report = self.blanking(s.keep)
        size = ss.estimate_size(disc, s, report, keep_trailing)
        out = {"iso_bytes": size, "source_bytes": disc.size, "capacity_bytes": CAPACITY,
               "tiles": len(s.keep), "blocks": len(s.bmap), "countries": sorted(s.country_codes()),
               "everything": everything, "gdb": None}
        if report is not None:
            out["gdb"] = {"layer0_blanked": report.get("layer 0", {}).get("tiles blanked", 0),
                          "layer1_blanked": report.get("layer 1", {}).get("tiles blanked", 0),
                          "bytes_saved": sum(v["bytes"] - len(sg.EMPTY_TILE) * v["tiles blanked"]
                                             for v in report.values())}
        return out, replace

    def coverage(self, replace: Optional[dict]):
        """uint8 image on the preview grid: 1 = detailed map kept, 2 = will be blank."""
        import numpy as np
        if self.layer0 is None:
            L = self.gdb.layer(0)
            tiles = []
            for c in L.clusters:
                if c.empty:
                    continue
                entries, _ = self.gdb.cluster(L, c.index)
                for e in entries:
                    if e.size > len(sg.EMPTY_TILE):
                        tiles.append((c.index, e.key, self.gdb.tile_bounds(L, e)))
            self.layer0 = tiles
        h, w = self.preview.shape
        img = np.zeros((h, w), dtype=np.uint8)
        hdr = self.gdb.header
        cell = sg.CELL * K
        blank = []
        for ci, key, (x0, y0, x1, y1) in self.layer0:
            px0 = max(0, (x0 - hdr.min_x) // cell)
            px1 = min(w, -(-(x1 - hdr.min_x) // cell))
            by0 = max(0, (y0 - hdr.min_y) // cell)
            by1 = min(h, -(-(y1 - hdr.min_y) // cell))
            if px1 <= px0 or by1 <= by0:
                continue
            box = (h - by1, h - by0, px0, px1)
            if replace and (0, ci, key) in replace:
                blank.append(box)
            else:
                img[box[0]:box[1], box[2]:box[3]] = 1
        for r0, r1, c0, c1 in blank:
            img[r0:r1, c0:c1] = 2
        return img


def build_analysis(disc, fp: str, progress=None) -> Analysis:
    from ntg1.gdb import GdbFile
    table = ss.tile_table(disc)
    gdb = GdbFile.from_disc(disc)
    cells = load_or_build_cells(disc, table, gdb, fp, progress)
    return Analysis(disc, table, gdb, cells)
