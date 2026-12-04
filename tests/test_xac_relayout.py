"""Relayout of a detailed tile with all references (ntg1/xac_relayout.py, ntg1/xac_refs.py)."""
from __future__ import annotations

import unittest

from tests.support import require_iso

from ntg1 import xac_refs


class RuleTests(unittest.TestCase):
    def test_house_chain_element(self):
        # one-byte delta, two-byte delta, absolute, and widening when a delta does not fit
        self.assertEqual(xac_refs._chain_element(1, False, (0, 100), 0, 103), bytes([0x13]))
        self.assertEqual(xac_refs._chain_element(1, True, (0, 100), 0, 300), bytes([0xA0 | 0x10, 0xC8]))
        self.assertEqual(xac_refs._chain_element(3, False, (0, 100), 1, 300), bytes([0x41, 0x2C, 1]))
        self.assertEqual(xac_refs._chain_element(2, False, (0, 100), 0, 99), bytes([0x2F, 0xFF]))
        self.assertEqual(xac_refs._chain_element(1, False, None, 2, 99), bytes([0x40, 99, 2]))


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def test_house_numbers_identity(self):
        m = next(x for x in self.disc.members if x.name == "ED722_MO00_1.xac")
        s = next(s for s in self.disc.inspect(m).sections if s.name == "HAUSNUMMERN")
        raw = self.disc.read(m.offset + s.offset, s.size)
        self.assertEqual(xac_refs.remap_house_numbers(raw, {}), raw)

    def test_global_pois_widen_a_reference_that_no_longer_fits(self):
        """A global POI's new link can lie further into its block than the reference's
        offset width holds (Czechia, CZ0F): the reference widens, the record and the
        tables follow, everything else decodes the same; without changes, same bytes."""
        from ntg1.pois import PoiDecoder

        def refs(payload):
            out = []
            for p in PoiDecoder.decode(payload, global_references=True):
                out += [(r["linkPrefix"], r["linkOffset"]) for r in [p] + list((p["referenceExtension"] or {}).get("references", []))]
            return out

        def rest(payload):
            return [{k: v for k, v in p.items() if not k.startswith(("link", "extension", "referenceExtension"))}
                    for p in PoiDecoder.decode(payload, global_references=True)]
        for name in ("ED722_0.poi", "ED722_12.poi"):
            m = next(x for x in self.disc.members if x.name == name)
            payload = self.disc.read(m.offset, m.size)[20:]
            self.assertEqual(xac_refs.rewrite_global_pois(payload, {}), payload)
            count = len(xac_refs._poi_reference_positions(payload, True))
            ch = {k: (70000 + k, 300 + 2 * k % 5000) for k in range(0, count, 7)}
            new = xac_refs.rewrite_global_pois(payload, ch)
            self.assertGreater(len(new), len(payload))
            self.assertEqual(len(new) % 4, 0)
            old = refs(payload)
            self.assertEqual(refs(new), [ch.get(k, r) for k, r in enumerate(old)])
            self.assertEqual(rest(new), rest(payload))
            self.assertEqual(xac_refs.rewrite_global_pois(new, {}), new)

    def test_monaco_relayout_keeps_every_reference(self):
        from ntg1 import xac_relayout as xr
        members = ["ED722_0.poi"]
        before = xr.resolved(self.disc, "ED722_MO00", members)
        new = xr.relayout_members(self.disc, "ED722_MO00", extra_members=members)
        self.assertEqual(set(new), {"ED722_MO00_1.xac", "ED722_MO00_2.xac", "ED722_FR9E_1.xac",
                                    "ED722_FR9E_2.xac", "ED722_0.poi", "ED722.xah"})
        after = xr.resolved(xr.overlay(self.disc, new), "ED722_MO00", members)
        self.assertEqual(set(before), set(after))
        for key in before:
            self.assertEqual(before[key], after[key], key)
        # the roads really moved
        old = self.disc.read(next(m for m in self.disc.members if m.name == "ED722_MO00_1.xac").offset, 2000)
        self.assertNotEqual(new["ED722_MO00_1.xac"][712:2000], old[712:2000])
        self.assertEqual(len(before["border ED722_FR9E_1.xac"]), 53)
        self.assertEqual(len(before["global ED722_0.poi"]), 6)


if __name__ == "__main__":
    unittest.main()
