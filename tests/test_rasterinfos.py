"""RASTERINFOS: the cells a tile owns (ntg1/rasterinfos.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso

from ntg1 import rasterinfos as ri


class RuleTests(unittest.TestCase):
    def test_round_trip(self):
        r = ri.Raster((533091, 4857900, 540091, 4862900), 5, 3,
                      {(0, 1), (1, 0), (1, 1), (1, 2), (2, 0), (2, 1), (2, 2), (3, 0), (3, 1), (3, 2), (4, 0)})
        data = ri.encode(r)
        self.assertEqual(data[36:].hex(), "8001000180010003000300030001800200000000"[:len(data[36:]) * 2])
        self.assertEqual(ri.decode(data), r)
        self.assertTrue(r.covers(534100, 4858950))
        self.assertFalse(r.covers(533100, 4857950))


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def raster_payload(self, name):
        m = next(x for x in self.disc.members if x.name == name)
        s = next(s for s in self.disc.inspect(m).sections if s.name == "RASTERINFOS")
        return self.disc.read(m.offset + s.offset + 20, s.size - 20)

    def test_tiles_re_encode_and_do_not_overlap(self):
        owned = {}
        for t in ("MO00", "VA01", "LU00", "LU01", "LU02", "PO00"):
            p = self.raster_payload("ED722_%s_1.xac" % t)
            r = ri.decode(p)
            self.assertEqual(ri.encode(r), p)
            owned[t] = {(r.box[0] + 1000 * c, r.box[1] + 1000 * row) for c, row in r.owned}
        self.assertEqual(len(owned["MO00"]), 11)
        self.assertLess(ri.decode(self.raster_payload("ED722_PO00_1.xac")).box[0], 0)   # west of Greenwich
        for a in ("LU00", "LU01", "LU02"):
            for b in ("LU00", "LU01", "LU02"):
                if a < b:
                    self.assertEqual(owned[a] & owned[b], set())


if __name__ == "__main__":
    unittest.main()
