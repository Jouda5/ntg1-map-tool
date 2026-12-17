"""A country moved to new destination-entry blocks at the end of the LIT (ntg1/lit_move.py)."""
from __future__ import annotations

import os
import pickle
import struct
import unittest

from ntg1 import lit_move as lm
from ntg1 import lit_update as lu
from ntg1.lit import MAGIC, LitError, LitFile
from ntg1.lit_writer import replace_blocks


def tiny_lit(blocks: list) -> LitFile:
    """A LIT container with these blocks and no schema (enough for the directory)."""
    d = bytearray(0x190)
    d[:4] = MAGIC
    struct.pack_into(">hH", d, 4, 1, 0x140)
    struct.pack_into(">12I", d, 0x1C, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0x190, len(blocks))
    d[0x4C:0x50] = bytes((0, 4, 2, 6))
    offset, directory = 0x190 + 6 * len(blocks), bytearray()
    for b in blocks:
        directory += offset.to_bytes(4, "big") + len(b).to_bytes(2, "big")
        offset += len(b)
    data = bytes(d) + bytes(directory) + b"".join(blocks)
    return LitFile(lambda off, n: data[off:off + n], len(data))


class ContainerTests(unittest.TestCase):
    def test_new_blocks_are_appended_to_the_directory(self):
        lit = tiny_lit([b"zero", b"one", b"two"])
        out = replace_blocks(lit, {1: b"ONE!", 3: b"three", 4: b"four"})
        new = LitFile(lambda off, n: out[off:off + n], len(out))
        self.assertEqual(new.header.block_count, 5)
        new.check_tiling()
        self.assertEqual([new.block(i) for i in range(5)], [b"zero", b"ONE!", b"two", b"three", b"four"])
        with self.assertRaises(LitError):
            replace_blocks(lit, {4: b"four"})                           # a gap after the last block

    def test_blocks_needed(self):
        limit, margin = 45807, 1024
        per = limit - 2 * margin
        self.assertEqual(lm.blocks_needed({"country_bytes": per, "short_of_room_bytes": 3 * per}, 1, limit, margin), 6)
        self.assertEqual(lm.blocks_needed({"country_bytes": 4 * per}, 4, limit, margin), 6)
        self.assertEqual(lm.blocks_needed({}, 4, limit, margin), 5)    # always one more than now


LIT = "ED722a.LIT"
DIRECTORY_END = 0x1FF8 + 44401 * 6


class MoveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tests.support import member, member_range, require_iso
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
        cls.first, cls.last = lu.country_blocks(cls.lit, "LU")

    def test_a_country_moves_to_the_end_of_the_file(self):
        n, count = self.last - self.first + 1, lm.block_count(self.lit)
        moved, (a, z), incoming = lm.relocate(self.lit, self.first, self.last, 3, self.incoming)
        self.assertEqual((a, z), (count, count + n + 2))
        check = lm.check_relocated(self.lit, self.first, self.last, a, moved)
        self.assertEqual((check["blocks_copied"], check["empty_blocks"]), (n, 3))
        self.assertGreater(check["blocks_outside"], 30)                 # country lists, POI blocks, the POI index
        after = lu.Patched(self.lit, moved)
        self.assertEqual(lm.block_count(after), count + n + 3)
        self.assertEqual(lu.country_blocks(after, "LU"), (a, z))
        self.assertEqual(lu.country_blocks(after, "LUXEMBOURG"), (a, z))
        # the countries around the old blocks keep their extent: the old blocks belong to none
        from ntg1.subset_lit import country_blocks as by_code
        for code in sorted(by_code(self.lit)):
            if code != "LU":
                self.assertEqual(lu.country_blocks(after, code), lu.country_blocks(self.lit, code), code)
        # nothing points at the old blocks; the outside blocks that pointed in point at the copy
        self.assertFalse(any(self.first <= b <= self.last for b in incoming))
        for b in range(self.first, self.last + 1):
            self.assertEqual(incoming[a + b - self.first] - set(range(a, z + 1)),
                             set(self.incoming.get(b, ())) - set(range(self.first, self.last + 1)))
        for src in set().union(*(incoming[b] for b in range(a, a + n))):
            if not a <= src <= z:
                blk = after.decode_block(src)
                refs = [f.value for r in blk.records for f in lu._all_refs(r)]
                self.assertFalse(any(self.first <= v.block <= self.last for v in refs if v), src)

    def test_what_the_update_kept_fits_the_country_without_its_empty_last_blocks(self):
        """A moved country gets empty blocks at its end, the update's session holds them,
        and those it left empty are given back before the check: what the update kept of
        its session (``_Kept``) is then what a session of the blocks that stay gives."""
        moved, (a, z), _ = lm.relocate(self.lit, self.first, self.last, 3, self.incoming)
        there = lu.Patched(self.lit, moved)
        self.assertEqual(z - a, self.last - self.first + 3)
        session = lu.Session(there, a, z)
        kept = lu._Kept(there, a, z, lu._Before(session, found=lu.communes(session)))
        for gone in (0, 1, 3):
            for b in range(z - gone + 1, z + 1):
                moved.pop(b, None)                                      # as ``trim`` does
            fresh = lu._Before(lu.Session(lu.Patched(self.lit, moved), a, z - gone), {})
            mine = kept.before(lu.Patched(self.lit, moved), a, z - gone)
            mine.place({})
            for name in vars(fresh):
                if name != "key":
                    self.assertEqual(getattr(mine, name), getattr(fresh, name), (gone, name))
            self.assertIs(mine.key, fresh.key)
        self.assertIsNone(kept.before(lu.Patched(self.lit, moved), a, z - 4))    # a block with records left out
        kept.close()

    def test_the_update_spreads_into_the_new_blocks_and_the_rest_is_trimmed(self):
        sizes = [len(self.lit.block(b)) for b in range(self.first, self.last + 1)]
        n, limit = len(sizes), sum(sizes) // (len(sizes) + 4) + 2 * lu.MARGIN    # the old blocks are too few
        calls = []

        def update(L, a, z, incoming):
            calls.append(z - a + 1)
            if len(calls) == 1:                                         # as if the first run was short of room
                return {}, {"short_of_room_bytes": 1, "country_bytes": 0}
            s = lu.Session(L, a, z, limit=limit)
            blocks, remap = s.finish()
            sources = {b for m in remap for b in incoming.get(m, ()) if not a <= b <= z}
            blocks.update(lu.patch_outside(L, remap, sources))
            return blocks, {"renumbered": remap}

        moved, new, (a, z), stats, incoming = lm.move_country(self.lit, self.first, self.last, update, self.incoming)
        self.assertEqual(calls, [n + 1, 2 * (n + 1)])                  # more blocks on the second try
        self.assertEqual(stats["moved"]["tries"], 2)
        self.assertGreater(z - a + 1, n)                                # the records needed the new blocks
        self.assertLess(z - a + 1, 2 * (n + 1))                         # the empty ones are gone again
        self.assertEqual(stats["moved"]["blocks_added"], z - a + 1 - n)
        self.assertEqual(lm.block_count(lu.Patched(lu.Patched(self.lit, moved), new)), z + 1)
        before = lu.Patched(self.lit, moved)
        after = lu.Patched(before, new)
        self.assertLessEqual(max(len(after.block(b)) for b in range(a, z + 1)), limit)
        self.assertTrue(all(after.decode_block(b).entry_count for b in range(a, z + 1)))
        same = lu.same_content(before, a, z, new, stats["renumbered"])
        self.assertEqual(same["records"], 26000 + stats["moved"]["blocks_added"])    # with each block's end marker
        check = lu.check_update(before, a, z, new, stats["renumbered"])
        self.assertEqual((check["names"], check["house_numbers"]), (7846, check["house_numbers_before"]))
        self.assertFalse(any(b > z for b in incoming))


class SharedNumbersTests(unittest.TestCase):
    """``Session.shared``: equal house-number items are one list in a session."""

    def test_equal_items_are_one_list_and_read_the_same(self):
        from types import SimpleNamespace
        from ntg1.lit_country import house_struct
        from ntg1.lit_records import Field, house_numbers
        from ntg1.lit_update import Session, _numbers
        session = SimpleNamespace(_numbers={})
        a, b, c = house_struct({1, 2, 3, 7, 40}), house_struct({1, 2, 3, 7, 40}), house_struct({2, 3, 9})
        plain = [list(house_numbers(x)) for x in (a, b, c)]
        before = [[[(f.id, f.sub, f.value) for f in item] for item in x.items] for x in (a, b, c)]
        for x in (a, b, c):
            self.assertIs(Session.shared(session, x), x)
        self.assertEqual([list(house_numbers(x)) for x in (a, b, c)], plain)
        self.assertEqual([[[(f.id, f.sub, f.value) for f in item] for item in x.items] for x in (a, b, c)], before)
        self.assertTrue(a.items and all(i is j for i, j in zip(a.items, b.items)))
        self.assertIs(a.fields, b.fields)
        ids = {id(item) for x in (a, b, c) for item in x.items}
        self.assertEqual(len(ids), len({tuple(map(tuple, item)) for x in before for item in x}))
        record = SimpleNamespace(get=lambda i, sub: a if (i, sub) == (52, 10) else None)
        self.assertEqual(_numbers(record), {1, 2, 3, 7, 40})
        self.assertIsNone(Session.shared(session, None))
        # an item with a value that is no number stays the structure's own
        odd = house_struct({5})
        odd.items[0] = [Field(139, 0, 0), Field(515, 0, b"5a")]
        own = odd.items[0]
        Session.shared(session, odd)
        self.assertIs(odd.items[0], own)


if __name__ == "__main__":
    unittest.main()
