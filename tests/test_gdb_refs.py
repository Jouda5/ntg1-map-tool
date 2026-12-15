"""The map file's route reference tables are written for the disc's own block
numbering (ntg1/gdb_refs.py; docs/GDB-LIT.md, "The route line and the reference
tables")."""
from __future__ import annotations

import struct
import unittest
from unittest import mock
from array import array

from ntg1 import gdb_refs as R
from ntg1 import xac_vector as xv
from ntg1.gdb import MAGIC, GdbError, GdbFile
from ntg1.gdb_writer import build_gdb


def rows(*tiles) -> dict:
    """{(tile, level): (count, first)} from per-tile (level-1, level-2, level-3, level-4)
    block counts, numbered as the disc does: tile by tile, levels 1 to 4."""
    out, n = {}, 0
    for t, counts in enumerate(tiles):
        for lv, c in enumerate(counts, 1):
            out[(t, lv)] = (c, n)
            n += c
    return out


def resolved(refs) -> list:
    return [(r.key, r.element) + r.points() for r in refs]


class NumberingTests(unittest.TestCase):
    def test_a_small_disc_uses_the_block_number_and_the_byte_offset(self):
        n = R.numbering(rows((3, 1, 1, 1), (0, 0, 0, 0), (2, 1, 0, 0)), 3)
        self.assertEqual((n.mode, n.tables), (1, 9))
        self.assertEqual(n.key(0, 2, 6902), (2, 6902))
        self.assertEqual(n.key(2, 1, 6903), (7, 6902))         # the direction bit is not part of it
        self.assertEqual(list(n.blocks()), [(0, 0), (0, 1), (0, 2), (2, 0), (2, 1)])

    def test_the_original_pairs_the_level_1_blocks(self):
        # the original's sizes: 64,729 blocks, 56,765 of them at level 1
        n = R.numbering(rows((30000, 2000, 1000, 1000), (26765, 1121, 1772, 1071)), 2)
        self.assertEqual((n.mode, n.tables), (3, 28384))
        self.assertEqual(n.key(0, 0, 6902), (0, 3450))
        self.assertEqual(n.key(0, 1, 6900), (0, 3450 + 16384))
        self.assertEqual(n.key(1, 0, 100), (15000, 50))         # counted over level-1 blocks only
        self.assertEqual(n.key(1, 26764, 30), (28382, 14))
        self.assertEqual(n.key(1, 26763, 30), (28381, 14 + 16384))

    def test_a_middle_sized_disc_counts_level_1_blocks_without_pairing(self):
        n = R.numbering(rows((20000, 9000, 3000, 3000), (5000, 0, 0, 0)), 2)
        self.assertEqual((n.mode, n.tables), (2, 25001))
        self.assertEqual(n.key(1, 2, 6902), (20002, 6902))

    def test_the_limits_between_the_ways(self):
        self.assertEqual(R.numbering(rows((32767, 0, 0, 0)), 1).mode, 1)
        self.assertEqual(R.numbering(rows((32766, 2, 0, 0)), 1).mode, 2)
        self.assertEqual(R.numbering(rows((32767, 1, 0, 0)), 1).mode, 3)
        self.assertEqual(R.numbering(rows((32768, 0, 0, 0)), 1).tables, 16385)
        self.assertEqual(R.numbering(rows((40000, 0, 0, 0), (25534, 0, 0, 0)), 2).mode, 3)
        with self.assertRaises(GdbError):
            R.numbering(rows((40000, 0, 0, 0), (25535, 0, 0, 0)), 2)


class ForwardOffsetTests(unittest.TestCase):
    def test_the_forward_entries_of_a_block(self):
        header = struct.pack(">H", 3) + bytes(54)
        short = [16384, 32768, 0xC001, 0x1234, 0x4055, 0xC002, 0x8001, 0x0007]       # forward, reverse, forward with two payload words
        long = [0x8188, 5, 6, 0x0101, 0x8009, 3, 0xC000, 0x0001, 0, 0x1111]          # extended: one word of metadata, a reverse entry in another block, a forward entry, a tail
        block = xv.RawBlock(header, [xv.RawGroup((0, 0, 9, 9), [xv.RawNode(short)]), xv.RawGroup((0, 0, 9, 9), [xv.RawNode(long)])])
        payload = xv.encode_block(block)
        first = xv.FRAME_BYTES + xv.HEADER_BYTES + xv.GROUP_BYTES
        second = first + 2 * len(short) + 2 + xv.GROUP_BYTES
        self.assertEqual(R.forward_offsets(payload), [first + 4, first + 10, second + 12])


