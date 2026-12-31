"""Region subsets: block renumbering and member edits (ntg1/subset.py)."""
from __future__ import annotations

import unittest

from struct import pack, unpack_from
from typing import Optional

from tests import support
from tests.support import require_iso

from ntg1 import subset as ss


def _patch_block_reference(payload: bytes, bmap: dict, outside: Optional[int] = None) -> bytes:
    """``subset.patch_block`` as first written: the block parsed and encoded again.
    A VEKTORBLOCK payload (without frame) with its own and its tile's first block number
    and every border tail slot renumbered; slots naming a removed block become empty, or
    with ``outside`` name that block number (``OUTSIDE``, ``kept_members``)."""
    from ntg1 import xac_vector as xv
    from ntg1.core import demand
    from struct import pack_into
    out = bytearray(payload)
    own, first = unpack_from(">HH", payload, 32)
    pack_into(">HH", out, 32, bmap[own], bmap[first])
    origin = unpack_from(">2i", payload, 20)
    blk = xv.parse_block(bytes(out))
    changed = False
    for g in blk.groups:
        for rn in g.nodes:
            f = xv.node_fields(rn.words, origin)
            if not f.tail:
                continue
            tail = list(f.tail)
            demand(len(tail) == 9 and tail[0] == 0, "Unsupported border tail")
            for k in range(4):
                bid, word = tail[1 + 2 * k], tail[2 + 2 * k]
                if bid == 0 and word & 0x7FFF == 0:
                    continue                                    # empty slot
                if bid in bmap:
                    tail[1 + 2 * k] = bmap[bid]
                elif outside is not None:
                    tail[1 + 2 * k] = outside
                else:
                    tail[1 + 2 * k], tail[2 + 2 * k] = 0, (0x8000 if k < 3 else 0)
            if tail != f.tail:
                f.tail = tail
                rn.words = xv.node_words(f, origin)
                changed = True
    if not changed:
        return bytes(out)
    new = xv.encode_block(blk)
    demand(len(new) == len(payload), "Renumbered block changed size")
    return new


