"""A country's roads on the map and in destination entry (ntg1/gdb_country.py,
ntg1/lit_update.py)."""
from __future__ import annotations

import itertools
import os
import pickle
import unittest
import unittest.mock
from collections import Counter
from types import SimpleNamespace

from ntg1 import gdb_country as gc
from ntg1.lit import LitError
from ntg1 import lit_update as lu
from ntg1.lit_country import house_struct
from ntg1.lit_records import Field, Record, Ref, answering_range, house_numbers
from ntg1.model import distance_m
from ntg1.model_osm import normalize_name

MOTORWAY_WORD = 0x0001                  # functional class 2, both ways
LOCAL_WORD = 0x0004                     # functional class 5


class MapRuleTests(unittest.TestCase):
    def test_category_and_attribute(self):
        self.assertEqual(gc.category(0x0000, None), 0)                              # class 1
        self.assertEqual(gc.category(0x0001, {"highway": "motorway"}), 0)           # a motorway of class 2
        self.assertEqual(gc.category(0x0001, {"highway": "primary"}), 1)
        self.assertEqual(gc.category(0x0003, None), 3)
        self.assertEqual(gc.category(0x0004, None), 4)
        self.assertEqual(gc.category(0x0006, None), 6)                              # restricted local road
        self.assertEqual(gc.category(0x0018, None), 7)                              # no vehicles
        self.assertEqual(gc.base_attribute(0, True, False), 0x800)                  # motorway: no road bit
        self.assertEqual(gc.base_attribute(2, False, True), 0x400000 | 0x1000 | 2)
        self.assertEqual(gc.base_attribute(7, False, False), 0x700007)

    def test_a_ferrys_line_is_not_a_road(self):
        from ntg1.gdb import Element, FORM_POLYLINE, FORM_POLYGON
        line = lambda attribute, form=FORM_POLYLINE: Element(0, form, 0xFFFF, 0, 0, attribute, [(0, 0, 0), (1, 1, 0)], 0)
        self.assertTrue(gc.is_road(line(0x400000 | 2)))
        self.assertTrue(gc.is_road(line(0x800)))                    # a motorway in a tunnel
        self.assertFalse(gc.is_road(line(0x4A2003)))                # GLYFA-AGIOKAMPOS
        self.assertFalse(gc.is_road(line(0x402002)))                # a ferry of the upper layers
        self.assertFalse(gc.is_road(line(0x400000 | 9)))
        self.assertFalse(gc.is_road(line(0x400000 | 2, FORM_POLYGON)))

    def test_labels(self):
        shields = {"A": "V", "N": "W", "E": "U"}
        self.assertEqual(gc.display_text("Rue de l'Église"), "RUE DE L'EGLISE")
        self.assertEqual(gc.display_text("Sauertalbrücke"), "SAUERTALBRÜCKE")
        self.assertEqual(gc.road_numbers({"ref": "N 4;N 31"}, shields), [("W", "N4"), ("W", "N31")])
        self.assertEqual(gc.road_numbers({"ref": "CR 188"}, shields), [])           # a kind the map does not show
        self.assertEqual(gc.label_text("ROUTE D'ARLON", [("W", "N6")]), "ROUTE D'ARLON~W§N6")
        self.assertEqual(gc.label_text(None, [("V", "A13")]), "V§A13")
        self.assertIsNone(gc.label_text(None, []))

    def test_a_street_is_one_line_across_its_side_streets(self):
        seg = lambda a, b, name, sign=0, cat=4: (a, b, cat, 0, sign, name, (), False, False, False)
        segs = [seg((0, 0), (100, 0), "A"), seg((100, 0), (200, 0), "A"), seg((100, 0), (100, 90), "B"),
                seg((200, 0), (300, 0), "A")]
        lines = gc.chains(segs, with_direction=True)
        self.assertEqual(sorted(len(l[5]) for l in lines), [2, 4])
        # a one-way piece stored against the walk keeps its direction; the line breaks where the direction changes
        segs = [seg((0, 0), (100, 0), "A", 1), seg((200, 0), (100, 0), "A", -1), seg((200, 0), (300, 0), "A", 0)]
        lines = gc.chains(segs, with_direction=True)
        self.assertEqual(sorted((l[2], len(l[5])) for l in lines), [(0, 2), (1, 3)])
        self.assertEqual(len(gc.chains(segs, with_direction=False)), 1)

    def test_at_a_fork_the_straightest_pair_runs_on(self):
        seg = lambda a, b: (a, b, 4, 0, 0, None, (), False, False, False)
        fork = [seg((0, 0), (100, 0)), seg((100, 0), (200, 5)), seg((100, 0), (100, 80))]
        lines = gc.chains(fork, with_direction=False)
        self.assertEqual(sorted(len(l[5]) for l in lines), [2, 3])
        self.assertIn([(0, 0), (100, 0), (200, 5)], [l[5] for l in lines] + [l[5][::-1] for l in lines])
        cross = [seg((0, 0), (100, 0)), seg((0, 0), (-100, 3)), seg((0, 0), (2, 100)), seg((0, 0), (0, -100))]
        self.assertEqual(sorted(len(l[5]) for l in gc.chains(cross, with_direction=False)), [3, 3])

    def test_simplify_and_cut(self):
        line = [(0, 0), (50, 3), (100, 0), (150, 40), (200, 0)]
        self.assertEqual(gc.simplify(line, 8), [(0, 0), (100, 0), (150, 40), (200, 0)])
        self.assertEqual(gc.simplify(line, 0), line)
        self.assertEqual(gc._outside_runs(list(range(6)), [False, False, True, True, False, False]), [[0, 1, 2], [3, 4, 5]])
        self.assertEqual(gc._outside_runs(list(range(3)), [True, True, True]), [])

    def test_layers(self):
        seg = lambda a, b, cat, name, numbers=(): (a, b, cat, 0, 0, name, numbers, False, False, False)
        segs = [seg((0, 0), (4000, 0), 1, "ROUTE", (("W", "N7"),)), seg((0, 0), (0, 4000), 4, "RUE")]
        self.assertEqual(sorted(l[1] for l in gc.layer_lines(segs, 0, 0)), ["ROUTE~W§N7", "RUE"])
        self.assertEqual([l[1] for l in gc.layer_lines(segs, 2, 5)], ["W§N7"])     # no names, no local roads
        self.assertEqual(gc.layer_lines(segs, 2, 5)[0][0] & 0xFF, 1)

    def test_a_label_ranks_by_its_own_street(self):
        """Forty villages, each with its street of the name; one of them is long, in another it goes on after a gap."""
        x0, y0 = 1720000, 6120000                               # 0.888 m to the east, 1.002 m to the north
        at = lambda east, north: (x0 + round(east / 0.888), y0 + round(north / 1.002))
        seg = lambda a, b, name="LIEPU GATVE", numbers=(): (a, b, 4, 0, 0, name, numbers, False, False, False)
        segs = [seg(at(0, 5000 * k), at(200, 5000 * k)) for k in range(40)] + [seg(at(9000, 0), at(12000, 0))]
        segs += [seg(at(450, 5000), at(650, 5000)), seg(at(0, 400), at(100, 400), None), seg(at(0, 800), at(40, 800), None, (("W", "141"),))]
        for made in (segs, gc.Segments(segs)):
            rank = {pts[0]: a >> 17 & 7 for a, _, pts, _ in gc.layer_lines(made, 0, 0)}
            self.assertEqual([rank[at(0, 5000 * k)] for k in range(40)], [2, 3] + [2] * 38)
            self.assertEqual([rank[p] for p in (at(9000, 0), at(450, 5000), at(0, 400), at(0, 800))], [7, 3, 0, 1])
        self.assertEqual(list(gc.street_lengths([])), [])



