"""A full map tile is divided into smaller tiles (ntg1/gdb_country.py, ntg1/gdb_writer.py;
docs/GDB-LIT.md, "Dividing a tile")."""
from __future__ import annotations

import math
import random
import struct
import unittest
from collections import Counter
from types import SimpleNamespace

from ntg1 import gdb_country as gc
from ntg1.gdb import (FORM_POINT, FORM_POLYGON, FORM_POLYLINE, MAGIC, NO_NAME, TILE_STRING_BASE, Element, GdbError,
                      GdbFile, TileEntry, parse_tile_elements, parse_tile_strings_raw, split_key)
from ntg1.gdb_writer import CLUSTER_TILES, build_gdb, cluster_order, encode_tile

CELL = 160
ORIGIN = (1000, 2000)
KEY = 0x00100020                       # layer 0, cell (0x20, 0x10)


def random_tile(rng, extent: int, bits: int, roads: int) -> bytes:
    """A tile with a background, areas, a river, old roads and points."""
    def line(n):
        x, y = rng.randrange(extent), rng.randrange(extent)
        pts = [(x, y, 0)]
        for _ in range(n):
            x = min(extent, max(0, x + rng.randrange(-60, 61)))
            y = min(extent, max(0, y + rng.randrange(-60, 61)))
            if (x, y, 0) != pts[-1]:
                pts.append((x, y, 0))
        return pts if len(pts) >= 2 else [(0, 0, 0), (5, 5, 0)]
    els = [Element(0, FORM_POLYGON, 0xFFFF, 0, NO_NAME, 0x1F,
                   [(0, 0, 2), (extent, 0, 2), (extent, extent, 2), (0, extent, 2)], 0, b"", True, -1)]
    for k in range(4):
        x, y = rng.randrange(extent - 200), rng.randrange(extent - 200)
        pts = [(x, y, 0), (x + rng.randrange(20, 200), y, 0), (x + rng.randrange(20, 200), y + rng.randrange(20, 200), 0)]
        els.append(Element(0, FORM_POLYGON, 0xFFFF, 0, TILE_STRING_BASE if k == 0 else NO_NAME,
                           rng.choice([0x12, 0x13, 0x14]), pts, 0, b"", True, -1))
    els.append(Element(0, FORM_POLYLINE, 0xFFFF, 0, TILE_STRING_BASE + 3, 0x0C, line(8), 0))
    for _ in range(roads):
        els.append(Element(0, FORM_POLYLINE, 0xFFFF, 0, rng.choice([NO_NAME, TILE_STRING_BASE + 1]),
                           0x400000 | rng.choice([1, 3, 4, 6, 7]), line(rng.randrange(1, 6)), 0))
    for _ in range(6):
        els.append(Element(0, FORM_POINT, 0xFFFF, 0, TILE_STRING_BASE + 2, rng.randrange(1, 60),
                           [(rng.randrange(extent + 1), rng.randrange(extent + 1), 0)], 0))
    return encode_tile(els, [b"PARK", b"MAIN ST", b"TOWN", b"RIVER"], [0x400004], bits)


def random_lines(rng, extent: int, n: int) -> list:
    """New road lines (``gc.layer_lines`` form) over the tile, native coordinates."""
    out = []
    for _ in range(n):
        x, y = rng.randrange(extent), rng.randrange(extent)
        pts = [(ORIGIN[0] + x, ORIGIN[1] + y)]
        for _ in range(rng.randrange(1, 8)):
            x = min(extent, max(0, x + rng.randrange(-60, 61)))
            y = min(extent, max(0, y + rng.randrange(-60, 61)))
            if (ORIGIN[0] + x, ORIGIN[1] + y) != pts[-1]:
                pts.append((ORIGIN[0] + x, ORIGIN[1] + y))
        if len(pts) < 2:
            continue
        cat = rng.choice([0, 1, 2, 3, 4, 4, 4, 6, 6, 7])
        out.append((gc.base_attribute(cat, False, False) | (rng.randrange(8) << 17),
                    rng.choice([None, None, "ULICA %d" % rng.randrange(40), "A§A1"]), pts, rng.random() < 0.2))
    return out


