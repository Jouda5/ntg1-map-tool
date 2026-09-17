import unittest
from reference_path_constraints import constrain


def graph(edges):
    result = {}
    for i, (a, b) in enumerate(edges):
        result.setdefault(a, []).append((i*4, i, b))
        result.setdefault(b, []).append((i*4+2, i, a))
    return result


class ConstraintTests(unittest.TestCase):
    def test_unique_chain_and_exact_length(self):
        g = graph([(9, 0), (0, 1), (1, 2)])
        result = constrain(g, (0, 9, 0), 2, 2)
        self.assertEqual(result['status'], 'unique')
        self.assertEqual(result['edges'], [0, 1, 2])
        self.assertEqual(constrain(g, (0, 9, 0), 2, 1)['status'], 'no_walk')

    def test_diamond_and_parallel_edges_remain_ambiguous(self):
        for edges in [[(9, 0), (0, 1), (1, 3), (0, 2), (2, 3)],
                      [(9, 0), (0, 1), (0, 1), (1, 3)]]:
            self.assertEqual(constrain(graph(edges), (0, 9, 0), 3, 2)['status'], 'ambiguous')

    def test_backtracking_excluded_but_longer_cycles_retained(self):
        self.assertEqual(constrain(graph([(9, 0), (0, 1)]), (0, 9, 0), 0, 2)['status'], 'no_walk')
        g = graph([(0, 1), (1, 2), (2, 0)])
        result = constrain(g, (2, 2, 0), 0, 3)
        self.assertEqual(result['status'], 'unique')
        self.assertEqual(result['nodes'], [2, 0, 1, 2, 0])

    def test_budget_exhaustion_is_not_uniqueness(self):
        g = graph([(9, 0), (0, 1), (1, 2)])
        self.assertEqual(constrain(g, (0, 9, 0), 2, 2, 1)['status'], 'budget_exceeded')

    def test_zero_additional_links_requires_matching_endpoint(self):
        g = graph([(9, 0)])
        self.assertEqual(constrain(g, (0, 9, 0), 0, 0)['status'], 'unique')
        self.assertEqual(constrain(g, (0, 9, 0), 9, 0)['status'], 'no_walk')

    def test_coincident_destination_candidates_are_not_arbitrarily_selected(self):
        g = graph([(9, 0), (0, 1), (0, 2)])
        self.assertEqual(constrain(g, (0, 9, 0), {1, 2}, 1)['status'], 'ambiguous')
        self.assertEqual(constrain(g, (0, 9, 0), {1, 99}, 1)['status'], 'unique')
        self.assertEqual(constrain(g, (0, 9, 0), set(), 1)['status'], 'no_walk')

    def test_invalid_limits_rejected(self):
        for hops, budget in [(-1, 10), (64, 10), (1, 0)]:
            with self.assertRaises(ValueError):
                constrain({}, (0, 0, 0), 0, hops, budget)


if __name__ == '__main__':
    unittest.main()
