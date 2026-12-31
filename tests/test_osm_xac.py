"""A detailed tile from OSM (ntg1/osm_tile.py, ntg1/osm_xac.py) and the reference rebuilders
(ntg1/xac_refs.py)."""
from __future__ import annotations

import collections
import os
import unittest

from tests.support import require_iso

from ntg1 import osm_tile

OSM = os.path.expanduser("~/.cache/ntg1/osm/monaco-latest.osm.pbf")
OSM_LU = os.path.expanduser("~/.cache/ntg1/osm/luxembourg-latest.osm.pbf")
SLOW = bool(os.environ.get("NTG1_SLOW_TESTS"))         # the Luxembourg tile takes about 3 minutes


def _nearest_reference(self, x, y, squared):
    """``_LinkGrid.nearest`` as first written: every cell of each ring."""
    c = self.CELL
    cx, cy = int(x) // c, int(y) // c
    best, seen = None, set()
    for r in range(self.reach + 1 + max(abs(cx), abs(cy))):
        ring = [(cx + i, cy + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if max(abs(i), abs(j)) == r]
        for cell in ring:
            for lid in self.cells.get(cell, ()):
                if lid in seen:
                    continue
                seen.add(lid)
                d = squared(lid, x, y)
                if best is None or (d, self.order[lid]) < best:
                    best = (d, self.order[lid], lid)
        # every link not seen yet lies outside the square of cells reached: at least
        # r cells from the point's cell, so farther than r * CELL from the point
        if best is not None and best[0] < (r * c) ** 2:
            break
    return best[2]


class RuleTests(unittest.TestCase):
    def test_nearest_link_is_the_reference(self):
        """The ring search clipped to the occupied cells finds the link the first version
        finds, for points among the links, on cell borders, with ties, and far away."""
        import random
        from types import SimpleNamespace
        from ntg1.osm_xac import _LinkGrid
        rng = random.Random(5)
        for trial in range(6):
            pts, links = {}, {}
            ox, oy = rng.randrange(-300000, 600000), rng.randrange(-300000, 600000)
            for n in range(60):
                pts[n] = (ox + rng.randrange(0, 40000) // 512 * 512, oy + rng.randrange(0, 30000) // 512 * 512)
            for k in range(80):
                a, b = rng.sample(range(60), 2)
                links[1000 - k] = SimpleNamespace(a=a, b=b)

            def squared(lid, x, y):
                (ax, ay), (bx, by) = pts[links[lid].a], pts[links[lid].b]
                return min((ax - x) ** 2 + (ay - y) ** 2, (bx - x) ** 2 + (by - y) ** 2)
            grid = _LinkGrid(links, pts)
            probes = [(ox + rng.randrange(-5000, 45000), oy + rng.randrange(-5000, 35000)) for _ in range(150)]
            probes += [pts[n] for n in range(0, 60, 7)]
            probes += [(ox - 200000, oy + 10000), (ox + 10000, oy + 150000), (0, 0)]
            for x, y in probes:
                self.assertEqual(grid.nearest(x, y, squared), _nearest_reference(grid, x, y, squared), (trial, x, y))

    def test_nearest_spot_is_the_first_of_the_nearest(self):
        """A new name's nearest old named link (``build``): the grid over the links'
        middles with the measure 1.25 dx² + dy² gives what ``min`` over all of them gives,
        the first of equally near ones (middles that coincide, and equal measures)."""
        import random
        from ntg1.osm_xac import _LinkGrid, _Spot
        rng = random.Random(11)
        for trial in range(8):
            ox, oy = rng.randrange(-400000, 900000), rng.randrange(-400000, 900000)
            spots = [(ox + rng.randrange(0, 30000) // 256 * 256, oy + rng.randrange(0, 50000) // 256 * 256) for _ in range(300)]
            spots += rng.sample(spots, 40)              # the same place twice
            grid = _LinkGrid({k: _Spot(k, k) for k in range(len(spots))}, spots)

            def measure(k, x, y):
                return (spots[k][0] - x) ** 2 * 1.25 + (spots[k][1] - y) ** 2
            probes = [(ox + rng.randrange(-9000, 40000), oy + rng.randrange(-9000, 60000)) for _ in range(150)]
            probes += spots[::25] + [(ox - 300000, oy), (ox, oy + 700000), (0, 0)]
            for x, y in probes:
                want = min(range(len(spots)), key=lambda k: measure(k, x, y))
                self.assertEqual(grid.nearest(x, y, measure), want, (trial, x, y))

    def test_simplify_keeps_corners_and_junctions(self):
        pts = [(0, 0), (1000, 1), (2000, 0), (2000, 2000), (2001, 4000)]
        idx = osm_tile._simplify(pts, {1}, 2.0, osm_tile._metres(43.7))
        self.assertEqual(idx, [0, 1, 2, 4])

    def test_sides(self):
        s = osm_tile.Sides([(0, 0), (100, 0)], [(10000, 0)])
        self.assertTrue(s.inside((200, 50)))
        self.assertFalse(s.inside((9000, 0)))

    def test_sides_scan_only_the_rings(self):
        # the same answers as a scan of every cell of the square, ties included (the first
        # point found in scan order wins)
        import random

        def square_scan(self, p):
            x, y = p
            cx, cy = int(x // self.cell), int(y // self.cell)
            best, found_at = None, None
            for r in range(0, 240):
                for gx in range(cx - r, cx + r + 1):
                    for gy in range(cy - r, cy + r + 1):
                        if r and max(abs(gx - cx), abs(gy - cy)) != r:
                            continue
                        for qx, qy, side in self.grid.get((gx, gy), ()):
                            d = ((qx - x) * 1.117) ** 2 + (qy - y) ** 2
                            if best is None or d < best[0]:
                                best = (d, side)
                if best is not None and found_at is None:
                    found_at = r
                if found_at is not None and r >= found_at + 1:
                    break
            return bool(best and best[1])
        rnd = random.Random(7)
        inside = [(rnd.randrange(20000), rnd.randrange(20000)) for _ in range(200)] + [(500, 500)]
        outside = [(rnd.randrange(20000), rnd.randrange(20000)) for _ in range(200)] + [(500, 500)]
        s = osm_tile.Sides(inside, outside)
        for p in [(rnd.randrange(-9000, 29000), rnd.randrange(-9000, 29000)) for _ in range(500)] + [(500, 500)]:
            self.assertEqual(s.inside(p), square_scan(s, p), p)
        far = osm_tile.Sides([(0, 0)], [(40000, 0)])
        self.assertEqual([far.inside((19000 + i, 3)) for i in (0, 2000)], [True, False])


    def test_sides_packed_are_the_sides_as_lists(self):
        # ``Sides`` keeps its points packed (memory); the reference keeps them as it did
        # before, {cell: [(x, y, own)]}: the same cells, the same answers (ties included:
        # points given twice, own and other at one place), also from a pickle, from the
        # state the build caches of earlier versions hold, and when the unpacked cells
        # are dropped all the time. In Python (``NTG1_SIDES=python``): unpacking is for
        # its loop; then the compiled side test's answers, where the library is built.
        from unittest import mock
        with mock.patch.dict(os.environ, {"NTG1_SIDES": "python"}):
            inside, outside, asked, want = self._sides_packed_are_the_sides_as_lists()
        from ntg1 import native
        if native.side_test() is not None:
            s = osm_tile.Sides(inside, outside)
            self.assertFalse(s.open())                  # the compiled test reads the packed cells
            self.assertTrue(s._native())
            self.assertEqual([s.inside(p) for p in asked], want)

    def _sides_packed_are_the_sides_as_lists(self):
        import pickle
        import random

        class Plain:
            def __init__(self, inside_nodes, outside_nodes, cell=250):
                self.cell, self.grid = cell, {}
                self.lat0 = sum(y for _, y in inside_nodes) / len(inside_nodes) * 0.000009 if inside_nodes else None
                for side, pts in ((True, inside_nodes), (False, outside_nodes)):
                    for x, y in pts:
                        self.grid.setdefault((x // cell, y // cell), []).append((x, y, side))

            def inside(self, p):
                x, y = p
                cx, cy = int(x // self.cell), int(y // self.cell)
                best, found_at = None, None
                for r in range(0, 240):
                    for gx in range(cx - r, cx + r + 1):
                        edge = gx == cx - r or gx == cx + r
                        for gy in (range(cy - r, cy + r + 1) if edge else ((cy - r, cy + r) if r else (cy,))):
                            for qx, qy, side in self.grid.get((gx, gy), ()):
                                d = ((qx - x) * 1.117) ** 2 + (qy - y) ** 2
                                if best is None or d < best[0]:
                                    best = (d, side)
                    if best is not None and found_at is None:
                        found_at = r
                    if found_at is not None and r >= found_at + 1:
                        break
                return bool(best and best[1])
        rnd = random.Random(3)
        inside = [(rnd.randrange(-6000, 14000), rnd.randrange(-3000, 20000)) for _ in range(900)]
        outside = [(rnd.randrange(-6000, 14000), rnd.randrange(-3000, 20000)) for _ in range(900)]
        outside += rnd.sample(inside, 40) + [(x + 1, y) for x, y in rnd.sample(inside, 40)]
        inside += rnd.sample(inside, 20)
        asked = [(rnd.randrange(-9000, 17000), rnd.randrange(-6000, 23000)) for _ in range(1500)]
        asked += rnd.sample(inside, 60) + [(x + .5, y - .25) for x, y in rnd.sample(outside, 60)]
        plain = Plain(inside, outside)
        want = [plain.inside(p) for p in asked]
        s = osm_tile.Sides(inside, outside)
        self.assertEqual(dict(s.grid.items()), plain.grid)
        self.assertEqual((len(s.grid), s.lat0, s.cell), (len(plain.grid), plain.lat0, 250))
        self.assertEqual(list(s.flags), [(1 if any(o for _, _, o in plain.grid[c]) else 0)
                                         | (2 if not all(o for _, _, o in plain.grid[c]) else 0) for c in s.grid])
        self.assertEqual(s.grid.get((10 ** 6, 3)), None)
        self.assertNotIn((10 ** 6, 3), s.grid)
        self.assertEqual([s.inside(p) for p in asked], want)
        self.assertTrue(s.open())                   # every cell unpacked, for a job on one tile
        self.assertFalse(s.open())
        self.assertEqual((s._all, [s.inside(p) for p in asked]), (plain.grid, want))
        self.assertNotIn(b"_all", pickle.dumps(s))
        s.close()
        self.assertIsNone(s._all)
        again = pickle.loads(pickle.dumps(s))
        self.assertEqual([again.inside(p) for p in asked], want)
        earlier = osm_tile.Sides.__new__(osm_tile.Sides)
        earlier.__setstate__({"cell": 250, "grid": plain.grid, "lat0": plain.lat0})
        self.assertEqual(dict(earlier.grid.items()), plain.grid)
        self.assertEqual([earlier.inside(p) for p in asked], want)
        limit = osm_tile._HOT_POINTS
        osm_tile._HOT_POINTS = 50
        try:
            small, other = pickle.loads(pickle.dumps(s)), osm_tile.Sides(outside, inside)
            got = []
            for p in asked:
                got.append(small.inside(p))
                other.inside(p)
            self.assertEqual(got, want)
            self.assertLessEqual(sum(len(v) for v in small._hot.values()), 50 + 92 * 250)
        finally:
            osm_tile._HOT_POINTS = limit
        # other cell sizes and places that are not whole numbers: kept as they are
        odd = osm_tile.Sides([(0.5, 0), (700, 10)], [(3000, 0)], cell=400)
        self.assertEqual((odd.inside((100, 0)), odd.inside((2900, 5))), (True, False))
        self.assertEqual(dict(pickle.loads(pickle.dumps(odd)).grid.items()), {(0, 0): [(0.5, 0, True)],
                                                                             (1, 0): [(700, 10, True)], (7, 0): [(3000, 0, False)]})
        return inside, outside, asked, want

    def test_road_is_cut_at_the_old_border_node(self):
        # a road along x (its shape points go, the junction at x=600 stays); the old tile's nodes end at x=300 and the
        # neighbour's start at x=700, so the sides put the boundary near x=500. The old
        # border node is at x=620: the road has to end exactly there.
        from types import SimpleNamespace as NS
        y = 5550000
        ll = lambda x, yy: (x / 72000.0, yy * 0.000009)
        nodes = {i: ll(100 * i, y) for i in range(11)}
        nodes.update({20: ll(600, y + 100), 21: ll(600, y + 200), 30: ll(600, y - 700)})
        osm = NS(nodes=nodes, ways={1: ({"highway": "primary"}, list(range(11))),
                                    2: ({"highway": "residential"}, [6, 20, 21]),
                                    3: ({"highway": "residential"}, [6, 30])})
        sides = osm_tile.Sides([(100 * i, y) for i in range(4)], [(100 * i, y) for i in range(7, 11)])
        for inward in ({7: (590, y)},):                     # where the old road runs into the tile
            g = osm_tile.tile_graph_from_osm(osm, sides, {7: (620, y)}, inward=inward)
            self.assertEqual(g.on_road, 1)
            self.assertEqual(g.border, {("border", 7): 7})
            self.assertEqual(g.nodes[("border", 7)], (620, y))
            self.assertEqual([(a, b) for _, a, b, _, _ in g.links if ("border", 7) in (a, b)], [(6, ("border", 7))])
            self.assertEqual(max(x for x, _ in g.nodes.values()), 620)      # nothing beyond it
            self.assertIn((0, 6), [(a, b) for _, a, b, _, _ in g.links])    # one straight piece up to the junction
            # the side roads at x=600 leave the tile where there is no border node: each
            # ends at a point both tiles would compute alike (the middle of the piece)
            self.assertEqual({g.nodes[n]: key for n, key in g.free_cuts.items()},
                             {(600, y + 100): (2, 6, 21), (600, y - 350): (3, 6, 30)})
        # the same road as a field track, which the selection leaves out: the old disc has
        # a road there (the border node is on it), so the track is taken in, and with it the
        # left-out way that joins it to the roads
        nodes = {i: ll(100 * i, y) for i in range(11)}
        osm = NS(nodes=nodes, ways={1: ({"highway": "residential"}, [0, 1, 2]), 2: ({"highway": "service"}, [2, 3, 4]),
                                    3: ({"highway": "track"}, [4, 5, 6, 7, 8]), 4: ({"highway": "track"}, [8, 9, 10])})
        g = osm_tile.tile_graph_from_osm(osm, sides, {7: (620, y)}, include={"residential"}, inward={7: (590, y)})
        self.assertEqual((g.on_road, g.ways_added), (1, 2))
        self.assertEqual(sorted({w for _, _, _, _, w in g.links}), [1, 2, 3])
        g = osm_tile.tile_graph_from_osm(osm, sides, {}, include={"residential"})
        self.assertEqual(sorted({w for _, _, _, _, w in g.links}), [1])     # no border node, no track
        # a road that only passes near the border node at a right angle does not take it
        osm = NS(nodes={1: ll(620, y - 300), 2: ll(620, y + 300)}, ways={1: ({"highway": "primary"}, [1, 2])})
        g = osm_tile.tile_graph_from_osm(osm, sides, {7: (620, y)}, inward={7: (590, y)})
        self.assertEqual(g.on_road, 0)

    def test_border_node_takes_the_agreed_road(self):
        # two parallel roads 10 m apart; on its own the border node takes the one it lies
        # on and reports both; with a road agreed (the neighbour's choice), that one
        from types import SimpleNamespace as NS
        y = 5550000
        ll = lambda x, yy: (x / 72000.0, yy * 0.000009)
        nodes = {i: ll(100 * i, y) for i in range(11)}
        nodes.update({40 + i: ll(100 * i, y + 10) for i in range(11)})
        osm = NS(nodes=nodes, ways={1: ({"highway": "primary"}, list(range(11))),
                                    5: ({"highway": "primary"}, [40 + i for i in range(11)])})
        sides = osm_tile.Sides([(100 * i, y) for i in range(4)], [(100 * i, y) for i in range(7, 11)])
        g = osm_tile.tile_graph_from_osm(osm, sides, {7: (620, y)}, inward={7: (590, y)})
        self.assertEqual(osm_tile.placements(g), {7: (1, -1)})
        # ... with the road's next node on the tile's side and beyond (shape points are gone)
        self.assertEqual([r[1:] for r in g.border_roads[7]], [(1, -1, 0, 10, None), (5, -1, 40, 50, None)])
        self.assertEqual(g.border_on, {7: (1, -1, 0, 10, None)})
        self.assertLess(g.border_roads[7][0][0], 0.01)
        self.assertAlmostEqual(g.border_roads[7][1][0], 10.0, delta=0.5)
        g = osm_tile.tile_graph_from_osm(osm, sides, {7: (620, y)}, inward={7: (590, y)}, agreed={7: (5, -1, 15.0)})
        self.assertEqual(osm_tile.placements(g), {7: (5, -1)})
        self.assertEqual(g.border_on, {7: (5, -1, 40, 50, None)})
        self.assertEqual([w for _, a, b, _, w in g.links if ("border", 7) in (a, b)], [5])
        self.assertEqual(len(g.free_cuts), 1)               # the other road ends at the estimated edge
        # the agreed road, the other way round: the tile's part is beyond the border node
        g = osm_tile.tile_graph_from_osm(osm, sides, {7: (620, y)}, inward={7: (590, y)}, agreed={7: (5, 1, 15.0)})
        self.assertEqual(osm_tile.placements(g), {7: (5, 1)})
        # at a bend of the road the place is as near to two pieces: the one named is taken
        nodes = {0: ll(0, y), 1: ll(600, y), 2: ll(600, y + 600), 3: ll(1200, y + 600)}
        bend = NS(nodes=nodes, ways={1: ({"highway": "primary"}, [0, 1, 2, 3])})
        for piece, link in (((0, 1), (0, ("border", 7))), ((1, 2), (1, ("border", 7))), ((None, 2), (1, ("border", 7)))):
            g = osm_tile.tile_graph_from_osm(bend, sides, {7: (603, y - 3)}, inward={7: (590, y)},
                                             agreed={7: (1, -1, 10.0) + piece})
            self.assertEqual([(a, b) for _, a, b, _, _ in g.links if ("border", 7) in (a, b)], [link])
        # a road that is not there, or further away than agreed: the node stays off the roads
        for road in ((99, 1, 15.0), (5, -1, 6.0)):
            g = osm_tile.tile_graph_from_osm(osm, sides, {7: (620, y)}, inward={7: (590, y)}, agreed={7: road})
            self.assertEqual(osm_tile.placements(g), {})

    def test_two_border_nodes_on_one_road_have_the_tile_on_different_sides(self):
        # two old roads crossed the edge 80 m apart; OSM has one of them 8 m from the
        # second border node and the other 12 m from it. The second node cannot go on the
        # first one's road with the tile on the same side again: it takes the other road
        from types import SimpleNamespace as NS
        y = 5550000
        ll = lambda x, yy: (x / 72000.0, yy * 0.000009)
        nodes = {i: ll(100 * i, y) for i in range(11)}
        nodes.update({40 + i: ll(100 * i, y + 20) for i in range(11)})
        osm = NS(nodes=nodes, ways={1: ({"highway": "primary"}, list(range(11))),
                                    5: ({"highway": "primary"}, [40 + i for i in range(11)])})
        sides = osm_tile.Sides([(100 * i, y) for i in range(4)], [(100 * i, y) for i in range(7, 11)])
        g = osm_tile.tile_graph_from_osm(osm, sides, {7: (620, y), 8: (700, y + 8)}, inward={7: (590, y), 8: (670, y + 8)})
        self.assertEqual(osm_tile.placements(g), {7: (1, -1), 8: (5, -1)})

    def test_a_junction_two_border_nodes_claim(self):
        # border node 7 has the junction (node 6) on the tile's side, border node 8 on the
        # road that leaves it northwards has it on the other side, and is nearer to it
        from types import SimpleNamespace as NS
        y = 5550000
        ll = lambda x, yy: (x / 72000.0, yy * 0.000009)
        nodes = {i: ll(100 * i, y) for i in range(11)}
        nodes[20] = ll(600, y + 300)
        osm = NS(nodes=nodes, ways={1: ({"highway": "primary"}, list(range(11))), 2: ({"highway": "primary"}, [6, 20])})
        sides = osm_tile.Sides([(100 * i, y) for i in range(4)], [(100 * i, y) for i in range(7, 11)])
        border, inward = {7: (620, y), 8: (600, y + 10)}, {7: (590, y), 8: (600, y + 50)}
        # on its own, or when 7's partner is in a tile that stays as it is: both keep their road
        for shared in (None, {8}):
            g = osm_tile.tile_graph_from_osm(osm, sides, border, inward=inward, shared=shared)
            self.assertEqual(osm_tile.placements(g), {7: (1, -1), 8: (2, 1)})
            self.assertIn(6, g.nodes)
        # both partners in tiles built together: the nearer border node decides, as it
        # does in the other tile, which has the junction then; 7 is left without its road
        g = osm_tile.tile_graph_from_osm(osm, sides, border, inward=inward, shared={7, 8})
        self.assertEqual(osm_tile.placements(g), {8: (2, 1)})
        self.assertNotIn(6, g.nodes)

    def test_blocks_per_band(self):
        from ntg1 import xac_tile
        from ntg1.core import InvalidError
        self.assertEqual(xac_tile.allot_blocks([10000, 0, 50000], 4), [1, 0, 3])
        self.assertEqual(xac_tile.allot_blocks([31000, 0, 20000], 3), [2, 0, 1])
        with self.assertRaises(InvalidError):
            xac_tile.allot_blocks([31000, 100, 20000], 3)
        # a tile that grows takes spare blocks, and only as many as it needs
        self.assertEqual(xac_tile.allot_blocks([31000, 100, 20000], 3, spare=5), [2, 1, 1])
        with self.assertRaises(InvalidError):
            xac_tile.allot_blocks([91000, 100, 20000], 3, spare=2)

    def test_direction_bits_are_the_travel_from_the_first_node(self):
        from ntg1 import osm_xac as ox
        from ntg1.local_records import travel
        for d, bits in ox.DIRECTION_BITS.items():
            self.assertEqual((travel(bits, 0), travel(bits, 1)), (d, -d if d != 2 else 2))

    def test_block_bands(self):
        # a chain 0-1-2-3-4-5-6 of local roads; the level-2 network is link 0 (nodes 0, 1)
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        links = {i: NS(a=i, b=i + 1, word=4) for i in range(6)}
        links[2].word = 3                                   # nodes 2, 3: a more important road
        tile = NS(links=links, nodes={i: (i, 0) for i in range(7)})
        bands = ox.block_bands(tile, {2: ({0}, {0})})
        self.assertEqual(bands[:3], [set(), set(), {0, 1, 2}])       # the network and one link away
        self.assertEqual(bands[3:], [set(), set(), {3, 4}])          # class 3 and its neighbours
        bands = ox.block_bands(tile, {2: ({0, 1}, ()), 4: ({0}, ())})
        self.assertEqual(bands[0], {0, 1, 2})
        self.assertEqual(bands[2], {3})
        links[3].word = 3                                   # node 4 too
        bands = ox.block_bands(tile, {2: ({0, 1}, ()), 4: ({0}, ())})
        self.assertEqual(bands[3:], [{4, 5}, set(), set()])          # the middle of the first network

    def test_levels_over_a_group_of_tiles(self):
        # Two tiles side by side. A: outer border node 0 - 1 - 2 (shared with B) and a
        # branch 1 - 3 (shared with B too). B: 2' - 5 - 6 (outer border node); B's node at
        # the branch (3') leads nowhere. A alone keeps the branch (a route between two of
        # its border nodes); over the group it goes: no route across the two tiles uses it.
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        tail = [0, 1, 0x8002, 1, 0x8002, 1, 0x8002, 0, 0]          # slots at levels 1 to 3
        link = lambda a, b: NS(a=a, b=b, word=3, pair=())
        a = NS(nodes={0: (0, 0), 1: (1000, 0), 2: (2000, 0), 3: (1000, 1000)},
               links={0: link(0, 1), 1: link(1, 2), 2: link(1, 3)}, border={0: tail, 2: tail, 3: tail}, forbidden=set())
        b = NS(nodes={2: (2000, 0), 3: (1000, 1000), 5: (3000, 0), 6: (4000, 0)},
               links={0: link(2, 5), 1: link(5, 6)}, border={2: tail, 3: tail, 6: tail}, forbidden=set())
        tables = NS(primaryValues=[1.0] * 512, auxiliaryValues=[0.0] * 8)
        alone = ox.level_selection(a, tables, 3)[0]
        self.assertEqual(alone, {0, 1, 2})
        group = ox.group_selection({"A": a, "B": b}, tables, 3, {"A": {0, 1, 2}, "B": {0, 1}})
        self.assertEqual(group, {"A": {0, 1}, "B": {0, 1}})
        # the tile's own selection then follows what the group chose
        runs = ox.level_selection(a, tables, 3, {0, 1, 2}, group["A"])[1]
        self.assertEqual([[i for i, _ in run] for run in runs], [[0, 1]])       # one link from node 0 to node 2

    def test_a_new_border_pair_carries_the_levels_its_road_is_chosen_for(self):
        # A new road (a motorway opened since 2017) crosses from A to B where the disc has
        # no border node: a new pair 9 / 9', with a slot at level 1 only. The old crossing
        # (2) is on a longer way round. A: outer node 0 - 1, then 1 - 9 (new) and 1 - 2
        # (old, long); B: 9' - 5 and 2' - 5 (long), 5 - 6 (outer).
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        tail = [0, 1, 0x8002, 1, 0x8002, 1, 0x8002, 0, 0]          # slots at levels 1 to 3
        link = lambda a, b: NS(a=a, b=b, word=3, pair=())
        a = NS(nodes={0: (0, 0), 1: (1000, 0), 2: (2000, 3000), 9: (2000, 0)},
               links={0: link(0, 1), 1: link(1, 2), 2: link(1, 9)},
               border={0: tail, 2: tail, 9: list(ox.NEW_BORDER_TAIL)}, forbidden=set())
        b = NS(nodes={2: (2000, 3000), 9: (2000, 0), 5: (3000, 0), 6: (4000, 0)},
               links={0: link(2, 5), 1: link(5, 6), 2: link(9, 5)},
               border={2: tail, 6: tail, 9: list(ox.NEW_BORDER_TAIL)}, forbidden=set())
        tables = NS(primaryValues=[1.0] * 512, auxiliaryValues=[0.0] * 8)
        # level 2, per tile: without the new node only the old crossing's road is a through
        # route; with it the new road is one too
        self.assertEqual(ox.level_selection(a, tables, 2)[0], {0, 1})
        self.assertEqual(ox.level_selection(a, tables, 2, also={9})[0], {0, 1, 2})
        self.assertEqual(ox.level_selection(a, tables, 2, also={9, 77})[0], {0, 1, 2})     # 77: no node of the tile
        # level 3, over both tiles: the pair is one place, the route takes the new road
        within = {"A": {0, 1, 2}, "B": {0, 1, 2}}
        pair = (("A", 9), ("B", 9))
        self.assertEqual(ox.group_selection({"A": a, "B": b}, tables, 3, within), {"A": {0, 1}, "B": {0, 1}})
        self.assertEqual(ox.group_selection({"A": a, "B": b}, tables, 3, within, [pair]), {"A": {0, 2}, "B": {1, 2}})
        # a pair that leads to a tile outside the search is an outer border node on request
        self.assertEqual(ox.group_selection({"A": a}, tables, 2, {"A": {0, 1, 2}}, [pair]), {"A": {0, 1}})
        self.assertEqual(ox.group_selection({"A": a}, tables, 2, {"A": {0, 1, 2}}, [pair], [("A", 9), ("B", 9)]),
                         {"A": {0, 1, 2}})

    def test_an_old_border_node_keeps_the_levels_it_gains_when_its_slots_are_read_again(self):
        # build() reads an old border node's slots again (the neighbours laid out before
        # have moved): build_group's marks for the levels the node gains must stay, or the
        # node has no tail at those levels and the road is cut there (D11 at Hradec, Dec 14)
        from ntg1 import osm_xac as ox
        marked = [0, 7, 0x8010, 7, 0x8020, 0, 0x8001, 0, 1]         # slots 12--, marked at 3 and 4
        again = ox._with_marks([0, 9, 0x8040, 9, 0x8060, 0, 0x8000, 0, 0], marked)
        self.assertEqual(again, [0, 9, 0x8040, 9, 0x8060, 0, 0x8001, 0, 1])
        self.assertTrue(ox._placeholder(again, 3) and ox._placeholder(again, 4))
        self.assertFalse(ox._placeholder(again, 2))
        # a level the node has is left as the disc has it, and a tail without marks too
        plain = [0, 9, 0x8040, 9, 0x8060, 9, 0x8080, 0, 0]
        self.assertEqual(ox._with_marks(list(plain), marked), plain[:8] + [1])
        self.assertEqual(ox._with_marks(list(plain), plain), plain)

    def test_a_border_node_names_every_level_the_node_across_has(self):
        # West of Volos GR3B's road is level 3 up to the border and GR20 has no level 3 at
        # all. The disc's GR20 nodes name GR3B's level-3 node in their slot 3; without it
        # no route from far away reached the ferries of Volos (Athens to Skiathos, Dec 29)
        from ntg1 import osm_xac as ox
        gr3b = {1: (1, 10626), 2: (0, 2140), 3: (0, 633)}       # the node at levels 1-3
        gr20 = {1: (2, 6578), 2: (0, 2153)}                     # across: no level-3 unit
        blocks_3b = {1: list(range(31196, 31208)), 2: [31208], 3: [31209]}
        blocks_20 = {1: list(range(30589, 30600)), 2: [30600], 3: []}
        self.assertEqual(ox.pair_slots(gr3b, blocks_3b),         # GR20's slots
                         {1: (31197, 21252), 2: (31208, 4280), 3: (31209, 1266)})
        self.assertEqual(ox.pair_slots(gr20, blocks_20),         # GR3B's: none at level 3
                         {1: (30591, 13156), 2: (30600, 4306)})

    def test_an_old_border_node_whose_road_changed(self):
        # The disc's slots at an old border node were chosen for the road of 2017. Where
        # the road there is still the disc's, they stand; where it is a road built since
        # (no disc link under it) or a rule gave it another class, the levels are chosen
        # again (build_group joins such a pair at levels 3 and 4)
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        link = lambda a, b: NS(a=a, b=b)
        tags = {"highway": "primary"}
        nt = NS(tile=NS(links={0: link(0, 9), 1: link(1, 9), 2: link(2, 9), 3: link(3, 9), 4: link(4, 9), 5: link(5, 9)}),
                link_info={0: dict(tags=tags, old=(40, True), names=[]),                 # the disc's link
                           1: dict(tags=tags, old=None, names=[]),                       # built since
                           2: dict(tags=tags, old=(48, True), names=[], driven=0),       # raised over the group
                           3: dict(tags=None, old=(56, True), names=[]),                 # connector: a disc word
                           4: dict(tags=tags, old=None, names=[], like=0),               # like its way's disc piece
                           5: dict(tags=tags, old=(64, False), names=[], ramp=1)},       # a slip road's class
                old_of_border={0: 100, 1: 108, 2: 116, 3: 124, 4: 132, 5: 140})
        self.assertEqual(ox._changed_at(nt), {1, 2, 5})

    def test_a_like_piece_at_an_old_border_node_with_another_class(self):
        # A piece that took its word from another piece of its way ("like") is the disc's
        # road at an old border node only where the disc's link there has its class. The
        # A1 northbound at Tempi: V19 has a class-6 link at the GR32/GR33 crossing, the
        # piece took class 0 from further along the motorway; that pair is decided again
        # at levels 3 and 4, a like piece of the disc's class (or away from the border)
        # stays the disc's road
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        tags = {"highway": "motorway"}
        links = {0: NS(a=0, b=9, word=0x08), 1: NS(a=1, b=9, word=0x08), 2: NS(a=8, b=9, word=0x08),
                 3: NS(a=3, b=9, word=0x08)}
        info = {0: dict(tags=tags, old=None, names=[], like=7),           # at node 0: the disc has class 6
                1: dict(tags=tags, old=None, names=[], like=7),           # at node 1: the disc has class 0
                2: dict(tags=tags, old=None, names=[], like=7),           # at no old border node
                3: dict(tags=tags, old=(40, True), names=[])}             # the disc's own link
        ox.unlike_at(links, info, {0: {6}, 1: {0, 6}, 3: {6}})
        self.assertEqual([lid for lid in links if "unlike" in info[lid]], [0])
        self.assertEqual(info[0]["unlike"], [6])
        nt = NS(tile=NS(links=links), link_info=info, old_of_border={0: 100, 1: 108, 3: 124})
        self.assertEqual(ox._changed_at(nt), {0})

    def test_untagged_slip_roads_that_trap_are_two_way(self):
        # OSM's default makes a motorway_link without a oneway tag one-way as drawn. At the
        # north end of the A2 over Preseka the ramps from the northbound carriageway to the
        # road beside it are drawn towards the motorway: the carriageway had no way out. A
        # group of such links with a node that cannot be both entered and left is two-way;
        # an untagged ramp that works one way, a tagged one, one at the border and one
        # closed to traffic stay
        from ntg1 import osm_xac as ox
        mw, ramp = {"highway": "motorway", "oneway": "yes"}, {"highway": "motorway_link"}
        road = {"highway": "secondary"}
        links = [(1, 1, 2, road, 10), (2, 2, 3, road, 10), (3, 3, 1, road, 10),          # a two-way road
                 (4, 1, 5, ramp, 11), (5, 5, 6, mw, 12), (6, 6, 7, ramp, 13), (7, 7, 3, ramp, 13),
                 (8, 8, 6, ramp, 14), (9, 2, 8, mw, 15),                                    # works one way
                 (14, 2, 9, dict(ramp, oneway="yes"), 20), (10, 9, 10, mw, 16),            # a motorway that ...
                 (11, 10, 11, ramp, 17), (12, 12, 11, ramp, 18), (13, 12, 2, road, 19),     # ... ends at 11
                 (15, 3, 13, road, 21), (16, 13, 15, ramp, 22)]                             # to the border (15)
        self.assertEqual(ox.two_way_traps(links, border={15}), {11, 12})
        self.assertEqual(ox.two_way_traps(links[:9]), set())
        tagged = [(l, a, b, dict(t, oneway="yes") if t is ramp else t, w) for l, a, b, t, w in links]
        self.assertEqual(ox.two_way_traps(tagged, border={15}), set())
        self.assertEqual(ox.two_way_traps(links), {11, 12, 16})
        closed = [(l, a, b, dict(t, access="no") if l == 12 else t, w) for l, a, b, t, w in links]
        self.assertEqual(ox.two_way_traps(closed, border={15}), set())

    def test_classes_over_a_group_of_tiles(self):
        # A motorway (class 0, one-way west -> east) crosses from tile A into tile B at an
        # old border node pair; in B a piece of it took a service road's class. A second
        # carriageway runs back. Both lead outside at their far ends. Each tile on its own
        # finds its class-0 network in one piece; driven, the east-bound one is cut in B.
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        from ntg1.xac_tile import TileLink
        mw = {"highway": "motorway", "oneway": "yes"}
        east, west, service = 0x08 | 0x20, 0x10 | 0x20, 0x08 | 0xC6

        def tile(nodes, links, border):
            info = {i: dict(tags=mw, old=(8 * i, True), names=[]) for i in links}
            return ox.NewTile(NS(nodes=nodes, links={i: TileLink(i, *l) for i, l in links.items()}),
                              info, {n: 100 + n for n in border})
        a = tile({0: (0, 0), 1: (5000, 0), 10: (0, 20), 11: (5000, 20)},
                 {0: (0, 1, east), 1: (10, 11, west)}, (0, 1, 10, 11))
        b = tile({1: (5000, 0), 2: (5600, 0), 3: (6100, 0), 4: (15000, 0), 11: (5000, 20), 14: (15000, 20), 7: (5600, 300)},
                 {0: (1, 2, east), 1: (2, 3, service), 2: (3, 4, east), 3: (11, 14, west),
                  9: (2, 7, 0xC6)}, (1, 4, 11, 14))
        b.link_info[9] = dict(tags={"highway": "service"}, old=None, names=[])
        views = {"A": ox.class_view(a), "B": ox.class_view(b)}
        self.assertEqual(sorted(views["B"][0]), [0, 1, 2, 3])               # the yard's road is no main road
        b.link_info[1] = dict(b.link_info[1], tags=dict(mw, access="no"))   # a section OSM closes: left out
        self.assertEqual(sorted(ox.class_view(b)[0]), [0, 2, 3])
        b.link_info[1] = dict(b.link_info[1], tags=mw)
        self.assertEqual(views["B"][0][3][3:6], (0, -1, 0))                  # class, travel b -> a, motorway
        self.assertIs(views["B"][0][3][8], False)                           # no ferry
        report = {}
        classes = ox.group_classes(views, report=report)
        self.assertEqual(classes, {"B": {1: 0}})
        self.assertEqual((report["links"], report["tiles"], report["levels"][0]["raised"]), (1, 1, 1))
        ox.apply_classes(b, classes["B"])
        self.assertEqual((b.tile.links[1].word, b.link_info[1]["driven"]), (service & ~7, 0))
        self.assertEqual(ox.group_classes({"A": ox.class_view(a), "B": ox.class_view(b)}), {})
        # a new border node pair joins two tiles as well
        b.tile.links[1] = TileLink(1, 2, 3, service)
        del b.old_of_border[1], a.old_of_border[1]
        views = {"A": ox.class_view(a), "B": ox.class_view(b)}
        report = {}
        self.assertEqual(ox.group_classes(views, report=report), {})        # two dead ends: no way round at all
        self.assertEqual((report["levels"][0]["parts_left"], report["outside_places"]), (3, 2))
        self.assertEqual(ox.group_classes(views, [[("A", 1), ("B", 1)]]), {"B": {1: 0}})

    def test_a_slip_road_has_the_class_of_the_lesser_road_it_joins(self):
        """A motorway with an exit to a class-2 road and the entry from it: both slip roads were pieces of
        class 0. Where the motorway ends and turns round over two slip roads at a class-2 road, they are
        lowered as well and raised again, as the class-0 network cannot be driven without them."""
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        from ntg1.xac_tile import TileLink
        mw, slip, road = {"highway": "motorway", "oneway": "yes"}, {"highway": "motorway_link", "oneway": "yes"}, {"highway": "secondary"}
        east, ramp, two_way = 0x08 | 0x20, 0x08 | 0x20 | 0x400, 0x20 | 2

        def tile(nodes, links, border):
            info = {i: dict(tags=tags, old=(8 * i, True), names=[]) for i, (_, _, _, tags) in links.items()}
            return ox.NewTile(NS(nodes=nodes, links={i: TileLink(i, *l[:3]) for i, l in links.items()}),
                              info, {n: 100 + n for n in border})
        # a two-way road of class 0 from the border (20) to where the carriageways part (0)
        nodes = {20: (-9000, 0), 0: (0, 0), 1: (5000, 0), 2: (6000, 0), 3: (15000, 0), 13: (15000, 20),
                 7: (5500, -300), 8: (5500, -5000)}
        links = {0: (0, 1, east, mw), 1: (1, 2, east, mw), 2: (2, 3, east, mw), 3: (13, 0, east, mw),
                 4: (1, 7, ramp, slip), 5: (7, 2, ramp, slip), 6: (7, 8, two_way, road),
                 10: (20, 0, 0x20, {"highway": "trunk"})}
        through = tile(nodes, links, (20, 3, 13, 8))
        view = ox.class_view(through)
        self.assertEqual([i for i, p in view[0].items() if p[9]], [4, 5])
        report = {}
        self.assertEqual(ox.group_classes({"A": view}, report=report), {"A": {4: 2, 5: 2}})
        self.assertEqual(report["slip_roads"], {"slip_roads": 2, "sunk_from_class_0": 2, "lowered": 2, "kept": 2})
        # the motorway ends at a class-2 road, 9 km on: its two last slip roads are the way round
        nodes = {**nodes, 9: (15300, -200), 14: (15300, -5000)}
        links = {**links, 7: (3, 9, ramp, slip), 8: (9, 13, ramp, slip), 9: (9, 14, two_way, road)}
        ends = tile(nodes, links, (20, 8, 14))
        report = {}
        self.assertEqual(ox.group_classes({"A": ox.class_view(ends)}, report=report), {"A": {4: 2, 5: 2, 7: 0, 8: 0}})
        self.assertEqual((report["slip_roads"]["lowered"], report["slip_roads"]["kept"]), (4, 2))
        self.assertEqual(report["levels"][0]["raised"], 2)

    def test_every_motorway_has_the_class_of_a_motorway(self):
        """The disc has no motorway in tile B, and a new one took the class of the main road beside it
        there (Poland's S61): it is of class 0 between the tiles A and C, also where another road of class 0
        joins them, and so is one that the disc has with class 1. A stub that joins nothing sinks."""
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        from ntg1.xac_tile import TileLink
        mw = {"highway": "motorway", "oneway": "yes"}
        out, back, minor = 0x08 | 0x20, 0x10 | 0x20, 0x01

        def tile(x, words, old, border):
            nodes = {0: (x, 0), 1: (x + 50000, 0), 2: (x, 20), 3: (x + 50000, 20)}
            links = {i: TileLink(i, a, b, w | words) for i, a, b, w in ((0, 0, 1, out), (1, 2, 3, back))}
            info = {i: dict(tags=mw, old=(8 * i, True) if old else None, names=[]) for i in links}
            return ox.NewTile(NS(nodes=nodes, links=links), info, {n: 100 + n for n in border})
        a, b, c = tile(0, 0, True, (0, 1, 2, 3)), tile(50000, minor, False, (0, 1, 2, 3)), tile(100000, 0, True, (0, 1, 2, 3))
        views = {k: ox.class_view(t) for k, t in zip("ABC", (a, b, c))}
        self.assertEqual(ox.low_motorways(b), {0: 0, 1: 0})
        self.assertEqual((ox.low_motorways(a), ox.group_classes(views)), ({}, {"B": {0: 0, 1: 0}}))
        # a road of class 0 around it (the way via Bialystok) joins A and C already: no part of the
        # network is stranded for want of the motorway, which is of class 0 all the same
        b.tile.nodes[6] = (75000, 40000)
        for i, (n, m) in enumerate(((0, 6), (6, 1), (2, 6), (6, 3)), 4):
            b.tile.links[i] = TileLink(i, n, m, 0x20)
            b.link_info[i] = dict(tags={"highway": "trunk"}, old=(8 * i, True), names=[])
        unraised = ({i: p[:3] + (b.tile.links[i].word & 7,) + p[4:] for i, p in ox.class_view(b)[0].items()}, ox.class_view(b)[1])
        self.assertEqual(ox.group_classes(dict(views, B=unraised)), {})
        self.assertEqual(ox.group_classes(dict(views, B=ox.class_view(b))), {"B": {0: 0, 1: 0}})
        # one carriageway on a road of the disc of class 1, the other on none (the D10): both alike
        b.link_info[0] = dict(b.link_info[0], old=(8, True))
        self.assertEqual(ox.group_classes(dict(views, B=ox.class_view(b))), {"B": {0: 0, 1: 0}})
        # one OSM closes, and one the disc has as a road being built, stay as they are
        b.link_info[1] = dict(b.link_info[1], tags=dict(mw, access="no"))
        b.tile.links[0] = TileLink(0, 0, 1, out | 0x06)
        self.assertEqual(ox.low_motorways(b), {})
        # 2 km of one carriageway that end in a field: nobody can drive on or back, so it sinks again
        b = tile(50000, 0, True, (0, 1, 2, 3))
        b.tile.nodes[5] = (75000, -2000)
        b.tile.links[2] = TileLink(2, 0, 5, out | minor)
        b.link_info[2] = dict(tags=mw, old=None, names=[])
        self.assertEqual(ox.low_motorways(b), {2: 0})
        self.assertEqual(ox.group_classes(dict(views, B=ox.class_view(b))), {"B": {2: 4}})

    def test_an_island_keeps_its_classes_where_a_ferry_landed(self):
        """A mainland road of class 1 (100 km, leading outside at both ends) and an island with 4 km of class 1
        and 3 km of class 2 that no road joins to it. Without the old disc's ferry the island's roads sink to
        class 4 (Crete on the Greek builds of December). Where a class-1 ferry landed they keep their classes;
        where a class-2 ferry landed the class-1 road sinks to 2 and stays there. The ferry may land in the
        island's own tile, or end at a border node that the sea's tile shares with the island's."""
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        from ntg1.xac_tile import TileLink

        def tile(nodes, links, border, landings=(), ends=()):
            info = {i: dict(tags={"highway": kind}, old=(8 * i, True), names=[]) for i, (a, b, w, kind) in links.items()}
            return ox.NewTile(NS(nodes=nodes, links={i: TileLink(i, *l[:3]) for i, l in links.items()}),
                              info, {n: 100 + n for n in border}, landings=(list(landings), list(ends)))
        main = {0: (0, 0), 1: (100000, 0), 5: (500, 300), 6: (900, 300)}
        land = tile(main, {0: (0, 1, 0x21, "trunk")}, (0, 1))
        nodes = {0: (0, -50000), 1: (4000, -50000), 2: (4000, -53000), 9: (0, -50500)}
        links = {0: (0, 1, 0x21, "trunk"), 1: (1, 2, 0x22, "primary")}
        port = (0, -50500)

        def classes(*landings, sea=None, land=land, links=links, nodes=nodes):
            report = {}
            views = {"A": ox.class_view(land), "B": ox.class_view(tile(nodes, links, (9,), landings))}
            if sea is not None:
                views["S"] = ox.class_view(sea)
            return ox.group_classes(views, report=report), report
        found, report = classes()
        self.assertEqual((found, report["landings"], report["outside_places"]), ({"B": {0: 4, 1: 4}}, 0, 3))
        found, report = classes(port + (1,))
        self.assertEqual((found, report["landings"], report["outside_places"]), ({}, 1, 3))
        self.assertEqual([(l["sunk"], l["parts_left"]) for _, l in sorted(report["levels"].items())],
                         [(0, 0), (0, 1), (0, 1), (0, 1)])
        self.assertEqual(classes(port + (2,))[0], {"B": {0: 2}})
        self.assertEqual(classes(port + (4,))[0], {"B": {0: 4, 1: 4}})      # a local ferry holds no main road
        self.assertEqual(classes((0, -70000, 1))[0], {"B": {0: 4, 1: 4}})   # 19.5 km from the island's roads
        # of two parts at the landing the longer is the island's network: a stub at the quay sinks
        stub = ({**nodes, 7: (0, -50600), 8: (50, -50600)}, {**links, 2: (7, 8, 0x21, "trunk")})
        self.assertEqual(classes(port + (1,), nodes=stub[0], links=stub[1])[0], {"B": {2: 4}})
        # the mainland's end of the ferry holds nothing: the largest network is there itself
        stray = tile(main, {0: (0, 1, 0x21, "trunk"), 1: (5, 6, 0x21, "trunk")}, (0, 1), [(0, 300, 1)])
        self.assertEqual(classes(port + (1,), land=stray), ({"A": {1: 4}}, classes(port + (1,), land=stray)[1]))
        self.assertEqual(classes(port + (1,), land=stray)[1]["landings"], 2)
        # the ferry is the sea tile's and ends at the border node (9) it shares with the island's tile
        sea = tile({5: port, 6: (0, -10000)}, {}, (5, 6), ends=[port + (1,), (0, -10000, 1)])
        self.assertEqual(ox.port_landings({"S": ox.class_view(sea), "B": ox.class_view(tile(nodes, links, (9,)))}),
                         [port + (1,)])
        found, report = classes(sea=sea)
        self.assertEqual((found, report["landings"]), ({}, 1))
        # ... and crosses to another sea tile at a border node where both have it: no port
        sea2 = tile({7: port}, {}, (7,), ends=[port + (1,)])
        views = {"S": ox.class_view(sea), "T": ox.class_view(sea2), "B": ox.class_view(tile(nodes, links, (9,)))}
        self.assertEqual(ox.port_landings(views), [])
        # the nodes of the main roads within 2 km of a landing
        views = {"B": ox.class_view(tile(nodes, links, (9,)))}
        self.assertEqual(ox.landing_nodes(views, [port + (1,)]), [(1, [("B", 0)])])
        self.assertEqual(ox.landing_nodes(views, [(4000, -53400, 2), (2000, -51500, 1)]), [(2, [("B", 2)])])
        self.assertEqual(ox.landing_nodes(views, [(4000, -51500, 3)]), [(3, [("B", 1), ("B", 2)])])
        self.assertEqual(ox.landing_nodes(views, []), [])

    def test_ferry_landings_of_an_old_tile(self):
        """A ferry from a border node at sea (0) by a junction at sea (1) to a port with a road (2), a car train
        from the junction to a pier without a road (4), and a bridge, which has bit 10 in the other pair word."""
        from types import SimpleNamespace as NS
        from unittest import mock
        from ntg1 import osm_xac as ox
        points = [NS(x=10 * i, y=7 * i, recordOffset=100 + i) for i in range(6)]

        def edge(a, b, word, pair=()):
            return NS(from_=a, to=b, attributeDecoding=dict(pairWords=list(pair), expandedDictionaryWord=word))
        old = NS(points=points, edges=[edge(0, 1, 0x40000C1, (0, 0x400)), edge(1, 2, 0x40000C1, (0x1000, 0x400)),
                                       edge(2, 3, 0x22), edge(1, 4, 0x40000A4, (0, 0x200)),
                                       edge(3, 5, 0x40000022, (0x400, 0))])
        self.assertEqual(ox.ferry_landings(old, {100: (0, 0)}), ([(20, 14, 1), (40, 28, 4)], [(0, 0, 1)]))
        self.assertEqual(ox.ferry_landings(old), ([(0, 0, 1), (20, 14, 1), (40, 28, 4)], []))
        self.assertEqual(ox.ferry_landings(NS(points=points, edges=old.edges[2:3])), ([], []))
        # the port's road is a stub that ends at a border node (3): the roads are the next tile's, and the
        # ferry ends at that node (Paros in the Aegean's tile)
        self.assertEqual(ox.quays(old, {100, 103}), {2: 3})
        self.assertEqual(ox.ferry_landings(old, {100, 103}), ([(40, 28, 4)], [(0, 0, 1), (30, 21, 1)]))
        self.assertEqual(ox.quays(old, {100}), {})                          # no border node on the port's road
        with mock.patch.object(ox, "QUAY_NODES", 1):                        # a network of roads, not a stub
            self.assertEqual(ox.quays(old, {100, 103}), {})
        with mock.patch.object(ox, "FERRY_TIE_M", 20.0):                    # nor roads that lead far (node 5: 51 m)
            self.assertEqual(ox.quays(old, {100, 103}), {})
        with mock.patch.object(ox, "FERRY_TIE_M", 60.0):
            self.assertEqual(ox.quays(old, {100, 103, 105}), {2: 3})        # the nearest border node

    def test_a_landing_with_many_ferries_stays_a_node_beside_the_road(self):
        """Santorini's port: more ferries at a landing than a node may have links with the road node's own.
        The landing stays a node at its old place, and a leg like its main ferry joins it to the road."""
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        from ntg1.xac_tile import TileLink
        at = [(0, 440000), (100, 440000)] + [(1000 * k, 400000) for k in range(6)]
        points = [NS(x=x, y=y, recordOffset=100 + i) for i, (x, y) in enumerate(at)]

        def edge(k, a, b, word):
            return NS(from_=a, to=b, recordOffset=8 * k, nameIDs=[k],
                      attributeDecoding=dict(pairWords=[0, 0x400] if k < 9 else [], expandedDictionaryWord=word, listWords=[]))
        # the landing (0) with a stub of road (0-1) and a ferry to each of six nodes at sea; the fourth is the
        # main one (class 3, the others 4), the sixth is on level 3
        words = [0x20010C4, 0x20010C4, 0x20010C4, 0x20010C3, 0x20010C4, 0x30010C4]

        def old(n):
            return NS(points=points, edges=[edge(9, 0, 1, 0x22)] + [edge(k, 0, 2 + k, words[k]) for k in range(n)])

        def new():
            nodes = {10: (0, 440300), 11: (400, 440300), 12: (0, 441000)}
            links = {0: TileLink(0, 10, 11, 0x24), 1: TileLink(1, 10, 12, 0x24)}
            info = {k: dict(tags={"highway": "residential"}, old=None, names=[]) for k in links}
            return nodes, links, info
        nodes, links, info = new()
        counts = ox.add_ferries(old(5), nodes, links, info, {})                 # 2 roads and 5 ferries: seven links
        self.assertEqual((counts["landings"], counts["legs"], counts["links"]), (1, 0, 5))
        self.assertEqual(sum(1 for l in links.values() if 10 in (l.a, l.b)), ox.MAX_NODE_LINKS)
        nodes, links, info = new()
        counts = ox.add_ferries(old(6), nodes, links, info, {})                 # one more: the landing stays apart
        self.assertEqual((counts["landings"], counts["legs"], counts["links"]), (1, 1, 7))
        self.assertEqual(nodes[("ferry", 100)], at[0])
        at_road = [l for l in links.values() if 10 in (l.a, l.b)]
        self.assertEqual(len(at_road), 3)
        leg = at_road[2]
        self.assertEqual((leg.a, leg.b, leg.word, leg.pair), (("ferry", 100), 10, 0x20010C3, (0, 0x400)))
        self.assertEqual(info[leg.id],
                         dict(tags=None, old=(24, True), names=[3], ferry=True, level=3))
        self.assertEqual(sum(1 for l in links.values() if ("ferry", 100) in (l.a, l.b)), 7)

    def test_the_old_ferries_are_links_of_the_new_tile(self):
        """The old tile: a ferry from a border node at sea (0) by a junction at sea (1) to a port with a road
        (2), a car train from the junction to a pier without a road (4), a road 2-3 and a bridge 3-5. The new
        tile has the border node, a road 600 m from the old port and a footpath beside the port."""
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox, attribute_encode as ae
        from ntg1.xac_tile import TileLink
        at = [(0, 400000), (0, 420000), (0, 440000), (500, 440000), (30000, 420000), (900, 440000)]
        points = [NS(x=x, y=y, recordOffset=100 + i) for i, (x, y) in enumerate(at)]

        def edge(k, a, b, word, pair=(), names=()):
            return NS(from_=a, to=b, recordOffset=8 * k, nameIDs=list(names),
                      attributeDecoding=dict(pairWords=list(pair), expandedDictionaryWord=word, listWords=[]))
        old = NS(points=points, edges=[edge(0, 0, 1, 0x40010C1, (0, 0x400), [7]), edge(1, 1, 2, 0x40010C1, (0x1000, 0x400)),
                                       edge(2, 2, 3, 0x22), edge(3, 1, 4, 0x60010A4, (0, 0x200)),
                                       edge(4, 3, 5, 0x40000022, (0x400, 0))])

        def new():
            nodes = {"b": at[0], 10: (0, 440500), 11: (400, 440500), 12: (0, 440010), 13: (10, 440010)}
            links = {0: TileLink(0, 10, 11, 0x24), 1: TileLink(1, 12, 13, 0x3D)}      # a street; a footpath (closed)
            info = {0: dict(tags={"highway": "residential"}, old=None, names=[]),
                    1: dict(tags={"highway": "footway"}, old=None, names=[])}
            return nodes, links, info
        nodes, links, info = new()
        counts = ox.add_ferries(old, nodes, links, info, {100: "b"})
        self.assertEqual({k: counts[k] for k in ("links", "landings", "alone", "cut")}, dict(links=3, landings=1, alone=1, cut=0))
        self.assertAlmostEqual(counts["tie_m"], 500 * 0.000009 * 111195, places=0)       # node 10, not the footpath
        self.assertEqual([(l.a, l.b, l.word, l.pair) for i, l in sorted(links.items())][2:],
                         [("b", ("ferry", 101), 0x40010C1, (0, 0x400)), (("ferry", 101), 10, 0x40010C1, (0x1000, 0x400)),
                          (("ferry", 101), ("ferry", 104), 0x60010A4, (0, 0x200))])
        self.assertEqual(nodes[("ferry", 101)], at[1])
        self.assertEqual(nodes[("ferry", 104)], at[4])
        # each with the level the old disc had it on (bits 25-24 of its word, 4 as 0): ferry_levels
        self.assertEqual(info[2], dict(tags=None, old=(0, True), names=[7], ferry=True, level=4))
        self.assertEqual(info[4]["level"], 2)
        self.assertEqual(len(nodes), 7)
        # the nearest road node is the end of a one-way road that a car cannot leave: the landing is tied to
        # the nearest node that roads lead on from, there and back
        nodes, links, info = new()
        nodes.update({20: (0, 440100), 21: (300, 440100), 30: (0, 440300), 31: (0, 441000)})
        links[5], links[6] = TileLink(5, 21, 20, 0x24 | 0x08), TileLink(6, 30, 31, 0x24)
        info[5] = info[6] = dict(tags={"highway": "service"}, old=None, names=[])
        ox.add_ferries(old, nodes, links, info, {100: "b"})
        self.assertEqual([l.b for l in links.values() if l.a == ("ferry", 101) and l.word & 7 == 1], [30])
        # the old port's road ends at a border node: the ferry lands there, whatever roads the new tile has
        nodes, links, info = new()
        nodes["quay"] = at[3]
        counts = ox.add_ferries(old, nodes, links, info, {100: "b", 103: "quay"})
        self.assertEqual({k: counts[k] for k in ("links", "landings", "quays", "alone")}, dict(links=3, landings=0, quays=1, alone=1))
        self.assertEqual((links[3].a, links[3].b), (("ferry", 101), "quay"))
        # no road within reach: the port is a node of its own; a half takes only the links on its side
        nodes, links, info = new()
        counts = ox.add_ferries(old, nodes, links, info, {100: "b"}, within=400.0)
        self.assertEqual((counts["landings"], counts["alone"], links[3].b), (0, 2, ("ferry", 102)))
        nodes, links, info = new()
        # a tile split at x = 20000: the car train crosses the line. Each piece has a cut node there
        # (ferry_cuts), at one place and with one key, and takes its part of the link
        from ntg1.osm_tile import HalfSides
        west, east = HalfSides(NS(), 0, 20000, True), HalfSides(NS(), 0, 20000, False)
        self.assertEqual(ox.half_planes(west), [(0, 20000, True)])
        self.assertEqual(ox.half_planes(NS()), [])
        cut = ("cut", ox.FERRY_CUT)
        made = {}
        for name, half in (("west", west), ("east", east)):
            graph = NS(nodes={}, free_cuts={})
            self.assertEqual(ox.ferry_cuts(graph, old, half), 1)
            self.assertEqual((graph.nodes, graph.free_cuts), ({cut: (20000, 420000)}, {cut: (("ferry", 24, 0, 20000), None, None)}))
            nodes, links, info = new()
            nodes.update(graph.nodes)
            counts = ox.add_ferries(old, nodes, links, info, {100: "b"} if name == "west" else {}, ox.half_planes(half),
                                    {(24, 0, 20000): cut})
            made[name] = ({k: counts[k] for k in ("links", "landings", "alone", "cut")},
                          [(l.a, l.b) for i, l in sorted(links.items())][2:])
        self.assertEqual(made["west"], (dict(links=3, landings=1, alone=0, cut=0),
                                        [("b", ("ferry", 101)), (("ferry", 101), 10), (("ferry", 101), cut)]))
        self.assertEqual(made["east"], (dict(links=1, landings=0, alone=1, cut=0), [(cut, ("ferry", 104))]))
        self.assertEqual(ox.ferry_cuts(NS(nodes={}, free_cuts={}), old, NS()), 0)          # a whole tile: no line
        nodes, links, info = new()                      # without the cut node the part is left out
        counts = ox.add_ferries(old, nodes, links, info, {100: "b"}, [(0, 20000, True)])
        self.assertEqual((counts["links"], counts["cut"], counts["alone"]), (2, 1, 0))
        # the part of a line inside a piece: its ends, on a line of the piece where it goes on beyond
        self.assertEqual(ox.ferry_span((0, 0), (100, 50), []), (((0, 0), None), ((100, 50), None)))
        self.assertEqual(ox.ferry_span((0, 0), (100, 50), [(0, 40, True)]), (((0, 0), None), ((40, 20), (0, 40))))
        self.assertEqual(ox.ferry_span((0, 0), (100, 50), [(0, 40, False)]), (((40, 20), (0, 40)), ((100, 50), None)))
        self.assertEqual(ox.ferry_span((0, 0), (100, 50), [(0, 80, True), (0, 40, False)]),     # a piece split again
                         (((40, 20), (0, 40)), ((80, 40), (0, 80))))
        self.assertEqual(ox.ferry_span((0, 0), (100, 50), [(1, 25, False), (0, 40, True)]), None)
        self.assertEqual(ox.ferry_span((0, 0), (100, 50), [(1, 60, False)]), None)
        # a tile without ferries stays as it is, and no road takes a ferry's word
        nodes, links, info = new()
        self.assertEqual(ox.add_ferries(NS(points=points, edges=old.edges[2:3]), nodes, links, info, {})["links"], 0)
        self.assertEqual(len(links), 2)
        self.assertFalse(ae.may_inherit({"highway": "service"}, (0, 0x400), 0x40010C4))
        self.assertFalse(ae.may_inherit({"highway": "service"}, (0, 0x200), 0x40010C4))
        self.assertTrue(ae.may_inherit({"highway": "service"}, (0x400, 0), 0x24))

    def test_an_island_keeps_its_classes_where_the_ferry_ends_in_a_stub(self):
        """With the ferries among the pieces the core reaches an island's quay by sea. A mainland road m0-m1
        (100 km, class 1), a ferry m1-q, a stub of class 1 at the quay (q-s, 100 m) and the island's road i0-i1
        (4 km, class 1) that no piece joins to the quay: the island's road stays, as the core has only the stub
        there. A stray kilometre at the mainland's port sinks: the core's roads are there themselves."""
        from ntg1 import attribute_encode as ae
        pieces = {"main": ("m0", "m1", 100000.0, 1, 0, 1), "ferry": ("m1", "q", 50000.0, 1, 0, None),
                  "stub": ("q", "s", 100.0, 1, 0, None), "island": ("i0", "i1", 4000.0, 1, 0, 1),
                  "stray": ("t0", "t1", 1000.0, 1, 0, 1)}
        pieces = {i: p + (None, None, i == "ferry") for i, p in pieces.items()}     # no places; which one is a ferry
        landings = [(1, ["q", "s", "i0"]), (1, ["m1", "t0"])]
        for compiled in (False, None):
            self.assertEqual(ae.connect_directed(pieces, {"m0": "north"}, compiled=compiled, landings=landings),
                             {"stray": 4})
            plain = {i: p[:6] for i, p in pieces.items()}       # the ferry not told apart: the core is at the quay
            self.assertEqual(ae.connect_directed(plain, {"m0": "north"}, compiled=compiled, landings=landings),
                             {"stray": 4, "island": 4})
            # a ferry that joins nothing is no part to keep: it sinks, the island's road stays
            lone = {**pieces, "ferry": ("x", "y", 5000.0, 1, 0, None, None, None, True)}
            self.assertEqual(ae.connect_directed(lone, {"m0": "north"}, compiled=compiled,
                                                 landings=[(1, ["i0", "y"])]),
                             {"stray": 4, "stub": 4, "ferry": 4})

    def test_a_ferrys_landing_has_its_loop_of_road_on_the_ferrys_levels(self):
        """Skiathos on V19's level 2: the ferry, the road from the quay (x) to a small roundabout
        (j, a, b, one-way) and the roundabout; a street leaves at j. A unit north is a metre."""
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        from ntg1.xac_tile import TileLink
        y = 4000000
        nodes = {"x": (0, y), "j": (0, y + 190), "a": (-10, y + 205), "b": (10, y + 205), "c": (300, y + 190),
                 ("ferry", 1): (0, y - 50000), ("ferry", 2): (-40000, y)}
        roads = {0: ("x", "j", 0x23), 1: ("j", "a", 0x23 | 0x08), 2: ("a", "b", 0x23 | 0x08), 3: ("b", "j", 0x23 | 0x08),
                 4: ("j", "c", 0x24)}

        def tile(roads):
            links = {i: TileLink(i, a, b, word) for i, (a, b, word) in roads.items()}
            info = {i: dict(tags={"highway": "tertiary"}, old=None, names=[]) for i in roads}
            links[8] = TileLink(8, ("ferry", 1), "x", 0x30010C3, (0, 0x400))
            info[8] = dict(tags=None, old=(0, True), names=[], ferry=True, level=3)
            links[9] = TileLink(9, ("ferry", 2), "x", 0x10010C4, (0, 0x400))
            info[9] = dict(tags=None, old=(8, True), names=[], ferry=True, level=1)
            return links, info
        links, info = tile(roads)
        at = ox.car_roads(links, info)
        self.assertEqual(ox.landing_loop(nodes, at, "x"), ((0, 1, 2, 3), ("a", "b")))
        self.assertEqual(ox.landing_loop(nodes, at, ("ferry", 1)), ((), ()))          # at sea
        self.assertEqual(ox.landing_loop(nodes, at, "x", reach=300.0), ((0,), ()))      # too far round: the road to the fork
        nt = NS(tile=NS(nodes=nodes, links=links, border={}), link_info=info)
        self.assertEqual(ox.ferry_levels(nt), ({2: {8, 0, 1, 2, 3}, 3: {8, 0, 1, 2, 3}, 4: set()}, {"a", "b"}, {}))
        # the roundabout the other way round: the same links, driven the other way
        links, info = tile({**roads, 1: ("a", "j", 0x23 | 0x08), 2: ("b", "a", 0x23 | 0x08), 3: ("j", "b", 0x23 | 0x08)})
        self.assertEqual(ox.landing_loop(nodes, ox.car_roads(links, info), "x"), ((0, 3, 2, 1), ("a", "b")))
        # a block of two-way streets is a way round as well; a service road of the closed class is not
        links, info = tile({**roads, 1: ("j", "a", 0x23), 2: ("a", "b", 0x23), 3: ("b", "j", 0x23)})
        self.assertEqual(set(ox.landing_loop(nodes, ox.car_roads(links, info), "x")[0]), {0, 1, 2, 3})
        links[2] = TileLink(2, "a", "b", 0x26)
        self.assertEqual(ox.landing_loop(nodes, ox.car_roads(links, info), "x"), ((0,), ()))
        # no ferry of a level above 1: nothing
        info[8]["level"] = 1
        self.assertEqual(ox.ferry_levels(NS(tile=NS(nodes=nodes, links=links, border={}), link_info=info)),
                         ({2: set(), 3: set(), 4: set()}, set(), {}))

    def test_a_quay_of_another_tiles_ferry_has_its_loop_too(self):
        """Parikia: the ferry is the sea tile's and ends at the quay's border node (q); the port's roads are
        Paros' tile's, which has the loop on the ferry's levels."""
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        from ntg1.xac_tile import TileLink
        y = 4000000
        sea = NS(tile=NS(nodes={"q": (0, y), ("ferry", 1): (0, y - 50000), "s": (500, y)},
                         links={8: TileLink(8, ("ferry", 1), "q", 0x20010C3, (0, 0x400)),
                                9: TileLink(9, ("ferry", 1), "s", 0x10010C4, (0, 0x400))},
                         border={"q": [], "s": []}),
                 link_info={8: dict(tags=None, old=(0, True), names=[], ferry=True, level=2),
                            9: dict(tags=None, old=(8, True), names=[], ferry=True, level=1)})
        self.assertEqual(ox.ferry_levels(sea), ({2: {8}, 3: set(), 4: set()}, set(), {"q": 2}))
        roads = {0: ("Q", "j", 0x23), 1: ("j", "a", 0x23 | 0x08), 2: ("a", "b", 0x23 | 0x08), 3: ("b", "j", 0x23 | 0x08)}
        land = NS(tile=NS(nodes={"Q": (0, y), "j": (0, y + 90), "a": (-10, y + 105), "b": (10, y + 105), "S": (500, y)},
                          links={i: TileLink(i, a, b, word) for i, (a, b, word) in roads.items()}, border={"Q": [], "S": []}),
                  link_info={i: dict(tags={"highway": "tertiary"}, old=None, names=[]) for i in roads})
        self.assertEqual(ox.ferry_levels(land), ({2: set(), 3: set(), 4: set()}, set(), {}))
        quays = ox.ferry_quays([[("sea", "q"), ("land", "Q")], [("sea", "s"), ("land", "S")]], {"sea": {"q": 2}, "land": {}})
        self.assertEqual(quays, {"land": {"Q": 2}})      # not where the ferry of level 1 ends
        self.assertEqual(ox.ferry_levels(land, quays["land"]), ({2: {0, 1, 2, 3}, 3: set(), 4: set()}, {"a", "b"}, {}))
        # a ferry cut at a border in the sea ends at both sides' node: no quay
        self.assertEqual(ox.ferry_quays([[("sea", "q"), ("land", "Q")]], {"sea": {"q": 3}, "land": {"Q": 3}}), {})

    def test_the_way_out_of_a_port_has_the_ferrys_class(self):
        """A quay (b, a border node) with the port's service roads b-1-2, a street 2-3 and a main road 3-4;
        a tertiary road leaves at 2. North is up, a unit is a metre."""
        from types import SimpleNamespace as NS
        from ntg1 import osm_xac as ox
        from ntg1.xac_tile import TileLink
        nodes = {"b": (0, 400000), 1: (0, 400200), 2: (0, 400500), 3: (0, 401000), 4: (0, 402000), 5: (300, 400500),
                 6: (100, 400200), 7: (50, 400350), ("ferry", 1): (0, 390000)}

        def tile():
            roads = {0: ("b", 1, 0xC6, "service"), 1: (1, 2, 0xC6, "service"), 2: (2, 3, 0x24, "residential"),
                     3: (3, 4, 0x21, "primary"), 4: (2, 5, 0x23, "tertiary"), 5: (1, 6, 0x24, "service")}
            links = {i: TileLink(i, a, b, word) for i, (a, b, word, kind) in roads.items()}
            info = {i: dict(tags={"highway": kind}, old=None, names=[]) for i, (a, b, word, kind) in roads.items()}
            links[9] = TileLink(9, ("ferry", 1), "b", 0x40010C1, (0, 0x400))
            info[9] = dict(tags=None, old=(0, True), names=[], ferry=True)
            return links, info
        links, info = tile()
        self.assertEqual(ox.ferry_ends(links, info), {"b": 1})
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}), {0: 1, 1: 1, 2: 1})
        # the main road too far: to the nearest road of class 3, where the class networks take over
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}, reach=900.0), {0: 3, 1: 3})
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}, reach=400.0), {})
        # no main road of class 3 either: to the nearest main road, with class 3
        links[4] = TileLink(4, 2, 5, 0x24)
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}, reach=900.0), {0: 3, 1: 3})
        # a street with the old port road's class is not the network (Chios): the way leads on to the main road
        links, info = tile()
        links[0], info[0] = TileLink(0, "b", 1, 0x21), dict(tags={"highway": "residential"}, old=None, names=[])
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}), {1: 1, 2: 1})
        links, info = tile()
        # a ferry of class 4: to the street, not to the service road of class 4 beside the quay
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 4}), {0: 4, 1: 4})
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 7}), {})
        self.assertEqual(ox.port_ways(nodes, links, info, {}), {})
        # one-way through the port: the way out and the way back in both rise
        links, info = tile()
        links[1] = TileLink(1, 1, 2, 0xC6 | 0x08)
        links[6], links[7] = TileLink(6, 2, 7, 0xC6 | 0x08), TileLink(7, 1, 7, 0xC6 | 0x10)
        info[6] = info[7] = dict(tags={"highway": "service"}, old=None, names=[])
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}), {0: 1, 1: 1, 2: 1, 6: 1, 7: 1})
        del links[6]                                # no way back to the quay: the way out rises alone
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}), {0: 1, 1: 1, 2: 1})
        # the way back comes in at another border node (5, over the tertiary road's far end): the way out
        # ends there, and the next tile is told (passed)
        passed = {}
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}, reach=600.0, border={"b", 5}, passed=passed),
                         {0: 3, 1: 3})
        self.assertEqual(passed, {})                # the tertiary road is the network at class 3: nothing to pass on
        links[4] = TileLink(4, 2, 5, 0xC6)
        info[4] = dict(tags={"highway": "service"}, old=None, names=[])
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}, reach=990.0, border={"b", 5}, passed=passed),
                         {0: 1, 1: 1, 4: 1})            # node 5 is 963 m away, the main road 1001 m
        self.assertEqual(passed, {5: 1})
        passed = {}                                 # a road of the ferry's class in the tile comes first
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}, border={"b", 5}, passed=passed), {0: 1, 1: 1, 2: 1})
        self.assertEqual(passed, {})
        # a road OSM closes to the public is no way out
        links, info = tile()
        info[0]["tags"]["access"] = "private"
        self.assertEqual(ox.port_ways(nodes, links, info, {"b": 1}), {})
        # the port's roads in another tile than the ferry: the group tells that tile (border_ports, port_view)
        links, info = tile()
        del links[9], info[9]
        town = NS(tile=NS(nodes=nodes, links=links), link_info=info)
        sea = ({}, {"q": (0, 400000), "r": (7, 7)}, {}, ((), [(0, 400000, 1), (7, 7, 2)]), {})
        views = {"SEA": sea, "TOWN": ({}, {"b": (0, 400000)}, {}, ((), []), {}),
                 "SEA2": ({}, {"s": (7, 7)}, {}, ((), [(7, 7, 2)]), {})}
        self.assertEqual(ox.border_ports(views), {"TOWN": {"b": 1}})
        town.old_of_border, town.new_border = {"b": 100}, {}
        pieces, raised, xy, passed, passed_new = ox.port_view(town, {"b": 1})
        self.assertEqual((passed, passed_new), ([], []))
        # the town's tile has no road of the ferry's class and the port's roads leave it at a new border node
        # (5): the tile beyond takes the way up there, and this tile's own main road is reached with class 3
        links[4], town.new_border = TileLink(4, 2, 5, 0xC6), {5: "key"}
        info[4] = dict(tags={"highway": "service"}, old=None, names=[])
        links[3] = TileLink(3, 3, 4, 0x24)
        self.assertEqual(ox.port_view(town, {"b": 1})[1::2], ({0: 1, 1: 1, 4: 1, 2: 3}, []))
        self.assertEqual(ox.port_view(town, {"b": 1})[4], [(5, 1)])
        links[3] = TileLink(3, 3, 4, 0x21)
        self.assertEqual(ox.port_view(town, {"b": 1})[3:], ([], []))        # a road of class 1 in the tile: no need
        views["TOWN"] = views["TOWN"][:3] + (((), (), ((5, 1),)),) + views["TOWN"][4:]
        self.assertEqual(ox.border_ports(views, [[("TOWN", 5), ("SEA2", "n")]]), {"TOWN": {"b": 1}, "SEA2": {"n": 1}})
        self.assertEqual(raised, {0: 1, 1: 1, 2: 1})
        self.assertEqual(pieces[1], (1, 2, 300.0, 1, 0, None, False))
        self.assertEqual(set(xy), {"b", 1, 2, 3})
        self.assertEqual(ox.port_view(town, {"b": 4})[0], {})      # class 4: no piece of the group's networks

    def test_replace_unit(self):
        from struct import pack, unpack_from
        from ntg1 import osm_xac as ox
        def container(units, b):
            stride = 16 if b else 12
            head_len = 24 + stride * len(units)
            body, entries = b"", []
            for tile, data in units:
                smart = b"SMART XAC HEADER" + pack(">IHH", 4, 1, tile)
                at = head_len + len(body) + len(smart)
                entries.append(pack(">HHII", tile, 0, at, len(data)) + (pack(">I", 8) if b else b""))
                body += smart + data + (b"ZFZFZFZF" if b else b"")
            return b"VERYSMART XAC HD" + pack(">IHH", head_len - 20, 1, len(units)) + b"".join(entries) + body
        for b in (True, False):
            raw = container([(5, b"A" * 8), (7, b"B" * 12), (9, b"C" * 4)], b)
            new = ox.replace_unit(raw, 7, b, b"N" * 20)
            self.assertEqual(new, container([(5, b"A" * 8), (7, b"N" * 20), (9, b"C" * 4)], b))
            self.assertEqual(ox.unit_entry(new, 9, b)[1], ox.unit_entry(raw, 9, b)[1] + 8)
            self.assertIsNone(ox.unit_entry(raw, 6, b))


