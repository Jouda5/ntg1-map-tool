import unittest

from global_poi_probe import records
from poi_city_probe import city_fields, name_bound
from test_poi_road_probe import fixture


class POICityTests(unittest.TestCase):
    def parse(self,flags,city):
        b=fixture(bytes([0,flags,1,2,3])+city+bytes([19,104]))
        return city_fields(b,records(b)[0])

    def test_observed_bytes_preserved_without_sentinel_conversion(self):
        f=self.parse(2,bytes.fromhex('03ffff'))
        self.assertEqual((f['first'],f['following_u16'],f['combined_value']),(3,65535,262143))
        self.assertTrue(f['matches_03ffff'])

    def test_wide_first_field_preserves_leading_zero(self):
        f=self.parse(3,bytes.fromhex('0003ffff'))
        self.assertEqual((f['first_width'],f['raw_hex']),(2,'0003ffff'))
        self.assertFalse(f['matches_03ffff'])

    def test_absent_and_stored_zero_following_field_differ(self):
        self.assertIsNone(self.parse(0,b'\x03')['following_u16'])
        self.assertEqual(self.parse(2,b'\x03\0\0')['following_u16'],0)

    def test_counterexample_is_retained(self):
        f=self.parse(2,bytes.fromhex('041234'))
        self.assertEqual((f['first'],f['following_u16']),(4,0x1234))
        self.assertFalse(f['matches_03ffff'])

    def test_name_bounds_do_not_invent_a_table_or_id(self):
        m={'name_tables':[{'declared_names':126}]}
        self.assertEqual(name_bound(m,125),'in_range')
        self.assertEqual(name_bound(m,126),'out_of_range')
        self.assertEqual(name_bound(m,65535),'out_of_range')
        self.assertEqual(name_bound(m,None),'no_value')
        self.assertEqual(name_bound({'name_tables':[]},3),'no_name_table')

    def test_city_span_must_end_at_reference(self):
        b=fixture(bytes.fromhex('000201020303ffff1368'));r=records(b)[0];r['link_start']+=1
        with self.assertRaises(ValueError):city_fields(b,r)


if __name__=='__main__':unittest.main()
