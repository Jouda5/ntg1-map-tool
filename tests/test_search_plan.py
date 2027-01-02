"""The compiled search on a plan of a part of a network (``route_search.c``,
``native.search_plan``) against the search on the arrays, the threads of the compiled
searches (``higher_levels.THREADS``) and the collector in a tile's job
(``osm_xac._collector_off``)."""
from __future__ import annotations

import ctypes
import gc
import os
import random
import unittest
from array import array
from unittest import mock

from ntg1 import higher_levels as hl
from ntg1 import memory
from ntg1 import native
from ntg1 import osm_xac as ox
from tests.test_group_packed import lattice, packed, tables


def needs_plan(test):
    if native.search_plan() is None:
        test.skipTest("the route search is not compiled (python3 -m ntg1 build-native)")


class SearchPlanTests(unittest.TestCase):
    def test_the_marks_of_the_search_on_the_arrays(self):
        needs_plan(self)
        marked = 0
        for seed in range(12):
            rnd = random.Random(seed)
            g, t = lattice(rnd, 14), tables(rnd)
            for levels, avoid in ((hl.ALL_LEVELS, True), ((7,), False), ((7, 2), True)):
                with mock.patch.dict(os.environ, {"NTG1_SEARCH": "arrays"}):
                    want = hl.transit_marks(packed(g), t, levels, avoid)
                for mode in ("plan", ""):
                    with mock.patch.dict(os.environ, {"NTG1_SEARCH": mode}):
                        self.assertEqual(hl.transit_marks(packed(g), t, levels, avoid), want, (seed, levels, avoid))
                with mock.patch.dict(os.environ, {"NTG1_SEARCH": "both"}):
                    self.assertEqual(hl.transit_marks(packed(g), t, levels, avoid), want, (seed, levels, avoid))
                marked += sum(want)
        self.assertGreater(marked, 1000)

    def test_routes_of_the_same_cost(self):
        """Every node on its lattice place: many routes cost the same to the last bit,
        and the one taken goes by the order of the links and of the pushes."""
        needs_plan(self)
        for seed in range(6):
            rnd = random.Random(100 + seed)
            g, t = lattice(rnd, 12), tables(rnd)
            for n in g.xy:
                g.xy[n] = (500.0 * n[0], 500.0 * n[1])
            with mock.patch.dict(os.environ, {"NTG1_SEARCH": "arrays"}):
                want = hl.transit_marks(packed(g), t, hl.ALL_LEVELS, True)
            for mode in ("plan", ""):
                with mock.patch.dict(os.environ, {"NTG1_SEARCH": mode}):
                    self.assertEqual(hl.transit_marks(packed(g), t, hl.ALL_LEVELS, True), want, seed)

    def test_the_plan_is_used(self):
        needs_plan(self)
        rnd = random.Random(5)
        g, t = lattice(rnd), tables(rnd)
        new, search, free, size = native.search_plan()
        calls = []

        def counted(*args):
            calls.append(args[2])
            return search(*args)
        with mock.patch.object(native, "search_plan", lambda: (new, counted, free, size)), \
                mock.patch.dict(os.environ, {"NTG1_SEARCH": "plan"}):      # without: with runs joined first
            hl.transit_marks(packed(g), t, hl.ALL_LEVELS, True)
        self.assertGreater(sum(calls), 100)
        calls.clear()
        with mock.patch.object(native, "search_plan", lambda: (new, counted, free, size)), \
                mock.patch.dict(os.environ, {"NTG1_SEARCH": "arrays"}):
            hl.transit_marks(packed(g), t, hl.ALL_LEVELS, True)
        self.assertEqual(calls, [])

    def test_a_library_without_the_plan(self):
        needs_plan(self)
        rnd = random.Random(6)
        g, t = lattice(rnd), tables(rnd)
        want = hl.transit_marks(packed(g), t, hl.ALL_LEVELS, True)
        with mock.patch.object(native, "search_plan", lambda: None):
            self.assertEqual(hl.transit_marks(packed(g), t, hl.ALL_LEVELS, True), want)

    def test_no_plan_of_a_state_entered_twice(self):
        """A state in two nodes' lists has no one run: the plan is refused (-2) and
        ``transit_marks`` searches on the arrays."""
        needs_plan(self)
        new, search, free, size = native.search_plan()
        i32, dbl, u8 = ctypes.c_int32, ctypes.c_double, ctypes.c_uint8

        def ptr(values, kind):
            return ctypes.cast((kind * len(values)).from_buffer(values), ctypes.POINTER(kind))
        # two nodes, one link both ways: states 0 (entered at node 0) and 1 (at node 1)
        st_link, st_exit = array("i", [0, 0]), array("i", [1, 0])
        st_head, st_rate = array("d", [0.0, 180.0]), array("d", [1.0, 1.0])
        ar_ptr, ar_state = array("i", [0, 1, 2]), array("i", [1, 0])
        for en_ptr, en_state, en_cost, want in (
                (array("i", [0, 1, 2]), array("i", [0, 1]), array("d", [5.0, 5.0]), 0),
                (array("i", [0, 2, 3]), array("i", [0, 1, 1]), array("d", [5.0, 5.0, 5.0]), -2),
                (array("i", [0, 1, 2]), array("i", [0, 7]), array("d", [5.0, 5.0]), -2)):
            plan = ctypes.c_void_p()
            rc = new(2, 2, ptr(st_link, i32), ptr(st_exit, i32), ptr(st_head, dbl), ptr(st_rate, dbl),
                     ptr(en_ptr, i32), ptr(en_state, i32), ptr(en_cost, dbl), ptr(ar_ptr, i32), ptr(ar_state, i32),
                     None, ctypes.byref(plan))
            self.assertEqual(rc, want)
            if rc:
                self.assertFalse(plan)
                continue
            self.assertEqual(size(plan), 2 * 20)
            marks = (u8 * 1)()
            nodes = array("i", [0, 1])
            self.assertEqual(search(plan, ptr(nodes, i32), 2, ptr(nodes, i32), 2, marks), 0)
            self.assertEqual(bytes(marks), b"\x01")
            free(plan)

    def test_turn_restrictions_on_the_plan(self):
        """A plan made with the forbidden turns (``ntg1_plan_new_2``) marks what the search
        on the arrays with them (``ntg1_through_turns_1``) marks; a library without that
        plan searches on the arrays (master's plan had no turns, PR 34's search no plan)."""
        needs_plan(self)
        if native.search_plan_turns() is None or native.through_turns() is None:
            self.skipTest("the route search is older than turn restrictions on a plan (python3 -m ntg1 build-native)")
        made, marked = [], 0
        real = native.search_plan_turns()

        def counted(*args):
            made.append(1)
            return real(*args)
        for seed in range(8):
            rnd = random.Random(400 + seed)
            g, t = lattice(rnd, 14), tables(rnd)
            forbidden = {(n, i, j) for n, at in g.at.items() for i, _ in at for j, _ in at
                         if i != j and rnd.random() < 0.25}
            number = {n: k for k, n in enumerate(g.at)}
            index = {i: k for k, i in enumerate(g.links)}

            def net():
                out = packed(g)
                for n, i, j in sorted(forbidden):
                    out.forbid(number[n], index[i], index[j])
                return out
            for levels, avoid in ((hl.ALL_LEVELS, True), ((7,), False), ((7, 2), True)):
                with mock.patch.dict(os.environ, {"NTG1_SEARCH": "arrays"}):
                    want = hl.transit_marks(net(), t, levels, avoid)
                self.assertNotEqual(want, hl.transit_marks(packed(g), t, levels, avoid), (seed, levels))
                with mock.patch.object(native, "search_plan_turns", lambda: counted):
                    for mode in ("plan", "", "both"):
                        with mock.patch.dict(os.environ, {"NTG1_SEARCH": mode}):
                            self.assertEqual(hl.transit_marks(net(), t, levels, avoid), want, (seed, levels, mode))
                with mock.patch.object(native, "search_plan_turns", lambda: None):
                    self.assertEqual(hl.transit_marks(net(), t, levels, avoid), want, (seed, levels))
                marked += sum(want)
        self.assertGreater(len(made), 20)
        self.assertGreater(marked, 1000)

    def test_in_threads_the_same(self):
        needs_plan(self)
        rnd = random.Random(78)
        g, t = lattice(rnd, 16), tables(rnd)
        plain = hl.transit_marks(packed(g), t, hl.ALL_LEVELS, True)
        saved = hl.WORKERS, hl.THREADS
        try:
            for workers, threads in ((1, 5), (3, None), (1, 1), (4, 2)):
                hl.WORKERS, hl.THREADS = workers, threads
                for mode in ("", "both", "arrays"):
                    with mock.patch.dict(os.environ, {"NTG1_SEARCH": mode}):
                        self.assertEqual(hl.transit_marks(packed(g), t, hl.ALL_LEVELS, True), plain, (workers, threads))
        finally:
            hl.WORKERS, hl.THREADS = saved


