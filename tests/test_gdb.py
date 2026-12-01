"""GDB map-display database reader (ntg1/gdb.py)."""
from __future__ import annotations

import struct
import unittest

from tests.support import require_iso, member_range, member

from ntg1 import gdb as G


class BitWriter:
    def __init__(self):
        self.bits: list[int] = []

    def put(self, value: int, n: int) -> "BitWriter":
        self.bits += [(value >> (n - 1 - i)) & 1 for i in range(n)]
        return self

    def bytes(self) -> bytes:
        b = self.bits + [0] * (-len(self.bits) % 8)
        return bytes(int("".join(map(str, b[i:i + 8])), 2) for i in range(0, len(b), 8))


class SyntheticTests(unittest.TestCase):
    def test_split_key(self):
        self.assertEqual(G.split_key(0x0BA8120C), (0, 0x120C, 0x0BA8))
        self.assertEqual(G.split_key(0x80006008), (6, 8, 0))
        self.assertEqual(G.split_key(0x00058123), (1, 0x0123, 5))
        self.assertEqual(G.split_key(0xC0000305 | (7 << 16)), (3, 5, 7))

    def test_point_stream_mode0_with_flags(self):
        w = BitWriter().put(1, 1).put(0, 2).put(4, 5).put(100, 12).put(200, 12)
        for dx, dy, f in [(1, 2, 3), (15, 0, 1)]:
            w.put(dx, 4).put(dy, 4).put(f, 2)
        pts, end = G.decode_point_stream(w.bytes(), 0, 2, 12)
        self.assertEqual(pts, [(101, 202, 3), (115, 200, 1)])
        self.assertEqual(end, len(w.bytes()))

    def test_point_stream_mode1_deltas(self):
        w = BitWriter().put(0, 1).put(1, 2).put(3, 5).put(1000, 16).put(2000, 16)
        w.put(4, 5).put(2, 5).put(5, 3).put(6, 3)       # widths A=4, C=2; first offset (5, 6)
        w.put(1, 1).put(9, 4).put(0, 1).put(3, 2)       # (-9, +3)
        pts, _ = G.decode_point_stream(w.bytes(), 0, 2, 16)
        self.assertEqual(pts, [(1005, 2006, 0), (996, 2009, 0)])

    def test_point_stream_mode2_segment(self):
        w = BitWriter().put(0, 1).put(2, 2).put(6, 5).put(10, 8).put(20, 8).put(5, 6).put(7, 6)
        w.put(0, 1).put(1, 1)                             # x reversed, y forward
        pts, _ = G.decode_point_stream(w.bytes(), 0, 2, 8)
        self.assertEqual(pts, [(15, 20, 0), (10, 27, 0)])

    def test_fixed_points_12bit(self):
        pts, end = G.decode_fixed_points(bytes([0x34, 0x12, 0xAB]), 0, 1, 12)
        self.assertEqual(pts, [(0x34 + 0xB00, 0x12 + 0xA00, 0)])
        self.assertEqual(end, 3)

    def test_dictionary_tokens_expand_recursively(self):
        text = b"XY" + b"\x01Z"
        ends = [0] * 255
        ends[0] = 2                               # code 1 -> "XY"
        for c in range(2, 256):
            ends[c - 1] = 2
        ends[4] = 4                               # code 5 -> "\x01Z"
        for c in range(6, 256):
            ends[c - 1] = 4
        tokens = G.parse_dictionary(struct.pack(">255H", *ends) + text)
        self.assertEqual(tokens, {1: b"XY", 5: b"\x01Z"})
        self.assertEqual(G.expand_tokens(b"A\x05B", tokens), b"AXYZB")


GDB = "ED722_15_v32a.gdb"
MONACO_CLUSTER = 1715            # layer 0
MONACO_TILE = 0x0BA8120C


