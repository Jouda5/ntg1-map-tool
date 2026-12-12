"""The build's progress in percent (ntg1/progress.py), without a disc."""
import json
import os
import tempfile
import time
import unittest
from unittest import mock

from ntg1 import progress as P


STAGES = (("a", "stage a", "tile", 10.0), ("b", "stage b", "tile", 30.0), ("c", "stage c", "MB", 1.0))


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.lines = []
        self.status = os.path.join(self.dir, "progress.json")
        self.timings = os.path.join(self.dir, "timings.json")

    def tracker(self, **kw):
        kw.setdefault("timings_file", self.timings)
        return P.Tracker(STAGES, sink=self.lines.append, every=0, status_file=self.status, **kw)

    def test_fraction_weighs_stages_by_estimate(self):
        t = self.tracker()
        t.plan("a", 1)          # 10 s
        t.plan("b", 1)          # 30 s
        self.assertEqual(t.fraction(), 0.0)
        t.start("a", 4)
        t.advance("a", 2)
        self.assertAlmostEqual(t.fraction(), 5 / 40)
        t.finish("a")
        t.start("b", 10)
        t.advance("b", 5)
        self.assertAlmostEqual(t.fraction(), (10 + 15) / 40)
        t.close()

    def test_unplanned_stage_does_not_count_and_reset_starts_over(self):
        t = self.tracker()
        t.plan("a", 1)
        t.start("a", 2)
        t.advance("a", 2)
        self.assertAlmostEqual(t.fraction(), 1.0)
        t.plan("b", 1)
        self.assertAlmostEqual(t.fraction(), 10 / 40)
        t.reset(["a"])
        self.assertEqual(t.fraction(), 0.0)
        t.close()

    def test_the_percentage_shown_does_not_go_back_until_a_reset(self):
        t = self.tracker()
        t.plan("a", 1)
        t.start("a", 2)
        t.advance("a", 1)
        self.assertAlmostEqual(t.shown(), 0.5)
        t.grow("a", 2)                          # two tiles built again
        self.assertAlmostEqual(t.fraction(), 0.25)
        self.assertAlmostEqual(t.shown(), 0.5)
        t.reset(["a"])
        self.assertEqual(t.shown(), 0.0)
        t.close()

    def test_lines_carry_the_state_and_the_status_file(self):
        t = self.tracker()
        t.plan("a", 1)
        t.start("a", 2)
        t.advance("a", 1, "tile one done")
        self.assertTrue(self.lines[-1].startswith("["))
        self.assertIn("50.0%", self.lines[-1])
        self.assertTrue(self.lines[-1].endswith("tile one done"))
        with open(self.status) as f:
            st = json.load(f)
        self.assertEqual(st["percent"], 50.0)
        self.assertEqual(st["last"], "tile one done")
        self.assertIn("stage a", P.show(self.status))
        t.close()

    def test_plain_lines_without_decoration(self):
        t = self.tracker(decorate=False)
        t.plan("a", 1)
        t.advance("a", 1, "ED722_LU00: 3 blocks")
        self.assertEqual(self.lines, ["ED722_LU00: 3 blocks"])
        t.close()

    def test_module_functions_accept_plain_callables_and_none(self):
        got = []
        P.start(got.append, "a", 3)
        P.advance(got.append, "a", 1, "one")
        P.advance(got.append, "a", 1)
        P.update(None, "a", 1, 2, "x")
        P.finish(got.append, "a", "end")
        P.plan(got.append, "a", 5)
        self.assertEqual(got, ["one", "end"])

    def test_eta_uses_the_running_stage_speed(self):
        t = self.tracker()
        t.plan("a", 1)
        t.plan("b", 1)
        t.start("a", 10)
        t.advance("a", 5)
        t.stages["a"].started -= 120            # half of it took two minutes
        eta = t.eta()
        # a: 120 s more at its own speed; b: its estimate scaled by a's speed (12x slower),
        # at most twice its estimate
        self.assertAlmostEqual(eta, 120 + 30 * P.SPEED_BOUNDS[1], delta=2)
        t.close()

    def test_eta_speed_within_bounds(self):
        t = self.tracker()
        t.plan("a", 100)
        t.plan("b", 1)
        t.start("a", 10)
        t.advance("a", 5)
        t.stages["a"].started -= 120            # 4x faster than its estimate (1000 s, half done)
        self.assertAlmostEqual(t.eta(), 120 + 30 * P.SPEED_BOUNDS[0], delta=2)
        t.stages["a"].started -= 380            # 500 s for half: on its estimate
        self.assertAlmostEqual(t.eta(), 500 + 30, delta=2)
        t.close()

    def test_a_stage_that_really_ran_records_this_computers_rate(self):
        t = self.tracker()
        t.plan("b", 2)
        t.start("b", 1)
        t.stages["b"].started -= 100
        t.finish("b")
        t.plan("a", 1)
        t.start("a", 1)
        t.finish("a")                           # from the cache: not recorded
        t.close()
        with open(self.timings) as f:
            data = json.load(f)
        self.assertEqual(set(data), {"b"})
        self.assertAlmostEqual(data["b"]["rate"], 50, delta=1)
        again = self.tracker()
        self.assertAlmostEqual(again.stages["b"].rate, 50, delta=1)
        again.close()

    def test_a_rate_of_another_unit_is_not_read(self):
        with open(self.timings, "w") as f:
            json.dump({"a": {"rate": 99.0, "unit": "job"}, "b": {"rate": 7.0, "unit": "tile"}}, f)
        t = self.tracker()
        self.assertEqual((t.stages["a"].rate, t.stages["b"].rate), (10.0, 7.0))
        t.close()

    def test_cached_units_count_at_the_cached_rate(self):
        stages = (("roads", "roads", "share MB", 10.0), ("write", "write", "MB", 1.0))
        t = P.Tracker(stages, sink=self.lines.append, every=0, status_file=None, timings_file=None)
        t.plan("roads", 4, cached=6)
        self.assertAlmostEqual(t.stages["roads"].estimate, 4 * 10 + 6 * P.CACHED_RATES["roads"])
        self.assertAlmostEqual(t.stages["write"].cached_rate, 1.0 * P.CACHED_SHARE)
        t.plan("roads", 5)                      # planned again: the cached share is kept
        self.assertAlmostEqual(t.stages["roads"].scale + t.stages["roads"].cached, 5)
        self.assertAlmostEqual(t.stages["roads"].cached, 3)
        t.close()

    def test_rates_only_from_stages_wholly_computed_or_wholly_cached(self):
        stages = (("roads", "roads", "share MB", 10.0), ("input", "input", "share MB", 10.0),
                  ("layout", "layout", "part MB", 1.0), ("assemble", "assemble", "MB", 1.0))
        t = P.Tracker(stages, sink=self.lines.append, every=0, status_file=None, timings_file=self.timings)
        t.plan("roads", 20, cached=0)           # computed in full: its rate
        t.plan("input", 0, cached=40)           # from the cache: its cached rate
        t.plan("layout", 10, cached=10)         # partly cached: neither
        t.plan("assemble", 50)                  # not cacheable: its rate
        for key, seconds in (("roads", 100), ("input", 4), ("layout", 300), ("assemble", 75)):
            t.start(key, 1)
            t.stages[key].started -= seconds
            t.finish(key)
        t.close()
        with open(self.timings) as f:
            data = json.load(f)
        self.assertEqual(set(data), {"roads", "input", "assemble"})
        self.assertAlmostEqual(data["roads"]["rate"], 5, delta=0.1)
        self.assertAlmostEqual(data["input"]["cached_rate"], 0.1, delta=0.01)
        self.assertNotIn("rate", data["input"])
        self.assertAlmostEqual(data["assemble"]["rate"], 1.5, delta=0.05)
        again = P.Tracker(stages, sink=self.lines.append, every=0, status_file=None, timings_file=self.timings)
        self.assertAlmostEqual(again.stages["input"].cached_rate, 0.1, delta=0.01)
        self.assertEqual(again.stages["input"].rate, 10.0)
        again.close()
        # a cacheable stage that did not say what was cached gives no rate
        t = P.Tracker(stages, sink=self.lines.append, every=0, status_file=None, timings_file=self.timings)
        t.plan("layout", 10)
        t.start("layout", 1)
        t.stages["layout"].started -= 300
        t.finish("layout")
        t.close()
        with open(self.timings) as f:
            self.assertNotIn("layout", json.load(f))

    def test_a_restart_counts_what_the_last_run_finished_as_cached(self):
        stages = (("roads", "roads", "share MB", 10.0), ("layout", "layout", "part MB", 1.0),
                  ("map", "map", "extract MB", 1.0))
        t = P.Tracker(stages, sink=self.lines.append, every=0, status_file=self.status, timings_file=None)
        for key in ("roads", "layout", "map"):
            t.plan(key, 100)
        t.start("roads", 4)
        t.finish("roads")
        t.start("layout", 4)
        t.advance("layout", 1)                  # stopped a quarter through the layout
        t.close()
        again = P.Tracker(stages, sink=self.lines.append, every=0, status_file=self.status, timings_file=None)
        for key in ("roads", "layout", "map"):
            again.plan(key, 100)
        st = again.stages
        self.assertEqual((st["roads"].scale, st["roads"].cached), (0.0, 100.0))
        self.assertEqual((st["layout"].scale, st["layout"].cached), (75.0, 25.0))
        self.assertEqual((st["map"].scale, st["map"].cached), (100.0, 0.0))     # not reached before
        again.plan("roads", 100, cached=40)     # the stage says how much really is
        self.assertEqual((st["roads"].scale, st["roads"].cached), (100.0, 40.0))
        again.close()

    def test_parallel_scale(self):
        self.assertEqual(P.parallel_scale([], 4), 0.0)
        self.assertEqual(P.parallel_scale([10, 10, 10, 10], 2), 20.0)       # two each
        self.assertEqual(P.parallel_scale([100, 10, 10], 11), 100.0)       # the largest
        self.assertEqual(P.parallel_scale([30, 30], 11), 30.0)             # fewer units than workers

    def test_routing_planned_from_the_parts(self):
        from ntg1 import osm_country as oc
        t = P.Tracker(sink=self.lines.append, every=0, status_file=None, timings_file=None)
        sizes = {"ED722_AA00": 100.0, "ED722_AA01": 10.0, "ED722_AA02": 10.0}
        oc._plan_routing(t, sizes, [("AA00", "ZZ00")], workers=2)
        st = t.stages
        self.assertEqual(st["roads"].scale, 110.0)          # 220 MB on 2 workers, with the half
        self.assertEqual(st["layout"].scale, 220.0)         # one tile after another
        self.assertEqual(st["split"].scale, 100.0)
        self.assertEqual(st["level2"].scale, 1.0)
        t.close()

    def test_heartbeat(self):
        t = P.Tracker(STAGES, sink=self.lines.append, every=0.05, status_file=None, timings_file=None)
        t.plan("a", 1)
        t.start("a", 2)
        with mock.patch.object(P, "memory", return_value={"own": None}):
            time.sleep(0.2)
        t.close()
        # the thread checks at most every 10 s; with ``every`` < 10 it checks every ``every``
        self.assertTrue(any("stage a 0/2" in line for line in self.lines))

    def test_memory(self):
        m = P.memory()
        if os.name == "posix":
            self.assertGreater(m["own"], 0)


