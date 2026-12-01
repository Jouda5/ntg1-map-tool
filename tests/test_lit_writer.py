"""LIT writer: schema-driven block encoder and container (ntg1/lit_writer.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso, member_range, member

from ntg1.lit import LitError, LitFile, TokenTable
from ntg1.lit_records import decode_block
from ntg1.lit_writer import build_lit, encode_block, encode_ref, encode_text, encode_tokens, rename, set_page_names

LIT = "ED722a.LIT"
DIRECTORY_END = 0x1FF8 + 44401 * 6


class EncodingTests(unittest.TestCase):
    def test_references(self):
        reg = [-1, -1]
        own = 100
        out = [encode_ref(reg, own, *t) for t in
               [(100, 9), (100, 12), (100, 10), (102, 11), (101, 11), (300, 11), (99, 400), (60000, 5), (-1, 0)]]
        self.assertEqual(out, [
            bytes([0xFC, 0x00, 0x09]),          # first reference: own block, absolute entry
            bytes([0x03]),                      # same block, entry + 3
            bytes([0xA0, 0xFE]),                # same block, entry - 2
            bytes([0x82, 0x01]),                # block + 2
            bytes([0xA1, 0x00]),                # block - 1
            bytes([0xC0, 0xC7, 0x00]),          # block + 199 (12 bits)
            bytes([0xDF, 0x37, 0x01, 0x90]),    # block - 201, entry beyond +-126 -> u16
            bytes([0xF0, 0xEA, 0x60, 0x00, 0x05]),   # absolute block
            b"\xff",
        ])
        # after a null reference nothing relative is used
        self.assertEqual(encode_ref(reg, own, 101, 3), bytes([0xFD, 0x01, 0x00, 0x03]))

    def test_tokens(self):
        t = TokenTable({1: b"AN", 2: b"\x01D", 0x5B: b"FRAN", 0x5C: b"X" * 20}, 0)
        data = encode_tokens(t)
        self.assertEqual(data[:1], b"\x04")
        self.assertEqual(TokenTable.parse(bytes(12) + data).codes, t.codes)
        with self.assertRaises(LitError):
            encode_tokens(TokenTable({0x100: b"A"}, 0))


class WriterRoundTripTests(unittest.TestCase):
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

    def test_blocks_reencode_byte_identical(self):
        schema = self.lit.schema()
        for index in (0, 12916, 20265, 44400):     # root, Monaco, Vatican, Vatican POIs
            data = self.lit.block(index)
            self.assertEqual(encode_block(schema, decode_block(schema, data, index)), data, index)

    def test_edit_is_checked(self):
        schema = self.lit.schema()
        block = self.lit.decode_block(44400)
        block.records[1].items[0][0].value += 1     # key of an item without adjusting anything else
        data = encode_block(schema, block)
        self.assertEqual(decode_block(schema, data, 44400).records[1].get(73, item=0), 8)
        block = self.lit.decode_block(44400)
        block.records[0].controls[0] ^= 0x01        # type byte says "count in the flags" -> count 0
        with self.assertRaises(LitError):
            encode_block(schema, block)

    def test_recomputed_name_page_controls(self):
        schema = self.lit.schema()
        data = self.lit.block(12916)
        block = decode_block(schema, data, 12916)
        pages = 0
        for r in block.records:
            if r.type == 48 and not r.controls[0] & 6:
                raws, prev = [], b""
                for i in range(len(r.items)):
                    raw = prev[:r.get(53, item=i)] + bytes(r.get(59, item=i))
                    raws.append(raw)
                    prev = raw
                set_page_names(r, raws)
                pages += 1
        self.assertGreater(pages, 30)
        self.assertEqual(encode_block(schema, block), data)

    def test_rename_vatican_street(self):
        schema = self.lit.schema()
        block = self.lit.decode_block(20265)
        self.assertEqual(rename(block, "CENTRO DEL BOSCO, VIALE", "CENTRO DEL BOSCO, VIALE EXTENSION"), 2)
        data = encode_block(schema, block)
        self.assertEqual(len(data), len(self.lit.block(20265)) + 20)
        again = decode_block(schema, data, 20265)
        names = [n for r in again.records if r.type == 48 for n in again.names(r)]
        self.assertEqual(names.count("CENTRO DEL BOSCO, VIALE EXTENSION"), 2)
        self.assertNotIn("CENTRO DEL BOSCO, VIALE", names)
        self.assertEqual(again.entry_count, block.entry_count)
        with self.assertRaises(LitError):          # would break the alphabetical order
            rename(again, "CENTRO DEL BOSCO, VIALE EXTENSION", "ZZZ")

    def test_text_uses_tokens(self):
        tokens = self.lit.decode_block(20265).tokens
        longest = max(tokens.strings().values(), key=len)
        raw = encode_text(tokens, "Q" + longest)
        self.assertEqual(len(raw), 2)
        self.assertEqual(tokens.expand(raw).decode("latin-1"), "Q" + longest)

    def test_container(self):
        blocks = [self.lit.block(i) for i in (0, 44400)]
        data = b"".join(build_lit(self.lit, blocks))
        h = self.lit.header
        self.assertEqual(int.from_bytes(data[0x48:0x4C], "big"), 2)
        first = h.block_directory_offset + 2 * 6
        self.assertEqual(data[h.block_directory_offset:first],
                         first.to_bytes(4, "big") + len(blocks[0]).to_bytes(2, "big")
                         + (first + len(blocks[0])).to_bytes(4, "big") + len(blocks[1]).to_bytes(2, "big"))
        rebuilt = LitFile(lambda off, n: data[off:off + n], len(data))
        rebuilt.check_tiling()
        self.assertEqual(rebuilt.block(1), blocks[1])


if __name__ == "__main__":
    unittest.main()
