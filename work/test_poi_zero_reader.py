import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.pois import PoiDecoder
from ntg.core import InvalidError
from test_poi_road_probe import fixture


class POIZeroReaderTests(unittest.TestCase):
    def decode(self,raw,global_mode=False):
        b=fixture(raw)
        h={'record_offset':1160,'record_size':len(raw)+1,'block_count':1,
           'block_table_offset':1161+len(raw),'count':1}
        return PoiDecoder._records(b,h,global_references=global_mode)[0]

    def test_absent_zero_and_unknown_extra_are_distinct(self):
        absent=self.decode(bytes([0,0,1,2,3,4,19,104]))
        self.assertIsNone(absent['recordExtra'])
        for extra in (0,2,4,6,173):
            p=self.decode(bytes([128,0,1,2,3,extra,4,19,104]))
            self.assertEqual(p['recordExtra'],extra)
            self.assertEqual((p['cityNameID'],p['linkBlock'],p['linkOffset']),(4,19,104))

    def test_zero_pair_remains_raw_in_both_address_spaces(self):
        for global_mode in (False,True):
            p=self.decode(bytes([128,0,1,2,3,6,4,0,0]),global_mode)
            self.assertEqual((p['recordExtra'],p['linkPrefix'],p['linkOffset']),(6,0,0))
            self.assertEqual(p['linkBlock'],None if global_mode else 0)

    def test_missing_extra_rejected(self):
        with self.assertRaises(InvalidError):self.decode(bytes([128,0,1,2,3]))


if __name__=='__main__':unittest.main()
