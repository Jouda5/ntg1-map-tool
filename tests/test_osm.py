"""OSM PBF reader and link-attribute meanings (ntg1/osm_pbf.py, ntg1/link_attributes.py)."""
from __future__ import annotations

import os
import struct
import tempfile
import unittest
import zlib

from ntg1.link_attributes import decode, osm_direction, speed_category_for_kmh
from ntg1.osm_pbf import read_osm


def varint(v: int) -> bytes:
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        out.append(b | (0x80 if v else 0))
        if not v:
            return bytes(out)


def zz(v: int) -> int:
    return (v << 1) ^ (v >> 63)


def field(num: int, value) -> bytes:
    if isinstance(value, int):
        return varint(num << 3) + varint(value)
    return varint((num << 3) | 2) + varint(len(value)) + value


def packed(values) -> bytes:
    return b"".join(varint(v) for v in values)


def deltas(values):
    out, prev = [], 0
    for v in values:
        out.append(zz(v - prev))
        prev = v
    return out


def tiny_pbf() -> bytes:
    strings = [b"", b"highway", b"residential", b"oneway", b"yes"]
    table = b"".join(field(1, s) for s in strings)
    ids, lats, lons = [10, 11, 12], [437300000, 437310000, 437320000], [74200000, 74210000, 74220000]
    dense = field(1, packed(deltas(ids))) + field(8, packed(deltas(lats))) + field(9, packed(deltas(lons)))
    way = field(1, 99) + field(2, packed([1, 3])) + field(3, packed([2, 4])) + field(8, packed(deltas([10, 11, 12])))
    block = field(1, table) + field(2, field(2, dense)) + field(2, field(3, way)) + field(17, 100)
    blob = field(2, len(block)) + field(3, zlib.compress(block))
    header = field(1, b"OSMData") + field(3, len(blob))
    return struct.pack(">I", len(header)) + header + blob


class PbfTests(unittest.TestCase):
    def test_tiny_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.osm.pbf")
            with open(path, "wb") as f:
                f.write(tiny_pbf())
            data = read_osm(path, ways=lambda t: "highway" in t)
        self.assertEqual(data.ways, {99: ({"highway": "residential", "oneway": "yes"}, [10, 11, 12])})
        lon, lat = data.nodes[11]
        self.assertAlmostEqual(lon, 7.421, places=6)
        self.assertAlmostEqual(lat, 43.731, places=6)

    def test_downloaded_monaco_if_present(self):
        path = os.path.expanduser("~/.cache/ntg1/osm/monaco-latest.osm.pbf")
        if not os.path.exists(path):
            self.skipTest("no Monaco extract in ~/.cache/ntg1/osm")
        data = read_osm(path, ways=lambda t: "highway" in t)
        self.assertGreater(len(data.ways), 1000)
        self.assertTrue(all(n in data.nodes for _, refs in data.ways.values() for n in refs))


    def test_parallel_reading_is_the_serial_reading(self):
        """Blocks decoded in forked processes: the same entries in the same order."""
        import pickle
        from ntg1 import osm_pbf
        path = os.path.expanduser("~/.cache/ntg1/osm/monaco-latest.osm.pbf")
        if not os.path.exists(path):
            self.skipTest("no Monaco extract in ~/.cache/ntg1/osm")
        if not osm_pbf._can_fork():
            self.skipTest("no fork")
        kw = dict(ways=lambda t: "highway" in t or "addr:housenumber" in t,
                  relations=lambda t: t.get("type") == "restriction", node_tags=lambda t: "addr:housenumber" in t)
        serial = read_osm(path, **kw)
        saved = osm_pbf.READ_CHUNK
        osm_pbf.READ_CHUNK = 1          # Monaco has few blocks: one a task
        try:
            parallel = read_osm(path, workers=3, **kw)
        finally:
            osm_pbf.READ_CHUNK = saved
        self.assertGreater(len(serial.node_tags), 0)
        self.assertEqual(pickle.dumps(parallel), pickle.dumps(serial))

class AttributeTests(unittest.TestCase):
    def test_direction_bits(self):
        self.assertEqual(decode(0).direction, "both")
        self.assertEqual(decode(1 << 3).direction, "forward")
        self.assertEqual(decode(1 << 4).direction, "backward")
        self.assertEqual(decode((1 << 3) | (1 << 4)).direction, "closed")

    def test_fields(self):
        a = decode((1 << 10) | (4 << 5) | (1 << 13) | (1 << 30), pair=[0x8100, 0x0080])
        self.assertTrue(a.ramp and a.dual_carriageway and a.has_pair_words and a.roundabout and a.ramp_pair)
        self.assertEqual(a.speed_category, 5)
        self.assertEqual(a.speed_kmh, (51, 70))
        self.assertTrue(a.controlled_access)          # bit 12 clear
        self.assertFalse(decode(1 << 12).controlled_access)

    def test_osm_helpers(self):
        self.assertEqual(speed_category_for_kmh(130), 2)
        self.assertEqual(speed_category_for_kmh(50), 6)
        self.assertEqual(osm_direction({"highway": "residential", "oneway": "yes"}, True), "forward")
        self.assertEqual(osm_direction({"highway": "residential", "oneway": "yes"}, False), "backward")
        self.assertEqual(osm_direction({"highway": "residential", "oneway": "-1"}, True), "backward")
        self.assertEqual(osm_direction({"highway": "motorway"}, True), "forward")
        self.assertEqual(osm_direction({"highway": "residential"}, True), "both")


if __name__ == "__main__":
    unittest.main()
