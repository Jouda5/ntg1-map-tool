"""The general country step (ntg1/osm_country.py): the country table, the tiles of a
country, new tile codes, extracts, and finding a country's destination-entry blocks by
its code."""
from __future__ import annotations

import os
import tempfile
import unittest

from ntg1 import osm_country as oc
from ntg1.osm_pbf import OsmData

from tests import support


class TableTests(unittest.TestCase):
    def test_extract_names(self):
        self.assertTrue(oc.extract_file("europe/czech-republic", "/x").endswith(
            os.path.join("/x", "czech-republic-latest.osm.pbf")))
        self.assertEqual(oc.extract_url("europe/luxembourg"),
                         "https://download.geofabrik.de/europe/luxembourg-latest.osm.pbf")
        with tempfile.TemporaryDirectory() as d:
            open(os.path.join(d, "italy-latest.osm.pbf"), "wb").close()
            self.assertEqual(oc.missing_extracts(["IT", "SM", "VA"], d), [])
            missing = oc.missing_extracts(["UK"], d)
            self.assertEqual([os.path.basename(f) for f, _ in missing],
                             ["united-kingdom-latest.osm.pbf", "isle-of-man-latest.osm.pbf",
                              "guernsey-jersey-latest.osm.pbf"])
            # the Canary Islands are not in Europe's Spain (Dec 22: their tiles stayed V19's)
            self.assertIn("https://download.geofabrik.de/africa/canary-islands-latest.osm.pbf",
                          [url for _, url in oc.missing_extracts(["SP"], d)])
        with self.assertRaises(Exception):
            oc.country("XX")

    def test_selection(self):
        self.assertTrue(oc.roads({"highway": "residential"}))
        self.assertTrue(oc.roads({"highway": "service"}))                       # a yard or access road
        self.assertFalse(oc.roads({"highway": "service", "service": "driveway"}))
        self.assertTrue(oc.roads({"highway": "track", "tracktype": "grade1"}))      # paved
        self.assertFalse(oc.roads({"highway": "track"}))
        self.assertFalse(oc.roads({"highway": "pedestrian"}))                   # on the map only

    def test_merge(self):
        a, b = OsmData(), OsmData()
        a.nodes.update({1: (14.0, 50.0), 2: (14.1, 50.0)})
        a.ways[10] = ({"highway": "primary"}, [1, 2])
        b.nodes.update({2: (14.1, 50.0), 3: (14.2, 50.0)})
        b.ways[11] = ({"highway": "primary"}, [2, 3])
        m = oc._merge([a, b])
        self.assertEqual(sorted(m.nodes), [1, 2, 3])
        self.assertEqual(sorted(m.ways), [10, 11])


class WorkerTests(unittest.TestCase):
    def test_workers_from_memory_cores_and_platform(self):
        g = 1 << 30
        self.assertEqual(oc.default_workers(8 * g, 8, True), 1)          # a small laptop
        self.assertEqual(oc.default_workers(12 * g, 8, True), 4)
        self.assertEqual(oc.default_workers(16 * g, 8, True), 7)         # by the cores: the large jobs
        self.assertEqual(oc.default_workers(32 * g, 10, True), 9)        # start by the free memory
        self.assertEqual(oc.default_workers(64 * g, 4, True), 3)         # one core left
        self.assertEqual(oc.default_workers(0, 8, True), 1)              # memory unknown
        self.assertEqual(oc.default_workers(512 * g, 128, True), oc.MAX_WORKERS)
        self.assertEqual(oc.default_workers(64 * g, 16, False), 1)       # no fork (Windows)
        self.assertGreaterEqual(oc.WORKERS, 1)
        self.assertGreater(oc.physical_memory() or 1, 0)


