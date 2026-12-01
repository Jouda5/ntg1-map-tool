"""LIT destination-entry index container (ntg1/lit.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso, member_range, member

from ntg1.lit import LitFile, TokenTable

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

    def test_vatican_tokens(self):
        tokens = self.lit.block_tokens(44400)
        self.assertEqual(tokens.end, 135)
        strings = tokens.strings()
        self.assertEqual(sorted(strings), list(range(1, 11)) + [12])   # head 0x20: step 2
        self.assertEqual(strings[4], "SERRE GIARDINI VATICANI")
        self.assertEqual(strings[10], "CORTILE DEL BELVEDERE")
        self.assertEqual(strings[12], "BASILICA DI SAN PIETRO")
        # a record string: length 14, then tokens and characters
        self.assertEqual(tokens.expand(bytes.fromhex("43415050024c412053495301 4e41".replace(" ", ""))),
                         b"CAPPELLA SISTINA")

    def test_country_tokens(self):
        # block 0: country names; step-0 entries give absolute codes (0x5b)
        strings = self.lit.block_tokens(0).strings()
        self.assertEqual(strings[0x5b], "FRAN")
        self.assertEqual(strings[0x88], "LIECHTENSTEIN")
        self.assertEqual(strings[0xb6], "BOSNIA AND HERZEGOVINA")
        self.assertEqual(strings[0xe1], "HUNGARY")

    def test_token_table_synthetic(self):
        block = bytes(12) + bytes([3, 0x12, 0x41, 0x4E, 0x02, 0x7A, 0x01, 0x42, 0x10, 0x11]) + b"X" * 17
        t = TokenTable.parse(block)
        self.assertEqual(sorted(t.codes), [1, 0x7A, 0x7B])
        self.assertEqual(t.expand(b"\x7a\x01"), b"ANBAN")


if __name__ == "__main__":
    unittest.main()
