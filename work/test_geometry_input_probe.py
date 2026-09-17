import math
import itertools
import unittest
from geometry_input_probe import metric_lengths, precision_cost_bounds


class GeometryMetricTests(unittest.TestCase):
    def test_fixed_metric_length_and_reversal(self):
        points = [{'x': 0, 'y': 0}, {'x': 3, 'y': 0}, {'x': 3, 'y': 4}]
        lengths, bounds = metric_lengths(points)
        expected = 3*111195/72000*math.cos(math.radians(4/3*9e-6)) + 4*111195*9e-6
        self.assertAlmostEqual(sum(lengths), expected)
        reverse, reverse_bounds = metric_lengths(points[::-1])
        self.assertEqual(lengths, reverse[::-1])
        self.assertAlmostEqual(bounds[0], reverse_bounds[0])
        self.assertAlmostEqual(bounds[1], reverse_bounds[1])

    def test_relaxed_bounds_include_endpoint_cell_corners(self):
        points = [{'x': 0, 'y': 0}, {'x': 3, 'y': 4}]
        _, (lo, hi) = metric_lengths(points)
        sx = 111195/72000*math.cos(math.radians(2*9e-6))
        sy = 111195*9e-6
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                latent = math.hypot((3+dx)*sx, (4+dy)*sy)
                self.assertLessEqual(lo, latent)
                self.assertLessEqual(latent, hi)

    def test_subdivision_cannot_shorten_fixed_straight_line(self):
        direct, _ = metric_lengths([{'x': 0, 'y': 0}, {'x': 10, 'y': 0}])
        split, _ = metric_lengths([{'x': 0, 'y': 0}, {'x': 4, 'y': 0}, {'x': 10, 'y': 0}])
        self.assertAlmostEqual(sum(direct), sum(split))


class GeometryCostBoundTests(unittest.TestCase):
    def test_bounds_contain_every_native_cell_corner_configuration(self):
        points = [{'x': 0, 'y': 0}, {'x': 20, 'y': 4}, {'x': 33, 'y': 18}, {'x': 50, 'y': 21}]
        table = {'primaryValues': [100]*512, 'auxiliaryValues': [10]*8}
        result = precision_cost_bounds(points, [0, 0, 0], table)
        sx = 111195/72000*math.cos(math.radians(sum(p['y'] for p in points)/4*9e-6))
        sy = 111195*9e-6
        # Independent cost calculation in the *same fixed metric*, at all
        # 4**4 joint corner choices, including shared-node dependencies.
        for shifts in itertools.product([(-.5, -.5), (-.5, .5), (.5, -.5), (.5, .5)], repeat=4):
            ps = [((p['x']+d[0])*sx, (p['y']+d[1])*sy) for p, d in zip(points, shifts)]
            vs = [(b[0]-a[0], b[1]-a[1]) for a, b in zip(ps, ps[1:])]
            bearings = [math.atan2(v[1], v[0]) for v in vs]
            angles = [abs(math.degrees((b-a+math.pi)%(2*math.pi)-math.pi)) for a,b in zip(bearings,bearings[1:])]
            actual = 100*math.hypot(*vs[1])+10*sum(angles)
            self.assertLessEqual(result['cost_bounds'][0], actual+1e-8)
            self.assertLessEqual(actual, result['cost_bounds'][1]+1e-8)

    def test_unsupported_zero_heading_and_mixed_factors(self):
        points = [{'x': x, 'y': 0} for x in (0, 0, 10, 20)]
        table = {'primaryValues': [100]*512, 'auxiliaryValues': list(range(8))}
        with self.assertRaises(ValueError):
            precision_cost_bounds(points, [0, 0, 0], table)
        with self.assertRaises(ValueError):
            precision_cost_bounds(points, [0, 1, 0], table)


if __name__ == '__main__':
    unittest.main()
