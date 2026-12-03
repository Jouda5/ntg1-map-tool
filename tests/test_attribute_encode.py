"""Attribute words for OSM roads (ntg1/attribute_encode.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso

from ntg1 import attribute_encode as ae
from ntg1.link_attributes import decode
from ntg1.model import Link


def link(**kw):
    base = dict(id=1, start=1, end=2, functional_class=5, direction="both", speed_category=6)
    base.update(kw)
    return Link(**base)


class RuleTests(unittest.TestCase):
    def test_fields_round_trip_through_the_decoder(self):
        tags = {"highway": "secondary", "maxspeed": "120", "lanes": "4"}
        word, pair, lst = ae.encode(link(direction="forward", speed_category=2, ramp=True, roundabout=True,
                                         controlled_access=False), tags)
        a = decode(word, (pair[0] | 0x8000, pair[1]))
        self.assertEqual((word & 7, a.direction, a.speed_category), (3, "forward", 2))
        self.assertTrue(a.ramp and a.roundabout and a.multi_lane and a.high_speed and a.ramp_pair)
        self.assertFalse(a.controlled_access or a.carries_both_directions or a.has_list)
        self.assertEqual(lst, ())

    def test_routing_class(self):
        self.assertEqual(ae.routing_class({"highway": "motorway"}), 0)
        self.assertEqual(ae.routing_class({"highway": "residential"}), 4)
        self.assertEqual(ae.routing_class({"highway": "residential", "access": "private"}), 6)
        self.assertEqual(ae.routing_class({"highway": "steps"}), 7)

    def test_service_roads_and_tracks_the_disc_lacks_are_restricted_and_slow(self):
        # whatever the disc's own links under such ways are, a new one is no short cut
        rows = [(link(speed_category=4), {"highway": "track"}, 0x02011064, ())] * 5
        t = ae.Templates.learn(rows)
        for tags in ({"highway": "track", "tracktype": "grade1"}, {"highway": "service"}):
            word, _, _ = ae.encode(link(speed_category=4), tags, t)
            self.assertEqual((word & 7, ((word >> 5) & 7) + 1), (ae.MINOR_CLASS, ae.MINOR_SPEED))
        word, _, _ = ae.encode(link(speed_category=6), {"highway": "service", "maxspeed": "50"}, t)
        self.assertEqual(((word >> 5) & 7) + 1, 6)                  # a signed speed stands
        self.assertEqual(ae.routing_class({"highway": "service"}), 6)

    def test_a_numbered_road_keeps_its_class_across_pieces_the_disc_lacks(self):
        # N7: class 2 - new roundabout (two pieces) - class 2 ... class 3; and a new spur of N7 off to the side
        pieces = {"a": (1, 2, 500.0, 2, ("N7",)), "r1": (2, 3, 30.0, None, ("N7",)), "r2": (3, 4, 30.0, None, ("N7",)),
                  "b": (4, 5, 800.0, 2, ("N7",)), "gap": (5, 6, 100.0, None, ("N7",)), "c": (6, 7, 300.0, 3, ("N7",)),
                  "far": (20, 21, 50.0, None, ("N7",)),             # joined to nothing: the road's usual class
                  "new": (30, 31, 900.0, None, ("N99",)),           # a number the disc lacks: the template stands
                  "side": (2, 40, 60.0, None, ()),                  # no number
                  "both": (7, 8, 40.0, None, ("N7", "CR5")), "cr": (8, 9, 400.0, 4, ("CR5",))}
        got = ae.even_classes(pieces)
        self.assertEqual({k: got[k] for k in ("r1", "r2", "far")}, {"r1": 2, "r2": 2, "far": 2})
        self.assertEqual(got["gap"], 2)                             # between class 2 and class 3: the more important
        self.assertEqual(got["both"], 3)                            # the more important of N7 (3) and CR5 (4)
        self.assertNotIn("new", got)
        self.assertNotIn("side", got)
        self.assertEqual(ae.road_numbers({"highway": "primary", "ref": "N 7;E 421"}), ("N7", "E421"))
        self.assertEqual(ae.road_numbers({"highway": "primary_link", "ref": "N 7"}), ())
        word, _, _ = ae.encode(link(), {"highway": "residential"}, cls=2)
        self.assertEqual(word & 7, 2)

    def test_the_network_of_a_class_is_one_piece(self):
        piece = lambda a, b, cls, fixed=True, length=100.0: (a, b, length, cls, fixed)
        main = {"m%d" % i: piece(i, i + 1, 1) for i in range(1, 10)}                # nodes 1..10, node 1 leads outside
        # a new roundabout (class 3 from its tags) between the main road and its continuation
        gap = dict(main, r=piece(10, 11, 3, False, 40.0), far=piece(11, 12, 1), far2=piece(12, 13, 1))
        self.assertEqual(ae.connect_classes(gap, anchors={1}), {"r": 1})
        # a piece that took the class of a crossing street: a short gap is closed over it
        wrong = dict(main, x=piece(10, 11, 4, True, 9.0), far=piece(11, 12, 1))
        self.assertEqual(ae.connect_classes(wrong, anchors={1}), {"x": 1})
        # ... a long way over disc roads is not: the stray piece sinks to the class around it
        island = dict(main, low=piece(10, 11, 3, True, 900.0), stray=piece(11, 12, 1, True, 50.0))
        self.assertEqual(ae.connect_classes(island, anchors={1}), {"stray": 3})
        # a new road of a high class that joins nothing of its class sinks until it does
        new = dict(main, a=piece(20, 21, 3), b=piece(21, 22, 3, True, 400.0), c=piece(22, 1, 3, True, 400.0),
                   t=piece(21, 30, 0, False, 500.0))
        self.assertEqual(ae.connect_classes(new, anchors={1}), {"t": 3})
        # a part that reaches a border node is the network going on in the next tile
        two = dict(main, e=piece(40, 41, 1), f=piece(41, 42, 1))
        self.assertEqual(ae.connect_classes(two, anchors={1, 42}), {})
        # ... joined to the rest only over a short gap in a main road (here a primary piece of class 2),
        # not over a side street
        two["p"] = (10, 40, 20.0, 2, True, ae.main_road_class({"highway": "primary"}))
        self.assertEqual(ae.connect_classes(two, anchors={1, 42}), {"p": 1})
        two["p"] = (10, 40, 20.0, 4, True, ae.main_road_class({"highway": "residential"}))
        self.assertEqual(ae.connect_classes(two, anchors={1, 42}), {})
        self.assertEqual([ae.main_road_class({"highway": h}) for h in ("motorway", "primary_link", "tertiary", "service")],
                         [0, 2, 4, None])

    def test_templates_supply_class_speed_and_other_bits(self):
        rows = [(link(), {"highway": "residential"}, 0x02011086, ())] * 3 + \
               [(link(), {"highway": "residential"}, 0x020110A4, ())]
        t = ae.Templates.learn(rows)
        word, _, _ = ae.encode(link(speed_category=7), {"highway": "residential"}, t)
        self.assertEqual(word & 7, 6)                       # the disc's class for this road type
        self.assertEqual((word >> 5) & 7, 4)                # and its speed (category 5)
        self.assertEqual(word & 0x03000000, 0x02000000)     # template bit 25

    def test_inherit_changes_only_explicit_tags(self):
        disc = 0x020110A4                                   # two-way, speed category 6
        self.assertEqual(ae.inherit(disc, (), link(direction="forward"), {"highway": "residential"}), disc)
        w = ae.inherit(disc, (), link(direction="forward", speed_category=7),
                       {"highway": "residential", "oneway": "yes", "maxspeed": "30"})
        self.assertEqual((w & 0x18, (w >> 5) & 7, w & 0x10000), (0x08, 6, 0))


class DiscTests(unittest.TestCase):
    def test_osm_pieces_match_monaco_links(self):
        require_iso()
        from tests.support import disc
        from ntg1.geometry import GeometryDecoder
        d = disc()
        g = GeometryDecoder.decode(d, next(m for m in d.members if m.name == "ED722_MO00_1.xac"))
        # the disc's own links, shifted by 2 m, must match themselves in the right direction
        pts = [(p.x, p.y) for p in g.points]
        segs = [(e.recordOffset, (pts[e.from_][0] + 2, pts[e.from_][1]), (pts[e.to][0] + 2, pts[e.to][1]))
                for e in g.edges]
        m = ae.match_segments(segs, g)
        good = sum(1 for sid, (e, same) in m.items() if e.recordOffset == sid and same)
        self.assertGreater(good, 0.9 * len(segs))


if __name__ == "__main__":
    unittest.main()
