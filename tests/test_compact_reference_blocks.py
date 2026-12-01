"""Escape boundaries of the versioned compact hierarchy list serializer."""
from tests import support  # noqa: F401  (puts the repo root on sys.path)
import sys
from pathlib import Path
import unittest

from ntg1.compact_reference_blocks import encode_compact_blocks
from ntg1.core import InvalidError


class CompactBlocks(unittest.TestCase):
    def test_delta_62_then_absolute_63(self):
        self.assertEqual(encode_compact_blocks([0,62,125,126],1),bytes.fromhex('407e7f007d41'))
        self.assertEqual(encode_compact_blocks([1,63,126],2),bytes.fromhex('81bebf007e'))

    def test_large_first_and_later_absolute_ordinals(self):
        self.assertEqual(encode_compact_blocks([63,65535],1),bytes.fromhex('7f003f7fffff'))
        self.assertEqual(encode_compact_blocks([65535],3),bytes.fromhex('ffffff'))

    def test_each_call_starts_at_zero(self):
        self.assertEqual(encode_compact_blocks([5,67],1),bytes.fromhex('457e'))
        self.assertEqual(encode_compact_blocks([6,68],2),bytes.fromhex('86be'))
        self.assertEqual(encode_compact_blocks([],1),b'')

    def test_reject_invalid_classes_and_lists(self):
        for command_class in (0,4,-1,True):
            with self.subTest(command_class=command_class),self.assertRaises(InvalidError):
                encode_compact_blocks([0],command_class)
        for values in ([-1],[65536],[True],[1,1],[2,1],[0,0]):
            with self.subTest(values=values),self.assertRaises(InvalidError):
                encode_compact_blocks(values,1)


if __name__ == '__main__':
    unittest.main()
