import unittest

from poi_zero_probe import annotate, statistics
from poi_road_probe import records
from test_poi_road_probe import fixture


def row(extra=6, block=0, offset=0, flags=128):
    raw=bytes([flags,0,1,2,3])+(bytes([extra]) if flags&128 else b'')+bytes([4,block,offset])
    result=records(fixture(raw))[0]
    result['name']='TEST'
    return result


class POIZeroTests(unittest.TestCase):
    def test_extra_offset_and_absence_are_distinct(self):
        for extra,flags,expected in [(6,128,1166),(0,128,1166),(None,0,None)]:
            r=annotate([row(extra,flags=flags)])[0]
            self.assertEqual(r['extra_offset'],expected)
            self.assertEqual(r['extra'],extra)

    def test_marker_is_a_tested_hypothesis_not_a_parse_requirement(self):
        rows=annotate([row(6,1,104),row(4)])
        self.assertEqual(len(statistics(rows)['marker_mismatches']),2)
        self.assertEqual(rows[0]['offset'],104)

    def test_unknown_extra_remains_raw(self):
        r=annotate([row(173)])[0]
        self.assertEqual(r['extra'],173)
        self.assertEqual(statistics([r])['marker_mismatches'],[0])

    def test_same_entity_does_not_supply_zero_reference(self):
        zero,linked=row(),row(4,19,104)
        linked['ordinal']=1
        rows=annotate([zero,linked])
        self.assertEqual(rows[0]['same_position_nonzero'][0]['ordinal'],1)
        self.assertEqual((rows[0]['block'],rows[0]['offset']),(0,0))
        self.assertEqual(statistics(rows)['zero_same_entity_city_nonzero'],1)

    def test_different_city_retained_in_entity_control(self):
        zero,linked=row(),row(4,19,104)
        linked['ordinal']=1;linked['city']=5
        summary=statistics(annotate([zero,linked]))
        self.assertEqual(summary['zero_same_entity_nonzero'],1)
        self.assertEqual(summary['zero_same_entity_city_nonzero'],0)

    def test_extra_position_with_wider_signed_coordinates_and_z(self):
        r=records(fixture(bytes.fromhex('9501ffff000200030600040000')))[0]
        r['name']='WIDE'
        annotate([r])
        self.assertEqual(r['extra_offset'],1169)
        self.assertEqual(r['extra'],6)


if __name__=='__main__':unittest.main()
