"""The map gets no road line that passes a point twice: the original has none, and a
roundabout is open lines between its arms (docs/ROUNDABOUTS.md). Synthetic coordinates
only."""
from __future__ import annotations

import math
import unittest

from ntg1 import gdb_country as gc


def seg(a, b, name=None, sign=0, cat=3):
    return (a, b, cat, 0, sign, name, (), False, False, False)


def ring(n=7, r=13, name="RING"):
    """A small one-way ring of ``n`` straight pieces round (1000, 1000), counter-clockwise."""
    pts = [(1000 + round(r * math.cos(2 * math.pi * k / n)), 1000 + round(r * math.sin(2 * math.pi * k / n))) for k in range(n)]
    return pts, [seg(pts[k], pts[(k + 1) % n], name, 1) for k in range(n)]


class OpenLineTests(unittest.TestCase):
    def check(self, segs, lines):
        for l in lines:
            self.assertEqual(len(set(l[5])), len(l[5]), "a line passes a point twice: %r" % (l[5],))
        # every piece of road is drawn exactly once
        drawn = sorted(tuple(sorted(pq)) for l in lines for pq in zip(l[5], l[5][1:]))
        self.assertEqual(drawn, sorted(tuple(sorted(s[:2])) for s in segs))

    def test_a_roundabout_is_two_open_lines_between_its_arms(self):
        pts, segs = ring()
        arms = [0, 2, 3, 5]                                     # four arms, two-way, same name as the ring
        segs += [seg(pts[k], (pts[k][0] + 20 * (pts[k][0] - 1000), pts[k][1] + 20 * (pts[k][1] - 1000)), "RING") for k in arms]
        lines = gc.chains(segs, with_direction=True)
        self.check(segs, lines)
        on_ring = [l for l in lines if l[2] == 1]               # the one-way lines: the ring
        self.assertEqual(len(on_ring), 2)
        for l in on_ring:                                       # each from an arm to an arm, driven along its points
            self.assertIn(l[5][0], [pts[k] for k in arms])
            self.assertIn(l[5][-1], [pts[k] for k in arms])
            i, j = pts.index(l[5][0]), pts.index(l[5][1])
            self.assertEqual(j, (i + 1) % len(pts))
        self.assertEqual(sorted(len(l[5]) - 1 for l in on_ring), [3, 4])
        # the layer's lines keep the one-way bit on both pieces
        self.assertEqual(sum(1 for a, _, p, _ in gc.layer_lines(segs, 0, 0) if a & 0x200), 2)

    def test_a_ring_without_arms_and_a_two_piece_ring(self):
        pts, segs = ring(5)
        lines = gc.chains(segs, with_direction=True)
        self.check(segs, lines)
        self.assertEqual(len(lines), 2)
        two = [seg((0, 0), (30, 0), "R", 1), seg((30, 0), (0, 0), "R", 1)]     # two links between the same two nodes
        lines = gc.chains(two, with_direction=True)
        self.assertEqual(sorted(l[5] for l in lines), [[(0, 0), (30, 0)], [(30, 0), (0, 0)]])

    def test_a_street_that_comes_back_to_itself(self):
        # a stem and a loop at its end, all one street: the loop is cut where the stem joins and once more
        loop = [(100, 0), (150, 40), (200, 0), (150, -40)]
        segs = [seg((0, 0), (100, 0), "S")] + [seg(loop[k], loop[(k + 1) % 4], "S") for k in range(4)]
        lines = gc.chains(segs, with_direction=False)
        self.check(segs, lines)
        self.assertEqual(gc.open_lines([(0, 0), (1, 0), (2, 0)]), [[(0, 0), (1, 0), (2, 0)]])    # a plain line stays


if __name__ == "__main__":
    unittest.main()
