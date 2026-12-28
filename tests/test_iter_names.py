"""Indexed name lists may span blocks and contain smaller letter indexes."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from ntg1.lit import LitFile, TokenTable
from ntg1.lit_records import Block, Field, Record, Ref, iter_names


def page(*names):
    return Record(48, items=[[Field(59, 0, name), Field(60, 0, Ref(9, i))]
                             for i, name in enumerate(names)])


def index(count, first=Ref(0, 2)):
    return Record(50, fields=[Field(45, 0, first), Field(101, 0, count)])


def block(number, *records):
    entry = 0
    for record in records:
        record.entry = entry
        entry += 1 + len(record.items)
    return Block(number, entry, 0, 0, 0, 0, TokenTable({}, 0), list(records))


def directory(*blocks):
    lit = LitFile.__new__(LitFile)
    lit.header = SimpleNamespace(block_count=len(blocks))
    lit._blocks = [(0, 0)] * len(blocks)
    lit.decode_block = Mock(side_effect=blocks.__getitem__)
    return lit


class IndexedNames(unittest.TestCase):
    def test_skip_intermediate_indexes_without_following_them(self):
        lit = directory(block(0, index(3), page(b"A"), index(2), page(b"B", b"C", b"D")))
        self.assertEqual([x[0] for x in iter_names(lit, Ref(0, 0))], ["A", "B", "C"])

    def test_more_blocks_preserve_item_offsets_and_cache(self):
        start = block(0, index(4, Ref(0, 3)), page(b"skip", b"A"), Record(128))
        middle = block(1, index(3), page(b"B"))
        end = block(2, page(b"C", b"D"), page(b"next list"))
        lit = directory(start, middle, end)
        cache = {1: middle}
        rows = list(iter_names(lit, Ref(0, 0), cache))
        self.assertEqual([(n, t, b.index, i) for n, t, b, _, i in rows],
                         [("A", Ref(9, 1), 0, 1), ("B", Ref(9, 0), 1, 0),
                          ("C", Ref(9, 0), 2, 0), ("D", Ref(9, 1), 2, 1)])
        self.assertIs(rows[1][3], middle.records[1])
        self.assertIs(cache[2], end)
        self.assertEqual(list(iter_names(lit, Ref(0, 0), cache)), rows)
        self.assertEqual(lit.decode_block.call_count, 2)

    def test_appended_blocks_visible_before_rewriting_the_header(self):
        lit = directory(block(0, index(2), page(b"A"), Record(128)), block(1, page(b"B")))
        # As in lit_update.Patched, only the directory knows the new size.
        lit.header.block_count = 1
        self.assertEqual([x[0] for x in iter_names(lit, Ref(0, 0))], ["A", "B"])

    def test_last_block_and_unrelated_records_stop_the_list(self):
        for records in [(), (Record(128),), (Record(3), page(b"other"))]:
            with self.subTest(records=records):
                lit = directory(block(0, index(2), page(b"A"), *records))
                self.assertEqual([x[0] for x in iter_names(lit, Ref(0, 0))], ["A"])
                lit.decode_block.assert_called_once_with(0)

    def test_direct_page_and_completed_index_do_not_read_ahead(self):
        for first in [Ref(0, 0), Ref(0, 1)]:
            with self.subTest(first=first):
                lit = directory(block(0, index(1), page(b"A"), Record(128)), block(1, page(b"B")))
                self.assertEqual([x[0] for x in iter_names(lit, first)], ["A"])
                lit.decode_block.assert_called_once_with(0)
