"""Adding a tile to the disc (ntg1/tile_add.py)."""
from __future__ import annotations

import os
import unittest
from struct import pack, unpack_from

from tests.support import require_iso

from ntg1 import tile_add as ta

OSM_LU = os.path.expanduser("~/.cache/ntg1/osm/luxembourg-latest.osm.pbf")


def _gr(region, tiles):
    return b"GR" + pack(">HHH", 8 + 2 * len(tiles), region, len(tiles)) + pack(">%dH" % len(tiles), *tiles)


def _ld(key, region, tiles):
    return b"LD" + pack(">HHBBIH", 14 + 2 * len(tiles), key, region, 3, 0x1234, len(tiles)) + pack(">%dH" % len(tiles), *tiles)


def _fe(grs, lds):
    body = b"".join(grs)
    body += bytes(-(36 + len(body)) % 4)
    payload = pack(">HHHHIHH", 4, 0, 36, len(grs), 36 + len(body), len(lds), 0) + body + b"".join(lds)
    payload += bytes(-len(payload) % 4)
    return b"FE GRUPPEN      " + pack(">I", len(payload)) + payload


class RuleTests(unittest.TestCase):
    def test_groups(self):
        fe = _fe([_gr(0, [0, 1, 4]), _gr(1, [2, 3])], [_ld(7, 0, [0, 1]), _ld(9, 0, [4]), _ld(8, 1, [2, 3])])
        self.assertEqual(ta.groups_with_tile(fe, 5, 0, 9),
                         _fe([_gr(0, [0, 1, 4, 5]), _gr(1, [2, 3])], [_ld(7, 0, [0, 1]), _ld(9, 0, [4, 5]), _ld(8, 1, [2, 3])]))
        self.assertEqual(ta.groups_with_tile(fe, 5, 1, 8),
                         _fe([_gr(0, [0, 1, 4]), _gr(1, [2, 3, 5])], [_ld(7, 0, [0, 1]), _ld(9, 0, [4]), _ld(8, 1, [2, 3, 5])]))
        from ntg1.core import InvalidError
        with self.assertRaises(InvalidError):
            ta.groups_with_tile(fe, 3, 0, 9)                # not the largest number
        with self.assertRaises(InvalidError):
            ta.groups_with_tile(fe, 5, 2, 9)                # no such region

    def test_neighbour_row(self):
        def section(words):
            body = pack(">HH", 1, 0) + pack(">%dH" % len(words), *words)
            return b"NACHBARN        " + pack(">I", len(body)) + body
        F = 0xFFFF
        # rows 0: [1], 1: [0]; the disc pads with FFFF words to four bytes
        self.assertEqual(ta.neighbours_with_row(section([0, 1, F, 1, 0, F]), 2, ()), section([0, 1, F, 1, 0, F, 2, F]))
        self.assertEqual(ta.neighbours_with_row(section([0, 1, F, 1, 0, F, 2, F]), 3, (1, 0)),
                         section([0, 1, F, 1, 0, F, 2, F, 3, 1, 0, F]))
        self.assertEqual(ta.neighbours_with_row(section([0, F, 1, F, F, F]), 2, (1,)), section([0, F, 1, F, 2, 1, F, F]))

    def test_container(self):
        def container(units, b):
            stride = 16 if b else 12
            head_len = 24 + stride * len(units)
            body, entries = b"", []
            for tile, data, names in units:
                smart = b"SMART XAC HEADER" + pack(">IHH", 4, 1, tile)
                at = head_len + len(body) + len(smart)
                entries.append(pack(">HHII", tile, 0, at, len(data)) + (pack(">I", len(names)) if b else b""))
                body += smart + data + (names if b else b"")
            return b"VERYSMART XAC HD" + pack(">IHH", head_len - 20, 1, len(units)) + b"".join(entries) + body
        for b in (True, False):
            raw = container([(5, b"A" * 8, b"NN"), (7, b"B" * 12, b"NN")], b)
            self.assertEqual(ta.container_with_tile(raw, 9, b, b"empty"),
                             container([(5, b"A" * 8, b"NN"), (7, b"B" * 12, b"NN"), (9, b"", b"empty")], b))


    def test_rasters(self):
        from ntg1 import rasterinfos as ri
        pts = {(91, 900), (1091, 900), (1091, 2900)}
        r = ta.raster_of(pts)
        self.assertEqual((r.box, r.cols, r.rows), ((91, 900, 4091, 5900), 2, 3))      # two cells wider and higher
        self.assertEqual(ta.owned_points(ri.decode(ri.encode(r))), pts)
        self.assertEqual((ta.raster_of(set()).cols, ta.raster_of(set()).rows), (0, 0))

    def test_half_sides(self):
        from types import SimpleNamespace as NS
        from ntg1.osm_tile import HalfSides
        base = NS(inside=lambda p: p[1] < 100)                  # the tile's area
        west, east = HalfSides(base, 0, 50, True), HalfSides(base, 0, 50, False)
        self.assertEqual([west.inside(p) for p in ((10, 0), (60, 0), (10, 200))], [True, False, False])
        self.assertEqual([east.inside(p) for p in ((10, 0), (60, 0), (60, 200))], [False, True, False])
        self.assertTrue(all(west.half(p) != east.half(p) for p in ((49, 0), (50, 0), (51, 7))))

    def test_a_half_split_again(self):
        from types import SimpleNamespace as NS
        from ntg1.osm_tile import HalfSides
        base = NS(inside=lambda p: p[1] < 100)
        west, east = HalfSides(base, 0, 50, True), HalfSides(base, 0, 50, False)
        south, north = HalfSides(east, 1, 40, True), HalfSides(east, 1, 40, False)     # the east half again
        points = [(10, 0), (60, 0), (60, 50), (10, 50), (60, 200)]
        self.assertEqual([[s.inside(p) for p in points] for s in (west, south, north)],
                         [[True, False, False, True, False], [False, True, False, False, False],
                          [False, False, True, False, False]])
        self.assertEqual([[s.half(p) for p in points[:4]] for s in (west, south, north)],
                         [[True, False, False, True], [False, True, False, False], [False, False, True, False]])
        self.assertEqual((west.stamp(), north.stamp()), ((0, 50, True), (1, 40, False, 0, 50, False)))

    def test_views_nest(self):
        from types import SimpleNamespace as NS
        from ntg1 import xac_relayout as xr
        from ntg1.core import Disc
        disc = Disc.__new__(Disc)
        disc.size = 10
        disc.members = [NS(name="a", offset=0, size=4), NS(name="b", offset=4, size=6)]
        disc.read = lambda start, count: b"AAAABBBBBB"[start:start + count]
        disc.missing = lambda start, length: 0
        one = xr.overlay(disc, {"a": b"new a"})
        two = xr.overlay(one, {"b": b"new b!"}, {"c": (b"added", "a")})
        get = lambda view, name: next(view.read(m.offset, m.size) for m in view.members if m.name == name)
        self.assertEqual([get(two, n) for n in "abc"], [b"new a", b"new b!", b"added"])
        self.assertEqual([get(one, n) for n in "ab"], [b"new a", b"BBBBBB"])


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def test_database_raster(self):
        # ED722.ras: the tile of every 1 km cell; a tile's own RASTERINFOS says the same
        from ntg1 import rasterinfos as ri, subset as ss
        members = {m.name: m for m in self.disc.members}
        m = members["ED722.ras"]
        raw = self.disc.read(m.offset, m.size)
        (x0, y0, cols, rows, cell), _ = ta.db_raster(raw)
        self.assertEqual((cols, rows, cell), (3626, 4890, 1000))
        table = ss.tile_table(self.disc)
        for code in ("LU01", "MO00"):
            t = table.codes.index(code)
            tm = members["ED722_%s_1.xac" % code]
            tile = self.disc.read(tm.offset, tm.size)
            payload = next(tile[at + 20:at + size] for name, at, size in ss._sections_of(tile) if name == "RASTERINFOS")
            r = ri.decode(payload)
            self.assertGreater(len(r.owned), 5)
            for c, rr in r.owned:
                self.assertEqual(ta.raster_tile(raw, r.box[0] + cell * c + 1, r.box[1] + cell * rr + 1), t)
        self.assertEqual(ta.raster_tile(raw, x0 - 5, y0), ta.NO_TILE)

    def test_one_more_tile(self):
        from ntg1 import subset as ss, xac_relayout as xr
        from ntg1.directory import TileDirectory
        report = {}
        replaced, added = ta.add_empty_tile(self.disc, "ZZ00", "LU00", report)
        self.assertEqual((report["number"], report["region"], report["country"]), (2905, 3, 8))
        self.assertEqual(sorted(replaced), ["ED722.xah", "ED722_3_3.b", "ED722_3_3.v", "ED722_3_4.b", "ED722_3_4.v", "ED722_4.b"])
        self.assertEqual(sorted(added), ["ED722_ZZ00_1.xac", "ED722_ZZ00_2.xac"])
        v = xr.overlay(self.disc, replaced, added)
        old, new = ss.tile_table(self.disc), ss.tile_table(v)
        self.assertEqual((len(new.codes), new.codes[-1], new.region[2905], new.total), (2906, "ZZ00", 3, old.total))
        self.assertEqual(new.codes[:-1], old.codes)
        self.assertTrue(all(new.rows[k] == old.rows[k] for k in old.rows))      # every tile keeps its rows
        self.assertEqual([new.rows[(2905, lv)] for lv in (1, 2, 3, 4)], [(0, old.total)] * 4)
        xah = next(m for m in v.members if m.name == "ED722.xah")
        raw = v.read(xah.offset, xah.size)
        secs = {name: raw[at:at + size] for name, at, size in ss._sections_of(raw)}
        self.assertEqual(unpack_from(">I", secs["XACDB HEADER"], 72)[0], 2906)
        grs, lds = ta.group_records(secs["FE GRUPPEN"])
        self.assertEqual([r for _, r in ta.group_records(secs["L3 GRUPPEN"])[0]], [r for _, r in grs])
        tiles = lambda r, head: list(unpack_from(">%dH" % ((len(r) - head) // 2), r, head))
        self.assertEqual(tiles(grs[3][1], 8), [1844, 1845, 1846, 2905])
        self.assertEqual(sum(len(tiles(r, 8)) for _, r in grs), 2906)                 # each tile in one region
        self.assertEqual(sorted(t for _, r in lds for t in tiles(r, 14)), list(range(2906)))     # and one country
        directory = TileDirectory.decode(v)
        self.assertEqual((len(directory.neighbors), directory.neighbors[2905]), (2906, []))
        # the renumbering pass sees the tile and leaves the disc as it is
        s = ss.Subset(set(new.region.values()), new)
        for name in ("ED722_4.b", "ED722_3_3.b", "ED722.xah", "ED722_ZZ00_1.xac", "ED722_LU00_2.xac"):
            m = next(x for x in v.members if x.name == name)
            self.assertEqual(s.rewrite(name, v.read(m.offset, m.size)), v.read(m.offset, m.size), name)
        self.assertEqual(ss.check(v, [2905, 1844], new)["blocks"], 33)


    def test_copy_of_a_tile(self):
        # the scaffold of a split: the empty new tile becomes a copy of its parent
        from ntg1 import name_order, osm_xac as ox, subset as ss, xac_relayout as xr
        from ntg1.geometry import GeometryDecoder
        report = {}
        replaced, added = ta.add_empty_tile(self.disc, "ZZ00", "LU01", report)
        table = ss.tile_table(self.disc)
        clone = ta.clone_tile(xr.overlay(self.disc, replaced, added), "LU01", "ZZ00", ss.spare_blocks(table), report)
        for name, data in clone.items():
            if name in added:
                added[name] = (data, added[name][1])
            else:
                replaced[name] = data
        v = xr.overlay(self.disc, replaced, added)
        new = ss.tile_table(v)
        self.assertEqual([new.rows[(2905, lv)] for lv in (1, 2, 3, 4)], [(4, 64729), (1, 64733), (1, 64734), (1, 64735)])
        self.assertEqual(report["parent_ids"][1], [40132, 40133, 40134, 40135])
        self.assertEqual(ss.check(v, [2905], new)["blocks"], 7)        # its numbers match its rows, its slots resolve
        self.assertEqual(ox.check_levels(v, "ED722_ZZ00"), ox.check_levels(self.disc, "ED722_LU01"))
        get = lambda view, name: next(view.read(m.offset, m.size) for m in view.members if m.name == name)
        mmi = lambda raw: next(raw[at + 20:at + size] for name, at, size in ss._sections_of(raw) if name == "ZE-NAMEN-MMI")
        tiles = lambda raw: {(x >> 16) & 0x7FFF for _, _, vals in name_order.aux_table(mmi(raw)) for x in vals}
        self.assertEqual((tiles(get(self.disc, "ED722_LU01_1.xac")), tiles(get(v, "ED722_ZZ00_1.xac"))), ({1845}, {2905}))
        a = GeometryDecoder.decode(v, next(m for m in v.members if m.name == "ED722_ZZ00_1.xac"))
        self.assertEqual((len(a.points), len(a.edges), a.notes), (4731, 4999, []))

    def test_poi_without_a_road(self):
        from ntg1 import subset as ss, xac_refs
        from ntg1.pois import PoiDecoder
        m = next(x for x in self.disc.members if x.name == "ED722_MO00_1.xac")
        raw = self.disc.read(m.offset, m.size)
        po = next(raw[at + 20:at + size] for name, at, size in ss._sections_of(raw) if name == "LOCAL POIS")
        old = PoiDecoder.decode(po)
        new = PoiDecoder.decode(xac_refs.rebuild_pois(po, lambda i, k, b, o: None if (k == 0 and i % 3 == 0) else (b, o)))
        self.assertEqual(len(new), len(old))
        for i, (a, b) in enumerate(zip(old, new)):
            self.assertEqual((a["x"], a["y"], a["category"], a["cityNameID"], a["z"]),
                             (b["x"], b["y"], b["category"], b["cityNameID"], b["z"]))
            if i % 3 == 0:                                  # the form the disc's own roadless POIs have
                self.assertEqual((b["recordExtra"], b["linkBlock"], b["linkOffset"], b["referenceExtension"]), (6, 0, 0, None))
            else:
                self.assertEqual((a["linkBlock"], a["linkOffset"], a["recordExtra"]), (b["linkBlock"], b["linkOffset"], b["recordExtra"]))


    @unittest.skipUnless(os.environ.get("NTG1_SLOW_TESTS") and os.path.exists(OSM_LU),
                         "set NTG1_SLOW_TESTS=1 (needs the Luxembourg extract; about 6 minutes)")
    def test_split(self):
        """LU01 split in two: both halves from OSM, read back after renumbering."""
        from ntg1.osm_pbf import read_osm
        from ntg1.osm_tile import VEHICLE
        from ntg1 import osm_xac as ox, subset as ss, tile_split, xac_relayout as xr
        from ntg1.geometry import GeometryDecoder
        osm = read_osm(OSM_LU, ways=lambda t: "highway" in t or "addr:housenumber" in t,
                       relations=lambda t: t.get("type") == "restriction",
                       node_tags=lambda t: "addr:housenumber" in t)
        report = {}
        replaced, added, extra = tile_split.split(self.disc, "LU01", "ZZ00", osm, include=VEHICLE - {"service", "track", "pedestrian"},
                                                  simplify_m=3.0, report=report)
        n, p = report["number"], report["parent_number"]
        self.assertEqual((n, p), (2905, 1845))
        self.assertEqual(sum(report["cells"]), 185)
        new, old = report["ED722_ZZ00"], report["ED722_LU01"]
        self.assertEqual(new["border_level1"] + old["border_level1"], 39)        # the old border nodes, divided
        pairs = report["new_border_pairs"]
        self.assertGreater(pairs, 5)
        self.assertGreater(sum(k for lv, k in report["new_border_levels"].items() if lv > 1), 0)
        # renumber what was built and read it back
        v0 = xr.overlay(self.disc, replaced, added)
        table = ss.tile_table(v0)
        s = ss.Subset(set(table.region.values()), table, extra=extra, counted=True)
        rewrite, _ = s.member_plan(v0)
        v = xr.overlay(self.disc, {k: s.rewrite(k, d) if k in rewrite else d for k, d in replaced.items()},
                       {k: (s.rewrite(k, d) if k in rewrite else d, b) for k, (d, b) in added.items()})
        table = ss.tile_table(v)
        for code, rep in (("ZZ00", new), ("LU01", old)):
            levels = ox.check_levels(v, "ED722_" + code)                         # every path expands
            self.assertEqual([levels[k]["paths"] for k in (2, 3, 4)], [rep["level_links"][k] for k in (2, 3, 4)])
            g = GeometryDecoder.decode(v, next(m for m in v.members if m.name == "ED722_%s_1.xac" % code))
            self.assertEqual(len(g.boundaryNodes), rep["border_level1"] + pairs)
            self.assertEqual(ox.check_borders(v, "ED722_" + code)["isolated"], 0)
        # the search tables are divided: a POI is in the half where it lies, a street name in
        # the halves that have a road of it, and the two pieces of a street name each other
        from ntg1 import name_order
        tables, pois = {}, {}
        for code, number in (("ZZ00", n), ("LU01", p)):
            m = next(m for m in v.members if m.name == "ED722_%s_1.xac" % code)
            records, _, mmi = tile_split._names_of(v.read(m.offset, m.size))
            tables[number] = (records, {k: vals for k, _, vals in name_order.aux_table(mmi)})
            pois[code] = GeometryDecoder.decode(v, m).pois
            self.assertTrue(all(q.get("linkRecordOffset") for q in pois[code]))
            self.assertEqual(len(records), 474 + report["ED722_" + code]["new_names"] - report["ED722_" + code]["names_left_out"])
        self.assertEqual(len(pois["ZZ00"]) + len(pois["LU01"]), 112)
        self.assertEqual(new["pois_left_out"] + old["pois_left_out"], 112)
        self.assertGreater(min(new["names_left_out"], old["names_left_out"]), 150)
        self.assertGreater(report["streets_in_both"], 10)
        mutual = 0
        for a, b in ((n, p), (p, n)):
            for k, vals in tables[a][1].items():
                for x in vals:
                    if (x >> 16) & 0x7FFF == b:
                        self.assertEqual(tables[b][0][x & 0xFFFF].text, tables[a][0][k].text)
                        self.assertIn(0x80000000 | a << 16 | k, tables[b][1][x & 0xFFFF])
                        mutual += 1
        self.assertGreaterEqual(mutual, 2 * report["streets_in_both"])
        tiles = [table.codes.index(k[6:10]) for k in list(replaced) + list(added) if k.endswith("_1.xac")]
        res = ss.check(v, tiles, table)                                          # every slot, all four levels
        self.assertGreater(res["slots"], 4500)
        ras = replaced["ED722.ras"]
        for code, number in (("ZZ00", n), ("LU01", p)):
            m = next(m for m in v.members if m.name == "ED722_%s_1.xac" % code)
            pts = ta.owned_points(ta.tile_raster(v.read(m.offset, m.size)))
            self.assertTrue(pts and all(ta.raster_tile(ras, x + 1, y + 1) == number for x, y in pts))
        self.assertIn(n, report["neighbours"][p])
        self.assertIn(p, report["neighbours"][n])
        self.assertGreater(report["places"], 10)
        from ntg1.locality_text import read_locality_text
        lists = [[w & 0x7FFF for w in r.trailer_words] for r in read_locality_text(replaced["ED722_3.ort"], 3).records]
        self.assertTrue(any(n in w and p not in w for w in lists) and any(n in w and p in w for w in lists)
                        and any(p in w and n not in w for w in lists))           # a place lists the halves it is in


class EmptyLevelTests(unittest.TestCase):
    """A tile's unit and row of a level it has nothing at (``osm_xac.empty_unit``): the
    form of the disc's own tiles without that level."""

    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def test_emptied_unit_is_the_native_form(self):
        from struct import unpack_from
        from ntg1 import osm_xac, tile_add
        from ntg1.subset import _sections_of, tile_table
        table = tile_table(self.disc)
        members = {m.name: m for m in self.disc.members}
        has, lacks = table.codes.index("NL15"), table.codes.index("NL14")     # level 4: one block / none
        self.assertEqual((table.rows[(has, 4)][0], table.rows[(lacks, 4)][0]), (1, 0))
        for name in ("ED722_2_4.b", "ED722_4.b", "ED722_2_4.v"):
            b = name.endswith(".b")
            raw = self.disc.read(members[name].offset, members[name].size)
            new = osm_xac.empty_unit(raw, has, b)
            stride = 16 if b else 12
            fmt = ">HHIII" if b else ">HHII"
            count = unpack_from(">H", raw, 22)[0]
            self.assertEqual(unpack_from(">H", new, 22)[0], count)
            native = tile_add._unit_body(raw, lacks, b)
            self.assertEqual(tile_add._unit_body(new, has, b), native)
            for i in range(count):
                old_e, new_e = unpack_from(fmt, raw, 24 + stride * i), unpack_from(fmt, new, 24 + stride * i)
                self.assertEqual(new_e[:2], old_e[:2])
                # the smart header before each unit, and every other unit as it was
                self.assertEqual(new[new_e[2] - 24:new_e[2]], raw[old_e[2] - 24:old_e[2]])
                if old_e[0] != has:
                    self.assertEqual(new_e[3:], old_e[3:])
                    self.assertEqual(tile_add._unit_body(new, old_e[0], b), tile_add._unit_body(raw, old_e[0], b))
            self.assertEqual(len(raw) - len(new), sum(tile_add._unit_body(raw, has, b)[1]) - sum(native[1]))
            _sections_of(new)                   # the sections still follow each other to the end

    def test_emptied_row_is_the_native_form(self):
        from struct import unpack_from
        from ntg1 import osm_xac
        from ntg1.subset import _sections_of, tile_table
        table = tile_table(self.disc)
        m = next(m for m in self.disc.members if m.name == "ED722.xah")
        xah = self.disc.read(m.offset, m.size)
        has, lacks = table.codes.index("NL15"), table.codes.index("NL14")
        new = osm_xac._empty_xah_rows(xah, has, [4], table.empty_row_tail)
        at = next(a for name, a, _ in _sections_of(xah) if name == "XAC-STRUKTUR L4") + 24

        def row(data, t):
            return data[at + 44 * t:at + 44 * t + 44]
        self.assertEqual(row(new, has)[:18], row(xah, lacks)[:18])          # box and count
        self.assertEqual(row(new, has)[20:], row(xah, lacks)[20:])          # the sizes of an empty unit
        self.assertEqual(row(new, has)[18:20], row(xah, has)[18:20])        # the number waits for the renumbering
        changed = [i for i in range(len(xah)) if xah[i] != new[i]]
        self.assertTrue(changed and at + 44 * has <= changed[0] and changed[-1] < at + 44 * has + 44)
        self.assertEqual(tile_table(self._view(new)).rows[(has, 4)][0], 0)

    def _view(self, xah):
        from ntg1.xac_relayout import overlay
        return overlay(self.disc, {"ED722.xah": xah})


if __name__ == "__main__":
    unittest.main()