class RealDataTests(unittest.TestCase):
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

    def test_header_and_layers(self):
        h = self.g.header
        self.assertEqual((h.format, h.layer_count), (0x66, 7))
        self.assertEqual((h.min_x, h.min_y, h.max_x, h.max_y), (-2424832, 2949120, 3500000, 8000000))
        grids = [(L.clusters_x, L.clusters_y, L.shift) for L in self.g.layers()]
        self.assertEqual(grids, [(73, 62, 0), (47, 40, 3), (24, 20, 5), (12, 10, 7),
                                 (12, 10, 8), (12, 10, 10), (3, 3, 12)])

    def test_monaco_cluster_and_tile(self):
        layer = self.g.layer(0)
        x, y = round(7.4246 * 72000), round(43.7384 / 0.000009)
        self.assertEqual(self.g.cluster_index_at(layer, x, y), MONACO_CLUSTER)
        entries, dictionary = self.g.cluster(layer, MONACO_CLUSTER)
        self.assertEqual(len(entries), 124)
        entry = next(e for e in entries if e.key == MONACO_TILE)
        self.assertEqual((entry.pot_x, entry.pot_y, entry.bits), (2, 1, 12))
        tile = self.g.tile(layer, entry, dictionary)
        forms = [e.form for e in tile.elements]
        self.assertEqual((len(forms), forms.count(0), forms.count(1), forms.count(2)), (807, 25, 509, 273))
        self.assertIn("PORT DE MONACO", tile.strings)
        self.assertIn("BOULEVARD RAINIER III", tile.strings)
        # every vertex lies inside the tile (2^2 x 2^1 cells of 640 units)
        self.assertTrue(all(0 <= px <= 2560 and 0 <= py <= 1280 for e in tile.elements for px, py, _ in e.points))

    def test_capital_labels_in_layer6(self):
        layer = self.g.layer(6)
        entries, dictionary = self.g.cluster(layer, 1)
        tile = self.g.tile(layer, entries[0], dictionary)
        found = {}
        for e in tile.elements:
            name = tile.name(e)
            if e.form == G.FORM_POINT and name in ("MADRID", "ROMA"):
                x, y = tile.native(*e.points[0][:2])
                found[name] = (x / 72000, y * 0.000009)
        self.assertAlmostEqual(found["MADRID"][0], -3.70, delta=0.1)
        self.assertAlmostEqual(found["MADRID"][1], 40.42, delta=0.1)
        self.assertAlmostEqual(found["ROMA"][0], 12.48, delta=0.1)
        self.assertAlmostEqual(found["ROMA"][1], 41.89, delta=0.1)

    MIN_ROAD_MATCH = 0.65  # measured 0.73 (GDB also carries shape points XAC lacks)

    def test_polylines_follow_xac_roads(self):
        from tests.support import disc
        from ntg1.geometry import GeometryDecoder
        xac = GeometryDecoder.decode(disc(), member("ED722_MO00_1.xac"))
        nodes = {(p.x // 16, p.y // 16) for p in xac.points}
        layer = self.g.layer(0)
        entries, dictionary = self.g.cluster(layer, MONACO_CLUSTER)
        tile = self.g.tile(layer, next(e for e in entries if e.key == MONACO_TILE), dictionary)
        x0, x1 = min(p.x for p in xac.points), max(p.x for p in xac.points)
        y0, y1 = min(p.y for p in xac.points), max(p.y for p in xac.points)
        hits = total = 0
        for e in tile.elements:
            if e.form != G.FORM_POLYLINE:
                continue
            for px, py, _ in e.points:
                x, y = tile.native(px, py)
                if not (x0 <= x <= x1 and y0 <= y <= y1):
                    continue
                total += 1
                hits += any((x // 16 + dx, y // 16 + dy) in nodes for dx in (-1, 0, 1) for dy in (-1, 0, 1))
        self.assertGreater(total, 300)
        self.assertGreater(hits / total, self.MIN_ROAD_MATCH)


if __name__ == "__main__":
    unittest.main()
