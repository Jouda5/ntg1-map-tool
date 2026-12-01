"""Software package splitting and decompression (raw SuperH images)."""
import hashlib
import unittest

from ntg1 import firmware
from tests import support

# SHA-256 of the decoded images (identical on V16 and V19)
DECODED = {
    "B00306790.XB1D": (962492, "d5b2746c8b6cc1bb39641328eacb3f53bd2c7e92e9bbdc192f9334e2d84b98e6"),
    "B00306790.XBD": (962492, "be050e20b1c747a69df12172866716b9554fb75938daffaf7e646e2aa2aeefc2"),
}


class Packages(unittest.TestCase):
    def test_decode_small_packages(self):
        for name, (size, digest) in DECODED.items():
            with self.subTest(name):
                image, package = firmware.decode_package(support.member_bytes(name))
                self.assertEqual(package.load_address, 0x0C002000)
                self.assertEqual(package.entry_address, 0x0C002010)
                self.assertEqual(len(image), size)
                self.assertEqual(hashlib.sha256(image).hexdigest(), digest)

    def test_bad_wrapper_refused(self):
        raw = bytearray(support.member_bytes("B00306790.XB1D"))
        raw[firmware.LOADER_END] ^= 0xFF
        with self.assertRaises(firmware.DecodeError):
            firmware.split_package(bytes(raw))


class Codec(unittest.TestCase):
    def test_truncated_body_refused(self):
        package = firmware.split_package(support.member_bytes("B00306790.XB1D"))
        with self.assertRaises(firmware.DecodeError):
            firmware.unpack(package.body[:1000])


if __name__ == "__main__":
    unittest.main()
