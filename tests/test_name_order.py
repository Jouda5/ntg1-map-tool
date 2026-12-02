"""Street names in search order with their ID references (ntg1/name_order.py)."""
from __future__ import annotations

import unittest
from struct import unpack_from

from tests.support import require_iso

from ntg1 import name_order as no
from tests.test_osm_house_numbers import _section


class RuleTests(unittest.TestCase):
    def test_order_and_renumber(self):
        recs = [no.NameRecord("B", 0, False, 2, None, no.NO_PARENT),
                no.NameRecord("A", 0, False, None, b"\x01", 1 << 18 | 0),
                no.NameRecord("C", 0, True, None, None, 2 << 18 | no.NO_PARENT)]
        perm = no.order(recs)
        self.assertEqual(perm, [1, 0, 2])
        new = no.renumber(recs, perm)
        self.assertEqual([r.text for r in new], ["A", "B", "C"])
        self.assertEqual(new[1].tag, 2)                     # B's tag C keeps ID 2
        self.assertEqual(new[0].parent, 1 << 18 | 1)        # A's parent B moved to 1
        self.assertEqual(new[2].parent, 2 << 18 | no.NO_PARENT)

    def test_aux_value(self):
        self.assertEqual(no.remap_aux_value(0x87510002, 0x751, [5, 6, 7]), 0x87510007)
        self.assertEqual(no.remap_aux_value(0x84890002, 0x751, [5, 6, 7]), 0x84890002)

    def test_reorder_house_numbers_keeps_aliases(self):
        group = bytes([0x01, 5, 0x40, 0x10, 0x00])
        sec = _section([group, b"\x00\x00", b""])
        # names 0, 1 (alias of 0), 2 -> new order 2, 0, 1 ... keep alias right after
        new = no.reorder_house_numbers(sec, [1, 2, 0])
        count, t_off = unpack_from(">2I", new, 24)
        p_off = unpack_from(">I", new, 40)[0]
        bounds = [int.from_bytes(new[t_off + 3 * i:t_off + 3 * i + 3], "big") for i in range(count)]
        recs = [new[p_off + bounds[i]:p_off + bounds[i + 1]] for i in range(count - 1)]
        self.assertEqual(recs, [b"", group, b"\x00\x00"])
        new = no.reorder_house_numbers(sec, [0, 2, 1])      # a name sorted in between
        recs = [new[p_off + int.from_bytes(new[t_off + 3 * i:t_off + 3 * i + 3], "big"):
                    p_off + int.from_bytes(new[t_off + 3 * i + 3:t_off + 3 * i + 6], "big")] for i in range(3)]
        self.assertEqual(recs[2], b"\x00\x01")


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def test_monaco_names_round_trip(self):
        from ntg1.names import NameDecoder
        m = next(x for x in self.disc.members if x.name == "ED722_MO00_1.xac")
        secs = self.disc.inspect(m).sections
        read = lambda n: self.disc.read(m.offset + next(s for s in secs if s.name == n).offset,
                                        next(s for s in secs if s.name == n).size)[20:]
        ze, mmi = read("ZE-NAMEN"), read("ZE-NAMEN-MMI")
        recs = no.read_parents(mmi, no.read_names(ze))
        perm = no.order(recs)
        self.assertEqual(perm, list(range(286)))            # the disc is in collation order

        class S:
            name = "ZE-NAMEN"
        key = lambda r: (r["text"], r["tag"], r["trailer"], r["area"])
        new = no.write_names(ze, recs)
        self.assertEqual([key(r) for r in NameDecoder.decode_all(new, S)], [key(r) for r in NameDecoder.decode_all(ze, S)])
        words = lambda p: p[unpack_from(">I", p, 20)[0] - 20:][:2 * 286]
        self.assertEqual(words(new), words(ze))              # reuse counts as the vendor's
        mm = no.write_mmi(mmi, recs, no.catalog(ze), perm, 0x751)
        self.assertEqual(mm[40:40 + 3 * 286], mmi[40:40 + 3 * 286])
        self.assertEqual(no.aux_table(mm), no.aux_table(mmi))


if __name__ == "__main__":
    unittest.main()
