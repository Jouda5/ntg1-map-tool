import itertools
import unittest
from fractions import Fraction as F

from axis_precision_probe import enclosed_edge, node_boxes
from test_axis_precision_probe import FIRST, SECOND
from x_precision_screen import edge_enclosure, reachable
from xy_precision_screen import xy_edge_enclosure


class XYPrecisionScreenTests(unittest.TestCase):
    def test_interval_vectors_match_rational_reference(self):
        de3x = [[673371, 5616971], [673358, 5617004], [673349, 5617037],
                [673339, 5617106], [673347, 5617209], [673348, 5617219]]
        for points in (FIRST, SECOND, de3x):
            boxes = node_boxes(points, F(1, 2), 'xy')
            for a, b, box_a, box_b in zip(points, points[1:], boxes, boxes[1:]):
                candidate = xy_edge_enclosure(a, b)
                reference = enclosed_edge(box_a, box_b)
                self.assertEqual({(x, y) for _, _, x, y in candidate['vectors']},
                                 {tuple(v['vector']) for v in reference['vectors']})
                self.assertEqual(candidate['zero_vector_enclosed'], reference['zero_vector_enclosed'])

    def test_xy_contains_x_only_and_admits_diagnostic_targets(self):
        for points, length, angular in ((FIRST, 28, 102), (SECOND, 18, 183)):
            edges = []
            for a, b in zip(points, points[1:]):
                xy = xy_edge_enclosure(a, b)
                self.assertTrue(set(edge_enclosure(a, b)['vectors']).issubset(set(xy['vectors'])))
                edges.append(xy)
            result = reachable(edges, length, [angular, angular])
            self.assertEqual(result['outcome'], 'relaxed_feasible')

    def test_zero_vectors_are_explicit_and_domain_is_bounded(self):
        enclosure = xy_edge_enclosure([0, 4000000], [1, 4000001])
        self.assertTrue(enclosure['zero_vector_enclosed'])
        self.assertTrue(all((x, y) != (0, 0) for _, _, x, y in enclosure['vectors']))
        for points in (([0, 0], [1, 0]), ([0, 10000000], [1, 10000000])):
            with self.assertRaises(ValueError):
                xy_edge_enclosure(*points)


if __name__ == '__main__':
    unittest.main()