class ThreadsTests(unittest.TestCase):
    def test_the_processors_but_one_or_as_told(self):
        with mock.patch.dict(os.environ, {"NTG1_SEARCH_THREADS": ""}):
            with mock.patch.object(os, "cpu_count", lambda: 24):
                self.assertEqual(hl.search_threads(), 23)
            with mock.patch.object(os, "cpu_count", lambda: 1):
                self.assertEqual(hl.search_threads(), 1)
            with mock.patch.object(os, "cpu_count", lambda: None):
                self.assertEqual(hl.search_threads(), 1)
        with mock.patch.dict(os.environ, {"NTG1_SEARCH_THREADS": "5"}):
            self.assertEqual(hl.search_threads(), 5)
        with mock.patch.dict(os.environ, {"NTG1_SEARCH_THREADS": "many"}), mock.patch.object(os, "cpu_count", lambda: 8):
            self.assertEqual(hl.search_threads(), 7)

    def test_as_many_as_the_memory_holds(self):
        g = 1 << 30
        saved = hl.WORKERS, hl.THREADS
        try:
            hl.WORKERS = 3
            # three run in any case, as before; more as the memory holds them
            for threads, free, each, want in ((None, 20 * g, g, 3), (None, g, g, 3), (12, 20 * g, g, 12),
                                              (12, 8 * g, g, 6), (12, 8 * g, 0, 12), (12, g, g, 3), (12, 4 * g, g, 3),
                                              (12, None, g, 12), (1, 20 * g, g, 1), (2, g, g, 2)):
                hl.THREADS = threads
                with mock.patch.object(memory, "available", lambda free=free: free), \
                        mock.patch.object(memory, "reserve", lambda: 2 * g):
                    self.assertEqual(hl._threads(each), want, (threads, free, each))
        finally:
            hl.WORKERS, hl.THREADS = saved

    def test_a_worker_process_searches_alone(self):
        saved = hl.WORKERS, hl.THREADS
        was = gc.isenabled()
        try:
            hl.WORKERS, hl.THREADS = 6, 23
            ox._in_worker()
            self.assertEqual(hl._threads(1), 1)
        finally:
            hl.WORKERS, hl.THREADS = saved
            if was:
                gc.enable()


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.was = gc.isenabled()
        gc.enable()

    def tearDown(self):
        (gc.enable if self.was else gc.disable)()

    def test_off_for_a_job_in_this_process_and_on_again(self):
        seen = []

        def job(x):
            seen.append(gc.isenabled())
            if x == 2:
                raise ValueError(x)
            return x
        with mock.patch.dict(os.environ, {"NTG1_COLLECTOR": ""}):
            self.assertEqual(ox._run(job, [0, 1], 1), [0, 1])
            self.assertTrue(gc.isenabled())
            with self.assertRaises(ValueError):
                ox._run(job, [2], 1)
            self.assertTrue(gc.isenabled())
        self.assertEqual(seen, [False, False, False])

    def test_a_collector_that_was_off_stays_off(self):
        gc.disable()
        with mock.patch.dict(os.environ, {"NTG1_COLLECTOR": ""}):
            self.assertFalse(ox._collector_off())
            ox._run(lambda x: x, [0], 1)
        self.assertFalse(gc.isenabled())

    def test_left_on_when_asked(self):
        with mock.patch.dict(os.environ, {"NTG1_COLLECTOR": "on"}):
            self.assertFalse(ox._collector_off())
            self.assertEqual(ox._run(lambda x: gc.isenabled(), [0], 1), [True])
        self.assertTrue(gc.isenabled())

    @unittest.skipUnless(memory.can_fork(), "no fork on this system")
    def test_off_in_a_forked_job(self):
        with mock.patch.dict(os.environ, {"NTG1_COLLECTOR": ""}):
            self.assertEqual(ox._run(_collector_is_on, [0, 1, 2], 2), [False, False, False])
        with mock.patch.dict(os.environ, {"NTG1_COLLECTOR": "on"}):
            self.assertEqual(ox._run(_collector_is_on, [0, 1, 2], 2), [True, True, True])
        self.assertTrue(gc.isenabled())


def _collector_is_on(_item) -> bool:
    return gc.isenabled()


if __name__ == "__main__":
    unittest.main()
