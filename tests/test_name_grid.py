"""One name's street records near a street (``lit_update._NameGrid``): the records
``update_streets`` measures are those within ``MATCH_M`` of the street, found by place
and not by measuring every record of the name against every street of the name."""
import random
import unittest

from ntg1 import lit_update as lu


def near_all(records, segments):
    """As ``update_streets`` chose them before: every record of the name measured."""
    return [(d, c, i, r, pos) for c, i, r, pos in records
            for d in [lu._nearest_on(segments, pos)[0]] if d <= lu.MATCH_M]


class NameGridTests(unittest.TestCase):
    def test_the_records_within_reach_in_their_order(self):
        rnd = random.Random(21)
        for lat in (36.0, 47.5, 54.0, 69.5, -33.0):        # east-west a metre is 0.65 to 1.9 units
            y_mid = int(lat / 0.000009)
            x_mid = int(13.4 * 72000)
            records = []
            for n in range(1500):                           # a name all over a country, and a cluster
                spread = 400000 if n % 3 else 3000
                records.append(("c%d" % (n % 40), n, "r%d" % n,
                                (x_mid + rnd.randrange(-spread, spread), y_mid + rnd.randrange(-spread, spread))))
            grid = lu._NameGrid(records)
            self.assertIsNotNone(grid.cells)
            hits = 0
            for trial in range(300):
                kind = trial % 4
                reach = (300, 3000, 60000, 500000)[kind]    # a lane, a street, a long road, a road through the country
                if kind == 0:                               # beside a record, just inside or outside the reach
                    px, py = rnd.choice(records)[3]
                    x = px + rnd.choice((-1, 1)) * rnd.randrange(350, 760)
                    y = py + rnd.choice((-1, 1)) * rnd.randrange(0, 420)
                else:
                    x, y = x_mid + rnd.randrange(-400000, 400000), y_mid + rnd.randrange(-400000, 400000)
                points = [(x, y)]
                for _ in range(rnd.randrange(1, 6)):
                    points.append((points[-1][0] + rnd.randrange(-reach, reach + 1), points[-1][1] + rnd.randrange(-reach, reach + 1)))
                segments = list(zip(points, points[1:]))
                want = near_all(records, segments)
                got = [(d, c, i, r, pos) for c, i, r, pos in grid.near(segments)
                       for d in [lu._nearest_on(segments, pos)[0]] if d <= lu.MATCH_M]
                self.assertEqual(got, want, (lat, trial))
                self.assertLessEqual(len(grid.near(segments)), len(records))
                hits += len(want)
            self.assertGreater(hits, 100)                   # the comparison saw records within reach

    def test_few_records_as_they_are(self):
        records = [("c", n, "r%d" % n, (n * 10, n * 7)) for n in range(lu._NameGrid.FEW)]
        grid = lu._NameGrid(records)
        self.assertIsNone(grid.cells)
        self.assertIs(grid.near([((0, 0), (5, 5))]), records)
        self.assertEqual(lu._NameGrid([]).near([((0, 0), (5, 5))]), [])


if __name__ == "__main__":
    unittest.main()