class TooLargeTests(unittest.TestCase):
    """The size check before a group's layout (``osm_xac.too_large``)."""

    def test_spare_blocks_go_in_layout_order(self):
        from ntg1 import osm_xac
        from ntg1.xac_tile import BLOCK_BYTES as B
        sizes = {"A": (2, [3 * B]), "B": (2, [2 * B, B]), "C": (2, [B]), "D": (1, [40 * B])}
        # A takes the one spare block, so B (three blocks) finds none; D needs more than 34
        self.assertEqual([t for t, _ in osm_xac.too_large(["A", "B", "C", "D"], sizes, 1)], ["B", "D"])
        self.assertEqual([t for t, _ in osm_xac.too_large(["B", "A", "C"], sizes, 1)], ["A"])
        self.assertEqual(osm_xac.too_large(["A", "B", "C"], sizes, 2), [])
        self.assertEqual(osm_xac.too_large(["A"], sizes, 0), [("A", (3 * B, 2))])

    def test_a_half_uses_only_the_blocks_it_needs(self):
        from ntg1 import osm_xac
        from ntg1.xac_tile import BLOCK_BYTES as B
        sizes = {"H": (10, [B]), "T": (1, [3 * B])}
        self.assertEqual(osm_xac.too_large(["H", "T"], sizes, 2, {"H"}), [])
        self.assertEqual([t for t, _ in osm_xac.too_large(["H", "T"], sizes, 1, {"H"})], ["T"])


