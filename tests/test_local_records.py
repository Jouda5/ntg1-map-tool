"""Local relationship records: generation rules (ntg1/local_records.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso

from ntg1 import local_records as lr
from ntg1.attributes import LocalLinkTail

TWO_WAY_LOCAL = 0x020110A4          # class 4, two-way
ONE_WAY_ROUNDABOUT = 0x420010AB     # class 3, one-way along, pair words follow


def chain_graph(n, word=TWO_WAY_LOCAL, side_class=None, side_at=3):
    """n links in a row along the x axis, 100 m each; optionally a side road at one node."""
    links = {i: lr.GLink(i, i, i + 1, word) for i in range(n)}
    xy = {i: (100.0 * i, 0.0) for i in range(n + 1)}
    if side_class is not None:
        links["side"] = lr.GLink("side", side_at, "s", (word & ~7) | side_class)
        xy["s"] = (100.0 * side_at, 100.0)
    return lr.Graph(links, xy)


class RuleTests(unittest.TestCase):
    def test_travel(self):
        self.assertEqual(lr.travel(0x08, 0), 1)
        self.assertEqual(lr.travel(0x08, 1), -1)
        self.assertEqual(lr.travel(0x10, 1), 1)
        self.assertEqual(lr.travel(0x18, 0), 2)
        self.assertEqual(lr.travel(0x00, 1), 0)

    def test_chain_gets_one_record_each_way(self):
        g = chain_graph(6)
        recs = lr.wide_records(g)
        self.assertEqual([(r.source, r.source_end, r.target, r.target_end, r.level) for r in recs],
                         [(0, 1, 5, 0, 7), (5, 0, 0, 1, 7)])
        self.assertEqual([i for i, _ in recs[0].interior], [1, 2, 3, 4])
        self.assertEqual(lr.wide_records(chain_graph(4)), [])        # too short

    def test_side_road_splits_the_chain_only_at_its_level(self):
        # a class-6 side road at node 3 of a 12-link class-4 chain
        g = chain_graph(12, side_class=6, side_at=6)
        got = {(r.source, r.target): r.level for r in lr.wide_records(g)}
        self.assertEqual(got[(0, 11)], 5)        # whole chain while class 6 is ignored
        self.assertEqual(got[(0, 5)], 7)         # the two halves when every link counts
        self.assertEqual(got[(6, 11)], 7)

    def test_one_way_chain_breaks_where_direction_changes(self):
        g = chain_graph(10)
        for i in range(5, 10):
            g.links[i].word |= 0x08              # one-way along
        self.assertEqual({(r.source, r.target) for r in lr.wide_records(g)}, {(0, 4), (4, 0), (5, 9), (9, 5)})

    def test_bridge_does_not_break_the_chain(self):
        g = chain_graph(10)
        g.links[4].word |= 0x40000000            # pair words follow: a bridge
        g.links[4].pair = (0x8400, 0x8000)
        self.assertEqual({(r.source, r.target) for r in lr.wide_records(g)}, {(0, 9), (9, 0)})

    def test_tunnel_breaks_the_chain(self):
        g = chain_graph(11)
        g.links[5].word |= 0x40000000
        g.links[5].pair = (0x8800, 0x8000)
        self.assertEqual({(r.source, r.target) for r in lr.wide_records(g)}, {(0, 4), (4, 0), (6, 10), (10, 6)})

    def test_summary_word(self):
        g = chain_graph(6)
        for i in (1, 2, 3, 4):
            g.links[i].word |= 0x80000
        word = lr.summary_word(g, lr.wide_records(g)[0])
        self.assertEqual(word & 7, 7)
        self.assertEqual(word & 0x100, 0x100)                 # every inner link has bit 19
        self.assertEqual((word >> 5) & 7, (TWO_WAY_LOCAL >> 5) & 7)
        self.assertEqual(word & 0x1C18, TWO_WAY_LOCAL & 0x1C18)

    def test_base4(self):
        for value in (0, 1, 4095, 4096, 4097, 45952, 67092480):
            code = lr.encode_base4(value)
            self.assertLessEqual(abs(lr.decode_base4(code) - value), max(0, value // 4096))
        self.assertEqual(lr.encode_base4(4095), 4095)
        self.assertEqual(lr.encode_base4(45952), (2 << 12) | 2872)

    def test_roundabout(self):
        # four one-way roundabout links A->B->C->D->A and a two-way arm at every node
        ring = "ABCD"
        pos = {"A": (0, 0), "B": (10, 0), "C": (10, 10), "D": (0, 10)}
        xy = dict(pos)
        links = {}
        for i, n in enumerate(ring):
            m = ring[(i + 1) % 4]
            links["r" + n] = lr.GLink("r" + n, n, m, ONE_WAY_ROUNDABOUT, (0x8100, 0))
            links["arm" + n] = lr.GLink("arm" + n, "out" + n, n, TWO_WAY_LOCAL)
            xy["out" + n] = (pos[n][0] * 5 - 20, pos[n][1] * 5 - 20)
        g = lr.Graph(links, xy)
        recs = lr.short_records(g)
        by = {(r.source, r.target, r.direction): r for r in recs}
        self.assertEqual(len([r for r in recs if r.u_turn]), 4)
        first = by[("armA", "armB", 1)]
        self.assertEqual(first.path, ["rA"])
        self.assertEqual(first.code, 0)                          # path as long as the straight line
        self.assertEqual(by[("armB", "armA", 2)].path, ["rA"])    # the same drive, stored at the exit
        third = by[("armA", "armD", 1)]
        self.assertEqual(third.path, ["rA", "rB", "rC"])
        self.assertEqual(lr.RATIO_TABLE[third.code], 6)           # 30 m round for 10 m straight
        self.assertEqual(first.control & 0x0CC0, 0x0440)          # both direction fields 1
        self.assertEqual(by[("armA", "armA", 1)].control & 0x1CC0, 0x1040)

    def test_tail_words_parse_back(self):
        to = [lr.TailRecord(lr.WIDE_CONTROL, [0x10A7, 0x2B38, 0x0123], 0x1234, 1),
              lr.TailRecord(0x0670, [], 0x0200, 0, block=3)]
        frm = [lr.TailRecord(0x0A90, [], 0x0300, 1)]
        words, mode = lr.encode_tail(to, frm)
        self.assertEqual(mode, 3)
        back = LocalLinkTail.parse(words, mode)
        self.assertEqual([(r.controlWord, r.prefixValues, r.targetDescriptorByteOffset, r.targetLowBit,
                           r.explicitBlockOrdinal) for r in back],
                         [(0x0700, [0x10A7, 0x2B38, 0x0123], 0x1234, 0, None), (0x0670, [], 0x0200, 1, 3),
                          (0x0A90, [], 0x0300, 0, None)])


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        from ntg1.costs import CostTables
        from ntg1.geometry import GeometryDecoder
        d = disc()
        cls.decoded = GeometryDecoder.decode(d, next(m for m in d.members if m.name == "ED722_MO00_1.xac"))
        cls.tables = CostTables.decode(d)

    def test_monaco_records_are_reproduced(self):
        res = lr.compare(self.decoded, self.tables)
        self.assertEqual(res["wide_disc"], 296)
        self.assertGreaterEqual(res["wide_both"], 284)
        self.assertEqual(res["wide_level_equal"], res["wide_both"])
        self.assertGreaterEqual(res["wide_summary_equal"], res["wide_both"] - 3)
        self.assertGreaterEqual(res["wide_cost_close"], res["wide_both"] - 12)
        self.assertLessEqual(res["wide_generated"], 340)
        self.assertGreaterEqual(res["short_both"], res["short_disc"] - 2)
        self.assertGreaterEqual(res["u_turn_both"], res["u_turn_disc"] - 2)
        self.assertLessEqual(res["u_turn_generated"], res["u_turn_disc"])

    def test_level2_records(self):
        # level 2: the run's length and cost come first in every payload; a chain's cost
        # is the sum of the runs' costs
        from tests.support import disc
        from ntg1.geometry import GeometryDecoder
        d = disc()
        g = GeometryDecoder.decode(d, next(m for m in d.members if m.name == "ED722_MO00_2.xac"))
        self.assertEqual(g.notes, [])
        res = lr.compare(g, self.tables, level=2)
        self.assertEqual((res["wide_disc"], res["short_disc"]), (6, 34))
        self.assertEqual(res["short_both"], 34)
        self.assertEqual(res["short_code_equal"], 34)
        self.assertEqual(res["wide_cost_close"], res["wide_both"])
        self.assertEqual(res["wide_length_close"], res["wide_both"])

    def test_disc_tails_re_encode(self):
        checked = 0
        for e in self.decoded.edges:
            ad = e.attributeDecoding or {}
            refs = ad.get("localReferences")
            if not refs:
                continue
            refs = [r if isinstance(r, dict) else r.to_json() for r in refs]
            recs = [lr.TailRecord(r["controlWord"], r["prefixValues"], r["targetDescriptorByteOffset"],
                                  1 - r["targetLowBit"], r["explicitBlockOrdinal"]) for r in refs]
            # the words do not depend on where the "to" group ends, only the mode does
            mode = ad["localMode"]
            words, got_mode = lr.encode_tail(recs if mode & 2 else [], [] if mode & 2 else recs)
            self.assertEqual(words, ad["localTail"])
            if mode != 3:
                self.assertEqual(got_mode, mode)
            checked += 1
        self.assertGreater(checked, 300)


if __name__ == "__main__":
    unittest.main()
