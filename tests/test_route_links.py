"""Routes of the navigation software, from its link numbers to roads of the disc
(ntg1/route_links.py). The made-up links need no disc."""
from __future__ import annotations

import unittest

from ntg1 import route_links as R

from . import support


def link(number, start, end, names=(), road_class=None, tile="AA00"):
    return R.RouteLink(number, tile, 1, 0, number & 0xFFFE, bool(number & 1), start, end, list(names), road_class)


# A route east along y = 0 for about 3 km, then north; and one that leaves it for a loop to the north.
STRAIGHT = [link(1, (0, 0), (1000, 0), ["MAIN"]), link(3, (1000, 0), (2000, 0), ["MAIN"]),
            link(5, (2000, 0), (2000, 1000), ["NORTH"])]
LOOP = [link(1, (0, 0), (1000, 0), ["MAIN"]), link(7, (1000, 0), (1000, 3000), ["SIDE"]),
        link(9, (1000, 3000), (2000, 3000), [], 4), link(11, (2000, 3000), (2000, 1000), ["BACK"])]


class Numbers(unittest.TestCase):
    def resolver(self, rows, codes):
        r = R.Resolver.__new__(R.Resolver)
        r.table = type("Table", (), {"rows": rows, "codes": codes})()
        r.spans = sorted((first, first + count, tile, level) for (tile, level), (count, first) in rows.items() if count)
        r._firsts = [s[0] for s in r.spans]
        r._tiles = {0: None, 1: None}
        r.disc = None
        return r

    def test_a_number_names_block_offset_and_direction(self):
        # two tiles; blocks numbered tile by tile, level by level, as the disc's tile table does
        rows = {(0, 1): (3, 0), (0, 2): (1, 3), (0, 3): (0, 0), (0, 4): (0, 0),
                (1, 1): (2, 4), (1, 2): (1, 6), (1, 3): (0, 0), (1, 4): (0, 0)}
        r = self.resolver(rows, ["AA00", "AA01"])
        self.assertEqual(r.locate(2 << 16 | 0x0124), (0, 1, 2))
        self.assertEqual(r.locate(3 << 16), (0, 2, 0))
        self.assertEqual(r.locate(5 << 16 | 1), (1, 1, 1))
        self.assertIsNone(r.locate(7 << 16))
        k = r.link(5 << 16 | 0x0125)
        self.assertEqual((k.tile, k.level, k.block, k.offset, k.forward), ("AA01", 1, 1, 0x0124, True))
        self.assertFalse(r.link(5 << 16 | 0x0124).forward)
        self.assertIsNone(k.start)                              # the tile is not on this made-up disc
        self.assertIsNone(r.link(7 << 16).tile)

    def test_the_finished_route_of_a_links_file(self):
        data = {"from": "A", "to": "B", "routes": [{"id": 11, "state": 1, "metres": 5, "links": [1, 2]},
                                                     {"id": 14, "state": 1, "metres": 6, "links": [3, 4, 5]},
                                                     {"id": 15, "state": 3, "metres": 0, "links": []}]}
        route = R.finished(data)
        self.assertEqual((route["id"], route["start"], route["destination"]), (14, "A", "B"))
        with self.assertRaises(ValueError):
            R.finished({"routes": [{"id": 1, "state": 2, "metres": 0, "links": [1]}]})


