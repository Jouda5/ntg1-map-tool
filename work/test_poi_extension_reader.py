import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'webapp'))
from ntg.pois import PoiDecoder
from ntg.core import InvalidError
from test_poi_road_probe import fixture


class POIExtensionReaderTests(unittest.TestCase):
    def test_mixed_offsets_and_local_address_space(self):
        value=PoiDecoder.reference_extension(bytes.fromhex('000a0002400264031234'))
        self.assertEqual(value['status'],'decoded')
        self.assertEqual([(r['linkBlock'],r['linkOffset'],r['linkOffsetBytes']) for r in value['references']],[(2,100,1),(3,0x1234,2)])

    def test_global_leading_zeros_and_short_offset(self):
        value=PoiDecoder.reference_extension(bytes.fromhex('0009000102009ca564'),global_references=True)
        self.assertEqual(value['references'],[{'byteOffset':5,'linkBlock':None,'linkPrefix':0x9ca5,'linkPrefixBytes':3,'linkOffset':100,'linkOffsetBytes':1}])

    def test_unknown_layout_is_wholly_opaque(self):
        for raw in ('000800010802203e','000800014402203e','000800020402203e','0005000000'):
            result=PoiDecoder.reference_extension(bytes.fromhex(raw))
            self.assertEqual((result['status'],result['rawHex'],result['references']),('opaque',raw,[]))

    def test_no_partial_references_from_later_unknown_control(self):
        raw='000f0003440200640300c80804012c'
        result=PoiDecoder.reference_extension(bytes.fromhex(raw))
        self.assertEqual(result['status'],'opaque')
        self.assertEqual(result['references'],[])

    def test_outer_size_and_missing_header_rejected(self):
        for raw in ('0003','000900010402203e'):
            with self.assertRaises(InvalidError):PoiDecoder.reference_extension(bytes.fromhex(raw))

    def test_empty_extension_and_ordered_duplicates(self):
        empty=PoiDecoder.reference_extension(bytes.fromhex('00040000'))
        self.assertEqual((empty['status'],empty['referenceCount'],empty['references']),('decoded',0,[]))
        duplicate=PoiDecoder.reference_extension(bytes.fromhex('000b000244020064020064'))
        self.assertEqual(len(duplicate['references']),2)
        self.assertEqual([r['byteOffset'] for r in duplicate['references']],[5,8])

    def test_integrated_record_retains_main_link_and_extension(self):
        raw=bytes.fromhex('0080010203041368000800010402203e');b=fixture(raw)
        h={'record_offset':1160,'record_size':len(raw)+1,'block_count':1,'block_table_offset':1161+len(raw),'count':1}
        value=PoiDecoder._records(b,h)[0]
        self.assertEqual((value['linkBlock'],value['linkOffset'],value['extensionBytes']),(19,104,8))
        self.assertEqual(value['referenceExtension']['references'][0]['linkOffset'],0x203e)


if __name__=='__main__':unittest.main()
