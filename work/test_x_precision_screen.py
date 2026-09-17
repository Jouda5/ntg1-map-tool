import itertools
import random
import unittest
from fractions import Fraction as F

from axis_precision_probe import pi_interval, series_interval
from x_precision_screen import (DENOMINATOR, circular_turn, edge_enclosure,
                                reachable, scale_interval, vector_info)


def direct_pairs(edges):
    return {(sum(v[1] for v in sequence[1:-1]),
             sum(circular_turn(a[0], b[0]) for a, b in zip(sequence, sequence[1:])))
            for sequence in itertools.product(*(edge['vectors'] for edge in edges))}


class PrecisionScreenTests(unittest.TestCase):
    def test_fixed_point_scale_encloses_higher_order_rational_series(self):
        rng = random.Random(28)
        p, q = pi_interval()
        for y_sum in [0, 1, 20000000, 10000000, 11233975] + [rng.randrange(20000001) for _ in range(16)]:
            lower, upper = scale_interval(y_sum)
            a, b = F(y_sum) * p / 40000000, F(y_sum) * q / 40000000
            reference_lower = F(125, 81) * series_interval(b, terms=20)[0]
            reference_upper = F(125, 81) * series_interval(a, terms=20)[1]
            self.assertLessEqual(F(lower, DENOMINATOR), reference_lower)
            self.assertGreaterEqual(F(upper, DENOMINATOR), reference_upper)
            self.assertLess(upper - lower, 100)

    def test_de3x_certificate_against_all_243_vector_sequences(self):
        points = [[673371, 5616971], [673358, 5617004], [673349, 5617037],
                  [673339, 5617106], [673347, 5617209], [673348, 5617219]]
        edges = [edge_enclosure(a, b) for a, b in zip(points, points[1:])]
        pairs = direct_pairs(edges)
        self.assertEqual({length for length, _ in pairs}, {207})
        self.assertNotIn((207, 27), pairs)
        result = reachable(edges, 207, [27, 27])
        self.assertEqual(result['outcome'], 'rejected')
        self.assertEqual(result['target_angular_values'], [26])
        broad = reachable(edges, 207, [0, 720])
        self.assertEqual(broad['target_angular_values'], sorted(a for length, a in pairs if length == 207))

    def test_pruned_bitsets_equal_direct_cartesian_targets(self):
        rng = random.Random(202628)
        for trial in range(12):
            edges = []
            for _ in range(rng.randrange(3, 8)):
                vectors = []
                for _ in range(rng.randrange(1, 4)):
                    x, y = rng.randrange(-5, 6), rng.randrange(-5, 6)
                    if x == y == 0:
                        x = 1
                    heading, length = vector_info(x, y)
                    vectors.append((heading, length, x, y))
                edges.append(dict(vectors=vectors))
            pairs = direct_pairs(edges)
            test_targets = list(sorted(pairs))[::max(1, len(pairs) // 8)]
            test_targets.extend([(0, 0), (100, 10)])
            for length, angular in test_targets:
                result = reachable(edges, length, [max(0, angular - 1), angular + 1])
                expected = any(l == length and angular - 1 <= a <= angular + 1 for l, a in pairs)
                self.assertEqual(result['outcome'] == 'relaxed_feasible', expected)
                if result['reason'] not in ('length_outside_edge_sum_envelope', 'angle_outside_universal_envelope'):
                    self.assertEqual(result['target_angular_values'], sorted({a for l, a in pairs if l == length and a <= angular + 1}))

    def test_orientation_reversal_preserves_relaxed_quantities(self):
        points = [[-972251, 3247823], [-972227, 3247820], [-972226, 3247826],
                  [-972221, 3247831], [-972220, 3247833], [-972223, 3247847]]
        forward = [edge_enclosure(a, b) for a, b in zip(points, points[1:])]
        reverse_points = list(reversed(points))
        reverse = [edge_enclosure(a, b) for a, b in zip(reverse_points, reverse_points[1:])]
        self.assertEqual(direct_pairs(forward), direct_pairs(reverse))
        for a, b in zip(forward, reversed(reverse)):
            self.assertEqual({((h + 180) % 360, length, -x, -y) for h, length, x, y in a['vectors']}, set(b['vectors']))

    def test_resource_guard_is_unsupported_never_rejection(self):
        edges = [edge_enclosure([0, 4000000], [1, 4000001])] * 4
        result = reachable(edges, 2, [0, 540], state_limit=0)
        self.assertEqual(result['outcome'], 'unsupported')
        self.assertEqual(result['reason'], 'state_limit')
        self.assertIsNone(result['target_angular_values'])

    def test_zero_vectors_are_marked_and_excluded(self):
        edge = edge_enclosure([0, 4000000], [0, 4000000])
        self.assertTrue(edge['zero_vector_enclosed'])
        self.assertTrue(all(x != 0 or y != 0 for _, _, x, y in edge['vectors']))

    def test_malformed_domains_rejected_explicitly(self):
        for value in (-1, 20000001, 1.5, True):
            with self.assertRaises(ValueError):
                scale_interval(value)
        with self.assertRaises(ValueError):
            edge_enclosure([1.5, 1], [2, 3])
        with self.assertRaises(ValueError):
            reachable([], 1, [0, 1])
        with self.assertRaises(ValueError):
            reachable([dict(vectors=[]) for _ in range(3)], 1, [2, 1])


if __name__ == '__main__':
    unittest.main()