class Roads(unittest.TestCase):
    def test_summary_and_line(self):
        s = R.summary(STRAIGHT)
        self.assertEqual((s["links"], s["resolved"], s["joined"], s["tiles"]), (3, 3, 2, ["AA00"]))
        self.assertEqual(R.line(STRAIGHT), [[(0, 0), (1000, 0), (2000, 0), (2000, 1000)]])
        broken = [STRAIGHT[0], R.RouteLink(99), STRAIGHT[2]]
        self.assertEqual((R.summary(broken)["resolved"], R.summary(broken)["joined"]), (2, 0))
        self.assertEqual(len(R.line(broken)), 2)

    def test_lengths_are_metres(self):
        # 1000 units north are 0.009 degrees of latitude: one kilometre
        self.assertAlmostEqual(R.distance((0, 5000000), (0, 5001000)), 1000.8, delta=1.0)
        # 72000 units east are one degree of longitude: 71.6 km at 50 degrees north
        y = round(50 / 0.000009)
        self.assertAlmostEqual(R.distance((0, y), (72000, y)), 71474, delta=300)

    def test_stretches_by_name(self):
        roads = R.roads(LOOP)
        self.assertEqual([r["name"] for r in roads], ["MAIN", "SIDE", "(no name, road class 4)", "BACK"])
        self.assertEqual([r["links"] for r in roads], [1, 1, 1, 1])
        self.assertAlmostEqual(roads[1]["at"], roads[0]["metres"])
        merged = R.roads(STRAIGHT + [link(13, (2000, 1000), (2010, 1000), ["STUB"])], shortest=500.0)
        self.assertEqual([r["name"] for r in merged], ["MAIN", "NORTH"])            # the stub counts with NORTH
        self.assertEqual(merged[1]["links"], 2)

    def test_geojson(self):
        g = R.geojson([({"name": "x", "disc": "d.iso"}, STRAIGHT)])
        f = g["features"][0]
        self.assertEqual(f["geometry"]["type"], "LineString")
        self.assertEqual(f["geometry"]["coordinates"][1], [1000 / 72000, 0.0])
        self.assertEqual((f["properties"]["name"], f["properties"]["links"]), ("x", 3))

    def test_where_two_routes_part(self):
        self.assertEqual(R.apart(STRAIGHT, STRAIGHT), [])
        away = R.apart(LOOP, STRAIGHT, within=250.0, shortest=1000.0)
        self.assertEqual(len(away), 1)
        self.assertEqual(away[0]["roads"], ["SIDE", "BACK"])
        self.assertAlmostEqual(away[0]["from"], LOOP[0].metres, delta=1.0)             # it leaves after the first link
        self.assertGreater(away[0]["metres"], 6000)
        back = R.apart(STRAIGHT, LOOP, within=250.0, shortest=1000.0)                   # the part the loop cuts out
        self.assertEqual([s["roads"] for s in back], [["MAIN", "NORTH"]])
        self.assertEqual(R.apart(STRAIGHT, LOOP, within=250.0, shortest=5000.0), [])    # too short to report

    def test_links_driven_against_their_one_way_bits(self):
        import dataclasses
        route = [dataclasses.replace(k) for k in STRAIGHT]
        route[0].travel = "forward"                 # driven first node to second (odd number): allowed
        route[1].travel = "backward"                # one-way the other way: wrong
        route[2].travel = "both"
        self.assertEqual([k.wrong_way for k in route], [False, True, False])
        wrong = R.wrong_way(route)
        self.assertEqual([(w["name"], w["travel"]) for w in wrong], [("MAIN", "backward")])
        self.assertAlmostEqual(wrong[0]["at"], route[0].metres, delta=1.0)
        back = link(2, (1000, 0), (0, 0), ["MAIN"])  # even number: driven second node to first
        back.travel = "forward"
        self.assertTrue(back.wrong_way)
        back.travel = "closed"
        self.assertTrue(back.wrong_way)
        self.assertEqual(R.wrong_way(STRAIGHT), [])  # bits not read: nothing reported


class OnTheDisc(unittest.TestCase):
    def test_four_links_of_a_calculated_route_form_a_chain(self):
        """The first links of a route the original software calculated on V19 in the simulator."""
        links = R.resolve(support.disc(), [0x1236193B, 0x12361921, 0x1236198B, 0x123619C9])
        s = R.summary(links)
        self.assertEqual((s["resolved"], s["joined"], s["tiles"], s["levels"]), (4, 3, ["CZ09"], {1: 4}))
        self.assertTrue(all(k.block == 2 and k.forward for k in links))
        self.assertTrue(20 < s["metres"] < 300, s["metres"])

    def test_found_in_worker_processes_as_in_one(self):
        import multiprocessing
        from concurrent.futures import ProcessPoolExecutor
        numbers = [0x1236193B, 0x12361921, 0x1236198B, 0x123619C9, 0x7FFF0001]   # the last: no such block
        disc = support.disc()
        with ProcessPoolExecutor(2, mp_context=multiprocessing.get_context("spawn")) as pool:
            self.assertEqual(R.resolve_parallel(disc.path, numbers, pool), R.resolve(disc, numbers))


if __name__ == "__main__":
    unittest.main()
