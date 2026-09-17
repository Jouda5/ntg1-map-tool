"""Independent small-chain enumeration and exact boundary tests for v28."""
import itertools
import unittest
from fractions import Fraction as F

from shared_x_precision import (
    Interval as I, cell, edge_options, feasible, preimage, rounding_bin,
    solve, turn, union,
)

FIRST = [[-972956, 3236412], [-972956, 3236420], [-972963, 3236440],
         [-972964, 3236442], [-972966, 3236442], [-972976, 3236439]]
SECOND = [[-972251, 3247823], [-972227, 3247820], [-972226, 3247826],
          [-972221, 3247831], [-972220, 3247833], [-972223, 3247847]]
DE3X = [[673371, 5616971], [673358, 5617004], [673349, 5617037],
        [673339, 5617106], [673347, 5617209], [673348, 5617219]]


class SharedXTests(unittest.TestCase):
    def test_open_ties_and_storage_cells(self):
        for x in range(-3, 4):
            r = rounding_bin(x)
            self.assertEqual(r.lc, x > 0)
            self.assertEqual(r.hc, x < 0)
            self.assertTrue(r.contains(F(x)))
            self.assertEqual(cell(x, F(1, 2)), r.shift(-x))
        self.assertTrue(I(F(0), F(0), False, True).empty)

    def test_union_keeps_single_point_holes(self):
        a, b = I(F(0), F(1), True, False), I(F(1), F(2), False, True)
        self.assertEqual(union([b, a]), [a, b])
        self.assertEqual(union([a, b, I(F(1), F(1))]), [I(F(0), F(2))])
        self.assertEqual(union([I(F(0), F(3), False, False), I(F(1), F(2))]), [I(F(0), F(3), False, False)])

    def test_sign_sensitive_coefficient_preimages(self):
        self.assertEqual(preimage(1, (F(1), F(2)), 'outer'), I(F(1, 4), F(3, 2), True, False))
        self.assertEqual(preimage(1, (F(1), F(2)), 'inner'), I(F(1, 2), F(3, 4), True, False))
        self.assertEqual(preimage(-1, (F(1), F(2)), 'inner'), I(F(-3, 4), F(-1, 2), False, True))
        self.assertEqual(preimage(0, (F(1), F(2)), 'outer'), I(F(-1, 2), F(1, 2), False, False))
        self.assertEqual(preimage(0, (F(1), F(2)), 'inner'), I(F(-1, 4), F(1, 4), False, False))

    def test_independent_vector_sequence_enumeration(self):
        # Enumerate every edge-vector sequence first, then separately propagate
        # its shared endpoint intervals. Compare all attainable target pairs
        # with the DP, including reversed chains and signed coordinates.
        for original in ([[0, 0], [1, 2], [2, 1], [4, 2]],
                         [[-5, 1], [-3, 0], [-4, 3], [-1, 4]]):
            for points in (original, original[::-1]):
                radius = F(1, 2)
                scales = [(F(1), F(1))] * 3
                options = [edge_options(a, b, radius, 'inner', (F(1), F(1))) for a, b in zip(points, points[1:])]
                all_pairs, possible = set(), set()
                for sequence in itertools.product(*options):
                    pair = (sequence[1]['length'], sum(turn(a['heading'], b['heading']) for a, b in zip(sequence, sequence[1:])))
                    all_pairs.add(pair)
                    reachable = cell(points[0][0], radius)
                    for i, edge in enumerate(sequence):
                        reachable = reachable.add(edge['difference']).intersect(cell(points[i + 1][0], radius))
                        if reachable.empty:
                            break
                    if not reachable.empty:
                        possible.add(pair)
                for length, angular in all_pairs:
                    result = feasible(points, radius, length, [angular, angular], 'inner', scales=scales)
                    self.assertEqual(result['feasible'], (length, angular) in possible)
                    if result['feasible']:
                        offsets = [F(*v) for v in result['vertex_offsets']]
                        for i, vector in enumerate(result['integer_vectors']):
                            dx = points[i + 1][0] - points[i][0] + offsets[i + 1] - offsets[i]
                            self.assertTrue(rounding_bin(vector[0]).contains(dx))

    def test_existing_sp3a_witnesses_and_reversal(self):
        for points, length, angular in ((FIRST, 28, 102), (SECOND, 18, 183)):
            for ordered in (points, points[::-1]):
                result = solve(ordered, F(49, 100), length, [angular, angular])
                self.assertEqual(result['status'], 'continuous_x_witness')
                self.assertTrue(result['inner']['resnaps_to_source'])
                self.assertTrue(result['witness_verification']['independently_certified'])

    def test_de3x_x_cells_excluded(self):
        for points in (DE3X, DE3X[::-1]):
            result = solve(points, F(1, 2), 207, [27, 27])
            self.assertEqual(result['status'], 'continuous_x_rejected')
            closed = solve(points, F(1, 2), 207, [27, 27], closed_cells=True)
            self.assertEqual(closed['status'], 'continuous_x_rejected')

    def test_relaxed_vectors_can_fail_shared_endpoint_constraints(self):
        points = [[0, 0], [1, 2], [2, 1], [4, 2]]
        options = [edge_options(a, b, F(1, 2), 'outer', (F(1), F(1))) for a, b in zip(points, points[1:])]
        pairs = {(s[1]['length'], sum(turn(a['heading'], b['heading']) for a, b in zip(s, s[1:])))
                 for s in itertools.product(*options)}
        self.assertIn((2, 117), pairs)
        result = feasible(points, F(1, 2), 2, [117, 117], 'outer',
                          scales=[(F(1), F(1))] * 3, closed_cells=True)
        self.assertFalse(result['feasible'])

    def test_resource_limit_is_not_exclusion(self):
        result = solve(FIRST, F(1, 2), 28, [102, 102], max_states=1)
        self.assertEqual(result['status'], 'resource_inconclusive')
        self.assertFalse(result['outer']['complete'])

    def test_invalid_inputs(self):
        for radius in (.5, F(-1), F(3, 4)):
            with self.assertRaises(ValueError):
                feasible(FIRST, radius, 28, [102, 102], 'outer')
        with self.assertRaises(ValueError):
            feasible(FIRST[:3], F(1, 2), 28, [102, 102], 'outer')
        with self.assertRaises(ValueError):
            preimage(0, (F(0), F(1)), 'outer')


if __name__ == '__main__':
    unittest.main()
