"""Source-neutral road model, OSM import and comparison (ntg1/model*.py)."""
from __future__ import annotations

import os
import tempfile
import unittest
import zlib
import struct

from ntg1.model import HouseRange, Link, RoadModel, compress_numbers, native
from ntg1.model_compare import compare
from ntg1.model_osm import from_osm_file
from tests.test_osm import deltas, field, packed


def pbf(nodes, ways, tagged_nodes=()):
    """A one-block PBF: nodes [(id, lon, lat)], ways [(id, tags, refs)], tagged_nodes [(id, lon, lat, tags)]."""
    strings = [b""]

    def s(text):
        b = text.encode()
        if b not in strings:
            strings.append(b)
        return strings.index(b)
    allnodes = list(nodes) + [(i, lon, lat) for i, lon, lat, _ in tagged_nodes]
    kv = []
    tags_of = {i: t for i, _, _, t in tagged_nodes}
    for i, _, _ in allnodes:
        for k, v in tags_of.get(i, {}).items():
            kv += [s(k), s(v)]
        kv.append(0)
    dense = (field(1, packed(deltas([n[0] for n in allnodes])))
             + field(8, packed(deltas([round(n[2] * 1e7) for n in allnodes])))
             + field(9, packed(deltas([round(n[1] * 1e7) for n in allnodes])))
             + field(10, packed(kv)))
    groups = field(2, field(2, dense))
    for wid, tags, refs in ways:
        keys, vals = [s(k) for k in tags], [s(v) for v in tags.values()]
        groups += field(2, field(3, field(1, wid) + field(2, packed(keys)) + field(3, packed(vals))
                                     + field(8, packed(deltas(refs)))))
    table = b"".join(field(1, x) for x in strings)
    block = field(1, table) + groups + field(17, 100)
    blob = field(2, len(block)) + field(3, zlib.compress(block))
    header = field(1, b"OSMData") + field(3, len(blob))
    return struct.pack(">I", len(header)) + header + blob


class ModelTests(unittest.TestCase):
    def test_compress_numbers(self):
        self.assertEqual(compress_numbers("left", [12, 10, 8, 6, 4]), [HouseRange("left", 12, 4, 2)])
        self.assertEqual(compress_numbers("right", [1, 3, 4, 5]), [HouseRange("right", 1, 3, 2), HouseRange("right", 4, 5, 1)])
        self.assertEqual(HouseRange("left", 12, 4, 2).numbers(), [12, 10, 8, 6, 4])

    def test_merge_chains(self):
        m = RoadModel()
        for i, x in enumerate((0, 100, 200, 300)):
            m.nodes[i] = (x, 0)
        m.add_link(Link(1, 0, 1, names=["A"]))
        m.add_link(Link(2, 2, 1, names=["A"]))           # stored the other way round
        m.add_link(Link(3, 2, 3, names=["B"]))
        merged = m.merge_chains()
        self.assertEqual(len(merged.links), 2)
        a = next(l for l in merged.links.values() if l.names == ["A"])
        self.assertEqual({a.start, a.end}, {0, 2})
        self.assertEqual(a.shape, [(100, 0)])

    def test_osm_import(self):
        lon0, lat0 = 7.42, 43.73
        nodes = [(i, lon0 + 0.001 * i, lat0) for i in range(1, 5)] + [(5, lon0 + 0.002, lat0 + 0.001)]
        ways = [(10, {"highway": "secondary", "name": "Rue A", "oneway": "yes"}, [1, 2, 3, 4]),
                (11, {"highway": "residential", "name": "Rue B"}, [3, 5])]
        addr = [(20, lon0 + 0.0015, lat0 + 0.0001, {"addr:housenumber": "7", "addr:street": "Rue A"}),
                (21, lon0 + 0.0016, lat0 - 0.0001, {"addr:housenumber": "8", "addr:street": "Rue A"}),
                (22, lon0 + 0.0005, lat0 + 0.0001, {"amenity": "fuel", "name": "Station"})]
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.osm.pbf")
            with open(path, "wb") as f:
                f.write(pbf(nodes, ways, addr))
            m = from_osm_file(path)
        self.assertEqual(len(m.links), 3)                  # way 10 split at the junction node 3
        a = [l for l in m.links.values() if l.names == ["Rue A"]]
        self.assertTrue(all(l.functional_class == 4 and l.direction == "forward" for l in a))
        first = next(l for l in a if l.start == 1)
        self.assertEqual(first.end, 3)
        self.assertEqual(first.shape, [native(lon0 + 0.001 * 2, lat0)])
        sides = {r.side: r.start for r in first.house_numbers}
        self.assertEqual(sides, {"left": 7, "right": 8})  # north of an eastward street is its left
        self.assertEqual([p.category for p in m.pois.values()], ["POI_PETROL_GASOLINE_STATION"])

    def test_compare_identical(self):
        m = RoadModel()
        m.nodes = {1: native(7.42, 43.73), 2: native(7.43, 43.73)}
        m.add_link(Link(1, 1, 2, functional_class=3, direction="forward"))
        c = compare(m, m)
        self.assertEqual((c["a_covered_by_b"], c["b_covered_by_a"], c["class_agreement"], c["direction_agreement"]),
                         (1.0, 1.0, 1.0, 1.0))


class XacModelTests(unittest.TestCase):
    def test_monaco_tile(self):
        from tests.support import require_iso, disc
        from ntg1.model_xac import from_xac
        require_iso()
        m = from_xac(disc(), ["ED722_MO00_1.xac"])
        s = m.summary()
        # 2,252 house numbers until Dec 28: 24 to 26 across from 25 was read as 24, 25, 26
        self.assertEqual((s["nodes"], s["links"], s["pois"], s["house_numbers"]), (2105, 2332, 579, 2215))
        self.assertAlmostEqual(s["km"], 63.4, delta=0.2)
        larvotto = [l for l in m.links.values() if l.names == ["LARVOTTO, BOULEVARD DU"]]
        self.assertTrue(larvotto and all(l.functional_class in (3, 4) for l in larvotto))
        self.assertEqual(len(m.merge_chains().links), 1592)


if __name__ == "__main__":
    unittest.main()
