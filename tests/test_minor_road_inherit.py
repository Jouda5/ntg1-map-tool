"""A service road or track does not take the word of a through road of the disc it lies
on (docs/ROUNDABOUTS.md, "The stub of a moved road"). Synthetic coordinates only."""
from __future__ import annotations

import math
import unittest
from types import SimpleNamespace as NS

from ntg1 import attribute_encode as ae

THROUGH = 0x220110A3            # a disc word of routing class 3 (a through road, with a road-number list)
STREET = 0x010110A4             # routing class 4


class MinorRoadTests(unittest.TestCase):
    def test_a_service_road_never_inherits_a_through_road(self):
        self.assertFalse(ae.may_inherit({"highway": "service"}, (), THROUGH))
        self.assertFalse(ae.may_inherit({"highway": "track", "tracktype": "grade1"}, (), THROUGH & ~7 | 1))
        self.assertTrue(ae.may_inherit({"highway": "service"}, (), STREET))            # a local road of the disc
        self.assertTrue(ae.may_inherit({"highway": "residential"}, (), THROUGH))       # a street may
        self.assertTrue(ae.may_inherit({"highway": "service"}, ()))                    # no word given: as before
        self.assertFalse(ae.may_inherit({"highway": "tertiary", "junction": "roundabout"}, (), THROUGH))

    def test_the_stub_of_a_moved_road_lies_on_the_old_road_but_is_encoded_as_new(self):
        """An old through road ran straight into a junction; now the street bends off to a new
        junction and a dead-end service road is left on the old line."""
        lat, lon = 50.0, 14.4
        kx, ky = 111320 * math.cos(math.radians(lat)), 111320

        def nat(dx, dy):
            return (round((lon + dx / kx) * 72000), round((lat + dy / ky) / 0.000009))
        old = NS(points=[NS(x=x, y=y) for x, y in (nat(-200, 0), nat(0, 0))],
                 edges=[NS(from_=0, to=1, recordOffset=1,
                           attributeDecoding={"pairWords": None, "expandedDictionaryWord": THROUGH})])
        stub = (7, nat(-60, 1), nat(-25, -2))                   # the service road, 35 m, on the old line
        street = (8, nat(-150, 1), nat(-60, 1))                 # the street before the bend, also on it
        matched = ae.match_segments([stub, street], old)
        self.assertEqual(set(matched), {7, 8})                  # both lie on the old link
        tags = {7: {"highway": "service"}, 8: {"highway": "residential", "name": "Old Street"}}
        kept = {k for k, (e, _) in matched.items()
                if ae.may_inherit(tags[k], tuple(e.attributeDecoding["pairWords"] or ()),
                                  e.attributeDecoding["expandedDictionaryWord"])}
        self.assertEqual(kept, {8})


if __name__ == "__main__":
    unittest.main()