class TableTests(unittest.TestCase):
    #          key in full, element in full, points 2 to 9 | low half +2*3, element +1, to the end | high half -1, one less, 5 to 6
    STORED = (bytes((0xE4,)) + struct.pack(">IHBB", 0x05288850, 300, 2, 9)
              + bytes((0x48, 3)) + bytes((0xBE, 0xFF, 5)))

    def links(self, *vectors) -> bytes:
        return struct.pack(">H", len(vectors)) + b"".join(vectors)

    def test_references_are_read_in_every_form(self):
        data = self.links(bytes((0x03, 0, 0x10, 0x00)) + self.STORED)
        links, end = R.parse_links(data)
        self.assertEqual(end, len(data))
        self.assertEqual([o for o, _ in links], [0x1000])
        self.assertEqual(resolved(links[0][1]), [(0x05288850, 300, 2, 9), (0x05288856, 301, 0, None), (0x05268856, 300, 5, 6)])
        self.assertEqual(R.encode_links(links), data)

    def test_points(self):
        for lead, operands, want in ((0, b"", (0, None)), (1, b"\x07", (0, 7)), (2, b"\x07", (7, None)), (3, b"\x92", (2, 9)),
                                     (4, b"\x02\x09", (2, 9)), (5, b"\x01\x00\x02\x00", (256, 512)),
                                     (5, b"\x01\x00\x00\x00", (256, None)), (6, b"\x07", (7, 8)), (7, b"\x01\x00", (256, 257))):
            data = self.links(bytes((0x01, 0, 0, 2, 0xE0 | lead)) + struct.pack(">IH", 1, 2) + operands)
            self.assertEqual(resolved(R.parse_links(data)[0][0][1]), [(1, 2) + want], lead)
        for first, last in ((0, None), (7, None), (2, 9), (256, 512), (256, None), (300, 301)):
            back = R.parse_links(R.encode_links([(4, [R.ref(1, 2, first, last)])]))[0]
            self.assertEqual(resolved(back[0][1]), [(1, 2, first, last)])

    def test_link_offsets_and_long_lists(self):
        many = [R.ref(0x05288850, i) for i in range(300)]
        links = [(100, [R.ref(1, 1)]), (355, many[:63]), (356, many[:255]), (1000, many), (1000, [R.ref(2, 2)])]
        data = R.encode_links(links)
        self.assertEqual(data[2:6], bytes((0x01, 0, 0, 100)))               # the first: three bytes
        self.assertEqual(data[13:16], bytes((0x80 | 63, 255, 63)))          # up to 255 further: one byte; 63 and more: a count byte
        back, end = R.parse_links(data)
        self.assertEqual(end, len(data))
        self.assertEqual([(o, len(r)) for o, r in back], [(100, 1), (355, 63), (356, 255), (1000, 300), (1000, 1)])
        self.assertEqual(resolved(back[3][1]), resolved(many))

    def test_a_reference_after_a_link_that_was_left_out_is_written_in_full(self):
        data = self.links(bytes((0x01, 0, 0, 8, 0xE0)) + struct.pack(">IH", 7, 7), bytes((0x83, 4)) + self.STORED,
                          bytes((0x81, 4, 0x08)))                           # the third link: the tile as before, the next element
        links, _ = R.parse_links(data)
        self.assertEqual(resolved(links[2][1]), [(0x05268856, 301, 0, None)])
        cut = R.encode_links([links[0], links[2]])
        self.assertEqual(cut[-9:], bytes((0x81, 8, 0xE0)) + struct.pack(">IH", 0x05268856, 301))
        back, _ = R.parse_links(cut)
        self.assertEqual([(o, resolved(r)) for o, r in back], [(8, [(7, 7, 0, None)]), (16, [(0x05268856, 301, 0, None)])])
        # and a part of a list on its own
        back, _ = R.parse_links(R.encode_links([(12, links[1][1][1:])]))
        self.assertEqual(resolved(back[0][1]), [(0x05288856, 301, 0, None), (0x05268856, 300, 5, 6)])

    def test_a_table_holds_a_part_per_layer_on_multiples_of_four(self):
        layers = [[(8, [R.ref(1, 1)])], [], [(8, [R.ref(2, 2, 3, 4)]), (30, [R.ref(2, 3)])]]
        at = 1002
        data = R.encode_table(layers, at)
        heads = [struct.unpack_from(">IIH", data, 10 * i) for i in range(3)]
        self.assertEqual([h[2] for h in heads], [1, 0, 2])
        self.assertTrue(all(h[0] % 4 == 0 for h in heads))
        self.assertEqual(heads[1][1], 2)                                    # a layer without links: its count alone
        self.assertEqual(struct.unpack_from(">I", data, 30)[0], 0)
        self.assertEqual(heads[2][0] + heads[2][1], at + len(data))
        for (part, size, count), links in zip(heads, layers):
            back, end = R.parse_links(data, part - at)
            self.assertEqual((end, len(back)), (part - at + size, count))
            self.assertEqual([(o, resolved(r)) for o, r in back], [(o, resolved(r)) for o, r in links])


