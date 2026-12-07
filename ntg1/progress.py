"""Progress in percent for long builds (ROADMAP M6, "Progress in percent for every
long-running task").

A build is a list of **stages** (cutting the extracts, the roads from OSM, levels 3 and
4 over the group, the layout, writing the image …). Each stage has

* an **estimate** in seconds, planned from its scale (tiles, megabytes) times a rate:
  the measured times of docs/COUNTRIES.md ("Build time and memory") until this computer
  has run the stage itself, then this computer's own rate (``~/.cache/ntg1/timings.json``);
* its **units** (tiles, border searches, bytes), counted as they are done.

The whole build's fraction is the stages' estimates weighted by their own fractions. The
time left is the rest of the estimates, scaled by how fast this run has been against
them so far; the stage that runs gets its own speed once it has run for a minute. A
stage that comes from the build cache finishes at once and counts as done.

``Tracker`` is a drop-in for the ``progress`` callables the build takes: called with a
line it prints the line with the state in front::

    [ 37.4% | 1h02m in | ~2h41m left | mem 5.2 GB + 6 workers 14.1 GB, 20 GB free] level 3 …

The build code reports units through ``start`` / ``advance`` / ``grow`` / ``update``
(or the module functions of the same names, which accept a plain callable or None
too). With nothing new for a minute it prints a heartbeat line, and it keeps the state
in a JSON file (``status_file``) that ``python3 -m ntg1 progress`` shows from another
terminal or over ssh.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from typing import Callable, Optional

TIMINGS_FILE = os.path.expanduser(os.path.join("~", ".cache", "ntg1", "timings.json"))

# Seconds per unit of scale, measured on the M1 Pro with six workers (docs/COUNTRIES.md
# "Build time and memory", Czechia and Benelux). The levels 3 and 4 are guesses for the
# C search. A run replaces them with its own (``TIMINGS_FILE``).
OSM_STAGES = (
    # key, label, scale unit, seconds per scale unit
    ("renumber", "renumbering the kept regions", "job", 120.0),
    ("cut", "cutting the extracts", "MB", 0.8),
    ("roads", "roads from OSM", "tile", 19.0),
    ("split", "split lines", "split", 25.0),
    ("input", "tile input and level 2", "tile", 31.0),
    ("level2", "level 2 of split tiles", "split", 10.0),
    ("level3", "level 3 over the group", "tile", 15.0),
    ("level4", "level 4 over the group", "tile", 15.0),
    ("layout", "layout", "tile", 25.0),
    ("index", "destination-entry index", "job", 300.0),
    ("entry", "destination entry", "tile", 7.0),
    ("map", "map", "tile", 18.0),
    ("assemble", "assembling the disc", "tile", 3.0),
    ("write", "writing the image", "MB", 0.02),
    ("verify", "reading the image back", "MB", 0.02),
)

_MEASURED_AFTER = 60.0          # a stage's own speed is used after this many seconds
_ACTIVE = []                    # trackers of this process (forked children turn them off)


def _clock(seconds: Optional[float]) -> str:
    if seconds is None:
        return "?"
    seconds = int(round(max(0.0, seconds)))
    h, rest = divmod(seconds, 3600)
    m, s = divmod(rest, 60)
    if h:
        return "%dh%02dm" % (h, m)
    if m:
        return "%dm%02ds" % (m, s)
    return "%ds" % s


def _gb(n: Optional[int]) -> str:
    if n is None:
        return "?"
    if n < 1024 ** 3:
        return "%d MB" % (n / 1024 ** 2)
    return "%.1f GB" % (n / 1024 ** 3)


# -- memory ------------------------------------------------------------------------------------

def memory() -> dict:
    """{"own", "workers", "worker_count", "free"} in bytes: this process's resident memory,
    that of all its descendants, and the memory the system still has (free, inactive and
    purgeable pages on macOS, ``MemAvailable`` on Linux). Values are None where unknown."""
    out = {"own": None, "workers": None, "worker_count": 0, "free": None}
    if sys.platform == "win32":
        return out
    try:
        ps = subprocess.Popen(["ps", "-A", "-o", "pid=,ppid=,rss="], stdout=subprocess.PIPE, text=True)
        text = ps.communicate(timeout=10)[0]
        rss, children = {}, {}
        for line in text.splitlines():
            parts = line.split()
            if len(parts) == 3:
                pid, ppid, kb = map(int, parts)
                if pid == ps.pid:
                    continue
                rss[pid] = kb * 1024
                children.setdefault(ppid, []).append(pid)
        me = os.getpid()
        out["own"] = rss.get(me)
        todo, total, count = list(children.get(me, ())), 0, 0
        while todo:
            p = todo.pop()
            total += rss.get(p, 0)
            count += 1
            todo.extend(children.get(p, ()))
        out["workers"], out["worker_count"] = total, count
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    try:
        if sys.platform == "darwin":
            text = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=10).stdout
            page = 4096
            first = text.splitlines()[0] if text else ""
            if "page size of" in first:
                page = int(first.split("page size of")[1].split()[0])
            pages = {}
            for line in text.splitlines()[1:]:
                if ":" in line:
                    k, v = line.split(":", 1)
                    pages[k.strip()] = int(v.strip().rstrip("."))
            out["free"] = page * sum(pages.get(k, 0) for k in
                                     ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"))
        elif os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo") as f:
                for line in f:
                    if line.startswith("MemAvailable:"):
                        out["free"] = int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        pass
    return out


# -- the tracker -------------------------------------------------------------------------------

class _Stage:
    def __init__(self, key: str, label: str, unit: str, rate: float):
        self.key, self.label, self.unit, self.rate = key, label, unit, rate
        self.scale = 0.0                # planned scale (tiles, MB)
        self.done, self.total = 0.0, None
        self.started = self.finished = None
        self.planned = False

    @property
    def estimate(self) -> float:
        return self.scale * self.rate if self.planned else 0.0

    @property
    def fraction(self) -> float:
        if self.finished is not None:
            return 1.0
        if self.started is None or not self.total:
            return 0.0
        return min(1.0, self.done / self.total)

    def seconds(self, now: float) -> float:
        if self.started is None:
            return 0.0
        return (self.finished or now) - self.started


class Tracker:
    """Progress of one build (module notes). ``stages``: [(key, label, scale unit,
    seconds per scale unit)]. ``sink``: where lines go (default ``print``, flushed).
    ``decorate``: put the state in front of each line (False for a consumer that parses
    the lines, the app). ``every``: seconds between heartbeat lines when nothing else is
    reported (0: none). ``status_file``: a JSON file kept up to date. ``timings_file``:
    this computer's rates, read at the start and updated as stages end."""

    def __init__(self, stages=OSM_STAGES, sink: Optional[Callable] = None, decorate: bool = True,
                 every: float = 60.0, status_file: Optional[str] = None,
                 timings_file: Optional[str] = TIMINGS_FILE, on_status: Optional[Callable] = None):
        self.stages = {}
        rates = self._load_rates(timings_file)
        for key, label, unit, rate in stages:
            self.stages[key] = _Stage(key, label, unit, rates.get(key, rate))
        self.sink = sink or (lambda line: print(line, flush=True))
        self.decorate, self.every = decorate, every
        self.status_file, self.timings_file, self.on_status = status_file, timings_file, on_status
        self.started = time.time()
        self.current = None             # the key of the stage that ran last
        self.last_line = ""
        self._last_emit = 0.0
        self._memory, self._memory_at, self.peak = {}, 0.0, 0
        self._shown = 0.0               # the highest fraction shown since the last reset
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._thread = None
        self._alive = True
        _ACTIVE.append(self)
        if every and every > 0:
            self._thread = threading.Thread(target=self._heartbeat, name="ntg1-progress", daemon=True)
            self._thread.start()

    # -- planning and counting -------------------------------------------------------------
    def plan(self, key: str, scale: float) -> None:
        """The stage will run, at this scale (tiles, MB …): its estimate counts."""
        with self._lock:
            s = self.stages[key]
            s.scale, s.planned = float(scale), True

    def start(self, key: str, total: Optional[float] = None, message: Optional[str] = None) -> None:
        """The stage begins (again), with ``total`` units to do (None: not known yet)."""
        with self._lock:
            s = self.stages[key]
            if not s.planned:
                s.planned = True
            s.done, s.total, s.started, s.finished = 0.0, total, time.time(), None
            self.current = key
        if message:
            self(message)
        else:
            self._status()

    def grow(self, key: str, n: float) -> None:
        """``n`` more units to do in the stage."""
        with self._lock:
            s = self.stages[key]
            s.total = (s.total or 0) + n

    def advance(self, key: str, n: float = 1, message: Optional[str] = None) -> None:
        """``n`` units of the stage done; ``message`` is printed with the state."""
        with self._lock:
            s = self.stages[key]
            if s.started is None:
                s.started = time.time()
            s.done += n
            self.current = key
        if message:
            self(message)
        else:
            self._status()

    def update(self, key: str, done: float, total: float, message: Optional[str] = None) -> None:
        """The stage's count as a pair (for callbacks that give done and total)."""
        with self._lock:
            s = self.stages[key]
            if s.started is None:
                s.started = time.time()
            s.done, s.total = float(done), float(total) if total else None
            self.current = key
        if message:
            self(message)
        else:
            self._status()

    def finish(self, key: str, message: Optional[str] = None) -> None:
        with self._lock:
            s = self.stages[key]
            now = time.time()
            if s.started is None:
                s.started = now
            s.finished = now
            if s.total:
                s.done = s.total
            self._record(s)
        if message:
            self(message)
        else:
            self._status()

    def reset(self, keys) -> None:
        """The stages start over (a build begun again with a tile split)."""
        with self._lock:
            for key in keys:
                s = self.stages[key]
                s.done, s.total, s.started, s.finished = 0.0, None, None, None
            self._shown = 0.0

    # -- reading ---------------------------------------------------------------------------
    def fraction(self) -> float:
        with self._lock:
            whole = sum(s.estimate for s in self.stages.values())
            if not whole:
                return 0.0
            return min(1.0, sum(s.estimate * s.fraction for s in self.stages.values()) / whole)

    def shown(self) -> float:
        """``fraction`` as printed: it does not go back when a stage finds more to do (tiles
        built again after their border roads were agreed), only after ``reset``."""
        with self._lock:
            self._shown = max(self._shown, self.fraction())
            return self._shown

    def eta(self) -> Optional[float]:
        """Seconds left, or None before anything is known."""
        now = time.time()
        with self._lock:
            spent = expected = 0.0
            for s in self.stages.values():
                t = s.seconds(now)
                if t >= _MEASURED_AFTER and s.fraction > 0.01 and s.estimate:
                    spent += t
                    expected += s.estimate * s.fraction
            speed = spent / expected if expected else 1.0
            left = 0.0
            for s in self.stages.values():
                if not s.planned or s.finished is not None:
                    continue
                t, f = s.seconds(now), s.fraction
                if s.started is not None and t >= _MEASURED_AFTER and f > 0.01:
                    left += t / f * (1 - f)
                else:
                    left += s.estimate * (1 - f) * speed
            if not any(s.planned for s in self.stages.values()):
                return None
            return left

    def state(self) -> dict:
        now = time.time()
        mem = self._memory_now()
        with self._lock:
            cur = self.stages.get(self.current) if self.current else None
            return {
                "pid": os.getpid(), "updated": now, "started": self.started,
                "percent": round(100 * self.shown(), 1), "elapsed_s": int(now - self.started),
                "eta_s": None if self.eta() is None else int(self.eta()),
                "stage": cur.label if cur else None,
                "stage_done": cur.done if cur else None, "stage_total": cur.total if cur else None,
                "memory": mem, "peak_memory": self.peak, "last": self.last_line,
                "stages": [{"key": s.key, "label": s.label, "planned": s.planned,
                            "estimate_s": int(s.estimate), "done": s.done, "total": s.total,
                            "fraction": round(s.fraction, 4), "seconds": int(s.seconds(now)),
                            "finished": s.finished is not None}
                           for s in self.stages.values()],
            }

    def prefix(self) -> str:
        mem = self._memory_now()
        parts = ["%5.1f%%" % (100 * self.shown()), "%s in" % _clock(time.time() - self.started)]
        eta = self.eta()
        parts.append("~%s left" % _clock(eta) if eta is not None else "time left ?")
        if mem.get("own") is not None:
            m = "mem " + _gb(mem["own"])
            if mem.get("worker_count"):
                m += " + %d workers %s" % (mem["worker_count"], _gb(mem["workers"]))
            if mem.get("free") is not None:
                m += ", %s free" % _gb(mem["free"])
            parts.append(m)
        return "[" + " | ".join(parts) + "]"

    def stage_text(self) -> str:
        with self._lock:
            s = self.stages.get(self.current) if self.current else None
            if s is None:
                return ""
            if s.total:
                return "%s %s/%s" % (s.label, _count(s.done), _count(s.total))
            return s.label

    # -- output ----------------------------------------------------------------------------
    def __call__(self, message) -> None:
        """A line of the build (the ``progress`` callables of the build code)."""
        message = str(message)
        with self._lock:
            self.last_line = message
            if not self._alive:
                return
            self._emit(("%s %s" % (self.prefix(), message)) if self.decorate else message)
        self._status()

    def _emit(self, line: str) -> None:
        self._last_emit = time.time()
        try:
            self.sink(line)
        except (OSError, ValueError):
            pass

    def _status(self) -> None:
        """The status file and ``on_status``, under the lock: the heartbeat thread calls this
        too, and both must not write at once."""
        with self._lock:
            if not self._alive or not (self.status_file or self.on_status):
                return
            st = self.state()
            if self.status_file:
                try:
                    os.makedirs(os.path.dirname(os.path.abspath(self.status_file)), exist_ok=True)
                    tmp = self.status_file + ".new"
                    with open(tmp, "w") as f:
                        json.dump(st, f, indent=1)
                    os.replace(tmp, self.status_file)
                except OSError:
                    pass
            if self.on_status:
                try:
                    self.on_status(st)
                except (OSError, ValueError):
                    pass

    def _memory_now(self) -> dict:
        now = time.time()
        if now - self._memory_at > 5:
            self._memory, self._memory_at = memory(), now
            used = (self._memory.get("own") or 0) + (self._memory.get("workers") or 0)
            self.peak = max(self.peak, used)
        return self._memory

    def _heartbeat(self) -> None:
        while not self._stop.wait(min(self.every, 10.0)):
            if not self._alive:
                return
            if time.time() - self._last_emit < self.every:
                continue
            with self._lock:
                if not self._alive:
                    return
                text = self.stage_text()
                if self.decorate:
                    self._emit("%s … %s" % (self.prefix(), text or "working"))
                else:
                    self._last_emit = time.time()
            self._status()

    def close(self, message: Optional[str] = None) -> None:
        """The build is over: stop the heartbeat and write the state a last time."""
        if message:
            self(message)
        self._stop.set()
        self._status()
        self._alive = False
        if self in _ACTIVE:
            _ACTIVE.remove(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
        return False

    # -- this computer's rates ---------------------------------------------------------------
    @staticmethod
    def _load_rates(path: Optional[str]) -> dict:
        if not path:
            return {}
        try:
            with open(path) as f:
                data = json.load(f)
            return {k: float(v["rate"]) for k, v in data.items() if v.get("rate")}
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return {}

    def _record(self, s: _Stage) -> None:
        """A stage that really ran (not one from the cache, which ends in a fraction of
        its estimate) gives this computer's rate for it."""
        if not self.timings_file or not s.scale:
            return
        seconds = s.seconds(time.time())
        if seconds < 30 or (s.estimate and seconds < 0.2 * s.estimate):
            return
        try:
            try:
                with open(self.timings_file) as f:
                    data = json.load(f)
            except (OSError, ValueError):
                data = {}
            data[s.key] = {"rate": seconds / s.scale, "seconds": round(seconds, 1), "scale": s.scale,
                           "unit": s.unit, "when": time.strftime("%Y-%m-%d %H:%M")}
            os.makedirs(os.path.dirname(self.timings_file), exist_ok=True)
            tmp = self.timings_file + ".new"
            with open(tmp, "w") as f:
                json.dump(data, f, indent=1, sort_keys=True)
            os.replace(tmp, self.timings_file)
        except OSError:
            pass


def _count(x) -> str:
    return "{:,}".format(int(x)) if x == int(x) else "%.1f" % x


def _after_fork_in_child() -> None:
    # a forked worker must not print the parent's progress or write its status file
    for t in _ACTIVE:
        t._alive = False
        t._lock = threading.RLock()
    del _ACTIVE[:]


if hasattr(os, "register_at_fork"):
    os.register_at_fork(after_in_child=_after_fork_in_child)


# -- for the build code: any progress callable, a Tracker or None ------------------------------

def start(progress, key: str, total=None, message: Optional[str] = None) -> None:
    if progress is None:
        return
    if isinstance(progress, Tracker):
        progress.start(key, total, message)
    elif message:
        progress(message)


def advance(progress, key: str, n: float = 1, message: Optional[str] = None) -> None:
    if progress is None:
        return
    if isinstance(progress, Tracker):
        progress.advance(key, n, message)
    elif message:
        progress(message)


def grow(progress, key: str, n: float) -> None:
    if isinstance(progress, Tracker):
        progress.grow(key, n)


def update(progress, key: str, done: float, total: float, message: Optional[str] = None) -> None:
    if progress is None:
        return
    if isinstance(progress, Tracker):
        progress.update(key, done, total, message)
    elif message:
        progress(message)


def finish(progress, key: str, message: Optional[str] = None) -> None:
    if progress is None:
        return
    if isinstance(progress, Tracker):
        progress.finish(key, message)
    elif message:
        progress(message)


def plan(progress, key: str, scale: float) -> None:
    if isinstance(progress, Tracker):
        progress.plan(key, scale)


def reset(progress, keys) -> None:
    if isinstance(progress, Tracker):
        progress.reset(keys)


def show(path: str) -> str:
    """The text ``python3 -m ntg1 progress`` prints for a status file."""
    with open(path) as f:
        st = json.load(f)
    age = time.time() - st["updated"]
    mem = st.get("memory") or {}
    lines = ["%s  %.1f%%  %s in, %s left%s" % (
        path, st["percent"], _clock(st["elapsed_s"] + age),
        "~" + _clock(st["eta_s"]) if st.get("eta_s") is not None else "?",
        "" if age < 300 else "  (no update for %s: stopped?)" % _clock(age))]
    if mem.get("own") is not None:
        lines.append("memory: %s main + %d workers %s, %s free; peak %s" % (
            _gb(mem["own"]), mem.get("worker_count") or 0, _gb(mem.get("workers")), _gb(mem.get("free")),
            _gb(st.get("peak_memory"))))
    for s in st["stages"]:
        if not s["planned"]:
            continue
        mark = "done" if s["finished"] else ("%5.1f%%" % (100 * s["fraction"]) if s["seconds"] else "")
        count = ("%s/%s" % (_count(s["done"]), _count(s["total"]))) if s["total"] and not s["finished"] else ""
        lines.append("  %-30s %6s %-15s %8s  (est. %s)" % (s["label"], mark, count, _clock(s["seconds"]) if s["seconds"] else "",
                                                          _clock(s["estimate_s"])))
    if st.get("last"):
        lines.append("last: " + st["last"])
    return "\n".join(lines)
