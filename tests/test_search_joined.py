"""The compiled search with runs of links joined (``route_search.c``,
``native.search_joined``) against the search on the arrays: the same marks, link for
link, with routes of the same cost as well."""
from __future__ import annotations

import ctypes
import os
import random
import unittest
from array import array
from unittest import mock

from ntg1 import higher_levels as hl
from ntg1 import native
from ntg1.local_records import GLink, Graph
from tests.test_group_packed import TUNNEL, WORDS, lattice, packed, tables


def needs_joined(test):
    if native.search_joined() is None:
        test.skipTest("the route search is not compiled, or older than the joined search (python3 -m ntg1 build-native)")


def roads(rnd, size=7, exact=False):
    """A lattice of roads, each cut into one to six links at nodes where nothing else
    meets (the runs a network of level 2 is made of), with tunnels, one-way and closed
    links, a few dead ends and a ring that hangs on nothing. ``exact``: every node on its
    place, so that many routes cost the same to the last bit."""
    links, xy = {}, {}

    def road(a, b, name):
        pieces = rnd.randint(1, 6)
        word = rnd.choice(WORDS)
        before = a
        for k in range(1, pieces + 1):
            if k == pieces:
                node = b
            else:
                node = (name, k)
                f = k / pieces
                off = 0.0 if exact else rnd.uniform(-40, 40)
                xy[node] = (xy[a][0] + f * (xy[b][0] - xy[a][0]) + off, xy[a][1] + f * (xy[b][1] - xy[a][1]) - off)
            i = (name, k)
            # mostly one word along a road, so that its nodes stay plain in every part
            links[i] = GLink(i, before, node, word if rnd.random() < 0.8 else rnd.choice(WORDS),
                             TUNNEL if rnd.random() < 0.08 else ())
            before = node
    for x in range(size):
        for y in range(size):
            xy[(x, y)] = (1500.0 * x + (0.0 if exact else rnd.uniform(-200, 200)),
                          1500.0 * y + (0.0 if exact else rnd.uniform(-200, 200)))
    for x in range(size):
        for y in range(size):
            for dx, dy in ((1, 0), (0, 1), (1, 1)):
                if x + dx < size and y + dy < size and rnd.random() < (0.85 if dx + dy == 1 else 0.12):
                    road((x, y), (x + dx, y + dy), (x, y, dx, dy))
    for k in range(4):                              # dead ends
        a = (rnd.randrange(size), rnd.randrange(size))
        xy[("end", k)] = (xy[a][0] + 300.0, xy[a][1] + 310.0)
        road(a, ("end", k), ("dead", k))
    ring = [("ring", k) for k in range(5)]          # a ring of plain nodes only
    for k, n in enumerate(ring):
        xy[n] = (-3000.0 + 100.0 * (k % 3), -3000.0 + 100.0 * (k // 2))
    for k, n in enumerate(ring):
        links[("ring", k)] = GLink(("ring", k), n, ring[(k + 1) % 5], WORDS[0], ())
    g = Graph(links, xy)
    border = {(0, y) for y in range(size)} | {(size - 1, y) for y in range(size)} | {(3, 0), (2, size - 1)}
    border |= {n for n in xy if isinstance(n[0], tuple) and rnd.random() < 0.03}     # some in the middle of a road
    g.border = {n for n in border if n in g.at}
    return g


def marks_of(net, t, levels, avoid, mode):
    with mock.patch.dict(os.environ, {"NTG1_SEARCH": mode}):
        return hl.transit_marks(net(), t, levels, avoid)


class SearchJoinedTests(unittest.TestCase):
    def setUp(self):
        self.saved = list(hl.JOINED)

    def tearDown(self):
        hl.JOINED[:] = self.saved

    def test_the_marks_of_the_search_on_the_arrays(self):
        needs_joined(self)
        marked = 0
        hl.JOINED[:] = [0, 0]
        for seed in range(16):
            rnd = random.Random(seed)
            g, t = roads(rnd), tables(rnd)
            for levels, avoid in ((hl.ALL_LEVELS, True), ((7,), False), ((7, 2), True)):
                want = marks_of(lambda: packed(g), t, levels, avoid, "arrays")
                for mode in ("", "both", "plan"):
                    self.assertEqual(marks_of(lambda: packed(g), t, levels, avoid, mode), want, (seed, levels, mode))
                marked += sum(want)
        self.assertGreater(marked, 3000)
        self.assertGreater(hl.JOINED[0], 1000)
        self.assertLess(hl.JOINED[1], hl.JOINED[0] // 20)      # hardly a source left to the plan

    def test_the_lattice_of_the_other_tests(self):
        needs_joined(self)
        for seed in range(8):
            rnd = random.Random(seed)
            g, t = lattice(rnd, 14), tables(rnd)
            want = marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, "arrays")
            self.assertEqual(marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, ""), want, seed)

    def test_routes_of_the_same_cost(self):
        """Every node on its place: many routes cost the same to the last bit, and the one
        taken goes by the order of the queue of the search as it was. The joined search
        works that order out from the costs (``first`` and ``settle``, route_search.c):
        the same marks, and no source left to the plan. (Before Jan 1 such a source was
        left to it: more than 50 of these.)"""
        needs_joined(self)
        hl.JOINED[:] = [0, 0]
        for seed in range(8):
            rnd = random.Random(200 + seed)
            g = roads(rnd, exact=True)
            t = tables(rnd)
            if seed % 2:
                for i, l in list(g.links.items()):          # one word: nothing but the way tells two routes apart
                    g.links[i] = GLink(i, l.a, l.b, WORDS[0], ())
                g = with_border(Graph(g.links, g.xy), g.border)
            want = marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, "arrays")
            for mode in ("", "both"):
                self.assertEqual(marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, mode), want, (seed, mode))
        self.assertGreater(hl.JOINED[0], 500)
        self.assertEqual(hl.JOINED[1], 0)

    def test_turn_restrictions(self):
        needs_joined(self)
        marked = changed = 0
        for seed in range(8):
            rnd = random.Random(300 + seed)
            g, t = roads(rnd), tables(rnd)
            forbidden = {(n, i, j) for n, at in g.at.items() for i, _ in at for j, _ in at
                         if i != j and rnd.random() < (0.03 if isinstance(n[0], tuple) else 0.12)}
            number = {n: k for k, n in enumerate(g.at)}
            index = {i: k for k, i in enumerate(g.links)}

            def net():
                out = packed(g)
                for n, i, j in sorted(forbidden, key=str):
                    out.forbid(number[n], index[i], index[j])
                return out
            for levels, avoid in ((hl.ALL_LEVELS, True), ((7,), False)):
                want = marks_of(net, t, levels, avoid, "arrays")
                changed += want != marks_of(lambda: packed(g), t, levels, avoid, "arrays")
                for mode in ("", "both"):
                    self.assertEqual(marks_of(net, t, levels, avoid, mode), want, (seed, levels, mode))
                marked += sum(want)
        self.assertGreater(marked, 1000)
        self.assertGreater(changed, 8)                  # the forbidden turns do change the routes

    def test_it_is_used_and_can_be_left_out(self):
        needs_joined(self)
        rnd = random.Random(5)
        g, t = roads(rnd), tables(rnd)
        new, search, free, size, what = native.search_joined()
        plan = native.search_plan()
        calls, planned = [], []

        def counted(*args):
            calls.append(args[2])
            return search(*args)

        def counted_plan(*args):
            planned.append(args[2])
            return plan[1](*args)
        want = marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, "arrays")
        with mock.patch.object(native, "search_joined", lambda: (new, counted, free, size, what)), \
                mock.patch.object(native, "search_plan", lambda: (plan[0], counted_plan, plan[2], plan[3])):
            self.assertEqual(marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, ""), want)
            self.assertGreater(sum(calls), 100)
            self.assertLess(sum(planned), sum(calls) // 10)
            for mode in ("plan", "arrays"):
                calls.clear()
                self.assertEqual(marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, mode), want)
                self.assertEqual(calls, [])
        with mock.patch.object(native, "search_joined", lambda: None):       # a library built before it
            self.assertEqual(marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, ""), want)

    def test_in_threads_the_same(self):
        needs_joined(self)
        rnd = random.Random(78)
        g, t = roads(rnd, 9), tables(rnd)
        want = marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, "arrays")
        saved = hl.WORKERS, hl.THREADS
        counted = []
        try:
            for workers, threads in ((1, 5), (3, None), (1, 1), (4, 2)):
                hl.WORKERS, hl.THREADS = workers, threads
                for hook in (None, lambda done=0, added=0: counted.append((done, added))):
                    with mock.patch.object(hl, "PROGRESS", hook):
                        for mode in ("", "both"):
                            self.assertEqual(marks_of(lambda: packed(g), t, hl.ALL_LEVELS, True, mode), want,
                                             (workers, threads, mode))
        finally:
            hl.WORKERS, hl.THREADS = saved
        self.assertEqual(sum(d for d, _ in counted), sum(a for _, a in counted))    # every search counted once

    def test_the_runs_of_a_plan(self):
        """A road of five links between two ends, a side road of two from its middle to a
        third end, and a one-way dead end: the heads, steps and edges of the plan, the
        marks from every end, and the nodes that stay their own."""
        needs_joined(self)
        new, search, free, size, what = native.search_joined()
        i32, dbl, u8 = ctypes.c_int32, ctypes.c_double, ctypes.c_uint8

        def ptr(values, kind):
            return ctypes.cast((kind * max(1, len(values))).from_buffer(values), ctypes.POINTER(kind))
        # nodes 0-5 along the road, 6 and 7 on the side road (2 - 6 - 7), 8 behind a one-way (4 -> 8)
        pairs = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (2, 6), (6, 7), (4, 8)]
        one_way = {7}
        st_link, st_exit, st_head, st_rate = array("i"), array("i"), array("d"), array("d")
        entered, arrive = [[] for _ in range(9)], [[] for _ in range(9)]
        for k, (a, b) in enumerate(pairs):
            for frm, to in ((a, b),) if k in one_way else ((a, b), (b, a)):
                s = len(st_link)
                st_link.append(k)
                st_exit.append(to)
                st_head.append(10.0 * to - 7.0 * frm)
                st_rate.append(0.5)
                entered[frm].append(s)
                arrive[to].append(s)
        en_ptr, en_state, en_cost = array("i", [0]), array("i"), array("d")
        ar_ptr, ar_state = array("i", [0]), array("i")
        for n in range(9):
            en_state.extend(entered[n])
            en_cost.extend(100.0 + st_link[s] for s in entered[n])
            en_ptr.append(len(en_state))
            ar_state.extend(arrive[n])
            ar_ptr.append(len(ar_state))
        fixed = (9, len(st_link), ptr(st_link, i32), ptr(st_exit, i32), ptr(st_head, dbl), ptr(st_rate, dbl),
                 ptr(en_ptr, i32), ptr(en_state, i32), ptr(en_cost, dbl), ptr(ar_ptr, i32), ptr(ar_state, i32))
        ends = array("i", [0, 5, 7])
        plan = ctypes.c_void_p()
        self.assertEqual(new(*fixed, None, None, None, None, ptr(ends, i32), 3, ctypes.byref(plan)), 0)
        # heads: entered at 0 (1), 5 (1), 7 (1), 2 (3), 4 (3: one into the dead end); 8 has none (one-way)
        self.assertEqual(what(plan, 0), 9)
        self.assertEqual(what(plan, 3), 15)
        self.assertEqual(what(plan, 1), 15 - 9)             # every other state is a step of one run
        self.assertEqual(size(plan), 9 * 40)
        marks, redo = (u8 * 8)(), (u8 * 3)()
        self.assertEqual(search(plan, ptr(ends, i32), 3, ptr(ends, i32), 3, marks, redo), 0)
        self.assertEqual(bytes(marks), b"\x01\x01\x01\x01\x01\x01\x01\x00")
        self.assertEqual(bytes(redo), b"\x00\x00\x00")
        free(plan)
        # the part without the side road: node 2 is plain now, and the road one run each way
        kept = array("B", [1, 1, 1, 1, 1, 0, 0, 1])
        ends = array("i", [0, 5])
        self.assertEqual(new(*fixed, ptr(kept, u8), None, None, None, ptr(ends, i32), 2, ctypes.byref(plan)), 0)
        self.assertEqual((what(plan, 0), what(plan, 3)), (5, 11))
        marks, redo = (u8 * 8)(), (u8 * 2)()
        self.assertEqual(search(plan, ptr(ends, i32), 2, ptr(ends, i32), 2, marks, redo), 0)
        self.assertEqual(bytes(marks), b"\x01\x01\x01\x01\x01\x00\x00\x00")
        free(plan)
        # a forbidden turn at node 3 keeps it out of the runs; and it is obeyed
        fb_ptr = array("i", [0, 0, 0, 0, 1, 1, 1, 1, 1, 1])
        fb_from, fb_to = array("i", [2]), array("i", [3])
        self.assertEqual(new(*fixed, ptr(kept, u8), ptr(fb_ptr, i32), ptr(fb_from, i32), ptr(fb_to, i32),
                             ptr(ends, i32), 2, ctypes.byref(plan)), 0)
        self.assertEqual(what(plan, 0), 7)
        marks, redo = (u8 * 8)(), (u8 * 2)()
        self.assertEqual(search(plan, ptr(ends, i32), 2, ptr(ends, i32), 2, marks, redo), 0)
        self.assertEqual(bytes(marks), b"\x01\x01\x01\x01\x01\x00\x00\x00")      # still the way back, 5 to 0
        marks = (u8 * 8)()
        self.assertEqual(search(plan, ptr(ends, i32), 1, ptr(ends, i32), 2, marks, redo), 0)
        self.assertEqual(bytes(marks), bytes(8))                                 # none from 0 to 5
        free(plan)

    def test_no_plan_of_a_state_entered_twice(self):
        needs_joined(self)
        new, search, free, size, what = native.search_joined()
        i32, dbl = ctypes.c_int32, ctypes.c_double

        def ptr(values, kind):
            return ctypes.cast((kind * len(values)).from_buffer(values), ctypes.POINTER(kind))
        st_link, st_exit = array("i", [0, 0]), array("i", [1, 0])
        st_head, st_rate = array("d", [0.0, 180.0]), array("d", [1.0, 1.0])
        ar_ptr, ar_state = array("i", [0, 1, 2]), array("i", [1, 0])
        ends = array("i", [0, 1])
        for en_ptr, en_state, en_cost, n_ends, want in (
                (array("i", [0, 1, 2]), array("i", [0, 1]), array("d", [5.0, 5.0]), 2, 0),
                (array("i", [0, 2, 3]), array("i", [0, 1, 1]), array("d", [5.0, 5.0, 5.0]), 2, -2),
                (array("i", [0, 1, 2]), array("i", [0, 7]), array("d", [5.0, 5.0]), 2, -2)):
            plan = ctypes.c_void_p()
            rc = new(2, 2, ptr(st_link, i32), ptr(st_exit, i32), ptr(st_head, dbl), ptr(st_rate, dbl),
                     ptr(en_ptr, i32), ptr(en_state, i32), ptr(en_cost, dbl), ptr(ar_ptr, i32), ptr(ar_state, i32),
                     None, None, None, None, ptr(ends, i32), n_ends, ctypes.byref(plan))
            self.assertEqual(rc, want)
            self.assertEqual(bool(plan), not rc)
            if not rc:
                free(plan)


def with_border(g, border):
    g.border = set(border)
    return g
