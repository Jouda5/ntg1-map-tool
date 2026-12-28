"""Settlements entered in destination entry (``ntg1/lit_places.py``)."""
from __future__ import annotations

import os
import pickle
import random
import unittest
from collections import Counter, defaultdict
from unittest import mock

from ntg1 import lit_places as lp
from ntg1 import lit_update as lu
from ntg1.lit import LitError, TokenTable
from ntg1.lit_country import house_struct
from ntg1.lit_records import Block, Field, Record, Ref, house_numbers
from ntg1.model import native


def session(records: list) -> lu.Session:
    """A session of one block with these records, enough to read and change its lists."""
    s, entry = object.__new__(lu.Session), 0
    for r in records:
        r.entry = entry
        entry += 1 + len(r.items)
    s.first = s.last = 5
    s.blocks = {5: Block(5, entry, 0, 24, 0, 0, TokenTable({}, 0), records + [Record(lu.END, entry=entry)])}
    s.where = {id(r): 5 for r in s.blocks[5].records}
    s.raws, s.holder, s.changed, s.exact, s.heads, s._numbers, s.group_members = {}, {}, {}, {}, {}, {}, set()
    s.limit, s.key, s.old = 45000, lu.collation_key, lu._Entries()
    s.old.add(5, s.blocks[5].records)
    return s


def page(names: list, flag: int = 0) -> Record:
    return Record(lu.PAGE, [Field(56, 0, flag), Field(102, 0, Ref(5, 0))],
                  [[Field(53, 0, 0), Field(59, 0, n.encode("latin-1")), Field(60, 0, Ref(9, 0))] for n in names])