def map_file(layers: int, tables: dict, count: int, tiles=(b"TILE ONE", b"TILE TWO")) -> bytes:
    """A stand-in map file: header, the headers of ``layers`` layers of one cluster
    each, a filler, the reference tables {table: [[(offset, [Ref])] per layer]} and
    the clusters; the first layer's cluster holds ``tiles``."""
    head = bytearray(0x220)
    struct.pack_into(">II", head, 0, MAGIC, 0x20)
    head[8], head[9] = 0x66, 1
    struct.pack_into(">iiii", head, 0x14, 0, 0, 640 << 3, 640 << 3)
    head[0x24] = layers
    headers = []
    for i in range(layers):
        layer = bytearray(0x48B + 10)
        struct.pack_into(">IIBB", layer, 0, 640, 640, 3, 3)
        struct.pack_into(">II", layer, 0x0A, 0, 29900)
        struct.pack_into(">I", layer, 0x487, 1)
        struct.pack_into(">IH", head, 0x2D + 6 * i, len(head) + i * len(layer), len(layer))
        headers.append(layer)
    filler = b"between the layer headers and the tables"
    directory_at = len(head) + sum(map(len, headers)) + len(filler)
    directory, body = bytearray(8 * count), bytearray()
    for t in sorted(tables):
        start = directory_at + len(directory) + len(body)
        data = R.encode_table(tables[t], start)
        struct.pack_into(">II", directory, 8 * t, start, len(data))
        body += data
    struct.pack_into(">HII", head, R.HEAD_AT, count, directory_at, len(directory))
    out = bytearray(filler + bytes(directory) + bytes(body))
    base = len(head) + sum(map(len, headers))
    for i, layer in enumerate(headers):
        content = list(tiles) if i == 0 else [b"A TILE OF LAYER %d" % i]
        out += bytes(-(base + len(out)) % 4)
        at = base + len(out)
        header = bytearray(18 * len(content)) + bytes(510)
        offset = at + len(header)
        for k, data in enumerate(content):
            key = (k * 4, 0x8000 | k * 4)[i] if i < 2 else 0x80000000 | i << 12 | k * 4
            struct.pack_into(">IHHBBII", header, 18 * k, key, 2, 2, 0, 12, offset, len(data))
            offset += len(data)
        struct.pack_into(">IH", layer, 0x48B, at, len(header))
        struct.pack_into(">HH", layer, 0x48B + 6, len(content), 0)
        out += bytes(header) + b"".join(content)
    return bytes(head) + b"".join(bytes(h) for h in headers) + bytes(out)


def opened(blob: bytes) -> GdbFile:
    return GdbFile(lambda off, n: blob[off:off + n], len(blob))


HERE, THERE = 0x05288850, 0x05288852           # two map tiles