class MayBeTooLargeTests(unittest.TestCase):
    """The size check before levels 3 and 4 are searched (``osm_xac.may_be_too_large``)."""

    def test_a_block_more_for_each_level_the_network_is_cut_at(self):
        from ntg1 import osm_xac
        from ntg1.xac_tile import BLOCK_BYTES as B, MAX_TILE_BLOCKS as M
        early = {"fits": (20, (M - 4) * B, B, B, 2),            # M - 4 + 2 for the cuts + 1 + 1
                 "cut twice": (20, (M - 3) * B, B, B, 2),       # one block too many, if both cuts fall badly
                 "cut once": (20, (M - 3) * B, B, B, 1),
                 "no level above": (20, (M - 2) * B, B, B, 0),
                 "no network": (20, 0, B, (M - 1) * B, 2),      # nothing to cut: no block for the cuts
                 "a byte over": (20, (M - 4) * B + 1, B, B, 2)}
        over = osm_xac.may_be_too_large(list(early), early)
        self.assertEqual([t for t, _ in over], ["cut twice", "a byte over"])
        self.assertEqual(dict(over)["cut twice"], ((M - 1) * B, M + 1))

    def test_a_tile_it_passes_fits_however_the_levels_fall(self):
        import random
        from ntg1 import osm_xac
        from ntg1.xac_tile import BLOCK_BYTES as B, MAX_TILE_BLOCKS as M
        rnd = random.Random(7)
        for _ in range(3000):
            levels = rnd.choice((0, 1, 2))
            network, middle, rest = (rnd.choice((0, rnd.randrange(1, 16 * B))) for _ in range(3))
            early = {"T": (rnd.randrange(1, M + 1), network, middle, rest, levels)}
            if osm_xac.may_be_too_large(["T"], early) or not network + middle + rest:
                continue
            # the network's bytes cut into its bands at any two places (one band for each level it has)
            cuts = sorted(rnd.randrange(network + 1) for _ in range(levels))
            bands = [b - a for a, b in zip([0] + cuts, cuts + [network])]
            bands = [0] * (3 - len(bands)) + bands
            slot = rnd.randrange(3)
            sizes = {"T": (early["T"][0], bands + [middle if i == slot else 0 for i in range(3)] + [rest])}
            self.assertEqual(osm_xac.too_large(["T"], sizes, 10 * M), [], sizes)
            self.assertEqual(osm_xac.too_large(["T"], sizes, 10 * M, {"T"}), [], sizes)

    def test_the_tiles_it_stops_are_those_that_could_fail(self):
        # a tile it stops has a way of falling into bands that the check after the searches refuses
        from ntg1 import osm_xac
        from ntg1.xac_tile import BLOCK_BYTES as B, MAX_TILE_BLOCKS as M
        early = {"T": (20, (M - 3) * B, B, B, 2)}
        self.assertTrue(osm_xac.may_be_too_large(["T"], early))
        sizes = {"T": (20, [1, 1, (M - 3) * B - 2, B, 0, 0, B])}
        self.assertEqual([t for t, _ in osm_xac.too_large(["T"], sizes, 10 * M)], ["T"])

    def test_the_bytes_after_the_searches_are_held_against_those_counted_before(self):
        from ntg1 import osm_xac
        early = {"same": (20, 300000, 20000, 400000, 2), "fewer": (20, 300000, 20000, 400000, 2),
                 "more": (20, 300000, 20000, 400000, 2), "another band": (20, 300000, 20000, 400000, 1),
                 "no network": (3, 0, 0, 50000, 0)}
        sizes = {"same": (20, [100000, 50000, 150000, 20000, 0, 0, 400000]),
                 "fewer": (20, [100000, 50000, 135000, 0, 20000, 0, 400000]),         # 5 % under the count
                 "more": (20, [100000, 50000, 150001, 20000, 0, 0, 400000]),          # a byte over it
                 "another band": (20, [0, 50000, 240000, 20000, 0, 0, 400001]),       # the rest is not to change
                 "no network": (3, [0, 0, 0, 0, 0, 0, 50000])}
        off, under = osm_xac.beyond_the_early_count(list(early), early, sizes)
        self.assertEqual(off, ["more", "another band"])
        self.assertEqual([round(u, 3) for u in under], [round(-1000.0 / 300000, 3), 50.0])
        self.assertEqual(osm_xac.beyond_the_early_count(["no network"], early, sizes), ([], (0.0, 0.0)))

    def test_before_the_searches_a_link_is_counted_with_the_word_that_costs_it_most(self):
        # a link's word says the highest level the road is on, so the words of the roads that levels 3
        # and 4 take are known after the searches; what a word costs is its override words
        import random
        from types import SimpleNamespace
        from ntg1 import osm_xac, xac_tile
        base, L = 0x00410023, osm_xac.TOP_LEVEL
        at = lambda word, level: word & ~L | (level & 3) << 24
        # the dictionary has the level-2 and the level-4 word of ``base``, and takes any other with two overrides
        dictionary = [at(base, 2), at(base, 4), 0x80008000, at(base + 1, 3)]
        cost = lambda w: len(xac_tile.attribute_entry(w, dictionary)[1])
        link = lambda i, word: xac_tile.TileLink(i, i, i + 1, word, (), ())
        tile = SimpleNamespace(links={1: link(1, base), 2: link(2, base), 3: link(3, base + 1), 4: link(4, base + 1)})
        osm_xac.costliest_words(tile, {1, 3}, [3, 4], dictionary)
        self.assertEqual(tile.links[1].word, at(base, 3))               # level 3 has no entry: two words more
        self.assertEqual(tile.links[2].word, at(base, 1))               # off the network: level 1 whatever comes
        self.assertEqual(tile.links[3].word, at(base + 1, 2))           # its level-3 word is the cheap one
        self.assertEqual(tile.links[4].word, at(base + 1, 1))
        tile = SimpleNamespace(links={1: link(1, base), 3: link(3, base + 1)})
        osm_xac.costliest_words(tile, {1, 3}, [4], dictionary)          # a tile without level 3
        self.assertEqual([tile.links[i].word for i in (1, 3)], [at(base, 2), at(base + 1, 2)])
        tile = SimpleNamespace(links={1: link(1, base)})
        osm_xac.costliest_words(tile, {1}, [], dictionary)              # no level above 2: the level-2 word
        self.assertEqual(tile.links[1].word, at(base, 2))
        # whatever the searches choose, no link costs more than it was counted with
        rnd = random.Random(3)
        words = [rnd.choice((base, base + 1, base + 2)) for _ in range(200)]
        for levels in ([3, 4], [3], [4]):
            tile = SimpleNamespace(links={i: link(i, w) for i, w in enumerate(words)})
            network = {i for i in tile.links if rnd.random() < 0.7}
            osm_xac.costliest_words(tile, network, levels, dictionary)
            counted = {i: cost(l.word) for i, l in tile.links.items()}
            for _ in range(20):
                chosen = SimpleNamespace(links={i: link(i, w) for i, w in enumerate(words)})
                transit = {2: network}
                within = network
                for level in levels:
                    within = {i for i in within if rnd.random() < 0.6}
                    transit[level] = within
                osm_xac.settle_words(chosen, transit)
                self.assertTrue(all(cost(l.word) <= counted[i] for i, l in chosen.links.items()))


