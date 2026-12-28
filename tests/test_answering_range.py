"""Which record of a street name answers a house number, and the numbers that get a range
of their own to be shown at the house (ntg1/lit_records.py, ntg1/lit_update.py)."""
from __future__ import annotations

import math
import unittest
from collections import Counter

from ntg1.lit_country import MOST_ITEMS, add_single_numbers, house_struct
from ntg1.lit_records import Field, Record, answering_range, house_numbers
from ntg1.lit_update import STREET, Session, _in_reach, _settle_numbers
from ntg1.osm_house_numbers import MAX_M

LAT = 54.7
OFF_M = MAX_M + 120          # a house this far from its road is not in the tile


class AnsweringRangeTests(unittest.TestCase):
    def test_a_range_that_starts_with_the_number_wins(self):
        self.assertEqual(answering_range([[(1, 39, 2)], [(7, 7, 1)]], 7), (7, [1]))
        self.assertEqual(answering_range([[(1, 39, 2)], [(7, 9, 2)]], 7), (7, [1]))

    def test_then_the_smallest_first_number(self):
        self.assertEqual(answering_range([[(5, 9, 2)], [(3, 39, 2)]], 7), (3, [1]))

    def test_then_the_smallest_last_number(self):
        self.assertEqual(answering_range([[(3, 39, 2)], [(3, 9, 2)]], 7), (3, [1]))

    def test_any_of_several_that_start_with_the_number(self):
        self.assertEqual(answering_range([[(8, 8, 1)], [(7, 7, 1)], [(7, 7, 1)], [(7, 9, 2)]], 7), (7, [1, 2, 3]))
        self.assertEqual(answering_range([[(5, 9, 2)], [(5, 9, 2)]], 7), (5, [0, 1]))

    def test_every_range_of_a_record_counts(self):
        self.assertEqual(answering_range([[(1, 3, 2), (6, 6, 1), (7, 7, 1)], [(5, 9, 2)]], 7), (7, [0]))

    def test_a_range_of_the_other_side_does_not_have_the_number(self):
        self.assertIsNone(answering_range([[(2, 40, 2)], []], 7))


class FakeSession:
    """What ``_settle_numbers`` uses of a ``Session``, with room for ``left`` bytes."""

    def __init__(self, left=10000):
        self.where, self.left, self.touched = Counter(), left, []

    def native(self, record, xy):
        return xy

    def room(self, block, need):
        return need <= self.left

    def shared(self, numbers):
        return numbers

    def touch(self, record, grow=0):
        self.touched.append(record)

    put_numbers = Session.put_numbers


def place(east_m, north_m=0):
    """Native units (x / 72000, y * 90 / 10^7 degrees) of a point so many metres from the first village."""
    return (round((25.0 + east_m / 111320 / math.cos(math.radians(LAT))) * 72000), round((LAT + north_m / 111320) * 1e7 / 90))


def record(east_m, *numbers):
    """(a street record with these house numbers, its position)"""
    fields = [Field(34, 0, place(east_m))] + ([Field(52, 10, house_struct(numbers))] if numbers else [])
    return Record(STREET, fields, []), place(east_m)


