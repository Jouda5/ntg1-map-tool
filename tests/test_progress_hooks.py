"""Progress and cancel hooks of the library (APP-PLAN.md A0.1, A0.2)."""
from __future__ import annotations

import os
import tempfile
import unittest

from tests.support import require_iso


class Stop(Exception):
    pass


class Recorder:
    """A progress callback that records its calls and checks them per total."""

    def __init__(self, test, stop_after=None, shape=3):
        self.test, self.calls, self.stop_after, self.shape = test, [], stop_after, shape

    def __call__(self, *args):
        self.calls.append(args)
        if self.stop_after is not None and len(self.calls) >= self.stop_after:
            raise Stop()

    def check(self):
        last = {}
        for c in self.calls:
            key = c[0] if self.shape == 4 else None
            done, total = c[-3], c[-2]
            self.test.assertLessEqual(done, total, c)
            prev = last.get((key, total), -1)
            self.test.assertGreaterEqual(done, prev, c)
            last[(key, total)] = done
        self.test.assertTrue(self.calls)
        self.test.assertEqual(self.calls[-1][-3], self.calls[-1][-2], self.calls[-1])


class HookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def test_md5_reports_bytes(self):
        item = next(c for c in self.disc.containers if c.name.startswith("GPS"))
        rec = Recorder(self)
        digest = self.disc.md5(item, rec)
        self.assertEqual(digest, self.disc.md5(item))
        rec.check()
        self.assertEqual(rec.calls[-1], (item.size, item.size, item.name))

    def test_verify_cache_hit_reports_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = os.environ.get("NTG1_CACHE_DIR")
            os.environ["NTG1_CACHE_DIR"] = tmp
            try:
                self.disc._store_verified(dict(self.disc.expectedMD5))
                rec = Recorder(self)
                self.disc.verify_full_integrity(use_cache=True, progress=rec)
            finally:
                if old is None:
                    del os.environ["NTG1_CACHE_DIR"]
                else:
                    os.environ["NTG1_CACHE_DIR"] = old
        total = sum(c.size for c in self.disc.containers if c.kind != "md5")
        self.assertEqual(rec.calls, [(total, total, "")])

    def test_write_stops_and_leaves_nothing(self):
        from ntg1.build import DiscBuilder
        b = DiscBuilder(self.disc)
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "stopped.iso")
            rec = Recorder(self, stop_after=1)
            with self.assertRaises(Stop):
                b.write(out, progress=rec)
            self.assertEqual(os.listdir(tmp), [])
        self.assertEqual(len(rec.calls), 1)
        done, total, _ = rec.calls[0]
        self.assertEqual(total, self.disc.size)
        self.assertLessEqual(done, total)

    def test_raster_cells_and_cache(self):
        import numpy as np
        from ntg1 import subset as ss
        from ntg1 import subset_gdb as sg
        from ntg1.gdb import GdbFile
        table = ss.tile_table(self.disc)
        g = GdbFile.from_disc(self.disc)
        tiles = set(table.tiles_of({3}))                    # Luxembourg
        rec = Recorder(self)
        cells = sg.raster_cells(self.disc, table, g, tiles, progress=rec)
        rec.check()
        self.assertEqual(set(cells), tiles)
        self.assertGreater(sum(len(gx) for gx, _ in cells.values()), 2000)
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "cells.npz")
            sg.save_cells(path, cells)
            back = sg.load_cells(path)
        self.assertEqual(set(back), set(cells))
        for t in cells:
            self.assertTrue(np.array_equal(back[t][0], cells[t][0]))
            self.assertTrue(np.array_equal(back[t][1], cells[t][1]))
        a = sg.ownership(self.disc, table, tiles, g, tiles=tiles)
        b = sg.ownership_from_cells(back, tiles, g)
        self.assertTrue(np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]))

    def test_check_reports_tiles(self):
        from ntg1 import subset as ss
        table = ss.tile_table(self.disc)
        tiles = table.tiles_of({3})
        rec = Recorder(self)
        res = ss.check(self.disc, tiles, table, progress=rec)
        rec.check()
        self.assertEqual(len(rec.calls), len(tiles) + 1)
        self.assertEqual(res["blocks"], 63)


if __name__ == "__main__":
    unittest.main()
