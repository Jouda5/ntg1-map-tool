"""One background job at a time, with phases, progress, cancel and a log."""
from __future__ import annotations

import collections
import threading
import time
import traceback
from typing import Callable, List, Optional, Tuple

from .errors import ApiError


class JobCancelled(Exception):
    pass


class Job:
    """A unit of work run in a thread. ``phases``: [(key, weight)]. The worker calls
    ``set_phase`` and ``progress``; ``progress`` raises ``JobCancelled`` once a cancel was
    asked, so cancelling takes effect at the next progress call."""

    def __init__(self, job_id: int, kind: str, phases: List[Tuple[str, float]]):
        self.id, self.kind = job_id, kind
        self.phases = list(phases)
        self.state = "running"
        self.phase_index = 0
        self.done, self.total = 0, 0
        self.message = ""
        self.log = collections.deque(maxlen=200)
        self.log_file = None
        self.result = None
        self.error = None
        self.started, self.finished = time.time(), None
        self.phase_started = {}
        self.backend = None                 # the backend's own progress state (ntg1.progress.Tracker.state)
        self._mark = (time.time(), 0.0)     # (time, fraction) when the current phase started
        self._cancel = threading.Event()
        self._lock = threading.Lock()

    # -- called by the worker ------------------------------------------------------------
    @property
    def phase(self) -> str:
        return self.phases[self.phase_index][0] if self.phases else ""

    def set_phase(self, key: str) -> None:
        keys = [k for k, _ in self.phases]
        if key not in keys:
            raise ValueError("unknown phase %s" % key)
        with self._lock:
            i = keys.index(key)
            if i != self.phase_index or key not in self.phase_started:
                self.phase_index = i
                self.done, self.total, self.message = 0, 0, ""
                self.phase_started[key] = time.time()
                self._mark = (time.time(), self._fraction())
        self.check_cancel()

    def progress(self, done: int, total: int, detail: str = "") -> None:
        with self._lock:
            self.done, self.total = max(0, int(done)), max(0, int(total))
            if detail:
                self.message = str(detail)
        self.check_cancel()

    def check_cancel(self) -> None:
        if self._cancel.is_set():
            raise JobCancelled()

    def log_line(self, text: str) -> None:
        line = time.strftime("%H:%M:%S ") + text
        with self._lock:
            self.log.append(line)
            if self.log_file is not None:
                try:
                    self.log_file.write(line + "\n")
                    self.log_file.flush()
                except (OSError, ValueError):
                    pass

    # -- read by the server --------------------------------------------------------------
    def cancel(self) -> None:
        self._cancel.set()

    @property
    def cancel_requested(self) -> bool:
        return self._cancel.is_set()

    def fraction(self) -> float:
        return self._fraction()

    def _fraction(self) -> float:
        if self.state == "done":
            return 1.0
        weights = [max(0.0, float(w)) for _, w in self.phases]
        whole = sum(weights)
        if not whole:
            return 0.0
        part = sum(weights[:self.phase_index])
        if self.total:
            part += weights[self.phase_index] * min(1.0, self.done / self.total)
        return min(1.0, part / whole)

    def to_json(self) -> dict:
        with self._lock:
            now = self.finished or time.time()
            elapsed = now - self.started
            f = self.fraction()
            eta = None
            t0, f0 = self._mark
            if self.state == "running" and f - f0 > 0.005 and now - t0 > 2:
                # the speed of the current phase: phases differ a lot (a cached
                # verification takes no time, writing takes minutes)
                eta = int(round((now - t0) / (f - f0) * (1 - f)))
            backend = self.backend
            if backend and backend.get("updated"):
                # how old the backend's last word is: the UI counts the time on, and a long
                # silence means the build may be stuck
                backend = dict(backend, age_s=round(max(0.0, time.time() - backend["updated"]), 1))
            return {"id": self.id, "kind": self.kind, "state": self.state,
                    "phase": self.phase, "phase_index": self.phase_index,
                    "phase_count": len(self.phases), "phases": [k for k, _ in self.phases],
                    "done": self.done, "total": self.total, "fraction": round(f, 4),
                    "elapsed_s": int(elapsed), "eta_s": eta, "message": self.message,
                    "cancel_requested": self._cancel.is_set(),
                    "log": list(self.log), "result": self.result, "error": self.error,
                    "backend": backend}


class JobRunner:
    def __init__(self):
        self.current: Optional[Job] = None
        self._next = 1
        self._lock = threading.Lock()

    @property
    def running(self) -> bool:
        return self.current is not None and self.current.state == "running"

    def start(self, kind: str, phases, fn: Callable, on_finish: Optional[Callable] = None) -> Job:
        """Run ``fn(job)`` in a daemon thread. Its return value becomes ``job.result``.
        ``on_finish(job)`` runs in the thread after the state is set."""
        with self._lock:
            if self.running:
                raise ApiError("job_running", 409)
            job = Job(self._next, kind, phases)
            self._next += 1
            self.current = job

        def run():
            try:
                result = fn(job)
                job.result = result
                job.state = "done"
                job.done = job.total = max(job.total, 1)
            except JobCancelled:
                job.state = "cancelled"
                job.log_line("stopped")
            except ApiError as e:
                job.error = e.to_json()
                job.state = "error"
                job.log_line("error %s: %s" % (e.code, e.detail or e.message))
            except BaseException as e:      # noqa: B902 - report everything, the thread ends here
                job.error = {"code": "internal", "message": str(e) or type(e).__name__,
                             "detail": traceback.format_exc(), "vars": {}}
                job.state = "error"
                job.log_line("error: %s" % job.error["detail"])
            finally:
                job.finished = time.time()
                if on_finish is not None:
                    try:
                        on_finish(job)
                    except Exception:
                        job.log_line("error after the job: " + traceback.format_exc())
                if job.log_file is not None:
                    try:
                        job.log_file.close()
                    except OSError:
                        pass
                    job.log_file = None

        threading.Thread(target=run, name="ntg1app-job-%d" % job.id, daemon=True).start()
        return job

    def cancel(self) -> None:
        job = self.current
        if job is not None and job.state == "running":
            job.cancel()
            job.log_line("stop requested")