class RebuildTests(unittest.TestCase):
    """A disc of two tiles, numbered as the original (pairs of level-1 blocks), cut
    down to its second tile and numbered as a small disc."""

    def setUp(self):
        self.old = R.Numbering(3, 4, {0: 0, 1: 3}, {0: 3, 1: 2})           # level-1 blocks 0-2 and 3-4, five in all
        # table 1 holds block 2 of tile 0 (first half) and block 0 of tile 1 (second half)
        first_tile = (50, [R.ref(THERE, 9)])
        self.tables = {
            0: [[], []],
            1: [[first_tile, (0x4000 + 50, [R.ref(HERE, 1, 2, 5)]), (0x4000 + 102, [R.ref(HERE, 2), R.ref(THERE, 3, 0, 4)])],
                [first_tile, (0x4000 + 50, [R.ref(HERE, 7)])]],
            2: [[(60, [R.ref(HERE, 4)])], []],
        }
        self.blob = map_file(2, self.tables, 4)
        self.source = R.Tables(lambda off, n: self.blob[off:off + n])
        # the new disc: tile 1 alone, its level-1 blocks numbered 0 and 1 of five
        self.new = R.numbering(rows((0, 0, 0, 0), (2, 2, 1, 0)), 2)
        self.assertEqual((self.new.mode, self.new.tables), (1, 5))

    def kept(self, tile, block):
        return {(1, 0): [100, 206, 300], (1, 1): [120]}.get((tile, block))

    def test_the_source_is_read_by_its_own_numbering(self):
        self.assertEqual(self.source.lookup(self.old, 1, 0, 100, 0), [(HERE, 1, 2, 5)])
        self.assertEqual(self.source.lookup(self.old, 1, 0, 206, 0), [(HERE, 2, 0, None), (THERE, 3, 0, 4)])
        self.assertEqual(self.source.lookup(self.old, 1, 0, 300, 0), [])
        self.assertEqual(self.source.lookup(self.old, 0, 2, 100, 1), [(THERE, 9, 0, None)])
        self.assertEqual(self.source.lookup(self.old, 1, 1, 120, 0), [(HERE, 4, 0, None)])
        # read the new disc's way, the links land in the wrong tables: the fault
        self.assertEqual(self.source.lookup(self.new, 1, 1, 50, 0), [(THERE, 9, 0, None)])

    def rebuilt(self, kept=None, dropped=frozenset(), report=None) -> R.Tables:
        count, body = R.rebuild(self.source, self.old, self.new, kept or self.kept, dropped, report)
        blob = bytearray(self.blob[:self.source.offset] + body)
        struct.pack_into(">HII", blob, R.HEAD_AT, count, self.source.offset, 8 * count)
        return R.Tables(lambda off, n: bytes(blob[off:off + n]))

    def test_links_take_their_entries_to_the_new_numbers(self):
        report = {}
        out = self.rebuilt(report=report)
        self.assertEqual(out.count, 5)
        self.assertEqual([out.entry(t)[1] > 0 for t in range(5)], [True, True, False, False, False])   # none for blocks of other levels
        self.assertEqual(out.lookup(self.new, 1, 0, 100, 0), [(HERE, 1, 2, 5)])
        self.assertEqual(out.lookup(self.new, 1, 0, 100, 1), [(HERE, 7, 0, None)])
        self.assertEqual(out.lookup(self.new, 1, 0, 206, 0), [(HERE, 2, 0, None), (THERE, 3, 0, 4)])
        self.assertEqual(out.lookup(self.new, 1, 0, 300, 0), [])
        self.assertEqual(out.lookup(self.new, 1, 1, 120, 0), [(HERE, 4, 0, None)])
        self.assertEqual([sorted(l) for l in out.table(0)], [[100, 206], [100]])    # nothing of the other tile's block
        self.assertEqual(report["links"], [3, 1])
        self.assertEqual((report["blocks_kept"], report["blocks_new"], report["tables"], report["mode"]), (2, 0, 2, 1))

    def test_a_block_of_new_links_gets_a_table_without_entries(self):
        report = {}
        out = self.rebuilt(kept=lambda tile, block: None if block == 0 else [120], report=report)
        self.assertEqual([len(l) for l in out.table(0)], [0, 0])
        self.assertLessEqual(out.entry(0)[1], 10 * 2 + 4 + 3 + 2 + 2 + 2)  # the head and two empty parts
        self.assertEqual(out.lookup(self.new, 1, 0, 100, 0), [])
        self.assertEqual(out.lookup(self.new, 1, 1, 120, 0), [(HERE, 4, 0, None)])
        self.assertEqual((report["blocks_kept"], report["blocks_new"]), (1, 1))

    def test_an_entry_into_a_map_tile_with_new_content_is_left_out(self):
        report = {}
        out = self.rebuilt(dropped={THERE}, report=report)
        self.assertEqual(out.lookup(self.new, 1, 0, 100, 0), [(HERE, 1, 2, 5)])
        self.assertEqual(out.lookup(self.new, 1, 0, 206, 0), [])           # one of its two lines is gone: the whole entry
        self.assertEqual(report["links_dropped"], [1, 0])

    def test_the_original_numbering_again(self):
        # the same disc with tile 0 grown by a block: every later block moves on by one
        new = R.Numbering(3, 4, {0: 0, 1: 4}, {0: 4, 1: 2})
        count, body = R.rebuild(self.source, self.old, new,
                                lambda tile, block: self.kept(tile, block) if tile else ([100] if block == 2 else None))
        blob = bytearray(self.blob[:self.source.offset] + body)
        struct.pack_into(">HII", blob, R.HEAD_AT, count, self.source.offset, 8 * count)
        out = R.Tables(lambda off, n: bytes(blob[off:off + n]))
        self.assertEqual(count, 4)
        self.assertEqual(out.entry(3), (0, 0))                              # the number of blocks of other levels
        self.assertEqual(out.lookup(new, 0, 2, 100, 0), [(THERE, 9, 0, None)])
        self.assertEqual(out.lookup(new, 1, 0, 206, 0), [(HERE, 2, 0, None), (THERE, 3, 0, 4)])
        self.assertEqual(out.lookup(new, 1, 1, 120, 0), [(HERE, 4, 0, None)])
        self.assertEqual(self.source.lookup(new, 1, 0, 206, 0), [])        # the old tables, read the new way, miss it

    def test_the_map_file_is_written_with_the_new_tables(self):
        gdb = opened(self.blob)
        self.assertEqual(b"".join(build_gdb(gdb)), self.blob)
        seen = []

        def refs(replace):
            seen.append(sorted(replace))
            return R.rebuild(self.source, self.old, self.new, self.kept, {key for _, _, key in replace})
        new = b"".join(build_gdb(gdb, {(0, 0, 4): b"ANOTHER TILE TWO"}, refs=refs))
        self.assertEqual(seen, [[(0, 0, 4)]])
        out = opened(new)
        tables = R.Tables(out.read)
        self.assertEqual((tables.count, tables.offset), (5, self.source.offset))
        self.assertEqual(new[:R.HEAD_AT], self.blob[:R.HEAD_AT])
        self.assertEqual(tables.lookup(self.new, 1, 0, 206, 0), [(HERE, 2, 0, None), (THERE, 3, 0, 4)])
        L = out.layer(0)
        entries, _ = out.cluster(L, 0)
        self.assertEqual(L.clusters[0].offset, (tables.end + 3) & ~3)      # the clusters follow the tables
        self.assertEqual([out.read(e.offset, e.size) for e in entries], [b"TILE ONE", b"ANOTHER TILE TWO"])
        last, _ = out.cluster(out.layer(1), 0)
        self.assertEqual(out.read(last[0].offset, last[0].size), b"A TILE OF LAYER 1")
        self.assertEqual(len(new), last[0].offset + last[0].size)
        # written again from the result, it stays as it is
        self.assertEqual(b"".join(build_gdb(out)), new)

    def test_tables_that_do_not_end_at_the_clusters_are_refused(self):
        blob = bytearray(self.blob)
        struct.pack_into(">H", blob, R.HEAD_AT, 2)                          # a directory that does not fit its count
        with self.assertRaises(GdbError):
            b"".join(build_gdb(opened(bytes(blob)), refs=lambda replace: (0, b"")))