class NoBlockNumbersTests(unittest.TestCase):
    """The checks that stop a build the disc has too few block numbers for."""

    def test_the_least_a_group_needs(self):
        from ntg1.osm_xac import SURE_LINKS_PER_BLOCK as L, least_blocks
        links = {"A": 40 * L, "B": 5 * L, "C": 2 * L, "H": 30 * L}
        blocks = {"A": (20, 23), "B": (3, 4), "C": (6, 7), "H": (20, 23)}
        # A is split (its 23 blocks again), B grows by 2, C fits, the half H is not counted
        self.assertEqual(least_blocks(links, blocks, ["A"], {"H"}), 25)
        self.assertEqual(least_blocks(links, blocks, [], {"A", "H"}), 2)

    def test_the_layouts_blocks(self):
        from ntg1 import osm_xac
        from ntg1.xac_tile import BLOCK_BYTES as B
        sizes = {"A": (2, [3 * B]), "B": (2, [2 * B, B]), "C": (2, [B]), "H": (10, [B]), "I": (10, [4 * B])}
        tiles = list(sizes)
        n = osm_xac.blocks_wanted(tiles, sizes, {"H", "I"})
        self.assertEqual(n, 2)
        # the count is what too_large needs to pass, no more and no less
        self.assertEqual(osm_xac.too_large(tiles, sizes, n, {"H", "I"}), [])
        self.assertTrue(osm_xac.too_large(tiles, sizes, n - 1, {"H", "I"}))

    def test_not_a_tile_to_split(self):
        from ntg1 import osm_xac
        e = osm_xac.NoBlockNumbers(900, 805)
        self.assertNotIsInstance(e, osm_xac.TileTooLarge)     # build_routing would split and go on
        self.assertIn("at least 900 more, the disc has 805", str(e))


