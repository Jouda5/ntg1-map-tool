"""Region subsets: block renumbering and member edits (ntg1/subset.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso

from ntg1 import subset as ss


class RuleTests(unittest.TestCase):
    def test_renumbering(self):
        table = ss.TileTable(["AA00", "BB00", "CC00"],
                             {(0, 1): (3, 0), (0, 2): (1, 3), (0, 3): (0, 4), (0, 4): (0, 4),
                              (1, 1): (2, 4), (1, 2): (1, 6), (1, 3): (1, 7), (1, 4): (1, 8),
                              (2, 1): (1, 9), (2, 2): (1, 10), (2, 3): (0, 11), (2, 4): (0, 11)},
                             {0: 0, 1: 1, 2: 0})
        rows, bmap = ss.renumbering(table, {0, 2})
        self.assertEqual(bmap, {0: 0, 1: 1, 2: 2, 3: 3, 9: 4, 10: 5})
        self.assertEqual([rows[(1, lv)] for lv in (1, 2, 3, 4)], [(0, 4)] * 4)   # removed: next number
        self.assertEqual(rows[(0, 3)], (0, 4))
        self.assertEqual(rows[(2, 4)], (0, 6))

    def test_renumbering_with_added_blocks(self):
        table = ss.TileTable(["AA00", "BB00"],
                             {(0, 1): (2, 0), (0, 2): (1, 2), (0, 3): (0, 3), (0, 4): (0, 3),
                              (1, 1): (2, 3), (1, 2): (1, 5), (1, 3): (1, 6), (1, 4): (0, 7)},
                             {0: 0, 1: 0})
        self.assertEqual(ss.spare_blocks(table)[:2], [7, 8])
        self.assertEqual(ss.spare_blocks(table)[-1], 0xFFFE)
        rows, bmap = ss.renumbering(table, {0, 1}, {(0, 1): [7, 8]})     # tile 0 grew by two
        self.assertEqual(bmap, {0: 0, 1: 1, 7: 2, 8: 3, 2: 4, 3: 5, 4: 6, 5: 7, 6: 8})
        self.assertEqual(rows[(0, 1)], (4, 0))
        self.assertEqual([rows[(1, lv)] for lv in (1, 2, 3, 4)], [(2, 5), (1, 7), (1, 8), (0, 9)])
        # the same from a table read from a working view, whose rows count the added blocks
        with_rows = lambda more: dict(list(table.rows.items()) + list(more.items()))
        view = ss.TileTable(table.codes, with_rows({(0, 1): (4, 0)}), table.region)
        self.assertEqual(ss.renumbering(view, {0, 1}, {(0, 1): [7, 8]}, counted=True), (rows, bmap))
        # ... and may count fewer blocks than before (a half of a split tile) or hold a new tile
        view = ss.TileTable(["AA00", "BB00", "ZZ00"], with_rows({(1, 1): (1, 3), (2, 1): (2, 20), (2, 2): (1, 22),
                                                                 (2, 3): (0, 0), (2, 4): (0, 0)}), {0: 0, 1: 0, 2: 0})
        rows2, bmap2 = ss.renumbering(view, {0, 1, 2}, counted=True)
        self.assertEqual(bmap2, {0: 0, 1: 1, 2: 2, 3: 3, 5: 4, 6: 5, 20: 6, 21: 7, 22: 8})
        self.assertEqual((rows2[(1, 1)], rows2[(2, 1)], rows2[(2, 2)]), ((1, 3), (2, 6), (1, 8)))
        from ntg1.core import InvalidError
        with self.assertRaises(InvalidError):
            ss.renumbering(table, {0, 1}, {(0, 1): [5]})                 # a number in use
        with self.assertRaises(InvalidError):
            ss.renumbering(table, {0}, {(1, 1): [7]})                    # a tile that is left out


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()
        cls.table = ss.tile_table(cls.disc)
        cls.members = {m.name: m for m in cls.disc.members}

    def raw(self, name):
        m = self.members[name]
        return self.disc.read(m.offset, m.size)

    def test_regions(self):
        self.assertEqual((len(self.table.codes), self.table.total), (2905, 64729))
        r = ss.regions(self.disc, self.table)
        self.assertEqual(len(r), 16)
        self.assertEqual(dict(r[3]["countries"]), {"LU": 3})
        self.assertEqual(dict(r[0]["countries"]), {"FR": 502, "MO": 1, "AN": 1})

    def test_everything_kept_changes_nothing(self):
        s = ss.Subset(set(range(16)), self.table)
        for name in ("ED722_LU00_1.xac", "ED722_LU01_2.xac", "ED722_3_3.b", "ED722_4.b", "ED722_3.poi", "ED722.xah"):
            self.assertEqual(s.rewrite(name, self.raw(name)), self.raw(name), name)

    def test_luxembourg_alone(self):
        from ntg1 import xac_relayout as xr
        s = ss.Subset({3}, self.table)
        rewrite, remove = s.member_plan(self.disc)
        self.assertEqual(sorted(n for n in rewrite if not n.endswith(".xac")),
                         ["ED722.xah", "ED722_3.poi", "ED722_3_3.b", "ED722_3_4.b", "ED722_4.b"])
        self.assertIn("ED722_BE0W_1.xac", remove)
        self.assertIn("ED722_0_3.v", remove)
        empty = ss.empty_unit_names(self.raw("ED722_4.b"))
        new = {n: s.rewrite(n, self.raw(n), empty) for n in rewrite}
        self.assertEqual(ss.patch_global_pois(self.raw("ED722_3.poi"), s.bmap)[1], 0)
        view = xr.overlay(self.disc, new)
        table = ss.tile_table(view)
        self.assertEqual(table.total, 63)
        res = ss.check(view, sorted(s.keep), table)
        self.assertEqual(res["blocks"], 63)
        self.assertGreater(res["slots"], 1000)          # every slot inside Luxembourg resolves
        self.assertGreater(res["empty slots"], 2000)    # slots into Belgium, France, Germany cut


if __name__ == "__main__":
    unittest.main()