def words(prefix: str, count: int) -> list:
    """``count`` names that start with ``prefix`` and have different next letters."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    return [prefix + letters[k % 26] + letters[k // 26] for k in range(count)]


def box(x0, y0, x1, y1) -> lp.Area:
    return lp.Area([((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))])


class LayoutTests(unittest.TestCase):
    def test_one_page(self):
        self.assertEqual(lp.layout(["A", "B"]), [("page", 0, 2)])
        self.assertEqual(len(lp.layout(sorted(words("K", 50)))), 1)

    def test_pages_by_letter(self):
        """The start of Lithuania's own town list: 13 names of AD, AG and AK together, 19 of
        AL, one of AM by itself between two larger letters, 15 of AN, three small ones."""
        few = ["AD1", "AD2", "AG1", "AG2"] + ["AK%d" % k for k in range(9)]     # 13 names of small letters
        names = few + ["AL%02d" % k for k in range(19)] + ["AM"] + ["AN%02d" % k for k in range(15)] + ["AP", "AR", "AS"]
        names += ["B"]
        self.assertEqual(lp.layout(names), [
            ("index", "", 0, 52), ("index", "A", 0, 51), ("page", 0, 13), ("page", 13, 32), ("page", 32, 33),
            ("page", 33, 48), ("page", 48, 51), ("page", 51, 52)])

    def test_an_index_takes_all_that_its_names_share(self):
        names = ["KALNAS"] + ["KELMIJOS %02d" % k for k in range(60)] + ["LAUKAS"]
        self.assertEqual([p[1] for p in lp.layout(names) if p[0] == "index"], ["", "K", "KELMIJOS "])

    def test_every_name_once_and_no_letter_on_two_pages(self):
        rnd = random.Random(7)
        for size in (51, 400, 3000):
            names = sorted({"".join(rnd.choice("AEIKLNS") for _ in range(rnd.randint(1, 7))) for _ in range(size)})
            plan = lp.layout(names)
            if len(names) <= lu.PAGE_ITEMS:
                continue
            pages = [p[1:] for p in plan if p[0] == "page"]
            self.assertEqual([k for a, z in pages for k in range(a, z)], list(range(len(names))))
            self.assertLessEqual(max(z - a for a, z in pages), lu.PAGE_ITEMS)
            for _, prefix, lo, hi in (p for p in plan if p[0] == "index"):
                self.assertTrue(hi - lo > lu.PAGE_ITEMS and all(n.startswith(prefix) for n in names[lo:hi]))
                for c in {n[len(prefix):len(prefix) + 1] for n in names[lo:hi]}:
                    of = [k for k in range(lo, hi) if names[k][len(prefix):len(prefix) + 1] == c]
                    if len(of) <= lu.PAGE_ITEMS:
                        self.assertEqual(len({a for a, z in pages if a <= of[-1] and of[0] < z}), 1)


class ExtractTests(unittest.TestCase):
    def test_area(self):
        ring = [(0, 0), (4000, 0), (4000, 3000), (2000, 1000), (0, 3000), (0, 0)]       # a notch from above
        area = lp.Area(list(zip(ring, ring[1:])))
        self.assertIn((500, 500), area)
        self.assertIn((3900, 2500), area)
        self.assertNotIn((2000, 2500), area)
        self.assertNotIn((5000, 500), area)

    def test_names_as_the_disc_spells_them(self):
        self.assertEqual(lp.disc_name("Šiaulių kaimiškoji sen."), "SIAULIU KAIMISKOJI SEN.")
        self.assertEqual(lp.disc_name("Dauparai-Kvietiniai"), "DAUPARAI-KVIETINIAI")
        self.assertEqual(lp.disc_name("Ąžuolynė (Vilkija)"), "AZUOLYNE VILKIJA")

    def test_an_open_border_is_no_area(self):
        nodes = {1: (24.0, 55.0), 2: (24.1, 55.0), 3: (24.1, 55.1)}
        closed = ({}, [("way", 7, "outer"), ("way", 8, "outer")])
        ways = {7: ({}, [1, 2, 3]), 8: ({}, [3, 1])}
        self.assertIn(native(24.08, 55.02), lp._boundary(closed, ways, nodes))
        self.assertIsNone(lp._boundary(closed, {7: ways[7]}, nodes))                    # a line the extract cut off
        self.assertIsNone(lp._boundary(({}, [("way", 7, "outer")]), ways, nodes))       # not closed

    def test_the_settlements_of_an_extract(self):
        """Those inside the border, with the area of the commune's level; no farm of Latvia's."""
        from ntg1.osm_pbf import OsmData
        square = lambda n, x: {n + k: (x + dx, 57. + dy) for k, (dx, dy) in enumerate(((0, 0), (.1, 0), (.1, .1), (0, .1)))}
        nodes = {**square(1, 25.), **square(11, 25.05)}
        ways = {1: ({}, [1, 2, 3, 4, 1]), 2: ({}, [11, 12, 13, 14, 11])}
        tags = {1: {"boundary": "administrative", "admin_level": "2", "ISO3166-1": "LV"},
                2: {"boundary": "administrative", "admin_level": "8", "name": "Bērzu pagasts"}}
        places = {21: ((25.08, 57.05), "village", "Bērzi"), 22: ((25.02, 57.05), "town", "Priežu sils"),
                  23: ((25.3, 57.05), "village", "Lauki"), 24: ((25.03, 57.05), "isolated_dwelling", "Krūmi")}

        def read(path, relations=None, way_ids=(), node_tags=None, **kw):
            found = {i: (t, [("way", i, "outer")]) for i, t in tags.items() if relations and relations(t)}
            named = {n: t for n, (_, kind, name) in places.items() for t in [{"place": kind, "name": name, "population": "1200 (2021)"}]
                     if node_tags and node_tags(t)}
            return OsmData(nodes={**nodes, **{n: places[n][0] for n in named}}, ways={i: ways[i] for i in way_ids}, relations=found, node_tags=named)
        with mock.patch("ntg1.osm_pbf.read_osm", read):
            atlas, homes = lp.read(["local"], "LV", "LV", [((25.08, 57.05), {"addr:place": "Bērzi", "addr:housenumber": "4"})])
        self.assertEqual([(st.name, st.rank, st.people, st.zones) for st in atlas.settlements],
                         [("BERZI", 3, 1200, (0, None)), ("PRIEZU SILS", 4, 1200, (None, None))])
        self.assertEqual([n for _, n in atlas.settlements[0].numbers], [4])
        with self.assertRaisesRegex(LitError, "no closed border"):
            with mock.patch("ntg1.osm_pbf.read_osm", read):
                lp.read(["local"], "LT", "LT", [])

    def test_an_address_belongs_to_the_nearest_settlement_of_its_name(self):
        a, b = lp.Settlement("GUDELIAI", (0, 0), 3, 90), lp.Settlement("GUDELIAI", (20000, 0), 3, 10)
        at = lambda x, **tags: ((x / 72000, 0.0), {"addr:" + key: value for key, value in tags.items()})
        homes = lp.Homes(lp.Atlas([a, b], []), [
            at(19000, city="Gudeliai", street="Liepų g.", housenumber="5"),
            at(100, place="Gudeliai", housenumber="12A", postcode="69205"),
            at(100, city="Kaunas", street="Liepų g.", housenumber="7"),
            at(200, street="Liepų g.", housenumber="8"),                                # names no town
            at(300, place="Kaunas", housenumber="9;11"),
            at(400, city="Gudeliai", street="Liepų g.", housenumber="12-1"),            # behind those without a letter
            at(500, city="Gudeliai", street="Liepų g.", housenumber="12")])
        self.assertEqual((list(homes.number), list(homes.home)), ([5, 7, 8, 12, 12], [1, -1, -1, 0, 0]))
        self.assertEqual(list(homes.points.xs)[3:], [500, 400])
        self.assertEqual([n for _, n in a.numbers], [12])
        self.assertEqual(a.codes, Counter({"69205": 1}))
        self.assertEqual((homes.unknown, homes.lone), ({1: "KAUNAS", 2: ""}, [((300, 0), "KAUNAS", [9, 11])]))

    def test_a_garden_colony_is_a_street_of_its_village(self):
        village = lp.Settlement("STUNISI", (0, 0), 3, 90)
        tags = {"addr:housenumber": "5", "addr:city": "Stūnīši"}
        homes = lp.Homes(lp.Atlas([village], []), [((0.0, 0.0), dict(tags, **{"addr:place": place})) for place in ("Atpūta", "Stūnīši")])
        self.assertEqual([(name, homes.home[k]) for _, name, k in homes.points], [("Atpūta", 0)])
        self.assertEqual([n for _, n in village.numbers], [5])

    def test_areas_and_settlements_are_found_by_cells(self):
        """As by looking at every one of them."""
        chance = random.Random(5)
        spot = lambda: (1_440_000 + chance.randrange(200_000), 5_800_000 + chance.randrange(200_000))
        levels = [[("", box(x, y, x + chance.randrange(1, 40_000), y + chance.randrange(1, 40_000))) for x, y in (spot() for _ in range(n))]
                  for n in (60, 9)]
        some = [lp.Settlement("S%d" % (k % 250), spot(), chance.randrange(6), chance.choice((0, 0, 7, 50, 900))) for k in range(400)]
        atlas = lp.Atlas(some, levels)
        for p in [spot() for _ in range(300)] + [st.point for st in some[:50]]:
            zones = tuple(next((k for k, (_, area) in enumerate(level) if p in area), None) for level in levels)
            self.assertEqual(atlas.zones(p), zones)
            near = {i for i, st in enumerate(some) if any(z is not None and z == st.zones[k] for k, z in enumerate(zones))
                    or max(abs(st.point[0] - p[0]), abs(st.point[1] - p[1])) < 8000}
            found = atlas.around(p, zones)
            self.assertEqual((found, near - set(found)), (sorted(found), set()))
            wanted = lambda st: st.people > 5
            self.assertEqual([st.point for st in atlas.nearest(p, wanted)],
                             [st.point for st in sorted(filter(wanted, some), key=lambda st: lp.distance_m(st.point, p))])
        self.assertEqual(list(lp.Atlas([], []).nearest((0, 0), wanted)), [])

    def test_street_records_of_a_name_are_found_by_place(self):
        """As by looking at every one of them, also after some moved."""
        chance = random.Random(8)
        spot = lambda: (1_440_000 + chance.randrange(60_000), 5_800_000 + chance.randrange(60_000))
        known, rows = lp._Known(), defaultdict(list)
        for k in range(900):
            key, record = chance.choice(("few",) + ("many",) * 40), object()
            for name in ("A", "B")[:1 + (k % 9 == 0)]:          # one record under two names of one key
                rows[key].append(("commune", name, record, spot() if name == "A" else rows[key][-1][3]))
                known.add(key, *rows[key][-1])
        for turn in range(2):
            for _ in range(200):
                key, points, metres = chance.choice(("few", "many", "none")), [spot() for _ in range(chance.randrange(1, 4))], chance.choice((400., 2000.))
                close = lambda r: any(lp.distance_m(r[3], p) <= metres for p in points)
                self.assertEqual(sorted((r[3], r[1]) for r in known.near(key, points, metres) if close(r)),
                                 sorted((r[3], r[1]) for r in rows[key] if close(r)))
            self.assertLess(len(known.near("many", [(1_470_000, 5_830_000)], 400.0)), 60)
            for key in ("few", "many"):
                for row in chance.sample(rows[key], 9):
                    new, old = spot(), next(r[3] for r in rows[key] if r[2] is row[2])
                    known.move(key, row[2], old, new)
                    rows[key] = [r[:3] + (new,) if r[2] is row[2] else r for r in rows[key]]

    def test_a_namesake_in_the_area_of_the_address_goes_before_a_nearer_one(self):
        """Alytus: 433 houses of the city are nearer to the village of that name, which lies
        in another municipality."""
        city, village = lp.Settlement("ALYTUS", (0, 0), 5, 50000), lp.Settlement("ALYTUS", (6000, 0), 3, 400)
        atlas = lp.Atlas([city, village], [[("", box(-9000, -9000, 4000, 9000)), ("", box(4000, -9000, 9000, 9000))]])
        self.assertEqual([atlas.settlement_of("ALYTUS", (x, 0)) for x in (100, 3900, 4100)], [0, 0, 1])
        self.assertEqual(atlas.settlement_of("ALYTUS", (15000, 0)), 0)                  # in no area, too far for the village

    def test_how_far_a_settlement_reaches(self):
        """A village 8 km, a town 12 km and all of its municipality (Palanga: 17 km)."""
        town, village = lp.Settlement("PALANGA", (0, 0), 4, 15000), lp.Settlement("KLAMPIAI", (0, 0), 3, 50)
        atlas = lp.Atlas([town, village], [[("", box(-30000, -9000, 30000, 9000))]])
        self.assertEqual([atlas.settlement_of("PALANGA", (x, 0)) for x in (7000, 20000, 40000)], [0, 0, None])
        self.assertEqual([atlas.settlement_of("KLAMPIAI", (x, 0)) for x in (4000, 20000)], [1, None])

    def test_whose_houses_stand_beside_a_road(self):
        near, far = lp.Settlement("A", (0, 0), 3, 9), lp.Settlement("B", (9000, 0), 3, 9)
        near.numbers = [((500, 60), 1), ((800, -70), 2), ((500, 400), 3)]
        homes = lp.Homes(lp.Atlas([near, far], []))
        for k, (x, i) in enumerate(((700, 1), (5000, 1), (650, -1))):                   # houses with a street, one of nobody
            homes.points.add((x, 90), "X", k)
            homes.number.append(k + 1)
            homes.home.append(i)
        houses = lp._Houses(homes, [near, far])
        self.assertEqual(houses.beside([((0, 0), (1000, 0))], 150.0), Counter({0: 2, 1: 1}))
        self.assertEqual(houses.beside([((0, 0), (1000, 0))], 500.0), Counter({0: 3, 1: 1}))
        self.assertEqual(houses.beside([((20000, 0), (20000, 9))], 500.0), Counter())

    def test_houses_that_stand_apart(self):
        houses = [((x, 0), n) for n, x in enumerate((0, 1400, 2900, 9000, 9100), 1)]
        self.assertEqual([[n for _, n in some] for some in lp._groups(houses)], [[1, 2, 3], [4, 5]])
        self.assertEqual(lp._middle([p for p, _ in houses]), (2900, 0))                 # a house, not the field between them

    def test_the_numbers_in_a_name_tell_streets_apart(self):
        key = lp.Stage._street_key
        self.assertEqual(key("VASARIO 16-OSIOS GATVE"), key("VASARIO 16 OSIOS GATVE"))
        self.assertEqual(len({key(name) for name in ("VERSLO GATVE", "VERSLO I GATVE", "VERSLO II GATVE", "DARZINU 1. LINIJA", "DARZINU 12. LINIJA")}), 5)
        self.assertEqual(key("V. KREVES GATVE")[1], ())                                 # an initial is no number

    def test_houses_by_squares_of_the_map(self):
        houses = [((x * 401, y * 401), 1) for x in range(5) for y in range(5)] + [((10, 10), 2)]
        self.assertEqual(sorted(map(len, lp._squares(houses))), [1] * 24 + [2])
        many = [((x * 401, y * 401), 1) for x in range(20) for y in range(20)]          # 400 squares: larger ones
        self.assertTrue(10 < len(lp._squares(many)) <= lp.MOST_RECORDS)
        self.assertEqual(sum(map(len, lp._squares(many))), 400)


class BookTests(unittest.TestCase):
    """Lists written again in a session made by hand."""

    def book(self, records: list) -> lp.Book:
        with mock.patch.object(lp, "Session", lambda lit, first, last: session(records)):
            return lp.Book(None, 5, 5)

    def test_a_list_grows_from_a_page_to_an_index(self):
        old = page(["BALTAI", "KELIAI", "SODAI"], 1)
        b = self.book([Record(lu.TOWN, [Field(57, 0, 1), Field(54, 7, Ref(5, 1))]), old])
        s, items = b.s, list(old.items)
        lst = lu.PagedList(s, Ref(5, 1))
        entries = [(text, item, None) for text, _, item in lst.entries()]
        for text in words("KA", 60):
            entries.append((text, lp.Stage._item(Ref(9, 9)), None))
        entries.sort(key=lambda e: s.key(e[0]))
        records = b.relist(lu.PAGE, lu._To(b.run[0]), entries, lst)
        self.assertEqual([r.type for r in records[:2]], [lu.INDEX, lu.PAGE])
        self.assertIn(old, records)                                         # the old page stays, under the index
        self.assertEqual(old.get(56), 0)
        self.assertIs(s.heads[id(old)], records[0])                         # and who came to the list by it comes to the index
        self.assertEqual([len(r.items) for r in records if r.type == lu.PAGE][0], 1)
        for item, name in zip(items, ("BALTAI", "KELIAI", "SODAI")):        # an old item is the same item, on its page
            on = s.holder[id(item)]
            self.assertEqual(s.page_raws(on)[[x is item for x in on.items].index(True)], name.encode())
        b.replace([old], records)
        run = b.order()
        self.assertEqual(run[1:], records)
        # read back as a list: it follows the rule
        s.blocks[5].records[:] = run + s.blocks[5].records[-1:]
        for r in run:
            s.where[id(r)] = lp.NEW
        s.blocks[lp.NEW].records = s.blocks[5].records
        again = lu.PagedList(s, lu._To(records[0]))
        self.assertTrue(again.index_matches() and again.simple())
        self.assertEqual([e[0] for e in again.entries()], [e[0] for e in entries])
        with self.assertRaisesRegex(LitError, "accented"):
            b.relist(lu.PAGE, lu._To(b.run[0]), entries + [("ÕIE", lp.Stage._item(Ref(9, 9)), None)], lst)

    def test_new_records_follow_what_they_were_put_after(self):
        a, z = page(["A"], 1), page(["Z"], 1)
        b = self.book([a, z])
        new = [b.make(lp.CENTRE, [(533, 0, k)]) for k in range(3)]
        b.after[id(a)] += new[:2]
        b.after[id(new[0])].append(new[2])
        self.assertEqual(b.order(), [a, new[0], new[2], new[1], z])
        b.after[id(Record(lp.CENTRE))].append(new[0])
        with self.assertRaises(LitError):
            b.order()

    def test_what_follows_a_list_follows_the_list_in_its_place(self):
        """A commune's last record may be a list that is written again with more pages: the
        old page is then not the last one any more."""
        old, more, z = page(["A"], 1), page(["B"]), page(["Z"], 1)
        b = self.book([Record(lu.TOWN, [Field(57, 0, 1)]), old, z])
        b.replace([old], [old, more])
        family = [b.make(lp.CENTRE, [(533, 0, 1)])]
        b.follow(old, family)
        self.assertEqual(b.order()[1:], [old, more] + family + [z])

    def test_fields_go_where_the_schema_has_them(self):
        t = Record(lu.TOWN, [Field(57, 0, 0), Field(102, 0, Ref(5, 0)), Field(62, 0, (1, 1)), Field(533, 0, 7),
                             Field(54, 16, lp.NO_REF)])
        b = self.book([t])
        b.put(t, 34, 0, (1, 1), lp.TOWN_FIELDS)
        b.put(t, 54, 6, Ref(5, 0), lp.TOWN_FIELDS)
        self.assertEqual([(f.id, f.sub) for f in t.fields], [(57, 0), (102, 0), (34, 0), (62, 0), (533, 0), (54, 6), (54, 16)])


class RecordTests(unittest.TestCase):
    """Street records of a session made by hand."""

    def setUp(self):
        self.street = lambda: Record(lu.STREET, [Field(34, 0, (1, 1)), Field(85, 0, 0)])
        self.run = [Record(lu.TOWN, [Field(57, 0, 1)])] + [self.street() for _ in range(4)]
        self.stage = object.__new__(lp.Stage)
        with mock.patch.object(lp, "Session", lambda lit, first, last: session(self.run)):
            self.stage.book = lp.Book(None, 5, 5)
        self.stage.s = self.stage.book.s
        self.stage.front, self.stage.behind, self.stage.runs = {}, defaultdict(list), {}

    def test_no_group_in_front_of_the_records_of_another_commune(self):
        """MEZA IELA of Latvia's Madona is a record of Lazdona's: a second one of Madona cannot follow it."""
        stage, new = self.stage, self.stage.book.make(lu.STREET, [(34, 0, (9, 9)), (85, 0, 0)])
        stage.records = range(3, 5)                             # the last two are the commune's
        self.assertIsNone(stage._in_a_row(None, [self.run[1]], [new]))
        self.assertIs(stage._in_a_row(None, [self.run[1]], []), self.run[1])        # it alone needs no group
        self.assertFalse(stage.front or stage.behind)
        group = stage._in_a_row(None, self.run[3:5], [new])
        self.assertEqual((group.get(69), stage.front[id(self.run[3])], stage.behind[id(self.run[4])]), (3, [group], [new]))

    def test_a_new_record_with_a_number_of_the_disc_s_goes_in_front(self):
        """The unit takes the first of two: the disc's stands far from the house, the new one beside it."""
        stage, numbers = self.stage, lambda *n: Field(52, 10, house_struct(set(n)))
        old, (beside, other) = self.run[3:5], [stage.book.make(lu.STREET, [(34, 0, (9, k)), (85, 0, 0)]) for k in (1, 2)]
        for r, some in ((old[0], (1, 7)), (old[1], (12,)), (beside, (7,)), (other, (9,))):
            r.fields.append(numbers(*some))
        stage.records, stage.longer, groups = range(1, 5), {}, []
        members = [f.value.record for it in stage._group(old + [other, beside], groups).record.items for f in it]
        self.assertEqual([id(r) for r in members], [id(r) for r in (beside, *old, other)])
        group = stage._in_a_row(None, old, [other, beside])
        self.assertEqual((stage.front[id(old[0])], stage.behind[id(old[1])]), ([group, beside], [other]))
        self.assertIs(group.get(87).record, beside)
        theirs = Record(lu.GROUP, [Field(69, 0, 2), Field(87, 0, Ref(5, 3))])       # a group that the disc has in front of them
        stage.front.clear()
        stage.behind.clear()
        with mock.patch.object(stage.s, "following", lambda record, n: old):
            self.assertIs(stage._in_a_row(theirs, old, [other, beside]), theirs)
        self.assertEqual((stage.behind[id(theirs)], stage.behind[id(old[1])], theirs.get(87).record), ([beside], [other], beside))

    def test_whose_it_is_in_the_lists_of_two_communes(self):
        stage, r = self.stage, self.run[1]
        madona, lazdona, here, there = (lp._Town(Record(lu.TOWN), name) for name in ("MADONA", "LAZDONA", "HERE", "THERE"))
        here.commune, there.commune = madona, lazdona
        for c, place in ((madona, here), (lazdona, there)):
            c.streets = mock.Mock(sets_of={id(r): [0]}, localities=[(place.record, None)])
        stage.towns, stage.owner = {id(t.record): t for t in (madona, lazdona, here, there)}, {id(r): there}
        self.assertEqual([stage._stands_for(c, r).name for c in (madona, lazdona)], ["HERE", "THERE"])
        self.assertEqual([stage._stands_for(c, self.run[2]).name for c in (madona, lazdona)], ["MADONA", "LAZDONA"])    # nobody's
        madona.streets.sets_of = {}
        self.assertEqual(stage._stands_for(madona, r).name, "THERE")

    def test_a_part_of_a_city_keeps_its_street_in_the_set(self):
        """LIUCIJANAVOS GATVE stands under SILAINIAI, a part of Kaunas, and under two postcodes. The city
        gets no entry with a piece of it; it does with a record that a postcode alone leads to."""
        stage, (part, postcode) = self.stage, self.run[1:3]
        city, silainiai = lp._Town(self.run[0], "KAUNAS"), lp._Town(self.run[4], "SILAINIAI")
        city.locals = [silainiai]
        city.streets = mock.Mock(_records=lambda ref: list(ref))
        stage.owner = {id(r): city for r in (part, postcode)}
        entries = lambda lst: [("SILAINIAI", [Field(60, 0, [part])], None), ("54306", [Field(60, 0, [part, postcode])], None)]
        with mock.patch.multiple(stage, create=True, _entries=entries, _member=lambda name: None, _group=lambda records, groups: records):
            self.assertIsNone(stage._set_entries(city, object(), {"KAUNAS": [part]}, []))
            told = stage._set_entries(city, object(), {"KAUNAS": [part, postcode]}, [])
        self.assertEqual([(name, [id(r) for r in it[-1].value]) for name, it, _ in told],
                         [("SILAINIAI", [id(part)]), ("54306", [id(part), id(postcode)]), ("KAUNAS", [id(postcode)])])

    def writer(self) -> tuple:
        """(a stage that can write numbers, the records that it makes)"""
        stage, made = self.stage, []
        stage.town = lp._Town(self.run[0], "TOWN")
        stage.owner, stage.count, stage.placed = {id(r): stage.town for r in self.run[1:]}, Counter(), {}

        def new_street(t, text, spot, crossing, whole):
            r = stage.book.make(lu.STREET, [(34, 0, spot), (85, 0, 0)])
            stage.owner[id(r)] = t
            made.append((text, r, spot))
            self.assertTrue(whole and t is stage.town)
            return made[-1]
        stage._new_street = new_street
        return stage, made

    @mock.patch.object(lp, "MOST_ITEMS", 137)
    def test_more_numbers_than_a_record_holds(self):
        """300 farms with every fifth number, each on a link of its own: records of ``MOST_ITEMS``
        at most, each with the houses around it, and every number once."""
        stage, made = self.writer()
        houses = [((40 * n, 0), 5 * n, (n, True)) for n in range(1, 301)]
        stage._add_numbers("X", houses, [("X", self.run[1], (0, 0))], lambda p: p)
        records = [("X", self.run[1], (0, 0))] + made
        self.assertEqual((len(made), stage.count["records_for_more_numbers"]), (3, 3))
        self.assertEqual(sorted(n for _, r, _ in records for n in lu._numbers(r)), [n for _, n, _ in houses])
        for _, r, (x, _) in records:
            self.assertLessEqual(len(r.get(52, 10).items), lp.MOST_ITEMS)
            self.assertLess(max(abs(8 * n - x) for n in lu._numbers(r)), 6100)
        self.assertEqual(stage.count["house_numbers_added"], 300)

    def test_a_range_is_the_houses_on_one_side_of_a_link(self):
        """The disc's 1 to 31 leads every number to number 1. The houses that are known leave it, in
        two goes, for the street comes in two pieces; the others stay together."""
        stage, _ = self.writer()
        r = self.run[1]
        r.fields.append(Field(52, 10, house_struct(range(1, 32, 2))))
        ranges = lambda: [(a, b) for a, b, _ in house_numbers(r.get(52, 10))]
        near = [("X", r, (0, 0))]
        stage._add_numbers("X", [((9, 0), 5, "a"), ((20, 0), 7, "a"), ((90, 0), 9, "b"), ((95, 0), 2, "c")], near, None)
        self.assertEqual(ranges(), [(1, 3), (2, 2), (5, 7), (9, 9), (11, 31)])
        stage._add_numbers("X", [((900, 0), 31, "d"), ((910, 0), 33, "d"), ((900, 5), 5, "d")], near, None)
        self.assertEqual(ranges(), [(1, 3), (2, 2), (5, 7), (9, 9), (11, 29), (31, 33)])
        self.assertEqual(stage.count["house_numbers_added"], 2)         # 2 and 33


