"""Road numbers on the map: which shield letter a number gets, learnt from the original's
labels (ntg1/gdb_country.py; docs/GDB-LIT.md, "Road numbers"). No disc needed: the maps
here are a few tiles made up for the test."""
from __future__ import annotations

import unittest
from types import SimpleNamespace

from ntg1 import gdb_country as gc
from ntg1.gdb import FORM_POLYLINE, TILE_STRING_BASE, Element, TileEntry
from ntg1.gdb_writer import encode_tile

ROAD, RAIL = 0x400002, 0x0C
SIZE = 1000                             # a tile's width and height


def a_map(clusters: list):
    """A stand-in for the map file, one layer: ``clusters`` = [[tile, ...], ...], a tile =
    [(label, attribute)], each a short line; tile k of the map begins at (k * SIZE, 0)."""
    data, entries = [], []
    for tiles in clusters:
        entries.append([])
        for labels in tiles:
            lines = [Element(0, FORM_POLYLINE, 0xFFFF, 0, TILE_STRING_BASE + i, attribute,
                             [(10, 10 + i, 0), (90, 10 + i, 0)], 0) for i, (_, attribute) in enumerate(labels)]
            data.append(encode_tile(lines, [t.encode("latin-1") for t, _ in labels], [], 12))
            entries[-1].append(TileEntry(len(data) - 1, 0, 0, 0, 12, len(data) - 1, len(data[-1])))
    layer = SimpleNamespace(shift=0, clusters=[SimpleNamespace(tile_count=len(e)) for e in entries])
    return SimpleNamespace(
        layer=lambda i: layer, clusters_in=lambda L, *box: range(len(entries)), cluster=lambda L, ci: (entries[ci], {}),
        read=lambda offset, size: data[offset], tile_origin=lambda L, e: (e.key * SIZE, 0),
        tile_bounds=lambda L, e: (e.key * SIZE, 0, (e.key + 1) * SIZE, SIZE)), (0, 0, len(data) * SIZE, SIZE)


def learnt(clusters: list, inside=lambda p: True, alone=True) -> dict:
    gdb, box = a_map(clusters)
    return gc.shield_letters(gdb, box, SimpleNamespace(inside=inside), alone=alone)


def roads(*labels) -> list:
    return [(label, ROAD) for label in labels]


class KindTests(unittest.TestCase):
    def test_letters_or_the_number_of_digits(self):
        for number, kind in (("A13", "A"), ("E262", "E"), ("CR118", "CR"), ("A1(M)", "A"), ("141", "###"), ("5", "#"),
                             ("49A", "##"), ("2001", "####"), ("11390", "#####")):
            self.assertEqual(gc.number_kind(number), kind, number)
        for text in ("", "A", "NERIS", "1/18", "27A-003", "-1", "Р42", "141 AB"):       # the last "Р" is Cyrillic
            self.assertEqual(gc.number_kind(text), "", text)


