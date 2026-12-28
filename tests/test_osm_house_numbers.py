"""House numbers from OSM (ntg1/osm_house_numbers.py)."""
from __future__ import annotations

import math
import unittest
from struct import pack

from ntg1 import osm_house_numbers as ohn
from ntg1.core import Section
from ntg1.house_numeric_codec import NumberRange
from ntg1.housenumbers import HouseNumberDecoder


def _section(records: list, entries: int = 3) -> bytes:
    bounds = [0]
    for r in records:
        bounds.append(bounds[-1] + len(r))
    table = b"".join(b.to_bytes(3, "big") for b in bounds)
    p_off = (48 + len(table) + 3) & ~3
    body = b"".join(records)
    head = b"HAUSNUMMERN     " + pack(">IHH6I", 0, 5, 0, len(bounds), 48, len(table), entries, p_off, len(body))
    out = bytearray(head + table + bytes(p_off - 48 - len(table)) + body)
    out += bytes(-len(out) % 4)
    out[16:20] = (len(out) - 20).to_bytes(4, "big")
    return bytes(out)


class AddressTests(unittest.TestCase):
    def test_numbers_of_an_address(self):
        self.assertEqual(ohn.house_numbers({"addr:housenumber": "12a"}), [12])
        self.assertEqual(ohn.house_numbers({"addr:housenumber": "3;5, 7"}), [3, 5, 7])
        # Czech: conscription number / orientation number; the disc stores the second
        self.assertEqual(ohn.house_numbers({"addr:housenumber": "1234/5", "addr:streetnumber": "5",
                                            "addr:conscriptionnumber": "1234"}), [5])
        self.assertEqual(ohn.house_numbers({"addr:housenumber": "1234/5b", "addr:conscriptionnumber": "1234"}), [5])
        self.assertEqual(ohn.house_numbers({"addr:housenumber": "88/3", "addr:country": "SK"}), [3])
        # elsewhere a slash is something else (Poland: building/flat)
        self.assertEqual(ohn.house_numbers({"addr:housenumber": "12/3"}), [12])
        # a number only in the conscription register: that is the one on the house
        self.assertEqual(ohn.house_numbers({"addr:housenumber": "417", "addr:conscriptionnumber": "417"}), [417])
        self.assertEqual(ohn.house_numbers({"addr:housenumber": "ev.12"}), [])

    def test_village_addresses(self):
        from types import SimpleNamespace as NS
        osm = NS(nodes={1: (14.0, 50.0), 2: (14.001, 50.0), 3: (14.002, 50.0)},
                 node_tags={1: {"addr:street": "Hlavní", "addr:housenumber": "1234/5", "addr:streetnumber": "5",
                                "addr:conscriptionnumber": "1234"},
                            2: {"addr:place": "Lhota", "addr:housenumber": "17", "addr:conscriptionnumber": "17"},
                            3: {"amenity": "bench"}},
                 ways={})
        self.assertEqual([(s, n) for _, s, n in ohn.address_points(osm)], [("Hlavní", 5), ("Lhota", 17)])
        self.assertEqual([(s, n) for _, s, n in ohn.address_points(osm, places=False)], [("Hlavní", 5)])
        self.assertEqual([(s, n) for _, s, n in ohn.place_points(osm)], [("Lhota", 17)])


