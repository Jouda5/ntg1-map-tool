"""ntg1.memory: the computer's memory and forked jobs that fit in it (Dec 7: the Benelux
build's workers took 84 GB on a 48 GB Mac)."""
import multiprocessing
import os
import signal
import sys
import tempfile
import time
import unittest

from ntg1 import memory as M

GB = M.GB
CAN_FORK = M.can_fork()          # NTG1_NO_FORK=1: as on Windows


def _square(x):
    return x * x


def _darwin_freed_block():
    """(task_info's return code, this process's reusable bytes, how much its footprint
    fell) after a 300 MB block is freed, in a process of its own (macOS). Where the
    allocator keeps a freed large block mapped, the reusable bytes are about 300 MB; where
    it gives the block back at once (GitHub's macOS 15 runners, Dec 21), they are 0 and
    the footprint falls just the same."""
    import subprocess
    code = ("import sys, ctypes; sys.path.insert(0, %r); from ntg1 import memory as M; "
            "libc = M._libc(); libc.mach_task_self.restype = ctypes.c_uint32; "
            "info = (ctypes.c_uint64 * 64)(); count = ctypes.c_uint32(128); "
            "block = bytearray(b'\x01') * (300 << 20); held = M.footprint(); del block; "
            "rc = libc.task_info(libc.mach_task_self(), 22, ctypes.byref(info), ctypes.byref(count)); "
            "print(rc, int(info[10]), held - M.footprint())"
            % os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    rc, reusable, fell = map(int, subprocess.run([sys.executable, "-c", code], capture_output=True,
                                                 text=True, check=True).stdout.split())
    return rc, reusable, fell


def _fail(x):
    if x == 2:
        raise ValueError("bad item %d" % x)
    return x


def _span(x):
    t = time.time()
    time.sleep(0.3)
    return t, time.time()


def _held(x):
    # outlives the first look at the memory (TICK after the jobs start) with room to
    # spare for a slow runner's forks: a job that ends before it is looked at is not
    # counted, and on a busy macOS runner all three _span jobs once ended unseen
    # (app-v0.2.1, Dec 21: "0 != 1")
    t = time.time()
    time.sleep(3 * M.TICK)
    return t, time.time()


def _slow(x):
    time.sleep(1.0 if x else 2.0)
    return x


def _dies_once(path):
    if not os.path.exists(path):
        open(path, "w").close()
        os.kill(os.getpid(), signal.SIGKILL)
    return "again"


def _always_dies(x):
    os.kill(os.getpid(), signal.SIGKILL)


class TestComputer(unittest.TestCase):
    def test_numbers_of_this_computer(self):
        total = M.total()
        self.assertGreater(total or 1, 0)
        free = M.available()
        if free is not None:
            self.assertLessEqual(free, total)
        if M.footprint() is not None:
            # in a process of its own: after a long run of tests the allocator holds freed
            # memory that still counts, and 200 MB more are taken from it (the footprint
            # read the same to the byte before and after, Dec 15)
            import subprocess
            import sys
            code = ("import sys; sys.path.insert(0, %r); from ntg1 import memory as M; own = M.footprint(); "
                    "block = bytearray(b'\\x01') * (200 << 20); print(own, M.footprint())"
                    % os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
            own, more = map(int, subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                                                check=True).stdout.split())
            self.assertGreater(own, 1 << 20)
            self.assertGreater(more, own + (150 << 20))

    def _needs_reusable_pages(self):
        """Skip where this macOS gives a freed large block straight back: then a process
        holds no reusable pages and there is nothing to count or give back. The counter
        must still read, and the block must really have gone (the footprint fell)."""
        rc, reusable, fell = _darwin_freed_block()
        self.assertEqual(rc, 0)                                 # task_info works here
        if reusable < 250 << 20:
            self.assertGreater(fell, 250 << 20)                 # gone, not held somewhere else
            self.skipTest("this macOS gives a freed large block back at once (%d bytes reusable)" % reusable)

    @unittest.skipUnless(sys.platform == "darwin", "macOS keeps freed large blocks as reusable pages")
    def test_what_a_process_freed_is_available(self):
        # in a process of its own: a large block freed stays mapped, and is not counted as used
        self._needs_reusable_pages()
        import subprocess
        code = ("import sys; sys.path.insert(0, %r); from ntg1 import memory as M; a = M._darwin_reusable(); "
                "block = bytearray(b'\x01') * (300 << 20); b = M._darwin_reusable(); held = M.footprint(); "
                "del block; print(a, b, M._darwin_reusable(), held, M.footprint())"
                % os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        before, holding, after, held, freed = map(int, subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.split())
        self.assertLess(before, 50 << 20)
        self.assertLess(holding, 50 << 20)
        self.assertGreater(after, 250 << 20)
        self.assertGreater(held, freed + (250 << 20))

    @unittest.skipUnless(sys.platform == "darwin", "macOS keeps freed large blocks as reusable pages")
    def test_a_process_gives_back_what_it_freed(self):
        # no other process can know of a process's reusable pages: one that waits for
        # another gives them back first (``apart``), or the other sees so much less memory
        self._needs_reusable_pages()
        import subprocess
        code = ("import sys; sys.path.insert(0, %r); from ntg1 import memory as M; "
                "block = bytearray(b'\x01') * (300 << 20); del block; a = M._darwin_reusable(); M.give_back(); "
                "b = M._darwin_reusable(); block = bytearray(b'\x01') * (300 << 20); del block; "
                "M.apart(lambda: None); print(a, b, M._darwin_reusable())"
                % os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        freed, given, waited = map(int, subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.split())
        self.assertGreater(freed, 250 << 20)
        self.assertLess(given, 50 << 20)
        self.assertLess(waited, 50 << 20)       # ``apart`` gave them back before it started the other

    @unittest.skipUnless(sys.platform == "darwin" and CAN_FORK, "macOS: the reusable pages of a waiting process")
    def test_a_process_apart_knows_the_reusable_pages_of_those_that_wait_for_it(self):
        # what the allocator cannot give back (freed blocks in regions partly in use) the
        # waiting process tells the other of: it is memory to be had, and only the process
        # that holds it can see it
        from unittest import mock
        self.assertEqual(M._waiting_reusable(), 0)
        with mock.patch.object(M, "_darwin_reusable", lambda: 3 * GB):
            self.assertEqual(M.apart(M._waiting_reusable), 3 * GB)
            # and of those that wait for the one that waits: each tells of its own
            self.assertEqual(M.apart(lambda: M.apart(M._waiting_reusable)), 6 * GB)
            with mock.patch.object(M, "_darwin_vm", lambda: {"wired": GB, "anonymous": 8 * GB, "compressed": 0}), \
                    mock.patch.object(M, "_real_total", lambda: 16 * GB):
                self.assertEqual(M._real_available(), 10 * GB)              # its own taken off
                self.assertEqual(M.apart(M._real_available), 13 * GB)       # and the waiting one's
        self.assertEqual(M._waiting_reusable(), 0)
        self.assertEqual(M._WAITING, [])

    @unittest.skipUnless(sys.platform == "darwin" and CAN_FORK, "macOS: the reusable pages of a waiting process")
    def test_a_waiting_process_keeps_its_count_up_to_date(self):
        from unittest import mock
        import time
        counts = iter([1 * GB] + [2 * GB] * 1000)
        with mock.patch.object(M, "_darwin_reusable", lambda: next(counts)):
            waiting = M._Waiting()
            M._WAITING.append(waiting.cell)
            try:
                self.assertEqual(M._waiting_reusable(), 1 * GB)
                waiting.start()
                time.sleep(1.2)
                self.assertEqual(M._waiting_reusable(), 2 * GB)
            finally:
                M._WAITING.remove(waiting.cell)
                waiting.stop()
        self.assertEqual(M._waiting_reusable(), 0)

    def test_giving_back_is_harmless_everywhere(self):
        M.give_back()
        self.assertEqual(bytes(bytearray(b"\x01") * 1000), b"\x01" * 1000)

    def test_gone_process_has_no_footprint(self):
        self.assertIsNone(M.footprint(2 ** 22 + 12345))

    def test_reserve_and_critical(self):
        self.assertEqual(M.reserve(8 * GB), 2 * GB)
        self.assertEqual(M.reserve(48 * GB), int(0.08 * 48 * GB))
        self.assertEqual(M.critical(8 * GB), 1 * GB)
        self.assertLess(M.critical(48 * GB), M.reserve(48 * GB))


class TestPretend(unittest.TestCase):
    """NTG1_PRETEND_MEMORY_GB: a smaller computer's numbers on this one."""

    def test_a_smaller_computer(self):
        # 48 GB with 20 available; pretended: 16 GB with 5 in use, so 11 available: 9 held back
        self.assertEqual(M._pretended("16", None, 48 * GB, 20 * GB), (16 * GB, 9 * GB))
        self.assertEqual(M._pretended("16", "4", 48 * GB, 20 * GB), (16 * GB, 8 * GB))
        # less available here than there: nothing held back
        self.assertEqual(M._pretended("16", None, 48 * GB, 6 * GB), (16 * GB, 0))

    def test_none_for_no_smaller_computer(self):
        self.assertIsNone(M._pretended("64", None, 48 * GB, 20 * GB))
        self.assertIsNone(M._pretended("", None, 48 * GB, 20 * GB))
        self.assertIsNone(M._pretended("x", None, 48 * GB, 20 * GB))
        self.assertIsNone(M._pretended("16", None, None, 20 * GB))
        self.assertIsNone(M._pretended("16", None, 48 * GB, None))

    def test_total_and_available_follow_it(self):
        from unittest import mock
        with mock.patch.object(M, "_PRETEND", [(16 * GB, 9 * GB)]), \
                mock.patch.object(M, "_real_available", lambda: 20 * GB):
            self.assertEqual(M.total(), 16 * GB)
            self.assertEqual(M.available(), 11 * GB)
            self.assertEqual(M.reserve(), 2 * GB)
        with mock.patch.object(M, "_PRETEND", [(16 * GB, 9 * GB)]), \
                mock.patch.object(M, "_real_available", lambda: 4 * GB):
            self.assertEqual(M.available(), 0)
        with mock.patch.object(M, "_PRETEND", [None]), mock.patch.object(M, "_real_available", lambda: 4 * GB):
            self.assertEqual(M.available(), 4 * GB)
            self.assertEqual(M.total(), M._real_total())

    def test_the_worker_counts_of_such_a_computer(self):
        from ntg1 import osm_country as oc
        self.assertLess(oc.default_workers(memory=16 * GB, cores=24, fork=True),
                        oc.default_workers(memory=48 * GB, cores=24, fork=True))
        self.assertLess(oc.reader_workers(memory=16 * GB, cores=24), oc.reader_workers(memory=48 * GB, cores=24))


class TestBudget(unittest.TestCase):
    def test_prior_then_learned_from_the_peaks(self):
        b = M.Budget(base=1 * GB, per_size=40.0)
        self.assertEqual(b.estimate(100 << 20), 1 * GB + (4000 << 20))
        b.saw(2 * GB, 50 << 20, finished=True)
        self.assertAlmostEqual(b.estimate(300 << 20), M.MARGIN * 2 * GB, delta=2)   # one peak: that for all
        b.saw(6 * GB, 300 << 20, finished=True)
        # the line through the two (with the margin), and no less than the smaller
        self.assertAlmostEqual(b.per_size, M.MARGIN * 4 * GB / (250 << 20))
        self.assertAlmostEqual(b.estimate(50 << 20) / GB, M.MARGIN * 2, places=3)
        self.assertAlmostEqual(b.estimate(300 << 20) / GB, M.MARGIN * 6, places=3)
        self.assertAlmostEqual(b.estimate(175 << 20) / GB, M.MARGIN * 4, places=3)
        self.assertAlmostEqual(b.estimate(1 << 20), M.MARGIN * 2 * GB, delta=2)
        self.assertAlmostEqual(b.estimate(550 << 20) / GB, M.MARGIN * 10, places=3)

    def test_jobs_of_next_to_no_input_do_not_make_the_estimate_steep(self):
        # Germany's assembly, Dec 18: tiles of 0.5 to 1,400 kB, about 17 MB + 170 bytes per
        # byte; the tile of 548 bytes took 3 MB more than the smallest job
        MB = 1 << 20
        jobs = [(548, 20 * MB), (3700, 19 * MB), (3800, 17 * MB), (10680, 18 * MB)]
        jobs += [(k * 50_000, int(17 * MB + 170 * k * 50_000 * (1 + 0.1 * ((k * 7) % 5 - 2) / 2))) for k in range(1, 28)]
        for order in (jobs, jobs[::-1], jobs[1::2] + jobs[::2]):
            b = M.Budget()
            for size, peak in order:
                b.saw(peak, size, finished=True)
                for s, p in b.peaks:                    # never under what a job took
                    self.assertGreaterEqual(b.estimate(s), int(M.MARGIN * p) - 1)
            self.assertLess(b.estimate(1_350_000), 1.5 * M.MARGIN * (17 * MB + 170 * 1_350_000))
            self.assertLess(b.per_size, 300)

    def test_the_line_over_the_peaks(self):
        over = M._line_over
        self.assertEqual(over([(10, 5.0)]), (5.0, 0.0))
        self.assertEqual(over([(10, 5.0), (10, 7.0)]), (7.0, 0.0))
        self.assertEqual(over([(10, 5.0), (20, 3.0)]), (5.0, 0.0))              # falling: the highest
        self.assertEqual(over([(10, 5.0), (20, 15.0)]), (0.0, 0.75))            # would start below zero
        a, b = over([(10, 5.0), (20, 6.0), (30, 7.0), (20, 1.0)])
        self.assertAlmostEqual(a, 4.0)
        self.assertAlmostEqual(b, 0.1)
        # the edge of the hull over the mean size (25): from (20, 9) to (40, 10)
        a, b = over([(0.5, 2.0), (10, 5.0), (20, 9.0), (30, 9.2), (40, 10.0), (50, 10.1)])
        self.assertAlmostEqual(b, 0.05)
        self.assertAlmostEqual(a, 8.0)

    def test_a_running_job_above_its_estimate_raises_it(self):
        b = M.Budget(base=1 * GB, per_size=10.0)
        b.saw(12 * GB, 300 << 20, finished=False)
        self.assertGreaterEqual(b.estimate(300 << 20), int(M.MARGIN * 12 * GB) - 1)
        # with finished jobs: the line over them and the running one, until the next finishes
        b = M.Budget()
        b.saw(1 * GB, 100 << 20, finished=True)
        b.saw(2 * GB, 200 << 20, finished=True)
        before = b.estimate(400 << 20)
        b.saw(9 * GB, 400 << 20, finished=False)
        self.assertGreaterEqual(b.estimate(400 << 20), int(M.MARGIN * 9 * GB) - 1)
        self.assertGreaterEqual(b.estimate(100 << 20), int(M.MARGIN * 1 * GB) - 1)
        b.saw(3 * GB, 2 << 20, finished=False)          # a small one over it does not make it steep
        self.assertLess(b.estimate(400 << 20), 13 * GB)
        self.assertGreaterEqual(b.estimate(2 << 20), int(M.MARGIN * 3 * GB) - 1)
        b.saw(3 * GB, 300 << 20, finished=True)
        self.assertEqual(b.live, {})
        self.assertLessEqual(b.estimate(400 << 20), int(before * 1.01))

    def test_jobs_without_a_size(self):
        b = M.Budget(default=4 * GB)
        self.assertEqual(b.estimate(None), 4 * GB)
        b.saw(1 * GB, None, finished=True)
        self.assertEqual(b.estimate(None), int(M.MARGIN * GB))
        b.saw(3 * GB, None, finished=False)
        self.assertEqual(b.estimate(None), int(M.MARGIN * 3 * GB))


class TestWithoutFork(unittest.TestCase):
    """Windows (or ``NTG1_NO_FORK``): the jobs run one after another in this process."""

    def test_the_switch(self):
        from unittest import mock
        with mock.patch.dict(os.environ, {"NTG1_NO_FORK": "1"}):
            self.assertFalse(M.can_fork())
            self.assertEqual(M.process_context().get_start_method(), "spawn")
        with mock.patch.dict(os.environ, {"NTG1_NO_FORK": "0"}):
            self.assertEqual(M.can_fork(), "fork" in multiprocessing.get_all_start_methods())

    def test_jobs_in_this_process_in_order(self):
        from unittest import mock
        seen = []
        with mock.patch.dict(os.environ, {"NTG1_NO_FORK": "1"}):
            out = M.run_forked(_square, list(range(5)), 3, order=[4, 3, 2, 1, 0],
                               done=lambda x, r: seen.append(x), initializer=lambda: seen.append("init"))
        self.assertEqual(out, [x * x for x in range(5)])
        self.assertEqual(seen, [4, 3, 2, 1, 0])     # no worker set up: this process keeps its settings

    def test_footprint_of_this_process(self):
        f = M.footprint()
        if f is None and sys.platform not in ("darwin", "win32") and not os.path.exists("/proc"):
            self.skipTest("no way to ask on this system")
        self.assertGreater(f, 1 << 20)
        self.assertIsNone(M.own_bytes(2 ** 22 + 12345))
        self.assertGreater(M.own_bytes(), 1 << 20)

    @unittest.skipUnless(CAN_FORK and os.path.exists("/proc/self/smaps_rollup"), "needs fork and Linux's smaps_rollup")
    def test_a_job_is_measured_by_what_it_alone_holds(self):
        """A forked job begins with all pages of its parent. Alone beside a large one it
        holds half of them by ``footprint``, and none of its own: as many as fit the memory
        are started, whatever the parent holds (Dec 23)."""
        parent = [bytearray(b"\x01") * (1 << 20) for _ in range(300)]
        pid = os.fork()
        if not pid:
            own = [bytearray(b"\x01") * (1 << 20) for _ in range(40)]
            time.sleep(60)
            os._exit(len(own))
        try:
            deadline = time.time() + 20
            while (M.own_bytes(pid) or 0) < 40 << 20 and time.time() < deadline:
                time.sleep(0.05)
            own, shared = M.own_bytes(pid), M.footprint(pid)
        finally:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        self.assertEqual(len(parent), 300)
        self.assertTrue(40 << 20 <= own < 90 << 20, own)
        self.assertGreater(shared, 170 << 20)


@unittest.skipUnless(CAN_FORK, "needs fork")
class TestRunForked(unittest.TestCase):
    def roomy(self):
        return {"available": lambda: 1000 * GB, "total": lambda: 1000 * GB, "footprint": lambda pid: 1 << 20}

    def test_results_in_item_order(self):
        seen = []
        out = M.run_forked(_square, list(range(7)), 3, order=[6, 5, 4, 3, 2, 1, 0],
                           done=lambda x, r: seen.append(x), probe=self.roomy())
        self.assertEqual(out, [x * x for x in range(7)])
        self.assertEqual(sorted(seen), list(range(7)))

    def test_an_error_in_a_job_is_raised_here(self):
        with self.assertRaises(ValueError) as cm:
            M.run_forked(_fail, [0, 1, 2, 3], 2, probe=self.roomy())
        self.assertIn("bad item 2", str(cm.exception.__cause__))

    def test_only_as_many_as_the_memory_holds(self):
        # 10 GB available, 8 GB kept free, 4 GB a job: one at a time, although 4 may run
        probe = {"available": lambda: 10 * GB, "total": lambda: 100 * GB, "footprint": lambda pid: 1 << 20}
        notes = []
        spans = M.run_forked(_span, list(range(3)), 4, probe=probe, report=notes.append)
        spans.sort()
        for (a0, a1), (b0, b1) in zip(spans, spans[1:]):
            self.assertLessEqual(a1, b0 + 0.05)
        self.assertTrue(any("1 at once" in n for n in notes))

    def test_what_the_jobs_took_is_told_at_the_end(self):
        # each job 3 GB whatever its size; three fit beside each other
        probe = {"available": lambda: 1000 * GB, "total": lambda: 1000 * GB, "footprint": lambda pid: 3 * GB}
        notes = []
        M.run_forked(_held, list(range(3)), 3, size=lambda x: (x + 1) * 10 ** 6, probe=probe, report=notes.append)
        self.assertEqual(len(notes), 1)             # (a job that ended before it was looked at is not counted)
        self.assertRegex(notes[0], r"^memory: [123] jobs took 3\.00 to 3\.00 GB each, up to 3 at once; the largest "
                                   r"\([123] MB of input\) 3\.00 GB; estimate 3\.45 GB \+ 0\.0 per byte$")
        budget = M.Budget()
        budget.saw(2 * GB, None, finished=True)
        self.assertEqual(M.told(budget, 1, 75.4), "memory: 1 jobs took 2.00 to 2.00 GB each, up to 1 at once; "
                                                  "75 s with jobs held back for memory")

    def test_a_budget_from_an_earlier_run_starts_the_next_one(self):
        # 20 GB available, 8 GB kept free: on the first guess (4 GB a job without a size)
        # three fit; the jobs take 1 GB, and a second run with the same budget starts
        # all of its jobs at once and tells its own jobs only
        probe = {"available": lambda: 20 * GB, "total": lambda: 100 * GB, "footprint": lambda pid: 1 * GB}
        budget, notes = M.Budget(), []
        M.run_forked(_held, list(range(8)), 8, probe=probe, report=notes.append, budget=budget)
        self.assertTrue(any("3 at once" in n for n in notes), notes)
        first = len(budget.peaks)
        self.assertGreater(first, 0)
        notes.clear()
        spans = M.run_forked(_held, list(range(8)), 8, probe=probe, report=notes.append, budget=budget)
        self.assertLess(max(a for a, _ in spans), min(b for _, b in spans))
        self.assertEqual(len(notes), 1, notes)
        told = len(budget.peaks) - first
        self.assertRegex(notes[0], r"^memory: %d jobs took 1\.00 to 1\.00 GB each, up to 8 at once$" % told)

    def test_one_budget_for_a_kind_of_job_of_a_build(self):
        from ntg1 import osm_xac
        self.assertIs(osm_xac._budget_of(_span), osm_xac._budget_of(_span))
        self.assertIsNot(osm_xac._budget_of(_span), osm_xac._budget_of(_square))
        self.assertIsNone(osm_xac._budget_of(lambda x: x))

    def test_all_at_once_when_there_is_room(self):
        spans = M.run_forked(_span, list(range(3)), 3, probe=self.roomy())
        starts = [a for a, _ in spans]
        ends = [b for _, b in spans]
        self.assertLess(max(starts), min(ends))

    def test_low_memory_stops_the_job_started_last_and_runs_it_again(self):
        # the memory runs short while two jobs run: the second is stopped and runs later
        def free():
            n = len(multiprocessing.active_children())
            return 0 if n >= 2 else 50 * GB
        notes = []
        probe = {"available": free, "total": lambda: 64 * GB, "footprint": lambda pid: 1 << 20}
        out = M.run_forked(_slow, [0, 1], 2, probe=probe, report=notes.append)
        self.assertEqual(out, [0, 1])
        self.assertTrue(any("stopped 1" in n for n in notes), notes)

    def test_a_job_the_system_ends_runs_again_once(self):
        with tempfile.TemporaryDirectory() as d:
            notes = []
            out = M.run_forked(_dies_once, [os.path.join(d, "a"), os.path.join(d, "b")], 2,
                               probe=self.roomy(), report=notes.append)
            self.assertEqual(out, ["again", "again"])
            self.assertEqual(len([n for n in notes if "ended without a result" in n]), 2)
        with self.assertRaises(M.WorkerDied):
            M.run_forked(_always_dies, [0, 1], 2, probe=self.roomy())

    def test_real_probes(self):
        out = M.run_forked(_square, [1, 2, 3], 2)
        self.assertEqual(out, [1, 4, 9])


if __name__ == "__main__":
    unittest.main()


@unittest.skipUnless(CAN_FORK, "needs fork")
class TestApart(unittest.TestCase):
    def test_the_result_comes_across_and_what_is_said_on_the_way(self):
        said = []
        self.assertNotEqual(M.apart(lambda say: [say(n) for n in (1, 2)] and os.getpid(), said.append), os.getpid())
        self.assertEqual(said, [1, 2])
        with self.assertRaises(KeyError):
            M.apart(lambda: {}["no"])

    def test_a_process_apart_puts_work_apart_itself_and_stays_frozen(self):
        """What a process got from its parent was frozen there (its collector leaves it
        alone, and copies none of it): putting work apart once more must not thaw it."""
        import gc

        def outer(say):
            before = gc.get_freeze_count()
            value = M.apart(lambda tell: tell("inner") or 6 * 7, say)
            return value, before > 0, gc.get_freeze_count() >= before
        said = []
        self.assertEqual(M.apart(outer, said.append), (42, True, True))
        self.assertEqual(said, ["inner"])
        self.assertEqual(gc.get_freeze_count(), 0)              # this process thaws: it goes on as it was