class BorderRemapTests(unittest.TestCase):
    def test_every_old_node_at_a_place_gets_a_new_address(self):
        from types import SimpleNamespace as N
        from ntg1.osm_xac import _by_place
        old = N(points=[N(x=5, y=5, sectionOffset=0, recordOffset=0x51c0), N(x=5, y=5, sectionOffset=0, recordOffset=0x51f4),
                        N(x=7, y=7, sectionOffset=0, recordOffset=0x10), N(x=7, y=7, sectionOffset=0, recordOffset=0x20),
                        N(x=9, y=9, sectionOffset=0, recordOffset=0x30)], records=[])
        nodes = [N(x=5, y=5, tail=[1]), N(x=7, y=7, tail=[1]), N(x=7, y=7, tail=[1]), N(x=9, y=9, tail=[])]
        addresses = {("N", 0): (1, 0x257c), ("N", 1): (2, 0x40), ("N", 2): (2, 0x30), ("N", 3): (3, 0)}
        got = {p.recordOffset: v for p, v in _by_place(old, addresses, nodes)}
        # two old nodes, one new: both to it; two and two: in order; no tail: not a border node
        self.assertEqual(got, {0x51c0: (1, 0x257c), 0x51f4: (1, 0x257c), 0x10: (2, 0x30), 0x20: (2, 0x40)})

    def test_the_disc_s_border_nodes_of_a_level_stay(self):
        """One with a road keeps its tail, one without a road stays as a node by itself; with a turn that is forbidden besides."""
        import struct
        from types import SimpleNamespace
        from unittest import mock
        from ntg1 import osm_xac, xac_tile
        tile = xac_tile.TileInput({i: (1230000 + 900 * i, 6190000) for i in range(4)}, {
            i: xac_tile.TileLink(i, i, i + 1, 0x000010A2, (), ()) for i in range(3)}, {}, forbidden={(1, 0, 1)})
        graph = xac_tile.routing_graph(tile)
        graph.border = {0, 3}
        tables = SimpleNamespace(primaryValues=[50] * 512, auxiliaryValues=[77] * 8)
        points = [SimpleNamespace(x=1230000, y=6190000), SimpleNamespace(x=1239999, y=6190000)]
        tails = {0: [1, 2, 3, 4, 5, 6, 7, 8, 9], 1: [1, 12, 13, 4, 5, 6, 7, 8, 9]}
        old = SimpleNamespace(points=points, records=[SimpleNamespace(pointIndex=0), SimpleNamespace(pointIndex=1)]), \
            struct.pack(">2H6i4H", 3, 30000, *[0] * 8, 1, 1) + bytes(20)
        with mock.patch.object(osm_xac, "_old_tail", lambda r: tails[r.pointIndex]):
            _, _, nodes, _ = osm_xac.level2_tile(tile, [[(i, 0)] for i in range(3)], graph, tables, old, [0x80008000] + [0x18] * 2047)
        self.assertEqual({n: v.tail for n, v in nodes.items() if v.tail}, {0: tails[0], ("border2", 1239999, 6190000): tails[1]})

    @staticmethod
    def _chain(n):
        """A level of ``n`` links in a row, from one old block: (tile, runs, graph, tables, old, dictionary)."""
        import struct
        from types import SimpleNamespace
        from ntg1 import xac_tile
        tile = xac_tile.TileInput({i: (1230000 + 37 * i, 6190000 + 11 * (i % 7)) for i in range(n + 1)}, {
            i: xac_tile.TileLink(i, i, i + 1, 0x000010A2, (), ()) for i in range(n)}, {})
        graph = xac_tile.routing_graph(tile)
        tables = SimpleNamespace(primaryValues=[50] * 512, auxiliaryValues=[77] * 8)
        old = SimpleNamespace(points=[], records=[]), struct.pack(">2H6i4H", 3, 30000, *[0] * 8, 1, 1) + bytes(20)
        return tile, [[(i, 0)] for i in range(n)], graph, tables, old, [0x80008000] + [0x18] * 2047

    def test_a_unit_over_the_estimate_is_tried_in_its_one_block(self):
        """A level of one block that cannot take more (a tile's unit at levels 3 and 4) is laid out in
        its block when the estimate is over: Luxembourg's LU00 stopped the build at "about 32,562 bytes"
        of level 3 (Dec 29). The block is what it is when the estimate is under, and within 32 KB."""
        from unittest import mock
        from ntg1 import osm_xac
        args = self._chain(400)
        under = osm_xac.level2_tile(*args)
        with mock.patch.object(osm_xac, "UNIT_BYTES", 1000), mock.patch.object(osm_xac.xac_tile, "BLOCK_BYTES", 1000):
            over = osm_xac.level2_tile(*args)       # the estimate wants several blocks
        self.assertEqual(len(over[0]), 1)
        self.assertEqual(over[0], under[0])
        self.assertLessEqual(len(over[0][0]) + 20, 32768)
        # with spare numbers it takes another block, as before
        with mock.patch.object(osm_xac, "UNIT_BYTES", 1000), mock.patch.object(osm_xac.xac_tile, "BLOCK_BYTES", 1000):
            layout = {}
            two = osm_xac.level2_tile(*args, spare=[901, 902, 903, 904, 905, 906, 907, 908, 909, 910, 911, 912, 913, 914, 915],
                                      layout=layout)
        self.assertGreater(len(two[0]), 1)
        self.assertEqual(layout["added"][:1], [901])

    def test_a_unit_over_32_kb_is_too_much_data_for_the_tile(self):
        """Over the format's 32 KB the tile has too much data for its blocks (``TooMuchData``): the build
        splits it, as a tile too large at level 1 (``TileTooLarge``), and goes on."""
        from ntg1 import osm_xac, xac_tile
        with self.assertRaises(xac_tile.TooMuchData) as e:
            osm_xac.level2_tile(*self._chain(4000))
        self.assertIn("Too much data for the level's 1 blocks", str(e.exception))
        self.assertIn("tried in one", str(e.exception))

    def test_two_border_nodes_at_one_place_keep_their_own_neighbours(self):
        """The A4 at Wroclaw and the road of the bridge over it cross on the edge of a tile: a border
        node of each is at the place, at level 2 as well. The tail tells them apart, not the place."""
        from types import SimpleNamespace as N
        from unittest import mock
        from ntg1 import osm_xac as ox
        motorway, bridge = [0, 43799, 33230, 43827, 57728, 43828, 33082, 43829, 218], [0, 43805, 60306, 43827, 57770, 0, 32768, 0, 0]
        border = {"mw": list(motorway), "br": list(bridge)}
        self.assertEqual(ox.tails_of(["br", "mw"], [motorway, bridge], border), {"mw": motorway, "br": bridge})
        # the bridge's road is not in the disc's level: it does not take the motorway's tail
        self.assertEqual(ox.tails_of(["br", "mw"], [motorway], border), {"mw": motorway})
        self.assertEqual(ox.tails_of(["br"], [motorway, bridge], border), {"br": bridge})
        # one of each is one road, and one tail that no node has at level 1 goes where it did
        self.assertEqual(ox.tails_of(["a"], [motorway], {}), {"a": motorway})
        self.assertEqual(ox.tails_of(["a", "b"], [motorway], {}), {"a": motorway, "b": motorway})
        # the new addresses the other way round than the old ones
        old = N(points=[N(x=5, y=5, sectionOffset=0, recordOffset=0x10), N(x=5, y=5, sectionOffset=0, recordOffset=0x20)],
                records=[N(pointIndex=0), N(pointIndex=1)])
        nodes = {"mw": N(x=5, y=5, tail=motorway), "br": N(x=5, y=5, tail=bridge)}
        addresses = {("N", "br"): (0, 0x30), ("N", "mw"): (0, 0x40)}
        with mock.patch.object(ox, "_old_tail", lambda r: [motorway, bridge][r.pointIndex]):
            got = {p.recordOffset: v for p, v in ox._by_place(old, addresses, nodes)}
        self.assertEqual(got, {0x10: (0, 0x40), 0x20: (0, 0x30)})


