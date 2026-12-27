"""CLI display of localities with a shared name and their street lists."""
from contextlib import redirect_stdout
from io import StringIO
import unittest
import weakref
from unittest.mock import patch

from ntg1.__main__ import _lit
from ntg1.lit import LitError, LitFile, TokenTable
from ntg1.lit_records import Block, Field, Record, Ref, iter_names


def page(*names):
    return Record(48, items=[[Field(59, 0, name), Field(60, 0, Ref(dest, 0))]
                             for name, dest in names])


def fixture():
    # One record per block. The two localities use different street targets,
    # even where one list borrows the name from the other.
    records = [
        Record(1, items=[[Field(60, 2, Ref(1, 0))]]),
        page((b"COUNTRY", 2)),
        Record(2, fields=[Field(54, 4, Ref(3, 0))]),
        page((b"TOWN", 4), (b"OTHER", 6)),
        page((b"NORTH", 5), (b"SOUTH", 6)),
        Record(3, fields=[Field(54, 7, Ref(7, 0))]),
        Record(3, fields=[Field(54, 7, Ref(8, 0))]),
        Record(49, fields=[Field(86, 0, Ref(8, 2))], items=[[Field(60, 0, Ref(9, 0))]]),
        page((b"PINE", 10), (b"OAK", 11)),
        Record(7), Record(7), Record(7),
        Record(50, fields=[Field(45, 0, Ref(4, 1)), Field(101, 0, 2)]),
    ]
    blocks = [Block(i, 1 + len(r.items), 0, 8, 0, 0, TokenTable({}, 0), [r])
              for i, r in enumerate(records)]
    lit = LitFile.__new__(LitFile)
    lit.header = None
    lit.decode_block = blocks.__getitem__
    lit._blocks = [(0, 0)] * len(blocks)
    return lit, records


class Towns(unittest.TestCase):
    def setUp(self):
        self.lit, self.records = fixture()

    def output(self, *args):
        buf = StringIO()
        with patch.object(LitFile, "from_disc", return_value=self.lit), redirect_stdout(buf):
            self.assertEqual(_lit(None, ["country", "COUNTRY", *args]), 0)
        return buf.getvalue().splitlines()[1:]

    def test_group_and_local_street_target(self):
        self.assertEqual(self.output("town"), [
            "  TOWN (NORTH): 5:0", "  OAK: 9:0 type 7",
            "  TOWN (SOUTH): 6:0", "  PINE: 10:0 type 7", "  OAK: 11:0 type 7"])

    def test_indexed_group(self):
        self.records[3].items[0][-1].value = Ref(12, 0)
        lines = self.output()
        self.assertEqual([x.split(",")[0] for x in lines],
                         ["  TOWN (NORTH): 5:0", "  TOWN (SOUTH): 6:0", "  OTHER: 6:0"])
        self.assertEqual([x.split(", ")[-1] for x in lines], ["1 street names", "2 street names", "2 street names"])

    def test_direct_town_has_no_extra_heading(self):
        self.assertEqual(self.output("other"), ["  PINE: 10:0 type 7", "  OAK: 11:0 type 7"])

    def test_cyclic_group(self):
        self.records[4].items[0][-1].value = Ref(4, 0)
        with self.assertRaises(LitError):
            self.output("TOWN")
        self.test_direct_town_has_no_extra_heading()

    def test_invalid_member(self):
        self.records[7].fields.clear()
        with self.assertRaises(LitError):
            list(iter_names(self.lit, Ref(7, 0)))

    def test_indexed_street_set(self):
        self.records[12].fields[0].value = Ref(7, 1)
        self.records[12].fields[1].value = 1
        rows = list(iter_names(self.lit, Ref(12, 0)))
        self.assertEqual([(n, t, b.index, p.type, i) for n, t, b, p, i in rows],
                         [("OAK", Ref(9, 0), 7, 49, 0)])

    def test_member_must_refer_to_a_name_item(self):
        for member in [Ref(8, 0), Ref(8, 99), Ref(7, 1)]:
            with self.subTest(member=member):
                self.records[7].fields[0].value = member
                with self.assertRaises(LitError):
                    list(iter_names(self.lit, Ref(7, 0)))

    def test_missing_qualifier(self):
        self.records[4].items[0][-1].value = Ref(5, 1)
        with self.assertRaises(LitError):
            self.output("TOWN")

    def test_town_target_is_a_place_record(self):
        for ref in (Ref(9, 0), Ref(7, 0), Ref(8, 1)):
            with self.subTest(ref=ref):
                self.records[4].items[0][-1].value = ref
                with self.assertRaises(LitError):
                    self.output("TOWN")

    def test_broken_references_are_lit_errors(self):
        street, member, town = self.records[7].items[0][0], self.records[7].fields[0], self.records[4].items[0][-1]
        for name, field, value in (
                ("empty street", street, Ref(-1, 0)),
                ("street entry", street, Ref(9, 99)),
                ("name instead of street", street, Ref(8, 1)),
                ("street block", street, Ref(99, 0)),
                ("member block", member, Ref(99, 1)),
                ("town block", town, Ref(99, 0)),
                ("empty town", town, Ref(-1, 0))):
            old, field.value = field.value, value
            with self.subTest(name), self.assertRaises(LitError):
                self.output("TOWN")
            field.value = old
        self.test_group_and_local_street_target()

    def test_index_without_first_page(self):
        self.records[3].items[0][-1].value = Ref(12, 0)
        for start in (Ref(4, 99), Ref(12, 0), Ref(-1, 0)):
            with self.subTest(start=start):
                self.records[12].fields[0].value = start
                for args in ((), ("TOWN",)):
                    with self.assertRaises(LitError):
                        self.output(*args)

    def test_short_index_counts_the_names_it_has(self):
        self.records[12].fields[0].value = Ref(8, 1)
        self.records[12].fields[1].value = 3
        self.records[5].fields[0].value = Ref(12, 0)
        self.assertTrue(self.output()[0].endswith(", 2 street names"))

    def test_overview_holds_few_blocks(self):
        # A town and its street list in blocks far apart, for each of 60 towns.
        n = 60
        records = [Record(1, items=[[Field(60, 2, Ref(1, 0))]]),
                   page((b"COUNTRY", 2)),
                   Record(2, fields=[Field(54, 4, Ref(3, 0))]),
                   page(*((b"T%02d" % i, 4 + i) for i in range(n)))]
        records += [Record(3, fields=[Field(54, 7, Ref(4 + n + i, 0))]) for i in range(n)]
        records += [page((b"PINE", 0), (b"OAK", 0)) for _ in range(n)]
        seen, most, reads = [], [0], []

        def decode(index):
            r = records[index]
            block = Block(index, 1 + len(r.items), 0, 8, 0, 0, TokenTable({}, 0), [r])
            seen.append(weakref.ref(block))
            reads.append(index)
            most[0] = max(most[0], sum(ref() is not None for ref in seen))
            return block

        self.lit.decode_block = decode
        self.lit._blocks = [(0, 0)] * len(records)
        lines = self.output()
        self.assertEqual([x.split(":")[0].strip() for x in lines], ["T%02d" % i for i in range(n)])
        self.assertTrue(all(x.endswith(", 2 street names") for x in lines))
        self.assertLess(most[0], 10)
        self.assertLess(len(reads), len(records) + 5)

    def test_missing_street_target(self):
        self.records[7].items[0].clear()
        with self.assertRaisesRegex(LitError, "7:1"):
            list(iter_names(self.lit, Ref(7, 0)))