class OldArea:
    """``gdb_country.Area`` as it was before Dec 12 (answers kept per tile and cell, and
    per point without a limit): the reference for ``AreaTests``."""

    def __init__(self, sides: list):
        self.sides = []
        for s in sides:
            while hasattr(s, "base"):
                s = s.base
            if not any(s is x for x in self.sides):
                self.sides.append(s)
        self.cache = {}
        self.cells = []
        self.around = [{} for _ in self.sides]
        for s in self.sides:
            flags = {}
            for cell, pts in s.grid.items():
                f = 0
                for _, _, own in pts:
                    f |= 1 if own else 2
                flags[cell] = f
            self.cells.append(flags)

    def _around(self, k: int, cell: tuple) -> int:
        hit = self.around[k].get(cell)
        if hit is None:
            flags, (cx, cy) = self.cells[k], cell
            near = wide = 0
            for gx in range(cx - 3, cx + 4):
                for gy in range(cy - 3, cy + 4):
                    f = flags.get((gx, gy), 0)
                    wide |= f
                    if abs(gx - cx) <= 1 and abs(gy - cy) <= 1:
                        near |= f
            hit = self.around[k][cell] = (wide if near and wide in (1, 2) else 0) if wide else 2
        return hit

    def inside(self, p) -> bool:
        key = (int(p[0]), int(p[1]))
        hit = self.cache.get(key)
        if hit is None:
            hit = False
            for k, s in enumerate(self.sides):
                a = self._around(k, (key[0] // s.cell, key[1] // s.cell))
                if a == 1 or (a == 0 and s.inside(key)):
                    hit = True
                    break
            self.cache[key] = hit
        return hit


class AreaTests(unittest.TestCase):
    def test_area_is_the_old_area(self):
        import random
        from ntg1.osm_tile import HalfSides, Sides
        rnd = random.Random(12)
        # a row of tiles 3 km wide, each with its own roads and its neighbours' near
        # the border, a gap without roads, a far tile, and a tile split in two
        sides = []
        for t in range(4):
            x0 = t * 3000 + (9000 if t == 3 else 0)
            own = [(x0 + rnd.randrange(3000), rnd.randrange(3000)) for _ in range(300)]
            other = [(x0 + rnd.choice((-1, 1)) * rnd.randrange(400) + (3000 if rnd.random() < .5 else 0),
                      rnd.randrange(3000)) for _ in range(60)]
            sides.append(Sides(own, other))
        sides.append(HalfSides(sides[1], 0, 4500, True))
        sides.append(HalfSides(sides[1], 0, 4500, False))
        old = OldArea(sides[:1] + sides[2:])
        for limit in (gc.Area.CACHE_LIMIT, 7):
            new = gc.Area(sides[:1] + sides[2:])
            new.CACHE_LIMIT = limit
            pts = [(rnd.uniform(-2000, 23000), rnd.uniform(-2000, 5000)) for _ in range(3000)]
            pts += rnd.sample(pts, 1000)                # asked again
            got, want = [new.inside(p) for p in pts], [old.inside(p) for p in pts]
            self.assertEqual(got, want)
            self.assertGreater(sum(want), 300)
            self.assertGreater(len(want) - sum(want), 300)
            if limit == 7:
                self.assertLessEqual(len(new.cache), 7)
                self.assertLessEqual(sum(len(a) for a in new.answers.values()), 7)


class SelectionTests(unittest.TestCase):
    def test_a_selection_is_a_set_of_kinds_or_a_test_of_the_tags(self):
        from ntg1 import osm_tile
        by_kind = osm_tile.wanted({"residential", "primary"})
        self.assertTrue(by_kind({"highway": "primary"}))
        self.assertFalse(by_kind({"highway": "service"}))
        chosen = lambda tags: tags.get("highway") == "residential" or osm_tile.minor_roads(tags)
        self.assertIs(osm_tile.wanted(chosen), chosen)
        self.assertTrue(osm_tile.minor_roads({"highway": "track", "tracktype": "grade1"}))
        self.assertTrue(osm_tile.minor_roads({"highway": "service"}))
        self.assertFalse(osm_tile.minor_roads({"highway": "track", "tracktype": "grade3"}))
        self.assertFalse(osm_tile.minor_roads({"highway": "service", "service": "driveway"}))
        out = osm_tile.left_out(chosen)
        self.assertTrue(out({"highway": "track"}))                  # a vehicle way the selection leaves out
        self.assertFalse(out({"highway": "service"}))
        self.assertFalse(out({"highway": "footway"}))               # not a vehicle way at all


class EntryRuleTests(unittest.TestCase):
    def test_collation(self):
        ordered = ["HAAPTSTROOSS", "HÄREWISS", "HALLER, ROUTE DE", "HÜLSEMANN, RUE MICHEL", "HUGO, AVENUE VICTOR",
                   "MERSCH, RUE JULES", "MERSCH-WITTENAUER, RUE JEAN", "ZONE INDUSTRIELLE", "22 MAI 2008, RUE DU"]
        keys = [lu.collation_key(t) for t in ordered]
        self.assertEqual(keys, sorted(keys))

    def test_streets_from_roads(self):
        roads = [((0, 0), (100, 0), 0, (), {"name": "Rue du Test"}), ((100, 0), (200, 0), 0, (), {"name": "Rue du Test"}),
                 ((200, 0), (200, 100), 0, (), {"name": "Rue Autre"}), ((90000, 0), (90100, 0), 0, (), {"name": "Rue du Test"})]
        streets = lu.osm_streets(roads, [((50, 10), "Rue du Test", 7), ((90050, 5), "rue du test", 12)])
        tests = sorted((s for s in streets if s["name"] == "Rue du Test"), key=lambda s: s["points"][0])
        self.assertEqual(len(tests), 2)                                             # two streets of one name, far apart
        self.assertEqual([[n for _, n in s["numbers"]] for s in tests], [[7], [12]])
        self.assertEqual(len(tests[0]["crossing"]), 1)

    @staticmethod
    def _plain(streets) -> list:
        return [dict(st, numbers=list(st["numbers"])) for st in streets]

    def test_packed_roads_give_the_same_streets_and_grid(self):
        # ``Roads`` (arrays, one name's streets at a time) against the list's ``osm_streets``
        # and ``_Roads``: roads in clusters, names that repeat far apart, loops, unnamed
        # roads, names without a key, addresses of both kinds of input
        import random
        rnd = random.Random(7)
        names = ["Rue Nom%d" % i for i in range(40)] + ["rue nom3", "NOM7, RUE", "A", "Ab", None, None, ""]
        roads = []
        for _ in range(60):
            cx, cy = rnd.randrange(-200000, 200000), rnd.randrange(4000000, 4200000)
            p = (cx, cy)
            for _ in range(rnd.randrange(1, 40)):
                q = (p[0] + rnd.randrange(-300, 300), p[1] + rnd.randrange(-300, 300)) if rnd.random() < 0.95 else p
                name = rnd.choice(names)
                roads.append((p, q, 0, (), None if name is None and rnd.random() < 0.5 else {"name": name}))
                if rnd.random() < 0.7:
                    p = q
        ends = [r[0] for r in roads]
        addresses = [((x + rnd.randrange(-200, 200), y + rnd.randrange(-200, 200)), rnd.choice(names[:44]), rnd.randrange(1, 90))
                     for x, y in (rnd.choice(ends) for _ in range(600))]
        want = self._plain(lu.osm_streets(roads, addresses))
        self.assertGreater(sum(1 for st in want if st["numbers"]), 20)
        self.assertGreater(sum(1 for st in want if st["crossing"]), 20)
        packed = lu.Roads(roads[:500])
        packed.extend(roads[500:])
        self.assertEqual(self._plain(packed.streets(addresses)), want)
        self.assertEqual(self._plain(packed.streets(lu.Points(addresses))), want)       # and once more, from arrays
        old, new = lu._Roads(roads), packed.grid()
        asked = 0
        for x, y in ends[::3]:
            for metres in (5.0, 60.0, 400.0):
                p = (x + rnd.randrange(-500, 500), y + rnd.randrange(-500, 500))
                self.assertEqual(new.near(p, metres), old.near(p, metres))
                asked += old.near(p, metres)
        self.assertGreater(asked, 50)
        self.assertEqual(self._plain(lu.Roads().streets([])), [])
        self.assertFalse(lu.Roads().grid().near((0, 0), 60.0))

    def test_pairs_in_order(self):
        from array import array
        import random
        rnd = random.Random(3)
        keys = array("q", [rnd.randrange(-1 << 40, 1 << 40) >> rnd.choice((0, 20)) for _ in range(5000)])
        values = array("I", range(5000))
        k, v = lu._in_order(keys, values, 30)
        self.assertEqual(list(zip(k, v)), sorted(zip(keys, values)))


class CollationTests(unittest.TestCase):
    def test_umlauts_as_two_letters_or_after_z(self):
        k = lu.collation_key
        self.assertLess(k("TRÄGERUV DVUR"), k("TRESNOVA"))             # Luxembourg: Ä as AE
        last = lambda t: k(t, umlauts_last=True)                         # Czechia: Ä, Ö, Ü after Z
        self.assertEqual(sorted(["TRÄGERUV DVUR", "TRESNOVA", "U PISKARNY"], key=last),
                         ["TRESNOVA", "TRÄGERUV DVUR", "U PISKARNY"])
        self.assertEqual(sorted(["BÖHMOVA", "BZENECKA", "BYSTRINOVA", "CACOVICE"], key=last),
                         ["BYSTRINOVA", "BZENECKA", "BÖHMOVA", "CACOVICE"])
        self.assertLess(last("ZVONKOVA"), last("5. KVETNA"))             # digits after letters in both

    def test_the_order_of_the_punctuation(self):
        names = ["A LA CARTE", "A'VEJ", "A, ALLEE", "A-VEJ", "A. C. MEYERS VEJ", "AAVEJ"]
        self.assertEqual(sorted(reversed(names), key=lu.collation_key), names)
        self.assertLess(lu.collation_key("RÜXBÜLLER STRASSE"), lu.collation_key("RØMØVEJ"))      # Germany's only Ø

    def test_the_letters_of_the_nordic_countries(self):
        names = ["VESTERVEJ", "ZENITVEJ", "ÆBLEVEJ", "ØSTERGADE", "ÅVEJ", "ÜBERVEJ", "1. MAJ VEJ"]     # Denmark, Norway
        self.assertEqual(sorted(reversed(names), key=lu.nordic), names)
        self.assertNotEqual(sorted(names, key=lu.collation_key), names)
        names = ["WENNERTS VÄG", "VERKSTADSGATAN", "WESTRUPS VÄG", "VETERINÄRVÄGEN", "YRVÄGEN", "ÅKERVÄGEN", "ÄNGSVÄGEN", "ÖSTERGATAN"]
        self.assertEqual(sorted(reversed(names), key=lu.swedish), names)

    def test_the_count_of_a_letter_index(self):
        def count(key, prefix, *names) -> int:
            lst = lu.PagedList.__new__(lu.PagedList)
            lst.s = SimpleNamespace(key=key)
            self.assertEqual(sorted(names, key=key), list(names))
            return lst._count(prefix, [(n, None, None) for n in names], next(k for k, n in enumerate(names) if n.startswith(prefix)))
        gyor = "SZEL UTCA", "TABOR UTCA", "TUZMADAR UTCA", "ÜTEG UTCA", "UJ ELET UT"
        self.assertEqual(count(lu.collation_key, "T", *gyor), 3)
        budapest = "KOBANYAI UT", "KÖR UTCA", "KOERNER UTCA", "KÖZ UTCA", "KOETT UTCA", "KOFARAGO UTCA", "KUTYA UTCA"
        self.assertEqual([count(lu.collation_key, p, *sorted(budapest, key=lu.collation_key)) for p in ("KO", "KÖ")], [6, 4])
        sweden = "VAGNMAKARGATAN", "WALLINGATAN", "VASAGATAN", "WENDESVÄGEN", "VERKSTADSGATAN", "YMERS VÄG"
        self.assertEqual([count(lu.swedish, p, *sweden) for p in ("V", "W")], [5, 3])

    def test_what_a_letter_leads_to(self):
        """A page where its first name starts one, else the name: and the name for a letter
        without a place of its own, and for a name that is the prefix of the index."""
        class List(lu.PagedList):
            def __init__(self, prefix, *pages):
                self.s, self.indexes = SimpleNamespace(key=lu.collation_key), [prefix]
                self.pages = [SimpleNamespace(type=lu.PAGE, items=[[n] for n in names]) for names in pages]

            def entries(self):
                return [(item[0], page, item) for page in self.pages for item in page.items]

            def _prefix(self, index):
                return index
        lst = List("K", ["JURA", "K", "KABEL"], ["KÄFERHOLZ", "KAISER", "KILIAN"], ["KLOSTER", "LOEWE"])
        (_, count, first, letters), = lst.index_content()
        self.assertEqual((count, first), (6, (lst.pages[0], ["K"])))
        self.assertEqual([(letter, lst.pages.index(page), item and item[0]) for letter, (page, item) in letters],
                         [(b"", 0, "K"), (ord("A"), 0, "KABEL"), (b"\xc4", 1, "KÄFERHOLZ"), (ord("I"), 1, "KILIAN"), (ord("L"), 2, None)])

    def test_a_list_of_names_that_all_begin_alike(self):
        """Two village lists of Sweden: their first index has a prefix. Another name does not go in."""
        lst = lu.PagedList.__new__(lu.PagedList)
        lst.head, lst.indexes, lst._prefix = None, [None], lambda index: "STÖMNE"
        self.assertIsNone(lst.insert("BACKEN", None))

    def test_a_country_has_the_order_of_its_own_lists(self):
        class Commune:
            def __init__(self, *names):
                self.names = [(n,) for n in names]

        class Country:
            key = None

        def chosen(*lists):
            return lu.choose_collation(Country(), [Commune(*names) for names in lists])
        self.assertIs(chosen(["MÜHLE", "MUHR"], ["ALLEE", "ZOLL"]), lu.collation_key)
        self.assertEqual(chosen(["MUZEJNI", "MÜHLOVA"], ["ALEJ", "ZELENA"]).keywords, {"umlauts_last": True})
        self.assertIs(chosen(["VANGEN", "ÆBLEVEJ", "ØSTERGADE", "ÅVEJ", "ÜBERVEJ"], ["VEJEN", "WAIS"]), lu.nordic)
        self.assertIs(chosen(["WENNERTS VÄG", "VERKSTADSGATAN", "ÅKERVÄGEN", "ÄNGSVÄGEN"], ["ASPVÄGEN", "ÅVÄGEN"]), lu.swedish)
        # the Netherlands and Belgium: RÖNTGENSTRAAT stands behind RUYTERSHOVEWEG
        self.assertEqual(chosen(["ROZENSTRAAT", "RUYTERSHOVEWEG", "RÖNTGENSTRAAT"], ["AAKSTRAAT"]).keywords, {"umlauts_last": True})
        # a list out of order by every rule does not make another country's rule its own
        self.assertIs(chosen(*[["AVENUE", "RUE"]] * 9, ["RUE", "AVENUE"]), lu.collation_key)


class GroupTests(unittest.TestCase):
    """The records of a group (type 6)."""

    def setUp(self):
        self.streets = [Record(lu.STREET, entry=e) for e in (1, 2, 6, 7)]
        self.behind = Record(lu.GROUP, [Field(69, 0, 2), Field(87, 0, Ref(5, 6))], entry=5)
        self.named = Record(lu.GROUP, [Field(69, 0, 2)], [[Field(87, 0, Ref(5, 1))], [Field(87, 0, Ref(5, 7))]], entry=8)
        records = [*self.streets[:2], self.behind, *self.streets[2:], self.named, Record(lu.STREET, entry=11)]
        s = self.session = lu.Session.__new__(lu.Session)
        s.first = s.last = 5
        s.blocks, s.where, s.holder = {5: SimpleNamespace(records=records)}, {id(r): 5 for r in records}, {}
        s.old = lu._Entries()
        s.old.add(5, records)

    def test_without_items_the_records_behind_it(self):
        self.assertEqual([r.entry for r in self.session.members(self.behind)], [6, 7])

    def test_with_items_the_records_they_name(self):
        self.assertEqual([r.entry for r in self.session.members(self.named)], [1, 7])      # not 11, another name's

    def test_what_a_name_leads_to(self):
        commune = lu.Commune.__new__(lu.Commune)
        commune.s = self.session
        self.assertEqual([r.entry for r in commune._records(Ref(5, 5))], [6, 7])
        self.assertEqual([r.entry for r in commune._records(Ref(5, 8))], [1, 7])

    def test_what_the_unit_looks_through_together(self):
        """The records of a street or a group, but of a name-level set one item's."""
        commune = lu.Commune.__new__(lu.Commune)
        commune.s = s = self.session
        village = Record(lu.SET, [], [[Field(60, 2, Ref(5, 5))], [Field(60, 2, Ref(5, 1))]], entry=12)
        s.old.add(5, [village])
        s.where[id(village)] = 5
        together = lambda e: [[r.entry for r in some] for some in commune.asked(Ref(5, e))]
        self.assertEqual((together(1), together(8), together(12)), ([[1]], [[1, 7]], [[6, 7], [1]]))
        self.assertEqual(commune.asked(None), [])

    def test_a_village_entered_by_its_own_name(self):
        """The commune's name leads to a group; the villages' own lists to one record of it, or to all."""
        commune = lu.Commune.__new__(lu.Commune)
        commune.s, commune.names = self.session, [("RUE DE LA GARE", None, [Field(60, 2, Ref(5, 5))], None)]
        page = SimpleNamespace(items=[[Field(60, 2, Ref(5, 7))], [Field(60, 2, Ref(5, 5))]])
        villages = SimpleNamespace(pages=[page], text=lambda page, k: "RUE DE LA GARE")
        commune.localities = [(None, None), (None, villages)]
        self.assertEqual([[r.entry for r in some] for some in commune.by_name()[normalize_name("RUE DE LA GARE")]], [[6, 7], [7]])


LIT = "ED722a.LIT"
DIRECTORY_END = 0x1FF8 + 44401 * 6


class _EntryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.support import member, member_range, require_iso
        from ntg1.lit import LitFile
        from ntg1.lit_country import default_index_cache
        require_iso()
        head = member_range(LIT, 0, DIRECTORY_END)

        def read(off, n):
            return head[off:off + n] if off + n <= len(head) else member_range(LIT, off, n)
        cls.lit = LitFile(read, member(LIT).size)
        cache = default_index_cache(cls.lit)
        if not os.path.exists(cache):
            raise unittest.SkipTest("the LIT's reverse index is not cached (lit_country.incoming_index)")
        with open(cache, "rb") as f:
            cls.incoming = pickle.load(f)


class BigCityListTests(_EntryTests):
    """The street lists of Riga and Tallinn, whose letter indexes have what Luxembourg's
    have not: an index several letters longer than the one that leads to it, and names with
    Ä among those with A."""

    def country(self, code: str, lit=None) -> tuple:
        """(session, its communes, the one with the longest street list)"""
        s = lu.Session(lit or self.lit, *lu.country_blocks(self.lit, code))
        found = lu.communes(s)
        return s, found, max(found, key=lambda c: len(c.names))

    def new_streets(self, code: str, *names, city=None, **more) -> tuple:
        """The country with new streets of these names in the middle of a commune, by default
        its biggest city: (the update's report, the session after it, its communes, the one
        with the longest list)."""
        s, _, longest = self.country(code)
        city = city or longest
        s = city.s
        places = [s.native(r, r.get(34)) for n in city.names for r in n[3]]
        middle = [sorted(p[k] for p in places)[len(places) // 2] for k in (0, 1)]
        x, y = min(places, key=lambda p: lu.distance_m(p, middle))
        roads = [((x + 20, y + 3 * k), (x + 60, y + 3 * k), 0, (), {"name": name}) for k, name in enumerate(names)]
        first, last = lu.country_blocks(self.lit, code)
        report = {}
        blocks = lu.update_streets(self.lit, first, last, roads, [], self.incoming, report, **more)
        lu.check_update(self.lit, first, last, blocks, report["renumbered"])
        return (report, *self.country(code, lu.Patched(self.lit, blocks)))

    def leads(self, lst, text: str) -> tuple:
        """What the letters of a name lead to, as the unit walks them: (the indexes'
        prefixes, the places in the list that it then looks at: whole pages, until it has
        50 names from the letter's first one)."""
        entries, way, ix = lst.entries(), [], lst.head
        while True:
            p = lst._prefix(ix)
            way.append(p)
            self.assertTrue(text.startswith(p), (text, way))
            letter = text[len(p):len(p) + 1]
            code = ord(letter) if "" < letter < "\x80" else letter.encode("latin-1")
            record, item = lst.s.hit(next(ix.get(60, item=i) for i in range(len(ix.items)) if ix.get(83, item=i) == code))
            if record.type != lu.INDEX:
                spot = record.items[0] if item is None else item
                start = next(k for k, e in enumerate(entries) if e[2] is spot)
                ends = itertools.accumulate(len(p.items) for p in lst.pages)
                return way, range(start, next((n for n in ends if n - start >= 50), len(entries)))
            ix = record

    def test_every_list_follows_the_rules(self):
        for code, lists, names, longest in (("LV", 561, 10321, 1814), ("EE", 206, 6627, 1581)):
            _, found, city = self.country(code)
            self.assertEqual((len(found), sum(len(c.names) for c in found), len(city.names)), (lists, names, longest))
            self.assertTrue(all(c.usable for c in found))
            for lst in [c.streets for c in found] + [x[1] for c in found for x in c.localities if x[1] is not None]:
                keys = lst._keys()
                self.assertEqual(keys, sorted(keys))
        way, _ = self.leads(self.country("LV")[2].streets, "DARZINU IELA")
        self.assertEqual(way, ["", "D", "DA", "DAR", "DARZ", "DARZINU "])

    def test_new_streets_of_a_big_city(self):
        """Riga: a name that goes on as the others of its index do, and one that parts from
        them before the index's prefix ends, so that the 64 names with DARZI need another
        index, in front of that one; and 128 names with a letter that had none, 64 with QUA
        and 64 with QUB. All names are found by their letters."""
        many = ["Qu%s%s%s iela" % (a, b, c) for a in "ab" for b in "aeiourst" for c in "bdfgklmn"]
        report, _, _, city = self.new_streets("LV", "Dārziņu 990. līnija", "Dārziedu iela", "Abavas otrā iela", *many)
        self.assertEqual((report["added"], report["lists_not_usable"]), (131, 0))
        self.assertTrue(city.usable)
        lst = city.streets
        texts = [text for text, _, _ in lst.entries()]
        self.assertEqual(len(texts), 1814 + 131)
        for text in ("DARZINU 990. LINIJA", "DARZIEDU IELA", "ABAVAS OTRA IELA", "QUBTN IELA"):
            self.assertIn(text, texts)
        self.assertEqual(report["letter_indexes_added"], 4)
        self.assertEqual(self.leads(lst, "DARZINU IELA")[0], ["", "D", "DA", "DAR", "DARZ", "DARZI", "DARZINU "])
        self.assertEqual(self.leads(lst, "QUBTN IELA")[0], ["", "QU", "QUB"])
        order = [lst._prefix(ix) for ix in lst.indexes]                 # as their records stand
        self.assertFalse([(p, q) for k, p in enumerate(order) for q in order[k + 1:] if p != q and p.startswith(q)])
        for k, text in enumerate(texts):
            way, places = self.leads(lst, text)
            self.assertIn(k, places, (text, way))

    def test_no_room_for_an_index(self):
        """The block of Riga's index DARZINU may grow by 316 bytes: DARZIEDU IELA gets in, but not
        the index that DARZI needs then. The report says so."""
        s, _, city = self.country("LV")
        index = next(ix for ix in city.streets.indexes if city.streets._prefix(ix) == "DARZINU ")
        block = s.where[id(index)]
        report, *_ = self.new_streets("LV", "Dārziedu iela", budgets={block: s.sizes[block] + 316})
        self.assertEqual([report.get(k, 0) for k in ("added", "letter_indexes_added", "letters_without_their_index")], [1, 0, 1])

    def test_a_postcode_leads_to_the_whole_list(self):
        """Latvia: the one postcode of a commune leads to its street list. A list that outgrows
        its page starts with a letter index from then on."""
        def postcodes(s, found) -> list:
            lists = {id(r): c.streets for c in found for r in c.streets.indexes + c.streets.pages}
            refs = [it[-1].value for b in s.blocks.values() for r in b.records if r.type == lu.PAGE for it in r.items]
            refs += [r.get(54, 7) for b in s.blocks.values() for r in b.records if r.type == 4]
            return [(r, lists[id(r)]) for r, item in (s.hit(ref) for ref in refs if ref and s.inside(ref))
                    if item is None and id(r) in lists]
        s, found, _ = self.country("LV")
        before = postcodes(s, found)
        self.assertTrue(all(r is lst.head for r, lst in before))
        page, lst = max((x for x in before if x[0].type == lu.PAGE), key=lambda x: len(x[0].items))
        city = next(c for c in found if c.streets is lst)
        names = ["%s%s iela" % (a, b * 3) for a in "ABCDEFGHIJKLMNOPRSTUVZ" for b in "ao"]
        with unittest.mock.patch.dict(os.environ, NTG1_FINISH="both"):  # both ways of finishing a session
            report, _, after, city = self.new_streets("LV", *names, city=city)
        self.assertGreater(len(page.items) + report["added"], 50)
        self.assertEqual(report["letter_indexes_added"], 1)
        leads = postcodes(after[0].s, after)
        self.assertEqual(len(leads), len(before))
        self.assertTrue(all(r is lst.head for r, lst in leads))
        self.assertGreater(sum(r.type == lu.INDEX for r, _ in leads), sum(r.type == lu.INDEX for r, _ in before))

    def test_a_list_with_another_index_is_let_be(self):
        s, _, city = self.country("LV")
        next(f for f in city.streets.indexes[1].fields if f.id == 101).value += 1
        found = lu.communes(s, lu.nordic)
        self.assertIs(s.key, lu.nordic)
        self.assertEqual([len(c.names) for c in found if not c.usable], [1814])

    def test_names_with_an_umlaut_among_the_others(self):
        """Tallinn: Ä is AE in the order, and the index of A counts its names."""
        _, _, city = self.country("EE")
        index = next(ix for ix in city.streets.indexes if city.streets._prefix(ix) == "A")
        texts = [text for text, _, _ in city.streets.entries()]
        self.assertEqual(index.get(101), 72)
        self.assertEqual((sum(t[0] == "A" for t in texts), sum(t[0] == "Ä" for t in texts)), (67, 5))
        report, _, _, city = self.new_streets("EE", "Ääretu tee")
        self.assertEqual(report["added"], 1)
        self.assertTrue(city.usable)
        index = next(ix for ix in city.streets.indexes if city.streets._prefix(ix) == "A")
        self.assertEqual(index.get(101), 73)

    def test_a_new_street_beside_one_that_a_village_list_has_twice(self):
        """Estonia: MUUGA TEE and NARVA MAANTEE lead to one record. The new name goes in once."""
        s, found, _ = self.country("EE")
        c, loc, record = next((c, loc, r) for c in found for loc, lst in c.localities if lst is not None
                              for r, n in Counter(id(r) for _, _, item in lst.entries() for r in c._records(item[0].value)).items()
                              if n > 1 for r in [next(x for name in c.names for x in name[3] if id(x) == r)])
        x, y = s.native(record, record.get(34))
        first, last = lu.country_blocks(self.lit, "EE")
        report = {}
        blocks = lu.update_streets(self.lit, first, last, [((x + 6, y), (x + 60, y), 0, (), {"name": "Zuzu tee"})], [], self.incoming, report)
        _, after, _ = self.country("EE", lu.Patched(self.lit, blocks))
        lists = [[text for text, _, _ in lst.entries()] for c in after for _, lst in c.localities if lst is not None]
        self.assertEqual({texts.count("ZUZU TEE") for texts in lists}, {0, 1})

    def test_a_village_list_that_is_full(self):
        """A locality's street list is one set of up to 50. A full one gets a letter index."""
        s, found, _ = self.country("LV")
        count = lambda lst: len(lst.pages[0].items)
        c, loc, lst = max(((c, loc, lst) for c in found for loc, lst in c.localities if lst is not None and not lst.indexes),
                          key=lambda x: count(x[2]))
        had, more = count(lst), 60 - count(lst)
        record = s.hit(lst.pages[0].items[0][0].value)[0]
        x, y = s.native(record, record.get(34))
        roads = [((x + 20, y + 3 * k), (x + 60, y + 3 * k), 0, (), {"name": "%s%s iela" % (chr(65 + k % 24), "abc"[k // 24] * 3)})
                 for k in range(more)]
        first, last = lu.country_blocks(self.lit, "LV")
        report = {}
        blocks = lu.update_streets(self.lit, first, last, roads, [], self.incoming, report)
        lu.check_update(self.lit, first, last, blocks, report["renumbered"])
        self.assertEqual((report["added"], report["added_to_locality"]), (more, more))
        self.assertNotIn("locality_set_full", report)
        _, after, _ = self.country("LV", lu.Patched(self.lit, blocks))
        long = [lst for c in after for _, lst in c.localities if lst is not None and lst.indexes]
        self.assertEqual([(lst.kind, len(lst.entries())) for lst in long], [(lu.SET, had + more)])
        self.assertTrue(long[0].index_matches())
        self.assertEqual(report["letter_indexes_added"], 1)
        # the check sees a village's list whose index was not written
        write = lu.PagedList.write_indexes
        with unittest.mock.patch.object(lu.PagedList, "write_indexes", lambda lst: None if lst.kind == lu.SET else write(lst)):
            blocks = lu.update_streets(self.lit, first, last, roads, [], self.incoming, report)
        for check in (lu.check_update, lu.check_update_together):
            with self.assertRaisesRegex(LitError, "a village's street list can no longer be read"):
                check(self.lit, first, last, blocks, report["renumbered"])


class LuxembourgEntryTests(_EntryTests):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.first, cls.last = lu.country_blocks(cls.lit, "LUXEMBOURG")

    def test_the_country_as_it_is(self):
        self.assertEqual((self.first, self.last), (12867, 12890))
        s = lu.Session(self.lit, self.first, self.last)
        found = lu.communes(s)
        self.assertEqual(len(found), 106)
        self.assertTrue(all(c.usable for c in found))                   # every list follows the rules this module writes
        self.assertEqual(sum(len(c.names) for c in found), 7846)
        self.assertEqual(sum(1 for c in found for _, lst in c.localities if lst is not None), 413)
        for c in found:
            keys = [lu.collation_key(n[0]) for n in c.names]
            self.assertEqual(keys, sorted(keys))
        self.assertIs(lu.choose_collation(s, found), lu.collation_key)
        self.assertEqual(lu.update_streets(self.lit, self.first, self.last, [], [], self.incoming), {})

    def test_every_street_record_belongs_to_a_name(self):
        """With the groups that have items read as the records behind them, 106 records
        belonged to no name and 281 to two of their commune."""
        s = lu.Session(self.lit, self.first, self.last)
        records = [r for b in s.blocks.values() for r in b.records]
        groups = [r for r in records if r.type == lu.GROUP]
        self.assertEqual((sum(1 for r in groups if r.items), sum(1 for r in groups if not r.items)), (345, 931))
        self.assertTrue(all(len(s.members(r)) == r.get(69) for r in groups))
        names = Counter((id(c), id(r)) for c in lu.communes(s) for n in c.names for r in {id(r): r for r in n[3]}.values())
        named = {r for _, r in names}
        self.assertEqual([r.entry for r in records if r.type == lu.STREET and id(r) not in named], [])
        self.assertEqual(sum(1 for n in names.values() if n > 1), 21)           # streets with two names

    def test_a_new_street_and_new_house_numbers(self):
        s = lu.Session(self.lit, self.first, self.last)
        commune = next(c for c in lu.communes(s) if s.name_text(*s.hit(c.record.get(102))) == "BECH")
        text, _, _, records = next(n for n in commune.names if n[3] and lu._numbers(n[3][0]))
        x, y = s.native(records[0], records[0].get(34))
        had = lu._numbers(records[0])
        missing = next(n for n in range(1, 400) if n not in had)
        roads = [((x + 300, y + 300), (x + 500, y + 300), 0, (), {"name": "Rue de l'Essai NTG"}),
                 ((x - 30, y), (x + 30, y), 0, (), {"name": text.title()})]
        addresses = [((x + 400, y + 320), "Rue de l'Essai NTG", 7), ((x + 410, y + 280), "Rue de l'Essai NTG", 8),
                     ((x, y + 15), text.title(), missing)]
        report = {}
        blocks = lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, report)
        self.assertEqual((report["added"], report["matched"], report["numbers_added"]), (1, 1, 1))
        self.assertGreater(report["blocks_outside_changed"], 5)         # blocks that point into the renumbered ones
        check = lu.check_update(self.lit, self.first, self.last, blocks, report["renumbered"])
        self.assertEqual(check["names"], 7847)
        self.assertEqual(check, lu.check_update_together(self.lit, self.first, self.last, blocks, report["renumbered"]))
        after = lu.Session(lu.Patched(self.lit, blocks), self.first, self.last)
        bech = next(c for c in lu.communes(after) if after.name_text(*after.hit(c.record.get(102))) == "BECH")
        new = next(n for n in bech.names if n[0] == "ESSAI NTG, RUE DE L")
        self.assertEqual(lu._numbers(new[3][0]), {7, 8})
        px, py = after.native(new[3][0], new[3][0].get(34))
        self.assertLess(abs(px - (x + 400)) + abs(py - (y + 300)), 150)
        old = next(n for n in bech.names if n[0] == text)
        self.assertIn(missing, lu._numbers(old[3][0]))

    def numbers_after(self, text, roads, addresses):
        report = {}
        blocks = lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, report)
        after = lu.Session(lu.Patched(self.lit, blocks), self.first, self.last)
        return report, after, [c.asked(n[2][-1].value) for c in lu.communes(after) for n in c.names if n[0] == text]

    def beside(self, kind: int, records: int) -> tuple:
        """A name of a commune's list that leads to a record of this ``kind`` and has so many
        street records, and two places of the commune at other streets, more than 1 km from
        those records and from each other: (name, [positions of the records], [two places])."""
        s = lu.Session(self.lit, self.first, self.last)
        at = lambda r: s.native(r, r.get(34))
        for c in lu.communes(s):
            every = [at(r) for n in c.names for r in n[3]]
            for text, _, item, some in c.names:
                if len(some) != records or s.hit(item[-1].value)[0].type != kind or not all(lu._numbers(r) for r in some):
                    continue
                same = [at(r) for d in lu.communes(s) for n in d.names if n[0] == text for r in n[3]]
                far = [p for p in every if all(distance_m(p, q) > 1000 for q in same)]
                pair = next(((p, q) for p in far for q in far if distance_m(p, q) > 1000), None)
                if pair:
                    return text, [at(r) for r in some], pair
        self.fail("no such name")

    def second(self, text: str, *streets) -> tuple:
        """The country with these streets of the name, each (its place, house numbers): (the
        report, [[(position, numbers) of the records looked through together]])."""
        name = text.title()
        roads = [((x - 40, y), (x + 40, y), 0, (), {"name": name}) for (x, y), _ in streets]
        addresses = [((x - 30 + 4 * k, y + 8), name, n) for (x, y), numbers in streets for k, n in enumerate(numbers)]
        report = {}
        blocks = lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, report)
        self.assertEqual(lu.check_update(self.lit, self.first, self.last, blocks, report["renumbered"]),
                         lu.check_update_together(self.lit, self.first, self.last, blocks, report["renumbered"]))
        self.after = after = lu.Session(lu.Patched(self.lit, blocks), self.first, self.last)
        return report, [[(after.native(r, r.get(34)), lu._numbers(r)) for r in some] for c in lu.communes(after)
                        for n in c.names if n[0] == text for some in c.asked(n[2][-1].value)]

    def test_a_street_of_the_name_in_another_village(self):
        """It gets a record behind the one of its name, and the name leads to both: with the
        numbers that OSM does not have in the first village."""
        for kind, count in ((lu.STREET, 1), (lu.GROUP, 2)):
            text, places, (one, two) = self.beside(kind, count)
            report, found = self.second(text, (places[0], [901, 903]), (one, [901, 905, 907]), (two, [905, 909]))
            self.assertEqual((report["matched"], report["added_beside_their_name"]), (1, 2))
            some = next(x for x in found if len(x) == count + 2)
            self.assertLessEqual({901, 903}, set().union(*(numbers for _, numbers in some[:count])))
            self.assertEqual([numbers for _, numbers in some[count:]], [{905, 907}, {909}])
            for (at, _), place in zip(some[count:], (one, two)):
                self.assertLess(distance_m(at, place), 60)

    def test_a_street_of_the_name_in_a_village_with_a_list_of_its_own(self):
        """There the name leads to a record with all its numbers, also those that the first
        village has, and also when it has no other. The village did not have the name."""
        s = lu.Session(self.lit, self.first, self.last)
        at = lambda r: s.native(r, r.get(34))
        found, places = lu.communes(s), {}
        for c in found:
            for name, _, _, some in c.names:
                places.setdefault(name, []).extend(map(at, some))

        def of_villages(session, communes, name) -> list:
            return [[lu._numbers(r) for r in c._records(item[0].value)] for c in communes for _, lst in c.localities
                    if lst is not None for text, _, item in lst.entries() if text == name]
        villages = ((c, at(r)) for c in found for _, lst in c.localities if lst is not None
                    for r in c._records(lst.pages[0].items[0][0].value))
        text, first, village = next(
            (name, at(some[0]), p) for c, p in villages for name, _, item, some in c.names
            if len(some) == 1 and s.hit(item[-1].value)[0].type == lu.STREET and lu._numbers(some[0])
            and all(distance_m(p, q) > 1000 for q in places[name]))
        had = of_villages(s, found, text)
        for numbers, own, added in (([901, 905], [{905}], 1), ([901], [], 0)):
            report, asked = self.second(text, (first, [901, 903]), (village, numbers))
            self.assertEqual((report.get("added_beside_their_name", 0), report["added_to_its_village_only"]), (added, 1))
            self.assertEqual([more for _, more in next(x for x in asked if x[0][1] >= {901, 903})[1:]], own)
            after = self.after
            self.assertEqual([x for x in of_villages(after, lu.communes(after), text) if x == [set(numbers)]], [[set(numbers)]])
            self.assertEqual(len(of_villages(after, lu.communes(after), text)), len(had) + 1)

    def test_lists_that_lead_to_the_group_of_a_name_keep_their_streets(self):
        """The street list of a village or a postcode can lead to the same group as the name in
        the commune's list. It does not get the street of the other village."""
        s = lu.Session(self.lit, self.first, self.last)
        found, sets, places = lu.communes(s), s.from_sets(), {}
        for c in found:
            for name, _, _, some in c.names:
                places.setdefault(name, []).extend(s.native(r, r.get(34)) for r in some)
        villages = {id(p) for c in found for _, lst in c.localities if lst is not None for p in lst.pages}
        where = lambda session, group: [session.native(r, r.get(34)) for r in session.members(group)]
        for kind in (True, False):              # a group that a village's list leads to, and one that only postcodes do
            text, group, far = next(
                (name, group, p) for c in found for name, _, item, some in c.names for group in [s.hit(item[-1].value)[0]]
                if group.type == lu.GROUP and not group.items and any(id(r) in villages for r, _ in sets.get(id(group), ())) == kind
                and id(group) in sets for n in c.names for r in n[3] for p in [s.native(r, r.get(34))]
                if all(distance_m(p, q) > 1000 for q in places[name]))
            had, lists = where(s, group), len(sets[id(group)])
            report, asked = self.second(text, (far, [901]))
            self.assertEqual(report["added_beside_their_name"], 1)
            now = self.after
            theirs = [g for g in (now.hit(refs[0][1].value)[0] for refs in now.from_sets().values()) if where(now, g) == had]
            self.assertEqual([(g.get(69), len(g.items), len(now.from_sets()[id(g)])) for g in theirs], [(len(had), len(had), lists)])
            self.assertIn([*had, 901], [[*(p for p, _ in some[:-1]), max(some[-1][1])] for some in asked])

    def test_the_box_of_the_commune_reaches_the_second_street(self):
        """Also where it is only in the list of its village, 300 m outside the commune's box."""
        s = lu.Session(self.lit, self.first, self.last)
        at = lambda r: s.native(r, r.get(34))
        found = lu.communes(s)
        every = [at(r) for c in found for n in c.names for r in n[3]]

        def outside():
            for c in found:
                low, high = (s.native(c.record, c.record.get(k)) for k in (62, 61))
                for name, _, _, some in c.names:
                    for r in some:
                        x, y = at(r)
                        for p in ((low[0] - 300, y), (high[0] + 300, y), (x, low[1] - 300), (x, high[1] + 300)):
                            if c.sets_of.get(id(r)) and distance_m(p, (x, y)) < 1400 and min(every, key=lambda q: distance_m(p, q)) == (x, y):
                                yield c, p
        c, place = next(outside())
        inside = {text for _, lst in c.localities if lst is not None for text, _, _ in lst.entries()}
        text, first = next((name, at(some[0])) for name, _, item, some in c.names if len(some) == 1 and name not in inside
                           and s.hit(item[-1].value)[0].type == lu.STREET and distance_m(at(some[0]), place) > 1500)
        report, _ = self.second(text, (first, [901]), (place, [901]))
        self.assertEqual((report.get("added_beside_their_name", 0), report["added_to_its_village_only"]), (0, 1))
        now = self.after
        boxes = [[now.native(d.record, d.record.get(k)) for k in (62, 61)] for d in lu.communes(now) if d.names[0][0] == c.names[0][0]]
        self.assertTrue(any(low[0] <= place[0] + 40 and low[1] <= place[1] and place[0] - 40 <= high[0] and place[1] <= high[1]
                            for low, high in boxes))

    def test_a_street_of_the_name_where_osm_lacks_the_first_one(self):
        """The numbers that the disc has in the first village stay with it: the ranges of both
        records together lead there."""
        text, places, (one, _) = self.beside(lu.STREET, 1)
        s = lu.Session(self.lit, self.first, self.last)
        record = next(n[3][0] for c in lu.communes(s) for n in c.names
                      if n[0] == text and len(n[3]) == 1 and s.native(n[3][0], n[3][0].get(34)) == places[0])
        theirs = sorted(lu._numbers(record))[:2]
        report, found = self.second(text, (one, [*theirs, 905]))
        self.assertEqual((report.get("matched", 0), report["added_beside_their_name"]), (0, 1))
        some = next(x for x in found if x[0][0] == places[0])
        self.assertEqual([numbers for _, numbers in some[1:]], [{905}])
        ranges = [[(n, n, 1) for n in sorted(numbers)] for _, numbers in some]
        self.assertEqual([answering_range(ranges, n)[1] for n in (*theirs, 905)], [[0], [0], [1]])

    def test_another_name_of_the_same_key(self):
        """``normalize_name`` leaves out words of two letters. A new Um Treppchen is not AM
        TREPPCHEN of another village; where the list has both, it goes behind its own name."""
        s = lu.Session(self.lit, self.first, self.last)
        at, found = lambda r: s.native(r, r.get(34)), lu.communes(s)
        every = lambda text: [at(r) for c in found for n in c.names if n[0] == text for r in n[3]]

        def far(c, *texts):
            """A place of the commune more than 1 km from every street of these names."""
            spots = [p for text in texts for p in every(text)]
            return next((p for n in c.names for r in n[3] for p in [at(r)] if all(distance_m(p, q) > 1000 for q in spots)), None)
        one, other, place = next(
            (text, name, p) for c in found for text, _, item, some in c.names if len(some) == 1 and text.startswith("AM ")
            and s.hit(item[-1].value)[0].type == lu.STREET for name in ["UM" + text[2:]] if name not in {n[0] for n in c.names}
            for p in [far(c, text, name)] if p)
        report, _ = self.second(other, (place, [901]))
        self.assertEqual((report.get("added_beside_their_name", 0), report["new_same_name_elsewhere_in_commune"]), (0, 1))
        self.assertFalse(any(901 in lu._numbers(r) for c in lu.communes(self.after) for n in c.names if n[0] == one for r in n[3]))
        pairs = ((c, n, m) for c in found for n in c.names for m in c.names if n[0] < m[0] and len(n[3]) == len(m[3]) == 1
                 and normalize_name(n[0]) == normalize_name(m[0]) and lu._words(n[0]) != lu._words(m[0])
                 and all(s.hit(x[2][-1].value)[0].type == lu.STREET for x in (n, m)))
        first, second, place = next((n[0], m[0], p) for c, n, m in pairs for p in [far(c, n[0], m[0])] if p)
        for name in (first, second):
            report, _ = self.second(name, (place, [901]))
            self.assertEqual(report["added_beside_their_name"], 1)
            self.assertEqual({n[0] for c in lu.communes(self.after) for n in c.names for r in n[3] if 901 in lu._numbers(r)}, {name})

    def test_a_number_that_only_the_neighbour_s_list_has(self):
        """A street of two communes has a record in the list of each. A number that OSM has there
        beside the other commune's is not in this one's, so the second street keeps it."""
        s = lu.Session(self.lit, self.first, self.last)
        at, lists = lambda r: s.native(r, r.get(34)), {}
        for c in lu.communes(s):
            for text, _, item, some in c.names:
                if len(some) == 1 and s.hit(item[-1].value)[0].type == lu.STREET:
                    lists.setdefault(text, []).append((c, at(some[0])))
        text, here, there, place = next(
            (text, p, q, far) for text, two in lists.items() if len(two) == 2 for (c, p), (_, q) in (two, two[::-1])
            if 100 < distance_m(p, q) < 700 for n in c.names for r in n[3] for far in [at(r)] if min(distance_m(far, p), distance_m(far, q)) > 1000)
        name, report = text.title(), {}
        roads = [(here, there, 0, (), {"name": name}), ((place[0] - 40, place[1]), (place[0] + 40, place[1]), 0, (), {"name": name})]
        addresses = [(here, name, 903), (there, name, 901), (place, name, 901), (place, name, 903), (place, name, 905)]
        blocks = lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, report)
        self.assertEqual((report["matched"], report["added_beside_their_name"]), (1, 1))
        after = lu.Session(lu.Patched(self.lit, blocks), self.first, self.last)
        numbers = [[lu._numbers(r) & {901, 903, 905} for r in n[3]] for c in lu.communes(after) for n in c.names if n[0] == text]
        self.assertEqual(sorted(numbers, key=len), [[{901}], [{903}, {901, 905}]])

    def test_a_street_of_the_name_that_adds_no_number(self):
        text, places, (one, _) = self.beside(lu.STREET, 1)
        for numbers in ([], [901]):
            report, found = self.second(text, (places[0], [901, 903]), (one, numbers))
            self.assertEqual((report.get("added_beside_their_name", 0), report["new_same_name_elsewhere_in_commune"]), (0, 1))
            self.assertTrue(all(len(x) == 1 for x in found))

    def test_a_name_of_which_the_unit_asks_the_place_first(self):
        """A name-level set stays as it is."""
        text, _, (one, _) = self.beside(lu.SET, 2)
        report, found = self.second(text, (one, [901]))
        self.assertNotIn("added_beside_their_name", report)
        self.assertFalse(any(901 in numbers for some in found for _, numbers in some))

    def test_a_new_street_with_a_long_road(self):
        """23 houses along one link of 600 m: the unit takes a number of their range to house 1."""
        s = lu.Session(self.lit, self.first, self.last)
        commune = next(c for c in lu.communes(s) if s.name_text(*s.hit(c.record.get(102))) == "BECH")
        record = next(n for n in commune.names if n[3])[3][0]
        x, y = s.native(record, record.get(34))
        roads = [((x + 300, y + 300), (x + 900, y + 300), 0, (), {"name": "Rue de l'Essai NTG"})]
        addresses = [((x + 300 + 13 * n, y + 310), "Rue de l'Essai NTG", n) for n in range(1, 47, 2)]
        report, after, found = self.numbers_after("ESSAI NTG, RUE DE L", roads, addresses)
        ranges = [house_numbers(found[0][0][0].get(52, 10))]
        self.assertEqual((report["added"], ranges[0][0]), (1, (1, 45, 2)))
        self.assertEqual([answering_range(ranges, n) for n in (5, 45)], [(1, [0]), (45, [0])])

    def test_a_number_the_next_village_has(self):
        """A name in two villages: the unit asks for the village first, so what the record of
        one has is no use to the other."""
        s = lu.Session(self.lit, self.first, self.last)
        single = lambda some: len(some) == 1 and lu._numbers(some[0])
        text, (a,), (b,) = next((n[0], one, two) for c in lu.communes(s) for n in c.names for lists in [c.asked(n[2][-1].value)]
                                if len(lists) > 1 for one, two in [lists[:2]] if single(one) and single(two) and one[0] is not two[0]
                                and lu._numbers(two[0]) - lu._numbers(one[0]) and max(lu._numbers(one[0])) < 1000)
        (ax, ay), (bx, by) = (s.native(r, r.get(34)) for r in (a, b))
        number = min(lu._numbers(b) - lu._numbers(a))
        roads = [((ax, ay), (bx, by), 0, (), {"name": text.title()})]           # a road past both records
        report, after, found = self.numbers_after(text, roads, [((ax, ay + 10), text.title(), number)])
        self.assertEqual(report["numbers_added"], 1)
        self.assertTrue(any(after.native(r, r.get(34)) == (ax, ay) and number in lu._numbers(r)
                            for lists in found for some in lists for r in some))

    def test_both_pieces_of_a_street_give_their_numbers(self):
        s = lu.Session(self.lit, self.first, self.last)
        commune = next(c for c in lu.communes(s) if s.name_text(*s.hit(c.record.get(102))) == "BECH")
        text, _, _, (record, *_) = next(n for n in commune.names if n[3] and lu._numbers(n[3][0]))
        x, y = s.native(record, record.get(34))
        name = text.title()                                                     # two pieces, 340 m from each other
        roads = [((x - 260, y), (x - 170, y), 0, (), {"name": name}), ((x + 170, y), (x + 260, y), 0, (), {"name": name})]
        report, after, found = self.numbers_after(text, roads, [((x - 210, y + 10), name, 1001), ((x + 210, y + 10), name, 1003)])
        self.assertEqual((report["matched"], report["numbers_added"]), (2, 2))
        self.assertTrue(any({1001, 1003} <= lu._numbers(r) for lists in found for some in lists for r in some))

    def test_more_numbers_than_a_byte_counts(self):
        """V19 has records with up to 3,330 items; the range of a number alone is one."""
        s = lu.Session(self.lit, self.first, self.last)
        commune = next(c for c in lu.communes(s) if s.name_text(*s.hit(c.record.get(102))) == "BECH")
        text, _, _, (record, *_) = next(n for n in commune.names if n[3] and lu._numbers(n[3][0]))
        x, y = s.native(record, record.get(34))
        had, numbers = house_numbers(record.get(52, 10)), range(1001, 2201, 4)
        report, after, found = self.numbers_after(text, [((x - 40, y), (x + 40, y), 0, (), {"name": text.title()})],
                                                  [((x + n % 60 - 30, y + 10), text.title(), n) for n in numbers])
        self.assertEqual((report["numbers_added"], report.get("numbers_not_added", 0)), (300, 0))
        self.assertIn(had + [(n, n, 1) for n in numbers], [house_numbers(r.get(52, 10)) for lists in found for some in lists for r in some])

    def test_house_numbers_in_a_range_per_side_of_a_link(self):
        """A record of the disc whose ranges one run could hold two of, on a street of three
        links: what OSM adds is a range per link side, and the disc's ranges stay."""
        s = lu.Session(self.lit, self.first, self.last)
        items = lambda hn: [tuple((f.id, f.value) for f in item) for item in hn.items]
        found = ((c, n) for c in lu.communes(s) for n in c.names if len(n[3]) == 1 and lu._numbers(n[3][0]))
        _, (text, _, _, (record,)) = next((c, n) for c, n in found
                                          if len(house_struct(lu._numbers(n[3][0])).items) < len(n[3][0].get(52, 10).items))
        x, y = s.native(record, record.get(34))
        had, disc = lu._numbers(record), items(record.get(52, 10))
        self.assertLess(max(had), 1000)
        name = text.title()
        roads = [((x + 90 * k - 135, y), (x + 90 * k - 45, y), 0, (), {"name": name}) for k in range(3)]
        house = lambda link, side, n: ((x + 90 * link - 90 + n % 7, y + side), name, n)
        addresses = [house(0, 10, 1001), house(0, 10, 1003), house(1, 10, 1005), house(1, 10, 1007),
                     house(2, 10, 1009), house(0, -10, 1002), house(0, -10, 1004), house(1, -10, 1006)]
        report = {}
        blocks = lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, report)
        self.assertEqual(report["numbers_added"], 8)
        after = lu.Session(lu.Patched(self.lit, blocks), self.first, self.last)
        hn = next(n[3][0] for c in lu.communes(after) for n in c.names
                  if n[0] == text and n[3] and 1001 in (lu._numbers(n[3][0]) or ())).get(52, 10)
        ranges = [r[:2] for r in house_numbers(hn)]
        self.assertEqual([r for r in ranges if r[0] > 1000],
                         [(1001, 1003), (1002, 1004), (1005, 1007), (1006, 1006), (1009, 1009)])
        new = items(hn)
        self.assertEqual(new[:len(disc)], disc)                 # byte for byte, in their order

    def test_a_name_the_original_has_without_a_street_record(self):
        """A name of a street list that leads to no street record. None is known in the
        original since groups with items are read right (Lithuania seemed to have one), but
        one would be let be, and counted; a name the update leaves so is a fault."""
        from ntg1.lit_records import Field
        s = lu.Session(self.lit, self.first, self.last)
        c = next(c for c in lu.communes(s) if c.usable and len(c.names) > 3)
        _, page, item, records = c.names[1]
        self.assertTrue(records)
        item[-1] = Field(item[-1].id, item[-1].sub, lu._To(c.record))     # to the commune: no street record
        s.touch(page)
        blocks, remap = s.finish()
        sources = {b for moved in remap for b in self.incoming.get(moved, ()) if not self.first <= b <= self.last}
        blocks.update(lu.patch_outside(self.lit, remap, sources))
        for check_it in (lu.check_update, lu.check_update_together):
            with self.assertRaisesRegex(LitError, "a street name without a street record"):
                check_it(self.lit, self.first, self.last, blocks, remap)
        original = lu.Patched(self.lit, blocks)
        check = lu.check_update(original, self.first, self.last, {}, {})
        self.assertEqual((check["names_without_record_before"], check["names"]), (1, 7846))
        self.assertEqual(check, lu.check_update_together(original, self.first, self.last, {}, {}))
        before = lu.Session(original, self.first, self.last)
        kept = lu._Kept(original, self.first, self.last, lu._Before(before, found=lu.communes(before)))
        self.assertEqual(lu.check_update(original, self.first, self.last, {}, {}, kept), check)
        kept.close()

    def same_before(self, a, b):
        """Two ``_Before`` hold the same."""
        self.assertEqual(sorted(vars(a)), sorted(vars(b)))
        for name in vars(a):
            x, y = getattr(a, name), getattr(b, name)
            if name == "key":
                x, y = (getattr(x, "func", x), getattr(x, "keywords", {})), (getattr(y, "func", y), getattr(y, "keywords", {}))
            self.assertEqual(x, y, name)
            self.assertIs(type(x), type(y), name)

    def test_the_update_keeps_what_the_check_needs_of_the_original(self):
        """``update_streets``'s ``keep``: taken from the update's own session before it
        changed anything, it is what the check takes from a session decoded for it, and
        the check counts the same with it. Another range or other bytes: not used."""
        s = lu.Session(self.lit, self.first, self.last)
        commune = next(c for c in lu.communes(s) if s.name_text(*s.hit(c.record.get(102))) == "BECH")
        text, _, _, records = next(n for n in commune.names if n[3] and lu._numbers(n[3][0]))
        x, y = s.native(records[0], records[0].get(34))
        missing = next(n for n in range(1, 400) if n not in lu._numbers(records[0]))
        roads = [((x + 300, y + 300), (x + 500, y + 300), 0, (), {"name": "Rue de l'Essai NTG"}),
                 ((x - 30, y), (x + 30, y), 0, (), {"name": text.title()})]
        addresses = [((x + 400, y + 320), "Rue de l'Essai NTG", 7), ((x, y + 15), text.title(), missing)]
        report, keep, plain = {}, {}, {}
        blocks = lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, report, keep=keep)
        self.assertEqual(blocks, lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, plain))
        self.assertEqual(report, plain)                                 # keeping it changes nothing of the update
        kept = keep["before"]
        again = dict(keep)
        lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, {}, keep=again)
        self.assertIs(again["before"], kept)                            # a second attempt keeps the first's
        remap = report["renumbered"]
        fresh = lu._Before(lu.Session(self.lit, self.first, self.last), remap)
        mine = kept.before(self.lit, self.first, self.last)
        self.assertIsNone(mine.was_fine)
        mine.place(remap)
        self.same_before(mine, fresh)
        self.assertGreater(len(mine), 20000)
        self.assertEqual(lu.check_update(self.lit, self.first, self.last, blocks, remap, kept),
                         lu.check_update(self.lit, self.first, self.last, blocks, remap))
        # the same blocks through another view: used; one byte of a block changed, or
        # another run of blocks: not used
        self.assertIsNotNone(kept.before(lu.Patched(self.lit, {}), self.first, self.last))
        other = bytearray(self.lit.block(self.first + 3))
        other[-1] ^= 1
        self.assertIsNone(kept.before(lu.Patched(self.lit, {self.first + 3: bytes(other)}), self.first, self.last))
        self.assertIsNone(kept.before(self.lit, self.first + 1, self.last))
        self.assertIsNone(kept.before(self.lit, self.first, self.last + 1))
        self.assertIsNone(kept.before(self.lit, self.first, self.last - 1))       # its last block holds records
        kept.close()

    def test_a_block_budget_holds_additions_back(self):
        s = lu.Session(self.lit, self.first, self.last)
        commune = next(c for c in lu.communes(s) if s.name_text(*s.hit(c.record.get(102))) == "BECH")
        text, _, _, records = next(n for n in commune.names if n[3] and lu._numbers(n[3][0]))
        x, y = s.native(records[0], records[0].get(34))
        missing = next(n for n in range(1, 400) if n not in lu._numbers(records[0]))
        roads = [((x + 300, y + 300), (x + 500, y + 300), 0, (), {"name": "Rue de l'Essai NTG"}),
                 ((x - 30, y), (x + 30, y), 0, (), {"name": text.title()})]
        addresses = [((x + 400, y + 320), "Rue de l'Essai NTG", 7), ((x, y + 15), text.title(), missing)]
        budgets = {b: size for b, size in s.sizes.items()}             # no block may grow
        report = {}
        lu.update_streets(self.lit, self.first, self.last, roads, addresses, self.incoming, report, budgets=budgets)
        self.assertEqual((report.get("added", 0), report.get("numbers_added", 0)), (0, 0))
        self.assertEqual((report["new_no_room"], report["numbers_not_added"]), (1, 1))

    def test_finishing_without_tables_gives_what_the_tables_gave(self):
        """``Session.finish`` finds each reference's new number from the entries as they
        were decoded; ``finish_by_tables`` is the way with a table of every record and
        item. With records handed between blocks, so that most entries get new numbers."""
        limit = 24000
        new = lu.Session(self.lit, self.first, self.last, limit=limit).finish()
        old = lu.Session(self.lit, self.first, self.last, limit=limit).finish_by_tables()
        self.assertEqual(new, old)
        self.assertGreater(sum(map(len, new[1].values())), 10000)
        self.assertTrue(any(isinstance(v, tuple) for m in new[1].values() for v in m.values()))    # in another block

    def test_a_full_block_hands_records_to_its_neighbours(self):
        limit = 24000                                                   # eight of the 24 blocks are larger
        self.assertGreater(sum(1 for i in range(self.first, self.last + 1) if len(self.lit.block(i)) > limit), 5)
        with self.assertRaises(lu.BlockTooLarge):
            lu.Session(self.lit, self.first, self.last, spread=False, limit=limit).finish()
        s = lu.Session(self.lit, self.first, self.last, limit=limit)
        blocks, remap = s.finish()
        after = lu.Patched(self.lit, blocks)
        self.assertLessEqual(max(len(after.block(i)) for i in range(self.first, self.last + 1)), limit)
        self.assertGreater(s.moved["records"], 1000)
        self.assertGreater(s.moved["token_codes_freed"], 0)             # a name brought a character that was a token
        sources = {b for moved in remap for b in self.incoming.get(moved, ()) if not self.first <= b <= self.last}
        blocks.update(lu.patch_outside(self.lit, remap, sources))
        same = lu.same_content(self.lit, self.first, self.last, blocks, remap)
        self.assertEqual((same["records"], same["names"]), (26000, 20556))
        self.assertLessEqual(same["records_in_another_block"], s.moved["records"])    # some moved on twice
        self.assertGreater(same["positions_off_grid"], 0)              # on the new block's grid, less than a step off
        check = lu.check_update(self.lit, self.first, self.last, blocks, remap)
        self.assertEqual((check["names"], check["house_numbers"]), (7846, check["house_numbers_before"]))
        self.assertGreater(check["old_entries_in_another_block"], 5000)
        # the check that decodes the original and the result one after the other (``_Before``)
        # against the one that held both: the same counts, and the same fault found in a
        # result that is wrong (a block left as it was, an entry sent to another number)
        self.assertEqual(check, lu.check_update_together(self.lit, self.first, self.last, blocks, remap))
        moved = next(b for b in sorted(remap) if self.first <= b <= self.last and b in blocks and remap[b])
        without = {b: d for b, d in blocks.items() if b != moved}
        e, to = next((e, to) for e, to in sorted(remap[moved].items()) if not isinstance(to, tuple))
        wrong = {**remap, moved: {**remap[moved], e: to + 1}}
        for bad in ((without, remap), (blocks, wrong), (blocks, {})):
            faults = []
            for check_it in (lu.check_update, lu.check_update_together):
                with self.assertRaises(LitError) as caught:
                    check_it(self.lit, self.first, self.last, *bad)
                faults.append(str(caught.exception))
            self.assertEqual(faults[0], faults[1])

    def test_a_token_code_is_freed_for_a_name_that_needs_the_character(self):
        s = lu.Session(self.lit, self.first, self.last)
        commune = next(c for c in lu.communes(s) if s.name_text(*s.hit(c.record.get(102))) == "BECH")
        page = commune.streets.pages[0]
        block = s.blocks[s.where[id(page)]]
        code = next(c for c in sorted(block.tokens.codes) if 0xC0 <= c <= 0xDF)      # an accented capital the block lacks
        names = block.names(page)
        raw = lu._encode(s, page, "ESSAI %s NTG" % chr(code))
        self.assertEqual(block.text(raw), "ESSAI %s NTG" % chr(code))
        self.assertNotIn(code, block.tokens.codes)
        self.assertEqual(block.names(page), names)                     # the page's names read as before
        blocks, remap = s.finish()
        lu.check_update(self.lit, self.first, self.last, blocks, remap)

    def test_village_addresses_go_to_the_record_named_like_the_village(self):
        s = lu.Session(self.lit, self.first, self.last)
        commune = next(c for c in lu.communes(s) if s.name_text(*s.hit(c.record.get(102))) == "BECH")
        text, _, _, records = next(n for n in commune.names if n[3] and lu._numbers(n[3][0]))
        x, y = s.native(records[0], records[0].get(34))
        had = lu._numbers(records[0])
        missing = [n for n in range(1, 400) if n not in had][:2]
        places = [((x + 200, y + 100), text.title(), missing[0]), ((x - 100, y), text.title(), missing[1]),
                  ((x + 900000, y), text.title(), 999)]                  # far from every such record
        report = {}
        blocks = lu.update_streets(self.lit, self.first, self.last, [], [], self.incoming, report, places=places)
        self.assertEqual((report["place_numbers_added"], report["place_numbers_without_record"]), (2, 1))
        lu.check_update(self.lit, self.first, self.last, blocks, report["renumbered"])
        after = lu.Session(lu.Patched(self.lit, blocks), self.first, self.last)
        bech = next(c for c in lu.communes(after) if after.name_text(*after.hit(c.record.get(102))) == "BECH")
        old = next(n for n in bech.names if n[0] == text)
        self.assertTrue(set(missing) <= lu._numbers(old[3][0]))


    def test_no_crossing_is_put_into_a_list_out_of_order(self):
        # a crossing goes in by its name's key; in a list out of order that is not the
        # list's order (Benelux build, Dec 9: "street record 546:537: crossings out of order")
        s = lu.Session(self.lit, self.first, self.last)
        found = lu.communes(s)
        lu.choose_collation(s, found)
        c = next(c for c in found if len(c.names) > 3 and c.names[0][3] and not c.names[0][3][0].items)
        record, ref = c.names[0][3][0], lu._To(c.names[2][1], c.names[2][2])
        s.ordered = set()
        self.assertFalse(lu._add_crossing(s, record, ref))
        s.ordered = {id(c)}
        self.assertTrue(lu._add_crossing(s, record, ref))

    def test_a_list_out_of_order_on_the_disc_stays_as_it_was(self):
        # the check stopped the Benelux build for such lists (Dec 9), though nothing made
        # them so. Here the first two names of a list change places
        s = lu.Session(self.lit, self.first, self.last)
        c = next(c for c in lu.communes(s) if c.usable and not c.streets.indexes and len(c.names) > 3)
        page = c.streets.pages[0]
        for some in (page.items, s.page_raws(page)):
            some[0], some[1] = some[1], some[0]
        s.touch(page)
        blocks, remap = s.finish()
        sources = {b for moved in remap for b in self.incoming.get(moved, ()) if not self.first <= b <= self.last}
        blocks.update(lu.patch_outside(self.lit, remap, sources))
        original = lu.Patched(self.lit, blocks)
        check = lu.check_update(original, self.first, self.last, {}, {})
        self.assertEqual(check["lists_not_in_order_before"], 1)
        self.assertEqual(check, lu.check_update_together(original, self.first, self.last, {}, {}))

    def test_the_lists_of_belgium(self):
        # 33 of them were out of order by the rules known before (Dec 28): their order is
        # Czechia's, and three have an index with an empty letter
        s = lu.Session(self.lit, *lu.country_blocks(self.lit, "BE"))
        found = lu.communes(s)
        self.assertEqual(s.key.keywords, {"umlauts_last": True})
        self.assertTrue(all(lu._in_order_by(s.key, c) for c in found))

    def test_the_addresses_of_a_village_are_not_the_street_s(self):
        """By the Polish key Podlesie is PODLESIE, ULICA too. Croatia's lists have such pairs, in
        fewer blocks: a street without a village of its name near, and one that is nearer to
        the houses than the village's record."""
        from ntg1.latin import style_for
        from ntg1.model import distance_m
        from ntg1.model_osm import normalize_name
        lit = self.lit
        with style_for("PL"):
            first, last = lu.country_blocks(lit, "HR")
            s = lu.Session(lit, first, last)
            at, places = lambda r: s.native(r, r.get(34)), {}
            for c in lu.communes(s):
                for text, _, _, records in c.names:
                    places.setdefault(normalize_name(text), []).extend((text, at(r)) for r in records if lu._numbers(r) is not None)
            typed = lambda text: text.endswith(", ULICA")
            pairs = lambda some, limit: [(p, q) for t, p in some if typed(t) for u, q in some if not typed(u) and "," not in u
                                         and limit[0] < distance_m(p, q) < limit[1]]
            alone = next((some[0][0][:-7], some[0][1]) for some in places.values() if len(some) == 1 and typed(some[0][0]))
            beside, (street, village) = next((some[0][0].split(",")[0], pairs(some, (300, 1500))[0]) for some in places.values()
                                             if len(some) == 2 and pairs(some, (300, 1500)))
            near = lambda p, k: (p[0] + 20 * k, p[1] + 30)
            addresses = lu.Points([(near(alone[1], k), alone[0].title(), 70001 + k) for k in range(3)]
                                  + [(near(street, k), beside.title(), 70011 + k) for k in range(3)])      # nearer to the street
            report = {}
            blocks = lu.update_streets(lit, first, last, [], [], self.incoming, report, places=addresses)
            self.assertEqual((report["place_numbers_without_record"], report["place_numbers_added"]), (3, 3))
            after = lu.Session(lu.Patched(lit, blocks), first, last)
            got = {after.native(r, r.get(34)) for b in after.blocks.values() for r in b.records if r.type == lu.STREET
                   and (lu._numbers(r) or set()) & set(range(70001, 70020))}
            self.assertEqual(len(got), 1)
            self.assertLess(distance_m(got.pop(), village), 40)


