"""The split lines kept in the build cache (docs/PERFORMANCE.md, "Restarts and
memory"): a build begun again finds them there, and a changed input searches again."""
import os
import tempfile
import unittest
from unittest import mock

from ntg1 import osm_xac, tile_split


class SplitLineCacheTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.clip = os.path.join(self.dir.name, "clip.pkl")
        with open(self.clip, "wb") as f:
            f.write(b"part of the extract")
        self.calls = []

    def tearDown(self):
        tile_split._LINES.clear()
        self.dir.cleanup()

    def line_of(self, cache=True, lines=None):
        tile_split._LINES.clear()
        tile_split._LINES.update(disc=object(), osm=None, clips={"ED722_LU00": self.clip}, include=None,
                                 simplify_m=None, lines=lines or {}, cache=self.dir.name if cache else None)

        def find(parent):
            self.calls.append(parent)
            return ("sides of " + parent, (0, 1234))
        with mock.patch.object(osm_xac, "sides_stamp", lambda disc, tile: "same sides"), \
                mock.patch.object(tile_split, "_find_line", find):
            return tile_split._line_of("LU00")

    def test_a_restart_reads_the_line_from_the_cache(self):
        self.assertEqual(self.line_of(), ("sides of LU00", (0, 1234)))
        self.assertEqual(self.line_of(), ("sides of LU00", (0, 1234)))
        self.assertEqual(self.calls, ["LU00"])

    def test_a_changed_part_or_line_searches_again(self):
        self.line_of()
        with open(self.clip, "wb") as f:
            f.write(b"another part")
        self.line_of()
        self.line_of(lines={"LU00": (1, 99)})
        self.assertEqual(self.calls, ["LU00"] * 3)

    def test_no_cache_without_a_cache_directory(self):
        self.line_of(cache=False)
        self.line_of(cache=False)
        self.assertEqual(self.calls, ["LU00"] * 2)


if __name__ == "__main__":
    unittest.main()
