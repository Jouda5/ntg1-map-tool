"""Region subsets: block renumbering and member edits (ntg1/subset.py)."""
from __future__ import annotations

import unittest

from struct import unpack_from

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

    def test_everything_kept_changes_nothing(self):
        s = ss.Subset(set(range(16)), self.table)
        for name in ("ED722_LU00_1.xac", "ED722_LU01_2.xac", "ED722_3_3.b", "ED722_4.b", "ED722_3.poi", "ED722.xah"):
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
                         ["ED722.xah", "ED722_3.poi", "ED722_3_3.b", "ED722_3_4.b", "ED722_4.b"])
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


if __name__ == "__main__":
    unittest.main()
