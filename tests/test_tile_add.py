"""Adding a tile to the disc (ntg1/tile_add.py)."""
from __future__ import annotations

import unittest
from struct import pack, unpack_from

from tests.support import require_iso

from ntg1 import tile_add as ta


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


if __name__ == "__main__":
    unittest.main()
