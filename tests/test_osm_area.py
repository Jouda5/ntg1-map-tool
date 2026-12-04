"""Adding OSM data around one place: clipped OSM reads (ntg1/osm_pbf.py), map labels
without accents (ntg1/gdb_generate.py) and one new street in destination entry
(ntg1/lit_street.py)."""
from __future__ import annotations

import os
import unittest

from tests.support import require_iso

LUX = os.path.expanduser("~/.cache/ntg1/osm/luxembourg-latest.osm.pbf")


class OsmClipTests(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(LUX), "Luxembourg OSM extract not downloaded")
    def test_box_read_equals_clipped_full_read(self):
        from ntg1 import osm_pbf
        box = (6.10, 49.59, 6.14, 49.62)
        roads = lambda t: "highway" in t
        part = osm_pbf.read_osm_box(LUX, box, ways=roads)
        full = osm_pbf.read_osm(LUX, ways=roads)
        clipped = osm_pbf.clip(full, box)
        self.assertGreater(len(part.ways), 1000)
        self.assertEqual(set(part.ways), set(clipped.ways))
        self.assertTrue(all(n in part.nodes for _, refs in part.ways.values() for n in refs))

    def test_split_equals_one_clip_per_box(self):
        from ntg1.osm_pbf import OsmData, clip, split
        osm = OsmData()
        for i in range(40):                      # a grid of nodes 0.1 degrees apart
            osm.nodes[i] = (5.0 + 0.1 * (i % 8), 49.0 + 0.1 * (i // 8))
        osm.nodes[99] = (9.0, 9.0)                 # far away, in a relation only
        osm.ways = {1: ({"highway": "primary"}, [0, 1, 2, 3, 4, 5, 6, 7]), 2: ({}, [8, 16, 24, 32]),
                    3: ({}, [39, 38]), 4: ({}, [10, 11]), 5: ({}, [7, 15])}
        osm.relations = {7: ({"type": "restriction"}, [("way", 3, "from"), ("node", 99, "via")]),
                         8: ({}, [("node", 20, "via")])}
        osm.node_tags = {20: {"addr:housenumber": "1"}, 39: {"addr:housenumber": "2"}}
        boxes = {"west": (4.95, 48.95, 5.25, 49.45), "east": (5.45, 49.25, 5.75, 49.45), "none": (0, 0, 1, 1)}
        parts = split(osm, boxes)
        for key, box in boxes.items():
            one = clip(osm, box)
            for kind in ("ways", "relations", "node_tags"):
                self.assertEqual(list(getattr(parts[key], kind).items()), list(getattr(one, kind).items()))
            self.assertEqual(parts[key].nodes, one.nodes)
            self.assertEqual(list(parts[key].nodes), [n for n in osm.nodes if n in one.nodes])
        self.assertEqual(list(parts["east"].relations), [7])
        self.assertIn(99, parts["east"].nodes)
        self.assertEqual(parts["none"].ways, {})
        # joined: way 5 has no node in the west box but shares node 7 with way 1
        self.assertNotIn(5, parts["west"].ways)
        joined = split(osm, boxes, joined=True)
        self.assertEqual(list(joined["west"].ways), [1, 2, 4, 5])
        self.assertIn(15, joined["west"].nodes)
        self.assertEqual(list(joined["east"].ways), list(parts["east"].ways))


class LabelTests(unittest.TestCase):
    def test_ascii_only(self):
        from ntg1.gdb_generate import encode_label
        self.assertEqual(encode_label("NA HŘIŠTI", {}, ascii_only=True), b"NA HRISTI")
        self.assertEqual(encode_label("MLÝNSKÁ", {}), "MLÝNSKÁ".encode("latin-1"))
        self.assertEqual(encode_label("MLÝNSKÁ", {}, ascii_only=True), b"MLYNSKA")
        self.assertEqual(encode_label("PŘÍČNÁ", {}, ascii_only=True), b"PRICNA")


class StreetTests(unittest.TestCase):
    def test_add_street_to_the_vatican(self):
        require_iso()
        from tests.support import disc
        from ntg1.lit import LitFile
        from ntg1.lit_records import decode_block
        from ntg1 import lit_street
        lit = LitFile.from_disc(disc())
        town = 10                                       # VATICANO, a one-page street list
        before = lit.decode_block(20265)
        page0, _ = before.entry(before.entry(town)[0].get(54, 7).entry)
        names0 = before.names(page0)
        x, y = round(12.4520 * 72000), round(41.9040 / 0.000009)
        out, report = lit_street.add_street(lit, 20265, town, "PROVA, VIA DI", (x, y),
                                            crossings=("BELVEDERE, VIA",))
        after = decode_block(lit.schema(), out[20265], 20265)
        t, _ = after.entry(town)
        page, _ = after.entry(t.get(54, 7).entry)
        names = after.names(page)
        self.assertEqual(len(names), len(names0) + 1)
        self.assertEqual(names, sorted(names0 + ["PROVA, VIA DI"], key=lit_street.collation_key))
        i = names.index("PROVA, VIA DI")
        street, _ = after.entry(page.all(60, item=i)[-1].entry)
        self.assertEqual(street.type, 7)
        lon, lat = after.lonlat(street.get(34))
        self.assertAlmostEqual(lon, 12.4520, places=2)
        self.assertAlmostEqual(lat, 41.9040, places=2)
        crossing = [names[it[0].value.entry - page.entry - 1] for it in street.items]
        self.assertEqual(crossing, ["BELVEDERE, VIA"])
        bel, _ = after.entry(page.all(60, item=names.index("BELVEDERE, VIA"))[-1].entry)
        self.assertIn("PROVA, VIA DI", [names[it[0].value.entry - page.entry - 1] for it in bel.items])
        for j, n in enumerate(names):                   # every other street keeps its position
            if n != "PROVA, VIA DI":
                s0, _ = before.entry(page0.all(60, item=names0.index(n))[-1].entry)
                s1, _ = after.entry(page.all(60, item=j)[-1].entry)
                self.assertEqual(s0.get(34), s1.get(34), n)
        self.assertEqual(after.entry_count, before.entry_count + 4)


if __name__ == "__main__":
    unittest.main()
