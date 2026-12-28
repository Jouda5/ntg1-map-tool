"""Dividing a tile's street names and POIs between the halves of a split (docs/TILES.md)."""
from __future__ import annotations

import unittest
from struct import unpack_from

from tests.support import require_iso

from ntg1 import name_order as no, poi_table as pt, tile_split


def _walk(body: bytes, name: bytes):
    """The leaf a name reaches in a search tree (its 16-POI block), or None."""
    p, i = 0, 0
    while True:
        while True:
            ch, control = body[p], body[p + 1]
            value, q = control & 15, p + 2
            if control & 0x10:
                while True:
                    value = value << 7 | body[q] & 127
                    q += 1
                    if not body[q - 1] & 0x80:
                        break
            if ch == name[i]:
                break
            if control & 0x80:
                return None
            p = q
        if control & 0x40:
            return value
        p, i = p + 2 + value, i + 1


class RuleTests(unittest.TestCase):
    def test_names_a_tile_keeps(self):
        rec = lambda text, parent=no.NO_PARENT, tag=None: no.NameRecord(text, 0, False, tag, None, parent)
        #        0 country   1 town       2, 3 two spellings of a town    4-6 streets
        names = [rec("LAND"), rec("B TOWN", 0), rec("C STADT", 0, 3), rec("C VILLE", 0, 2),
                 rec("A STREET", 1), rec("D STREET", 2), rec("E STREET", 1)]
        self.assertEqual(no.with_dependants(names, {4}), {4, 1, 0})
        self.assertEqual(no.with_dependants(names, {5}), {5, 2, 3, 0})           # the other spelling comes along
        self.assertEqual(no.with_dependants(names, {6}, {6: 4}), {6, 4, 1, 0})   # and the street an alias points at
        perm = no.order(names, {0, 1, 4})
        self.assertEqual(perm, [2, 1, None, None, 0, None, None])
        new = no.renumber(names, perm)
        self.assertEqual([(r.text, r.parent) for r in new], [("A STREET", 1), ("B TOWN", 2), ("LAND", no.NO_PARENT)])
        from ntg1.core import InvalidError
        with self.assertRaises(InvalidError):
            no.renumber(names, no.order(names, {4}))        # a street without its town

    def test_search_tree(self):
        names = [n + b"\0" for n in (b"ABBEY", b"ABEL", b"BAR", b"BAZ", b"CAFE")] * 8      # 40 POIs
        body = pt.build_tree(names, list(range(40)), {b"A", b"AB"})
        self.assertEqual(pt.tree_nodes(body), [(b"A", None), (b"B", 0), (b"C", 0), (b"AB", None), (b"ABB", 0), (b"ABE", 0)])
        self.assertEqual([_walk(body, n) for n in names[:5]], [0, 0, 0, 0, 0])
        late = pt.build_tree(names, [20, 21, 39], set())
        self.assertEqual(pt.tree_nodes(late), [(b"A", 1), (b"C", 2)])            # the block of the first match
        self.assertIsNone(_walk(late, b"BAR\0"))
        self.assertEqual(pt.anchor_key(b"P1 H\xd6HE, A-B\x02"), b"P\xe1 HOEHE")     # digits and umlauts by weight
        self.assertEqual(pt.anchor_key(b"\xc5S\x02"), b"\x5bS\0\0\0\0\0\0")


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def member(self, code):
        m = next(x for x in self.disc.members if x.name == "ED722_%s_1.xac" % code)
        return self.disc.read(m.offset, m.size)

    def section(self, raw, name):
        from ntg1.subset import _sections_of
        return next(raw[at:at + size] for n, at, size in _sections_of(raw) if n == name)

    def test_poi_table(self):
        from ntg1.pois import PoiDecoder
        for code in ("MO00", "LU01", "SP6W", "DM08"):       # the last two: a town with two spellings, Nordic letters
            raw = self.member(code)
            po = self.section(raw, "LOCAL POIS")[20:]
            records, classes, _ = tile_split._names_of(raw)
            above = no.place_above(records, classes)
            pois = pt.read(po)
            self.assertEqual(pt.select(po, list(range(len(pois))), above), po, code)      # the vendor's bytes
            old = PoiDecoder.decode(po)
            again = PoiDecoder.decode(pt.select(po, list(range(len(pois))), above, encode_all=True))
            self.assertEqual(again, old)
            keep = [i for i in range(len(pois)) if i % 3]
            new = pt.select(po, keep, above)
            strip = lambda q: {k: v for k, v in q.items() if k != "poiID"}
            self.assertEqual([strip(q) for q in PoiDecoder.decode(new)], [strip(old[i]) for i in keep])
            table = pt.read(new)
            count, at = unpack_from(">2I", new, 24)
            self.assertEqual(count, (len(keep) + 15) // 16)
            for k in range(count):                          # every anchor: the key of its block's first name
                self.assertEqual(new[at - 20 + 12 * k:at - 12 + 12 * k], pt.anchor_key(table[16 * k].name))
            names = [q.name[:-1] + b"\0" for q in table]
            reached = set()
            for category, root, body in pt.trees(new):
                found = [j for j, q in enumerate(table) if (category is None or q.category == category)
                         and (q.city == root or above(q.city) == root)]
                self.assertTrue(found)
                for j in found:                             # the tree leads to the name's block or before it
                    leaf = _walk(body, names[j])
                    self.assertTrue(leaf is not None and leaf <= j // 16)
                    reached.add(j)
            self.assertEqual(len(reached), len(keep))       # every POI is in the tree of a place
            index = unpack_from(">%dI" % pt.CATEGORIES, new, 128)
            self.assertEqual(index[table[-1].category], next(j for j, q in enumerate(table) if q.category == table[-1].category))
            self.assertEqual(index[-1], len(keep))

    def test_names_left_out(self):
        """Monaco with the streets of one of its two towns only."""
        from ntg1.core import Section
        from ntg1.housenumbers import HouseNumberDecoder
        raw = self.member("MO00")
        records, classes, mmi = tile_split._names_of(raw)
        ze, hn = self.section(raw, "ZE-NAMEN")[20:], self.section(raw, "HAUSNUMMERN")
        self.assertEqual(no.reorder_house_numbers(hn, list(range(len(records)))), hn)
        self.assertEqual(no.with_aux(mmi, no.aux_table(mmi)), mmi)
        town = next(i for i, r in enumerate(records) if r.text == "MONTE-CARLO" and classes[r.row] & 255 < 10)
        streets = {i for i, r in enumerate(records) if classes[r.row] & 255 >= 10 and r.parent & no.NO_PARENT == town}
        kept = no.with_dependants(records, streets, no.house_aliases(hn))
        self.assertTrue(len(streets) > 50 and len(kept) < len(records) - 50)
        perm = no.order(records, kept)
        new = no.renumber(records, perm)
        number = unpack_from(">H", raw, 76)[0]
        back = no.read_parents(no.write_mmi(mmi, new, classes, perm, number), no.read_names(no.write_names(ze, new)))
        self.assertEqual(back, new)
        self.assertEqual([r.text for r in back], [records[i].text for i in sorted(kept, key=lambda i: perm[i])])
        new_mmi = no.write_mmi(mmi, new, classes, perm, number)
        at, size = unpack_from(">2I", new_mmi, 16)
        scopes = no._envelope(new_mmi[at - 20:at - 20 + size])
        at, size = unpack_from(">2I", mmi, 16)
        before = no._envelope(mmi[at - 20:at - 20 + size])
        self.assertTrue(set(scopes) < {(g, perm[root]) for g, root in before if perm[root] is not None})
        # no tree where no name is left: group 10 (9 names, all in the other town) for Monaco's spellings;
        # group 11 stays for them, with the two streets that aliases point at
        self.assertEqual({new[root].text for g, root in scopes if g == 10}, {"MONTE CARLO", "MONTE-CARLO", "MONTECARLO"})
        self.assertIn("MONACO", {new[root].text for g, root in scopes if g == 11})
        for k, flags, vals in no.aux_table(new_mmi):        # a row names streets that are still there
            self.assertTrue(vals)
            for v in vals:
                if (v >> 16) & 0x7FFF == number:
                    self.assertEqual(new[v & 0xFFFF].text, new[k].text)
        new_hn = no.reorder_house_numbers(hn, perm)
        self.assertEqual(unpack_from(">I", new_hn, 24)[0], len(new) + 1)
        old_streets = HouseNumberDecoder.decode(hn, Section("HAUSNUMMERN", 0, len(hn), 5, 0))["streets"]
        new_streets = HouseNumberDecoder.decode(new_hn, Section("HAUSNUMMERN", 0, len(new_hn), 5, 0))["streets"]
        numbers = lambda rows: [(r.left.numbers(), r.right.numbers(), r.chain) for r in rows]
        self.assertEqual({perm[i]: numbers(rows) for i, rows in old_streets.items() if perm[i] is not None},
                         {i: numbers(rows) for i, rows in new_streets.items()})

    def test_streets_of_two_halves(self):
        """A tile and its copy as the two halves: every street is in both."""
        from ntg1 import tile_add
        raw = self.member("MO00")
        records, _, mmi = tile_split._names_of(raw)
        a, b = unpack_from(">H", raw, 76)[0], 2905
        copy = tile_split._with_section(raw, "ZE-NAMEN-MMI", no.retile_aux(mmi, a, b))
        m = next(x for x in self.disc.members if x.name == "ED722_FR9E_1.xac")
        france = self.disc.read(m.offset, m.size)
        same = {"old": {i: i for i in range(len(records))}, "new": {}}
        out, both = tile_split.link_streets(a, mmi, {a: (raw, same), b: (copy, same)}, {1161: france})
        classes = tile_split._names_of(raw)[1]
        streets = sum(1 for r in records if classes[r.row] & 255 == tile_split.STREET_CLASS)
        self.assertEqual((both, streets, sorted(out)), (263, 263, [1161, a, b]))
        rows = {t: {k: (flags, vals) for k, flags, vals in no.aux_table(tile_split._names_of(out[t])[2])} for t in out}
        old = {k: vals for k, flags, vals in no.aux_table(mmi)}
        for t, other in ((a, b), (b, a)):
            self.assertEqual(len(rows[t]), streets)         # each street has its other half; places have no rows
            for k, (flags, vals) in rows[t].items():
                self.assertEqual(vals, sorted(vals))
                self.assertIn(0x80000000 | other << 16 | k, vals)
                self.assertEqual(flags >> 30, rows[other][k][0] >> 30)
                for v in old.get(k, ()):                    # and what it had: its other pieces, in both halves
                    piece = v & 0xFFFF
                    if (v >> 16) & 0x7FFF == a:
                        self.assertTrue({0x80000000 | a << 16 | piece, 0x80000000 | b << 16 | piece} <= set(vals))
                    else:
                        self.assertIn(v, vals)
        for k, (flags, vals) in rows[1161].items():         # France names both halves where it named Monaco
            mine = {v & 0xFFFF for v in vals if (v >> 16) & 0x7FFF == a}
            self.assertEqual(mine, {v & 0xFFFF for v in vals if (v >> 16) & 0x7FFF == b})
        self.assertTrue(any((v >> 16) & 0x7FFF == b for _, vals in rows[1161].values() for v in vals))
        # a street that only one half has: France names it there only, and its other piece in both
        gone = next(k for k, (flags, vals) in rows[1161].items() if sum(1 for v in vals if (v >> 16) & 0x7FFF == a) == 2)
        street, other = [v & 0xFFFF for v in rows[1161][gone][1] if (v >> 16) & 0x7FFF == a]
        perm = no.order(records, set(range(len(records))) - {street})
        less = no.write_mmi(no.retile_aux(mmi, a, b), no.renumber(records, perm), classes, perm, b)
        half = tile_split._with_section(tile_split._with_section(raw, "ZE-NAMEN-MMI", less), "ZE-NAMEN",
                                        no.write_names(self.section(raw, "ZE-NAMEN")[20:], no.renumber(records, perm)))
        fewer = {"old": {i: perm[i] for i in range(len(records)) if perm[i] is not None}, "new": {}}
        out, both = tile_split.link_streets(a, mmi, {a: (raw, same), b: (half, fewer)}, {1161: france})
        vals = {k: v for k, _, v in no.aux_table(tile_split._names_of(out[1161])[2])}[gone]
        self.assertEqual([v for v in vals if (v >> 16) & 0x7FFF in (a, b)],
                         [0x80000000 | a << 16 | street, 0x80000000 | a << 16 | other, 0x80000000 | b << 16 | perm[other]])
        self.assertEqual(both, streets - 1)
        mine = {k: v for k, _, v in no.aux_table(tile_split._names_of(out[a])[2])}
        self.assertEqual([v for v in mine[street] if (v >> 16) & 0x7FFF in (a, b)],
                         [0x80000000 | a << 16 | other, 0x80000000 | b << 16 | perm[other]])

    def test_streets_of_three_pieces(self):
        """A tile split twice: a street in all three pieces names the other two in each."""
        raw = self.member("MO00")
        records, classes, mmi = tile_split._names_of(raw)
        a, b, c = unpack_from(">H", raw, 76)[0], 2905, 2906
        copies = {b: tile_split._with_section(raw, "ZE-NAMEN-MMI", no.retile_aux(mmi, a, b)),
                  c: tile_split._with_section(raw, "ZE-NAMEN-MMI", no.retile_aux(mmi, a, c))}
        same = {"old": {i: i for i in range(len(records))}, "new": {}}
        out, both = tile_split.link_streets(a, mmi, {a: (raw, same), b: (copies[b], same), c: (copies[c], same)}, {})
        streets = sum(1 for r in records if classes[r.row] & 255 == tile_split.STREET_CLASS)
        self.assertEqual((both, sorted(out)), (3 * streets, [a, b, c]))
        rows = {t: {k: vals for k, _, vals in no.aux_table(tile_split._names_of(out[t])[2])} for t in out}
        for t in (a, b, c):
            for k, vals in rows[t].items():
                self.assertTrue({0x80000000 | o << 16 | k for o in (a, b, c) if o != t} <= set(vals))

    def test_streets_of_one_name_and_place_in_two_halves(self):
        """New streets of one name and place are tied over the halves, and to the old record of that name and place."""
        raw = self.member("MO00")
        records, classes, mmi = tile_split._names_of(raw)
        a, b = unpack_from(">H", raw, 76)[0], 2905
        copy = tile_split._with_section(raw, "ZE-NAMEN-MMI", no.retile_aux(mmi, a, b))
        rows = {k: vals for k, _, vals in no.aux_table(mmi)}
        x, y, z, old = [i for i, r in enumerate(records) if classes[r.row] & 255 == tile_split.STREET_CLASS and i not in rows][:4]
        kept = {i: i for i in range(len(records)) if i not in (x, y, z)}
        halves = {a: (raw, {"old": kept, "new": {("RUE", 5): [x, y]}, "twins": {}}),
                  b: (copy, {"old": kept, "new": {("RUE", 5): [y], ("RUE", 6): [x], ("AVENUE", 5): [z]}, "twins": {old: [z]}})}
        out, both = tile_split.link_streets(a, mmi, halves, {})
        self.assertEqual(both, sum(classes[records[i].row] & 255 == tile_split.STREET_CLASS for i in kept) + 1)
        rows = {(t, k): {((v >> 16) & 0x7FFF, v & 0xFFFF) for v in vals} for t in (a, b)
                for k, _, vals in no.aux_table(tile_split._names_of(out[t])[2])}
        for group in ({(a, x), (a, y), (b, y)}, {(a, old), (b, old), (b, z)}):
            for one in group:
                self.assertEqual(rows[one], group - {one})
        self.assertNotIn((b, x), rows)

    def test_place_index_of_three_pieces(self):
        from ntg1 import tile_add
        from ntg1.locality_text import read_locality_text
        from ntg1.subset import tile_table
        table = tile_table(self.disc)
        parent = table.codes.index("LU01")
        region = table.region[parent]
        m = next(x for x in self.disc.members if x.name == "ED722_%d.ort" % region)
        frame = self.disc.read(m.offset, m.size)
        old = read_locality_text(frame, region)
        listed = [r.text for r in old.records if parent in [w & 0x7FFF for w in r.trailer_words]]
        first, second = set(listed[::3]), set(listed[1::3])
        new, changed = tile_add.ort_with_tile(frame, region, parent, [2905, 2906],
                                              lambda r: (r.text not in first | second, r.text in first, r.text in second))
        self.assertEqual(changed, sum(1 for t in listed if t in first | second))     # names repeat
        for a, b in zip(old.records, read_locality_text(new, region).records):
            before, after = [w & 0x7FFF for w in a.trailer_words], [w & 0x7FFF for w in b.trailer_words]
            if parent in before and a.text in first | second:       # a name may be in both
                self.assertEqual(after, [w for w in before if w != parent]
                                 + [t for t, s in ((2905, first), (2906, second)) if a.text in s])
            else:
                self.assertEqual(after, before)

    def test_place_index(self):
        for code in ("LU01", "BE01", "NL01"):     # Belgium's and the Netherlands' catalogs are padded
            with self.subTest(code):
                self._place_index(code)

    def test_every_place_index_reads(self):
        from ntg1.locality_text import read_locality_text
        for m in self.disc.members:
            if m.name.endswith(".ort"):
                frame = self.disc.read(m.offset, m.size)
                if frame[:16] == b"ORTSNAMEN       ":
                    read_locality_text(frame, int(m.name[6:-4]))

    def _place_index(self, code):
        from struct import unpack_from
        from ntg1 import tile_add
        from ntg1.locality_text import read_locality_text
        from ntg1.subset import tile_table
        table = tile_table(self.disc)
        parent = table.codes.index(code)
        region = table.region[parent]
        m = next(x for x in self.disc.members if x.name == "ED722_%d.ort" % region)
        frame = self.disc.read(m.offset, m.size)
        old = read_locality_text(frame, region)
        listed = [r.text for r in old.records if parent in [w & 0x7FFF for w in r.trailer_words]]
        moved, shared = set(listed[::3]), set(listed[1::3])
        new, changed = tile_add.ort_with_tile(frame, region, parent, 2905, lambda r: (r.text not in moved, r.text in moved | shared))
        self.assertEqual(changed, sum(1 for t in listed if t in moved | shared))
        # every region behind the name stream moves with it, its bytes unchanged
        u = lambda f, at: unpack_from(">I", f, at)[0]
        for a, b in ((40, 44), (52, 56), (76, 80), (84, 88), (96, 100)):
            if u(frame, a) > u(frame, 64):
                self.assertEqual(new[u(new, a):u(new, a) + u(new, b)], frame[u(frame, a):u(frame, a) + u(frame, b)])
        for a, b in zip(old.records, read_locality_text(new, region).records):
            self.assertEqual((a.text, a.identity), (b.text, b.identity))
            before, after = [w & 0x7FFF for w in a.trailer_words], [w & 0x7FFF for w in b.trailer_words]
            if parent not in before:
                self.assertEqual(after, before)
            elif a.text in moved:
                self.assertEqual(after, [w for w in before if w != parent] + [2905])
            elif a.text in shared:
                self.assertEqual(after, before + [2905])
            else:
                self.assertEqual(after, before)


if __name__ == "__main__":
    unittest.main()
