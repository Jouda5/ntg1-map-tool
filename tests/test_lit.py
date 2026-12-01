"""LIT destination-entry index container (ntg1/lit.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso, member_range, member

from ntg1.lit import LitFile

LIT = "ED722a.LIT"
DIRECTORY_END = 0x1FF8 + 44401 * 6


class LitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        size = member(LIT).size
        head = member_range(LIT, 0, DIRECTORY_END)

        def read(off: int, n: int) -> bytes:
            if off + n <= len(head):
                return head[off:off + n]
            return member_range(LIT, off, n)
        cls.lit = LitFile(read, size)

    def test_header(self):
        h = self.lit.header
        self.assertEqual((h.format_version, h.header_size, h.year), (12, 320, 2017))
        self.assertEqual(h.sections, [(0x140, 1, 0x20), (0x160, 2, 8), (0x170, 1, 0x10)])
        self.assertEqual((h.block_directory_offset, h.block_count), (0x1FF8, 44401))
        self.assertEqual((h.entry_skip, h.offset_width, h.size_width, h.entry_size), (0, 4, 2, 6))
        self.assertEqual(h.dataset, "Europa NavTeq Q2/2017 NTG1")
        self.assertEqual(self.lit.ttd(), (0x180, 7800))

    def test_blocks_tile_the_file(self):
        self.lit.check_tiling()
        self.assertEqual(self.lit.directory_count, 174)
        self.assertEqual(self.lit.blocks()[0], (DIRECTORY_END, 21486))

    def test_last_block_is_vatican(self):
        data = self.lit.block(44400)
        self.assertEqual(len(data), 406)
        hdr = self.lit.block_header(data)
        self.assertEqual((hdr.word2, hdr.token_count), (0x0518, 11))
        self.assertIn(b"PIAZZA SAN PIETRO", data)
        self.assertIn(b"BASILICA DI SAN PIETRO", data)


if __name__ == "__main__":
    unittest.main()
