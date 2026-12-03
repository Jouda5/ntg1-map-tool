"""Regression tests for the readers against real V19 members (Vatican, Monaco)."""
import json
import unittest

from tests import support


class DiscStructure(unittest.TestCase):
    def setUp(self):
        self.disc = support.disc()

    def test_containers_and_members(self):
        self.assertEqual(len(self.disc.members), 5955)
        payloads = [c for c in self.disc.containers if c.kind != "md5"]
        self.assertEqual(len(payloads), 9)
        self.assertEqual(set(self.disc.expectedMD5), {c.name.lower() for c in payloads})
        xac = [m for m in self.disc.members if m.kind == "xac"]
        self.assertEqual(len(xac), 5810)

    def test_tile_sections(self):
        names = [s.name for s in self.disc.inspect(support.member("ED722_MO00_1.xac")).sections]
        self.assertEqual(names, ["XAC HEADER", "ZF-NAMEN", "VEKTORBLOCK", "VEKTORBLOCK", "VEKTORBLOCK",
                                 "ZE-NAMEN", "ZE-NAMEN-MMI", "HAUSNUMMERN", "LOCAL POIS", "RASTERINFOS"])
        names = [s.name for s in self.disc.inspect(support.member("ED722_MO00_2.xac")).sections]
        self.assertEqual(names, ["XAC HEADER", "ZF-NAMEN", "VEKTORBLOCK", "LAYER 1 VERWEISE"])


class Geometry(unittest.TestCase):
    EXPECTED = {  # points, edges, local POIs, links with house numbers
        "ED722_VA01_1.xac": (163, 178, 7, 2),
        # 904 until Dec 3: Monaco's two alias records ("this street shares the record of
        # an earlier one") were read as link references and gave two links that are not there
        "ED722_MO00_1.xac": (2105, 2332, 579, 902),
    }

    def test_counts(self):
        from ntg1.geometry import GeometryDecoder
        for name, expected in self.EXPECTED.items():
            with self.subTest(name):
                g = GeometryDecoder.decode(support.disc(), support.member(name))
                self.assertEqual((len(g.points), len(g.edges), len(g.pois), len(g.houseNumbers)), expected)
                self.assertEqual(g.skippedBlocks, 0)

    def test_vatican_projection(self):
        from ntg1.geometry import ED722Projection, GeometryDecoder
        g = GeometryDecoder.decode(support.disc(), support.member("ED722_VA01_1.xac"))
        self.assertEqual(g.coordinateSystem, ED722Projection.identifier)
        lonlat = [ED722Projection.geographic(p.x, p.y) for p in g.points]
        lons = [a for a, _ in lonlat]
        lats = [b for _, b in lonlat]
        # Vatican City plus the immediate surrounding streets
        self.assertTrue(12.43 < min(lons) and max(lons) < 12.47, (min(lons), max(lons)))
        self.assertTrue(41.89 < min(lats) and max(lats) < 41.92, (min(lats), max(lats)))


class Names(unittest.TestCase):
    def test_vatican_street_names(self):
        from ntg1.names import NameDecoder
        tables = NameDecoder.decode(support.disc(), support.member("ED722_VA01_1.xac"))
        streets = next(t for t in tables if t["section"] == "ZE-NAMEN")
        self.assertEqual(streets["declaredNames"], 48)
        text = json.dumps(tables)
        for name in ("CENTRO DEL BOSCO, VIALE", "BELVEDERE, VIA", "SEMINARIO ETIOPICO, VIA"):
            self.assertIn(name, text)

    def test_monaco_declared_names(self):
        from ntg1.names import NameDecoder
        tables = NameDecoder.decode(support.disc(), support.member("ED722_MO00_1.xac"))
        streets = next(t for t in tables if t["section"] == "ZE-NAMEN")
        self.assertEqual(streets["declaredNames"], 286)
        self.assertIn("ARNOUX, RUE GABRIEL", json.dumps(tables))


if __name__ == "__main__":
    unittest.main()