class NewEntryTests(unittest.TestCase):
    """Between two points that more than one road line holds, a link gets an entry
    that names its own line, as on the original."""
    J1, J2 = (1000, 500), (1060, 516)
    THROUGH = [(900, 480), J1, J2, (1150, 540), (1200, 560)]            # the road, J1 and J2 neighbours on it
    SIDE = [J1, (1005, 470), (1055, 460), J2]                           # leaves the road at J1, is back at J2
    OTHER = [(1150, 540), (1160, 600)]

    def test_the_piece_between_two_shared_points_names_its_own_line(self):
        pairs = R.shared_pairs(0x10101520, [(156, self.SIDE), (272, self.THROUGH), (300, self.OTHER)])
        self.assertEqual(list(pairs), [(self.J1, self.J2)])
        r = pairs[(self.J1, self.J2)]
        self.assertEqual((r.key, r.element, r.points()), (0x10101520, 272, (1, 2)))
        # in the order the lines come in the tile, the side street is first: without the entry the unit paints it
        self.assertLess(156, r.element)

    def test_to_the_line_s_end_and_no_entry_without_one_line(self):
        short = [(900, 480), self.J1, self.J2]
        pairs = R.shared_pairs(7, [(1, self.SIDE), (2, short)])
        self.assertEqual(pairs[(self.J1, self.J2)].points(), (1, None))
        twice = R.shared_pairs(7, [(1, self.SIDE), (2, short), (3, [self.J2, self.J1])])       # drawn twice: either will do
        self.assertIsNone(twice[(self.J1, self.J2)])
        apart = R.shared_pairs(7, [(1, self.SIDE), (2, [self.J1, (1030, 508), self.J2])])       # on no line neighbours
        self.assertIsNone(apart[(self.J1, self.J2)])
        self.assertEqual(R.shared_pairs(7, [(1, self.SIDE), (2, self.OTHER)]), {})
        more = R.shared_pairs(7, [(1, self.SIDE)], dict(pairs))                                 # tiles add up
        self.assertEqual(set(more), set(pairs))

    def test_links_between_such_points_get_the_entry(self):
        pairs = R.shared_pairs(0x10101520, [(156, self.SIDE), (272, self.THROUGH)])
        ends = array("i", (40, *self.J2, *self.J1,                      # the road's link, stored from J2 to J1
                           52, *self.J1, 1005, 470,                     # the side street's first link
                           64, 900, 480, *self.J1))
        got = R.entries_of(ends, pairs)
        self.assertEqual(list(got), [40])
        self.assertEqual([(r.element, r.points()) for r in got[40]], [(272, (1, 2))])

    def test_a_reference_is_written_as_short_as_the_original_does(self):
        for first, last, lead, operands in ((0, None, 0, b""), (3, None, 2, b"\x03"), (0, 9, 1, b"\x09"), (3, 4, 6, b"\x03"),
                                            (3, 9, 3, b"\x93"), (3, 40, 4, b"\x03\x28"), (300, 301, 7, b"\x01\x2c"),
                                            (3, 300, 5, b"\x00\x03\x01\x2c"), (300, None, 5, b"\x01\x2c\x00\x00")):
            r = R.ref(5, 6, first, last)
            self.assertEqual((r.lead & 7, r.range_bytes, r.points()), (lead, operands, (first, last)))
        with self.assertRaises(GdbError):
            R.ref(5, 6, 4, 4)

    def test_new_blocks_take_their_entries_into_the_tables(self):
        t = RebuildTests("test_links_take_their_entries_to_the_new_numbers")
        t.setUp()
        report = {}
        mine = {300: [R.ref(HERE, 77, 3, 4)]}
        count, body = R.rebuild(t.source, t.old, t.new, lambda tile, block: None if block == 0 else [120], report=report,
                                entries=lambda tile, block: mine if block == 0 else None)
        blob = bytearray(t.blob[:t.source.offset] + body)
        struct.pack_into(">HII", blob, R.HEAD_AT, count, t.source.offset, 8 * count)
        out = R.Tables(lambda off, n: bytes(blob[off:off + n]))
        self.assertEqual(out.lookup(t.new, 1, 0, 300, 0), [(HERE, 77, 3, 4)])
        self.assertEqual(out.lookup(t.new, 1, 0, 100, 0), [])                   # the old entry of that place is gone
        self.assertEqual(out.lookup(t.new, 1, 0, 300, 1), [])
        self.assertEqual(out.lookup(t.new, 1, 1, 120, 0), [(HERE, 4, 0, None)])
        self.assertEqual((report["links_new"], report["blocks_new"]), (1, 1))

    def test_the_road_lines_of_new_tiles(self):
        from ntg1.gdb import FORM_POLYGON, FORM_POLYLINE, NO_NAME, Element
        from ntg1.gdb_writer import encode_tile
        road, river = 0x400004, 0x00000C
        els = [Element(0, FORM_POLYGON, 0xFFFF, 0, NO_NAME, 0x1F, [(0, 0, 0), (900, 0, 0), (900, 900, 0)], 0),
               Element(1, FORM_POLYLINE, 0xFFFF, 0, NO_NAME, river, [(5, 5, 0), (50, 60, 0)], 0),
               Element(2, FORM_POLYLINE, 0xFFFF, 0, NO_NAME, road, [(10, 20, 0), (30, 40, 0), (70, 40, 0)], 0),
               Element(3, FORM_POLYLINE, 0xFFFF, 0, NO_NAME, road, [(10, 20, 0), (70, 40, 0)], 0)]
        data = encode_tile(els, [], [0x1F, river, road], 12)
        gdb = opened(map_file(1, {}, 0))
        got = list(R.new_road_lines(gdb, {(0, 0, 4): data, (0, 0, 0): b"\0\4\0\4"}))
        self.assertEqual(got, [(4, [(2, [(2570, 20), (2590, 40), (2630, 40)]), (3, [(2570, 20), (2630, 40)])])])
        pairs = R.shared_pairs(*got[0])
        self.assertIsNone(pairs[((2570, 20), (2630, 40))] and None)
        self.assertEqual(pairs[((2570, 20), (2630, 40))].element, 3)


