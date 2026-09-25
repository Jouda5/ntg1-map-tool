import unittest

from poi_extension_probe import parse, rebuild


class POIExtensionTests(unittest.TestCase):
    def test_count_is_references_not_control_items(self):
        raw=bytes.fromhex('000b0002440f214c0f216a')
        p=parse(raw)
        self.assertEqual((p['count'],len(p['controls']),len(p['references'])),(2,1,2))
        self.assertEqual(rebuild(p),raw)

    def test_mixed_nibbles_low_first(self):
        p=parse(bytes.fromhex('000a0002400264031234'))
        self.assertEqual([(r['prefix'],r['offset'],r['offset_width']) for r in p['references']],[(2,100,1),(3,0x1234,2)])

    def test_odd_count_has_one_final_reference(self):
        raw=bytes.fromhex('000f0003440200640300c80404012c')
        p=parse(raw)
        self.assertEqual([r['offset'] for r in p['references']],[100,200,300])
        self.assertEqual(rebuild(p),raw)

    def test_leading_zero_global_ids_retained(self):
        raw=bytes.fromhex('000f000266009ca55262009ca55300')
        p=parse(raw)
        self.assertEqual([r['prefix_width'] for r in p['references']],[3,3])
        self.assertEqual([r['prefix'] for r in p['references']],[0x9ca5,0x9ca5])
        self.assertEqual(rebuild(p),raw)

    def test_order_and_duplicates_preserved(self):
        raw=bytes.fromhex('000b000244020064020064')
        p=parse(raw)
        self.assertEqual(len(p['references']),2)
        self.assertEqual(rebuild(p),raw)

    def test_empty_count_and_changed_value_inverse(self):
        self.assertEqual(rebuild(parse(bytes.fromhex('00040000'))),bytes.fromhex('00040000'))
        p=parse(bytes.fromhex('000800010402203e'))
        p['references'][0]['offset']=0x2040
        self.assertEqual(rebuild(p),bytes.fromhex('0008000104022040'))

    def test_unknown_controls_and_unused_nibble_rejected(self):
        for raw in ('000800010802203e','000800014402203e'):
            with self.assertRaisesRegex(ValueError,'Unsupported'):parse(bytes.fromhex(raw))

    def test_truncation_size_count_and_remainder(self):
        for raw in ('0003','000900010402203e','000800020402203e','0005000000'):
            with self.assertRaises(ValueError):parse(bytes.fromhex(raw))


if __name__=='__main__':unittest.main()
