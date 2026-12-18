"""The compiled side test (``side_test.c`` through ``osm_tile.Sides.inside``) against the Python
loop (``Sides.inside_plain``), on points made to have equal distances."""
from __future__ import annotations

import pickle
import random
import unittest

from ntg1 import native, osm_tile


def _sides(rnd, n: int, spread: int):
    x0, y0 = rnd.randint(300000, 900000), rnd.randint(5000000, 6000000)
    own, others = [], []
    for _ in range(n):
        p = (x0 + rnd.randint(-spread, spread), y0 + rnd.randint(-spread, spread))
        (own if rnd.random() < 0.5 else others).append(p)
        if rnd.random() < 0.3:                      # the same place in the other tile, and mirrored
            (others if rnd.random() < 0.5 else own).append(p)
            (others if rnd.random() < 0.5 else own).append((2 * x0 - p[0], p[1]))
            (own if rnd.random() < 0.5 else others).append((p[0], 2 * y0 - p[1]))
    return osm_tile.Sides(own, others), (x0, y0)


@unittest.skipUnless(native.side_test() is not None, "the compiled library is not built (python3 -m ntg1 build-native)")
class CompiledSideTests(unittest.TestCase):
    def test_the_same_answer_as_python(self):
        rnd = random.Random(1218)
        answers = set()
        for case in range(30):
            n = rnd.choice((1, 5, 40, 600))
            spread = rnd.choice((60, 400) if n < 40 else (60, 400, 3000, 30000))
            sides, (x0, y0) = _sides(rnd, n, spread)
            self.assertTrue(sides._native(), "packed cells go to the compiled test")
            self.assertFalse(sides.open(), "nothing to unpack for the compiled test")
            for q in range(150):
                kind = rnd.random()
                if q < 2:                           # far from any old road, one beyond the rings (slow in Python)
                    p = (x0 + (-1, 1)[q] * (spread + (30000, 70000)[q]), float(y0 + rnd.randint(-9000, 9000)))
                elif kind < 0.25:                   # the centre and the mirror axes: equal distances
                    p = (x0 + rnd.choice((0, 0, 1, -1, 125)), y0 + rnd.randint(-spread, spread))
                elif kind < 0.5:
                    p = (x0 + rnd.randint(-spread - 300, spread + 300), y0 + rnd.randint(-spread - 300, spread + 300))
                elif kind < 0.8:                    # between nodes, as a road's cut is searched
                    p = (x0 + rnd.uniform(-spread, spread), y0 + rnd.uniform(-spread, spread))
                else:                               # one whole, one not
                    p = (x0 + rnd.randint(-spread, spread), y0 + rnd.uniform(-spread, spread) / 2)
                got = sides.inside(p)
                self.assertIs(got, sides.inside_plain(p), (case, p))
                answers.add(got)
        self.assertEqual(answers, {True, False})

    def test_no_points_and_other_numbers(self):
        empty = osm_tile.Sides([], [])
        self.assertIs(empty.inside((5, 5)), False)
        sides = osm_tile.Sides([(1000, 1000)], [(1400, 1000)])
        self.assertIs(sides.inside((1100, 1000)), True)
        self.assertIs(sides.inside((1350.5, 1000)), False)
        self.assertIs(sides.inside((True, 1000)), sides.inside_plain((True, 1000)))     # not an int for C: Python's loop
        self.assertIs(sides.inside((-300, -300)), sides.inside_plain((-300, -300)))
        self.assertIs(sides.inside((1200, 1000)), sides.inside_plain((1200, 1000)))     # as far from both: the first

    def test_pickled_and_back(self):
        rnd = random.Random(7)
        sides, (x0, y0) = _sides(rnd, 200, 2000)
        sides.inside((x0, y0))
        again = pickle.loads(pickle.dumps(sides))
        self.assertIsNone(again._c)
        for _ in range(200):
            p = (x0 + rnd.randint(-3000, 3000), y0 + rnd.uniform(-3000, 3000))
            self.assertIs(again.inside(p), sides.inside_plain(p))

    def test_cells_that_are_not_packed_stay_in_python(self):
        sides = osm_tile.Sides([(0.5, 0.5)], [(900.25, 3.0)])
        self.assertFalse(sides._native())
        self.assertIs(sides.inside((1, 1)), True)


if __name__ == "__main__":
    unittest.main()
