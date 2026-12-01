"""Member CRC (firmware memblk_calc_crc) against the stored FLDB directory words."""
import unittest

from ntg1 import fldb_crc
from tests import support

MEMBERS = ["ED722_VA01_1.xac", "ED722_VA01_2.xac", "ED722_MO00_1.xac", "ED722_MO00_2.xac", "ED722.xah"]


class MemberCrc(unittest.TestCase):
    def test_stored_words_match(self):
        for name in MEMBERS:
            with self.subTest(name):
                info = support.member_info(name)
                data = support.member_bytes(name)
                padding = bytes.fromhex(info["padding"])
                self.assertEqual(fldb_crc.calculate(data, padding=padding), info["stored_crc"])
                self.assertTrue(fldb_crc.verify(data, info["stored_crc"].to_bytes(4, "little"), padding=padding))

    def test_one_byte_change_is_detected(self):
        info = support.member_info("ED722_VA01_1.xac")
        data = bytearray(support.member_bytes("ED722_VA01_1.xac"))
        data[100] ^= 1
        self.assertNotEqual(fldb_crc.calculate(bytes(data), padding=bytes.fromhex(info["padding"])),
                            info["stored_crc"])

    def test_padding_must_be_explicit(self):
        with self.assertRaises(ValueError):
            fldb_crc.calculate(b"abc")
        self.assertEqual(fldb_crc.calculate(b""), 0)


if __name__ == "__main__":
    unittest.main()