class SettleTests(unittest.TestCase):
    """A name in a commune's list, and where the unit shows its house numbers: ``roads``
    are the streets of the name, {number: [metres east of the first village]} each."""

    def settle(self, records, roads, session=None, lists=None):
        self.session, self.count = session or FakeSession(), Counter()
        streets = [({id(r) for r, pos in records if abs(pos[0] - place(at)[0]) < 400},
                    {n: [place(*m) if isinstance(m, tuple) else place(m) for m in metres] for n, metres in numbers.items()},
                    [(place(at), place(at + 4000))]) for at, numbers in roads]
        _settle_numbers(self.session, lists or [[r for r, _ in records]], streets, self.count)
        return [house_numbers(r.get(52, 10)) if r.get(52, 10) is not None else [] for r, _ in records]

    def test_the_wide_range_of_the_next_village(self):
        a, b = record(0, *range(3, 40, 2)), record(3000, 5, 7, 9)
        got = self.settle([a, b], [(0, {3: [10], 11: [40]}), (3000, {5: [3000], 7: [3020], 9: [3050]})])
        self.assertEqual([answering_range(got, n)[1] for n in (5, 7, 9, 11)], [[1], [1], [1], [0]])
        self.assertEqual(got[0], [(3, 39, 2)])                  # the other village's record is as it was
        self.assertEqual((self.count["numbers_astray"], self.count["numbers_settled"]), (2, 2))
        self.assertEqual(self.session.touched, [b[0]])

    def test_a_long_range_of_the_record_itself(self):
        a = record(0, *range(1, 40, 2))
        got = self.settle([a], [(0, {1: [0], 7: [90], 21: [900], 39: [1500]})])
        self.assertEqual(got[0], [(1, 39, 2), (21, 21, 1), (39, 39, 1)])

    def test_a_first_number_that_is_not_in_the_tile(self):
        """House 1 stands so far off the road that the tile lacks it: the unit shows the record's own place."""
        a = record(0, *range(1, 40, 2))
        got = self.settle([a], [(0, {1: [(900, OFF_M)], 21: [900], 23: [(950, OFF_M)]})])
        self.assertEqual(got[0], [(1, 39, 2), (21, 21, 1)])         # a range of its own would not help 23
        self.assertEqual((self.count["numbers_astray"], self.count["numbers_settled"]), (1, 1))

    def test_a_number_shown_at_its_house_stays(self):
        a, b = record(0, *range(3, 40, 2)), record(3000, 5, 7, 9)
        # the first number of the wide range is on the road at the house, however far the record is
        self.settle([a, b], [(0, {3: [2950], 7: [3020]})])
        self.assertEqual((self.session.touched, self.count), ([], Counter()))

    def test_a_number_both_villages_have_stays_with_the_record_that_answers(self):
        a, b = record(0, *range(3, 40, 2)), record(3000, 5, 7, 9)
        self.settle([a, b], [(0, {3: [0], 7: [30]}), (3000, {5: [3000], 7: [3020]})])
        self.assertEqual(self.session.touched, [])

    def test_a_number_the_other_record_has_as_a_range_of_its_own(self):
        a, b = record(0, 2, 7), record(3000, 5, 7, 9)           # of two such ranges the unit can take either
        roads = [(0, {2: [0]}), (3000, {7: [3020]})]
        self.assertEqual(self.settle([a, b], roads)[1], [(5, 9, 2), (7, 7, 1)])
        self.settle([a, b], roads)                              # both have it now: nothing more to do
        self.assertEqual((self.session.touched, self.count), ([], Counter(numbers_astray=1)))

    def test_each_list_the_unit_can_ask(self):
        """The first village's 9 answers in the list of both, but the second has a list of its own. There
        7 gets a range of its own; 9 does not, as the first village's 9 is found in no other list."""
        a, b = record(0, 2, 9), record(3000, 5, 7, 9)
        roads = [(0, {2: [0], 9: [30]}), (3000, {5: [3000], 7: [3400], 9: [3500]})]
        got = self.settle([a, b], roads, lists=[[a[0], b[0]], [b[0]]])
        self.assertEqual(got[1], [(5, 9, 2), (7, 7, 1)])

    def test_a_list_that_would_lose_keeps_its_answer(self):
        """In the list of both villages the other one takes 9, so the first gets 9 as a range of its own.
        House 9 is not on the road, though: that shows the record's own place, 1 km away. In the first
        village's own list 9 is inside 7-9 and leads to house 7 next door, which is far better."""
        roads = [(0, {7: [900], 9: [(950, OFF_M)]}), (3000, {2: [4900]})]
        for own_list, want in ((False, [(7, 9, 2), (9, 9, 1)]), (True, [(7, 9, 2)])):
            a, b = record(0, 7, 9), record(3000, 2, 9)
            lists = [[a[0], b[0]]] + [[a[0]]] * own_list
            self.assertEqual(self.settle([a, b], roads, lists=lists)[0], want)

    def test_the_number_of_a_town_and_of_its_village(self):
        """Both have 8 and 10. The village has a list of its own; the town's houses are only found in
        the list of both (Konskie and SIELPIA WIELKA), which must go on leading to them."""
        roads = [(0, {8: [90], 10: [300]}), (9000, {2: [9000], 4: [9050], 8: [9300], 10: [9400]})]
        for own_list_first in (False, True):
            town, village = record(0, 8, 10), record(9000, 2, 4, 6, 8, 10)
            lists = [[town[0], village[0]], [village[0]]]
            got = self.settle([town, village], roads, lists=lists[::-1] if own_list_first else lists)
            self.assertEqual([answering_range(got, n) for n in (8, 10)], [(8, [0]), (10, [0])])
            self.assertEqual(got[1], [(2, 10, 2)])              # its 8 and 10 stay as they were
            self.assertEqual(answering_range(got[1:], 8), (2, [0]))

    def test_a_number_that_only_the_village_has(self):
        """The list of both has nothing to lose: the village gets its number as a range of its own."""
        town, village = record(0, 4, 6), record(9000, 2, 4, 6, 8)
        got = self.settle([town, village], [(0, {4: [0], 6: [20]}), (9000, {2: [9000], 8: [9300]})],
                          lists=[[town[0], village[0]], [village[0]]])
        self.assertEqual(got, [[(4, 6, 2), (6, 6, 1)], [(2, 8, 2), (8, 8, 1)]])

    def test_two_equal_ranges(self):
        a, b = record(0, 5, 7, 9), record(3000, 5, 7, 9)        # either answers 7, and only one has the house near
        got = self.settle([a, b], [(0, {5: [0], 7: [20]}), (3000, {5: [3000]})])
        self.assertEqual(got, [[(5, 9, 2), (7, 7, 1)], [(5, 9, 2)]])

    def test_the_unit_looks_in_a_square(self):
        self.assertTrue(_in_reach(place(0), place(90, 90)))             # 127 m
        self.assertFalse(_in_reach(place(0), place(110, 0)))
        self.assertFalse(_in_reach(place(0), place(0, -110)))

    def test_a_record_too_far_from_its_road(self):
        a = record(0, *range(1, 40, 2))                         # the unit finds no road: its own position, for every number
        self.settle([a], [(200, {1: [200], 39: [1500]})])
        self.assertEqual((self.session.touched, self.count), ([], Counter()))

    def test_no_room(self):
        a = record(0, *range(1, 40, 2))
        got = self.settle([a], [(0, {1: [0], 39: [1500]})], FakeSession(left=3))
        self.assertEqual((got[0], self.count["numbers_settled"]), ([(1, 39, 2)], 0))