def one_tile(data: bytes, pot: int, bits: int):
    """(gdb, entry) of a stand-in map with the one tile."""
    extent = CELL << pot
    entry = TileEntry(KEY, pot, pot, 0, bits, 0, len(data))
    layer = SimpleNamespace(shift=0, cell_w=CELL, cell_h=CELL, index=0)
    gdb = SimpleNamespace(layer=lambda i: layer, read=lambda off, n: data, tile_origin=lambda L, e: ORIGIN,
                          tile_bounds=lambda L, e: ORIGIN + (ORIGIN[0] + extent, ORIGIN[1] + extent))
    return gdb, entry


def measure(tiles: list) -> Counter:
    """Area per kind of polygon, length per road category and the number of points."""
    m = Counter()
    for bits, data in tiles:
        for e in parse_tile_elements(data, bits):
            if e.form == FORM_POLYGON:
                m["area", e.attribute] += abs(sum(a[0] * b[1] - b[0] * a[1]
                                                 for a, b in zip(e.points, e.points[1:] + e.points[:1]))) / 2
            elif e.form == FORM_POLYLINE:
                m["length", e.attribute & 0xFF] += sum(math.hypot(b[0] - a[0], b[1] - a[1])
                                                       for a, b in zip(e.points, e.points[1:]))
            else:
                m["points"] += 1
    return m


class Limits:
    """The tile limits lowered for a test."""
    def __init__(self, size: int, elements: int):
        self.new = size, elements

    def __enter__(self):
        self.old = gc.TILE_BYTES, gc.TILE_ELEMENTS
        gc.TILE_BYTES, gc.TILE_ELEMENTS = self.new

    def __exit__(self, *exc):
        gc.TILE_BYTES, gc.TILE_ELEMENTS = self.old