LIT = "ED722a.LIT"


def disc_lit() -> tuple:
    """(the disc's LIT, its reverse index)"""
    from tests.support import member, member_range, require_iso
    from tests.test_lit_move import DIRECTORY_END
    from ntg1.lit import LitFile
    from ntg1.lit_country import default_index_cache
    require_iso()
    head = member_range(LIT, 0, DIRECTORY_END)

    def read(off, n):
        return head[off:off + n] if off + n <= len(head) else member_range(LIT, off, n)
    lit = LitFile(read, member(LIT).size)
    cache = default_index_cache(lit)
    if not os.path.exists(cache):
        raise unittest.SkipTest("the LIT's reverse index is not cached (lit_country.incoming_index)")
    with open(cache, "rb") as f:
        return lit, pickle.load(f)


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lit, cls.incoming = disc_lit()
        cls.blocks = lu.country_blocks(cls.lit, "LV")

    def stage(self) -> lp.Stage:
        return lp.Stage(self.lit, *self.blocks, lp.Atlas([], []), lu.Roads(), lu.Roads(), Counter())

    def test_the_original_follows_the_rule(self):
        """Every list of Latvia's places, centres and streets."""
        b = lp.Book(self.lit, *self.blocks)
        lists = [lu.PagedList(b.s, r.get(54, sub)) for r in b.run if r.type in (2, lu.TOWN)
                 for sub in (4, 6, 7) if r.get(54, sub)]
        self.assertGreater(len(lists), 900)
        self.assertTrue(all(b.laid_out(lst) and lst.index_matches() for lst in lists))

    def test_settlements_in_latvia(self):
        """Made-up settlements between Latvia's places: two of one new name, one named
        like a place of the disc 20 km away, one that the disc has, one with village
        addresses and one with a street of its own."""
        stage = self.stage()
        named = sorted((t for t in stage.towns.values() if t.spot and t is not t.commune and len(t.texts) == 1
                        and len(stage.names[t.name].places) == 1), key=lambda t: t.name)
        here, there = named[0], max(named, key=lambda t: lp.distance_m(t.spot, named[0].spot))
        at = lambda t, dx, dy: (t.spot[0] + dx, t.spot[1] + dy)
        items = [lp.Settlement("NAUJASODIS", at(here, 300, 0), 3, 40), lp.Settlement("NAUJASODIS", at(there, 0, 300), 3, 9),
                 lp.Settlement(here.name, at(there, 500, 500), 2, 5), lp.Settlement(here.name, at(here, 20, 20), 3, 70),
                 lp.Settlement("ZEMOJI", at(here, -400, 90), 3, 12)]
        items[4].numbers = [(items[4].point, n) for n in (1, 3, 4)]
        atlas = lp.Atlas(items, [])
        homes = lp.Homes(atlas)
        homes.points.add(items[0].point, "Beržų gatvė", 0)
        homes.number.append(8)
        homes.home.append(0)
        blocks, stats = lp.enter(self.lit, *self.blocks, (atlas, homes), dict(self.incoming), {})
        self.assertEqual((stats["places_added"], stats["on_the_disc"], stats["street_records_added"]), (4, 1, 2))
        self.assertEqual((stats["named_with_their_commune"], stats["places"]["places"]), (1, 834 + 4))
        self.assertEqual((stats["places"]["settlements_found"], stats["places"]["settlements_within_100_m"]), (5, 5))
        after = lu.Patched(self.lit, blocks)
        self.assertEqual(lu.country_blocks(after, "LV"), tuple(stats["blocks"]))
        s = lu.Session(after, *stats["blocks"])
        towns = lu.PagedList(s, s.blocks[s.first].records[0].get(54, 4))
        found = {text: item for text, _, item in towns.entries()}
        both = lu.PagedList(s, found["NAUJASODIS"][-1].value)               # two places: told apart by their communes
        self.assertEqual(sorted(t for t, _, _ in both.entries()), sorted({here.commune.name, there.commune.name}))
        village = s.hit(found["ZEMOJI"][-1].value)[0]
        streets = lu.PagedList(s, village.get(54, 7))
        self.assertEqual([t for t, _, _ in streets.entries()], ["ZEMOJI"])  # its houses are a street of its name
        self.assertEqual(lu._numbers(s.hit(streets.pages[0].items[0][-1].value)[0]), {1, 3, 4})
        # the disc's place keeps its name for itself, the farm 20 km away is told apart by its commune
        aside = "%s (%s)" % (here.name, there.commune.name)
        for text, st in ((here.name, items[3]), (aside, items[2])):
            r = s.hit(found[text][-1].value)[0]
            self.assertEqual(r.type, lu.TOWN)
            self.assertLess(lp.distance_m(s.native(r, r.get(34)) if r.get(34) else here.spot, st.point), 100)
            self.assertIs(s.hit(r.get(102))[1], found[text])                # and that is the name it shows

    def test_a_country_at_the_end_of_the_file(self):
        """It is entered where it is, also when it then needs fewer blocks, and a second time."""
        from ntg1.lit_move import block_count, relocate
        moved, (first, last), incoming = relocate(self.lit, *self.blocks, 0, self.incoming)
        lit, places = lu.Patched(self.lit, moved), 834
        for name in ("NAUJASODIS", "ZEMOJI"):
            town = next(t for t in lp.Stage(lit, first, last, lp.Atlas([], []), lu.Roads(), lu.Roads(), Counter()).communes if t.spot)
            atlas = lp.Atlas([lp.Settlement(name, (town.spot[0] + 300, town.spot[1]), 3, 40)], [])
            blocks, stats = lp.enter(lit, first, last, (atlas, lp.Homes(atlas)), incoming, {})
            places += 1
            self.assertEqual((stats["blocks"][0], stats["places"]["places"]), (first, places))
            lit, last = lu.Patched(lit, blocks), stats["blocks"][1]
            self.assertLess(max(max(sources, default=0) for sources in incoming.values()), block_count(lit))
            self.assertLess(max(incoming), block_count(lit))

    def test_a_town_whose_node_is_far_from_the_disc_s_centre(self):
        """It is the commune all the same if both are in one area; entered a second time it would
        take the streets of the disc's (Jurmala)."""
        stage = self.stage()
        town = next(t for t in sorted(stage.communes, key=lambda t: t.name) if t.spot and len(t.texts) == 1 and len(stage.names[t.name].places) == 1)
        x, y = town.spot
        whole = [("", box(x - 9000, y - 9000, x + 9000, y + 9000))]
        halves = [("", box(x - 9000, y - 9000, x + 1000, y + 9000)), ("", box(x + 1000, y - 9000, x + 9000, y + 9000))]
        beside = [("", box(x - 9000, y - 9000, x + 1500, y + 9000)), ("", box(x + 1500, y - 9000, x + 9000, y + 9000))]
        for levels, rank, off, missing in (([whole], 4, 4000, []), ([halves], 4, 4000, [0]), ([whole], 3, 4000, []), ([halves], 3, 4000, [0]),
                                           ([[], whole], 3, 4000, [0]), ([[], whole], 4, 4000, []),         # a village: in the commune's own area
                                           ([whole], 3, 2000, []), ([beside, whole], 3, 2000, []), ([beside, beside], 3, 2000, [0])):
            stage.atlas = lp.Atlas([lp.Settlement(town.name, (x + off, y), rank, 9000)], levels)
            town.node, town.zones = None, stage.atlas.zones((x, y))
            stage.match()
            self.assertEqual(stage.missing, missing)
            moved = off == 4000 and not missing
            self.assertEqual((town.spot, stage._centres_of(town)[town.name]), ((x + 4000 * moved, y),) * 2)
            if moved:
                stage._move_centre(town, (x, y))
        # the town, and not the village of its name that is nearer to the disc's centre
        stage.atlas = lp.Atlas([lp.Settlement(town.name, (x + 400, y), 3, 90), lp.Settlement(town.name, (x + 700, y), 4, 900)], [whole])
        town.node, town.zones = None, stage.atlas.zones((x, y))
        stage.match()
        self.assertEqual((town.node, stage.missing), (1, [0]))
        atlas = lp.Atlas([lp.Settlement(town.name, (x + 4000, y), 4, 9000)], [whole])         # to the end
        _, stats = lp.enter(self.lit, *self.blocks, (atlas, lp.Homes(atlas)), dict(self.incoming), {})
        self.assertEqual((stats["centres_of_towns_moved"], stats.get("places_added", 0), stats["places"]["places"],
                          stats["places"]["settlements_within_100_m"]), (1, 0, 834, 1))

    def test_which_places_keep_their_name(self):
        """``Stage._beside_its_namesake``: only the smaller namesake of a single place."""
        stage = self.stage()
        one = next(t for t in sorted(stage.towns.values(), key=lambda t: t.name) if len(stage.names[t.name].places) == 1)
        two = next(t for t in stage.towns.values() if len(stage.names[t.name].places) == 2)
        far = next(c for c in stage.communes if c is not one.commune and c.name != one.name)
        x, y = stage._place(far)
        named = lambda name, rank, people, c=far: stage._beside_its_namesake(lp.Settlement(name, (x, y), rank, people), c)
        self.assertEqual(named(one.name, 3, 90), "%s (%s)" % (one.name, far.name))      # no settlement is the disc's place, as SESKINE
        stage.atlas = lp.Atlas([lp.Settlement(one.name, (x + 9000, y), 3, 50), lp.Settlement("BIG", (x + 5000, y), 4, 900),
                                lp.Settlement("FARM", (x, y + 100), 1, 2)], [])
        one.node = 0
        self.assertEqual(named(one.name, 2, 80), "%s (%s)" % (one.name, far.name))
        self.assertEqual(named(one.name, 3, 50), "%s (%s)" % (one.name, far.name))
        self.assertEqual(named(one.name, 3, 51), one.name)                  # the larger one: the unit asks
        self.assertEqual(named(one.name, 4, 0), one.name)
        self.assertEqual(named(two.name, 1, 0), two.name)                   # the original has the question already
        self.assertEqual(named("NOWHERE ELSE", 1, 0), "NOWHERE ELSE")
        far.name = one.name                                                 # in the commune of the namesake itself
        self.assertEqual(named(one.name, 2, 10), "%s (BIG)" % one.name)


