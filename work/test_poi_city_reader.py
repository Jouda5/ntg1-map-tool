import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.pois import PoiDecoder
from ntg.core import InvalidError
from test_poi_road_probe import fixture


class POICityReaderTests(unittest.TestCase):
    def decode(self,raw,global_mode=True):
        b=fixture(raw);h={'record_offset':1160,'record_size':len(raw)+1,'block_count':1,'block_table_offset':1161+len(raw),'count':1}
        return PoiDecoder._records(b,h,global_references=global_mode)[0]

    def test_raw_extra_retains_ffff_zero_and_other_values(self):
        for value in (0,99,65535):
            p=self.decode(bytes([0,2,1,2,3,3])+value.to_bytes(2,'big')+bytes([19,104]))
            self.assertEqual((p['cityNameID'],p['cityReferenceExtra'],p['linkPrefix'],p['linkOffset']),(3,value,19,104))

    def test_absent_local_or_global_extra_is_none(self):
        for global_mode in (False,True):
            p=self.decode(bytes([0,0,1,2,3,4,19,104]),global_mode)
            self.assertIsNone(p['cityReferenceExtra'])
            self.assertEqual(p['cityNameID'],4)

    def test_truncated_extra_rejected(self):
        with self.assertRaises(InvalidError):self.decode(bytes([0,2,1,2,3,3,255]))


if __name__=='__main__':unittest.main()
