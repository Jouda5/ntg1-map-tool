"""Destination entry and the map begun beside the searches of levels 3 and 4
(osm_country._Early, early_key, _stages; osm_xac.InputRoads, roads_print): they are
made from the tiles' inputs, and only where every layout left its tile's roads as the
input has them."""
from __future__ import annotations

import os
import pickle
import signal
import tempfile
import time
import types
import unittest
from unittest import mock

from tests import support  # noqa: F401  (puts the repo on sys.path)

from ntg1 import memory
from ntg1 import osm_country as oc
from ntg1 import osm_xac
from ntg1.xac_tile import TileLink

TAGS = {"highway": "residential", "name": "Rue A"}
ROADS = [((0, 0), (5, 5), 0x00410023, (), TAGS), ((5, 5), (9, 5), 0x00410021, (0x100, 0), TAGS),
         ((9, 5), (9, 9), 0x00000003, (), {"highway": "motorway", "ref": "A 1"})]


def _levels(roads, value):
    """The roads with the bits of the highest level set to ``value`` (0 to 3)."""
    return [(a, b, word & ~osm_xac.TOP_LEVEL | value << 24, pair, tags) for a, b, word, pair, tags in roads]


class RoadsPrintTests(unittest.TestCase):
    def test_the_level_bits_are_left_out_and_nothing_else(self):
        name = osm_xac.roads_print(ROADS)
        for value in range(4):
            self.assertEqual(osm_xac.roads_print(_levels(ROADS, value)), name)
        self.assertEqual(osm_xac.roads_print(pickle.loads(pickle.dumps(ROADS))), name)     # as read from a file
        other = [
            ROADS[::-1],                                                        # their order
            ROADS[:2],
            [(ROADS[0][0], (5, 6)) + ROADS[0][2:]] + ROADS[1:],                 # an end
            [ROADS[0][:2] + (ROADS[0][2] ^ 8,) + ROADS[0][3:]] + ROADS[1:],     # one way
            [ROADS[0]] + [ROADS[1][:3] + ((0x900, 0),) + ROADS[1][4:]] + ROADS[2:],     # a tunnel
            [ROADS[0][:4] + (dict(TAGS, name="Rue B"),)] + ROADS[1:],
        ]
        self.assertEqual(len({name, *map(osm_xac.roads_print, other)}), 7)

    def test_the_map_and_destination_entry_do_not_read_the_level_bits(self):
        """What lets them be made before the searches decide the levels."""
        from ntg1 import gdb_country as gc
        from ntg1 import lit_update as lu
        lines = gc.segments(ROADS, {})
        streets = lu.osm_streets(ROADS, [])
        kept = lu.Roads(ROADS)
        for value in range(4):
            changed = _levels(ROADS, value)
            self.assertEqual(gc.segments(changed, {}), lines)
            self.assertEqual(lu.osm_streets(changed, []), streets)
            again = lu.Roads(changed)
            self.assertEqual([list(x) for x in (again.ax, again.ay, again.bx, again.by, again.name, again.names)],
                             [list(x) for x in (kept.ax, kept.ay, kept.bx, kept.by, kept.name, kept.names)])


class InputRoadsTests(unittest.TestCase):
    def test_the_roads_of_the_input_in_the_cache(self):
        links = {("n", i): TileLink(("n", i), i, i + 1, word, pair) for i, (_, _, word, pair, _) in enumerate(ROADS)}
        links["ferry"] = TileLink("ferry", 0, 3, 0x2001, ())
        info = {lid: {"tags": ROADS[lid[1]][4]} for lid in links if lid != "ferry"}
        info["ferry"] = {"tags": None, "ferry": True}
        nt = types.SimpleNamespace(tile=types.SimpleNamespace(links=links, nodes={0: (0, 0), 1: (5, 5), 2: (9, 5), 3: (9, 9)}),
                                   link_info=info, templates={})
        with tempfile.TemporaryDirectory() as cache:
            with open(os.path.join(cache, "ED722_LU00-x-base.pkl"), "wb") as f:
                pickle.dump(nt, f)
            roads = osm_xac.InputRoads(cache, "ED722_LU00-x-base", {})
            self.assertEqual(list(roads), ROADS)                    # not the disc's ferry
            self.assertEqual(list(pickle.loads(pickle.dumps(roads))), ROADS)
            self.assertEqual(osm_xac.roads_print(roads), osm_xac.roads_print(osm_xac.tile_roads(nt)))


