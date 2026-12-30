"""Slip roads by what they join (ntg1/slip_class.py)."""
import unittest

from ntg1 import slip_class as tc

KM = 1000.0
flat = lambda place: place          # the tests' places are metres


def piece(a, b, cls, travel, pa, pb, slip=False):
    return (a, b, 0.0, cls, travel, cls, pa, pb, False, slip)


def motorway(name, places, cls=0):
    """Two carriageways along ``places`` [(node, (x, y))], 30 m apart: {id: piece}; the nodes
    are ``name`` + "e"/"w" + the place's name, the first and last place shared when given as
    a terminal (a name in capitals)."""
    out = {}
    node = lambda side, n: n if n.isupper() else "%s%s-%s" % (name, side, n)
    for k, ((a, pa), (b, pb)) in enumerate(zip(places, places[1:])):
        out["%se%d" % (name, k)] = piece(node("e", a), node("e", b), cls, 1, pa, pb)
        shift = lambda p: (p[0] + 30.0, p[1] + 30.0)
        out["%sw%d" % (name, k)] = piece(node("w", b), node("w", a), cls, 1, shift(pb), shift(pa))
    return out


class SlipRoads(unittest.TestCase):
    def network(self):
        a = motorway("a", [("IN", (0, 0)), ("x", (10 * KM, 0)), ("y", (11 * KM, 0)), ("t", (20 * KM, 0)), ("n", (30 * KM, 0)),
                           ("OUT", (50 * KM, 0))])
        b = motorway("b", [("NORTH", (30 * KM, 40 * KM)), ("n", (30 * KM, 1 * KM)), ("SOUTH", (30 * KM, -40 * KM))])
        road = {"r0": piece("r-s", "r-x", 2, 0, (10.5 * KM, -5 * KM), (10.5 * KM, -200.0)),
                "r1": piece("r-x", "r-n", 2, 0, (10.5 * KM, -200.0), (10.5 * KM, 5 * KM))}
        slips = {
            # a junction with the class-2 road: off the eastbound carriageway to the road, and on again
            "off": piece("ae-x", "r-x", 0, 1, (10 * KM, 0), (10.5 * KM, -200.0), True),
            "on": piece("r-x", "ae-y", 0, 1, (10.5 * KM, -200.0), (11 * KM, 0), True),
            # between the two motorways
            "ab": piece("ae-n", "be-n", 0, 1, (30 * KM, 0), (30 * KM, 1 * KM), True),
            # a turn back onto the other carriageway
            "turn": piece("ae-t", "aw-t", 0, 1, (20 * KM, 0), (20 * KM + 30, 30.0), True),
        }
        return dict(a, **b, **road, **slips)

    def test_a_slip_road_takes_the_class_of_the_lesser_road_it_joins(self):
        report = {}
        got = tc.slip_classes(self.network(), metres=flat, report=report)
        self.assertEqual(got, {"off": 2, "on": 2})
        self.assertEqual(report["slip_roads"], 4)
        self.assertEqual(report["join_no_two_roads"], 1)       # the turn back

    def test_a_local_road_counts_and_a_restricted_one_does_not(self):
        net = self.network()
        del net["r0"], net["r1"]
        local = {"l": ("r-x", "l-1", 4, 0, (10.5 * KM, -200.0), (10.5 * KM, -3 * KM))}
        self.assertEqual(tc.slip_classes(net, local, metres=flat), {"off": 4, "on": 4})
        yard = {"l": ("r-x", "l-1", 6, 0, (10.5 * KM, -200.0), (10.5 * KM, -3 * KM))}
        self.assertEqual(tc.slip_classes(net, yard, metres=flat), {})
        # without the road the exit and the entry lead back onto the motorway they left
        self.assertEqual(tc.slip_classes(net, metres=flat), {})

    def test_no_slip_road_rises(self):
        net = self.network()
        net["ab"] = net["ab"][:3] + (3,) + net["ab"][4:]
        self.assertNotIn("ab", tc.slip_classes(net, metres=flat))


if __name__ == "__main__":
    unittest.main()
