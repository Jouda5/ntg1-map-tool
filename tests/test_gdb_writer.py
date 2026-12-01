"""GDB tile writer (ntg1/gdb_writer.py)."""
from __future__ import annotations

import struct
import unittest

from tests.support import require_iso, member_range, member

from ntg1 import gdb as G
from ntg1.gdb_writer import BitWriter, encode_point_stream, encode_strings, encode_tile, rename_labels

GDB = "ED722_15_v32a.gdb"
MONACO_CLUSTER = 1715
MONACO_TILE = 0x0BA8120C


def content(data: bytes, bits: int):
    elements = G.parse_tile_elements(data, bits)
    attrs = G._attribute_table(data, struct.unpack_from(">H", data, 2)[0])
    return ([(e.form, e.klass, e.name_ref, e.attribute, e.points, e.side_record, e.point_flags) for e in elements],
            G.parse_tile_strings_raw(data), attrs)


class StreamTests(unittest.TestCase):
    def test_bit_writer(self):
        w = BitWriter()
        w.bits(1, 1)
        w.bits(2, 2)
        w.bits(0x1F, 5)
        w.bits(3, 2)
        self.assertEqual(w.bytes(), bytes([0b11011111, 0b11000000]))

    def test_point_streams_decode_back(self):
        cases = [
            ([(10, 20, 0), (15, 27, 0)], False, None),                   # two points: mode 2
            ([(15, 20, 1), (10, 27, 2)], True, None),
            ([(100, 100, 0), (101, 100, 0), (101, 103, 0), (99, 99, 0)], False, None),
            ([(0, 0, 0), (4000, 30, 0), (10, 4000, 0)], False, None),
            ([(5, 5, 3), (6, 6, 0), (7, 5, 1)], True, 0),
            ([(5, 5, 3), (6, 6, 0), (7, 5, 1)], True, 1),
        ]
        for points, flags, mode in cases:
            data = encode_point_stream(points, 12, flags, mode)
            decoded, end = G.decode_point_stream(data, 0, len(points), 12)
            self.assertEqual(decoded, [(x, y, f if flags else 0) for x, y, f in points])
            self.assertEqual(end, len(data))

    def test_string_skips(self):
        raw = [bytes([65 + i % 26]) * (5 + i % 7) for i in range(300)]
        table = encode_strings(raw)
        data = struct.pack(">HH", 4, 4 + len(table)) + table
        self.assertEqual(G.parse_tile_strings_raw(data), raw)
        # string 0 has a 256-skip (to string 256's) and a 16-skip (to string 16's)
        p = 2
        first, p = (struct.unpack_from(">H", table, p + 1)[0], p + 3) if table[p] == 0xFF else (table[p], p + 1)
        second = table[p]
        # walking 16 strings from after the 16-skip lands on string 16's 16-skip
        q = p + 1
        for i in range(16):
            h = table[q]
            q += 1 + (h & 31)
        self.assertEqual(q, p + 1 + second)
        self.assertGreater(first, second)


class TileRoundTripTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        size = member(GDB).size
        head = member_range(GDB, 0, 0x14000)

        def read(off: int, n: int) -> bytes:
            if off + n <= len(head):
                return head[off:off + n]
            return member_range(GDB, off, n)
        cls.g = G.GdbFile(read, size)

    def tile(self):
        layer = self.g.layer(0)
        entries, _ = self.g.cluster(layer, MONACO_CLUSTER)
        entry = next(e for e in entries if e.key == MONACO_TILE)
        return entry, self.g.read(entry.offset, entry.size)

    def test_monaco_tile_reencodes_byte_identical(self):
        entry, data = self.tile()
        elements = G.parse_tile_elements(data, entry.bits)
        attrs = G._attribute_table(data, struct.unpack_from(">H", data, 2)[0])
        out = encode_tile(elements, G.parse_tile_strings_raw(data), attrs, entry.bits, keep_modes=True)
        self.assertEqual(out, data)

    def test_free_encoding_keeps_content(self):
        entry, data = self.tile()
        elements = G.parse_tile_elements(data, entry.bits)
        attrs = G._attribute_table(data, struct.unpack_from(">H", data, 2)[0])
        out = encode_tile(elements, G.parse_tile_strings_raw(data), attrs, entry.bits)
        self.assertEqual(content(out, entry.bits), content(data, entry.bits))
        self.assertLessEqual(len(out), len(data))

    def test_edit_a_label(self):
        entry, data = self.tile()
        _, dictionary = self.g.cluster(self.g.layer(0), MONACO_CLUSTER)
        elements = G.parse_tile_elements(data, entry.bits)
        raw = G.parse_tile_strings_raw(data)
        attrs = G._attribute_table(data, struct.unpack_from(">H", data, 2)[0])
        i = G.parse_tile_strings(data, dictionary).index("PORT DE MONACO")
        new = b"PORT DE MONACO TEST"
        self.assertFalse(set(new) & set(dictionary))   # all literal in this cluster
        raw[i] = new
        out = encode_tile(elements, raw, attrs, entry.bits)
        self.assertEqual(G.parse_tile_strings(out, dictionary)[i], "PORT DE MONACO TEST")
        self.assertEqual(content(out, entry.bits)[0], content(data, entry.bits)[0])

    def test_rename_labels(self):
        x, y = round(7.4246 * 72000), round(43.7384 / 0.000009)
        replace = rename_labels(self.g, 0, (x - 50, y - 50, x + 50, y + 50), "PORT DE MONACO", "PORT DE MONACO X")
        self.assertIn((0, MONACO_CLUSTER, MONACO_TILE), replace)      # and its neighbour carries it too
        _, dictionary = self.g.cluster(self.g.layer(0), MONACO_CLUSTER)
        strings = G.parse_tile_strings(replace[(0, MONACO_CLUSTER, MONACO_TILE)], dictionary)
        self.assertIn("PORT DE MONACO X", strings)
        self.assertNotIn("PORT DE MONACO", strings)


if __name__ == "__main__":
    unittest.main()
