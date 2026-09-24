import unittest

from poi_road_probe import records


def fixture(record):
    data = bytearray(1160)+b'\x05'+record+b'\0\0\0'
    def put(at, value, width=4):
        data[at:at+width] = value.to_bytes(width, 'big')
    put(0, 9, 2); put(4, 1); put(56, 1180); put(60, len(record)+1)
    put(64, 1); put(68, 1181+len(record)); put(72, 3)
    return data


class POIRoadTests(unittest.TestCase):
    def test_short_nonzero_block_is_not_a_u16_offset(self):
        row = records(fixture(bytes([0, 0, 1, 2, 3, 4, 19, 104])))[0]
        self.assertEqual((row['block'], row['offset'], row['offset_width']), (19, 104, 1))
        self.assertEqual(row['link_hex'], '1368')

    def test_width_flag_preserves_small_wide_offsets(self):
        row = records(fixture(bytes([0, 16, 1, 2, 3, 4, 19, 0, 104])))[0]
        self.assertEqual((row['block'], row['offset'], row['offset_width']), (19, 104, 2))
        self.assertEqual(row['link_hex'], '130068')

    def test_zero_pair_and_extra_remain_explicit(self):
        row = records(fixture(bytes([128, 0, 1, 2, 3, 6, 4, 0, 0])))[0]
        self.assertEqual((row['block'], row['offset'], row['extra']), (0, 0, 6))

    def test_short_reference_does_not_consume_extension(self):
        row = records(fixture(bytes([0, 128, 1, 2, 3, 4, 19, 104, 0, 4, 0, 0])))[0]
        self.assertEqual(row['link_hex'], '1368')
        self.assertEqual(row['extension_hex'], '00040000')

    def test_rejects_truncated_reference(self):
        with self.assertRaises(ValueError):
            records(fixture(bytes([0, 16, 1, 2, 3, 4, 19, 104])))

    def test_global_flags_are_outside_scope(self):
        with self.assertRaises(ValueError):
            records(fixture(bytes([0, 6, 1, 2, 3, 4, 19, 104])))

    def test_extension_bounds_and_block_remainder(self):
        for raw in (bytes([0, 128, 1, 2, 3, 4, 19, 104, 0, 3, 0]),
                    bytes([0, 0, 1, 2, 3, 4, 19, 104, 99])):
            with self.assertRaises(ValueError):
                records(fixture(raw))


if __name__ == '__main__':
    unittest.main()