class DivideTests(unittest.TestCase):
    def test_a_full_tile_becomes_halves_that_hold_everything(self):
        rng = random.Random(7)
        outside = SimpleNamespace(inside=lambda p: False)
        divided = 0
        for trial in range(12):
            pot = rng.choice([1, 2, 3])
            extent, bits = CELL << pot, 12
            data = random_tile(rng, extent, bits, rng.randrange(0, 30))
            lines = random_lines(rng, extent, rng.choice([300, 900, 2500]))
            gdb, entry = one_tile(data, pot, bits)
            limits = rng.choice([(32000, 1400), (4000, 200)])
            stats = Counter()
            with Limits(*limits):
                out = gc.rebuild_tile(gdb, 0, entry, {}, gc._Index(lines, 320), outside, stats, None, gc.Room(1000))
            with Limits(10 ** 9, 10 ** 9):
                whole = gc.rebuild_tile(gdb, 0, entry, {}, gc._Index(lines, 320), outside, Counter(), None)
            if isinstance(out, bytes):
                self.assertEqual(out, whole)
                continue
            divided += 1
            cells = Counter()
            for e, tile in out:
                self.assertEqual(e.size, len(tile))
                self.assertLessEqual(len(tile), limits[0])
                self.assertLessEqual(len(parse_tile_elements(tile, e.bits)), limits[1])
                self.assertIn(e.pot_x - e.pot_y, (0, 1))                    # a square or a half of one
                self.assertEqual(e.bits, 8 if CELL << e.pot_x < 256 else 12 if CELL << e.pot_x < 4096 else 16)
                _, x, y = split_key(e.key)
                x, y = x - 0x20, y - 0x10
                self.assertEqual((x % (1 << e.pot_x), y % (1 << e.pot_y)), (0, 0))
                for i in range(1 << e.pot_x):
                    for j in range(1 << e.pot_y):
                        cells[(x + i, y + j)] += 1
                for el in parse_tile_elements(tile, e.bits):                 # nothing outside the piece
                    self.assertTrue(all(0 <= px <= CELL << e.pot_x and 0 <= py <= CELL << e.pot_y
                                        for px, py, _ in el.points))
            self.assertEqual(len(cells), (1 << pot) ** 2)                    # the pieces cover the tile once
            self.assertEqual(set(cells.values()), {1})
            self.assertEqual(stats["pieces"], len(out))
            self.assertEqual(stats["divided"], len(out) - 1)
            if stats["roads_left_out"] or stats["map_only_left_out"]:
                self.assertTrue(any(e.pot_x == e.pot_y == 0 for e, _ in out))   # only a single cell leaves roads out
                continue
            want, got = measure([(bits, whole)]), measure([(e.bits, tile) for e, tile in out])
            self.assertEqual(want["points"], got["points"])
            for key, value in want.items():
                self.assertAlmostEqual(got[key], value, delta=0.02 * value + 40, msg=str(key))
        self.assertGreater(divided, 6)

    def test_without_room_roads_are_left_out_as_before(self):
        rng = random.Random(3)
        data = random_tile(rng, CELL << 2, 12, 10)
        lines = random_lines(rng, CELL << 2, 900)
        gdb, entry = one_tile(data, 2, 12)
        outside = SimpleNamespace(inside=lambda p: False)
        results = []
        for room in (None, gc.Room(0)):
            stats = Counter()
            with Limits(4000, 200):
                results.append(gc.rebuild_tile(gdb, 0, entry, {}, gc._Index(lines, 320), outside, stats, None, room))
            self.assertGreater(stats["roads_left_out"], 0)
            self.assertIsInstance(results[-1], bytes)
        self.assertEqual(results[0], results[1])
        self.assertEqual(stats["full_not_divided"], 1)

    def test_a_tile_may_be_as_large_as_the_original_was(self):
        # the centre of Madrid has 32,117 bytes on V19: a build that only comes near it
        # (France's, Dec 24) stopped, with nothing of its own there to leave out
        rng = random.Random(5)
        data = random_tile(rng, CELL << 2, 12, 60)
        gdb, entry = one_tile(data, 2, 12)
        outside = SimpleNamespace(inside=lambda p: False)
        for limits in ((len(data) - 50, 1400), (32000, len(parse_tile_elements(data, 12)) - 3)):
            with Limits(*limits):
                same = gc.rebuild_tile(gdb, 0, entry, {}, gc._Index([], 320), outside, Counter(), None, gc.Room(0))
                stats = Counter()
                full = gc.rebuild_tile(gdb, 0, entry, {}, gc._Index(random_lines(rng, CELL << 2, 40), 320), outside,
                                       stats, None, gc.Room(0))
            self.assertEqual(measure([(12, same)]), measure([(12, data)]))
            self.assertLessEqual(len(full), max(limits[0], len(data)))          # and no larger with new roads
            self.assertGreater(stats["roads_left_out"], 0)

    def test_an_area_is_cut_with_its_edge_flags(self):
        square = [(10, 10, 0), (300, 10, 0), (300, 300, 0), (10, 300, 0)]
        south = gc._clip_polygon(square, (0, 0, 320, 160))
        self.assertEqual(south, [(10, 10, 0), (300, 10, 0), (300, 160, 2), (10, 160, 0)])     # only the cut is flagged
        north = gc._clip_polygon(square, (0, 160, 320, 320))
        self.assertEqual(north, [(300, 160, 0), (300, 300, 0), (10, 300, 0), (10, 160, 2)])
        # the background keeps its flags, and so does an edge that is cut
        ground = [(0, 0, 2), (320, 0, 2), (320, 320, 2), (0, 320, 2)]
        self.assertEqual(gc._clip_polygon(ground, (0, 0, 320, 160)), [(0, 0, 2), (320, 0, 2), (320, 160, 2), (0, 160, 2)])
        slit = [(10, 10, 0), (300, 10, 2), (300, 300, 0), (10, 300, 2)]
        self.assertEqual(gc._clip_polygon(slit, (0, 0, 320, 160)), [(10, 10, 0), (300, 10, 2), (300, 160, 2), (10, 160, 2)])
        # an area wholly in the piece is as it was; one outside it, or only touching it, is not there
        self.assertEqual(gc._clip_polygon(square, (0, 0, 320, 320)), square)
        self.assertEqual(gc._clip_polygon(square, (0, 300, 320, 640)), [])
        self.assertEqual(gc._clip_polygon(square, (400, 0, 800, 320)), [])
        # an edge of the area along the piece's border is flagged as the original's are
        self.assertEqual(gc._clip_polygon(square, (10, 0, 320, 320)), [(10, 10, 0), (300, 10, 0), (300, 300, 0), (10, 300, 2)])

    def test_lines_and_points_on_the_cut_belong_to_one_piece(self):
        box_w, box_e = (0, 0, 160, 320), (160, 0, 320, 320)
        across = [(100, 50, 0), (200, 70, 0)]
        west, east = gc._clip_line(across, box_w, False, True), gc._clip_line(across, box_e, True, True)
        self.assertEqual((west, east), ([[(100, 50, 0), (160, 62, 0)]], [[(160, 62, 0), (200, 70, 0)]]))   # one cut point
        along = [(160, 10, 0), (160, 90, 0)]
        self.assertEqual(gc._clip_line(along, box_w, False, True), [])
        self.assertEqual(gc._clip_line(along, box_e, True, True), [along])
        self.assertEqual(gc._clip_line([(320, 10, 0), (320, 90, 0)], box_e, True, True), [[(320, 10, 0), (320, 90, 0)]])
        # a line that runs along the cut for a stretch (a border river on an overview layer): the
        # stretch is drawn once, in the piece beyond the cut
        bend = [(100, 10, 0), (160, 20, 0), (160, 80, 0), (120, 90, 0), (120, 95, 0)]
        self.assertEqual(gc._clip_line(bend, box_w, False, True),
                         [[(100, 10, 0), (160, 20, 0)], [(160, 80, 0), (120, 90, 0), (120, 95, 0)]])
        self.assertEqual(gc._clip_line(bend, box_e, True, True), [[(160, 20, 0), (160, 80, 0)]])
        self.assertEqual(gc._clip_line(bend, (0, 0, 320, 320), True, True), [bend])
        point = lambda x, y: (Element(0, FORM_POINT, 0xFFFF, 0, NO_NAME, 5, [(x, y, 0)], 0), [(x, y, 0)], True)
        c = gc._Content(points=[point(160, 5), point(320, 320), point(0, 0)])
        self.assertEqual([p[1] for p in gc._cut(c, box_w, False, True).points], [[(0, 0, 0)]])
        self.assertEqual([p[1] for p in gc._cut(c, box_e, True, True).points], [[(0, 5, 0)], [(160, 320, 0)]])


