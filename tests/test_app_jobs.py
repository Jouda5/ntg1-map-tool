"""ntg1app.jobs: phases, progress, cancel, errors, one job at a time."""
from __future__ import annotations

import threading
import time
import unittest

from ntg1app.errors import ApiError
from ntg1app.jobs import Job, JobRunner


def wait(job, timeout=5.0):
    end = time.time() + timeout
    while job.state == "running" and time.time() < end:
        time.sleep(0.01)
    return job


class JobTests(unittest.TestCase):
    def test_fraction_by_phase_weights(self):
        job = Job(1, "x", [("a", 1), ("b", 3)])
        job.set_phase("a")
        job.progress(1, 2)
        self.assertAlmostEqual(job.fraction(), 0.125)
        job.set_phase("b")
        self.assertAlmostEqual(job.fraction(), 0.25)
        job.progress(2, 3)
        self.assertAlmostEqual(job.fraction(), 0.75)
        j = job.to_json()
        self.assertEqual((j["phase"], j["phase_index"], j["phase_count"]), ("b", 1, 2))

    def test_skipped_phase_counts_as_done(self):
        job = Job(1, "x", [("a", 1), ("b", 1), ("c", 2)])
        job.set_phase("c")
        self.assertAlmostEqual(job.fraction(), 0.5)

    def test_result_and_state(self):
        r = JobRunner()
        job = wait(r.start("k", [("a", 1)], lambda j: {"ok": 1}))
        self.assertEqual((job.state, job.result, job.fraction()), ("done", {"ok": 1}, 1.0))

    def test_cancel(self):
        r = JobRunner()
        started = threading.Event()

        def work(job):
            job.set_phase("a")
            started.set()
            for i in range(1000):
                job.progress(i, 1000)
                time.sleep(0.005)
        job = r.start("k", [("a", 1)], work)
        started.wait(2)
        r.cancel()
        wait(job)
        self.assertEqual(job.state, "cancelled")

    def test_errors(self):
        r = JobRunner()
        job = wait(r.start("k", [("a", 1)], lambda j: 1 / 0))
        self.assertEqual(job.state, "error")
        self.assertEqual(job.error["code"], "internal")
        self.assertIn("ZeroDivisionError", job.error["detail"])

        def api(job):
            raise ApiError("damaged_image", vars={"file": "X.DB"})
        job = wait(r.start("k", [("a", 1)], api))
        self.assertEqual((job.error["code"], job.error["vars"]), ("damaged_image", {"file": "X.DB"}))

    def test_one_job_at_a_time(self):
        r = JobRunner()
        gate = threading.Event()
        job = r.start("k", [("a", 1)], lambda j: gate.wait(5))
        with self.assertRaises(ApiError) as e:
            r.start("k", [("a", 1)], lambda j: None)
        self.assertEqual((e.exception.code, e.exception.status), ("job_running", 409))
        gate.set()
        wait(job)
        wait(r.start("k", [("a", 1)], lambda j: None))


if __name__ == "__main__":
    unittest.main()
