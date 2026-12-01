"""Service integration with real retained members and a bounded fake ISO reader."""
from tests import support  # noqa: F401  (puts the repo root on sys.path)
import unittest
try:
    import flask  # noqa: F401
except ImportError:
    raise unittest.SkipTest('flask not installed')
import json
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import viewer.address_numeric_app as address_app
from ntg1.address_service_numeric import DiscAddressReader
from ntg1.core import InvalidError, Section


def sections(raw):
    result, at = [], 0
    while at < len(raw):
        size = int.from_bytes(raw[at+16:at+20], 'big') + 20
        result.append(Section(raw[at:at+16].rstrip(b' \0').decode(), at, size, 0, 0))
        at += size
    return result


class FixtureDisc:
    content_is_verified = True
    path = '/test.iso'

    def __init__(self, member=None):
        self.member = support.member_bytes('ED722_VA01_1.xac') if member is None else Path(member).read_bytes()
        self.table = support.section_bytes('ED722.xah', 'XAC-STRUKTUR L1')
        self.item = SimpleNamespace(id='member', name='ED722_VA01_1.xac', kind='xac', offset=0, size=len(self.member))
        self.global_item = SimpleNamespace(id='global', name='ED722.xah', kind='xah', offset=1000000, size=len(self.table))
        self.members = [self.item, self.global_item]

    def read(self, at, size):
        raw, offset = (self.table, at - 1000000) if at >= 1000000 else (self.member, at)
        if offset < 0 or offset + size > len(raw):
            raise InvalidError('Fixture read extent')
        return raw[offset:offset + size]

    def missing(self, at, size):
        return 0

    def inspect(self, item):
        return SimpleNamespace(sections=sections(self.table if item is self.global_item else self.member))


class AddressServiceTests(unittest.TestCase):
    def test_wider_source_profiles_through_http(self):
        root=Path(support.research_output('outputs/house-position-numeric-2026-11-04/v3'))
        cases=json.loads((root/'declaration.json').read_text())['cases']
        for case in (c for c in cases if c['name'].startswith('source-class-')):
            self.disc=FixtureDisc(case['member_path']);self.disc.item.name=Path(case['member_path']).name
            address_app.viewer.STATE.update(disc=self.disc,items_by_id={'member':self.disc.item})
            address_app.viewer.STATE.pop('address_reader',None)
            reply=self.post(streetIDs=[s&65535 for s in case['streets']],number=case['query'])
            native=json.loads((root/'original'/(case['name']+'-0.json')).read_text())
            with self.subTest(case=case['name']):
                self.assertEqual(reply.status_code,200)
                data=reply.get_json()
                self.assertEqual(data['pointHex'],native['after']['result'][16:40])
                self.assertEqual(data['reference'],int(native['after']['property'][16:24],16))
                self.assertEqual(data['provenance']['runtimeVectorBase'],40457)

    def setUp(self):
        self.saved = dict(address_app.viewer.STATE)
        self.disc = FixtureDisc()
        address_app.viewer.STATE.update(disc=self.disc, busy=False, items_by_id={'member':self.disc.item})
        address_app.viewer.STATE.pop('address_reader', None)
        address_app.install()
        self.client = address_app.app.test_client()

    def tearDown(self):
        address_app.viewer.STATE.clear()
        address_app.viewer.STATE.update(self.saved)

    def post(self, **changes):
        data = dict(streetIDs=[18], number=1, discPath='/test.iso')
        data.update(changes)
        return self.client.post('/api/item/member/address-position', json=data)

    def test_original_table_base_and_physical_descriptor(self):
        result = self.post()
        self.assertEqual(result.status_code, 200)
        data = result.get_json()
        self.assertEqual(data['reference'], 0xfcd503f0)
        self.assertEqual(data['roadRecordOffset'], 1388)
        self.assertEqual(data['mapPoint'], {'x':896904,'y':4656054})
        self.assertEqual(data['provenance']['runtimeVectorBase'], 64725)
        self.assertEqual(data['provenance']['tablePairISOOffset'], 1000000+24+44*2904+16)

    def test_zero_number_fallback_and_miss(self):
        self.assertEqual(self.post(number=0).get_json()['reference'], 0xfcd503f0)
        miss = self.post(number=3).get_json()
        self.assertEqual(miss['status'], -1)
        self.assertNotIn('mapPoint', miss)

    def test_invalid_json_and_query_domains(self):
        for data in ([], None, 'text'):
            self.assertEqual(self.client.post('/api/item/member/address-position', json=data).status_code, 400)
        for changes in ({'streetIDs':[True]}, {'streetIDs':[65536]}, {'streetIDs':[18]*257},
                        {'streetIDs':'18'}, {'number':True}, {'number':0xffffffff}):
            self.assertEqual(self.post(**changes).status_code, 400)

    def test_busy_and_wrong_image(self):
        self.assertEqual(self.post(discPath='/old.iso').status_code, 409)
        address_app.viewer.STATE['busy'] = True
        self.assertEqual(self.post().status_code, 409)

    def test_unverified_and_sparse_refuse(self):
        self.disc.content_is_verified = False
        self.assertEqual(self.post().status_code, 422)
        self.disc.content_is_verified = True
        self.disc.item.name = 'ED722_VA01_2.xac'
        self.assertEqual(self.post().status_code, 422)

    def test_missing_member(self):
        address_app.viewer.STATE['items_by_id'] = {}
        self.assertEqual(self.post().status_code, 404)

    def test_table_count_and_base_mismatch(self):
        at = 24 + 44*2904 + 16
        for offset in (at, at+2):
            other = FixtureDisc()
            raw = bytearray(other.table)
            raw[offset:offset+2] = b'\0\0'
            other.table = bytes(raw)
            with self.assertRaises(InvalidError):
                DiscAddressReader(other, other.item)

    def test_missing_table(self):
        self.disc.members = [self.disc.item]
        self.assertEqual(self.post().status_code, 422)

    def test_same_path_new_disc_does_not_reuse_reader(self):
        self.assertEqual(self.post(number=0).get_json()['reference'], 0xfcd503f0)
        changed = FixtureDisc(support.research_output('outputs/rea-house-fallback-2026-10-29/vatican-first-two-street18-associations-swapped.xac'))
        address_app.viewer.STATE.update(disc=changed, items_by_id={'member':changed.item})
        self.assertEqual(self.post(number=0).get_json()['reference'], 0xfcd50424)

    def test_late_completion_after_image_switch_refuses(self):
        original = DiscAddressReader.lookup
        def lookup(reader, streets, number):
            result = original(reader, streets, number)
            address_app.viewer.STATE['disc'] = FixtureDisc()
            return result
        with patch.object(DiscAddressReader, 'lookup', lookup):
            self.assertEqual(self.post().status_code, 409)
        self.assertNotIn('address_reader', address_app.viewer.STATE)

    def test_extension_loaded_after_base_viewer(self):
        html = self.client.get('/').get_data(as_text=True)
        self.assertLess(html.index('/static/app.js'), html.index('/static/address-query.js'))


if __name__ == '__main__':
    unittest.main()
