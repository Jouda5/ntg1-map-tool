import copy
import json
import unittest
from pathlib import Path

from name_stream_probe import Unsupported, field, layout, probe, sha


class FieldTests(unittest.TestCase):
    def setUp(self):
        self.tokens = [b'X']*250
        self.tokens[0] = b'ABC'
        self.tokens[1] = b'D\x02'

    def test_token_and_literal_terminators(self):
        self.assertEqual(field(b'\x06\x07', self.tokens, 0)[:2], ('ABCD', 2))
        self.assertEqual(field(b'\x06\x02', self.tokens, 0)[:2], ('ABC', 2))

    def test_literal_codes_are_not_token_expanded(self):
        self.assertEqual(field(b'\x01B\x03\x03ERE\x02', self.tokens, 0)[:2], ('BERE', 8))

    def test_empty_field(self):
        self.assertEqual(field(b'\x02', self.tokens, 0)[:2], ('', 1))

    def test_malformed_and_unknown_controls(self):
        for data in [b'', b'\x06', b'\x01', b'\x03', b'\x03\0', b'\x03\x04A', b'\0', b'\x04', b'\x05', b'\x01\xff\x02']:
            with self.subTest(data=data), self.assertRaises(Unsupported):
                field(data, self.tokens, 0)

    def test_interior_field_end_rejected(self):
        self.tokens[0] = b'A\x02B'
        with self.assertRaises(Unsupported):
            field(b'\x06', self.tokens, 0)


class SourceRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1]/'outputs/name-fixtures-v29/ED722_VA01_1.xac.pois.json'
        if not path.exists():
            raise unittest.SkipTest('Source regressions require the v29 fixture export; synthetic field tests still run')
        cls.fixture = json.loads(path.read_text())

    def changed(self, start, data):
        fixture = copy.deepcopy(self.fixture)
        b = bytearray.fromhex(fixture['section_hex'])
        b[start:start+len(data)] = data
        fixture['section_hex'], fixture['section_sha256'] = b.hex(), sha(b)
        return fixture

    def test_exact_discovery(self):
        report = probe(self.fixture)
        self.assertEqual(report['status'], 'candidate_exact')
        self.assertEqual(report['consumed_bytes'], 74)
        self.assertEqual(len(report['records']), 7)
        self.assertEqual(report['records'][-1]['fields'][0]['text'], 'CORTILE DEL BELVEDERE')

    def test_unknown_bitmap_does_not_guess(self):
        l = layout(self.fixture)
        report = probe(self.changed(l['metadata_offset'], b'\x5f'))
        self.assertEqual(report['status'], 'unsupported')
        self.assertEqual(report['consumed_bytes'], 0)
        self.assertEqual(report['unresolved_range']['stream_end'], 74)

    def test_wrong_field_count_fails(self):
        l = layout(self.fixture)
        report = probe(self.changed(l['metadata_offset'], b'\x17'))
        self.assertEqual(report['status'], 'unsupported')

    def test_anchor_must_hit_record_boundary(self):
        l = layout(self.fixture)
        report = probe(self.changed(l['anchors'][0]['source_offset']+8, (1).to_bytes(4, 'big')))
        self.assertEqual(report['failure']['message'], 'Anchor misses record start')

    def test_anchor_text_must_match(self):
        l = layout(self.fixture)
        report = probe(self.changed(l['anchors'][0]['source_offset'], b'BAD'))
        self.assertEqual(report['failure']['message'], 'Anchor text mismatch')

    def test_bad_source_hash(self):
        fixture = copy.deepcopy(self.fixture)
        fixture['section_sha256'] = '0'*64
        with self.assertRaises(Unsupported):
            layout(fixture)

    def test_region_bounds(self):
        with self.assertRaises(Unsupported):
            layout(self.changed(28, (2**32-1).to_bytes(4, 'big')))


if __name__ == '__main__':
    unittest.main()