class RuleTests(unittest.TestCase):
    @staticmethod
    def _metres(runs: list, houses: dict, metres: float) -> dict:
        """{number: metres from its house to where the unit shows it} for the runs of a link."""
        shown = [ohn.shown_along(run) for run in runs]
        return {n: round(abs(next(at[n] for at in shown if n in at) - t) * metres) for n, t in houses.items()}

    def test_every_second_number_and_every_number(self):
        self.assertEqual(ohn.runs({1: 0.0, 3: 0.5, 5: 1.0}, 300.0, {1, 3, 5}), [NumberRange(1, 5, 2)])
        self.assertEqual(ohn.runs({9: 0.0, 7: 0.5, 5: 1.0}, 300.0, {5, 7, 9}), [NumberRange(9, 5, 2)])      # as they fall
        # 43 houses one after the other on one side: not each a group of its own, all in the middle
        row = {n: (n - 2) / 42 for n in range(2, 45)}
        self.assertEqual(ohn.runs(row, 400.0, set(row)), [NumberRange(2, 44)])
        # odd ones that run one way and even ones the other
        both = {**{n: n / 20 for n in range(1, 20, 2)}, **{n: 1 - n / 20 for n in range(2, 20, 2)}}
        self.assertEqual({(r.last > r.first, r.step) for r in ohn.runs(both, 400.0, set(both))}, {(True, 2), (False, 2)})
        self.assertEqual(ohn.runs({}, 400.0), [])

    def test_a_run_goes_on_so_that_the_houses_fit(self):
        """Three houses in the first third of a long link: 1-5 would show them all along it."""
        houses = {1: 0.0, 3: 1 / 6, 5: 1 / 3}
        self.assertEqual(ohn.runs(houses, 1000.0, set(houses)), [NumberRange(1, 13, 2)])
        self.assertEqual(self._metres(ohn.runs(houses, 1000.0, set(houses)), houses, 1000.0), {1: 0, 3: 0, 5: 0})
        self.assertEqual(ohn.runs({n: 1 - t for n, t in houses.items()}, 1000.0, set(houses)), [NumberRange(13, 1, 2)])
        # a house alone at three quarters, and one in the middle
        self.assertEqual(self._metres(ohn.runs({15: 0.75}, 1000.0, {15}), {15: 0.75}, 1000.0), {15: 0})
        self.assertEqual(ohn.runs({15: 0.5}, 1000.0, {15}), [NumberRange(15, 15)])
        # one more run only where it brings the houses 50 m nearer: 31 and 33 stand before 11 and 13
        apart = {11: 0.5, 13: 1.0, 31: 0.0, 33: 0.5}
        self.assertEqual(ohn.runs(apart, 10.0, set(apart)), [NumberRange(43, 1, 2)])
        self.assertEqual(ohn.runs(apart, 1000.0, set(apart)), [NumberRange(9, 13, 2), NumberRange(31, 35, 2)])

    def test_houses_at_one_place(self):
        """All beyond the end of the link: not one at its other end."""
        end = {52: 1.0, 54: 1.0, 56: 1.0, 58: 1.0}
        off = self._metres(ohn.runs(end, 400.0, set(end)), end, 400.0)
        self.assertLess(max(off.values()), 100)

    def test_the_ends_of_the_numbers(self):
        """A run that the disc has no form for would stop the build (one mistyped number is enough)."""
        for houses in ({1: 0.9}, {2: 0.9, 4: 0.8}, {65533: 0.3, 65535: 0.2}, {65535: 0.9, 65537: 0.1, 65539: 0.0},
                       {65534: 0.0, 65536: 0.1}, {(1 << 31) - 3: 0.1, (1 << 31) - 1: 0.0}):
            runs = ohn.runs(houses, 1000.0, set(houses))
            data, _ = ohn.encode_street([(runs, [], (1, 32))])
            section = _section([data])
            groups = HouseNumberDecoder.decode(section, Section("HAUSNUMMERN", 0, len(section), 5, 0))["streets"][0]
            self.assertLessEqual(set(houses), {n for g in groups for n in g.left.numbers()})

    def test_the_next_piece_of_the_street_keeps_its_number(self):
        """The unit looks in all records of a street: 14 has its house in the next one, 6 stands too far from the road."""
        roads, links = {1: ((0, 0), (0, 1000)), 2: ((0, 1000), (0, 2000))}, {7: [1], 8: [2]}
        points = [((50, 100), "X", 2), ((50, 300), "X", 4), ((900, 300), "X", 6), ((50, 1500), "X", 14), ((50, 90000), "X", 8), ((50, 200), "Y", 10)]
        near = ohn.nearby(points, roads, links, lambda s: [7, 8] if s == "X" else [])
        self.assertEqual(dict(near), {7: {2, 4, 6, 14}, 8: {2, 4, 6, 14}})
        placed, along = {(7, 1): {"L": {2, 4}, "R": set()}}, {(7, 1): {2: 0.1, 4: 0.3}}
        for given, free in ((None, True), (near, False)):
            new, _, _ = ohn.add_numbers(_section([b""] * 8), placed, along, roads, {1: (0, 16)}, {}, given)
            groups = HouseNumberDecoder.decode(new, Section("HAUSNUMMERN", 0, len(new), 5, 0))["streets"][7]
            self.assertEqual(6 in {n for g in groups for n in g.left.numbers()}, free)

    def test_no_run_over_a_number_the_street_has_elsewhere(self):
        """The unit takes the first group with a number: 7 stays where it is."""
        houses = {1: 0.0, 3: 1 / 6, 5: 1 / 3}
        for run in ohn.runs(houses, 1000.0, set(houses) | {7}):
            self.assertLessEqual(max(run.first, run.last), 5)
        for run in ohn.runs({1: 0.0, 3: 0.25, 11: 1.0}, 1000.0, {1, 3, 7, 11}):
            self.assertNotIn(7, ohn.shown_along(run))
        # over a gap that is nowhere a house, but not over a wide one
        self.assertEqual(ohn.runs({1: 0.0, 3: 0.2, 11: 1.0}, 1000.0, {1, 3, 11}), [NumberRange(1, 11, 2)])
        self.assertEqual(len(ohn.runs({1: 0.0, 61: 1.0}, 300.0, {1, 61})), 2)

    def test_link_groups_pair_sides(self):
        a, b, c = NumberRange(1, 3, 2), NumberRange(2, 4, 2), NumberRange(8, 8)
        self.assertEqual(ohn.link_groups([a], [b, c]), [(a, b), (None, c)])

    def test_place_side_and_duplicates(self):
        nodes = {"a": (0, 0), "b": (1000, 0)}
        links = {1: ("a", "b")}
        pts = [((500, 20), "X", 1), ((500, -20), "X", 2), ((500, 10), "X", 1), ((500, 20), "Y", 5)]
        found, unplaced = ohn.place(pts, nodes, links, {7: [1]}, lambda s: [7] if s == "X" else [])
        self.assertEqual(found, {(7, 1): {"L": {1}, "R": {2}}})
        self.assertEqual(unplaced, 1)

    def _groups(self, houses: list) -> list:
        """The decoded groups of one link from (0, 0) to (1000, 0) with ``houses`` [(x, y, number)]."""
        along = {}
        found, _ = ohn.place([((x, y), "X", n) for x, y, n in houses], {"a": (0, 0), "b": (1000, 0)},
                             {1: ("a", "b")}, {7: [1]}, lambda s: [7], along=along)
        left, right = (ohn.runs({n: along[7, 1][n] for n in found[7, 1][side]}, 200.0, set(along[7, 1])) for side in "LR")
        data, sides = ohn.encode_street([(left, right, (1, 32))])
        sec = ohn.add_groups(_section([b""]), {0: data}, sides)
        groups = HouseNumberDecoder.decode(sec, Section("HAUSNUMMERN", 0, len(sec), 5, 0))["streets"][0]
        return [(g.left.numbers(), g.right.numbers()) for g in groups]

    def test_numbers_that_fall_along_the_link(self):
        self.assertEqual(self._groups([(100, 20, 61), (500, 20, 59), (900, 20, 57)]), [([61, 59, 57], [])])

    def test_each_side_in_its_own_direction(self):
        houses = [(100, 20, 39), (900, 20, 41), (100, -20, 62), (900, -20, 60)]
        self.assertEqual(self._groups(houses), [([39, 41], [62, 60])])

    def test_one_number(self):
        self.assertEqual(self._groups([(500, 20, 5)]), [([5], [])])

    def test_added_groups_decode(self):
        rec0 = bytes([0x01, 5, 0x40, 0x10, 0x00])       # number 5 left, block 0 word 16
        sec = _section([rec0, b""])
        data, sides = ohn.encode_street([([NumberRange(7, 9, 2)], [NumberRange(8, 8)], (1, 32))])
        self.assertEqual(sides, 2)
        new = ohn.add_groups(sec, {1: data}, sides)
        d = HouseNumberDecoder.decode(new, Section("HAUSNUMMERN", 0, len(new), 5, 0))
        self.assertEqual([(g.left.numbers(), g.chain) for g in d["streets"][0]], [([5], [(0, 16)])])
        g = d["streets"][1][0]
        self.assertEqual((g.left.numbers(), g.right.numbers(), g.chain), ([7, 9], [8], [(1, 32)]))
        self.assertEqual(d["entries"], 5)

    def test_groups_in_front_of_the_records_own(self):
        rec0 = bytes([0x01, 5, 0x40, 0x10, 0x00])       # number 5 left, block 0 word 16
        front, sides = ohn.encode_street([([NumberRange(5, 5)], [], (1, 32))])
        new = ohn.add_groups(_section([rec0]), {}, sides, {0: front})
        d = HouseNumberDecoder.decode(new, Section("HAUSNUMMERN", 0, len(new), 5, 0))
        self.assertEqual([(g.left.numbers(), g.chain) for g in d["streets"][0]], [([5], [(1, 32)]), ([5], [(0, 16)])])

    def test_where_a_number_is_shown(self):
        """The first group that has it, in proportion along all its links."""
        records = [bytes([0x03, 1, 9]) + bytes([0xC0, 1, 0, 0x40, 2, 0]), bytes([0x01, 5, 0x40, 3, 0]),
                   bytes([0x10, 12, 0x40, 3, 0]), bytes([0x01, 7, 0x40, 4, 0])]
        section = _section([b"".join(records)])
        groups = HouseNumberDecoder.decode(section, Section("HAUSNUMMERN", 0, len(section), 5, 0))["streets"][0]
        roads = {(0, 1): ((0, 0), (0, 1000)), (0, 2): ((0, 1000), (0, 2000)), (0, 3): ((0, 5000), (0, 6000))}
        shown = ohn.shown_at(groups, roads.get)
        self.assertEqual({n: tuple(map(round, at)) for n, (at, _) in shown.items()},
                         {1: (0, 0), 3: (0, 500), 5: (0, 1000), 7: (0, 1500), 9: (0, 2000), 12: (0, 5500)})
        self.assertEqual({n: ref for n, (_, ref) in shown.items()},
                         {1: (0, 1), 3: (0, 1), 5: (0, 1), 7: (0, 2), 9: (0, 2), 12: (0, 3)})

    def test_links_of_a_group_as_the_unit_joins_them(self):
        """Whatever their order in the chain; one that does not join is left out."""
        a, b, c = ("a", (0, 0), (0, 1000)), ("b", (0, 1000), (0, 2000)), ("c", (0, 2000), (0, 3000))
        away, against = ("d", (0, 9000), (0, 9500)), ("e", (0, 4000), (0, 3000))
        for links, path in (([a, b, c], [a, b, c]), ([c, b, a], [a, b, c]), ([b, c, a], [a, b, c]), ([a, c, b], [a, b, c]),
                            ([c, away, against, b], [b, c]), ([away, a, b], [away]), ([a], [a]), ([], [])):
            self.assertEqual(ohn.joined(links), path)
        record = bytes([0x03, 1, 9]) + bytes([0xC0, 2, 0, 0x40, 1, 0])      # 1 to 9 on b, then a
        section = _section([record])
        groups = HouseNumberDecoder.decode(section, Section("HAUSNUMMERN", 0, len(section), 5, 0))["streets"][0]
        shown = ohn.shown_at(groups, {(0, 1): a[1:], (0, 2): b[1:]}.get)
        self.assertEqual({n: (tuple(map(round, at)), ref) for n, (at, ref) in shown.items()},
                         {1: ((0, 0), (0, 1)), 3: ((0, 500), (0, 1)), 5: ((0, 1000), (0, 1)), 7: ((0, 1500), (0, 2)),
                          9: ((0, 2000), (0, 2))})

    def test_runs_that_go_in_front(self):
        def front(houses, metres, off):
            return ohn.in_front(houses, metres, off, set(houses))
        row = {1: 0.0, 3: 0.25, 5: 0.5, 7: 0.75, 9: 1.0}
        self.assertEqual(front(row, 400.0, {5: 700.0}), [NumberRange(1, 9, 2)])
        # 5 stays where the disc shows it, the others go without it
        runs = front({5: 0.9, 7: 0.1, 9: 0.9}, 400.0, {5: -math.inf, 7: 700.0, 9: 700.0})
        self.assertEqual({n for run in runs for n in ohn.shown_along(run)} & {5, 7, 9}, {7, 9})
        # not on the disc at all, or as near there: nothing to put in front
        self.assertEqual(front(row, 400.0, {}), [])
        self.assertEqual(front(row, 400.0, {5: 40.0}), [])

    # the roads of the streets below: link id -> its ends (native units: 1 is about a metre north)
    ROADS = {1: ((0, 0), (0, 1000)), 2: ((0, 1000), (0, 2000)), 3: ((0, 90000), (0, 91000))}
    LINKS = {1: (0, 16), 2: (0, 32), 3: (0, 48)}

    def _shown(self, record: bytes, houses: dict, piece: dict = {}) -> tuple:
        """({number: (y, link)} as the unit shows them, groups' left numbers, the counts) after
        OSM's ``houses`` {link: {number: how far along}} (left side) join the street's record."""
        placed = {(0, lid): {"L": set(at), "R": set()} for lid, at in houses.items()}
        along = {(0, lid): at for lid, at in houses.items()}
        new, added, moved = ohn.add_numbers(_section([record]), placed, along, self.ROADS, self.LINKS, piece)
        decoded = HouseNumberDecoder.decode(new, Section("HAUSNUMMERN", 0, len(new), 5, 0))
        groups = decoded["streets"][0]
        self.assertEqual(decoded["entries"], 3 + len(groups) - 1)       # header +36: one side for each group added
        link_at = {ref: lid for lid, ref in self.LINKS.items()}
        shown = ohn.shown_at(groups, lambda ref: self.ROADS[link_at[ref]])
        return ({n: (round(at[1]), link_at[ref]) for n, (at, ref) in shown.items()},
                [g.left.numbers() for g in groups], (added, moved))

    def test_a_run_stays_whole_when_the_street_has_some_of_it(self):
        """The street has 5 on the same link: 7 and 9 alone would be shown at its two ends."""
        shown, groups, counts = self._shown(bytes([0x01, 5, 0x40, 16, 0]), {1: {1: 0.0, 3: 0.25, 5: 0.5, 7: 0.75, 9: 1.0}})
        self.assertEqual((groups, counts), ([[5], [1, 3, 5, 7, 9]], (4, 0)))
        self.assertEqual(shown, {1: (0, 1), 3: (250, 1), 5: (500, 1), 7: (750, 1), 9: (1000, 1)})

    def test_a_wide_run_of_the_disc_gives_way(self):
        """1 to 21 on the first link, the houses 11 to 15 are on the second."""
        wide = bytes([0x03, 1, 21, 0x40, 16, 0])
        shown, groups, counts = self._shown(wide, {2: {11: 0.0, 13: 0.5, 15: 1.0}})
        self.assertEqual((groups, counts), ([[11, 13, 15], list(range(1, 22, 2))], (0, 3)))
        self.assertEqual({n: shown[n] for n in (9, 11, 13, 15, 17)},
                         {9: (400, 1), 11: (1000, 2), 13: (1500, 2), 15: (2000, 2), 17: (800, 1)})
        # a number that the street lacks goes in front with the others, and not behind as well
        shown, groups, counts = self._shown(wide, {2: {17: 0.0, 19: 0.3, 21: 0.6, 23: 1.0}})
        self.assertEqual((groups, counts), ([[17, 19, 21, 23], list(range(1, 22, 2))], (1, 4)))
        # and the disc's run stays where it is right
        shown, groups, counts = self._shown(wide, {1: {11: 0.5, 13: 0.6}})
        self.assertEqual((len(groups), counts), (1, (0, 0)))

    def test_the_next_village_keeps_its_number(self):
        """One record for two streets: the disc shows 5 in the other village, OSM has it in both."""
        record, piece = bytes([0x03, 3, 7, 0x40, 48, 0]), {(0, 1): 0, (0, 2): 0, (0, 3): 1}
        shown, groups, counts = self._shown(record, {1: {5: 0.5}, 3: {5: 0.5}}, piece)
        self.assertEqual((groups, counts), ([[3, 5, 7], [5]], (1, 0)))
        self.assertEqual(shown[5], (90500, 3))
        # without such a house there, the wide run that covers it is no reason to stay
        shown, groups, counts = self._shown(record, {1: {5: 0.5}, 3: {3: 0.0, 7: 1.0}}, piece)
        self.assertEqual((groups, counts, shown[5]), ([[5], [3, 5, 7]], (1, 1), (500, 1)))
        # an alias' street, which has no piece of its own in the record, does not take it either
        shown, groups, counts = self._shown(record, {1: {5: 0.5}}, {(0, 3): 0})
        self.assertEqual((groups, counts, shown[5]), ([[3, 5, 7]], (0, 0), (90500, 3)))

    def test_swap_sides(self):
        from ntg1.xac_refs import swap_sides
        # 1-9 odd left, right derived 2-8 (0x97) -> right 9-1 odd, left 8-2 even
        head = bytes([0xD3, 1, 9, 0x97])
        sec = _section([swap_sides(head) + bytes([0x40, 0, 0]), b""])
        g = HouseNumberDecoder.decode(sec, Section("HAUSNUMMERN", 0, len(sec), 5, 0))["streets"][0][0]
        self.assertEqual((g.left.numbers(), g.right.numbers()), ([8, 6, 4, 2], [9, 7, 5, 3, 1]))
        self.assertEqual(swap_sides(bytes([0x10, 4])), bytes([0x01, 4]))


if __name__ == "__main__":
    unittest.main()