def _known(prints=b"p", name="ED722_LU00-x-input"):
    return {"names": {"ED722_LU00": name}, "inputs": {"ED722_LU00": ROADS}, "prints": {"ED722_LU00": prints},
            "sides": {"ED722_LU00": "area"}, "graphs": {}, "same": ["ED722_LU00"]}


COUNTRY = {"LU": ["ED722_LU00"]}


class EarlyKeyTests(unittest.TestCase):
    def test_the_key_follows_the_inputs(self):
        with tempfile.TemporaryDirectory() as extracts:
            key = oc.early_key(_known(), COUNTRY, extracts, [3], "x.iso")
            self.assertEqual(key, oc.early_key(_known(), dict(COUNTRY), extracts, [3], "x.iso"))
            changed = [
                oc.early_key(_known(prints=b"q"), COUNTRY, extracts, [3], "x.iso"),
                oc.early_key(_known(name="ED722_LU00-y-input"), COUNTRY, extracts, [3], "x.iso"),
                oc.early_key(_known(), {"LU": ["ED722_LU00"], "BE": []}, extracts, [3], "x.iso"),
                oc.early_key(_known(), COUNTRY, extracts, [3, 4], "x.iso"),
                # never the key of the stages made from the tiles as laid out
                oc.stage_key({}, {}, {"country_tiles": COUNTRY, "ED722_LU00": {"roads": ROADS}}, extracts, [3], "x.iso"),
            ]
            self.assertEqual(len({key, *changed}), 6)
            path = oc.extract_file(oc.country("LU").extracts[0], extracts)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(b"pbf")
            self.assertNotEqual(key, oc.early_key(_known(), COUNTRY, extracts, [3], "x.iso"))

    def test_the_report_for_the_stages(self):
        staged = oc.staged_report(_known(), {"ED722_LU00": "area"}, COUNTRY)
        self.assertEqual(staged, {"ED722_LU00": {"roads": ROADS}, "sides": {"ED722_LU00": "area"}, "country_tiles": COUNTRY})


class WantedTests(unittest.TestCase):
    def test_by_the_memory_and_the_choice(self):
        if not memory.can_fork():
            self.assertFalse(oc.beside_wanted())
            return
        with mock.patch.dict(os.environ, {"NTG1_BESIDE": ""}):
            with mock.patch.object(memory, "total", lambda: 48 << 30):
                self.assertTrue(oc.beside_wanted())
            with mock.patch.object(memory, "total", lambda: 16 << 30):
                self.assertFalse(oc.beside_wanted())
                with mock.patch.dict(os.environ, {"NTG1_BESIDE": "1"}):
                    self.assertTrue(oc.beside_wanted())
            with mock.patch.object(memory, "total", lambda: None):
                self.assertFalse(oc.beside_wanted())
            with mock.patch.object(memory, "total", lambda: 48 << 30), mock.patch.dict(os.environ, {"NTG1_BESIDE": "0"}):
                self.assertFalse(oc.beside_wanted())
            with mock.patch.object(memory, "total", lambda: 48 << 30), mock.patch.dict(os.environ, {"NTG1_NO_FORK": "1"}):
                self.assertFalse(oc.beside_wanted())    # as on Windows


def _gone(pid: int, seconds: float = 10.0) -> bool:
    end = time.time() + seconds
    while time.time() < end:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


