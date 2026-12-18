"""A forked worker does not inherit a standard stream, or a tracker, in the middle of a
write: the stream's lock would be held in the worker for ever, by a thread that is not
there, and the worker would hang at its next flush (multiprocessing flushes both streams
when a worker ends). A build of Germany stood so on Dec 19."""
import multiprocessing
import os
import subprocess
import sys
import textwrap
import threading
import time
import unittest

from ntg1 import progress

FORK = hasattr(os, "fork") and hasattr(os, "register_at_fork")


def _tell(conn, inside):
    conn.send(inside[0])
    conn.close()


@unittest.skipUnless(FORK, "fork only")
class ForkStreamsTests(unittest.TestCase):
    def test_a_fork_waits_for_a_tracker_line_being_written(self):
        inside, started = [False], threading.Event()

        def slow_sink(line):
            inside[0] = True
            started.set()
            time.sleep(0.4)
            inside[0] = False
        t = progress.Tracker(stages=(), sink=slow_sink, decorate=False) if hasattr(progress, "Tracker") else None
        if t is None:
            self.skipTest("no tracker class of that name")
        try:
            writer = threading.Thread(target=t, args=("a line",))
            writer.start()
            self.assertTrue(started.wait(5))
            here, there = multiprocessing.get_context("fork").Pipe(False)
            p = multiprocessing.get_context("fork").Process(target=_tell, args=(there, inside))
            p.start()                           # while the sink is in its sleep
            there.close()
            self.assertTrue(here.poll(20))
            self.assertFalse(here.recv(), "the process was copied in the middle of a line's write")
            p.join(20)
            writer.join(5)
            t("another line")                   # and the parent's lock is free again
        finally:
            t.close()

    def test_a_worker_has_streams_of_its_own(self):
        # a thread stuck in a write to a full pipe holds stdout's lock at the fork; the
        # worker must still be able to flush its stdout and end
        code = textwrap.dedent("""
            import os, sys, threading, time
            sys.path.insert(0, %r)
            from ntg1 import progress
            threading.Thread(target=lambda: sys.stdout.write("x" * (1 << 22)), daemon=True).start()
            time.sleep(0.5)                     # the pipe is full now, the thread waits in its write
            pid = os.fork()
            if pid == 0:
                sys.stdout.flush()
                sys.stderr.write("worker flushed\\n")
                sys.stderr.flush()
                os._exit(7)
            for _ in range(100):
                done, status = os.waitpid(pid, os.WNOHANG)
                if done:
                    os._exit(0 if os.WEXITSTATUS(status) == 7 else 3)
                time.sleep(0.1)
            os.kill(pid, 9)
            os._exit(5)                         # the worker hung
        """) % os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            deadline = time.time() + 40
            while p.poll() is None and time.time() < deadline:
                time.sleep(0.1)
            self.assertIsNotNone(p.poll(), "the helper did not end")
            self.assertEqual(p.returncode, 0, {5: "the forked worker hung at its flush", 3: "the worker ended badly"}.get(p.returncode, p.returncode))
            self.assertIn(b"worker flushed", p.stderr.read())
        finally:
            if p.poll() is None:
                p.kill()
            p.stdout.close()
            p.stderr.close()


if __name__ == "__main__":
    unittest.main()
