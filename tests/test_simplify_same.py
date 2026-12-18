"""The shape simplifier with its distance written into the loop (``osm_tile._simplify``) against
the distance as a function (``_simplify_plain``); the roads' native places as ``model.native``
gives them."""
from __future__ import annotations

import random
import unittest

from ntg1 import osm_tile
from ntg1.model import native


class SimplifyTests(unittest.TestCase):
    def test_the_same_points_are_kept(self):
        rnd = random.Random(18)
        k = osm_tile._metres(50.1)
        seen = set()
        for case in range(4000):
            n = rnd.choice((2, 2, 3, 4, 5, 8, 13, 40, 120))
            x, y, pts = rnd.randint(400000, 500000), rnd.randint(5400000, 5600000), []
            step = rnd.choice((1, 3, 30, 400))
            for _ in range(n):
                kind = rnd.random()
                if kind < 0.15 and pts:
                    pass                                    # the same place again
                elif kind < 0.4:
                    x += step                               # along a line: equal distances
                else:
                    x += rnd.randint(-step, step)
                    y += rnd.randint(-step, step)
                pts.append((x, y))
            if rnd.random() < 0.2:
                pts[-1] = pts[0]                            # a ring: a span of no length
            keep = {i for i in range(n) if rnd.random() < 0.15}
            tol = rnd.choice((0.0, 0.5, 3.0, 12.0, 80.0))
            got = osm_tile._simplify(pts, keep, tol, k)
            self.assertEqual(got, osm_tile._simplify_plain(pts, keep, tol, k), (case, pts, keep, tol))
            seen.add(len(got) < n)
        self.assertEqual(seen, {True, False})

    def test_native_places_as_the_graph_writes_them_out(self):
        rnd = random.Random(19)
        for _ in range(20000):
            lon, lat = rnd.uniform(-10, 30), rnd.uniform(35, 70)
            self.assertEqual((round(lon * 72000), round(lat / 0.000009)), native(lon, lat))


if __name__ == "__main__":
    unittest.main()