@unittest.skipUnless(memory.can_fork(), "needs fork")
class EarlyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.said = []

    def path(self, name):
        return os.path.join(self.tmp.name, name)

    def early(self, make, key="k1"):
        early = oc._Early(make, lambda known, country_tiles: key, self.said.append)
        self.addCleanup(early.stop)
        return early

    def test_the_stages_are_made_in_another_process(self):
        def make(key, staged, graphs, say):
            say("destination entry LU: 3 streets")
            with open(self.path("made"), "w") as f:
                f.write("%s %d %s %s" % (key, os.getpid(), sorted(staged), graphs))
        early = self.early(make)
        early.begin(dict(_known(), graphs={"ED722_LU00": "g"}), COUNTRY)
        self.assertEqual(early.key, "k1")
        self.assertTrue(early.ready("k1"))
        with open(self.path("made")) as f:
            key, pid, rest = f.read().split(" ", 2)
        self.assertEqual((key, rest), ("k1", "['ED722_LU00', 'country_tiles', 'sides'] {'ED722_LU00': 'g'}"))
        self.assertNotEqual(int(pid), os.getpid())
        self.assertIn("beside the searches: destination entry LU: 3 streets", self.said)
        self.assertFalse(early.ready("k1"))                 # nothing runs any more

    def test_nothing_begins_when_both_are_in_the_cache(self):
        early = self.early(lambda *a: self.fail("begun"), key=None)
        early.begin(_known(), COUNTRY)
        self.assertIsNone(early.child)
        self.assertFalse(early.ready("k1"))
        self.assertEqual(self.said, [])

    def test_a_stage_that_fails_is_told_and_left_to_the_build(self):
        def make(key, staged, graphs, say):
            raise ValueError("no such street")
        early = self.early(make)
        early.begin(_known(), COUNTRY)
        self.assertFalse(early.ready("k1"))
        self.assertTrue(any("ended early, made now: ValueError: no such street" in line for line in self.said), self.said)

    def test_a_process_that_dies_is_told(self):
        early = self.early(lambda *a: os._exit(9))
        early.begin(_known(), COUNTRY)
        self.assertFalse(early.ready("k1"))
        self.assertTrue(any("ended without a result" in line for line in self.said), self.said)

    def _long(self):
        """A stage that starts a process of its own and does not end."""
        def make(key, staged, graphs, say):
            import subprocess
            child = subprocess.Popen(["sleep", "600"])
            with open(self.path("pids.tmp"), "w") as f:
                f.write("%d %d" % (os.getpid(), child.pid))
            os.replace(self.path("pids.tmp"), self.path("pids"))
            time.sleep(600)
        return make

    def _pids(self):
        end = time.time() + 10
        while not os.path.exists(self.path("pids")) and time.time() < end:
            time.sleep(0.05)
        with open(self.path("pids")) as f:
            return [int(x) for x in f.read().split()]

    def test_stop_ends_all_it_started(self):
        early = self.early(self._long())
        early.begin(_known(), COUNTRY)
        pids = self._pids()
        early.stop()
        self.assertIsNone(early.child)
        for pid in pids:
            self.assertTrue(_gone(pid), pid)
        early.stop()                                        # again: nothing to do

    def test_another_key_at_the_end_stops_it(self):
        early = self.early(self._long())
        early.begin(_known(), COUNTRY)
        pids = self._pids()
        self.assertFalse(early.ready("k2"))
        for pid in pids:
            self.assertTrue(_gone(pid), pid)

    def test_a_new_round_begins_anew(self):
        keys = iter(["k1", "k2"])
        early = oc._Early(self._long(), lambda known, country_tiles: next(keys), None)
        self.addCleanup(early.stop)
        early.begin(_known(), COUNTRY)
        first = self._pids()
        os.remove(self.path("pids"))
        early.begin(_known(), COUNTRY)
        for pid in first:
            self.assertTrue(_gone(pid), pid)
        self.assertEqual(early.key, "k2")
        self.assertNotEqual(self._pids()[0], first[0])

    def test_it_ends_when_the_build_is_gone(self):
        """A build that is killed leaves no stage running behind it."""
        r, w = os.pipe()
        builder = os.fork()
        if builder == 0:                                    # the build
            os.close(r)
            early = oc._Early(self._long(), lambda known, country_tiles: "k1", None)
            early.begin(_known(), COUNTRY)
            os.write(w, b"x")
            time.sleep(600)
            os._exit(0)
        os.close(w)
        self.assertEqual(os.read(r, 1), b"x")
        os.close(r)
        pids = self._pids()
        os.kill(builder, signal.SIGKILL)
        os.waitpid(builder, 0)
        for pid in pids:
            self.assertTrue(_gone(pid, 15), pid)


class _FakeEarly:
    def __init__(self):
        self.calls = []

    def ready(self, key):
        self.calls.append(("ready", key))
        return True

    def stop(self):
        self.calls.append(("stop",))

    def begin(self, known, country_tiles):
        self.calls.append(("begin", sorted(known["names"]), country_tiles))


