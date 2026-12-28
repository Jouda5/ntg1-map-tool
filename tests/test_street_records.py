"""The street record of a road in a tile's name table (ntg1/street_records.py)."""
from __future__ import annotations

import unittest

from tests import support  # noqa: F401  (puts the repo on sys.path)

from ntg1 import osm_house_numbers as ohn
from ntg1 import street_records as sr
from ntg1.latin import style_for
from ntg1.model_osm import normalize_name
from ntg1.name_order import NO_PARENT, NameRecord, with_pieces
from ntg1.street_names import disc_text

X0, Y0 = 1720000, 6120000               # native units, in Lithuania: 0.888 m to the east, 1.002 m to the north
CLASSES = [0x5C00, 0x5C08, 0x5C09, 0x6A0B, 0x6B0B, 0x690A]      # country, town, village, two street rows, a place's centre
COUNTRY, TOWN, VILLAGE_A, VILLAGE_B = range(4)


def at(east: float, north: float) -> tuple:
    """The point so many metres from the corner of the test's tile."""
    return X0 + round(east / 0.888), Y0 + round(north / 1.002)


def road(e1, n1, e2, n2) -> tuple:
    return at(e1, n1), at(e2, n2)


def places() -> list:
    """Lithuania > a town > two of its villages."""
    return [NameRecord("LIETUVA", 0, False, None, None), NameRecord("KAUNAS", 1, False, None, None, COUNTRY),
            NameRecord("ALPHA", 2, False, None, None, TOWN), NameRecord("BETA", 2, False, None, None, TOWN)]


def street(text: str, place: int, row: int = 3, bits: int = 48) -> NameRecord:
    return NameRecord(text, row, False, None, None, bits << 18 | place)


def records(streets: list, links: list) -> sr.Records:
    return sr.Records(places() + streets, CLASSES, links, normalize_name, disc_text)


class PieceTests(unittest.TestCase):
    def test_roads_of_one_name_as_streets(self):
        roads = {"a": road(0, 0, 100, 0), "b": road(5000, 0, 5100, 0),      # 4.9 km apart
                 "c": road(100, 0, 200, 50),                                # touches a
                 "d": road(480, 50, 600, 50),                               # 280 m on
                 "e": road(910, 50, 990, 50)}                               # 310 m on
        self.assertEqual(sr.pieces(roads), [["a", "c", "d"], ["b"], ["e"]])
        self.assertEqual(sr.pieces(roads, join=100), [["a", "c"], ["b"], ["d"], ["e"]])
        self.assertEqual(sr.pieces({}), [])

    def test_roads_near_each_other_across_the_grid_of_the_search(self):
        """The same in every place: 250 m apart is one street, 350 m two, in each direction."""
        for shift in range(0, 700, 53):
            for east, north in ((1, 0), (0, 1), (0.7071, 0.7071), (0.7071, -0.7071), (-0.7071, 0.7071)):
                a = road(shift, shift, shift, shift)
                near, far = ((at(shift + east * m, shift + north * m),) * 2 for m in (250, 350))
                self.assertEqual(len(sr.pieces({1: a, 2: near})), 1, (shift, east, north))
                self.assertEqual(len(sr.pieces({1: a, 2: far})), 2, (shift, east, north))

    def test_metres(self):
        self.assertAlmostEqual(sr.metres_off(road(0, 0, 100, 0), at(50, 30)), 30, delta=0.6)
        self.assertAlmostEqual(sr.metres_off(road(0, 0, 100, 0), at(140, 30)), 50, delta=0.6)


class PlaceTests(unittest.TestCase):
    def setUp(self):
        self.r = records([street("ALYVU GATVE", VILLAGE_A), street("BERZU GATVE", VILLAGE_B)],
                         [road(0, 0, 400, 0) + ([4],), road(3000, 0, 3400, 0) + ([5],)])

    def test_the_village_of_the_nearest_street(self):
        self.assertEqual(self.r.place([road(0, 100, 400, 100)]), (VILLAGE_A, 4))
        self.assertEqual(self.r.place([road(3000, 100, 3400, 100)]), (VILLAGE_B, 5))

    def test_farther_than_200_m_it_is_the_town(self):
        self.assertEqual(self.r.place([road(0, 190, 400, 190)])[0], VILLAGE_A)
        self.assertEqual(self.r.place([road(0, 210, 400, 210)]), (TOWN, 4))

    def test_the_longer_part_of_a_street_decides(self):
        """A street of the second village that begins in the first one."""
        self.assertEqual(self.r.place([road(1400, 50, 1500, 50), road(2000, 50, 2500, 50), road(2500, 50, 3300, 50)])[0], VILLAGE_B)

    def test_a_tile_without_streets(self):
        self.assertEqual(records([], []).place([road(0, 0, 9, 9)]), (NO_PARENT, None))