class ShieldTests(unittest.TestCase):
    def test_numbers_without_letters_have_a_shield_of_their_own(self):
        # as Lithuania is on the original: E, A and three digits
        shields = learnt([[roads("º§141", "LAISVES GATVE~º§141", "¸§E85", "SODU GATVE"), roads("¹§A14", "º§102~º§103")]])
        self.assertEqual(shields, {"###": "º", "E": "¸", "A": "¹"})
        self.assertEqual(gc.road_numbers({"ref": "141"}, shields), [("º", "141")])
        self.assertEqual(gc.road_numbers({"ref": "A5;130"}, shields), [("¹", "A5")])         # one shield on a label
        self.assertEqual(gc.road_numbers({"ref": "130;A5;131;132"}, shields), [("º", "130"), ("º", "131")])      # two numbers
        self.assertEqual(gc.road_numbers({"ref": "E 85"}, shields), [("¸", "E85")])
        self.assertEqual(gc.road_numbers({"ref": "2001"}, shields), [])            # a kind the map does not show
        self.assertEqual(gc.road_numbers({"ref": "141;141"}, shields), [("º", "141")])
        self.assertEqual(gc.road_numbers({"name": "141"}, shields), [])
        self.assertEqual(gc.road_numbers({"ref": "141"}, {}), [])

    def test_the_number_of_digits_tells_the_shield_and_single_numbers_differ(self):
        # as Estonia is: main roads 1-9, 10 and 92, basic roads 12-95, others of three digits
        shields = learnt([[roads("µ§4", "µ§5", "¶§59", "¶§61"), roads("¶§76", "·§103", "µ§92")],
                          [roads("µ§92", "·§108", "TARTU MNT~µ§2", "¶§59")]])
        self.assertEqual(shields, {"#": "µ", "##": "¶", "###": "·", "92": "µ"})
        self.assertEqual([gc.road_numbers({"ref": n}, shields) for n in ("3", "13", "92", "141", "11390")],
                         [[("µ", "3")], [("¶", "13")], [("µ", "92")], [("·", "141")], []])

    def test_only_the_areas_own_roads_count(self):
        labels = [("º§141", ROAD), (" §16", ROAD), (" §16", ROAD), ("»§12", RAIL), ("PLAIN 7", ROAD)]
        self.assertEqual(learnt([[labels]]), {"###": "º", "##": " "})
        self.assertEqual(learnt([[labels]], inside=lambda p: p[1] not in (11, 12)), {"###": "º"})

    def test_the_most_frequent_letter(self):
        self.assertEqual(learnt([[roads("ü§35", "ü§3", "ü§603", " §7", "ü§6", "ü§105", "ü§7", "ü§7")]]),
                         {"##": "ü", "#": "ü", "###": "ü"})

    def test_the_same_for_any_number_of_jobs(self):
        # a tie: the letter met first stays first, also when the clusters are read apart
        clusters = [[roads("x§12", "y§13")], [roads("y§12", "x§14", "z§7")], [roads("y§15", "x§7", "x§16")]]
        gdb, box = a_map(clusters)
        area = SimpleNamespace(inside=lambda p: True)
        one = gc.shield_letters(gdb, box, area, alone=True)

        def in_turn(some, spans, workers, **_):
            self.assertEqual(spans, [(0, 1), (1, 2), (2, 3)])
            return [some(span) for span in spans]
        from unittest import mock
        with mock.patch.object(gc, "TILES_A_JOB", 1), mock.patch("ntg1.memory.run_forked", in_turn):
            self.assertEqual(list(gc.shield_letters(gdb, box, area, workers=3, alone=True).items()), list(one.items()))