class StagesTests(unittest.TestCase):
    """Which way a build makes destination entry and the map (``_stages``)."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.asked = []

        def map_and_entry(view, report, progress=None, **options):
            self.asked.append((report, options))
            report["entry"], report["map"] = {"LU": {"added": 3}}, {0: {}}
            return {"tile": b"map"}, {7: b"lit"}
        patch = mock.patch.object(oc, "map_and_entry", map_and_entry)
        patch.start()
        self.addCleanup(patch.stop)

    def report(self, same=("ED722_LU00",)):
        return {"country_tiles": COUNTRY, "sides": {"ED722_LU00": "area"}, "ED722_LU00": {"roads": _levels(ROADS, 2)},
                "input_roads": dict(_known(), same=list(same))}

    def stages(self, report, early, said=None):
        return oc._stages("view", report, {"ED722_LU00_1.xac": b"abc"}, {}, said.append if said is not None else None,
                          self.tmp.name, os.path.join(self.tmp.name, "cache"), 4, early, ([3], "x.iso"))

    def test_from_the_inputs_where_the_layouts_left_the_roads(self):
        report, early = self.report(), _FakeEarly()
        self.assertEqual(self.stages(report, early), ({"tile": b"map"}, {7: b"lit"}))
        key = oc.early_key(report["input_roads"], COUNTRY, self.tmp.name, [3], "x.iso")
        self.assertEqual(early.calls, [("ready", key)])
        (staged, options), = self.asked
        self.assertEqual(staged["ED722_LU00"]["roads"], ROADS)          # the input's, not the layout's
        self.assertEqual((options["key"], options["workers"]), (key, 4))
        self.assertEqual((report["stage_key"], report["entry"], report["map"]), (key, {"LU": {"added": 3}}, {0: {}}))
        self.assertEqual(report["sides"], {"ED722_LU00": "area"})

    def test_from_the_tiles_as_laid_out_where_a_layout_changed_the_roads(self):
        report, early, said = self.report(same=()), _FakeEarly(), []
        self.stages(report, early, said)
        key = oc.stage_key({"ED722_LU00_1.xac": b"abc"}, {}, report, self.tmp.name, [3], "x.iso")
        self.assertEqual(early.calls, [("stop",)])
        (given, options), = self.asked
        self.assertIs(given, report)
        self.assertEqual((options["key"], report["stage_key"]), (key, key))
        self.assertTrue(any("the layout changed the roads of 1 tiles (ED722_LU00)" in line for line in said), said)

    def test_as_before_without_the_other_process(self):
        """Windows, a computer with little memory, NTG1_BESIDE=0; and a cache of an older
        build, whose layouts did not name their roads."""
        report = self.report()
        self.stages(report, None)
        old = self.report()
        del old["input_roads"]
        early = _FakeEarly()
        self.stages(old, early)
        key = oc.stage_key({"ED722_LU00_1.xac": b"abc"}, {}, report, self.tmp.name, [3], "x.iso")
        self.assertEqual([options["key"] for _, options in self.asked], [key, key])
        self.assertIs(self.asked[0][0], report)
        self.assertEqual(early.calls, [("stop",)])


class RoutingTests(unittest.TestCase):
    """The routing build tells when a round has what the stages need, and when it is over."""

    def test_each_round_stops_what_the_round_before_began(self):
        from ntg1 import tile_split
        disc = support.disc()
        early = _FakeEarly()
        tiles = oc.country_tiles(disc, "LU")

        def build_group(disc, tiles, osm, report=None, before_levels=None, **options):
            before_levels(dict(_known(), names=dict.fromkeys(tiles, "n")))
            raise osm_xac.TileTooLarge(["ED722_LU00"], "too large after the searches")

        def split_tiles(disc, pairs, osm, with_tiles=(), report=None, before_levels=None, **options):
            before_levels(dict(_known(), names=dict.fromkeys(list(with_tiles) + ["ED722_LU00", "ED722_ZZ00"], "n")))
            return {"ED722.xah": b""}, {}, {}
        with tempfile.TemporaryDirectory() as tmp:
            part = os.path.join(tmp, "part")
            open(part, "wb").close()
            files = {t: part for t in tiles}
            report = {}
            with mock.patch.object(osm_xac, "build_group", build_group), mock.patch.object(tile_split, "split_tiles", split_tiles), \
                    mock.patch.object(oc, "clips", lambda *a: files), mock.patch.object(oc, "missing_extracts", lambda *a: []):
                oc.build_routing(disc, ["LU"], report, cache=os.path.join(tmp, "cache"), early=early)
        split = {"LU": tiles + ["ED722_ZZ00"]}
        self.assertEqual(early.calls, [("stop",), ("begin", sorted(tiles), {"LU": tiles}), ("stop",),
                                       ("begin", sorted(tiles + ["ED722_ZZ00"]), split)])
        self.assertEqual(report["country_tiles"], split)


if __name__ == "__main__":
    unittest.main()