class AsideTests(unittest.TestCase):
    """The tiles' areas wait in a file while destination entry and the map run."""

    def test_the_areas_are_in_a_file_meanwhile_and_back_after(self):
        from unittest import mock
        from ntg1 import gdb_country
        sides = {"ED722_LU00": ("a", 1), "ED722_LU01": ("b", 2)}
        report = {"sides": sides}
        seen = {}

        def inner(disc, rep, *args):
            aside = rep["sides"]
            seen["type"], seen["path"] = type(aside), aside.path
            seen["there"] = os.path.exists(aside.path)
            seen["values"] = list(aside.values())           # what ``report_area`` asks for
            with mock.patch.object(gdb_country, "Area", list):
                seen["area"] = gdb_country.report_area(rep)
            return "tiles", "blocks"

        with mock.patch.object(oc, "_map_and_entry", inner):
            self.assertEqual(oc.map_and_entry(None, report), ("tiles", "blocks"))
        self.assertIs(seen["type"], oc._Aside)
        self.assertTrue(seen["there"])
        self.assertEqual(seen["values"], list(sides.values()))
        self.assertEqual(seen["area"], list(sides.values()))
        self.assertEqual(report["sides"], sides)
        self.assertEqual(list(report["sides"]), list(sides))    # in the tiles' order
        self.assertFalse(os.path.exists(seen["path"]))

    def test_the_shields_of_several_countries_read_their_areas_from_the_file(self):
        # a build of several countries (CZ,SK,HU, Dec 24) stopped in the map: build_shields
        # asked the _Aside for each tile's area
        from unittest import mock
        from ntg1 import gdb_country
        sides = {"ED722_CZ00": "cz", "ED722_SK00": "sk", "ED722_AU00": "au"}
        report = {"sides": sides, "ED722_CZ00": {"roads": []}, "ED722_SK00": {"roads": []},
                  "country_tiles": {"CZ": ["ED722_CZ00"], "SK": ["ED722_SK00"]}}
        seen = {}

        def inner(disc, rep, *args):
            with mock.patch.object(gdb_country, "Area", list), \
                    mock.patch.object(gdb_country, "country_shields",
                                      lambda gdb, box, area, countries, workers=1: seen.update(countries) or {}):
                seen["groups"] = gdb_country.build_shields(None, rep, None, None)[1]
            return "tiles", "blocks"

        with mock.patch.object(oc, "_map_and_entry", inner):
            oc.map_and_entry(None, report)
        self.assertEqual(seen["CZ"], (["cz"], "CZ" in gdb_country.NUMBERS_ALONE))
        self.assertEqual(seen["SK"], (["sk"], "SK" in gdb_country.NUMBERS_ALONE))
        self.assertEqual(report["sides"], sides)

    def test_they_are_back_after_a_failure_too(self):
        from unittest import mock
        report = {"sides": {"t": 1}}
        paths = []

        def inner(disc, rep, *args):
            paths.append(rep["sides"].path)
            raise ValueError("stopped")

        with mock.patch.object(oc, "_map_and_entry", inner):
            with self.assertRaises(ValueError):
                oc.map_and_entry(None, report)
        self.assertEqual(report["sides"], {"t": 1})
        self.assertFalse(os.path.exists(paths[0]))

    def test_with_a_build_cache_the_file_is_there_under_one_name(self):
        from unittest import mock
        report = {"sides": {"t": 1}}
        with tempfile.TemporaryDirectory() as cache:
            def inner(disc, rep, *args):
                return os.listdir(cache), list(rep["sides"].values())
            with mock.patch.object(oc, "_map_and_entry", inner):
                self.assertEqual(oc.map_and_entry(None, report, cache=cache), (["aside.pkl"], [1]))
            self.assertEqual(os.listdir(cache), [])
        self.assertEqual(report["sides"], {"t": 1})

    def test_a_report_without_areas_is_left_as_it_is(self):
        from unittest import mock
        report = {}
        with mock.patch.object(oc, "_map_and_entry", lambda disc, rep, *args: (rep.get("sides"), None)):
            self.assertEqual(oc.map_and_entry(None, report), (None, None))
        self.assertEqual(report, {})


class EntryReferenceTests(unittest.TestCase):
    """The reverse index carried from one country's destination entry to the next."""

    def test_the_references_of_changed_blocks_are_added(self):
        support.require_iso()
        from ntg1.lit import LitFile
        from ntg1.lit_country import _scan
        from ntg1.lit_update import Patched, country_blocks
        lit = LitFile.from_disc(support.disc())
        first, _ = country_blocks(lit, "LU")
        blocks = [first, first + 1]
        patched = Patched(lit, {b: lit.block(b) for b in blocks})
        self.assertEqual(patched.header, lit.header)                        # the rest is the LIT's
        got = oc._with_references({}, patched, blocks)
        want = {}
        for b in blocks:
            for target, sources in _scan((lambda: lit, b, lit.header.block_count)).items():
                want.setdefault(target, set()).update(sources)
        self.assertEqual(got, want)
        self.assertEqual(oc._with_references(got, patched, blocks), got)


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from ntg1.subset import tile_table
        cls.disc = support.disc()
        cls.table = tile_table(cls.disc)

    def test_every_country_of_the_disc_is_in_the_table(self):
        self.assertEqual({c[:2] for c in self.table.codes}, set(oc.COUNTRIES))

    def test_country_tiles(self):
        self.assertEqual(len(oc.country_tiles(self.disc, "CZ", self.table)), 66)
        self.assertEqual(oc.country_tiles(self.disc, "LU", self.table), ["ED722_LU00", "ED722_LU01", "ED722_LU02"])
        # the disc's empty tiles (no block at any level) are left as they are
        albania = oc.country_tiles(self.disc, "AB", self.table)
        self.assertLess(len(albania), sum(1 for c in self.table.codes if c[:2] == "AB"))

    def test_region_codes(self):
        self.assertEqual(oc.region_codes(self.disc, {3}, self.table), ["LU"])
        self.assertEqual(oc.region_codes(self.disc, {0}, self.table), ["AN", "FR", "MO"])
        self.assertEqual(oc.region_codes(self.disc, {11, 5}, self.table), ["CH", "IR", "LI", "UK"])
        self.assertEqual(len(oc.region_codes(self.disc, {6}, self.table)), 15)

    def test_splits_the_disc_has_no_numbers_for(self):
        """Known before anything is read from OSM: each piece takes its tile's blocks again."""
        from ntg1.osm_xac import NoBlockNumbers
        from ntg1.tile_split import split_tiles
        parents = [c for c in self.table.codes if c[:2] == "DE"][:109]
        pairs = list(zip(parents, oc.new_codes(self.table)))
        with self.assertRaises(NoBlockNumbers) as e:
            split_tiles(self.disc, pairs, None)
        self.assertEqual(e.exception.spare, 805)
        self.assertGreater(e.exception.need, 805)

    def test_new_codes_sort_last(self):
        codes = oc.new_codes(self.table)
        self.assertEqual([next(codes), next(codes)], ["ZZ00", "ZZ01"])
        self.assertEqual(next(oc.new_codes(self.table, ["ZZ00"])), "ZZ01")
        self.assertTrue(all(c < "ZZ00" for c in self.table.codes))