class BlockJobTests(unittest.TestCase):
    def jobs(self, count, workers):
        from unittest.mock import patch
        blocks = list(range(2 * count, 0, -2))
        weights = {b: b for b in blocks[1:]}
        with patch.object(lu, "WORKERS", workers), patch("ntg1.memory.run_forked") as run:
            lu._in_jobs(list, blocks, weight=weights)
        _, spans, limit = run.call_args.args
        self.assertEqual(limit, workers)
        self.assertEqual([b for span in spans for b in span], blocks)
        for span in spans:
            self.assertTrue(span)
            self.assertEqual(run.call_args.kwargs["size"](span), sum(weights.get(b, 0) for b in span))
        return [len(span) for span in spans]

    def test_short_runs_share_the_blocks_evenly(self):
        for count, workers in ((16, 16), (16, 32), (17, 4), (52, 16), (115, 15)):
            with self.subTest(count=count, workers=workers):
                sizes = self.jobs(count, workers)
                self.assertEqual(len(sizes), min(count, workers))
                self.assertLessEqual(max(sizes) - min(sizes), 1)

    def test_larger_runs_keep_the_fork_limit(self):
        self.assertEqual(self.jobs(32, 4), [8] * 4)
        self.assertEqual(self.jobs(33, 4), [8] * 4 + [1])
        self.assertLessEqual(len(self.jobs(4000, 4)), 4 * lu.JOBS_A_WORKER)