class SingleNumberTests(unittest.TestCase):
    def test_a_number_inside_a_range_becomes_one_of_its_own(self):
        numbers, more = add_single_numbers(house_struct([5, 7, 9]), [7, 9, 20])
        self.assertEqual((house_numbers(numbers), more), ([(5, 9, 2), (7, 7, 1), (9, 9, 1), (20, 20, 1)], [7, 9, 20]))
        self.assertEqual(add_single_numbers(numbers, [7]), (numbers, []))

    def test_a_number_alone_comes_before_the_range_that_starts_with_it(self):
        numbers, _ = add_single_numbers(house_struct([5, 7, 9]), [5])
        self.assertEqual(house_numbers(numbers), [(5, 5, 1), (5, 9, 2)])

    def test_a_record_has_so_many_items_at_most(self):
        full = house_struct(range(4, 4 * MOST_ITEMS + 4, 4))    # none next to another: all alone
        self.assertEqual(len(full.items), MOST_ITEMS)
        self.assertEqual(add_single_numbers(full, [1])[1], [])
        half = house_struct(range(4, 4 * (MOST_ITEMS - 1), 4))
        self.assertEqual(add_single_numbers(half, [1, 3, 5, 7])[1], [1, 3])


if __name__ == "__main__":
    unittest.main()
