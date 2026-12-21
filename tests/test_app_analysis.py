"""ntg1app.analysis on the V19 image: profile, regions, preview, estimate, the cache.

The ownership cells come from the user's cache folder when an analysis of this disc is
there (the app writes it on the first open); otherwise the test reads every tile raster
(1-3 minutes) only with NTG1_SLOW=1."""
from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from unittest import mock

from tests.support import require_iso

SLOW = os.environ.get("NTG1_SLOW") == "1"
WEST = {0, 1, 2, 3, 5, 14}


class AnalysisTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        from ntg1app import analysis as an
        cls.disc = disc()
        cls.fp = an.fingerprint(cls.disc)
        real = os.path.join(os.environ.get("NTG1_CACHE_DIR") or os.path.expanduser("~/.cache/ntg1"),
                            "analysis-%s.npz" % cls.fp)
        if not os.path.exists(real) and not SLOW:
            raise unittest.SkipTest("no cached analysis of the V19 disc (open it in the app once, or NTG1_SLOW=1)")
        cls.tmp = tempfile.TemporaryDirectory()
        cls.env = mock.patch.dict(os.environ, {"NTG1_CACHE_DIR": cls.tmp.name})
        cls.env.start()
        if os.path.exists(real):
            shutil.copy(real, os.path.join(cls.tmp.name, os.path.basename(real)))
        cls.a = an.build_analysis(cls.disc, cls.fp)

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.tmp.cleanup()

    def test_profile(self):
        from ntg1app import analysis as an
        p = an.profile(self.disc)
        self.assertEqual((p["supported"], p["release"], p["software"]), (True, "ED722", "3067"))
        self.assertEqual((p["label"], p["manifest_files"], p["members"], p["tiles"]),
                         ("Europe V19, 2017/2018 (ED722)", 9, 5955, 2905))

    def test_cells_and_preview(self):
        a = self.a
        self.assertEqual(len(a.cells), 2871)
        self.assertEqual(sum(len(gx) for gx, _ in a.cells.values()), 6607552)
        self.assertEqual((a.rows, a.cols), (5053, 5927))
        self.assertEqual(a.preview.shape, (1263, 1481))
        with_pixels = [c for c in a.countries if c["label_px"]]
        self.assertEqual((len(a.countries), len(with_pixels)), (38, 37))
        va = next(c for c in a.countries if c["code"] == "VA")
        self.assertIsNone(va["label_px"])
        self.assertEqual(va["region"], 15)
        for c in with_pixels:                   # a label sits on its own country
            x, y = c["label_px"]
            self.assertEqual(int(a.preview[y, x]), c["index"], c["code"])

    def test_regions(self):
        r = {e["id"]: e for e in self.a.regions}
        self.assertEqual(len(r), 16)
        self.assertEqual(r[0]["countries"][0], "FR")            # largest first
        self.assertEqual(set(r[0]["countries"]), {"FR", "MO", "AN"})
        self.assertEqual(r[3]["countries"], ["LU"])
        self.assertEqual(sum(e["blocks"] for e in r.values()), 64729)
        self.assertEqual(sum(e["tiles"] for e in r.values()), 2905)

    def test_png(self):
        from ntg1app.pngio import png_gray
        data = png_gray(self.a.preview)
        self.assertTrue(data.startswith(b"\x89PNG"))
        self.assertLess(len(data), 64 * 1024)

    def test_estimate_without_map_cut(self):
        out, replace = self.a.estimate(self.disc, WEST, gdb=False, keep_trailing=True)
        self.assertIsNone(replace)
        self.assertEqual((out["iso_bytes"], out["tiles"], out["blocks"]), (3157663744, 941, 22340))
        self.assertEqual(out["countries"], ["AN", "BE", "CH", "DE", "FR", "LI", "LU", "MO", "NL"])
        out, _ = self.a.estimate(self.disc, set(range(16)), gdb=True, keep_trailing=True)
        self.assertEqual((out["iso_bytes"], out["everything"], out["gdb"]), (4670652416, True, None))

    def test_estimate_with_map_cut(self):
        out, replace = self.a.estimate(self.disc, WEST, gdb=True, keep_trailing=True)
        self.assertEqual(out["iso_bytes"], 2401925120)
        self.assertEqual((out["gdb"]["layer0_blanked"], out["gdb"]["layer1_blanked"]), (46937, 6717))
        self.assertEqual(len(replace), 46937 + 6717)
        cov = self.a.coverage(replace)
        self.assertEqual(cov.shape, self.a.preview.shape)
        self.assertGreater(int((cov == 2).sum()), 1000)
        self.assertGreater(int((cov == 1).sum()), 1000)

    def test_second_open_uses_the_cache(self):
        from ntg1 import subset_gdb as sg
        from ntg1app import analysis as an
        with mock.patch.object(sg, "raster_cells", side_effect=AssertionError("read again")):
            a = an.build_analysis(self.disc, self.fp)
        self.assertEqual(len(a.cells), 2871)


if __name__ == "__main__":
    unittest.main()