class BlocksInProcessesTests(unittest.TestCase):
    """A country's blocks decoded and encoded in worker processes (``lit_update.WORKERS``)."""

    @classmethod
    def setUpClass(cls):
        from tests.support import disc, require_iso
        from ntg1.lit import LitFile
        require_iso()
        cls.lit = LitFile.from_disc(disc())

    def test_the_plain_form_gives_the_block_back(self):
        from ntg1.lit_records import from_plain, plain, sharing
        first, last = lu.country_blocks(self.lit, "LUXEMBOURG")
        for i in (first, last):
            block = self.lit.decode_block(i)
            back = from_plain(pickle.loads(pickle.dumps(plain(block))))
            self.assertEqual(back, block)
            self.assertEqual([type(r) for r in back.records], [type(r) for r in block.records])
        with sharing():                                 # shared as the decoder shares
            a, b = self.lit.decode_block(first), from_plain(plain(self.lit.decode_block(first)))
        refs = lambda blk: [f.value for r in blk.records for it in [r.fields] + r.items for f in it
                            if isinstance(f.value, lu.Ref)]
        self.assertGreater(len(refs(a)), len({id(v) for v in refs(a)}))
        self.assertEqual({id(v) for v in refs(a)}, {id(v) for v in refs(b)})

    def test_blocks_from_worker_processes_are_the_same(self):
        import multiprocessing
        from unittest import mock
        if "fork" not in multiprocessing.get_all_start_methods():
            self.skipTest("no fork here: the blocks are decoded and encoded in one process")
        first, last = lu.country_blocks(self.lit, "LUXEMBOURG")
        one = lu.Session(self.lit, first, last)
        forked = []
        real = lu._in_jobs
        # Split Luxembourg's 24 blocks across five workers so the shares cannot all be equal.
        with mock.patch.object(lu, "WORKERS", 5), \
                mock.patch.object(lu, "_in_jobs", lambda *a, **k: forked.append(len(a[1])) or real(*a, **k)):
            many = lu.Session(self.lit, first, last)
            self.assertEqual(list(many.blocks), list(one.blocks))
            for i in one.blocks:
                self.assertEqual(many.blocks[i], one.blocks[i])
            # every block encoded in a worker is the original's bytes: nothing changed
            self.assertEqual(many.finish(), ({}, {}))
        both = os.environ.get("NTG1_FINISH") == "both"          # then the old way encodes them once more
        self.assertEqual(forked, [last - first + 1] * (3 if both else 2))       # decoded and encoded apart
        self.assertEqual(one.finish(), ({}, {}))


class MonacoMapTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.support import disc, member, member_range, require_iso
        from ntg1 import gdb as G
        from ntg1.model_xac import from_xac
        from ntg1.osm_xac import tile_sides
        require_iso()
        name = "ED722_15_v32a.gdb"
        head = member_range(name, 0, 0x14000)

        def read(off, n):
            return head[off:off + n] if off + n <= len(head) else member_range(name, off, n)
        cls.g = G.GdbFile(read, member(name).size)
        cls.area = gc.Area([tile_sides(disc(), "ED722_MO00")])
        model = from_xac(disc(), ["ED722_MO00_1.xac"])
        cls.roads = [(model.nodes[l.start], model.nodes[l.end], l.source["word"], tuple(l.source["pair"] or ()), None)
                     for l in model.links.values()]

    def test_clusters_in_processes_of_their_own_give_the_same_tiles(self):
        import multiprocessing
        from unittest import mock
        if "fork" not in multiprocessing.get_all_start_methods():
            self.skipTest("no fork here: the map's tiles are built in one process")
        x0, y0, x1, y1 = gc.area_box(self.area)
        layer, wide = self.g.layer(0), 0
        while len(self.g.clusters_in(layer, x0 - wide, y0, x1 + wide, y1)) < 3:     # a strip through Monaco
            wide += 20000
        box = (x0 - wide, y0, x1 + wide, y1)
        segs = gc.segments(self.roads, {})
        one, shares = {}, []
        tiles = gc.rebuild_area(self.g, segs, self.area, box, layers=(0, 1), report=one, part=shares.append)
        self.assertAlmostEqual(sum(shares), 2.0)                # each layer's clusters: all of it
        with mock.patch.object(gc, "TILES_A_JOB", 1):           # every cluster a job
            many, lines = {}, []
            apart = gc.rebuild_area(self.g, segs, self.area, box, layers=(0, 1), report=many, workers=3,
                                    progress=lines.append)
        self.assertGreaterEqual(one[0]["tiles"], 3)
        self.assertEqual(list(apart.items()), list(tiles.items()))      # the same tiles in the same order
        self.assertEqual([list(many[k].items()) for k in many], [list(one[k].items()) for k in one])
        self.assertTrue(any(l.startswith("memory: ") for l in lines), lines)   # the jobs ran apart

    def test_shield_letters_from_clusters_in_processes_of_their_own(self):
        import multiprocessing
        from types import SimpleNamespace
        from unittest import mock
        if "fork" not in multiprocessing.get_all_start_methods():
            self.skipTest("no fork here: the shields are read in one process")
        x0, y0, x1, y1 = gc.area_box(self.area)
        layer, wide = self.g.layer(0), 0
        while len(self.g.clusters_in(layer, x0 - wide, y0, x1 + wide, y1)) < 3:     # a strip through Monaco
            wide += 20000
        box = (x0 - wide, y0, x1 + wide, y1)
        everywhere = SimpleNamespace(inside=lambda p: True)
        one = gc.shield_letters(self.g, box, everywhere)
        self.assertTrue(one)                                    # the strip has numbered roads
        with mock.patch.object(gc, "TILES_A_JOB", 1):           # every cluster a job
            self.assertEqual(list(gc.shield_letters(self.g, box, everywhere, workers=3).items()), list(one.items()))

    def test_monaco_from_its_own_roads(self):
        from ntg1 import gdb as G
        from ntg1.model import distance_m
        box = gc.area_box(self.area)
        report = {}
        tiles = gc.rebuild_area(self.g, gc.segments(self.roads, {}), self.area, box, layers=(0, 1), report=report)
        self.assertGreaterEqual(len(tiles), 4)
        layer = self.g.layer(0)
        km = {"old": Counter(), "new": Counter()}
        for (li, ci, key), data in tiles.items():
            if li != 0:
                continue
            entries, dictionary = self.g.cluster(layer, ci)
            e = next(e for e in entries if e.key == key)
            origin = self.g.tile_origin(layer, e)
            before = G.parse_tile_elements(self.g.read(e.offset, e.size), e.bits)
            after = G.parse_tile_elements(data, e.bits)
            others = lambda els: [(x.form, x.attribute, x.points) for x in els if not gc.is_road(x)]
            self.assertEqual(others(before), others(after))             # areas, other lines and points stay
            for which, els in (("old", before), ("new", after)):
                for x in els:
                    pts = [(origin[0] + px, origin[1] + py) for px, py, _ in x.points]
                    if gc.is_road(x) and all(self.area.inside(p) for p in pts):
                        km[which][x.attribute & 0xFF] += sum(distance_m(a, b) for a, b in zip(pts, pts[1:])) / 1000
        self.assertGreater(sum(km["old"].values()), 40)
        self.assertLess(abs(sum(km["new"].values()) - sum(km["old"].values())), 0.05 * sum(km["old"].values()))
        self.assertEqual(report[0]["old_kept"] > 0, True)               # the French roads around stay


if __name__ == "__main__":
    unittest.main()
