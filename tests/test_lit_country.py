"""LIT record builders and country-block rebuild (ntg1/lit_build.py, ntg1/lit_country.py)."""
from __future__ import annotations

import unittest

from tests.support import member, member_range, require_iso

from ntg1.lit import LitFile
from ntg1.lit_build import check_controls, controls_for
from ntg1.lit_country import (MOST_ITEMS, add_house_numbers, extract_streets, house_struct, invert_name, range_struct,
                              rebuild_streets, _pages, _similar)
from ntg1.lit_records import decode_block, house_numbers
from ntg1.lit_writer import encode_block

LIT = "ED722a.LIT"
DIRECTORY_END = 0x1FF8 + 44401 * 6


class RuleTests(unittest.TestCase):
    def test_invert_name(self):
        self.assertEqual(invert_name("Boulevard du Larvotto"), "LARVOTTO, BOULEVARD DU")
        self.assertEqual(invert_name("Rue de l'Abbaye"), "ABBAYE, RUE DE L")
        self.assertEqual(invert_name("Avenue Princesse Grace"), "PRINCESSE GRACE, AVENUE")
        self.assertEqual(invert_name("Larvotto"), "LARVOTTO")

    def test_added_numbers_leave_the_disc_ranges_as_they_are(self):
        old = range_struct([(1, 3), (5, 7), (20, 20)])          # two ranges that one could be
        new = add_house_numbers(old, {9: "a", 11: "a", 13: "b", 4: "c"})
        self.assertEqual([x[:2] for x in house_numbers(new)], [(1, 3), (4, 4), (5, 7), (9, 11), (13, 13), (20, 20)])
        values = [item[-1].value for item in new.items]
        self.assertEqual([v for v in values if v in [i[-1].value for i in old.items]][:2],
                         [item[-1].value for item in old.items][:2])
        self.assertTrue(all(any(item is i for i in new.items) for item in old.items))

    def test_a_record_with_very_many_links(self):
        numbers = {n: n // 2 for n in range(1, 801, 2)}         # 400 numbers, each on a link of its own
        new = add_house_numbers(None, numbers)
        self.assertLessEqual(len(new.items), MOST_ITEMS)
        self.assertEqual({n for a, b, step in house_numbers(new) for n in range(a, b + 1, step)}, set(numbers))

    def test_house_struct(self):
        s = house_struct([1, 3, 5, 2, 4, 9])
        self.assertEqual(house_numbers(s), [(1, 5, 2), (2, 4, 2), (9, 9, 1)])
        self.assertEqual(len(s.items), 5)                  # two 2-item runs and a single number

    def test_pages(self):
        names = [(c + str(i), None, None, None) for c in "ABC" for i in range(30)]
        pages = _pages(names)
        self.assertEqual([len(p) for p in pages], [30, 30, 30])
        many = [("A" + str(i).zfill(3), None, None, None) for i in range(120)]
        self.assertEqual([len(p) for p in _pages(many)], [50, 50, 20])

    def test_similar(self):
        self.assertTrue(_similar("RUE TERRAZANI", "RUE TERRAZZANI"))
        self.assertTrue(_similar("BOSIO RUE", "BOSIO RUE JOSEPH FRANCOIS"))
        self.assertFalse(_similar("RUE GRIMALDI", "RUE BELLANDO"))


class BlockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        head = member_range(LIT, 0, DIRECTORY_END)

        def read(off, n):
            return head[off:off + n] if off + n <= len(head) else member_range(LIT, off, n)
        cls.lit = LitFile(read, member(LIT).size)

    def test_controls_rebuilt_from_fields(self):
        for index in (12916, 20265):
            res = check_controls(self.lit.decode_block(index))
            self.assertEqual(res["bad"], [])
            self.assertGreater(res["ok"], 70)

    def test_monaco_street_round_trip(self):
        schema = self.lit.schema()
        orig = self.lit.decode_block(12916)
        new, remap = rebuild_streets(orig)
        back = decode_block(schema, encode_block(schema, new), 12916)

        def content(b):
            return sorted(sorted((tuple(b.text(n) for n in s.names), s.position, str(s.house_numbers),
                                  tuple(sorted(b.text(c) for c in s.crossings))) for s in t.streets)
                          for t in extract_streets(b))
        self.assertEqual(content(back), content(orig))
        self.assertEqual(remap[0], 0)                       # the country record stays first
        self.assertEqual(sum(len(t.streets) for t in extract_streets(back)), 153 + 109)
        # a kept POI name page still lists the same names
        page = next(r for r in orig.records if r.type == 48 and orig.names(r)[:1] == ["A ROCA"])
        kept = back.entry(remap[page.entry])[0]
        self.assertEqual(back.names(kept), orig.names(page))

    def test_vatican_round_trip_is_identical_in_content(self):
        schema = self.lit.schema()
        orig = self.lit.decode_block(20265)
        new, remap = rebuild_streets(orig)
        data = encode_block(schema, new)
        back = decode_block(schema, data, 20265)
        self.assertEqual(back.entry_count, orig.entry_count)
        self.assertEqual(len(data), len(self.lit.block(20265)))


if __name__ == "__main__":
    unittest.main()