class PairEndsTests(unittest.TestCase):
    def test_ends_cut_apart_on_one_road_pair_and_meet(self):
        from types import SimpleNamespace as N
        from ntg1.osm_xac import _pair_ends
        y = 5_520_000                                   # about 49.7 degrees north: 1 unit about 1 m
        a = N(free_cuts={"a1": (10, 1, 2), "a2": (20, 5, 6), "a3": (30, 7, 8), "a4": (40, 9, 10)},
              nodes={"a1": (100, y), "a2": (500, y), "a3": (900, y), "a4": (1300, y)})
        b = N(free_cuts={"b1": (10, 1, 2), "b2": (21, 6, 99), "b3": (31, 77, 88), "b4": (40, 11, 12)},
              nodes={"b1": (100, y), "b2": (540, y), "b3": (900, y), "b4": (1600, y)})
        exact, loose = _pair_ends({"A": a, "B": b}, ["A", "B"])
        # the same piece at the same place; another way that meets the road at an OSM node,
        # 40 m on; not a road of the same way or node; the same way but too far apart
        self.assertEqual(exact, [[("A", "a1"), ("B", "b1")]])
        self.assertEqual(loose, [[("A", "a2"), ("B", "b2")]])
        self.assertEqual(b.nodes["b2"], (500, y))       # the later tile's end moves to the other's place
        self.assertEqual(b.nodes["b4"], (1600, y))


