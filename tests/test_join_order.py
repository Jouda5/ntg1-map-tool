"""The left-out ways that join a loose piece of a tile's roads to the rest are the same in
every run: found from the piece's ways in the order of their ids, not from its nodes in the
order of a set (which holds border nodes, tuples with a text, beside OSM's ids: its order
changes with the hash seed of the run)."""
import itertools
import unittest

from ntg1 import osm_tile
from ntg1.osm_pbf import OsmData


def case(links):
    """A road 100-101-102-103 and a loose piece, a border node with the nodes 1 and 2; the
    tracks 200 (from node 1) and 100 (from node 2) each lead to the road in one step, and
    the tracks 300-301 in two."""
    road, track = {"highway": "residential"}, {"highway": "track"}
    osm = OsmData()
    osm.nodes = {n: (6.0 + n / 1e5, 49.0) for n in (1, 2, 3, 100, 101, 102, 103)}
    osm.ways = {10: (road, [100, 101, 102, 103]), 11: (road, [1, 2]),
                300: (track, [2, 3]), 301: (track, [3, 103]),
                200: (track, [1, 101]), 100: (track, [2, 102])}
    g = osm_tile.OsmTileGraph()
    border = ("border", 7)
    g.border[border] = 7
    for n in (100, 101, 102, 103, 1, 2):
        g.nodes[n] = (n, 0)
    g.nodes[border] = (0, 0)
    g.links = [(i, a, b, road, wid) for i, (a, b, wid) in enumerate(links)]
    return osm, g


LINKS = [(100, 101, 10), (101, 102, 10), (102, 103, 10), (("border", 7), 1, 11), (1, 2, 11)]


class JoinOrderTests(unittest.TestCase):
    def test_the_way_with_the_lower_id_among_those_as_near(self):
        osm, g = case(LINKS)
        self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, set()), {100})

    def test_whatever_the_order_of_the_piece(self):
        for links in itertools.permutations(LINKS[3:]):
            for a, b in ((1, 2), (2, 1)):
                osm, g = case(LINKS[:3] + [l if l[2] != 11 or isinstance(l[0], tuple) else (a, b, 11) for l in links])
                self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, set()), {100})

    def test_a_way_taken_already_is_not_searched(self):
        osm, g = case(LINKS)
        self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, {100}), {200})
        self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, {100, 200}), {300, 301})

    def test_no_loose_piece_no_way(self):
        osm, g = case(LINKS + [(2, 102, 100)])
        self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, {100}), set())


if __name__ == "__main__":
    unittest.main()
