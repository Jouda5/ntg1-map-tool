import unittest

from global_poi_probe import records
from test_poi_road_probe import fixture


class GlobalPOITests(unittest.TestCase):
    def row(self, flags, reference, city_extra=b'', extension=b''):
        return records(fixture(bytes([0, flags, 1, 2, 3, 4])+city_extra+reference+extension))[0]

    def test_short_offset_discriminates_legacy_split(self):
        r = self.row(4, bytes.fromhex('60df64'))
        self.assertEqual((r['global_block_id'], r['offset']), (0x60df, 100))
        self.assertEqual((r['legacy_prefix'], r['legacy_offset']), (0x60, 0xdf64))

    def test_leading_zero_prefix_is_preserved(self):
        r = self.row(24, bytes.fromhex('009ca55262'))
        self.assertEqual((r['global_block_id'], r['prefix_width'], r['offset_width']), (0x9ca5, 3, 2))
        self.assertEqual(r['link_hex'], '009ca55262')

    def test_small_id_is_global_not_local_ordinal(self):
        r = self.row(0, bytes.fromhex('1368'))
        self.assertEqual((r['global_block_id'], r['offset']), (19, 104))

    def test_zero_pair_is_retained(self):
        r = self.row(0, b'\0\0')
        self.assertEqual((r['global_block_id'], r['offset']), (0, 0))

    def test_city_extra_and_extension_boundaries(self):
        r = self.row(0x96, bytes.fromhex('67b91a88'), b'\0\x63', bytes.fromhex('00040000'))
        self.assertEqual((r['city_extra'], r['link_hex'], r['extension_hex']), (99, '67b91a88', '00040000'))

    def test_truncation_and_remainder_rejected(self):
        for flags, raw in ((4, b'\x60\xdf'), (0, b'\0\0\0'), (128, b'\0\0\0\x03\0')):
            with self.assertRaises(ValueError):
                self.row(flags, raw)


if __name__ == '__main__':
    unittest.main()
