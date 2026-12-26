"""Pieces of road that cars cannot leave are left out of a tile (osm_tile.drop_isolated, #10)."""
from __future__ import annotations

import unittest

from tests.support import ROOT  # noqa: F401  (puts the repository on the path)
from ntg1 import osm_tile


def graph():
    """A road from a border node, a car park joined to it by a footway only, a service road
    alone, a street with a name alone, a long road alone (an island without its ferry), a road leaving the tile where the
    old tile has no border node."""
    g = osm_tile.OsmTileGraph()
    y0 = 5555555                                    # 50 degrees north
    at = lambda east, north: (east, y0 + north)    # east in metres until the test scales it
    road, path, service = {"highway": "residential"}, {"highway": "pedestrian"}, {"highway": "service"}
    places = {"B": at(0, 0), 1: at(500, 0), 2: at(1000, 0),        # border node - road
              3: at(1000, 50), 4: at(1100, 50), 5: at(1100, 100),   # footway 2-3, car park 3-4-5
              6: at(3000, 0), 7: at(3100, 0),                       # service road alone
              8: at(0, 5000), 9: at(4000, 5000),                    # 4 km alone
              10: at(0, 9000), "C": at(200, 9000),                  # to a road leaving the tile
              11: at(0, 12000), 12: at(100, 12000)}                 # a street alone
    g.nodes = dict(places)
    g.border = {"B": ("old", 1)}
    g.free_cuts = {"C": (11, 10, 12)}
    for a, b, tags in (("B", 1, None), (1, 2, road), (2, 3, path), (3, 4, service), (4, 5, service),
                       (6, 7, service), (8, 9, road), (10, "C", road), (11, 12, dict(road, name="Lipova"))):
        g.links.append((len(g.links), a, b, tags, None if tags is None else 100 + len(g.links)))
    return g


class IsolatedTests(unittest.TestCase):
    def test_pieces_that_join_nothing_are_left_out(self):
        g = graph()
        x = osm_tile._metres(g.nodes["B"][1] * 0.000009)[0]
        for n, (east, north) in list(g.nodes.items()):            # east in metres
            g.nodes[n] = (round(east / x), north)
        self.assertEqual(osm_tile.drop_isolated(g), 3)              # the car park and the service road
        self.assertEqual([(a, b) for _, a, b, _, _ in g.links], [("B", 1), (1, 2), (2, 3), (8, 9), (10, "C"), (11, 12)])
        self.assertEqual([l[0] for l in g.links], list(range(6)))  # numbered again
        self.assertEqual(sorted(map(str, g.nodes)), sorted(map(str, ["B", 1, 2, 3, 8, 9, 10, "C", 11, 12])))
        self.assertEqual(g.isolated[:2], (2, 3))
        self.assertAlmostEqual(g.isolated[2], 250.0, delta=5)

    def test_nothing_to_join_to(self):
        g = graph()
        g.border, g.free_cuts = {}, {}
        self.assertEqual(osm_tile.drop_isolated(g), 0)              # a graph without any way out: as it is
        self.assertEqual(len(g.links), 9)


if __name__ == "__main__":
    unittest.main()
