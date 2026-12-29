"""The forms a house number is stored in (ntg1/housenumbers.py): each read as the software reads it."""
from __future__ import annotations

import unittest

from ntg1 import xac_refs
from ntg1.core import Section
from ntg1.house_numeric_codec import NumberRange, encode_group
from ntg1.house_numeric_reader import read_numeric_groups
from ntg1.housenumbers import HouseNumberDecoder
from ntg1.osm_house_numbers import covered
from tests.support import disc, member, require_iso
from tests.test_house_number_merge import section_with_records

LINK = (1, 32)


def decode(raw: bytes) -> dict:
    return HouseNumberDecoder.decode(raw, Section("HAUSNUMMERN", 0, len(raw), 5, 0))


def run(first: int, last: int, step: int = 1) -> list:
    return list(range(first, last + (1 if last >= first else -1), step if last >= first else -step))


class FormTests(unittest.TestCase):
    FORMS = [   # nibble, first, last, step
        (1, 7, 7, 1), (2, 1, 9, 1), (3, 9, 1, 2),
        (5, 256, 256, 1), (5, 300, 300, 1), (5, 32767, 32767, 1), (5, 32768, 32768, 1), (5, 91001, 91001, 1),
        (6, 20, 400, 1), (7, 401, 21, 2),
        (8, 250, 260, 1), (8, 1023, 1000, 1), (9, 301, 331, 2), (9, 512, 480, 2),
        (10, 2000, 2090, 1), (11, 2031, 2001, 2),
        (14, 70000, 70010, 1), (15, 91005, 91001, 2)]

    def test_every_form_on_either_side(self):
        for nibble, first, last, step in self.FORMS:
            with self.subTest(nibble=nibble, first=first, last=last):
                side = NumberRange(first, last, step)
                for sides in ((side, None), (None, side), (side, side)):
                    record = encode_group(*sides, [LINK]) + encode_group(NumberRange(5, 5), None, [LINK])
                    self.assertEqual((record[0] & 15, record[0] >> 4), tuple(nibble if s else 0 for s in sides))
                    raw = section_with_records([record])
                    found = decode(raw)
                    self.assertEqual(found["unparsed"], [])
                    group, after = found["streets"][0]
                    self.assertEqual([s.numbers() for s in (group.left, group.right)],
                                     [run(first, last, step) if s else [] for s in sides])
                    self.assertEqual((group.chain, after.chain, after.left.numbers()), ([LINK], [LINK], [5]))

    def test_a_side_derived_from_the_other(self):
        for step in (1, 2):
            for left, right in (((1, 9), (2, 8)), ((25, 25), (24, 26)), ((301, 331), (300, 330))):
                left, right = NumberRange(*left, step), NumberRange(*right, step)
                with self.subTest(left=left, right=right):
                    record = encode_group(left, right, [LINK], derive_right=True)
                    self.assertEqual(record[0] >> 4, 11 + step)
                    group = decode(section_with_records([record]))["streets"][0][0]
                    self.assertEqual(group.left.numbers(), run(left.first, left.last, step))
                    self.assertEqual(group.right.numbers(), run(right.first, right.last, step))

    def test_what_a_street_already_has(self):
        """300 is stored as 02 2C: the street has 300, not 556, which OSM may still add."""
        record = encode_group(NumberRange(300, 300), NumberRange(301, 309, 2), [LINK])
        self.assertEqual(record[1:3], b"\x02\x2C")
        groups = decode(section_with_records([record]))["streets"][0]
        self.assertEqual(covered(groups), {300, 301, 303, 305, 307, 309})

    def test_links_move_behind_a_number_of_three_bytes(self):
        record = encode_group(NumberRange(91001, 91001), None, [LINK, (1, 40)])
        raw = section_with_records([record, encode_group(None, NumberRange(4, 4), [(1, 50)])])
        moved = xac_refs.remap_house_numbers(raw, {("L", LINK): (2, 7), ("L", (1, 40)): (2, 9)})
        unreadable = []
        built = xac_refs.rebuild_house_numbers(raw, lambda name, group, chain: [(b, w + 1) for b, w in chain], unreadable)
        self.assertEqual(unreadable, [])
        for section, chains in ((moved, [[(2, 7), (2, 9)], [(1, 50)]]), (built, [[(1, 33), (1, 41)], [(1, 51)]])):
            streets = decode(section)["streets"]
            self.assertEqual([streets[0][0].left.numbers(), streets[1][0].right.numbers()], [[91001], [4]])
            self.assertEqual([streets[0][0].chain, streets[1][0].chain], chains)

    def test_a_record_that_does_not_read_to_its_end(self):
        """It comes out empty and is listed; the others keep their numbers and links."""
        good = encode_group(NumberRange(5, 5), None, [LINK])
        unreadable = []
        new = xac_refs.rebuild_house_numbers(section_with_records([good, good + b"\x01\x06\x40", good]),
                                             lambda name, group, chain: chain, unreadable)
        self.assertEqual(unreadable, [1])
        self.assertEqual({k: [(g.left.numbers(), g.chain) for g in v] for k, v in decode(new)["streets"].items()},
                         {0: [([5], [LINK])], 2: [([5], [LINK])]})


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()

    def test_both_readers_agree(self):
        """Every number and link of Luxembourg's LU02: numbers over 255 in all forms but the rarest."""
        d, m = disc(), member("ED722_LU02_1.xac")
        s = next(s for s in d.inspect(m).sections if s.name == "HAUSNUMMERN")
        raw = d.read(m.offset + s.offset, s.size)
        found = decode(raw)
        self.assertEqual(found["unparsed"], [])
        forms = set()
        for street, groups in found["streets"].items():
            want = read_numeric_groups(raw, street)["groups"]
            self.assertEqual([[(x.first, x.last, x.step) for x in (g.left, g.right)] for g in groups],
                             [[(x["first"], x["last"], x["step"]) for x in (g["left"], g["right"])] for g in want])
            self.assertEqual([g.chain for g in groups], [[(r["block"], r["wordIndex"]) for r in g["links"]] for g in want])
            forms |= {x.nibble for g in groups for x in (g.left, g.right)}
        self.assertLessEqual({0, 1, 2, 3, 5, 9, 11, 13}, forms)


if __name__ == "__main__":
    unittest.main()