class SubsetViewTests(unittest.TestCase):
    def test_the_kept_regions_numbering_frees_the_rest(self):
        """Countries from OSM on a region subset are built on the kept regions' numbering
        (``subset.kept_members``): every block number of the left-out regions is free, and
        a new tile still takes one of the disc's own empty tiles as its pattern."""
        from ntg1 import subset, tile_add
        from ntg1.xac_relayout import overlay
        disc = support.disc()
        table = subset.tile_table(disc)
        base = subset.kept_members(disc, {3})                   # Luxembourg's region
        view = overlay(disc, base)
        kept = subset.tile_table(view)
        lu = [t for t, c in enumerate(table.codes) if c[:2] == "LU"]
        self.assertEqual(kept.total, sum(table.rows[(t, lv)][0] for t in lu for lv in (1, 2, 3, 4)))
        self.assertGreater(len(subset.spare_blocks(kept)), 64000)
        model = tile_add.empty_model(view)
        self.assertTrue(all(table.rows[(model, lv)][0] == 0 for lv in (1, 2, 3, 4)))


class TilesWithoutRoadsTests(unittest.TestCase):
    def test_they_are_left_out_and_the_rest_is_built(self):
        """Croatia's HR0N: no road in OSM, none on the disc (Dec 22)."""
        import os
        import tempfile
        from unittest import mock
        from ntg1 import osm_xac
        disc = support.disc()
        asked = []

        def build_group(disc, tiles, osm, report=None, **options):
            asked.append(list(tiles))
            if "ED722_HR0N" in tiles:
                raise osm_xac.TilesWithoutRoads(["ED722_HR0N"])
            report["extra_blocks"] = {}
            return {"ED722.xah": b""}
        with tempfile.TemporaryDirectory() as cache:
            part = os.path.join(cache, "part")
            open(part, "wb").close()
            files = {t: part for t in oc.country_tiles(disc, "HR")}
            report = {}
            with mock.patch.object(osm_xac, "build_group", build_group), mock.patch.object(oc, "clips", lambda *a: files), \
                    mock.patch.object(oc, "missing_extracts", lambda *a: []):
                replaced, added, extra = oc.build_routing(disc, ["HR"], report, cache=cache)
        self.assertEqual(len(asked), 2)
        self.assertEqual(set(asked[0]) - set(asked[1]), {"ED722_HR0N"})
        self.assertEqual(report["country_tiles"], {"HR": asked[1]})     # the map and the entry leave it out too
        self.assertEqual((replaced, added, extra), ({"ED722.xah": b""}, {}, {}))


class EntryTests(unittest.TestCase):
    def test_country_by_code(self):
        from ntg1.lit import LitFile
        from ntg1.lit_update import country_blocks
        from ntg1.subset_lit import country_blocks as table
        lit = LitFile.from_disc(support.disc())
        self.assertEqual(country_blocks(lit, "LU"), country_blocks(lit, "LUXEMBOURG"))
        self.assertEqual(country_blocks(lit, "CZ"), country_blocks(lit, "CZECH REPUBLIC"))
        self.assertEqual(set(table(lit)), set(oc.COUNTRIES))

    def test_levels_3_and_4_are_chosen_per_region(self):
        # L3 GRUPPEN: the disc searches levels 3/4 over each region apart; a split half goes
        # with its parent
        from ntg1.osm_xac import _level_groups
        d = support.disc()
        tiles = ["ED722_ZZ00", "ED722_BE06", "ED722_NL00", "ED722_LU00", "ED722_LU01"]
        self.assertEqual(_level_groups(d, tiles, {"ED722_ZZ00": "ED722_BE06"}),
                         [["ED722_ZZ00", "ED722_BE06"], ["ED722_NL00"], ["ED722_LU00", "ED722_LU01"]])
        self.assertEqual(_level_groups(d, ["ED722_LU00", "ED722_LU02"], {}), [["ED722_LU00", "ED722_LU02"]])
        # as build_group gets it from split_tiles: the parent by its code, both halves in halves
        self.assertEqual(_level_groups(d, tiles, {"ED722_ZZ00": "BE06", "ED722_BE06": "BE06"}),
                         [["ED722_ZZ00", "ED722_BE06"], ["ED722_NL00"], ["ED722_LU00", "ED722_LU01"]])


if __name__ == "__main__":
    unittest.main()