class AssignTests(unittest.TestCase):
    """LIEPU GATVE in both villages, 3 km apart, and roads of 2026 there."""

    def setUp(self):
        self.r = records([street("LIEPU GATVE", VILLAGE_A), street("LIEPU GATVE", VILLAGE_B, row=4, bits=16),
                          street("BETA", VILLAGE_B, row=5, bits=0)],
                         [road(0, 0, 400, 0) + ([4],), road(3000, 0, 3400, 0) + ([5],), road(3400, 0, 3500, 0) + ([6],)])

    def assign(self, roads: dict, houses=()) -> tuple:
        with style_for("LT"):
            r = sr.Records(self.r.records, CLASSES, [(a, b, [i]) for i, ls in ((4, self.r.links[4]), (5, self.r.links[5])) for a, b in ls]
                           + [road(3400, 0, 3500, 0) + ([6],)], normalize_name, disc_text)
            names, added = r.assign(roads, houses)
            self.r = r
            return names, added

    def test_each_road_gets_the_record_of_its_own_street(self):
        names, added = self.assign({1: road(400, 0, 500, 0) + ("Liepų g.", []), 2: road(3000, 0, 3000, 90) + ("Liepų g.", [])})
        self.assertEqual((names, added), ({1: [4], 2: [5]}, []))
        self.assertEqual(dict(self.r.counts), {"place": 2})

    def test_a_road_on_a_link_of_the_disc_keeps_its_names(self):
        names, added = self.assign({1: road(3000, 0, 3400, 0) + ("Liepų g.", [4]), 2: road(0, 0, 400, 0) + ("Ąžuolų g.", (4, 6))})
        self.assertEqual((names, added), ({1: [4], 2: [4, 6]}, []))

    def test_the_centre_of_a_place_is_no_street(self):
        """V19 has a place's own name (class 10) on one link: its street is still to be told."""
        names, added = self.assign({1: road(3400, 0, 3500, 0) + ("Liepų g.", [6])})
        self.assertEqual((names, added), ({1: [6, 5]}, []))

    def test_a_new_name_in_two_villages_is_two_records(self):
        names, added = self.assign({1: road(3000, 60, 3400, 60) + ("Klevų g.", []), 2: road(0, 60, 400, 60) + ("Klevų g.", []),
                                    3: road(400, 60, 500, 60) + ("Klevų gatvė", []), 4: road(0, 90, 400, 90) + (None, []),
                                    5: road(0, 99, 400, 99) + ("Ąžuolų tak.", [])})
        self.assertEqual([(r.text, r.parent & NO_PARENT, r.row, r.parent >> 18) for r in added],
                         [("AZUOLU TAKAS", VILLAGE_A, 3, 48), ("KLEVU GATVE", VILLAGE_A, 3, 48), ("KLEVU GATVE", VILLAGE_B, 4, 16)])
        self.assertEqual(names, {1: [9], 2: [8], 3: [8], 4: [], 5: [7]})
        with style_for("LT"):
            self.assertEqual([self.r.ids(n) for n in ("Klevų g.", "KLEVU GATVE", "Liepų gatvė", "Pušų g.")], [[8, 9], [8, 9], [4, 5], []])

    def test_one_name_twice_in_one_place_is_one_record(self):
        """Two streets of one name, neither in a village of the disc: both are the town's."""
        names, added = self.assign({1: road(1000, 0, 1100, 0) + ("Klevų g.", []), 2: road(2000, 0, 2100, 0) + ("Klevų g.", [])})
        self.assertEqual([(r.text, r.parent & NO_PARENT) for r in added], [("KLEVU GATVE", TOWN)])
        self.assertEqual(names, {1: [7], 2: [7]})
        self.assertEqual(self.r.counts["new"], 2)

    def houses(self, east: float, *numbers, name="Klevų gatvė", north=20) -> list:
        return [(at(east + 10 * k, north), name, n) for k, n in enumerate(numbers)]

    def test_two_streets_with_the_same_number_are_two_records(self):
        """In two villages of the town: the unit shows a number at the first group of a record that has it."""
        roads = {1: road(1000, 0, 1100, 0) + ("Klevų g.", []), 2: road(2000, 0, 2100, 0) + ("Klevų g.", []),
                 3: road(2500, 0, 2600, 0) + ("Klevų g.", [])}
        names, added = self.assign(roads, self.houses(1000, 1, 3, 5) + self.houses(2000, 5, 7) + self.houses(2500, 9))
        self.assertEqual([(r.text, r.parent & NO_PARENT) for r in added], [("KLEVU GATVE", TOWN)] * 2)
        self.assertEqual(names, {1: [7], 2: [8], 3: [7]})               # house 9 is on neither
        self.assertEqual((dict(self.r.counts), self.r.twins), ({"new": 2, "own": 1}, [[7, 8]]))
        self.assertEqual(self.r.meeting(names, {1: "ab", 2: "cd", 3: "ef"}, ["KLEVU GATVE"] * 9), [(7, 8)])
        self.assertEqual(self.r.meeting({1: [7]}, {1: "ab"}, ["KLEVU GATVE"] * 9, lambda i: i != 8), [])        # a half without the other
        self.assertEqual(self.r.meeting({2: [8]}, {2: "cd"}, ["KLEVU GATVE"] * 9), [(7, 8)])    # one that lost its roads is still asked
        for other in ([], self.houses(2000, 7), self.houses(2000, 5, name="Beržų g."), self.houses(2000, 5, north=310)):
            names, added = self.assign(roads, self.houses(1000, 1, 3, 5) + other)
            self.assertEqual((names, len(added), self.r.twins), ({1: [7], 2: [7], 3: [7]}, 1, []))

    def test_a_house_is_on_the_nearest_street(self):
        """Half-way between two streets 400 m apart it is on one of them, not on both."""
        roads = {1: road(1000, 0, 1100, 0) + ("Klevų g.", []), 2: road(1500, 0, 1600, 0) + ("Klevų g.", [])}
        self.assertEqual(len(self.assign(roads, self.houses(1290, 5))[1]), 1)
        self.assertEqual(len(self.assign(roads, self.houses(1290, 5) + self.houses(1550, 5))[1]), 2)

    def test_another_street_than_the_record_of_its_name_and_place(self):
        """The disc has LIEPU GATVE in the first village, and it has a house 5; so has a new street 700 m on, which is the village's as well."""
        with style_for("LT"):
            r = records([street("LIEPU GATVE", VILLAGE_A, row=4, bits=16), street("BERZU GATVE", VILLAGE_A)],
                        [road(0, 0, 400, 0) + ([4],), road(1100, 100, 1500, 100) + ([5],)])
            new = {1: road(1100, 0, 1500, 0) + ("Liepų gatvė", []), 2: road(400, 0, 500, 0) + ("Liepų gatvė", [])}
            houses = self.houses(100, 3, 5, name="Liepų g.") + self.houses(1300, 5, name="Liepų g.")
            names, added = r.assign(new, houses)
            self.assertEqual((names, r.twins), ({1: [6], 2: [4]}, [[4, 6]]))
            self.assertEqual([(a.text, a.parent & NO_PARENT, a.row, a.parent >> 18) for a in added], [("LIEPU GATVE", VILLAGE_A, 4, 16)])
            self.assertEqual(r.meeting(names, {1: "ab", 2: "cd"}, ["LIEPU GATVE"] * 7), [(4, 6)])
            self.assertEqual(r.ids("Liepų g."), [4, 6])
            for few in (houses[:2], houses[1:2] * 2, []):
                self.assertEqual(records(r.records[4:], [road(0, 0, 400, 0) + ([4],), road(1100, 100, 1500, 100) + ([5],)]).assign(new, few),
                                 ({1: [4], 2: [4]}, []))

    def test_the_next_part_of_the_same_street_with_the_same_number(self):
        """5 and 5A, 350 m apart on a street of the disc and its new part: one record."""
        names, added = self.assign({1: road(400, 0, 500, 0) + ("Liepų g.", [])},
                                   self.houses(100, 5, name="Liepų g.") + self.houses(450, 5, name="Liepų g."))
        self.assertEqual((names, added), ({1: [4]}, []))

    def test_two_new_streets_beside_the_record_of_their_name(self):
        """The disc's street has no house 5, and both new ones have: the first one shares its record."""
        with style_for("LT"):
            r = records([street("LIEPU GATVE", VILLAGE_A), street("BERZU GATVE", VILLAGE_A)],
                        [road(0, 0, 400, 0) + ([4],), road(1100, 100, 1500, 100) + ([5],), road(2100, 100, 2500, 100) + ([5],)])
            new = {1: road(1100, 0, 1500, 0) + ("Liepų gatvė", []), 2: road(2100, 0, 2500, 0) + ("Liepų gatvė", [])}
            houses = [h for e, n in ((100, 3), (1300, 5), (2300, 5)) for h in self.houses(e, n, name="Liepų gatvė")]
            self.assertEqual((r.assign(new, houses)[0], r.twins), ({1: [4], 2: [6]}, [[4, 6]]))

    def test_the_spelling_of_the_disc(self):
        """A second record is spelled like the first one: only records of one text are tied."""
        with style_for("DE"):
            r = records([street("D\xdcRRENLOHER", VILLAGE_A), street("BERG", VILLAGE_A)],
                        [road(0, 0, 400, 0) + ([4],), road(1100, 100, 1500, 100) + ([5],)])
            names, added = r.assign({1: road(1100, 0, 1500, 0) + ("Dürrenloher", [])},
                                    self.houses(100, 5, name="Dürrenloher") + self.houses(1300, 5, name="Dürrenloher"))
            self.assertEqual((names, [a.text for a in added], r.twins), ({1: [6]}, ["D\xdcRRENLOHER"], [[4, 6]]))

    def test_the_record_of_the_place_is_one_part_of_its_street(self):
        """The disc's street runs from the village into the town, with a record in each and house 1
        in the village. A new street of the town 6 km on has a house 1 as well: another street."""
        with style_for("LT"):
            for far, given in ((1, 7), (3, 5)):
                r = records([street("LIEPU GATVE", VILLAGE_A), street("LIEPU GATVE", TOWN), street("BERZU GATVE", TOWN)],
                            [road(0, 0, 400, 0) + ([4],), road(400, 0, 800, 0) + ([5],), road(5900, 100, 6500, 100) + ([6],)])
                houses = self.houses(350, 1, name="Liepų g.") + self.houses(6200, far, name="Liepų g.")
                names, _ = r.assign({1: road(6000, 0, 6400, 0) + ("Liepų gatvė", [])}, houses)
                self.assertEqual((names, r.twins), ({1: [given]}, [[5, 7]] if given == 7 else []))

    def test_two_names_with_one_key(self):
        """"Am Bach" and "Im Bach" are one key, as words of two letters do not count: the numbers
        of a record hold for both, and a second record has the name of its own street."""
        with style_for("DE"):
            disc = [street("AM BACH", VILLAGE_A), street("BERG", VILLAGE_A)]
            links = [road(0, 0, 400, 0) + ([4],), road(3000, 100, 3400, 100) + ([5],), road(6000, 100, 6400, 100) + ([5],)]
            new = {1: road(3000, 0, 3400, 0) + ("Am Bach", []), 2: road(6000, 0, 6400, 0) + ("Im Bach", [])}
            houses = self.houses(3200, 7, name="Am Bach") + self.houses(6200, 7, name="Im Bach")
            for some, given, twins in ((houses, {1: [4], 2: [6]}, []), (houses[1:] + self.houses(100, 7, name="Am Bach"), {1: [4], 2: [6]}, [])):
                r = records(disc, links)
                names, added = r.assign(new, some)
                self.assertEqual((names, [a.text for a in added], r.twins), (given, ["IM BACH"], twins))

    def test_the_streets_at_the_record_come_first(self):
        """A new part of the record's own street has a house 9, and so has another street of the
        name 2 km on: which of the two is asked for first does not matter."""
        beside, away = road(500, 0, 900, 0) + ("Liepų g.", []), road(2000, 0, 2400, 0) + ("Liepų g.", [])
        houses = self.houses(100, 5, name="Liepų g.") + self.houses(700, 9, name="Liepų g.") + self.houses(2200, 9, name="Liepų g.")
        with style_for("LT"):
            for roads in ({1: beside, 2: away}, {2: away, 1: beside}):
                r = records([street("LIEPU GATVE", VILLAGE_A), street("BERZU GATVE", VILLAGE_A)],
                            [road(0, 0, 400, 0) + ([4],), road(0, 90, 2400, 90) + ([5],)])
                self.assertEqual((r.assign(roads, houses)[0], r.twins), ({1: [4], 2: [6]}, [[4, 6]]))

    def test_the_record_of_the_street_beside_it_comes_before_one_of_its_own(self):
        """Most of a village's street is farther than 200 m from what the disc has of it, so of
        the town, whose own street of that name has a house 5 as well."""
        with style_for("LT"):
            r = records([street("LIEPU GATVE", TOWN), street("LIEPU GATVE", VILLAGE_B)],
                        [road(0, 0, 400, 0) + ([4],), road(3000, 0, 3050, 0) + ([5],)])
            new = {1: road(3050, 250, 3400, 250) + ("Liepų gatvė", [])}
            houses = self.houses(100, 5, name="Liepų g.") + self.houses(3200, 5, name="Liepų g.", north=240)
            self.assertEqual(r.place([new[1][:2]]), (TOWN, 5))
            self.assertEqual((r.assign(new, houses), dict(r.counts), r.twins), (({1: [5]}, []), {"near": 1}, []))

    def test_the_next_part_of_a_street_beyond_its_village(self):
        """Farther than 200 m from the village's streets, so of the town, but the same street."""
        names, added = self.assign({1: road(690, 0, 900, 0) + ("Liepų g.", [])})
        self.assertEqual((names, added), ({1: [4]}, []))
        self.assertEqual(dict(self.r.counts), {"near": 1})
        names, added = self.assign({1: road(710, 0, 900, 0) + ("Liepų g.", [])})        # more than 300 m from it
        self.assertEqual([(r.text, r.parent & NO_PARENT) for r in added], [("LIEPU GATVE", TOWN)])

    def test_the_numbers_of_a_name_tell_streets_apart(self):
        names, added = self.assign({n: road(0, 40 * n, 400, 40 * n) + ("Sodų %d-oji g." % n, []) for n in (1, 2, 3)})
        self.assertEqual([r.text for r in added], ["SODU 1-OJI GATVE", "SODU 2-OJI GATVE", "SODU 3-OJI GATVE"])
        self.assertEqual(names, {1: [7], 2: [8], 3: [9]})

    def test_a_name_the_disc_cannot_spell(self):
        names, added = self.assign({1: road(0, 60, 400, 60) + ("„–“", [])})
        self.assertEqual((names, added), ({1: []}, []))
        self.assertEqual(dict(self.r.counts), {"not writable": 1})