def stand_in_file(tiles: list, cell: int = CELL, pot: int = 3) -> bytes:
    """A GDB file of one layer and one cluster of 2^pot by 2^pot cells with ``tiles``:
    [(x, y, pot_x, pot_y, bits, data)], in the order given."""
    size = cell << pot
    head = bytearray(0x40)
    struct.pack_into(">II", head, 0, MAGIC, 0x20)
    head[8], head[9] = 0x66, 1
    struct.pack_into(">iiii", head, 0x14, 0, 0, size, size)
    head[0x24] = 1
    layer = bytearray(0x48B + 10)
    struct.pack_into(">IIBB", layer, 0, cell, cell, pot, pot)
    struct.pack_into(">II", layer, 0x0A, 0, 29900)
    struct.pack_into(">I", layer, 0x487, 1)
    struct.pack_into(">IH", head, 0x2D, len(head), len(layer))
    at = (len(head) + len(layer) + 3) & ~3
    header = bytearray(18 * len(tiles)) + bytes(510)
    body, offset = b"", at + len(header)
    for i, (x, y, pot_x, pot_y, bits, data) in enumerate(tiles):
        struct.pack_into(">IHHBBII", header, 18 * i, y << 16 | x, pot_x, pot_y, 0, bits, offset + len(body), len(data))
        body += data
    struct.pack_into(">IH", layer, 0x48B, at, len(header))
    struct.pack_into(">HH", layer, 0x48B + 6, len(tiles), 0)
    return bytes(head + layer) + bytes(at - len(head) - len(layer)) + bytes(header) + body


def open_file(blob: bytes) -> GdbFile:
    return GdbFile(lambda off, n: blob[off:off + n], len(blob))


