"""Integration guard for section-wide house-number link reference state."""
from tests import support  # noqa: F401  (puts the repo root on sys.path)
import struct
import unittest

from ntg1.core import Section
from ntg1.housenumbers import HouseNumberDecoder


def section_with_records(records):
    table_size = 3 * (len(records) + 1)
    payload_start = 48 + table_size
    raw = bytearray(payload_start + sum(map(len, records)))
    raw[:16] = b'HAUSNUMMERN'.ljust(16, b' ')
    struct.pack_into('>I', raw, 16, len(raw) - 20)
    struct.pack_into('>H', raw, 20, 5)
    for at, value in [(24, len(records) + 1), (28, 48), (32, table_size),
                      (36, len(records)), (40, payload_start), (44, len(raw) - payload_start)]:
        struct.pack_into('>I', raw, at, value)
    cursor = 0
    for i, record in enumerate(records):
        raw[48 + 3 * i:51 + 3 * i] = cursor.to_bytes(3, 'big')
        raw[payload_start + cursor:payload_start + cursor + len(record)] = record
        cursor += len(record)
    raw[48 + 3 * len(records):51 + 3 * len(records)] = cursor.to_bytes(3, 'big')
    return bytes(raw)


class HouseNumberMergeTests(unittest.TestCase):
    def test_rejected_record_invalidates_relative_reference_until_absolute_reset(self):
        records = [
            bytes.fromhex('01 01 40 10 00'),     # absolute block 0, word 16
            bytes.fromhex('01 02 40 20 00 01'),  # valid absolute 32, malformed suffix
            bytes.fromhex('01 03 10'),           # relative delta zero: now unsafe
            bytes.fromhex('01 04 40 30 00'),     # absolute reset to word 48
            bytes.fromhex('01 05 10'),           # safe relative delta zero
        ]
        raw = section_with_records(records)
        decoded = HouseNumberDecoder.decode(raw, Section('HAUSNUMMERN', 0, len(raw), 5, 0))
        self.assertEqual(decoded['unparsed'], [1])
        self.assertEqual(decoded['streets'][0][0].chain, [(0, 16)])
        self.assertEqual(decoded['streets'][2][0].chain, [])
        self.assertEqual(decoded['streets'][3][0].chain, [(0, 48)])
        self.assertEqual(decoded['streets'][4][0].chain, [(0, 48)])


if __name__ == '__main__':
    unittest.main()
