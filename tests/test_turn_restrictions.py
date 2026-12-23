"""Turn restrictions and z-levels in node records (ntg1/turn_restrictions.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso

from ntg1 import turn_restrictions as tr


class RuleTests(unittest.TestCase):
    def test_encode_decode(self):
        flags, words = tr.encode([(0, 1), (2, 1), (1, 3)])
        self.assertEqual((flags, words), (2, [0x1012, 0x31FF]))
        self.assertEqual(sorted(tr.decode(flags, words)[0]), [(0, 1), (1, 3), (2, 1)])
        self.assertEqual(tr.encode([(1, 1)]), (0, []))              # no U-turn entries
        flags, words = tr.encode([(1, 0)], z=-1)
        self.assertEqual((flags, words), (0x11, [0x01FF, 0x0F00]))
        self.assertEqual(tr.decode(flags, words), ([(1, 0)], -1))
        self.assertEqual(tr.decode(0x10, [0x1100]), ([], 1))

    def test_a_turn_beyond_the_15th_link_is_left_out(self):
        """The toll station of Spain's AP-6: 26 links at a node, a turn forbidden from the
        last to the second (Dec 23: it stopped the country's build)."""
        from types import SimpleNamespace as Obj
        links = {i: Obj(a=0, b=i + 1) for i in range(26)}
        self.assertEqual(tr.node_metadata(Obj(links=links), {(0, 25, 1)}), {})
        self.assertEqual(tr.node_metadata(Obj(links=links), {(0, 25, 1), (0, 14, 2)}), {0: tr.encode([(14, 2)])})
        many = [(f, t) for f in range(7) for t in range(7) if f != t]
        self.assertEqual(len(tr.decode(*tr.encode(tr.fitting(many)))[0]), 28)
        self.assertEqual(tr.fitting(many[:20]), sorted(many[:20]))

    def test_from_osm(self):
        class Osm:
            relations = {1: ({"type": "restriction", "restriction": "no_left_turn"},
                             [("way", 10, "from"), ("node", 5, "via"), ("way", 11, "to")]),
                         2: ({"type": "restriction", "restriction": "only_straight_on"},
                             [("way", 11, "from"), ("node", 5, "via"), ("way", 12, "to")]),
                         3: ({"type": "restriction", "restriction": "no_right_turn"},
                             [("way", 12, "from"), ("way", 13, "via"), ("way", 10, "to")])}
        two_way, one_way_in = 0x020110A4, 0x020110AC          # along the stored direction only
        links = {"a": (4, 5, 10, two_way), "b": (5, 6, 11, two_way), "c": (5, 7, 12, two_way),
                 "d": (8, 5, 13, one_way_in)}
        got, report = tr.from_osm(Osm, links)
        # only_straight_on from b: a is forbidden, d cannot be entered from node 5
        self.assertEqual(got, {(5, "a", "b"), (5, "b", "a")})
        self.assertEqual((report["relations"], report["used"], report["skipped"]), (3, 2, 1))


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        from ntg1.geometry import GeometryDecoder
        d = disc()
        cls.decoded = GeometryDecoder.decode(d, next(m for m in d.members if m.name == "ED722_MO00_1.xac"))

    def test_words_re_encode(self):
        checked = 0
        for r in self.decoded.records:
            if r.coordinateWords != 3 or not (r.words[0] >> 8) & 0x3F:
                continue
            flags = (r.words[0] >> 8) & 0x3F
            from ntg1.geometry import GeometryDecoder
            meta = GeometryDecoder.node_layout(r).metadata
            turns, z = tr.decode(flags, meta)
            again = tr.encode(turns, z)
            self.assertEqual(again[0], flags)
            self.assertEqual(sorted(tr.decode(*again)[0]), sorted(turns))
            checked += 1
        self.assertGreater(checked, 200)

    def test_restrictions_explain_left_out_junction_paths(self):
        from ntg1 import local_records as lr
        stored = tr.from_decoded(self.decoded)
        self.assertEqual(len(stored), 114)
        a, b = lr.compare(self.decoded), lr.compare(self.decoded, restrictions=True)
        self.assertEqual(b["short_both"], a["short_both"])
        self.assertLess(b["short_generated"], a["short_generated"])


if __name__ == "__main__":
    unittest.main()