def road(name, *points) -> list:
    """The built roads from point to point."""
    return [(a, b, 0, (), {"name": name, "highway": "residential"} if name else {}) for a, b in zip(points, points[1:])]


class StreetTests(unittest.TestCase):
    """Made-up villages with streets and houses around some streets of the disc in Latvia:
    NERETAS IELA, that no locality has; MIERA IELA, which the set of its name has under its
    commune, AKNISTE; the two that ``MILENBAHA`` names, in LAIDZE and in its village
    ZVIRGZDI; and one of a locality (``theirs``)."""

    MILENBAHA = "KARLA MILENBAHA IELA"
    MARUPE = "OZOLU IELA"                       # in MARUPE and in a locality of it that is no settlement: a group of three

    @classmethod
    def setUpClass(cls):
        cls.lit, incoming = disc_lit()
        first, last = lu.country_blocks(cls.lit, "LV")
        stage = lp.Stage(cls.lit, first, last, lp.Atlas([], []), lu.Roads(), lu.Roads(), Counter())
        cls.was = {}                            # street -> (position, numbers) on the disc
        for commune, street in (("ABELI", "NERETAS IELA"), ("AKNISTE", "MIERA IELA"), ("LAIDZE", cls.MILENBAHA)):
            c = next(t for t in stage.communes if t.name == commune)
            item, records = next((n[2], n[3]) for n in c.streets.names if n[0] == street)
            lst = stage._set_at(item[-1].value)
            if lst is not None:
                records = next(c.streets._records(it[-1].value) for name, it, _ in stage._entries(lst) if name == commune)
            cls.was[street] = (stage.book.native(records[0], records[0].get(34)), lu._numbers(records[0]))
        c, cls.theirs, record = next(
            (c, text, r) for c in stage.communes if c.streets is not None and c.streets.usable
            for text, _, _, records in c.streets.names if text.endswith(" IELA") and len(records) == 1
            for r in records if c.streets.sets_of.get(id(r)))
        cls.owner = stage.towns[id(c.streets.localities[c.streets.sets_of[id(record)][0]][0])].name
        cls.was[cls.theirs] = (stage.book.native(record, record.get(34)), lu._numbers(record))
        x, y = cls.was["NERETAS IELA"][0]
        spot = {k: at for k, (at, _) in cls.was.items()}
        by = lambda street, dx, dy=0: (spot[street][0] + dx, spot[street][1] + dy)
        village = next(t for t, _, _ in stage.names["ZVIRGZDI"].places if t.commune.name == "LAIDZE")
        cls.at = at = {
            "SENAJI": (x + 300, y), "JAUNAJI": (x, y - 3500), "PIRMAJI": (x, y + 4000), "OTRAJI": (x + 3000, y + 4000),
            "MALAJI": (x - 4000, y), "DVINAJI": (x - 3000, y + 3500), "KATRAJI": by("MIERA IELA", 0, 100),
            "BLAKUSI": by(cls.theirs, 0, 200), "ZVIRGZDI": village.spot or stage._place(village)}
        town = next(t for t in stage.communes if t.name == "MARUPE")
        records = next(n[3] for n in town.streets.names if n[0] == cls.MARUPE)
        spots = [stage.book.native(r, r.get(34)) for r in records]
        assert len(records) == 3 and len({tuple(town.streets.sets_of.get(id(r), ())) for r in records}) == 2
        at["MARUPE"] = stage._place(town)
        # two names that each lead to a group of two records, in two villages
        both = {}
        for commune, street in (("SILMALAS PAGASTS", "PREILU IELA"), ("SAUNAS PAGASTS", "VAINODES IELA")):
            c = next(t for t in stage.communes if commune in t.texts)
            for r in next(n[3] for n in c.streets.names if n[0] == street):
                place = stage.towns[id(c.streets.localities[c.streets.sets_of[id(r)][0]][0])]
                both[place.name] = street, stage.book.native(r, r.get(34))
                at[place.name] = stage._place(place)
        # a street of a locality whose own road has no name now, with a new village 350 m north of it
        c = next(t for t in stage.communes if any(x.name == "SVELBERGIS" for x in t.locals))
        record = next(r for n in c.streets.names if n[0] == "BRIVIBAS IELA" for r in n[3]
                      if any(stage.towns[id(c.streets.localities[k][0])].name == "SVELBERGIS" for k in c.streets.sets_of.get(id(r), ())))
        cls.was["BRIVIBAS IELA"] = bx, by_ = stage.book.native(record, record.get(34)), lu._numbers(record)
        at["ZIEMELAJI"] = nx, ny = bx[0], bx[1] + 350
        # NERETAS IELA is one record in the lists of two communes, a new village in each; a commune without a street list
        abeli = stage._place(next(t for t in stage.communes if t.name == "ABELI"))      # SENAJI is in the other one
        at["ABELAJI"] = abeli[0] + 300, abeli[1]
        bare = next(t for t in stage.communes if t.record.get(54, 7) is None and t.locals)
        at["KLUSAJI"] = kx, ky = bare.spot[0] + 400, bare.spot[1]
        cls.bare = bare.name
        at["VIENAJI"], at["GALAJI"] = (x + 9000, y), (x + 9000, y + 350)         # a street of one name in each, 350 m apart
        # a street of the town of APE whose record the set of its name has by the postcode 4337 alone
        town = next(t for t in stage.communes if t.name == "APE")
        lst = stage._set_at(next(n[2] for n in town.streets.names if n[0] == "UPES IELA")[-1].value)
        told = {name: town.streets._records(it[-1].value) for name, it, _ in stage._entries(lst)}
        record = next(r for r in told["4337"] if not any(r is x for x in told["APE"]))
        cls.upes, at["APE"] = stage.book.native(record, record.get(34)), town.spot
        # a street of the disc whose road is 350 m from its record now, and a house still beside the record
        cls.moving, spot_, cls.moved = next(
            (text, stage.book.native(records[0], records[0].get(34)), sorted(lu._numbers(records[0]) or ()))
            for c in stage.communes for text, _, _, records in c.streets.names
            if len(records) == 1 and len(lu._numbers(records[0]) or ()) > 5 and text.endswith(" IELA") and text not in cls.was
            and not c.streets.sets_of.get(id(records[0])) and not any(n[0] == text for d in stage.communes if d is not c for n in d.streets.names))
        at["KELAJI"] = mx, my = spot_[0], spot_[1] + 30
        cls.farm = fx, fy = x - 9000, y         # a village without street names
        cls.places = [lp.Settlement(name, point, 3, 10) for name, point in at.items()]
        cls.places.append(lp.Settlement("TOLIMAJI", cls.farm, 3, 10))
        cls.places[-1].numbers = [((fx, fy + 900), 1), ((fx + 20, fy + 940), 2), ((fx + 10, fy + 60), 3)]
        cls.places.append(lp.Settlement("DVINAJI", (x - 3000, y + 6500), 3, 10))        # two of a name in one commune
        homes, number = lp.Homes(lp.Atlas(cls.places, [])), {name: i for i, name in enumerate(at)}
        for i, dy in ((number["DVINAJI"], 3500), (len(cls.places) - 1, 6500)):          # each with a street of one name too
            for n in (1, 3, 5):
                homes.points.add((x - 3000, y + dy + 30), "Dvinu iela", len(homes.number))
                homes.number.append(n)
                homes.home.append(i)
        for name, (street, (px, py)) in both.items():   # 961 in one and 962 in the other village; 961 in both
            n = 962 if name == "STIKANI" else 961
            for dx, k in ((20, n), (0, n + 10)):
                homes.points.add((px + dx, py + 20), street.title(), len(homes.number))
                homes.number.append(k)
                homes.home.append(number[name])
        for name, street, point, numbers in (
                ("JAUNAJI", "Neretas iela", at["JAUNAJI"], (5, 7)),
                ("SENAJI", "Neretas iela", (x + 90, y + 40), (991,)), ("ABELAJI", "Neretas iela", (x - 150, y + 40), (951, 953)),
                ("VIENAJI", "Testa iela", (x + 9000, y + 30), (1, 3, 5)), ("GALAJI", "Testa iela", (x + 9000, y + 380), (1, 3, 7)),
                ("ZIEMELAJI", "Brivibas iela", (nx, ny + 30), (84, 981)), ("KLUSAJI", "Skolas iela", (kx, ky + 30), (5, 7)),
                *(("JAUNAJI", "Gala iela", (x + 700 + 100 * k, y - 3500), (k + 1,)) for k in range(12)),     # a row beyond a road's end
                ("PIRMAJI", "Gara iela", (x, y + 4030), (1, 2, 3)),
                ("PIRMAJI", "Gara iela", (x + 30, y + 8000), (99,)),
                ("OTRAJI", "Gara iela", (x + 3000, y + 4030), (1, 2, 4)),
                ("PIRMAJI", "Skersu iela", (x - 200, y + 3900), (10,)),
                ("OTRAJI", "Tala iela", (x + 3000, y + 4500), (6, 8)),
                ("SENAJI", "Divu iela", (x + 900, y - 900), (1,)),
                ("SENAJI", "Divu iela", (x + 900, y + 1500), (2,)),
                ("MALAJI", "Lauku iela", (x - 4000, y - 400), (31, 33)), ("MALAJI", "Lauku iela", (x - 4000, y + 500), (32,)),
                ("SENAJI", "Neretas iela", (x + 300, y - 900), (992,)),                   # far from its street
                ("PIRMAJI", "Cita iela", (x + 2000, y + 5250), (21, 22)),
                ("OTRAJI", "Cita iela", (x + 2050, y + 5150), (23,)),
                ("KATRAJI", "Miera iela", by("MIERA IELA", 60, 30), (993,)), ("APE", "Upes iela", (cls.upes[0] + 50, cls.upes[1] + 40), (995,)),
                ("BLAKUSI", cls.theirs, by(cls.theirs, 50, 50), (977,)),
                ("ZVIRGZDI", cls.MILENBAHA, by(cls.MILENBAHA, 50, 50), (979,)),
                ("MARUPE", cls.MARUPE, (spots[0][0] + 20, spots[0][1] + 20), (971,)),
                ("MARUPE", cls.MARUPE, (spots[0][0] + 5000, spots[0][1]), (972,))):       # and 4 km away, without a road
            for n in numbers:
                homes.points.add(point, street, len(homes.number))
                homes.number.append(n)
                homes.home.append(number[name])
        for i, n in enumerate(cls.moved[:4]):
            homes.points.add((mx + 10 * i, my + (330 if i else -20)), cls.moving.title(), len(homes.number))
            homes.number.append(n)
            homes.home.append(number["KELAJI"])
        across = lambda name, a, b, wide=200: road(name, (a - wide, b), (a + wide, b))
        roads = sum((
            across("Neretas iela", x, y - 3500), across("Neretas iela", x, y),
            across("Testa iela", x + 9000, y), across("Testa iela", x + 9000, y + 350),
            across("Dvinu iela", x - 3000, y + 3500), across("Dvinu iela", x - 3000, y + 6500),
            across(None, mx, my - 30), across(cls.moving.title(), mx, my + 320),
            across(None, *bx), across("Brivibas iela", nx, ny), across("Skolas iela", kx, ky),
            # one street through both villages, and 4 km north from the first
            road("Gara iela", (x, y + 4000), (x + 1500, y + 4000), (x + 3000, y + 4000)),
            road("Gara iela", (x, y + 4000), *[(x, y + k) for k in range(4250, 8001, 250)]),
            road("Skersu iela", (x, y + 4000), (x - 400, y + 3800)),
            across("Divu iela", x + 900, y - 900, 100), across("Divu iela", x + 900, y + 1500, 100),
            across("Tuksa iela", x + 2000, y + 5200, 100),                              # nobody lives there
            across("Miera iela", *spot["MIERA IELA"]), across("Upes iela", *cls.upes), across(cls.theirs, *spot[cls.theirs]),
            across(cls.MILENBAHA, *spot[cls.MILENBAHA]), across(cls.MARUPE, *spots[0]),
            *(across(street, *p) for street, p in both.values()),
            across(None, x - 4000, y + 200, 500), across(None, x - 4000, y - 420, 100),
            across(None, fx, fy + 10, 100), across(None, fx, fy + 950, 100)), [])
        roads += [((x - 4100, y + 20), (x - 3900, y + 20), 0, (), {"highway": "motorway"})]    # nearer to MALAJI
        report = {"a tile": {"roads": roads}}
        blocks = lu.lit_for_tiles(cls.lit, "LV", report, None, incoming, points=(lu.Points(), lu.Points()),
                                  settled=(lp.Atlas(cls.places, []), homes))
        cls.stats = report["entry"]
        cls.s = s = lu.Session(lu.Patched(cls.lit, blocks), *cls.stats["blocks"])
        cls.communes = {id(c.record): c for c in lu.communes(s)}
        cls.towns = {}
        for text, _, item in lu.PagedList(s, s.blocks[s.first].records[0].get(54, 4)).entries():
            r = s.hit(item[-1].value)[0]
            cls.towns[text] = [r] if r.type == lu.TOWN else [
                s.hit(it[-1].value)[0] for _, _, it in lu.PagedList(s, item[-1].value).entries()]

    def commune(self, name: str):
        """The commune of a place."""
        r = self.towns[name][0]
        return self.communes[id(r if r.get(57) == 1 else self.s.hit(r.get(521))[0])]

    def streets(self, name: str) -> dict:
        """{street: its records} of a locality's set."""
        lst = lu.PagedList(self.s, self.towns[name][0].get(54, 7))
        return {text: self.commune(name)._records(it[-1].value) for text, _, it in lst.entries()}

    def under(self, name: str, street: str):
        """What a street name leads to in the list of a place's commune: {place or postcode:
        its records} where that is a set, else the record that it is."""
        c = self.commune(name)
        ref = next(item[-1].value for text, _, item, _ in c.names if text == street)
        head = self.s.hit(ref)[0]
        if head.type not in (lu.SET, lu.INDEX):
            return head
        return {text: c._records(it[-1].value) for text, _, it in lu.PagedList(self.s, ref).entries()}

    def place(self, r) -> tuple:
        return self.s.native(r, r.get(34))

    def numbers(self, records: list) -> list:
        return [lu._numbers(r) for r in records]

    def test_villages_along_one_road_have_a_street_each(self):
        first, other = self.streets("PIRMAJI")["GARA IELA"], self.streets("OTRAJI")["GARA IELA"]
        self.assertEqual(self.numbers(other), [{1, 2, 4}])
        self.assertEqual(sorted(map(sorted, self.numbers(first))), [[1, 2, 3], [99]])   # one more 4 km up the road
        self.assertFalse({id(r) for r in first} & {id(r) for r in other})
        x, y = self.at["OTRAJI"]
        self.assertLess(lp.distance_m(self.place(other[0]), (x, y)), 20)
        self.assertLess(lp.distance_m(self.place(next(r for r in first if 99 in lu._numbers(r))), (x - 3000, y + 4000)), 60)
        told = self.under("OTRAJI", "GARA IELA")
        self.assertEqual({k: {id(r) for r in rs} for k, rs in told.items()},
                         {"PIRMAJI": {id(r) for r in first}, "OTRAJI": {id(r) for r in other}})

    def test_a_record_that_no_locality_had_goes_to_the_village_whose_house_is_nearest(self):
        """And the village 3.5 km away gets one of its own. A house 900 m from its street has a
        record beside it: the unit finds no road of the name there."""
        spot, had = self.was["NERETAS IELA"]
        records, new = self.streets("SENAJI")["NERETAS IELA"], self.streets("JAUNAJI")["NERETAS IELA"]
        self.assertEqual(sorted(map(sorted, self.numbers(records))), sorted([sorted(had | {991}), [992]]))
        old = next(r for r in records if 991 in lu._numbers(r))
        self.assertLess(lp.distance_m(self.place(old), spot), 40)
        self.assertEqual(self.numbers(new), [{5, 7}])
        self.assertLess(lp.distance_m(self.place(new[0]), self.at["JAUNAJI"]), 40)
        self.assertEqual({k: {id(r) for r in rs} for k, rs in self.under("SENAJI", "NERETAS IELA").items()},
                         {"SENAJI": {id(r) for r in records}, "JAUNAJI": {id(new[0])}})

    def test_a_record_of_another_locality_stays_its_own(self):
        """With the numbers that it had: the house names the new village."""
        old, new = self.streets(self.owner)[self.theirs], self.streets("BLAKUSI")[self.theirs]
        self.assertEqual((self.numbers(old), self.numbers(new)), ([self.was[self.theirs][1]], [{977}]))
        self.assertIsNot(old[0], new[0])
        self.assertEqual({k: [id(r) for r in rs] for k, rs in self.under("BLAKUSI", self.theirs).items()},
                         {self.owner: [id(old[0])], "BLAKUSI": [id(new[0])]})

    def test_a_record_stays_on_its_own_road(self):
        """With a street of its name 350 m away: neither a new record goes there, nor that of a
        locality whose own road has another name now."""
        for name, numbers in (("VIENAJI", {1, 3, 5}), ("GALAJI", {1, 3, 7})):
            record, = self.streets(name)["TESTA IELA"]
            self.assertEqual(lu._numbers(record), numbers)
            self.assertLess(lp.distance_m(self.place(record), self.at[name]), 40)
        spot, had = self.was["BRIVIBAS IELA"]
        (old,), (new,) = self.streets("SVELBERGIS")["BRIVIBAS IELA"], self.streets("ZIEMELAJI")["BRIVIBAS IELA"]
        self.assertEqual((lu._numbers(old), lu._numbers(new)), (had, {84, 981}))
        self.assertLess(lp.distance_m(self.place(old), spot), 30)
        self.assertLess(lp.distance_m(self.place(new), self.at["ZIEMELAJI"]), 40)

    def test_a_house_beside_the_old_place_of_a_record_that_moved(self):
        """The record goes to the road of its name, 350 m away, with all its numbers. The house beside
        its old place gets a record of its own, which goes before it: the unit takes the first of two."""
        first, old = self.streets("KELAJI")[self.moving]
        self.assertEqual((lu._numbers(first), lu._numbers(old)), ({self.moved[0]}, set(self.moved)))
        x, y = self.at["KELAJI"]
        self.assertLess(lp.distance_m(self.place(first), (x, y - 30)), 30)
        self.assertLess(lp.distance_m(self.place(old), (x, y + 320)), 30)

    def test_one_record_in_the_lists_of_two_communes(self):
        """It is one place's, and a village of the other commune on the same street has its own."""
        new, = self.streets("ABELAJI")["NERETAS IELA"]
        self.assertEqual(lu._numbers(new), {951, 953})
        self.assertFalse({951, 953} & set().union(*self.numbers(self.streets("SENAJI")["NERETAS IELA"])))
        c = self.commune("ABELAJI")
        self.assertIsNot(c, self.commune("SENAJI"))
        listed = {id(r) for n in c.names if n[0] == "NERETAS IELA" for r in n[3]}
        self.assertTrue({id(new)} | {id(r) for r in self.streets("SENAJI")["NERETAS IELA"] if 991 in lu._numbers(r)} <= listed)

    def test_a_commune_without_a_street_list_gets_one(self):
        c, (record,) = self.commune("KLUSAJI"), self.streets("KLUSAJI")["SKOLAS IELA"]
        self.assertEqual((c.usable, [n[0] for n in c.names]), (True, ["SKOLAS IELA"]))
        self.assertIn(self.towns[self.bare][0], [c.record])
        self.assertIs(self.under("KLUSAJI", "SKOLAS IELA"), record)
        self.assertEqual(lu._numbers(record), {5, 7})
        self.assertEqual(self.stats.get("streets_of_communes_without_a_usable_list", 0), 0)

    def test_the_set_of_a_name_has_the_village_in_place_of_the_commune(self):
        """MIERA IELA stood there under AKNISTE, and another record of it under a postcode;
        the first is in the new village now, and the postcode stays."""
        records = self.streets("KATRAJI")["MIERA IELA"]
        self.assertEqual(self.numbers(records)[0], self.was["MIERA IELA"][1] | {993})
        told = self.under("KATRAJI", "MIERA IELA")
        self.assertEqual({id(r) for r in told["KATRAJI"]}, {id(r) for r in records})
        self.assertIn("5208", told)
        self.assertNotIn(id(records[0]), {id(r) for r in told["5208"]})

    def test_a_town_s_street_that_the_set_of_its_name_had_by_a_postcode_alone(self):
        """It stands under the town's name too: the driver knows that and not the postcode."""
        told = self.under("APE", "UPES IELA")
        record, = [r for r in told["4337"] if 995 in lu._numbers(r)]
        self.assertIn(id(record), {id(r) for r in told["APE"]})

    def test_a_name_with_two_records_in_one_place_leads_to_a_group_in_front_of_them(self):
        group = self.under("SENAJI", "DIVU IELA")
        self.assertEqual((group.type, group.get(69), group.items), (lu.GROUP, 2, []))
        behind = self.s.following(group, 2)
        self.assertEqual(sorted(map(sorted, self.numbers(behind))), [[1], [2]])
        self.assertIs(self.s.hit(group.get(87))[0], behind[0])
        lst = lu.PagedList(self.s, self.towns["SENAJI"][0].get(54, 7))
        self.assertIs(next(self.s.hit(it[-1].value)[0] for text, _, it in lst.entries() if text == "DIVU IELA"), group)

    def test_a_street_through_the_parts_of_a_town_asks_for_none_of_them(self):
        """OZOLU IELA of MARUPE led to its three records, in two places, at once. So it does with one more."""
        group = self.under("MARUPE", self.MARUPE)
        self.assertEqual((group.type, group.get(69), group.items), (lu.GROUP, 4, []))
        c, records = self.commune("MARUPE"), self.s.following(group, 4)
        self.assertEqual([sorted({971, 972} & lu._numbers(r)) for r in records if {971, 972} & lu._numbers(r)], [[971], [972]])
        self.assertGreater(len({tuple(c.sets_of.get(id(r), ())) for r in records}), 1)

    def test_a_name_that_led_to_two_villages_at_once(self):
        """So it does while the numbers say which: PREILU IELA of ROGOVIKI and STIKANI. VAINODES IELA has
        number 961 in both of its villages now, so the unit has to ask."""
        group = self.under("ROGOVIKI", "PREILU IELA")
        self.assertEqual((group.type, group.get(69), group.items), (lu.GROUP, 2, []))
        self.assertEqual([{961, 962, 971, 972} & lu._numbers(r) for r in self.s.following(group, 2)], [{961, 971}, {962, 972}])
        told = self.under("PRIKULI", "VAINODES IELA")
        self.assertEqual({name: self.numbers(records) for name, records in told.items()}, {"PRIKULI": [{961, 971}], "SMELTERI": [{961, 971}]})

    def test_a_name_whose_set_has_one_place_left(self):
        """The commune's record is the village's now, by the house that names the village; no
        name of the original leads to a set of one place (0 of 1,051), so a group it is."""
        group = self.under("LAIDZE", self.MILENBAHA)
        self.assertEqual((group.type, group.get(69), group.items), (lu.GROUP, 2, []))
        c, records = self.commune("LAIDZE"), self.s.following(group, 2)
        self.assertEqual([979 in lu._numbers(r) for r in records].count(True), 1)
        self.assertIn(self.was[self.MILENBAHA][1] | {979}, self.numbers(records))
        self.assertEqual(len({k for r in records for k in c.sets_of[id(r)]}), 1)        # both are in the village's set

    def test_streets_that_cross(self):
        name = lambda it: self.s.name_text(*self.s.hit(it[0].value))
        gara = next(r for r in self.streets("PIRMAJI")["GARA IELA"] if 1 in lu._numbers(r))
        skersu, = self.streets("PIRMAJI")["SKERSU IELA"]
        self.assertEqual([name(it) for it in gara.items], ["SKERSU IELA"])
        self.assertEqual([name(it) for it in skersu.items], ["GARA IELA"])

    def test_houses_without_a_road_of_their_street(self):
        """The unit shows them where the record stands: on the road beside them, and those 900 m
        apart have a record each."""
        records = self.streets("OTRAJI")["TALA IELA"]
        self.assertEqual(self.numbers(records), [{6, 8}])
        self.assertLess(lp.distance_m(self.place(records[0]), self.at["OTRAJI"]), 5)
        x, y = self.at["MALAJI"]
        records = sorted(self.streets("MALAJI")["LAUKU IELA"], key=lambda r: self.place(r)[1])
        self.assertEqual(self.numbers(records), [{31, 33}, {32}])
        for r, dy in zip(records, (-420, 200)):
            self.assertLess(lp.distance_m(self.place(r), (x, y + dy)), 5)

    def test_one_record_where_a_road_ends(self):
        """The road point nearest to a row of houses 1.2 km long is the same for all: one record, not one a square."""
        record, = self.streets("JAUNAJI")["GALA IELA"]
        self.assertEqual(lu._numbers(record), set(range(1, 13)))

    def test_a_village_without_street_names(self):
        """Its houses are a street of its name, with a record on the road beside each of its two ends."""
        x, y = self.farm
        records = sorted(self.streets("TOLIMAJI")["TOLIMAJI"], key=lambda r: self.place(r)[1])
        self.assertEqual(self.numbers(records), [{3}, {1, 2}])
        for r, dy in zip(records, (10, 950)):
            self.assertLess(lp.distance_m(self.place(r), (x, y + dy)), 40)

    def test_a_street_without_houses(self):
        """It is the village's whose houses stand beside it, two to one, though the other's
        centre is nearer."""
        self.assertEqual(self.numbers(self.streets("PIRMAJI")["TUKSA IELA"]), [set()])
        self.assertNotIn("TUKSA IELA", self.streets("OTRAJI"))

    def test_a_place_stands_on_the_nearest_road(self):
        """Not on the motorway beside it."""
        r, (x, y) = self.towns["MALAJI"][0], self.at["MALAJI"]
        self.assertLess(lp.distance_m(self.place(r), (x, y + 200)), 9)

    def test_two_places_of_a_name_in_one_commune(self):
        self.assertEqual((len(self.towns["DVINAJI"]), self.stats["told_apart_by_a_neighbour"]), (2, 2))
        lists = lu.PagedList(self.s, self.s.blocks[self.s.first].records[0].get(54, 4))
        item = next(item for text, _, item in lists.entries() if text == "DVINAJI")
        told = [text for text, _, _ in lu.PagedList(self.s, item[-1].value).entries()]
        self.assertEqual(sorted(t.rsplit(" (", 1)[1] for t in told), ["OTRAJI)", "PIRMAJI)"])
        # the commune cannot tell them apart by their name, so their streets of one name are a group, no set of one place
        group = self.under("DVINAJI", "DVINU IELA")
        self.assertEqual((group.type, group.get(69), group.items), (lu.GROUP, 2, []))
        self.assertEqual(self.numbers(self.s.following(group, 2)), [{1, 3, 5}] * 2)

    def test_the_check_sees_streets_of_the_wrong_place(self):
        """``street_faults`` with an entry changed by hand, one at a time."""
        found, called = list(self.communes.values()), {id(r): {text} for text, towns in self.towns.items() for r in towns}
        self.assertEqual(lp.street_faults(self.s, found, called), [])
        c = self.commune("OTRAJI")

        def swapped(field, value) -> set:
            was, field.value = field.value, value
            try:
                return {what for what, _ in lp.street_faults(self.s, lu.communes(self.s), called)}
            finally:
                field.value = was
        entry = lambda head, name: next((p, k, it) for p in lu.PagedList(self.s, head).pages for k, it in enumerate(p.items)
                                        if lu.PagedList(self.s, head).text(p, k) == name)
        _, _, it = entry(self.towns["OTRAJI"][0].get(54, 7), "GARA IELA")
        self.assertIn("a street record in the sets of two localities",
                      swapped(it[-1], lu._To(self.streets("PIRMAJI")["GARA IELA"][0])))
        name = next(item for text, _, item, _ in c.names if text == "GARA IELA")
        told, k, it = entry(name[-1].value, "OTRAJI")
        towns = lu.PagedList(self.s, self.s.blocks[self.s.first].records[0].get(54, 4)).entries()
        town = next(lu._To(page, item) for text, page, item in towns if text in called[id(c.record)])
        self.assertIn("a locality's street that the set of its name does not have there",
                      swapped([f for f in told.fields if f.id == 86][k], town))
        self.assertIn("a street name that leads to a group with items",
                      swapped(name[-1], entry(name[-1].value, "PIRMAJI")[2][-1].value))


if __name__ == "__main__":
    unittest.main()
