"""Reject the layout that made valid IDs disappear in the original mapper."""
from tests import support  # noqa: F401  (puts the repo root on sys.path)
import sys
import unittest
from pathlib import Path

from ntg1.core import InvalidError
from ntg1.xah_layers import XahLayerRow
from ntg1.xah_searchable_layers import encode_searchable_xah_layers


class SearchableLayerTests(unittest.TestCase):
    def test_nonempty_higher_range_requires_l1_anchor(self):
        for higher in range(1,4):
            counts = [0]*4
            counts[higher] = 2
            with self.subTest(selector=higher+1), self.assertRaisesRegex(InvalidError,'nonempty L1'):
                encode_searchable_xah_layers([[XahLayerRow(n) for n in counts]])

    def test_omitted_and_empty_ranges_preserve_counts(self):
        sections = [[XahLayerRow(n) for n in counts] for counts in ((2,0,0,0),(0,0,0,0),(1,0,2,0))]
        frames = encode_searchable_xah_layers(sections,omitted=(2,4))
        self.assertEqual(frames.value_count,5)
        self.assertEqual([frame[:16] for frame in frames.frames],
                         [b'XAC-STRUKTUR L1 ',b'XAC-STRUKTUR L3 '])


if __name__=='__main__':
    unittest.main()
