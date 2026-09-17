"""Independent boundary checks for the axis-specific precision certificates."""
import itertools
import unittest
from fractions import Fraction as F

from joint_integer_geometry import edge_vector
from axis_precision_probe import (
    certified_heading, enclosed_edge, first_quadrant_trig, grid_solve,
    node_boxes, pi_interval, relaxed, symmetric_nearest,
)


FIRST = [[-972956, 3236412], [-972956, 3236420], [-972963, 3236440],
         [-972964, 3236442], [-972966, 3236442], [-972976, 3236439]]
SECOND = [[-972251, 3247823], [-972227, 3247820], [-972226, 3247826],
          [-972221, 3247831], [-972220, 3247833], [-972223, 3247847]]


class AxisPrecisionTests(unittest.TestCase):
    def test_machin_interval_and_exact_trig_values(self):
        decimal_lower = F('3.14159265358979323846264338327950288419716939937510')
        lo, hi = pi_interval()
        self.assertLess(lo, decimal_lower)
        self.assertGreater(hi, decimal_lower + F(1, 10 ** 50))
        c, s = first_quadrant_trig(F(30))
        self.assertLessEqual(c[0] ** 2, F(3, 4))
        self.assertGreaterEqual(c[1] ** 2, F(3, 4))
        self.assertLessEqual(s[0], F(1, 2))
        self.assertGreaterEqual(s[1], F(1, 2))
        self.assertEqual(first_quadrant_trig(F(90)), ((F(0), F(0)), (F(1), F(1))))

    def test_symmetric_ties_and_integer_headings(self):
        self.assertEqual(symmetric_nearest(F(1, 2)), 1)
        self.assertEqual(symmetric_nearest(F(-1, 2)), -1)
        self.assertEqual(symmetric_nearest(F(-49, 100)), 0)
        for vector, expected in [((1, 0), 0), ((0, 1), 90), ((-1, 0), 180), ((0, -1), 270),
                                 ((1, 1), 45), ((-13, -2), 189), ((-13, -3), 193), ((-13, -4), 197)]:
            self.assertEqual(certified_heading(*vector), expected)

    def test_exact_enclosure_contains_grid_vectors(self):
        radius = F(49, 100)
        for points, axes in itertools.product((FIRST, SECOND), ('x', 'y', 'xy')):
            boxes = node_boxes(points, radius, axes)
            offsets = list(itertools.product((-radius, F(0), radius) if 'x' in axes else (F(0),),
                                             (-radius, F(0), radius) if 'y' in axes else (F(0),)))
            for a, b, ba, bb in zip(points, points[1:], boxes, boxes[1:]):
                enclosure = enclosed_edge(ba, bb)
                admitted = {tuple(v['vector']) for v in enclosure['vectors']}
                if enclosure['zero_vector_enclosed']:
                    admitted.add((0, 0))
                for off_a, off_b in itertools.product(offsets, repeat=2):
                    pa = [float(F(v) + d) for v, d in zip(a, off_a)]
                    pb = [float(F(v) + d) for v, d in zip(b, off_b)]
                    self.assertIn(edge_vector(pa, pb, 'native_integer'), admitted)

    def test_closed_y_cells_reject_both_source_targets(self):
        first = relaxed(FIRST, F(1, 2), 'y', 28, [102, 102])
        second = relaxed(SECOND, F(1, 2), 'y', 18, [183, 183])
        self.assertFalse(first['feasible_in_relaxation'])
        self.assertEqual(first['permitted_angular_parities'], [1])
        self.assertFalse(second['feasible_in_relaxation'])
        self.assertEqual(second['angular_minimum'], 185)
        self.assertEqual(min(second['target_length_angular_values']), 189)
        self.assertTrue(first['direct_enumeration_verified'] and second['direct_enumeration_verified'])

    def test_x_only_shared_vertex_witnesses(self):
        for points, length, angular in ((FIRST, 28, 102), (SECOND, 18, 183)):
            found = grid_solve(points, F(49, 100), 'x', length, [angular, angular])
            self.assertTrue(found['feasible_on_grid'] and found['resnaps_to_source'])
            self.assertEqual([p[1] for p in found['witness']], [p[1] for p in points])
            self.assertEqual(found['measurement']['length'], length)
            self.assertEqual(found['measurement']['angular'], angular)

    def test_zero_vector_is_explicitly_unsupported(self):
        box = (F(1), F(1), F(1), F(1))
        result = enclosed_edge(box, box)
        self.assertEqual(result['vectors'], [])
        self.assertTrue(result['zero_vector_enclosed'])
        with self.assertRaises(ValueError):
            certified_heading(0, 0)


if __name__ == '__main__':
    unittest.main()
