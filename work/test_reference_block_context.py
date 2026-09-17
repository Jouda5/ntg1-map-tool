import unittest
from reference_block_context import restrict_graph
from reference_path_constraints import constrain


class RestrictedGraphTests(unittest.TestCase):
    def test_filter_removes_both_incident_directions(self):
        graph = {0: [(10, 0, 1)], 1: [(20, 0, 0), (22, 1, 2)], 2: [(30, 1, 1)]}
        restricted = restrict_graph(graph, [0, 0, 1], {0})
        self.assertEqual(restricted, {0: [(10, 0, 1)], 1: [(20, 0, 0)]})
        self.assertEqual(constrain(restricted, (0, 0, 1), 2, 1)['status'], 'no_walk')

    def test_additional_domain_can_artificially_resolve_ambiguity(self):
        # Two branches after the explicit 0->1 edge. Removing block 1 selects
        # one by assumption: it does not prove which branch the vendor used.
        graph = {0: [(0, 0, 1)], 1: [(0, 0, 0), (0, 1, 2), (0, 2, 3)],
                 2: [(0, 1, 1), (0, 3, 4)], 3: [(0, 2, 1), (0, 4, 4)],
                 4: [(0, 3, 2), (0, 4, 3)]}
        self.assertEqual(constrain(graph, (0, 0, 1), 4, 2)['status'], 'ambiguous')
        restricted = restrict_graph(graph, [0, 0, 0, 1, 0], {0})
        result = constrain(restricted, (0, 0, 1), 4, 2)
        self.assertEqual(result['status'], 'unique')
        self.assertEqual(result['nodes'], [0, 1, 2, 4])


if __name__ == '__main__':
    unittest.main()