class AgreeTests(unittest.TestCase):
    def test_one_road_for_a_shared_border_node(self):
        from ntg1.osm_xac import _agree, _on_its_road, NO_ROAD, AGREED_SLACK_M as slack
        G = osm_tile.OsmTileGraph
        place = {k: (100 * k, 5) for k in range(1, 9)}
        # tile A: its nodes on ways 10, 30, 40, 50, 70, 80, 90 towards the way's start; 5 on no road
        a = G(nodes={("border", k): xy for k, xy in place.items()}, border={("border", k): k for k in place},
              border_on={1: (10, -1, "p", "q", None), 2: (30, -1, "p", "q", None), 3: (40, -1, "p", "q", None),
                         4: (50, -1, "p", "q", None), 6: (70, -1, "p", "e", "e"), 7: (80, -1, "p", "q", None),
                         8: (90, -1, "p", "j", None)},
              border_roads={1: [(3.0, 10, -1, "p", "q", None), (8.0, 20, -1, "r", "s", None)], 2: [(1.0, 30, -1, "p", "q", None)],
                            3: [(1.0, 40, -1, "p", "q", None)], 4: [(2.0, 50, -1, "p", "q", None)],
                            6: [(0.5, 70, -1, "p", "e", "e")], 7: [(1.0, 80, -1, "p", "q", None)],
                            8: [(4.0, 90, -1, "p", "j", None)]})
        # tile B has the same places under its own keys: 11 on way 20 (it could take 10
        # too), 12 on no road, 13 on way 40 as A, 14 on way 60 (A's way 50 does not run
        # into B there, and 60 is further away), 15 on no road, 16 on way 71, into which
        # A's way 70 goes on at OSM node e, 17 on A's way 80 but on another piece of it,
        # 18 on way 91, which meets A's way 90 at a junction (node j, not a joint)
        b = G(nodes={("border", k + 10): xy for k, xy in place.items()}, border={("border", k + 10): k + 10 for k in place},
              border_on={11: (20, 1, "s", "r", None), 13: (40, 1, "q", "p", None), 14: (60, 1, "x", "y", None),
                         16: (71, 1, "z", "e", "e"), 17: (80, 1, "v", "w", None), 18: (91, 1, "z", "j", None)},
              border_roads={11: [(8.0, 20, 1, "s", "r", None), (3.0, 10, 1, "q", "p", None)], 13: [(1.0, 40, 1, "q", "p", None)],
                            14: [(6.0, 60, 1, "x", "y", None)], 16: [(0.5, 71, 1, "z", "e", "e")],
                            17: [(20.0, 80, 1, "v", "w", None)], 18: [(9.0, 91, 1, "z", "j", None)]})
        decided, counts = _agree({"A": a, "B": b}, ["A", "B"])
        self.assertEqual({k: v[:2] for k, v in decided["A"].items()},
                         {1: (10, -1), 2: (30, -1), 3: (40, -1), 4: (50, -1), 6: (70, -1), 7: (80, -1), 8: (90, -1)})
        self.assertEqual({k: v[:2] for k, v in decided["B"].items()},
                         {11: (10, 1), 12: (30, 1), 13: (40, 1), 14: (50, 1), 16: (71, 1), 17: (80, 1), 18: (90, 1)})
        # how far the road may lie: as measured, and a little more
        self.assertEqual((decided["B"][11][2], decided["B"][12][2], decided["B"][17][2]), (3.0 + slack, 1.0 + slack, 1.0 + slack))
        self.assertEqual(counts, {"a road both take": 1, "the road of the one tile": 1, "agree": 2,
                                  "the nearer of two roads": 3, "no road": 1})
        # B was given A's road for node 12 before and is still not on it: no road for both
        again, counts = _agree({"A": a, "B": b}, ["A", "B"], {"B": {12: (30, 1, 6.0)}})
        self.assertEqual((again["A"][2], again["B"][12], counts["no road for both"]), (NO_ROAD, NO_ROAD, 1))
        self.assertFalse(_on_its_road(a, 2, NO_ROAD))
        self.assertTrue(_on_its_road(b, 12, NO_ROAD))
        self.assertEqual(_agree({"A": a, "B": b}, ["A", "B"], {"A": {2: NO_ROAD}})[0]["B"][12], NO_ROAD)     # and it stays so
        # B was given A's road for node 18 and cannot take it: now A is given B's
        again, _ = _agree({"A": a, "B": b}, ["A", "B"], {"B": {18: decided["B"][18]}})
        self.assertEqual((again["A"][8][:2], again["B"][18][:2]), ((91, -1), (91, 1)))
        self.assertEqual((again["A"][8][3:], again["B"][18][3:]), (("j", "z"), ("z", "j")))
        # a road both could take but neither did is not the answer: the nearer of their own
        a.border_roads[4].append((12.0, 55, -1, "x", "y", None))
        b.border_roads[14].append((12.0, 55, 1, "y", "x", None))
        decided, counts = _agree({"A": a, "B": b}, ["A", "B"])
        self.assertEqual((decided["A"][4][:2], decided["B"][14][:2]), ((50, -1), (50, 1)))
        self.assertTrue(_on_its_road(b, 13, decided["B"][13]))
        self.assertFalse(_on_its_road(b, 17, decided["B"][17]))      # the way, but 20 m off
        # the piece of the road is A's, seen from the other side of the border node
        self.assertEqual((decided["A"][7][3:], decided["B"][17][3:]), (("p", "q"), ("q", "p")))


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def section(self, member, name):
        m = next(x for x in self.disc.members if x.name == member)
        s = next(s for s in self.disc.inspect(m).sections if s.name == name)
        return s, self.disc.read(m.offset + s.offset, s.size)

    def test_every_house_number_record_is_kept(self):
        """Each record keeps its groups and links; NL0T's street 3447 too, whose numbers over
        32,767 take three bytes (as in ten records of PO1D)."""
        from struct import unpack_from
        from ntg1 import xac_refs
        from ntg1.house_numeric_reader import read_sides
        from ntg1.housenumbers import HouseNumberDecoder
        s, hn = self.section("ED722_NL0T_1.xac", "HAUSNUMMERN")
        unreadable = []
        new = xac_refs.rebuild_house_numbers(hn, lambda n, g, c: c, unreadable)
        self.assertEqual(unreadable, [])

        def records(section):
            count, t_off, _, _, p_off, _ = unpack_from(">6I", section, 24)
            bounds = [int.from_bytes(section[t_off + 3 * i:t_off + 3 * i + 3], "big") for i in range(count)]
            return [section[p_off + bounds[i]:p_off + bounds[i + 1]] for i in range(count - 1)]

        def groups(recs):                   # [(group head, [(block, word)...])...] per record
            out, prev = [], None
            for i, rec in enumerate(recs):
                if rec[:1] == b"\0":
                    out.append(rec)
                    continue
                gs, p = [], 0
                while p < len(rec):
                    q = read_sides(rec, p)[-1]
                    head, chain = rec[p:q], []
                    while True:
                        h, item = rec[q], rec[q:q + xac_refs._CHAIN_LENGTH[rec[q] & 0x60]]
                        if len(item) == 3:
                            prev = (item[2], ((item[0] & 0x3F) << 8) | item[1])
                        elif len(item) == 2:
                            prev = (prev[0], prev[1] + ((((item[0] & 0x1F) << 8) | item[1]) - 0x1000))
                        else:
                            prev = (prev[0], prev[1] + (item[0] & 0x1F) - 0x10)
                        chain.append(prev)
                        q += len(item)
                        if not h & 0x80:
                            break
                    gs.append((head, chain))
                    p = q
                out.append(gs)
            return out
        old_recs, new_recs = records(hn), records(new)
        self.assertEqual(len(new_recs), len(old_recs))
        self.assertEqual(groups(new_recs), groups(old_recs))
        street = HouseNumberDecoder.decode(new, s)["streets"][3447]
        self.assertEqual([(g.left.first, g.left.last, g.right.first, g.right.last) for g in street],
                         [(97003, 97003, None, None), (None, None, 15, 16), (None, None, 93202, 92503),
                          (91001, 93203, 92361, 92363)])

    def test_level_2_without_blocks_as_the_disc_writes_it(self):
        """A tile's level-2 member emptied (the half of a split tile without level 2) is a
        native empty one (DE4W, FI1X…: 308 bytes, header and ZF-NAMEN) up to the bytes that
        name the tile; its xah row is a native empty row (box, count 0, tail)."""
        from struct import unpack_from
        from ntg1 import osm_xac
        from ntg1.subset import EMPTY_BOX, tile_table
        table = tile_table(self.disc, strict=False)
        members = {m.name: m for m in self.disc.members}
        empty = [t for (t, lv), (c, _) in table.rows.items() if lv == 2 and c == 0
                 and "ED722_%s_2.xac" % table.codes[t] in members]
        self.assertGreaterEqual(len(empty), 19)
        names = osm_xac.empty_level2_names(self.disc, table)
        native = members["ED722_DE4W_2.xac"]
        native = self.disc.read(native.offset, native.size)
        identity = set(range(24, 28)) | set(range(34, 38)) | set(range(53, 58)) | set(range(76, 80)) \
            | {81, 181} | set(range(108, 112))
        # a tile that is without level 2 on the disc and stays so (DE4W in Germany's build):
        # from its own header the member is the disc's, byte for byte
        for t in empty:
            m = members["ED722_%s_2.xac" % table.codes[t]]
            own = osm_xac._sections_of(self.disc, m)
            self.assertEqual([n for n, _ in own], ["XAC HEADER", "ZF-NAMEN"])
            self.assertEqual(osm_xac.empty_level2(own[0][1], names)[0], self.disc.read(m.offset, m.size), table.codes[t])
        for code in ("LU00", "CZ0A", "DE4V"):
            m = members.get("ED722_%s_2.xac" % code)
            if m is None:
                continue
            old = osm_xac._sections_of(self.disc, m)
            new, layout = osm_xac.empty_level2(old[0][1], names)
            self.assertEqual(len(new), len(native))
            self.assertEqual([n for n, _, _ in layout], ["XAC HEADER", "ZF-NAMEN"])
            self.assertEqual(new[196:], native[196:])
            differ = {i for i in range(196) if new[i] != native[i]}
            self.assertLessEqual(differ, identity, code)
            self.assertEqual(new[108:112], old[0][1][108:112])
        # a native empty row: box, count 0, the tail every empty row has
        xah = members["ED722.xah"]
        raw = self.disc.read(xah.offset, xah.size)
        at = {s.name: s.offset for s in self.disc.inspect(xah).sections}["XAC-STRUKTUR L2"]
        t = table.codes.index("DE4W")
        r = at + 24 + 44 * t
        self.assertEqual(raw[r:r + 16], EMPTY_BOX)
        self.assertEqual(unpack_from(">H", raw, r + 16)[0], 0)
        self.assertEqual(raw[r + 20:r + 44], table.empty_row_tail)

    def test_tiles_without_level_2_get_no_road_there(self):
        """GR35 (Mount Athos, Greece's build of Dec 22) has level 1 and no level 2 on the
        disc: its new roads are not chosen for one. Tiles with both, with neither and
        new ones are not among them."""
        from ntg1 import osm_xac
        tiles = ["ED722_" + c for c in ("GR13", "GR35", "DE4W", "HR0O", "HR07", "LU00", "ZZ00")]
        self.assertEqual(osm_xac.without_level2(self.disc, tiles), ["ED722_GR35", "ED722_DE4W", "ED722_HR0O"])

    def test_a_tile_with_roads_and_no_street_names(self):
        """CS0U has roads but no ZE-NAMEN, ZE-NAMEN-MMI or HAUSNUMMERN (the only such tile in
        AB/BA/CS/MK); build keeps it without names, and the read-back counts none."""
        from ntg1 import osm_xac
        m = next(x for x in self.disc.members if x.name == "ED722_CS0U_1.xac")
        names = [s.name for s in self.disc.inspect(m).sections]
        self.assertIn("VEKTORBLOCK", names)
        self.assertNotIn("ZE-NAMEN", names)
        self.assertEqual(osm_xac.check_names(self.disc, "ED722_CS0U"), {"names": 0, "with_links": 0, "stale": 0})

    def test_rebuilders_keep_content(self):
        from ntg1 import xac_refs
        from ntg1.housenumbers import HouseNumberDecoder
        from ntg1.pois import PoiDecoder
        s, hn = self.section("ED722_MO00_1.xac", "HAUSNUMMERN")
        new = xac_refs.rebuild_house_numbers(hn, lambda n, g, c: c)

        def chains(section, sec):
            return {k: [(g.flags, g.chain) for g in v] for k, v in HouseNumberDecoder.decode(section, sec)["streets"].items()}
        self.assertEqual(chains(new, s), chains(hn, s))
        _, po = self.section("ED722_MO00_1.xac", "LOCAL POIS")
        new = xac_refs.rebuild_pois(po[20:], lambda i, k, b, o: (b, o))
        key = lambda p: (p["x"], p["y"], p["linkBlock"], p["linkOffset"])
        self.assertEqual([key(p) for p in PoiDecoder.decode(new)], [key(p) for p in PoiDecoder.decode(po[20:])])
        from ntg1.names import NameDecoder
        s, ze = self.section("ED722_MO00_1.xac", "ZE-NAMEN")
        m = next(x for x in self.disc.members if x.name == "ED722_MO00_1.xac")
        vo = [x.offset for x in self.disc.inspect(m).sections if x.name == "VEKTORBLOCK"]
        by = {}
        for link in NameDecoder.associations(ze[20:], s.offset, vo)["links"]:
            b = link["blockOrdinal"]
            by.setdefault(b, {}).setdefault(link["nameID"], []).append(link["linkOffset"] - vo[b])
        self.assertEqual(xac_refs.rebuild_names(ze[20:], by), ze[20:])

    def test_the_original_has_no_dead_slots(self):
        """Every set border slot of the original names a node with links at its level
        (docs/LONG-ROUTES.md): the pass that empties dead slots finds nothing to do."""
        from ntg1 import osm_xac as ox
        from ntg1.subset import check, tile_table
        out = {}
        res = ox.clear_dead_slots(self.disc, out, ["ED722_LU00", "ED722_LU01", "ED722_LU02"])
        self.assertEqual((res["dead nodes"], res["cleared"], out), ({}, {}, {}))
        self.assertGreater(res["tiles"], 3)                 # and the tiles in Belgium, France, Germany
        table = tile_table(self.disc)
        counts = check(self.disc, [table.codes.index(c) for c in ("LU00", "LU01", "LU02")], table)
        self.assertGreater(counts["slots"], 1000)
        self.assertEqual(counts["dead slots"], 0)

    @unittest.skipUnless(SLOW and os.path.exists(OSM_LU), "set NTG1_SLOW_TESTS=1 (needs the Luxembourg extract)")
    def test_luxembourg_tile_with_levels_3_and_4(self):
        """LU01 has level-3 and level-4 units and neighbours in another region."""
        from ntg1.osm_pbf import read_osm
        from ntg1 import osm_xac as ox, xac_relayout as xr
        from ntg1.osm_tile import VEHICLE
        from ntg1.subset import check, tile_table
        osm = read_osm(OSM_LU, ways=lambda t: "highway" in t or "addr:housenumber" in t,
                       relations=lambda t: t.get("type") == "restriction",
                       node_tags=lambda t: "addr:housenumber" in t)
        from ntg1 import subset as ss
        before = tile_table(self.disc)
        report = {}
        new = ox.build(self.disc, "ED722_LU01", osm, ox.tile_sides(self.disc, "ED722_LU01"),
                       include=VEHICLE - {"service", "track", "pedestrian"}, simplify_m=5.0, report=report,
                       spare=ss.spare_blocks(before))
        self.assertEqual((report["border_level3"], report["border_level4"]), (14, 14))
        self.assertEqual(report["border_joined"]["road"], 39)           # every border node on a road
        for name in ("ED722_3_3.b", "ED722_3_3.v", "ED722_3_4.b", "ED722_3_4.v", "ED722_4.b", "ED722_1_3.b"):
            self.assertIn(name, new)                        # its region's containers; Belgium's
        # the tile takes a block or two more than the original's four: renumber what was built
        s = ss.Subset(set(before.region.values()), before, extra=report["extra_blocks"])
        rewrite, _ = s.member_plan(self.disc)
        empty = ss.empty_unit_names(new["ED722_4.b"])
        v = xr.overlay(self.disc, {n: s.rewrite(n, d, empty) if n in rewrite else d for n, d in new.items()})
        levels = ox.check_levels(v, "ED722_LU01")
        self.assertEqual([levels[k]["paths"] for k in (2, 3, 4)], [report["level_links"][k] for k in (2, 3, 4)])
        self.assertEqual([levels[k]["words not as the path's"] for k in (2, 3, 4)], [0, 0, 0])
        self.assertEqual(levels["links with another highest level"], 0)
        self.assertEqual(ox.check_borders(v, "ED722_LU01")["isolated"], 0)
        self.assertEqual(ox.check_names(v, "ED722_LU01")["stale"], 0)      # trailers name the links' blocks
        table = tile_table(v)
        number = report["tile_number"]
        self.assertEqual(table.rows[(number, 1)][0], 4 + len(report["blocks_added"]))
        res = check(v, [table.codes.index(n[6:10]) for n in new if n.endswith("_1.xac")], table)
        self.assertGreater(res["slots"], 4000)              # every border slot names its node

    @unittest.skipUnless(os.path.exists(OSM), "Monaco OSM extract not downloaded")
    def test_monaco_with_more_blocks(self):
        """A tile that needs more blocks than the original: the extra blocks get spare
        numbers, and the renumbering gives them their place (every later block moves)."""
        from unittest import mock
        from ntg1.geometry import GeometryDecoder
        from ntg1.osm_pbf import read_osm
        from ntg1 import osm_xac as ox, subset as ss, xac_relayout as xr, xac_tile
        osm = read_osm(OSM, ways=lambda t: "highway" in t or "addr:housenumber" in t,
                       relations=lambda t: t.get("type") == "restriction",
                       node_tags=lambda t: "addr:housenumber" in t)
        table = ss.tile_table(self.disc)
        report = {}
        with mock.patch.object(xac_tile, "BLOCK_BYTES", 12000):           # small blocks: Monaco needs six
            new = ox.build(self.disc, "ED722_MO00", osm, ox.tile_sides(self.disc, "ED722_MO00"), report=report,
                           spare=ss.spare_blocks(table))
        number = report["tile_number"]
        added = len(report["blocks_added"])
        self.assertGreaterEqual(added, 2)
        self.assertEqual(report["blocks_added"], list(range(64729, 64729 + added)))
        self.assertEqual(len(report["blocks"]), 3 + added)
        self.assertEqual(report["extra_blocks"], {(number, 1): report["blocks_added"]})
        s = ss.Subset(set(table.region.values()), table, extra={(number, 1): report["blocks_added"]})
        rewrite, _ = s.member_plan(self.disc)
        final = {name: s.rewrite(name, data) if name in rewrite else data for name, data in new.items()}
        v = xr.overlay(self.disc, final)
        after = ss.tile_table(v)
        first = table.rows[(number, 1)][1]
        self.assertEqual([after.rows[(number, lv)] for lv in (1, 2)], [(3 + added, first), (1, first + 3 + added)])
        self.assertEqual(after.rows[(number + 1, 1)], (table.rows[(number + 1, 1)][0], table.rows[(number + 1, 1)][1] + added))
        self.assertEqual(after.total, table.total + added)
        self.assertEqual(after.rows[(number - 1, 1)], table.rows[(number - 1, 1)])     # earlier tiles stay
        # block numbers match the rows and every border slot names its node (the tile and
        # its neighbour; the rest of the disc is not rewritten in this test)
        tiles = [after.codes.index(n[6:10]) for n in final if n.endswith("_1.xac")]
        res = ss.check(v, tiles, after)
        self.assertGreater(res["slots"], 1000)
        members = {m.name: m for m in v.members}
        g = GeometryDecoder.decode(v, members["ED722_MO00_1.xac"])
        self.assertEqual((g.notes, len(g.edges)), ([], report["links"]))
        self.assertEqual(self.without_road(g), self.without_road(self.original()))
        levels = ox.check_levels(v, "ED722_MO00")
        self.assertEqual(levels[2]["paths"], report["level2_links"])
        names = ox.check_names(v, "ED722_MO00")
        self.assertEqual(names["stale"], 0)                 # trailers name the links' blocks
        self.assertGreater(names["with_links"], 200)
        r = xr.resolved(v, "ED722_MO00", ["ED722_0.poi"])
        for key in ("border ED722_FR9E_1.xac", "border ED722_FR9E_2.xac"):
            self.assertTrue(all(nxy == xy for xy, _, nxy in r[key]), key)
        self.assertTrue(all(x[1] is not None for x in r["global ED722_0.poi"]))
        self.assertTrue(all(l is not None for _, _, links in r["house"] for l in links))

    def original(self):
        from ntg1.geometry import GeometryDecoder
        return GeometryDecoder.decode(self.disc, next(m for m in self.disc.members if m.name == "ED722_MO00_1.xac"))

    @staticmethod
    def without_road(decoded):
        """The number of POIs, and of those on no road: three of Monaco's on the disc, which
        stay so (``xac_refs``, Dec 22)."""
        return len(decoded.pois), sum(1 for p in decoded.pois if not p.get("linkRecordOffset"))

    @staticmethod
    def shown_far_from_their_houses(v, tile, g, recs, osm):
        """(street, number) that the first group with the number shows far from where every
        house that OSM has with it stands at the street, of the houses near enough to it."""
        from collections import defaultdict
        from ntg1 import osm_house_numbers as ohn, street_names as sn
        from ntg1.housenumbers import HouseNumberDecoder
        from ntg1.lit_update import _nearest_on
        from ntg1.model import distance_m
        sections = v.inspect(tile).sections
        section = next(s for s in sections if s.name == "HAUSNUMMERN")
        starts = [s.offset for s in sections if s.name == "VEKTORBLOCK"]
        ends, roads, houses = {}, defaultdict(list), defaultdict(list)
        for e in g.edges:
            ends[e.recordOffset] = tuple((g.points[i].x, g.points[i].y) for i in (e.from_, e.to))
            for nid in e.nameIDs:
                roads[nid].append(ends[e.recordOffset])
        for point, street, n in ohn.address_points(osm):
            houses[sn.match_key(street), n].append(point)
        far = []
        streets = HouseNumberDecoder.decode(v.read(tile.offset + section.offset, section.size), section)["streets"]
        for nid, groups in streets.items():
            for n, (at, _) in ohn.shown_at(groups, lambda ref: ends.get(starts[ref[0]] + 2 * ref[1])).items():
                some = [_nearest_on(roads[nid], p) for p in houses[sn.match_key(recs[nid].text), n]]
                some = [spot for metres, spot in some if metres <= ohn.MAX_M]
                if some and min(distance_m(at, spot) for spot in some) > 2 * ohn.NEARER_M:
                    far.append((recs[nid].text, n))
        return far

    @unittest.skipUnless(os.path.exists(OSM), "Monaco OSM extract not downloaded")
    def test_monaco_from_osm(self):
        from ntg1.geometry import GeometryDecoder
        from ntg1.osm_pbf import read_osm
        from ntg1 import higher_levels as hl, osm_xac as ox, xac_relayout as xr
        osm = read_osm(OSM, ways=lambda t: "highway" in t or "addr:housenumber" in t,
                       relations=lambda t: t.get("type") == "restriction",
                       node_tags=lambda t: "addr:housenumber" in t)
        report = {}
        new = ox.build(self.disc, "ED722_MO00", osm, ox.tile_sides(self.disc, "ED722_MO00"), report=report)
        self.assertEqual(len(report["blocks"]), 3)
        self.assertEqual(report["border_level1"], 53)
        v = xr.overlay(self.disc, new)
        members = {m.name: m for m in v.members}
        g = GeometryDecoder.decode(v, members["ED722_MO00_1.xac"])
        self.assertEqual((g.notes, len(g.edges)), ([], report["links"]))
        self.assertEqual(self.without_road(g), self.without_road(self.original()))
        m2 = members["ED722_MO00_2.xac"]
        g2 = GeometryDecoder.decode(v, m2)
        self.assertEqual(g2.notes, [])
        from ntg1 import local_records as lr
        wide, short = lr.disc_records(g2)                  # routing records at level 2
        self.assertGreater(len(short), 10)     # chains (wide) need 5 links through plain nodes: rare
        sec = next(s for s in v.inspect(m2).sections if s.name == "LAYER 1 VERWEISE")
        vo = [s.offset for s in v.inspect(members["ED722_MO00_1.xac"]).sections if s.name == "VEKTORBLOCK"]
        index = hl.DetailedIndex(g, vo)
        paths = hl.read_references(v.read(m2.offset + sec.offset, sec.size))
        self.assertEqual(len(paths), report["level2_links"])
        for p in paths:
            index.expand_path(p)
        # block bands: the level-2 network and its side roads first; lists stay in their bands
        levels = ox.check_levels(v, "ED722_MO00")
        self.assertEqual(levels[2]["paths"], report["level2_links"])
        self.assertEqual((levels[2]["words not as the path's"], levels["links with another highest level"]), (0, 0))
        cuts, subs = levels["cutoffs"]
        ends = report["band_ends"]
        self.assertEqual((subs[0], cuts[0], cuts[1], subs[1], cuts[2], cuts[3]), tuple(ends[:6]))
        self.assertEqual(ends[:2], [0, 0])                 # Monaco has no level 3 or 4
        self.assertGreater(ends[2], 0)
        self.assertEqual(ends[-1], 3)
        r = xr.resolved(v, "ED722_MO00", ["ED722_0.poi"])
        for key in ("border ED722_FR9E_1.xac", "border ED722_FR9E_2.xac"):
            self.assertTrue(all(nxy == xy for xy, _, nxy in r[key]), key)
        self.assertTrue(all(x[1] is not None for x in r["global ED722_0.poi"]))
        # house numbers: aliases kept, every reference on a road of its own street, OSM
        # numbers added
        from ntg1 import name_order
        m1 = members["ED722_MO00_1.xac"]
        ze = next(s for s in v.inspect(m1).sections if s.name == "ZE-NAMEN")
        recs = name_order.read_names(v.read(m1.offset + ze.offset, ze.size)[20:])
        self.assertEqual(len(recs), 286 + report["new_names"])
        # the tile header mirrors the sections' counters, and the disc-wide maxima cover them
        from struct import unpack_from
        head = v.read(m1.offset, 196)
        hs = next(s for s in v.inspect(m1).sections if s.name == "HAUSNUMMERN")
        self.assertEqual(unpack_from(">I", head, 144)[0], len(recs))
        self.assertEqual(unpack_from(">I", head, 148)[0], unpack_from(">I", v.read(m1.offset + hs.offset, 40), 36)[0])
        xah = members["ED722.xah"]
        top = next(s for s in v.inspect(xah).sections if s.name == "XACDB HEADER")
        self.assertEqual(unpack_from(">I", v.read(xah.offset + top.offset, 160), 132)[0], 13411)   # most names of a tile
        self.assertEqual(name_order.order(recs), list(range(len(recs))))      # search order
        aliases = dict(r["house_aliases"])
        self.assertEqual(len(aliases), 2)
        for k, rec in aliases.items():
            self.assertEqual(recs[k - 1 - rec[1]].text, recs[k].text)
        self.assertEqual(report["neighbour_name_refs"], 1)                     # FR9E's MMI
        from ntg1.housenumbers import HouseNumberDecoder
        hn = HouseNumberDecoder.decode_item(v, m1, v.inspect(m1))
        names = {e.recordOffset: e.nameIDs for e in g.edges}
        refs = [(nid, ref["recordOffset"]) for nid, rows in hn["streets"].items() if nid not in aliases
                for row in rows for ref in row["links"]]
        self.assertGreater(len(refs), 1000)
        self.assertEqual([x for x in refs if x[0] not in names.get(x[1], ())], [])
        self.assertGreater(report["house_numbers_added"], 50)
        self.assertGreater(report["house_numbers_in_front"], 0)
        self.assertEqual(self.shown_far_from_their_houses(v, m1, g, recs, osm), [])
        # turn restrictions: every one stored names the via node and the from and to ways of
        # an OSM relation
        from ntg1 import turn_restrictions as tr
        from ntg1.osm_tile import native
        ways_at = collections.defaultdict(set)
        for wid, (tags, refs) in osm.ways.items():
            for n in refs:
                if n in osm.nodes:
                    ways_at[native(*osm.nodes[n])].add(wid)
        rel_at = collections.defaultdict(list)
        for tags, mem in osm.relations.values():
            via = [m for t, m, role in mem if role == "via" and t == "node"]
            if via and via[0] in osm.nodes:
                rel_at[native(*osm.nodes[via[0]])].append(
                    (tags.get("restriction", ""), {m for t, m, role in mem if role == "from"},
                     {m for t, m, role in mem if role == "to"}))
        xy = lambda i: (g.points[i].x, g.points[i].y)
        edge = {e.recordOffset: e for e in g.edges}
        def ways(e):                    # a link that ends at the tile edge has one OSM node only
            ends = [ways_at[p] for p in (xy(edge[e].from_), xy(edge[e].to)) if p in ways_at]
            return set.intersection(*ends) if ends else set()
        stored = tr.from_decoded(g)
        self.assertEqual(len(stored), report["turn_restrictions"])
        for node, f, t in stored:
            self.assertTrue(any(fr & ways(f) and (bool(to & ways(t)) == kind.startswith("no_"))
                                for kind, fr, to in rel_at[xy(node)]), (node, f, t))


