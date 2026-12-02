"""Region subsets: destination-entry country lists (ntg1/subset_lit.py) and blanked map
tiles (ntg1/subset_gdb.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso

from ntg1 import subset_gdb as sg
from ntg1 import subset_lit as sl

WEST = {"FR", "MO", "AN", "BE", "NL", "LU", "CH", "LI", "DE"}


class LitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        from ntg1.lit import LitFile
        cls.lit = LitFile.from_disc(disc())

    def test_country_codes(self):
        codes = sl.country_blocks(self.lit)
        self.assertEqual(len(codes), 38)
        self.assertEqual((codes["AB"], codes["MO"], codes["VA"], codes["DE"]), (23, 12916, 20265, 1560))

    def test_keeping_every_country_changes_nothing(self):
        out, report = sl.cut_countries(self.lit, set(sl.country_blocks(self.lit)))
        self.assertEqual(out[0], self.lit.block(0))
        self.assertEqual(out[1], self.lit.block(1))
        self.assertEqual(report["countries cut"], 0)

    def test_west(self):
        from ntg1.lit_records import decode_block
        out, report = sl.cut_countries(self.lit, WEST)
        self.assertEqual(report["countries kept"], 9)
        self.assertEqual(sl.check(out, self.lit, WEST), {"names": report["names"], "countries": 9})
        b0 = decode_block(self.lit.schema(), out[0], 0)
        root = b0.records[0]
        self.assertEqual({root.get(64, item=i) for i in range(len(root.items))}, {0, 9})
        indexes = [r for r in b0.records if r.type == 50]
        self.assertEqual(len(indexes), 2)
        for r in indexes:                       # each letter points at a name with that letter
            depth = 0 if r.get(81) is None else 1
            for j in range(len(r.items)):
                rec, i = b0.entry(r.get(60, item=j).entry)
                if rec.type == 50:
                    continue
                name = b0.names(rec)[0 if i is None else i]
                self.assertEqual(ord(name[depth]), sl._letter_bytes(r.get(83, item=j))[0], name)


class GdbTests(unittest.TestCase):
    def test_luxembourg_window(self):
        require_iso()
        from tests.support import disc
        from ntg1.gdb import GdbFile
        from ntg1 import subset as ss
        d = disc()
        table = ss.tile_table(d)
        lu = set(table.tiles_of({3}))
        near = {t for t, c in enumerate(table.codes) if c[:2] in ("BE", "DE", "FR") and t % 4 == 0} | lu
        g = GdbFile.from_disc(d)
        kept, removed = sg.ownership(d, table, lu, g, tiles=near)
        x, y = round(6.13 * 72000), round(49.61 / 0.000009)          # Luxembourg city
        box = (x - 150000, y - 150000, x + 150000, y + 150000)
        replace, report = sg.blank_tiles(g, kept, removed, box=box)
        self.assertGreater(report["layer 0"]["tiles blanked"], 100)
        self.assertGreater(report["layer 1"]["tiles blanked"], 10)
        L = g.layer(0)
        ci = g.cluster_index_at(L, x, y)
        for e in g.cluster(L, ci)[0]:           # the tile over Luxembourg city stays
            x0, y0, x1, y1 = g.tile_bounds(L, e)
            if x0 <= x < x1 and y0 <= y < y1:
                self.assertNotIn((0, ci, e.key), replace)
        far = self.owned_point(d, table, near - lu, x, y, 100000)   # owned by a left-out tile, far away
        ci = g.cluster_index_at(L, *far)
        hit = [e for e in g.cluster(L, ci)[0] if e.size > 8 and
               g.tile_bounds(L, e)[0] <= far[0] < g.tile_bounds(L, e)[2] and
               g.tile_bounds(L, e)[1] <= far[1] < g.tile_bounds(L, e)[3]]
        self.assertTrue(hit and all((0, ci, e.key) in replace for e in hit))
        self.assertTrue(all(v == sg.EMPTY_TILE for v in replace.values()))

    @staticmethod
    def owned_point(d, table, tiles, x, y, distance):
        """Centre of a 1 km cell owned by one of ``tiles``, between ``distance`` and
        1.4 ``distance`` from (x, y) in both axes."""
        from ntg1 import rasterinfos as ri
        members = {m.name: m for m in d.members}
        for t in sorted(tiles):
            m = members["ED722_%s_1.xac" % table.codes[t]]
            s = next(s for s in d.inspect(m).sections if s.name == "RASTERINFOS")
            r = ri.decode(d.read(m.offset + s.offset + 20, s.size - 20))
            for c, row in sorted(r.owned):
                px, py = r.box[0] + 1000 * c + 500, r.box[1] + 1000 * row + 500
                if distance <= max(abs(px - x), abs(py - y)) <= 1.4 * distance:
                    return px, py
        raise AssertionError("no owned cell at that distance")


if __name__ == "__main__":
    unittest.main()
