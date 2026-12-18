"""The left-out ways that join a loose piece of a tile's roads to the rest are the same in
every run. Among chains of ways as short, the first is taken by the order of the piece's
nodes, and that order is the one a Python set of OSM's node ids has (every build so far
was made with it), worked out by ``osm_tile._set_order`` and not read off a set: the set
also held border and cut nodes, tuples with a text, which sat in another slot each run and
now and then pushed a node to another place."""
import itertools
import platform
import random
import unittest

from ntg1 import osm_tile
from ntg1.osm_pbf import OsmData


def case(links, border=("border", 7), first=False):
    """A road 100-101-102-103 and a loose piece, a border node with the nodes 1 and 2; the
    tracks 200 (from node 1) and 100 (from node 2) each lead to the road in one step, and
    the tracks 300-301 in two. ``first``: the border node before the others in the graph."""
    road, track = {"highway": "residential"}, {"highway": "track"}
    osm = OsmData()
    osm.nodes = {n: (6.0 + n / 1e5, 49.0) for n in (1, 2, 3, 100, 101, 102, 103)}
    osm.ways = {10: (road, [100, 101, 102, 103]), 11: (road, [1, 2]),
                300: (track, [2, 3]), 301: (track, [3, 103]),
                200: (track, [1, 101]), 100: (track, [2, 102])}
    g = osm_tile.OsmTileGraph()
    g.border[border] = 7
    if first:
        g.nodes[border] = (0, 0)
    for n in (100, 101, 102, 103, 1, 2):
        g.nodes[n] = (n, 0)
    g.nodes[border] = (0, 0)
    g.links = [(i, a, b, road, wid) for i, (a, b, wid) in enumerate(
        (border if isinstance(a, tuple) else a, b, wid) for a, b, wid in links)]
    return osm, g


LINKS = [(100, 101, 10), (101, 102, 10), (102, 103, 10), (("border", 7), 1, 11), (1, 2, 11)]


class JoinOrderTests(unittest.TestCase):
    def test_the_way_at_the_node_a_set_has_first(self):
        # of the nodes 1 and 2 a set has 1 first, so its track 200 is found before 100
        osm, g = case(LINKS)
        self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, set()), {200})

    def test_whatever_the_border_node_and_the_order_of_the_piece(self):
        # (as it was, a border node in the slot of node 1 and added before it sent node
        # 1 behind node 2: track 100 then; some of these 64 names hash so in any run)
        for k, first in itertools.product(range(64), (False, True)):
            for links in itertools.permutations(LINKS[3:]):
                for a, b in ((1, 2), (2, 1)):
                    osm, g = case(LINKS[:3] + [l if l[2] != 11 or isinstance(l[0], tuple) else (a, b, 11) for l in links],
                                  ("border", "node %d" % k), first)
                    self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, set()), {200}, (k, first))

    def test_a_way_taken_already_is_not_searched(self):
        osm, g = case(LINKS)
        self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, {200}), {100})
        self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, {100, 200}), {300, 301})

    def test_no_loose_piece_no_way(self):
        osm, g = case(LINKS + [(2, 102, 100)])
        self.assertEqual(osm_tile._ways_to_main_part(osm, g, {"residential"}, {100}), set())


class SetOrderTests(unittest.TestCase):
    def test_known_orders(self):
        order = osm_tile._set_order
        self.assertEqual(order([]), [])
        self.assertEqual(order([2, 1]), [1, 2])
        self.assertEqual(order([9, 1, 17]), [9, 1, 17])                 # one slot of 8: 9 there, the others jump
        self.assertEqual(order([8, 16, 1, 2]), [8, 16, 2, 1])
        self.assertEqual(order([8, 16, 1, 2, 3]), [1, 2, 3, 8, 16])     # the fifth makes the table 32 slots
        self.assertEqual(order([8, 16, 24, 32]), [8, 16, 32, 24])
        self.assertEqual(order([8, 16, 24, 32, 5]), [32, 5, 8, 16, 24])
        self.assertEqual(order([5, ("border", 9), 5, 13, 5]), [13, 5])  # each once; 13 jumps to slot 2
        ids = [3000000000 + 7919 * k * k % 100003 for k in range(40)]
        self.assertEqual(order(ids), order(ids[:20] + [("border", 3)] * 3 + ids[20:]))

    def test_the_order_of_a_set_of_numbers(self):
        if platform.python_implementation() != "CPython":
            self.skipTest("the order of CPython's sets")
        rnd = random.Random(5)
        for size in list(range(1, 150)) + [rnd.randrange(150, 20000) for _ in range(60)] + [60000, 130000]:
            base = rnd.choice((0, 10 ** 6, 3 * 10 ** 9, 12 * 10 ** 9))
            keys = [base + rnd.randrange(1, 10 * size + 50) * rnd.choice((1, 1, 2, 8)) for _ in range(size)]
            if rnd.random() < 0.2:
                keys = [-k if rnd.random() < 0.1 else k for k in keys]
            real = set()
            for k in keys:
                real.add(k)
            self.assertEqual(osm_tile._set_order(keys), list(real), size)

    def test_what_is_not_a_number_counts_for_the_size_alone(self):
        # five nodes make a table of 32 slots whether the fifth is a number or not, and
        # the four numbers stand in it as they do with a fifth number
        order = osm_tile._set_order
        self.assertEqual(order([8, 16, 24, 32, ("cut", 0)]), [32, 8, 16, 24])
        self.assertEqual(order([8, 16, ("cut", 1), 2, 3]), [2, 3, 8, 16])
        self.assertEqual(order([40, 8, 16, 24, ("cut", 0)]), [40, 8, 16, 24])


if __name__ == "__main__":
    unittest.main()