if __name__ == "__main__":
    unittest.main()


class BesideOneWayTests(unittest.TestCase):
    def test_a_two_way_main_road_beside_its_other_carriageway_keeps_the_disc_direction(self):
        from ntg1 import osm_xac
        nodes = {1: (0, 0), 2: (200, 0), 3: (200, 20), 4: (0, 20), 5: (0, 300), 6: (200, 300), 7: (220, 320), 8: (210, 315)}
        road = {"highway": "secondary", "name": "Lidicka"}
        links = [(1, 1, 2, road, 1),                                            # untagged, eastwards
                 (2, 3, 4, dict(road, oneway="yes", highway="residential"), 2),  # 20 m beside, one-way west
                 (3, 5, 6, road, 3),                                            # alone: OSM's two-way stands
                 (4, 6, 7, road, 3), (5, 7, 8, dict(road, oneway="yes"), 4)]    # a short flared piece only
        self.assertEqual(osm_xac.beside_one_way(links, nodes), {1})
        # the same way one-way in the link's own direction too: a junction's island, not a carriageway
        links.append((6, 4, 3, dict(road, oneway="-1"), 5))
        nodes[9], nodes[10] = (0, -15), (200, -15)
        links.append((7, 9, 10, dict(road, oneway="yes"), 6))
        self.assertEqual(osm_xac.beside_one_way(links, nodes), set())
