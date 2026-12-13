"""Level 2 of the split tiles kept in the build cache (docs/PERFORMANCE.md): a build begun
again takes each parent's search from there, and a changed piece or join searches again."""
import tempfile
import unittest
from unittest import mock

from ntg1 import osm_xac


class _Tile:
    def __init__(self, links):
        self.links = dict.fromkeys(links)


class SplitLevel2CacheTest(unittest.TestCase):
    TILES = ["ED722_ZZ00", "ED722_LU00", "ED722_LU01", "ED722_ZZ01", "ED722_LU02"]
    WHOLE = {"ED722_ZZ00": "LU00", "ED722_LU00": "LU00", "ED722_ZZ01": "LU02", "ED722_LU02": "LU02"}
    JOINS = [(("ED722_LU00", 5), ("ED722_ZZ00", 7)), (("ED722_LU02", 1), ("ED722_ZZ01", 2))]

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.group = {t: _Tile(range(i, i + 3)) for i, t in enumerate(self.TILES)}
        self.calls = []

    def tearDown(self):
        self.dir.cleanup()

    def level2(self, cache=True, names=None, joins=None):
        names = names or {t: t + "-input" for t in self.WHOLE}

        def select(part, tables, level, within, joins):
            self.calls.append(sorted(part))
            self.assertEqual(level, 2)
            return {t: {min(within[t])} for t in part}
        with mock.patch.object(osm_xac, "group_selection", select):
            return osm_xac._split_level2(self.group, None, self.TILES, self.WHOLE, self.JOINS if joins is None else joins,
                                         cache=self.dir.name if cache else None, names=names if cache else None)

    def test_a_restart_reads_each_parent_from_the_cache(self):
        first = self.level2()
        self.assertEqual(first, {"ED722_ZZ00": {0}, "ED722_LU00": {1}, "ED722_ZZ01": {3}, "ED722_LU02": {4}})
        self.assertEqual(self.level2(), first)
        self.assertEqual(self.calls, [["ED722_LU00", "ED722_ZZ00"], ["ED722_LU02", "ED722_ZZ01"]])

    def test_a_changed_piece_or_join_searches_its_parent_again(self):
        self.level2()
        del self.calls[:]
        names = {t: t + "-input" for t in self.WHOLE}
        names["ED722_ZZ01"] = "another input"
        self.level2(names=names)
        self.assertEqual(self.calls, [["ED722_LU02", "ED722_ZZ01"]])
        del self.calls[:]
        self.level2(joins=self.JOINS[:1] + [(("ED722_LU02", 1), ("ED722_ZZ01", 3))])
        self.assertEqual(self.calls, [["ED722_LU02", "ED722_ZZ01"]])

    def test_no_cache_without_a_cache_directory(self):
        self.assertEqual(self.level2(cache=False), self.level2(cache=False))
        self.assertEqual(len(self.calls), 4)


if __name__ == "__main__":
    unittest.main()
