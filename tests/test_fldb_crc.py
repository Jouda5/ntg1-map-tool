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


class CompiledTests(unittest.TestCase):
    def test_the_compiled_checksum_is_the_python_one(self):
        """``update`` uses the library when it is built (``native.checksum``); the value
        is ``update_python``'s for any start value, also word after word."""
        import random
        from ntg1 import native
        if native.checksum() is None:
            self.skipTest("the checksum is not compiled (python3 -m ntg1 build-native)")
        rnd = random.Random(15)
        for size in (1024, 1028, 4096, 65536, 100000):
            data = rnd.randbytes(size)
            for start in (0, 1, 0x7FFFFFFF, 0x80000000, 0xFFFFFFFF, rnd.getrandbits(32)):
                want = fldb_crc.update_python(start, data)
                self.assertEqual(fldb_crc.update(start, data), want)
                self.assertEqual(fldb_crc.update(start, bytearray(data)), want)
                half = (size // 8) * 4
                self.assertEqual(fldb_crc.update(fldb_crc.update(start, data[:half]), data[half:]), want)
        ones = b"\xff" * 8192                           # every step carries
        self.assertEqual(fldb_crc.update(0xFFFFFFFF, ones), fldb_crc.update_python(0xFFFFFFFF, ones))
        with self.assertRaises(ValueError):
            fldb_crc.update(0, bytes(1025))