class RuleTests(unittest.TestCase):
    def test_renumbering(self):
        table = ss.TileTable(["AA00", "BB00", "CC00"],
                             {(0, 1): (3, 0), (0, 2): (1, 3), (0, 3): (0, 4), (0, 4): (0, 4),
                              (1, 1): (2, 4), (1, 2): (1, 6), (1, 3): (1, 7), (1, 4): (1, 8),
                              (2, 1): (1, 9), (2, 2): (1, 10), (2, 3): (0, 11), (2, 4): (0, 11)},
                             {0: 0, 1: 1, 2: 0})
        rows, bmap = ss.renumbering(table, {0, 2})
        self.assertEqual(bmap, {0: 0, 1: 1, 2: 2, 3: 3, 9: 4, 10: 5})
        self.assertEqual([rows[(1, lv)] for lv in (1, 2, 3, 4)], [(0, 4)] * 4)   # removed: next number
        self.assertEqual(rows[(0, 3)], (0, 4))
        self.assertEqual(rows[(2, 4)], (0, 6))

    def test_a_slot_towards_a_left_out_tile(self):
        """On the working view of ``kept_members`` such a slot names ``OUTSIDE``; the final
        renumbering empties it, and a renumbering twice leaves an empty slot empty."""
        from ntg1 import xac_vector as xv
        disc = support.disc()
        m = next(m for m in disc.members if m.name == "ED722_LU01_1.xac")
        raw = disc.read(m.offset, m.size)
        name, at, size = next(x for x in ss._sections_of(raw) if x[0] == "VEKTORBLOCK")
        payload = raw[at + 20:at + size]
        own = unpack_from(">HH", payload, 32)
        bmap = {b: b for b in own}                  # only the block itself is kept

        def slots(p):
            origin = unpack_from(">2i", p, 20)
            return [(f.tail[1 + 2 * k], f.tail[2 + 2 * k]) for g in xv.parse_block(p).groups for rn in g.nodes
                    for f in [xv.node_fields(rn.words, origin)] if f.tail for k in range(4)]
        before = slots(payload)
        marked = slots(ss.patch_block(payload, bmap, ss.OUTSIDE))
        emptied = slots(ss.patch_block(ss.patch_block(payload, bmap, ss.OUTSIDE), bmap))
        for (b, w), (mb, mw), (eb, ew) in zip(before, marked, emptied):
            if b == 0 and w & 0x7FFF == 0 or b in bmap:
                self.assertEqual((mb, mw), (b, w))
            else:
                self.assertEqual((mb, mw), (ss.OUTSIDE, w))
                self.assertEqual(eb, 0)
                self.assertEqual(ew & 0x7FFF, 0)
        self.assertTrue(any(mb == ss.OUTSIDE for mb, _ in marked))

    def test_patch_in_place_is_the_reference(self):
        """Every vector block of a region's tiles and containers, renumbered with a shuffled
        map that also leaves blocks out, gives the bytes of the first version."""
        import random
        disc = support.disc()
        payloads = []
        for m in disc.members:
            if m.name.startswith(("ED722_LU", "ED722_BE")) and m.name.endswith(".xac") or m.name == "ED722_1_3.b":
                raw = disc.read(m.offset, m.size)
                payloads += [raw[at + 20:at + size] for name, at, size in ss._sections_of(raw) if name == "VEKTORBLOCK"]
        self.assertGreater(len(payloads), 300)
        ids = sorted({unpack_from(">H", p, 32)[0] for p in payloads} | {unpack_from(">H", p, 34)[0] for p in payloads})
        rng = random.Random(7)
        for keep in (1.0, 0.7):
            pool = list(range(1, 60000))
            rng.shuffle(pool)
            bmap = {b: n for b, n in zip(ids, pool)}
            bmap.update({b: rng.randrange(1, 60000) for b in range(1, 40000) if b not in bmap and rng.random() < keep})
            for outside in (None, ss.OUTSIDE):
                changed = 0
                for p in payloads:
                    new = ss.patch_block(p, bmap, outside)
                    self.assertEqual(new, _patch_block_reference(p, bmap, outside))
                    changed += new[36:] != p[36:]
                self.assertGreater(changed, 100)

    def test_a_kept_tiles_neighbours_are_kept_tiles(self):
        """NACHBARN on a subset: tile 1 (kept) loses its neighbour 3 (left out), whose own row is empty; the
        unit loads level 2 of every tile in the row of a trip's first tile, and a file that is not on the disc
        ends the search ("file 'ED722_BG00_2.xac' not found on disc", Serres on a disc of Greece alone)."""
        from ntg1.tile_split import neighbour_rows, neighbours_section
        frame = b"NACHBARN".ljust(16) + pack(">I", 4) + bytes.fromhex("00010000")
        section = neighbours_section(frame, {0: [], 1: [2, 3], 2: [1], 3: [1, 4], 4: [3]})
        self.assertEqual(neighbour_rows(ss.patch_neighbours(section, {0, 1, 2})),
                         {0: [], 1: [2], 2: [1], 3: [], 4: []})
        self.assertIs(ss.patch_neighbours(section, {0, 1, 2, 3, 4}), section)      # nothing left out: the same bytes
        table = ss.TileTable(["T%03d" % i for i in range(5)], {}, {0: 7, 1: 7, 2: 7})   # region 7 alone is there
        self.assertEqual(ss.neighbours_left_out(section, table), 1)                # tile 1 names tile 3
        self.assertEqual(ss.neighbours_left_out(ss.patch_neighbours(section, {0, 1, 2}), table), 0)
        table.region.update({3: 8, 4: 8})
        self.assertEqual((ss.neighbours_left_out(section, table), ss.neighbours_left_out(section, table, {7})), (0, 1))

    def test_the_cells_of_left_out_tiles_are_no_tiles_cells(self):
        """ED722.ras on a subset: the unit loads level 1 of every tile around a position, so a cell of a tile
        that is not on the disc is a cell no tile owns ("file 'ED722_BG00_1.xac' not found on disc", and no
        start or destination within a kilometre of Bulgaria on a disc of Greece alone)."""
        cells = [1, 2, 3, ss.NO_TILE, 3, 1, 4, 2]
        raw = b"DB RASTERINFOS".ljust(ss.RASTER_CELLS_AT, b"\0") + pack(">8H", *cells)
        new = ss.patch_raster(raw, {1, 2})
        self.assertEqual(new[:ss.RASTER_CELLS_AT], raw[:ss.RASTER_CELLS_AT])
        self.assertEqual(list(unpack_from(">8H", new, ss.RASTER_CELLS_AT)),
                         [1, 2, ss.NO_TILE, ss.NO_TILE, ss.NO_TILE, 1, ss.NO_TILE, 2])
        self.assertIs(ss.patch_raster(raw, {1, 2, 3, 4}), raw)                     # nothing left out: the same bytes
        table = ss.TileTable(["T%03d" % i for i in range(5)], {}, {1: 7, 2: 7})
        self.assertEqual((ss.raster_cells_left_out(raw, table), ss.raster_cells_left_out(new, table)), (3, 0))
        # a working view (``outside``) keeps the raster and the neighbour table: the build still knows the tiles beyond
        rows = {(t, lv): (int(lv == 1), t) for t in range(5) for lv in (1, 2, 3, 4)}
        table = ss.TileTable(["T%03d" % i for i in range(5)], rows, {0: 7, 1: 7, 2: 7, 3: 8, 4: 8})
        self.assertIs(ss.Subset({7}, table, outside=ss.OUTSIDE).rewrite(ss.RASTER, raw), raw)
        self.assertEqual(ss.Subset({7}, table).rewrite(ss.RASTER, raw), ss.patch_raster(raw, {0, 1, 2}))

    def test_renumbering_with_added_blocks(self):
        table = ss.TileTable(["AA00", "BB00"],
                             {(0, 1): (2, 0), (0, 2): (1, 2), (0, 3): (0, 3), (0, 4): (0, 3),
                              (1, 1): (2, 3), (1, 2): (1, 5), (1, 3): (1, 6), (1, 4): (0, 7)},
                             {0: 0, 1: 0})
        self.assertEqual(ss.spare_blocks(table)[:2], [7, 8])
        self.assertEqual(ss.spare_blocks(table)[-1], 0xFFFD)                # 0xFFFE: OUTSIDE, 0xFFFF: no block
        rows, bmap = ss.renumbering(table, {0, 1}, {(0, 1): [7, 8]})     # tile 0 grew by two
        self.assertEqual(bmap, {0: 0, 1: 1, 7: 2, 8: 3, 2: 4, 3: 5, 4: 6, 5: 7, 6: 8})
        self.assertEqual(rows[(0, 1)], (4, 0))
        self.assertEqual([rows[(1, lv)] for lv in (1, 2, 3, 4)], [(2, 5), (1, 7), (1, 8), (0, 9)])
        # the same from a table read from a working view, whose rows count the added blocks
        with_rows = lambda more: dict(list(table.rows.items()) + list(more.items()))
        view = ss.TileTable(table.codes, with_rows({(0, 1): (4, 0)}), table.region)
        self.assertEqual(ss.renumbering(view, {0, 1}, {(0, 1): [7, 8]}, counted=True), (rows, bmap))
        # ... and may count fewer blocks than before (a half of a split tile) or hold a new tile
        view = ss.TileTable(["AA00", "BB00", "ZZ00"], with_rows({(1, 1): (1, 3), (2, 1): (2, 20), (2, 2): (1, 22),
                                                                 (2, 3): (0, 0), (2, 4): (0, 0)}), {0: 0, 1: 0, 2: 0})
        rows2, bmap2 = ss.renumbering(view, {0, 1, 2}, counted=True)
        self.assertEqual(bmap2, {0: 0, 1: 1, 2: 2, 3: 3, 5: 4, 6: 5, 20: 6, 21: 7, 22: 8})
        self.assertEqual((rows2[(1, 1)], rows2[(2, 1)], rows2[(2, 2)]), ((1, 3), (2, 6), (1, 8)))
        from ntg1.core import InvalidError
        with self.assertRaises(InvalidError):
            ss.renumbering(table, {0, 1}, {(0, 1): [5]})                 # a number in use
        with self.assertRaises(InvalidError):
            ss.renumbering(table, {0}, {(1, 1): [7]})                    # a tile that is left out


