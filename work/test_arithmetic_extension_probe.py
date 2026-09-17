"""Focused checks for the v27 bounded arithmetic rejection certificates."""
import itertools
import math
import unittest

from arithmetic_extension_probe import (
    circular, convert, discrete_headings, evaluate, heading_envelope, lengths,
)


class ArithmeticExtensionTests(unittest.TestCase):
    def test_heading_dp_matches_direct_choices(self):
        vectors = [(9, -1), (2, 6), (7, 5), (2, 2), (-5, 14), (-6, -4)]
        values = [math.degrees(math.atan2(y, x)) % 360 for x, y in vectors]
        options = [set((math.floor(a), math.ceil(a))) for a in values]
        totals = [sum(circular(a, b) for a, b in zip(hs, hs[1:]))
                  for hs in itertools.product(*options)]
        result = heading_envelope(vectors)
        self.assertEqual((result['minimum'], result['maximum']), (min(totals), max(totals)))
        for which in ('minimum', 'maximum'):
            witness = result[which + '_witness']
            self.assertTrue(all(h in possible for h, possible in zip(witness, options)))
            self.assertEqual(result[which], sum(circular(a, b) for a, b in zip(witness, witness[1:])))

    def test_cardinal_signed_rules_are_enclosed(self):
        vectors = [(x, y) for x in (-9, -3, 0, 2, 8) for y in (-7, -1, 0, 4, 11) if (x, y) != (0, 0)]
        base = [math.degrees(math.atan2(y, x)) % 360 for x, y in vectors]
        choices = [{math.floor(h) % 360, math.ceil(h) % 360} for h in base]
        for origin, signed, rule in itertools.product(('east', 'north'), (False, True), ('floor', 'ceil', 'nearest', 'trunc')):
            hs = discrete_headings(vectors, origin, signed, rule)
            if origin == 'north':
                hs = [(90 - h) % 360 for h in hs]
            self.assertTrue(all(h in possible for h, possible in zip(hs, choices)))

    def test_biased_truncation_is_not_claimed_by_envelope(self):
        v = (math.cos(math.radians(-10.2)), math.sin(math.radians(-10.2)))
        h = discrete_headings([v], 'east', True, 'biased_trunc')[0]
        self.assertEqual(h, 351)
        self.assertNotIn(h, {349, 350})

    def test_sp3a_ceil_resolves_lengths_but_not_angle(self):
        first = [[-972956, 3236412], [-972956, 3236420], [-972963, 3236440],
                 [-972964, 3236442], [-972966, 3236442], [-972976, 3236439]]
        second = [[-972251, 3247823], [-972227, 3247820], [-972226, 3247826],
                  [-972221, 3247831], [-972220, 3247833], [-972223, 3247847]]
        a, b = evaluate(first), evaluate(second)
        self.assertEqual(a['lengths']['magnitude_ceil/edge_nearest'], 28)
        self.assertEqual(b['lengths']['magnitude_ceil/edge_nearest'], 18)
        self.assertEqual(a['angles']['magnitude_ceil/east/unsigned_nearest'], 102)
        self.assertEqual(b['angles']['magnitude_ceil/east/unsigned_nearest'], 187)
        self.assertEqual(b['heading_envelopes']['magnitude_ceil']['minimum'], 184)
        self.assertEqual(b['heading_envelopes']['magnitude_ceil']['linear_certificate']['coefficients'], [-1, 2, -2, 0, 1])
        self.assertEqual(a['heading_envelopes']['magnitude_ceil']['linear_certificate']['coefficients'], [-1, 0, 0, 0, 1])
        self.assertFalse(any(value == 183 for value in b['angles'].values()))

    def test_integer_norm_nearest_is_exact_on_control_grid(self):
        for x, y in itertools.product(range(-30, 31), repeat=2):
            squared = x * x + y * y
            root = math.isqrt(squared)
            independently_rounded = root + (4 * squared >= (2 * root + 1) ** 2)
            self.assertEqual(lengths([(0, 1), (x, y), (0, 1)])['edge_nearest'], independently_rounded)


if __name__ == '__main__':
    unittest.main()