class LinkLayoutTests(unittest.TestCase):
    def member(self, *blocks) -> bytes:
        return b"".join(b"VEKTORBLOCK".ljust(16) + struct.pack(">I", len(p)) + p for p in blocks)

    def block(self, number: int, words: list) -> bytes:
        header = bytearray(struct.pack(">H", 3) + bytes(54))
        struct.pack_into(">HH", header, 32, number, number)
        return xv.encode_block(xv.RawBlock(bytes(header), [xv.RawGroup((0, 0, 9, 9), [xv.RawNode(words)])]))

    def test_a_block_keeps_its_links_when_they_are_where_they_were(self):
        from ntg1.subset import link_layout
        a = [16384, 32768, 0xC001, 0x1234, 0xC002, 0x0007]
        b = [16384, 32768, 0x4001, 0xC002, 0x0007, 0, 0]                    # the same size, the links elsewhere
        original = self.member(self.block(40457, a), self.block(40458, a), self.block(40459, a))
        new = self.member(self.block(5, a), self.block(6, b), self.block(7, a + [0, 0]), self.block(8, a))
        first = xv.FRAME_BYTES + xv.HEADER_BYTES + xv.GROUP_BYTES + 4
        self.assertEqual(link_layout(new, original), [array("H", [first, first + 4]), None, None, None])
        self.assertEqual(link_layout(original, original), [array("H", [first, first + 4])] * 3)
        self.assertEqual(link_layout(new, None), [None] * 4)