def _l4_section(keys, lists, pad: int = 0, lists_at: Optional[int] = None) -> bytes:
    """A hand-made framed ``L4 LOAD TABLE`` section (no bytes from a disc)."""
    from struct import pack
    n = len(keys)
    lists_at = lists_at or (ss.L4_KEYS_AT + 2 * n + 3) // 4 * 4
    head = pack(">HHIII", 1, 0, n, ss.L4_KEYS_AT, lists_at) + pack(">%dH" % n, *keys)
    head += bytes(lists_at - 20 - len(head))
    body = b"".join(pack(">%dH" % (len(l) + 1), *l, 0xFFFF) for l in lists) + bytes(pad)
    payload = head + body
    return b"L4 LOAD TABLE   " + pack(">I", len(payload)) + payload


class L4LoadTableTests(unittest.TestCase):
    """``L4 LOAD TABLE`` on a synthetic section: 3 keys, 6 lists in firmware order
    (0,0) (1,1) (1,0) (2,2) (2,1) (2,0)."""
    KEYS = [86, 1, 103]
    LISTS = [[4, 6, 14], [14], [6, 14], [6], [], [2, 6, 15]]

    def test_pair_order(self):
        self.assertEqual([ss.l4_list_index(i, j) for i in range(3) for j in range(i, -1, -1)], list(range(6)))
        self.assertEqual(ss.l4_list_index(0, 2), ss.l4_list_index(2, 0))
        self.assertEqual(ss.l4_list_index(48, 0), 1224)

    def test_round_trip(self):
        sec = _l4_section(self.KEYS, self.LISTS)
        self.assertEqual(sec[20:36], bytes.fromhex("0001 0000 00000003 00000024 0000002c".replace(" ", "")))
        self.assertEqual(ss.l4_load_table(sec), (self.KEYS, self.LISTS))
        self.assertEqual(ss.compact_l4_load_table(sec, range(16)), sec)
        self.assertEqual(ss.compact_l4_load_table(sec, {2, 4, 6, 14, 15}), sec)     # every region named

    def test_filtering(self):
        sec = _l4_section(self.KEYS, self.LISTS)
        new = ss.compact_l4_load_table(sec, {6})
        self.assertEqual(len(new), len(sec))
        self.assertEqual(new[:44], sec[:44])                                       # frame, header, keys
        self.assertEqual(ss.l4_load_table(new), (self.KEYS, [[6], [], [6], [6], [], [6]]))
        self.assertEqual(new[44:64], bytes.fromhex("0006ffff ffff 0006ffff 0006ffff ffff 0006ffff".replace(" ", "")))
        self.assertEqual(new[64:], bytes(len(sec) - 64))                           # the rest zeros
        self.assertEqual(ss.compact_l4_load_table(new, {6}), new)                  # again: no change
        order = ss.compact_l4_load_table(_l4_section([1], [[14, 2, 6]]), {6, 14})
        self.assertEqual(ss.l4_load_table(order)[1], [[14, 6]])                    # order kept

    def test_empty_lists(self):
        sec = _l4_section(self.KEYS, self.LISTS)
        new = ss.compact_l4_load_table(sec, set())
        self.assertEqual(ss.l4_load_table(new)[1], [[]] * 6)
        self.assertEqual(new[44:56], b"\xff" * 12)
        self.assertEqual(new[56:], bytes(len(sec) - 56))
        self.assertEqual(len(new), len(sec))

    def test_absent_region_count(self):
        sec = _l4_section(self.KEYS, self.LISTS)
        self.assertEqual(ss.l4_absent_region_lists(sec, range(16)), 0)
        self.assertEqual(ss.l4_absent_region_lists(sec, {6}), 4)
        self.assertEqual(ss.l4_absent_region_lists(sec, {6, 14}), 2)
        self.assertEqual(ss.l4_absent_region_lists(sec, set()), 5)
        self.assertEqual(ss.l4_absent_region_lists(ss.compact_l4_load_table(sec, {6}), {6}), 0)

    def test_malformed_input_is_refused(self):
        from struct import pack_into
        from ntg1.core import InvalidError
        good = _l4_section(self.KEYS, self.LISTS)

        def changed(at, fmt, value):
            b = bytearray(good)
            pack_into(fmt, b, at, value)
            return bytes(b)
        bad = {
            "name": b"L4 LOAD TABLX   " + good[16:],
            "frame size": changed(16, ">I", len(good) - 18),
            "header": changed(20, ">H", 2),
            "count": changed(24, ">I", 4),                      # 10 lists wanted, 6 there
            "keys offset": changed(28, ">I", 38),
            "lists offset": changed(32, ">I", 40),              # inside the keys
            "region": changed(44, ">H", 16),
            "terminator": good[:-2],                            # the last list runs off the end
            "trailing data": _l4_section(self.KEYS, self.LISTS + [[6]]),
            "padding": changed(42, ">H", 7),
        }
        for what, sec in bad.items():
            with self.subTest(what):
                with self.assertRaises(InvalidError):
                    ss.compact_l4_load_table(sec, {6})
        with self.assertRaises(InvalidError):
            ss.compact_l4_load_table(good, {6}, count=49)        # the discs have 49 keys
        self.assertEqual(len(ss.compact_l4_load_table(_l4_section(self.KEYS, self.LISTS, pad=8), {6})), len(good) + 8)


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()
        cls.table = ss.tile_table(cls.disc)
        cls.members = {m.name: m for m in cls.disc.members}

    def raw(self, name):
        m = self.members[name]
        return self.disc.read(m.offset, m.size)

    def test_regions(self):
        self.assertEqual((len(self.table.codes), self.table.total), (2905, 64729))
        r = ss.regions(self.disc, self.table)
        self.assertEqual(len(r), 16)
        self.assertEqual(dict(r[3]["countries"]), {"LU": 3})
        self.assertEqual(dict(r[0]["countries"]), {"FR": 502, "MO": 1, "AN": 1})

    def test_l4_load_table(self):
        """Compacting the disc's table for one region, read back with the counts."""
        raw = self.raw("ED722.xah")
        name, at, size = next(x for x in ss._sections_of(raw) if x[0] == ss.L4_TABLE)
        sec = raw[at:at + size]
        keys, lists = ss.l4_load_table(sec, ss.L4_KEYS)
        self.assertEqual(len(lists), 1225)
        self.assertEqual(ss.compact_l4_load_table(sec, range(16)), sec)
        new = ss.compact_l4_load_table(sec, {6})
        self.assertEqual(len(new), len(sec))
        self.assertEqual(ss.l4_load_table(new)[1], [[r for r in l if r == 6] for l in lists])
        self.assertGreater(ss.l4_absent_region_lists(sec, {6}), 0)
        self.assertEqual(ss.l4_absent_region_lists(new, {6}), 0)

    def test_everything_kept_changes_nothing(self):
        s = ss.Subset(set(range(16)), self.table)
        for name in ("ED722_LU00_1.xac", "ED722_LU01_2.xac", "ED722_3_3.b", "ED722_4.b", "ED722_3.poi", "ED722.xah",
                     "ED722.ras"):
            self.assertEqual(s.rewrite(name, self.raw(name)), self.raw(name), name)

    def test_a_global_poi_reference_widens_when_its_block_does_not_fit(self):
        """Region 6 has five one-byte references into Albania's first blocks; renumbered
        past 255 (its tiles from OSM have 20-30 blocks each) they take a byte more."""
        from struct import unpack_from
        from ntg1.xac_refs import _poi_reference_positions
        raw = self.raw("ED722_6.poi")

        def refs(member):
            out = []
            for name, at, size in ss._sections_of(member):
                if name == "GLOBAL POIS":
                    payload = member[at + 20:at + size]
                    self.assertEqual(unpack_from(">I", member, at + 16)[0], len(payload))
                    out += [(int.from_bytes(payload[p:p + pw], "big"), int.from_bytes(payload[p + pw:p + pw + ow], "big"), pw)
                            for p, pw, ow in _poi_reference_positions(payload, True)]
            return out
        old = refs(raw)
        self.assertEqual(sum(1 for _, _, pw in old if pw == 1), 5)
        bmap = {b: b + 300 for b, _, _ in old}
        new, lost = ss.patch_global_pois(raw, bmap)
        self.assertEqual(lost, 0)
        self.assertGreaterEqual(len(new), len(raw) + 5)        # 5 bytes, the block table's alignment
        self.assertEqual([(b, o) for b, o, _ in refs(new)], [(b + 300, o) for b, o, _ in old])
        # a renumbering that fits patches in place, byte for byte the same size
        same, _ = ss.patch_global_pois(raw, {b: b for b, _, _ in old})
        self.assertEqual(same, raw)

    def test_luxembourg_alone(self):
        from ntg1 import xac_relayout as xr
        s = ss.Subset({3}, self.table)
        rewrite, remove = s.member_plan(self.disc)
        self.assertEqual(sorted(n for n in rewrite if not n.endswith(".xac")),
                         ["ED722.ras", "ED722.xah", "ED722_3.poi", "ED722_3_3.b", "ED722_3_4.b", "ED722_4.b"])
        self.assertIn("ED722_BE0W_1.xac", remove)
        self.assertIn("ED722_0_3.v", remove)
        empty = ss.empty_unit_names(self.raw("ED722_4.b"))
        new = {n: s.rewrite(n, self.raw(n), empty) for n in rewrite}
        self.assertEqual(ss.patch_global_pois(self.raw("ED722_3.poi"), s.bmap)[1], 0)
        view = xr.overlay(self.disc, new)
        table = ss.tile_table(view)
        self.assertEqual(table.total, 63)
        res = ss.check(view, sorted(s.keep), table)
        self.assertEqual(res["blocks"], 63)
        self.assertGreater(res["slots"], 1000)          # every slot inside Luxembourg resolves
        self.assertGreater(res["empty slots"], 2000)    # slots into Belgium, France, Germany cut
        # L4 LOAD TABLE names only region 3 (the view still lists the other regions' members,
        # so the regions on the disc are given)
        self.assertEqual(ss.check(view, [], table, regions={3})["l4_absent_region_lists"], 0)
        self.assertGreater(ss.check(self.disc, [], self.table, regions={3})["l4_absent_region_lists"], 0)
        self.assertEqual(ss.check(self.disc, [], self.table)["l4_absent_region_lists"], 0)
        # NACHBARN: Luxembourg's tiles name each other and no tile of Belgium, France or Germany any more
        from ntg1.tile_split import neighbour_rows
        rows = {}
        for which, raw in (("old", self.raw("ED722.xah")), ("new", new["ED722.xah"])):
            rows[which] = neighbour_rows(next(raw[at:at + size] for n, at, size in ss._sections_of(raw) if n == "NACHBARN"))
        lu = sorted(s.keep)
        self.assertTrue(any(n not in s.keep for t in lu for n in rows["old"][t]))
        self.assertEqual({t: rows["new"][t] for t in lu}, {t: [n for n in rows["old"][t] if n in s.keep] for t in lu})
        self.assertTrue(any(rows["new"][t] for t in lu))
        self.assertFalse(any(ns for t, ns in rows["new"].items() if t not in s.keep))
        self.assertEqual(ss.check(view, [], table, regions={3})["neighbours_left_out"], 0)
        # ED722.ras: the cells of Luxembourg's three tiles and no others
        from ntg1 import tile_add
        (x0, y0, cols, rows_, cell), _ = tile_add.db_raster(new["ED722.ras"])
        self.assertEqual(len(new["ED722.ras"]), len(self.raw("ED722.ras")))
        self.assertEqual(ss.check(view, [], table, regions={3}, raster=True)["raster_cells_left_out"], 0)
        self.assertGreater(ss.check(self.disc, [], self.table, regions={3}, raster=True)["raster_cells_left_out"], 5000000)
        owned = set(unpack_from(">%dH" % (cols * rows_), new["ED722.ras"], ss.RASTER_CELLS_AT))
        self.assertEqual(owned, s.keep | {ss.NO_TILE})
        self.assertGreater(ss.check(self.disc, [], self.table, regions={3})["neighbours_left_out"], 0)
        self.assertEqual(ss.check(self.disc, [], self.table)["neighbours_left_out"], 0)


if __name__ == "__main__":
    unittest.main()