class WriterTests(unittest.TestCase):
    def quarters(self, rng) -> list:
        return [(x, y, 2, 2, 12, random_tile(rng, CELL << 2, 12, 5)) for y in (0, 4) for x in (0, 4)]

    def test_a_cluster_is_written_with_the_tiles_that_take_a_tiles_place(self):
        rng = random.Random(1)
        blob = stand_in_file(self.quarters(rng))
        gdb = open_file(blob)
        self.assertEqual(b"".join(build_gdb(gdb)), blob)
        L = gdb.layer(0)
        entries, _ = gdb.cluster(L, 0)
        self.assertEqual([e.key for e in entries], [0x00000, 0x00004, 0x40000, 0x40004])
        # the second tile (x 4..7, y 0..3) as a south half and two northern quarters
        parts = [(TileEntry(0x20004, 1, 1, 0, 12, 0, 0), b"NW"), (TileEntry(0x00004, 2, 1, 0, 12, 0, 0), b"SOUTH"),
                 (TileEntry(0x20006, 1, 1, 0, 12, 0, 0), b"NE")]
        new = b"".join(build_gdb(gdb, {(0, 0, 0x00004): parts, (0, 0, 0x40000): b"OTHER"}))
        out = open_file(new)
        L2 = out.layer(0)
        ref = L2.clusters[0]
        self.assertEqual((ref.tile_count, ref.header_size, ref.dictionary_size), (6, 18 * 6 + 510, 0))
        got, _ = out.cluster(L2, 0)
        self.assertEqual([(e.key, e.pot_x, e.pot_y) for e in got],
                         [(0x00000, 2, 2), (0x00004, 2, 1), (0x20004, 1, 1), (0x20006, 1, 1), (0x40000, 2, 2), (0x40004, 2, 2)])
        self.assertEqual([out.read(e.offset, e.size) for e in got],
                         [gdb.read(entries[0].offset, entries[0].size), b"SOUTH", b"NW", b"NE", b"OTHER",
                          gdb.read(entries[3].offset, entries[3].size)])
        self.assertEqual(got[0].offset, ref.offset + ref.header_size)       # the data follows the header, in the entries' order
        self.assertTrue(all(a.offset + a.size == b.offset for a, b in zip(got, got[1:])))
        self.assertEqual(len(new), got[-1].offset + got[-1].size)

    def test_entries_are_in_z_order(self):
        keys = [0x00000, 0x00001, 0x10000, 0x10001, 0x00002, 0x20000, 0x20002]
        tiles = [(TileEntry(k, 0, 0, 0, 12, 0, 0), b"") for k in keys]
        random.Random(2).shuffle(tiles)
        self.assertEqual([e.key for e, _ in cluster_order(tiles)], keys)

    def test_a_cluster_takes_no_more_tiles_than_the_originals_fullest(self):
        gdb = open_file(stand_in_file(self.quarters(random.Random(1))))
        parts = [(TileEntry(0x00004, 0, 0, 0, 12, 0, 0), b"")] * (CLUSTER_TILES[0] - 2)
        with self.assertRaises(GdbError):
            b"".join(build_gdb(gdb, {(0, 0, 0x00004): parts}))

    def test_an_area_is_rebuilt_with_divided_tiles(self):
        rng = random.Random(4)
        gdb = open_file(stand_in_file(self.quarters(rng)))
        segs = []
        for _ in range(1500):                                # a town in the first tile
            x, y = rng.randrange(600), rng.randrange(600)
            segs.append(((x, y), (x + rng.randrange(-40, 41), y + rng.randrange(1, 41)), 4, 0, 0,
                         rng.choice([None, "ULICA %d" % rng.randrange(30)]), (), False, False, False))
        everywhere = SimpleNamespace(inside=lambda p: True)
        box = (0, 0, CELL << 3, CELL << 3)
        report = {}
        with Limits(6000, 1400):
            tiles = gc.rebuild_area(gdb, segs, everywhere, box, layers=(0,), report=report)
            kept = gc.rebuild_area(gdb, segs, everywhere, box, layers=(0,), report={"0": 1}, divide=False)
        self.assertIsInstance(kept[(0, 0, 0)], bytes)
        self.assertIsInstance(tiles[(0, 0, 0)], list)
        stats = report[0]
        self.assertEqual(stats.get("roads_left_out", 0), 0)
        self.assertEqual(stats["pieces"], len(tiles[(0, 0, 0)]))
        self.assertLessEqual(stats["largest"], 6000)
        out = open_file(b"".join(build_gdb(gdb, tiles)))
        L = out.layer(0)
        entries, dictionary = out.cluster(L, 0)
        self.assertEqual(len(entries), 3 + stats["pieces"])
        roads = 0
        for e in entries:
            tile = out.tile(L, e, dictionary)
            x0, y0, x1, y1 = out.tile_bounds(L, e)
            for el in tile.elements:
                self.assertTrue(all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in (tile.native(px, py) for px, py, _ in el.points)))
                roads += gc.is_road(el)
        self.assertGreater(roads, 1000)
        self.assertEqual(len({e.key for e in entries}), len(entries))
        self.assertTrue(any(t.name(el) and t.name(el).startswith("ULICA") for e in entries[:2]
                            for t in [out.tile(L, e, dictionary)] for el in t.elements))


if __name__ == "__main__":
    unittest.main()
