import hashlib
import unittest
from byte_patch import Patch, overlay, validate


class BytePatchTests(unittest.TestCase):
    def test_chunk_boundaries_match_independent_whole_buffer_edit(self):
        source = bytes(range(256))*32
        patches = validate([Patch(3, source[3:17], b'A'*14),
                            Patch(2046, source[2046:2053], b'B'*7),
                            Patch(8188, source[8188:], b'C'*4)], len(source))
        expected = bytearray(source)
        expected[3:17] = b'A'*14
        expected[2046:2053] = b'B'*7
        expected[8188:] = b'C'*4
        for step in (1, 7, 2048, 3001, len(source)):
            with self.subTest(step=step):
                actual = b''.join(overlay(source[at:at+step], at, patches) for at in range(0, len(source), step))
                self.assertEqual(actual, bytes(expected))
                self.assertEqual(hashlib.md5(actual).digest(), hashlib.md5(expected).digest())

    def test_before_bytes_must_match_even_in_partial_chunk(self):
        patch = Patch(4, b'abcd', b'ABCD')
        self.assertEqual(overlay(b'cdxx', 6, (patch,)), b'CDxx')
        with self.assertRaisesRegex(ValueError, 'precondition'):
            overlay(b'xdxx', 6, (patch,))

    def test_overlap_refuses(self):
        with self.assertRaisesRegex(ValueError, 'overlaps'):
            validate([Patch(4, b'abc', b'ABC'), Patch(6, b'cd', b'CD')], 20)

    def test_extent_end_refuses(self):
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            validate([Patch(9, b'ab', b'AB')], 10)

    def test_resize_and_missing_preimage_refuse(self):
        for before, after in ((b'a', b'ab'), (b'', b''), (bytearray(b'a'), b'A')):
            with self.subTest(before=before), self.assertRaises(ValueError):
                Patch(0, before, after)

    def test_adjacent_patch_extents_are_valid(self):
        patches = validate([Patch(1, b'b', b'B'), Patch(2, b'cd', b'CD')], 4)
        self.assertEqual(overlay(b'abcd', 0, patches), b'aBCD')


if __name__ == '__main__':
    unittest.main()