class CountryTests(unittest.TestCase):
    """Numbers without letters are written for the countries of NUMBERS_ALONE (Czechia,
    Lithuania and seven more); for the others the map stays as it was. Each country of a build
    learns its own letters."""
    CZECH = [[roads("ü§35", "ü§3", "ä§E55", "ö§D1"), roads("ö§D1", "HLAVNI~ü§603", "ä§E55~ö§D1", "õ§D2")]]

    def test_another_country_learns_the_letters_alone(self):
        shields = learnt(self.CZECH, alone=False)
        self.assertEqual(shields, {"E": "ä", "D": "ö"})
        self.assertEqual(learnt(self.CZECH), {"##": "ü", "#": "ü", "###": "ü", "E": "ä", "D": "ö", "D2": "õ"})
        self.assertEqual(gc.road_numbers({"ref": "35"}, shields), [])
        self.assertEqual(gc.road_numbers({"ref": "D1;E 55;E65;35"}, shields), [("ö", "D1"), ("ä", "E55"), ("ä", "E65")])

    def test_which_countries_have_them(self):
        for code in ("CZ", "LT", "SK", "SW"):
            self.assertIn(code, gc.NUMBERS_ALONE)
        for code in ("DE", "PL", "FI", "CH"):           # Germany has none; the others' OSM numbers more than the map shows
            self.assertNotIn(code, gc.NUMBERS_ALONE)

    def test_each_country_of_a_build_has_its_own_shields(self):
        # tile 0 is Lithuania's, tile 1 Czechia's, tile 2 Germany's: one pass over the map
        gdb, box = a_map([[roads("º§141", "¹§A14", "¸§E85")], [roads("ü§35", "ü§603", "ö§D1", "ä§E55")],
                          [roads(" §7", "W§B96", "V§A9", "U§E51")]])
        tile = lambda k: SimpleNamespace(inside=lambda p, k=k: k * SIZE <= p[0] < (k + 1) * SIZE)
        everywhere = SimpleNamespace(inside=lambda p: True)
        shields = gc.country_shields(gdb, box, everywhere, {"LT": (tile(0), True), "CZ": (tile(1), True),
                                                             "DE": (tile(2), False)})
        self.assertEqual(shields, {"LT": {"###": "º", "A": "¹", "E": "¸"},
                                   "CZ": {"##": "ü", "###": "ü", "D": "ö", "E": "ä"},
                                   "DE": {"B": "W", "A": "V", "E": "U"}})
        # a number of one country is not another's: Czechia's 35, Lithuania's 141
        self.assertEqual(gc.road_numbers({"ref": "35"}, shields["CZ"]), [("ü", "35")])
        self.assertEqual(gc.road_numbers({"ref": "35"}, shields["DE"]), [])
        self.assertEqual(gc.road_numbers({"ref": "141"}, shields["LT"]), [("º", "141")])
        # one country alone: the same as shield_letters of the whole area
        self.assertEqual(gc.country_shields(gdb, box, everywhere, {"CZ": (None, True)})["CZ"],
                         gc.shield_letters(gdb, box, everywhere, alone=True))

    def test_a_build_learns_and_writes_per_country(self):
        from unittest import mock
        asked, written = [], []

        def learn(gdb, box, area, countries, **_):
            asked.append({code: alone for code, (_, alone) in countries.items()})
            return {code: {"###": code.lower()} for code in countries}

        def write(groups):
            written.append([(list(roads), shields, e) for roads, shields, e in groups])
            return []
        road = lambda t: ((0, 0), (1, 1), 0, (), {"ref": t})
        report = {"ED722_LT00": {"roads": [road("141")]}, "ED722_CZ00": {"roads": [road("603")]},
                  "ED722_DE00": {"roads": [road("96")]}, "ED722_ZZ00": {"roads": [road("1")]},
                  "sides": {}, "country_tiles": {"LT": ["ED722_LT00"], "CZ": ["ED722_CZ00", "ED722_ZZ00"],
                                                 "DE": ["ED722_DE00"]}}
        with mock.patch.object(gc, "report_area", lambda report: None), mock.patch.object(gc, "area_box", lambda area: (0, 0, 1, 1)), \
                mock.patch.object(gc, "rebuild_area", lambda *a, **k: {}), mock.patch.object(gc, "Area", lambda sides: sides), \
                mock.patch.object(gc, "country_shields", learn), mock.patch.object(gc, "country_segments", write):
            gc.gdb_for_tiles(None, report)
            gc.gdb_for_tiles(None, {"ED722_CZ00": {"roads": [road("603")]}, "sides": {}})
        self.assertEqual(asked, [{"LT": True, "CZ": True, "DE": False}, {"": False}])
        self.assertEqual([[(len(r), s, e) for r, s, e in groups] for groups in written],
                         [[(1, {"###": "lt"}, False), (2, {"###": "cz"}, True), (1, {"###": "de"}, False)],
                          [(1, {"###": ""}, False)]])
        self.assertEqual(report["map"]["shields"]["CZ"], {"###": "cz"})

    def test_czechias_e_numbers_only_where_no_national_number(self):
        # V19's Czechia: "ö§D1" on the D1, "ü§34" on road 34, "ä§E55~ä§E65" on the Jizni spojka (no
        # national number; OSM: ref=MO or none). OSM has the E numbers as int_ref
        shields = learnt(self.CZECH)
        numbers = lambda tags: gc.road_numbers(tags, shields, international=True)
        self.assertEqual(numbers({"ref": "D1", "int_ref": "E 50;E 65"}), [("ö", "D1")])
        self.assertEqual(numbers({"ref": "34", "int_ref": "E 551"}), [("ü", "34")])
        self.assertEqual(numbers({"ref": "MO", "int_ref": "E 55;E 65"}), [("ä", "E55"), ("ä", "E65")])
        self.assertEqual(numbers({"int_ref": "E 55;E 65;E 67"}), [("ä", "E55"), ("ä", "E65")])
        self.assertEqual(numbers({"ref": "2001", "int_ref": "E 442"}), [("ä", "E442")])    # no map shows 2001
        self.assertEqual(gc.road_numbers({"int_ref": "E 55"}, shields), [])            # the other countries
        self.assertEqual(gc.E_WITHOUT_NUMBER, ("CZ",))
        road = lambda tags: [((0, 0), (9000, 0), 0x2000, (), tags)]          # functional class 2
        both = gc.country_segments([(road({"ref": "MO", "int_ref": "E 55"}), shields, True),
                                    (road({"ref": "MO", "int_ref": "E 55"}), shields, False)])
        self.assertEqual([s[6] for s in both], [(("ä", "E55"),), ()])

    def test_a_shield_that_a_token_spoils(self):
        tokens = {ord("º"): b"GATVE", ord("¹"): b"IELA"}
        self.assertEqual([gc.writable_number(p, tokens) for p in ("º§141", "¹§A1", "º", "LAISVES GATVE", "·§103")],
                         [" §141", "¹§A1", "º", "LAISVES GATVE", "·§103"])
        self.assertEqual(gc.writable_number("º§141", {}), "º§141")


