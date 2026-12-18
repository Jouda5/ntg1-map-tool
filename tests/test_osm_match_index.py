"""The matcher's grid index: a segment once, nine cells looked into (``osm_match.build_index``),
against each segment filed under every cell around its box (``build_index_wide``)."""
from __future__ import annotations

import random
import unittest

from ntg1 import osm_match
from ntg1.osm_pbf import OsmData


def _network(seed: int, ways: int = 300) -> OsmData:
    rnd = random.Random(seed)
    osm = OsmData()
    node = 0
    for wid in range(1, ways + 1):
        x, y = 6.0 + rnd.random() * 0.02 - (0.03 if wid % 7 == 0 else 0), 49.6 + rnd.random() * 0.02
        if wid % 11 == 0:                           # some west of Greenwich and south of the equator
            x, y = -x * 0.001, -y * 0.001
        refs = []
        for _ in range(rnd.randint(2, 9)):
            node += 1
            x += rnd.uniform(-0.0012, 0.0012)
            y += rnd.uniform(-0.0012, 0.0012)
            if rnd.random() < 0.9:                  # a node the extract does not have now and then
                osm.nodes[node] = (x, y)
            refs.append(node)
        if rnd.random() < 0.2 and len(refs) > 2:
            refs.append(refs[0])
        osm.ways[wid] = ({"highway": "residential"} if wid % 5 else {"building": "yes"}, refs)
    return osm


class GridIndexTests(unittest.TestCase):
    def test_the_same_segments_in_the_same_order_under_every_cell(self):
        for seed in (1, 2, 3):
            osm = _network(seed)
            wide, cell = osm_match.build_index_wide(osm)
            grid, cell2 = osm_match.build_index(osm)
            self.assertEqual(cell, cell2)
            cells = set(wide)
            xs, ys = [c[0] for c in cells], [c[1] for c in cells]
            rnd = random.Random(seed)
            asked = list(cells) + [(rnd.randint(min(xs) - 3, max(xs) + 3), rnd.randint(min(ys) - 3, max(ys) + 3))
                                   for _ in range(2000)]
            for key in asked:
                self.assertEqual(list(grid.get(key, ())), list(wide.get(key, ())), key)
            self.assertEqual(len(grid.segs), len({seg for segs in wide.values() for seg in segs}))

    def test_the_nearest_segment_is_the_same(self):
        osm = _network(4)
        wide, cell = osm_match.build_index_wide(osm)
        grid, _ = osm_match.build_index(osm)
        rnd = random.Random(4)
        hits = 0
        for _ in range(3000):
            p = (6.0 + rnd.random() * 0.02, 49.6 + rnd.random() * 0.02)
            a, b = osm_match.near(wide, cell, p, 0.65), osm_match.near(grid, cell, p, 0.65)
            self.assertEqual(a, b)
            hits += a is not None
        self.assertGreater(hits, 1000)

    def test_an_empty_cell_gives_the_default(self):
        grid, _ = osm_match.build_index(_network(5, ways=3))
        self.assertEqual(grid.get((10 ** 6, 10 ** 6), ()), ())
        self.assertIsNone(grid.get((10 ** 6, 10 ** 6), None))


if __name__ == "__main__":
    unittest.main()
