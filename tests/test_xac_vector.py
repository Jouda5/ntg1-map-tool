"""Vector blocks: exact re-encoding, symbolic relayout and building from a graph
(ntg1/xac_vector.py, ntg1/xac_tile.py)."""
from __future__ import annotations

import collections
import unittest

from tests.support import require_iso

from ntg1 import xac_tile as xt
from ntg1 import xac_vector as xv


class RuleTests(unittest.TestCase):
    def test_attribute_entry(self):
        dictionary = [0x00011084, 0x80006070, 0x50008000, 0x80008000]
        self.assertEqual(xt.attribute_entry(0x00011084, dictionary), (0, []))
        self.assertEqual(xt.attribute_entry(0x12346070, dictionary), (1, [0x1234]))
        self.assertEqual(xt.attribute_entry(0x50001234, dictionary), (2, [0x1234]))
        self.assertEqual(xt.attribute_entry(0x01020304, dictionary), (3, [0x0102, 0x0304]))
        with self.assertRaises(Exception):
            xt.attribute_entry(0x00008000, dictionary)

    def test_payload_words(self):
        self.assertEqual(xv.payload_words(cross_block=None, mode=0, dictionary_index=5), [5])
        self.assertEqual(xv.payload_words(cross_block=2, mode=1, dictionary_index=5, tail=[0x0700, 1, 2, 3, 0x40]),
                         [0xD005, 0x8002, 0x8700, 0x8001, 0x8002, 0x8003, 0x0040])
        self.assertEqual(xv.payload_words(cross_block=None, mode=0, shared_distance=12), [0x080C])

    def test_small_graph(self):
        nodes = {"a": (1000, 5000000), "b": (1100, 5000000), "c": (1100, 5000100), "d": (100000, 5000000)}
        links = {1: xt.TileLink(1, "a", "b", 0x020110A4), 2: xt.TileLink(2, "b", "c", 0x020110A4),
                 3: xt.TileLink(3, "c", "a", 0x020110A4), 4: xt.TileLink(4, "b", "d", 0x020110A4)}
        dictionary = [0x020110A4] + [0] * 2046 + [0x80008000]

        class Tables:
            primaryValues = [50] * 512
            auxiliaryValues = [77] * 8
        header = bytes(56)
        payloads, addr = xt.build_blocks(xt.TileInput(nodes, links), [header, header], dictionary, Tables)
        back = xt.read_back(payloads, dictionary)
        self.assertEqual((len(back.points), len(back.edges), back.notes), (4, 4, []))
        self.assertEqual({addr[("L", i)][0] for i in links} | {addr[("N", n)][0] for n in nodes}, {0, 1})
        for p in payloads:
            self.assertEqual(xv.encode_block(xv.parse_block(p)), p)

    def test_no_minor_road_flag_on_a_main_road(self):
        # pair word 0 bit 12, which V19 has only on roads of class 3-6, is not written on a
        # link of class 0-2 (attribute_encode.pair_for_class): the unit avoids such a link
        # far from start and destination (road 11 in Zilina, Dec 25)
        nodes = {"a": (1000, 5000000), "b": (1100, 5000000), "c": (1100, 5000100)}
        links = {1: xt.TileLink(1, "a", "b", 0x400910A2, (0x1400, 0x0080)),
                 2: xt.TileLink(2, "b", "c", 0x420110A4, (0x1000, 0))}
        dictionary = [0x020110A4] + [0] * 2046 + [0x80008000]

        class Tables:
            primaryValues = [50] * 512
            auxiliaryValues = [77] * 8
        payloads, _ = xt.build_blocks(xt.TileInput(nodes, links), [bytes(56)], dictionary, Tables)
        back = xt.read_back(payloads, dictionary)
        got = {e.attributeDecoding["expandedDictionaryWord"] & 7: tuple(w & 0x7FFF for w in e.attributeDecoding["pairWords"])
               for e in back.edges}
        self.assertEqual(got, {2: (0x0400, 0x0080), 4: (0x1000, 0)})

    def test_a_block_over_32_kb_is_laid_out_again_with_less_in_each(self):
        # the sizes that decide the blocks are estimates: when one comes out over the
        # format's 32 KB, the next target is tried (here the first puts all in one block)
        n = 60
        nodes = {(i, j): (1000 + 40 * i, 5000000 + 40 * j) for i in range(n) for j in range(n)}
        links, k = {}, 0
        for i in range(n):
            for j in range(n):
                for other in ((i + 1, j), (i, j + 1)):
                    if other in nodes:
                        k += 1
                        links[k] = xt.TileLink(k, (i, j), other, 0x020110A4)
        dictionary = [0x020110A4] + [0] * 2046 + [0x80008000]

        class Tables:
            primaryValues = [50] * 512
            auxiliaryValues = [77] * 8
        headers = [bytes(56)] * 6
        usual = xt.BLOCK_LESS
        try:
            xt.BLOCK_LESS = (xt.BLOCK_BYTES - 10 ** 9, 0)
            layout = {}
            payloads, addr = xt.build_blocks(xt.TileInput(nodes, links), headers, dictionary, Tables, shrink=True,
                                             layout=layout)
            self.assertGreater(len(payloads), 1)
            self.assertTrue(all(len(p) <= 32768 for p in payloads))
            self.assertEqual(layout["bounds"], [len(payloads)])
            back = xt.read_back(payloads, dictionary)
            self.assertEqual((len(back.points), len(back.edges), back.notes), (len(nodes), len(links), []))
            xt.BLOCK_LESS = usual
            self.assertEqual(xt.build_blocks(xt.TileInput(nodes, links), headers, dictionary, Tables, shrink=True),
                             (payloads, addr))               # as the usual target alone lays it out
            xt.BLOCK_LESS = (xt.BLOCK_BYTES - 10 ** 9,)
            with self.assertRaises(xt.TooMuchData):
                xt.build_blocks(xt.TileInput(nodes, links), headers, dictionary, Tables, shrink=True)
        finally:
            xt.BLOCK_LESS = usual

    def test_a_size_between_two_where_the_tile_has_not_the_blocks_for_the_lower(self):
        # a block over 32 KB at one size, more blocks than a tile may have at the next:
        # the sizes between the two are tried before the tile is given up (France's FR0B)
        n = 60
        nodes = {(i, j): (1000 + 40 * i, 5000000 + 40 * j) for i in range(n) for j in range(n)}
        links, k = {}, 0
        for i in range(n):
            for j in range(n):
                for other in ((i + 1, j), (i, j + 1)):
                    if other in nodes:
                        k += 1
                        links[k] = xt.TileLink(k, (i, j), other, 0x020110A4)
        dictionary = [0x020110A4] + [0] * 2046 + [0x80008000]

        class Tables:
            primaryValues = [50] * 512
            auxiliaryValues = [77] * 8
        headers = [bytes(56)] * xt.MAX_TILE_BLOCKS
        tile = lambda: xt.TileInput(nodes, links)
        whole = sum(xt.build_blocks(tile(), headers, dictionary, Tables, sizes_only=True))
        want = xt.build_blocks(tile(), headers, dictionary, Tables, shrink=True)
        self.assertGreater(len(want[0]), 1)
        usual = xt.BLOCK_LESS, xt.BLOCK_STEP
        try:
            # 2 * BLOCK_BYTES: all in blocks too large; the next size asks for more blocks than a tile has
            xt.BLOCK_LESS = (-xt.BLOCK_BYTES, xt.BLOCK_BYTES - whole // (xt.MAX_TILE_BLOCKS + 6))
            xt.BLOCK_STEP = xt.BLOCK_BYTES          # between the two: BLOCK_BYTES itself
            self.assertEqual(xt.build_blocks(tile(), headers, dictionary, Tables, shrink=True), want)
            xt.BLOCK_STEP = 2 * xt.BLOCK_BYTES      # no size between them: given up, as before
            with self.assertRaises(xt.TooMuchData):
                xt.build_blocks(tile(), headers, dictionary, Tables, shrink=True)
            xt.BLOCK_LESS = (xt.BLOCK_BYTES - whole // (xt.MAX_TILE_BLOCKS + 6),)
            xt.BLOCK_STEP = usual[1]                # too much at the first size: nothing else is tried
            with self.assertRaises(xt.TooMuchData):
                xt.build_blocks(tile(), headers, dictionary, Tables, shrink=True)
        finally:
            xt.BLOCK_LESS, xt.BLOCK_STEP = usual


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        from ntg1.attributes import AttributeDictionary
        from ntg1.costs import CostTables
        cls.disc = disc()
        cls.dictionary = AttributeDictionary.decode(cls.disc).words
        cls.tables = CostTables.decode(cls.disc)

    def raws(self, name):
        m = next(x for x in self.disc.members if x.name == name)
        return m, [self.disc.read(m.offset + s.offset + 20, s.size - 20)
                   for s in self.disc.inspect(m).sections if s.name == "VEKTORBLOCK"]

    def test_exact_and_relayout(self):
        for name, level in (("ED722_MO00_1.xac", 1), ("ED722_MO00_2.xac", 2)):
            _, raws = self.raws(name)
            for raw in raws:
                self.assertEqual(xv.encode_block(xv.parse_block(raw)), raw)
            blocks, nodes, links, origins = xv.tile_graph(raws, self.dictionary, level)
            self.assertEqual(xv.layout_blocks(blocks, nodes, links, origins), raws)
            for b in blocks:                         # boxes and bounds follow the rule
                b.boxes, b.bounds = [], None
            self.assertEqual(xv.layout_blocks(blocks, nodes, links, origins), raws)

    def test_build_monaco_from_its_graph(self):
        from ntg1.geometry import GeometryDecoder
        from ntg1 import local_records as lr
        m, raws = self.raws("ED722_MO00_1.xac")
        g = GeometryDecoder.decode(self.disc, m)
        links = {}
        for e in g.edges:
            ad = e.attributeDecoding
            links[e.recordOffset] = xt.TileLink(e.recordOffset, e.from_, e.to, ad["expandedDictionaryWord"],
                                                tuple(ad["pairWords"] or ()), tuple(ad["listWords"] or ()))
        position = {p.recordOffset: i for i, p in enumerate(g.points)}
        border = {}
        for b in g.boundaryNodes:
            words = [0]
            for k, slot in enumerate(b.slots):
                words += [slot.blockID, slot.nodeByteOffset | (0x8000 if k < 3 else 0)]
            border[position[b.recordOffset]] = words
        tile = xt.TileInput({i: (p.x, p.y) for i, p in enumerate(g.points)}, links, border)
        headers = [r[:56] for r in raws]
        layout = {}
        payloads, _ = xt.build_blocks(tile, headers, self.dictionary, self.tables, layout=layout)
        # the sizes alone (the check before a group's layout) are the layout's
        self.assertEqual(xt.build_blocks(tile, headers, self.dictionary, self.tables, sizes_only=True),
                         layout["sizes"])
        back = xt.read_back(payloads, self.dictionary)
        self.assertEqual(back.notes, [])

        def key(d, e):
            return ((d.points[e.from_].x, d.points[e.from_].y), (d.points[e.to].x, d.points[e.to].y),
                    e.attributeDecoding["expandedDictionaryWord"])
        self.assertEqual(collections.Counter(key(back, e) for e in back.edges),
                         collections.Counter(key(g, e) for e in g.edges))
        self.assertEqual(len(back.boundaryNodes), 53)
        res = lr.compare(back, self.tables)
        self.assertEqual(res["wide_both"], res["wide_disc"])
        self.assertEqual(res["wide_generated"], res["wide_disc"])
        self.assertEqual(res["short_both"], res["short_disc"])
        self.assertEqual(res["short_generated"], res["short_disc"])
        self.assertEqual(res["short_code_equal"], res["short_disc"])


if __name__ == "__main__":
    unittest.main()
