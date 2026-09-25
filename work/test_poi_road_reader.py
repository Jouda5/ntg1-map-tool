import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.core import InvalidError
from ntg.pois import PoiDecoder
from test_poi_road_probe import fixture


class POIRoadReaderTests(unittest.TestCase):
    def decode(self, raw, **kwargs):
        b = fixture(raw)
        h = {'record_offset': 1160, 'record_size': len(raw)+1, 'block_count': 1,
             'block_table_offset': 1161+len(raw), 'count': 1}
        return PoiDecoder._records(b, h, **kwargs)[0]

    def test_short_and_full_have_same_block_and_offset(self):
        for flags, link in [(0, [19, 104]), (16, [19, 0, 104])]:
            p = self.decode(bytes([0, flags, 1, 2, 3, 4]+link))
            self.assertEqual((p['linkBlock'], p['linkPrefixBytes'], p['linkOffset']), (19, 1, 104))

    def test_global_id_is_not_a_local_block(self):
        raw = bytes([0, 0, 1, 2, 3, 4, 19, 104])
        p = self.decode(raw, global_references=True)
        self.assertEqual((p['linkBlock'], p['linkPrefix'], p['linkPrefixBytes'], p['linkOffset']), (None, 19, 1, 104))

    def test_global_widths_preserve_leading_zeros(self):
        for flags, link, width, offset in [(4, '60df64', 2, 100),
                                            (20, '60df0064', 2, 100),
                                            (24, '0060df0064', 3, 100)]:
            p = self.decode(bytes([0, flags, 1, 2, 3, 4])+bytes.fromhex(link), global_references=True)
            self.assertEqual((p['linkBlock'], p['linkPrefix'], p['linkPrefixBytes'], p['linkOffset']),
                             (None, 0x60df, width, offset))

    def test_global_reference_truncation_rejected(self):
        with self.assertRaises(InvalidError):
            self.decode(bytes.fromhex('0018010203040060df64'), global_references=True)

    def test_zero_fields_are_not_inherited(self):
        p = self.decode(bytes([128, 0, 1, 2, 3, 6, 4, 0, 0]))
        self.assertEqual((p['linkBlock'], p['linkOffset']), (0, 0))

    def test_truncated_local_offset_rejected(self):
        with self.assertRaises(InvalidError):
            self.decode(bytes([0, 16, 1, 2, 3, 4, 19, 104]))


if __name__ == '__main__':
    unittest.main()