class SearchHookTests(unittest.TestCase):
    def test_transit_links_count_every_source(self):
        from ntg1 import higher_levels as hl
        from ntg1.local_records import GLink, Graph
        # a ladder of links between border nodes
        links, xy = {}, {}
        for k in range(40):
            xy[("n", k)] = (k * 100.0, 0.0)
            xy[("m", k)] = (k * 100.0, 100.0)
        word = 0
        i = 0
        for k in range(39):
            for a, b in ((("n", k), ("n", k + 1)), (("m", k), ("m", k + 1)), (("n", k), ("m", k))):
                links[i] = GLink(i, a, b, word, ())
                i += 1
        graph = Graph(links, xy)
        graph.border = set(xy)                  # 80 sources: the searches go in parts

        class Tables:
            auxiliaryValues = [0.0] * 16

        counts = {"added": 0, "done": 0}

        def hook(done=0, added=0):
            counts["added"] += added
            counts["done"] += done
        saved = hl.WORKERS
        try:
            for workers in (1, 3):
                hl.WORKERS = workers
                counts["added"] = counts["done"] = 0
                with mock.patch.object(hl, "link_costs", return_value={i: 1.0 + (i % 7) for i in links}):
                    plain = hl.transit_links(graph, Tables, (7,))
                    hl.PROGRESS = hook
                    try:
                        counted = hl.transit_links(graph, Tables, (7,))
                    finally:
                        hl.PROGRESS = None
                self.assertEqual(plain, counted)
                self.assertEqual(counts["added"], 80)
                self.assertEqual(counts["done"], 80)
        finally:
            hl.WORKERS = saved


if __name__ == "__main__":
    unittest.main()
