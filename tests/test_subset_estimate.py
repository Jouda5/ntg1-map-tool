"""Size estimate and disc check for the app (APP-PLAN.md A0.3, A0.4)."""
from __future__ import annotations

import os
import unittest

from tests.support import ROOT, require_iso

from ntg1 import subset as ss

SLOW = os.environ.get("NTG1_SLOW") == "1"
WEST = {0, 1, 2, 3, 5, 14}


class EstimateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()
        cls.table = ss.tile_table(cls.disc)

    def test_all_regions_is_the_source_size(self):
        s = ss.Subset(set(range(16)), self.table)
        self.assertEqual(ss.estimate_size(self.disc, s), 4670652416)
        self.assertEqual(ss.estimate_size(self.disc, s, keep_trailing=False), 4670652416 - 2048)

    def test_west_without_map_cut(self):
        s = ss.Subset(WEST, self.table)
        self.assertEqual(ss.estimate_size(self.disc, s), 3157663744)
        self.assertLess(abs(3157663744 - 3156326400) / 3156326400, 0.001)   # the real image

    @unittest.skipUnless(SLOW, "reads every tile raster and scans the map display (NTG1_SLOW=1)")
    def test_west_with_map_cut(self):
        from ntg1 import subset_gdb as sg
        from ntg1.gdb import GdbFile
        s = ss.Subset(WEST, self.table)
        g = GdbFile.from_disc(self.disc)
        kept, removed = sg.ownership(self.disc, self.table, s.keep, g)
        _, report = sg.blank_tiles(g, kept, removed)
        self.assertEqual(report["layer 0"]["tiles blanked"], 46937)
        self.assertEqual(report["layer 1"]["tiles blanked"], 6717)
        self.assertEqual(ss.estimate_size(self.disc, s, report), 2401925120)

    def test_supported(self):
        self.assertEqual(ss.supported(self.disc), (True, ""))

    def test_v16_is_not_supported(self):
        path = ROOT / "Comand.NTG1.V16.iso"
        if not path.is_file():
            self.skipTest("V16 image not available")
        from ntg1.core import Disc
        d = Disc(str(path), require_full_integrity=False)
        try:
            self.assertEqual(ss.supported(d), (False, "unsupported_disc"))
        finally:
            d.close()


if __name__ == "__main__":
    unittest.main()