class OriginalDiscTests(unittest.TestCase):
    """On the source disc (skipped without it)."""

    @classmethod
    def setUpClass(cls):
        from tests import support
        from ntg1 import subset as ss
        cls.disc = support.disc()
        cls.ss = ss
        cls.table = ss.tile_table(cls.disc)
        cls.tables = R.Tables(GdbFile.from_disc(cls.disc).read)

    def raw(self, name: str) -> bytes:
        m = next(m for m in self.disc.members if m.name == name)
        return self.disc.read(m.offset, m.size)

    def test_the_original_has_a_table_for_every_two_level_1_blocks(self):
        n = R.numbering(self.table.rows, len(self.table.codes))
        self.assertEqual((n.mode, n.tables), (3, 28384))
        self.assertEqual((self.tables.count, self.tables.layers), (28384, 7))
        self.assertEqual(self.tables.entry(28383), (0, 0))          # the number that blocks of other levels get

    def test_a_map_tile_key_is_not_a_routing_tile(self):
        with self.assertRaisesRegex(R.GdbError, "routing tile's code"):
            R.link_report(self.disc, "10101520", (0, 0), (1, 1))

    def test_tables_are_written_as_they_are_on_the_disc(self):
        for number in (0, 1, 2, 9000, 20231, 28382):
            at, size = self.tables.entry(number)
            layers = self.tables.table(number)
            self.assertEqual(R.encode_table([sorted(links.items()) for links in layers], at), self.tables.raw(number), number)

    def test_every_entry_of_a_table_is_a_link_of_its_two_blocks(self):
        n = R.numbering(self.table.rows, len(self.table.codes))
        tile = self.table.codes.index("LU00")
        blocks = R._blocks_of(self.disc, self.table, tile)
        self.assertEqual(len(blocks), n.counts[tile])
        places = {}
        for block, offsets in enumerate(blocks):
            for offset in offsets:
                table, at = n.key(tile, block, offset)
                self.assertNotIn(at, places.setdefault(table, set()))
                places[table].add(at)
        inner = sorted(places)[1:-1]                # the first and the last table share a block with a neighbour tile
        self.assertGreater(len(inner), 5)
        entries = 0
        for table in inner:
            for links in self.tables.table(table):
                self.assertLessEqual(set(links), places[table])
                entries += len(links)
        self.assertGreater(entries, 5000)

    def test_where_the_links_of_a_tile_run(self):
        name = "ED722_LU00_1.xac"
        raw = self.raw(name)
        ends = R.link_ends(self.disc, name, raw)
        blocks = R._blocks_of(self.disc, self.table, self.table.codes.index("LU00"))
        self.assertEqual([sorted(e[::5]) for e in ends], blocks)
        self.assertEqual(R.link_ends(self.disc, "ED722_XX00_1.xac", raw), ends)       # a member the disc does not have yet
        xs = [x / 72000 for e in ends for x in e[1::5]]
        ys = [y * 0.000009 for e in ends for y in e[2::5]]
        self.assertTrue(5.7 < min(xs) and max(xs) < 6.6 and 49.4 < min(ys) and max(ys) < 50.3)

    def test_luxembourg_alone_finds_what_it_found(self):
        """Cut down to Luxembourg, the disc has 63 blocks: the unit then looks for a
        link in the table of its block number, where the rebuilt tables have it."""
        s = self.ss.Subset({3}, self.table)
        old = R.numbering(self.table.rows, len(self.table.codes))
        new = R.numbering(s.new_rows, len(self.table.codes))
        self.assertEqual((new.mode, new.tables), (1, 63))
        layouts = {}
        for tile in new.first:
            name = "ED722_%s_1.xac" % self.table.codes[tile]
            layouts[tile] = self.ss.link_layout(s.rewrite(name, self.raw(name)), self.raw(name))
            self.assertNotIn(None, layouts[tile])
        report = {}
        count, body = R.rebuild(self.tables, old, new, lambda tile, block: list(layouts[tile][block]), report=report)
        self.assertEqual((count, report["blocks_kept"], report["blocks_new"], report["parts_beyond_64k"]), (63, 53, 0, 0))
        # a renumbered member's layout read from the source when asked for (SourceLayout) is
        # link_layout's, and the tables written in several processes are the same bytes
        members = {m.name: m for m in self.disc.members}
        last, lazy = {}, {}
        for tile in new.first:
            lazy[tile] = self.ss.SourceLayout(self.disc, members["ED722_%s_1.xac" % self.table.codes[tile]],
                                              len(layouts[tile]), last)
            self.assertEqual((len(lazy[tile]), list(lazy[tile]), None in lazy[tile]), (len(layouts[tile]), layouts[tile], False))
        self.assertEqual(last["member"], "ED722_%s_1.xac" % self.table.codes[max(new.first)])
        several = {}
        with mock.patch.object(R, "TABLES_A_JOB", 9):
            self.assertEqual(R.rebuild(self.tables, old, new, lambda tile, block: list(lazy[tile][block]),
                                       report=several, workers=3), (count, body))
        self.assertEqual(several, report)
        at = self.tables.offset
        out = R.Tables(lambda off, n: body[off - at:off - at + n] if off >= at else
                       (struct.pack(">HII", count, at, 8 * count) if off == R.HEAD_AT else self.tables.read(off, n)))
        self.assertEqual(sum(1 for t in range(63) if out.entry(t)[1]), 53)
        found = [0] * 7
        for tile, blocks in layouts.items():
            for block, offsets in enumerate(blocks):
                for offset in offsets:
                    for layer in range(7):
                        was = self.tables.lookup(old, tile, block, offset, layer)
                        self.assertEqual(out.lookup(new, tile, block, offset, layer), was)
                        found[layer] += bool(was)
        self.assertEqual(found, report["links"])
        self.assertGreater(min(found), 1000)
        # the fault: the original's tables, read by the small disc's numbers, answer for other roads
        tile = min(new.first)
        wrong = sum(1 for offset in layouts[tile][0]
                    if self.tables.lookup(new, tile, 0, offset, 1) != self.tables.lookup(old, tile, 0, offset, 1))
        self.assertGreater(wrong, 100)


if __name__ == "__main__":
    unittest.main()
