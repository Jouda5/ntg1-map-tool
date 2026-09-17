import unittest
from node_incidence_probe import decode, encode


class IncidenceStorageTests(unittest.TestCase):
    def test_mixed_metadata_keeps_optional_word_separate(self):
        self.assertEqual(decode(0x9187, [0x02ff, 0x1100], 3), ([(0, 2)], [0x1100]))
        self.assertEqual(encode(0x9187, [(1, 2)], [0x1100], 3), (0x9187, [0x12ff, 0x1100]))

    def test_pair_count_changes_preserve_coordinate_and_optional_flags(self):
        self.assertEqual(encode(0x9187, [(0, 1), (1, 0), (0, 2)], [0x1100], 3),
                         (0x9287, [0x0110, 0x02ff, 0x1100]))
        self.assertEqual(encode(0x9187, [], [0x1100], 3), (0x9087, [0x1100]))

    def test_unknown_escape_padding_and_bounds_fail_explicitly(self):
        for prefix, words, degree in [(0x8387, [0xfe03, 0xdd12, 0x20ff], 3),
                                       (0x8187, [0xff01], 3), (0x8187, [0x03ff], 3),
                                       (0x8f87, [15], 3), (0x8187, [0x01ff], 16)]:
            with self.assertRaises(ValueError):
                decode(prefix, words, degree)
        with self.assertRaises(ValueError):
            encode(0x9187, [(0, 3)], [0x1100], 3)


if __name__ == '__main__':
    unittest.main()
