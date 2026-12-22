"""How a POI record writes its numbers, as V19 does and as its software reads them (xac_refs, poi_table, subset)."""
import unittest
from struct import unpack_from

from ntg1 import name_order as no, poi_table as pt, tile_split, xac_refs
from ntg1.core import InvalidError
from ntg1.pois import PoiDecoder
from tests.support import require_iso


def as_read(raw: bytes) -> int:
    """A block's number or an offset as the software reads it: the first byte's sign extended, sixteen bits kept."""
    return int.from_bytes(raw, "big", signed=True) & 0xFFFF


class WidthTests(unittest.TestCase):
    def test_top_bit_clear(self):
        self.assertEqual([xac_refs._width(v, 4) for v in (0, 127, 128, 255, 256, 0x7FFF, 0x8000, 0x7FFFFF, 0x800000)],
                         [1, 1, 2, 2, 2, 2, 3, 3, 4])
        with self.assertRaises(InvalidError):
            xac_refs._width(0x8000, 2)


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def section(self, member, name):
        m = next(x for x in self.disc.members if x.name == member)
        s = next(s for s in self.disc.inspect(m).sections if s.name == name)
        return self.disc.read(m.offset + s.offset + 20, s.size - 20)

    def test_links_and_towns(self):
        po = self.section("ED722_MO00_1.xac", "LOCAL POIS")
        old = PoiDecoder.decode(po)
        bare = [p["linkBlock"] == p["linkOffset"] == 0 for p in old]
        self.assertTrue(any(bare))
        for offset, town in ((126, 127), (128, 128), (168, 231), (254, 255), (300, 256)):
            new = xac_refs.rebuild_pois(po, lambda i, k, b, o: (b, offset), lambda c: town)
            for p, pw, ow in xac_refs._poi_reference_positions(new, False):
                self.assertIn(as_read(new[p + pw:p + pw + ow]), (offset, 0))
            for p, was, none in zip(PoiDecoder.decode(new), old, bare):
                self.assertEqual((p["linkOffset"], p["recordExtra"]), (0, 6) if none else (offset, was["recordExtra"]))
                self.assertEqual(p["cityNameID"], town)
                self.assertEqual(p["linkFlags"] & 1, town > 127)
                self.assertEqual(p["linkFlags"] >> 4 & 1, not none and offset > 127)

    def test_reuse(self):
        """A name written again takes at most 31 characters of the one before it."""
        m = next(x for x in self.disc.members if x.name == "ED722_LT09_1.xac")
        po = self.section(m.name, "LOCAL POIS")
        records, classes, _ = tile_split._names_of(self.disc.read(m.offset, m.size))
        pois = pt.read(po)
        keep = [i for i in range(len(pois)) if i % 3]
        new = pt.select(po, keep, no.place_above(records, classes), encode_all=True)
        count, at = unpack_from(">I", new, 4)[0], unpack_from(">I", new, 16)[0]
        self.assertEqual(max(w & 255 for w in unpack_from(">%dH" % count, new, at - 20)), pt.REUSE)
        self.assertEqual([p["name"] for p in PoiDecoder.decode(new)], [PoiDecoder.decode(po)[i]["name"] for i in keep])

    def test_global_blocks(self):
        """Blocks renumbered to 128 and more: a one-byte number grows, that of a left-out block stays all ones."""
        from ntg1 import subset as ss
        m = next(x for x in self.disc.members if x.name == "ED722_6.poi")
        raw = self.disc.read(m.offset, m.size)

        def refs(member):
            po = member[20:]
            return [(po[p:p + pw], po[p + pw:p + pw + ow]) for p, pw, ow in xac_refs._poi_reference_positions(po, True)]
        old = [as_read(b) for b, _ in refs(raw)]
        small = sorted({b for (x, _), b in zip(refs(raw), old) if len(x) == 1})
        bmap = {b: b + 200 if b in small[1:] else b for b in old if b != small[0]}
        new, lost = ss.patch_global_pois(raw, bmap)
        self.assertEqual(lost, old.count(small[0]))
        self.assertEqual([as_read(b) for b, _ in refs(new)], [bmap.get(b, 0xFFFF) for b in old])
        self.assertEqual([as_read(o) for _, o in refs(new)], [as_read(o) for _, o in refs(raw)])


if __name__ == "__main__":
    unittest.main()
