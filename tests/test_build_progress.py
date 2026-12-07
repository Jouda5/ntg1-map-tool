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
        # a: 120 s more at its own speed; b: its estimate scaled by a's speed (12x slower)
        self.assertAlmostEqual(eta, 120 + 30 * (120 / 5), delta=2)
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
