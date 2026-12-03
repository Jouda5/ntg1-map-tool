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