class PiecesOfOneStreetTests(unittest.TestCase):
    """The auxiliary table: a street that runs through two places has a record in each."""

    def test_records_of_one_text_whose_roads_meet(self):
        own = [street("LIEPU GATVE", VILLAGE_A), street("LIEPU GATVE", VILLAGE_B), street("BERZU GATVE", VILLAGE_B),
               street("BETA", VILLAGE_B, row=5)]
        r = records(own, [])
        texts = [x.text for x in r.records] + ["LIEPU GATVE", "BETA"]       # two new ones: 8 and 9
        ends = {1: ("a", "b"), 2: ("b", "c"), 3: ("c", "d"), 4: ("x", "y"), 5: ("y", "z"), 6: ("d", "d")}
        names = {1: [4], 2: [6, 5], 3: [8], 4: [5], 5: [6], 6: [7, 9]}
        self.assertEqual(r.meeting(names, ends, texts), [(4, 5), (5, 8)])   # 7 is the centre of a place, no street
        self.assertEqual(r.meeting({1: [4], 4: [5]}, ends, texts), [])
        met = records(own, [road(0, 0, 100, 0) + ([4],), road(100, 0, 200, 0) + ([5],)])        # as on the disc
        self.assertEqual(met.meeting(names, ends, texts), [(5, 8)])

    def test_every_row_lists_the_whole_group(self):
        tile, value = 0x71F, lambda k, tile=0x71F: 0x80000000 | tile << 16 | k
        recs = [street("LIEPU GATVE", 0, bits=b) for b in (0, 16, 32, 48, 0, 16)]
        rows = [(0, 0x40000000, [value(1)]), (1, 0x40000000, [value(0)]), (3, 0xC0000000, [value(9, 0x720)])]
        self.assertEqual(with_pieces(rows, [], recs, tile), rows)
        self.assertEqual(sorted(with_pieces(rows, [(2, 4)], recs, tile)),
                         sorted(rows + [(2, 0x80000000, [value(4)]), (4, 0x80000000, [value(2)])]))
        # 1 meets 2 and 2 meets 4: one group of four, with the bits of all
        self.assertEqual(sorted(with_pieces(rows, [(1, 2), (2, 4)], recs, tile)), [
            (k, 0xC0000000, sorted(value(i) for i in (0, 1, 2, 4) if i != k)) for k in (0, 1, 2)] + rows[2:] + [
            (4, 0xC0000000, [value(0), value(1), value(2)])])
        # 3 has a piece in the next tile, whose row could not name 1 or 4 back
        self.assertEqual(sorted(with_pieces(rows, [(1, 3), (3, 4)], recs, tile)), rows)


