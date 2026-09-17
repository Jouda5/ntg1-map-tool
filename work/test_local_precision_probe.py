import unittest
from local_precision_probe import trace, interval_match, disjoint, quantity


class PrecisionEvidenceTests(unittest.TestCase):
    def test_directional_topology_can_be_forced_only_one_way(self):
        # Boundary links 10 and 20 bracket the chain. An extra edge at B is
        # irrelevant on arrival at B, but creates ambiguity when leaving B.
        incidence = {
            'outside_a': [(10, 'a')],
            'a': [(10, 'outside_a'), (11, 'middle')],
            'middle': [(11, 'a'), (12, 'b')],
            'b': [(12, 'middle'), (20, 'outside_b'), (30, 'branch')],
            'outside_b': [(20, 'b')], 'branch': [(30, 'b')],
        }
        forward = trace('a', 'b', 10, 20, incidence)
        reverse = trace('b', 'a', 20, 10, incidence)
        self.assertEqual(forward['status'], 'forced')
        self.assertEqual(forward['path'], [11, 12])
        self.assertEqual(reverse['status'], 'branch')
        self.assertEqual(reverse['path'], [])
        self.assertEqual(set(reverse['options']), {(12, 'middle'), (30, 'branch')})

    def test_parallel_edges_remain_ambiguous(self):
        result = trace(0, 1, 9, 10, {0: [(9, 2), (1, 1), (2, 1)]})
        self.assertEqual(result['status'], 'branch')

    def test_target_boundary_cannot_substitute_for_interior(self):
        self.assertEqual(trace(0, 1, 9, 10, {0: [(10, 1)]})['status'], 'excluded_boundary')

    def test_alias_and_quantization_boundaries(self):
        self.assertEqual(quantity(0x23ff), 16368)
        self.assertEqual(quantity(0x1ffc), 16368)
        self.assertTrue(interval_match(16383.9, 0x23ff, 'floor'))
        self.assertFalse(interval_match(16384, 0x23ff, 'floor'))
        # Distinct stored values need not contradict a common latent value
        # when their exponents differ, so compare intervals, not codes alone.
        self.assertFalse(disjoint(0x23ff, 0x1ffd, 'floor'))
        self.assertTrue(disjoint(100, 101, 'floor'))
        self.assertTrue(disjoint(100, 101, 'nearest'))
        with self.assertRaises(ValueError):
            quantity(0x8000)


if __name__ == '__main__':
    unittest.main()