class LabelTests(unittest.TestCase):
    SHIELDS = {"###": "º", "E": "¸", "A": "¹"}

    def lines(self, tagged: list, layer: int) -> list:
        """The labels a layer gets for ways of two pieces: [(tags, class of each piece)]."""
        ways = [((0, 9000 * k), (4000, 9000 * k), cls[0], (), tags) for k, (tags, cls) in enumerate(tagged)]
        ways += [((4000, 9000 * k), (9000, 9000 * k), cls[1], (), tags) for k, (tags, cls) in enumerate(tagged)]
        plain = gc.layer_lines(gc.segments(ways, self.SHIELDS), layer, 3)
        self.assertEqual(list(gc.layer_lines(gc.packed_segments(ways, self.SHIELDS), layer, 3)), plain)
        return sorted((text or "", attribute & 0xFF, len(points)) for attribute, text, points, _ in plain)

    def test_a_number_of_digits_is_written_like_one_with_a_letter(self):
        tagged = [({"highway": "primary", "ref": "141", "name": "Laisvės gatvė"}, (2, 2)),
                  ({"highway": "secondary", "ref": "2001", "name": "Sodų gatvė"}, (2, 2)),
                  ({"highway": "trunk", "ref": "A5;130"}, (1, 1))]
        self.assertEqual([l[0] for l in self.lines(tagged, 0)], ["LAISVES GATVE~º§141", "SODU GATVE", "¹§A5"])
        self.assertEqual([l[0] for l in self.lines(tagged, 2)], ["", "¹§A5", "º§141"])

    def test_and_its_road_is_drawn_in_one_category(self):
        # a rebuilt piece of another class would be a gap on layer 2, which shows categories 0 to 2
        self.assertEqual(self.lines([({"highway": "primary", "ref": "141"}, (3, 2))], 2), [("º§141", 2, 2)])
        self.assertEqual(self.lines([({"highway": "secondary", "ref": "2001"}, (3, 2))], 2), [("", 2, 2)])


if __name__ == "__main__":
    unittest.main()