class NumberTests(unittest.TestCase):
    def test_a_number_goes_to_the_nearest_street_of_the_name(self):
        nodes = {"a": (0, 0), "b": (1000, 0), "c": (0, 50000), "d": (1000, 50000)}
        links = {1: ("a", "b"), 2: ("c", "d")}
        points = [((500, 20), "X", 1), ((500, 50020), "X", 1), ((500, 49980), "X", 4), ((500, 25000), "X", 9)]
        found, unplaced = ohn.place(points, nodes, links, {7: [1], 8: [2]}, lambda s: [7, 8])
        self.assertEqual(found, {(7, 1): {"L": {1}, "R": set()}, (8, 2): {"L": {1}, "R": {4}}})
        self.assertEqual(unplaced, 1)

    def test_a_record_of_two_streets_has_the_numbers_of_both(self):
        nodes = {"a": (0, 0), "b": (1000, 0), "c": (0, 50000), "d": (1000, 50000)}
        links = {1: ("a", "b"), 2: ("c", "d")}
        points = [((500, 20), "X", 1), ((500, 50030), "X", 1), ((500, 25), "X", 1)]
        ids = lambda s: [7]
        found, _ = ohn.place(points, nodes, links, {7: [1, 2]}, ids, {(7, 1): 0, (7, 2): 1})
        self.assertEqual(found, {(7, 1): {"L": {1}, "R": set()}, (7, 2): {"L": {1}, "R": set()}})
        found, _ = ohn.place(points, nodes, links, {7: [1, 2]}, ids)            # one street: the nearer house
        self.assertEqual(found, {(7, 1): {"L": {1}, "R": set()}})


class OtherCountryTileTests(unittest.TestCase):
    """Not Lithuania only: Monaco's tile, with a new street name on two of its roads."""

    def built(self, one_place: bool, number: str = "") -> tuple:
        """(the records of that name, {ID: the IDs its auxiliary row names}, the report): the
        roads are in one place or in two, each with a house of this ``number``."""
        from tests.support import disc, require_iso
        require_iso()
        from ntg1 import name_order, osm_xac as ox
        from ntg1.geometry import GeometryDecoder
        from ntg1.model import native
        from ntg1.osm_pbf import OsmData
        d = disc()
        member = next(m for m in d.members if m.name == "ED722_MO00_1.xac")
        secs = {s.name: s for s in d.inspect(member).sections if s.name != "VEKTORBLOCK"}

        def names(data: bytes, where: dict) -> list:
            ze, mmi = (data[where[n].offset:where[n].offset + where[n].size] for n in ("ZE-NAMEN", "ZE-NAMEN-MMI"))
            return name_order.read_parents(mmi[20:], name_order.read_names(ze[20:]))
        old = names(d.read(member.offset, member.size), secs)
        old_g = GeometryDecoder.decode(d, member)
        place = lambda e: {old[t["nameID"]].parent & name_order.NO_PARENT for t in e.streetNames if t["nameID"] < len(old)}
        middle = lambda e: tuple((old_g.points[e.from_].__dict__[c] + old_g.points[e.to].__dict__[c]) / 2 for c in "xy")
        named = [(middle(e), next(iter(place(e)))) for e in old_g.edges if len(place(e)) == 1]
        nearest = lambda p: min(named, key=lambda n: (n[0][0] - p[0]) ** 2 + (n[0][1] - p[1]) ** 2)[1]
        unnamed = [e for e in old_g.edges if not e.streetNames and e.from_ != e.to]
        pair = next((a, b) for a in unnamed for b in unnamed if (nearest(middle(a)) == nearest(middle(b))) == one_place
                    and abs(middle(a)[0] - middle(b)[0]) + abs(middle(a)[1] - middle(b)[1]) > 1000)

        def lonlat(x, y):
            lon, lat = x / 72000, y * 0.000009
            for _ in range(3):
                nx, ny = native(lon, lat)
                lon, lat = lon + (x - nx) / 72000, lat + (y - ny) * 0.000009
            return lon, lat
        osm, ids = OsmData(), {}
        for k, e in enumerate(old_g.edges):
            ends = [(old_g.points[i].x, old_g.points[i].y) for i in (e.from_, e.to)]
            if ends[0] == ends[1]:
                continue
            for xy in ends:
                if xy not in ids:
                    ids[xy] = len(ids) + 1
                    osm.nodes[ids[xy]] = lonlat(*xy)
            tags = {"highway": "residential"}
            if e is pair[0] or e is pair[1]:
                tags["name"] = "Rue NTG Essai"
            osm.ways[k + 1] = (tags, [ids[xy] for xy in ends])
        for k, e in enumerate(pair if number else ()):
            x, y = middle(e)
            osm.nodes[-1 - k] = lonlat(x + 5, y + 5)
            osm.node_tags[-1 - k] = {"addr:street": "Rue NTG Essai", "addr:housenumber": number}
        report = {}
        new = ox.build(d, "ED722_MO00", osm, ox.tile_sides(d, "ED722_MO00"), report=report)["ED722_MO00_1.xac"]

        class Where:
            def __init__(self, name):
                self.offset = new.find(name.encode().ljust(16))
                self.size = int.from_bytes(new[self.offset + 16:self.offset + 20], "big") + 20
        where = {n: Where(n) for n in ("ZE-NAMEN", "ZE-NAMEN-MMI")}
        made = {i: r for i, r in enumerate(names(new, where)) if "NTG ESSAI" in r.text}
        mmi, own = where["ZE-NAMEN-MMI"], int.from_bytes(new[76:78], "big")
        rows = {k: {v & 0xFFFF for v in vals if (v >> 16) & 0x7FFF == own}
                for k, _, vals in name_order.aux_table(new[mmi.offset + 20:mmi.offset + mmi.size])}
        return made, {i: rows.get(i, set()) for i in made}, report

    def test_a_new_name_in_two_places_is_two_records(self):
        from ntg1.name_order import NO_PARENT
        made, tied, _ = self.built(one_place=False)
        self.assertEqual(len(made), 2)
        self.assertEqual(len({r.parent & NO_PARENT for r in made.values()}), 2)
        self.assertEqual(set().union(*tied.values()), set())

    def test_a_new_name_twice_in_one_place(self):
        """One record, or with a house of the same number at both roads two that name each other."""
        from ntg1.name_order import NO_PARENT
        self.assertEqual(len(self.built(one_place=True)[0]), 1)
        made, tied, report = self.built(one_place=True, number="5")
        self.assertEqual((len(made), len({r.parent & NO_PARENT for r in made.values()})), (2, 1))
        self.assertEqual(tied, {i: set(made) - {i} for i in made})
        self.assertEqual((report["osm_house_numbers"], report["streets_given"]["own"]), (2, 1))
        (text, place), ids = next((k, ids) for k, ids in report["names"]["new"].items() if len(ids) > 1)
        self.assertEqual((text, sorted(ids), report["names"]["twins"]), (next(iter(made.values())).text, sorted(made), {}))


if __name__ == "__main__":
    unittest.main()
