"""Progress in percent for long builds (ROADMAP M6, "Progress in percent for every
long-running task").

A build is a list of **stages** (cutting the extracts, the roads from OSM, levels 3 and
4 over the group, the layout, writing the image …). Each stage has

* an **estimate** in seconds, planned from its scale (megabytes of the extracts' parts,
  of the extracts or of the image) times a rate: the Mac Pro's measured rates
  (``OSM_STAGES``) until this computer has run the stage itself, then this computer's
  own rate (``~/.cache/ntg1/timings.json``). A stage whose units come from the build
  cache counts those at its **cached rate** instead (``plan(key, scale, cached)``): the
  build tells each stage, as it starts, how much of it is in the cache; before that, the
  stages that the last run in the same cache finished count as cached
  (``previous_status``). The stages that run over the tiles in worker processes are
  scaled by one worker's share (``parallel_scale``), so a dense region with large parts
  and a single tile both come out right (Dec 11: the estimates said 19 h for a Czech
  build of 2 h 16 min and 28 h for a Benelux restart of 3 h 26 min);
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

# Seconds per unit of scale, measured on the Mac Pro with 11 workers (Czechia v6 and the
# Benelux builds, Dec 10; docs/PERFORMANCE.md). Units: "part MB" the tiles' parts of the
# extracts (``osm_xac.write_clips``), "share MB" one worker's share of them
# (``parallel_scale``), "extract MB" the countries' extract files, "image MB" the source
# image. A run replaces a rate with its own (``TIMINGS_FILE``), a rate of another unit is
# not read.
OSM_STAGES = (
    # key, label, scale unit, seconds per scale unit
    ("renumber", "renumbering the kept regions", "job", 15.0),
    ("cut", "cutting the extracts", "MB", 0.45),
    ("roads", "roads from OSM", "share MB", 2.9),
    ("split", "split lines", "share MB", 2.7),
    ("input", "tile input and level 2", "share MB", 1.3),
    ("level2", "level 2 of split tiles", "split", 23.0),
    ("level3", "level 3 over the group", "part MB", 0.11),
    ("level4", "level 4 over the group", "part MB", 0.011),
    ("layout", "layout", "part MB", 0.92),
    ("index", "destination-entry index", "job", 660.0),
    ("entry", "destination entry", "extract MB", 1.0),
    ("map", "map", "extract MB", 1.7),
    ("assemble", "assembling the disc", "image MB", 0.01),
    ("write", "writing the image", "MB", 0.13),
    ("verify", "reading the image back", "MB", 0.002),
)

# Seconds per unit of scale of a stage read from the build cache (the Benelux restart of
# Dec 10); another stage's cached units cost CACHED_SHARE of its rate. This computer's
# own cached rates replace them.
CACHED_RATES = {"roads": 0.02, "split": 0.05, "input": 0.01, "level2": 0.05, "level3": 0.001, "level4": 0.001,
                "layout": 0.001, "index": 10.0, "entry": 0.01, "map": 0.01}
CACHED_SHARE = 0.02
# Stages whose results the build cache keeps: on a restart in the same cache, what the
# last run finished of them is taken to come from the cache (until the stage says).
CACHEABLE = ("roads", "split", "input", "level2", "level3", "level4", "layout", "index", "entry", "map")

_MEASURED_AFTER = 60.0          # a stage's own speed is used after this many seconds
# the stages that have not run yet go at their estimates times the speed of those that
# have, within these bounds: the rates are this computer's own (timings.json), so a stage
# far off its rate says more about that stage (Benelux's split lines, 2 at once for
# memory instead of 11) than about the computer (Dec 11: 12 h shown for a 3 h restart)
SPEED_BOUNDS = (0.5, 2.0)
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
    """{"own", "workers", "worker_count", "free"} in bytes: this process's memory, that of
    all its descendants, and the memory the system still has. The memory of a process is
    its footprint, compressed and swapped pages included, and "free" leaves out what the
    system had to compress (``ntg1.memory``): the resident set and the free plus inactive
    pages of macOS showed "7.7 GB workers, 10 GB free" while the workers took 84 GB and
    the computer ran out (Dec 7). Values are None where unknown."""
    from . import memory as M
    out = {"own": None, "workers": None, "worker_count": 0, "free": None}
    if sys.platform == "win32":             # no ps; the build runs in one process there
        out.update(own=M.footprint(os.getpid()), workers=0, free=M.available())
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
        out["own"] = M.footprint(me) or rss.get(me)
        todo, total, count = list(children.get(me, ())), 0, 0
        while todo:
            p = todo.pop()
            total += M.footprint(p) or rss.get(p, 0)
            count += 1
            todo.extend(children.get(p, ()))
        out["workers"], out["worker_count"] = total, count
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    out["free"] = M.available()
    return out


# -- the tracker -------------------------------------------------------------------------------

def parallel_scale(sizes, workers: int) -> float:
    """The scale of a stage that runs its units in ``workers`` processes: one worker's
    share of ``sizes`` (MB each), and never less than the largest unit."""
    sizes = list(sizes)
    if not sizes:
        return 0.0
    return max(sum(sizes) / max(1, min(workers, len(sizes))), max(sizes))


class _Stage:
    def __init__(self, key: str, label: str, unit: str, rate: float, cached_rate: Optional[float] = None):
        self.key, self.label, self.unit, self.rate = key, label, unit, rate
        self.cached_rate = cached_rate if cached_rate is not None else CACHED_RATES.get(key, CACHED_SHARE * rate)
        self.scale = 0.0                # planned scale (MB …) of the units to compute
        self.cached = 0.0               # planned scale of the units that come from the build cache
        self.told = False               # the build said how much is cached (not only guessed)
        self.done, self.total = 0.0, None
        self.started = self.finished = None
        self.planned = False

    @property
    def estimate(self) -> float:
        return self.scale * self.rate + self.cached * self.cached_rate if self.planned else 0.0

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
            own = rates.get(key, {})
            if own.get("unit", unit) != unit:       # measured in another unit (before Dec 11)
                own = {}
            self.stages[key] = _Stage(key, label, unit, own.get("rate", rate), own.get("cached_rate"))
        # what the last run with this status file finished: on a restart in the same build
        # cache those stages are taken to come from the cache (``plan``)
        self.previous = previous_status(status_file)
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
    def plan(self, key: str, scale: float, cached: Optional[float] = None) -> None:
        """The stage will run, at this scale (MB …): its estimate counts. ``cached``: the
        part of the scale that comes from the build cache (then ``scale`` is the rest).
        Without it, a cacheable stage keeps what the build said before, or else what the
        last run in this cache finished counts as cached."""
        with self._lock:
            s = self.stages[key]
            scale = float(scale)
            if cached is not None:
                s.scale, s.cached, s.told = scale, float(cached), True
            elif s.told:
                whole = s.scale + s.cached
                s.cached = s.cached * scale / whole if whole else 0.0
                s.scale = scale - s.cached
            else:
                f = self.previous.get(key, 0.0) if key in CACHEABLE else 0.0
                s.scale, s.cached = scale * (1 - f), scale * f
            s.planned = True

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
                s.told = False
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
            speed = min(max(speed, SPEED_BOUNDS[0]), SPEED_BOUNDS[1])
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
                            "estimate_s": int(s.estimate), "scale": s.scale, "cached": s.cached,
                            "unit": s.unit, "done": s.done, "total": s.total,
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
        """{stage: {"rate", "cached_rate", "unit"}} of this computer (those it has)."""
        if not path:
            return {}
        try:
            with open(path) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        out = {}
        for k, v in (data.items() if isinstance(data, dict) else ()):
            try:
                rates = {r: float(v[r]) for r in ("rate", "cached_rate") if v.get(r)}
            except (TypeError, ValueError, AttributeError):
                continue
            if rates:
                out[k] = dict(rates, unit=v.get("unit"))
        return out

    def _record(self, s: _Stage) -> None:
        """A stage that ran gives this computer's rate for it: computed in full (at least
        30 s) its rate, wholly from the build cache its cached rate. A stage that was
        partly cached, or did not say (``plan`` with ``cached``) although it can come from
        the cache, gives neither."""
        if not self.timings_file or not (s.scale or s.cached):
            return
        seconds = s.seconds(time.time())
        if s.scale and not s.cached:
            if seconds < 30 or (s.key in CACHEABLE and not s.told):
                return
            entry = {"rate": seconds / s.scale, "seconds": round(seconds, 1), "scale": s.scale}
        elif s.cached and not s.scale and s.told:
            if seconds < 1:
                return
            entry = {"cached_rate": seconds / s.cached, "cached_seconds": round(seconds, 1), "cached_scale": s.cached}
        else:
            return
        try:
            try:
                with open(self.timings_file) as f:
                    data = json.load(f)
            except (OSError, ValueError):
                data = {}
            old = data.get(s.key) if isinstance(data.get(s.key), dict) and data[s.key].get("unit") == s.unit else {}
            data[s.key] = dict(old, **entry, unit=s.unit, when=time.strftime("%Y-%m-%d %H:%M"))
            os.makedirs(os.path.dirname(self.timings_file), exist_ok=True)
            tmp = self.timings_file + ".new"
            with open(tmp, "w") as f:
                json.dump(data, f, indent=1, sort_keys=True)
            os.replace(tmp, self.timings_file)
        except OSError:
            pass


def previous_status(path: Optional[str]) -> dict:
    """{stage: fraction done} of the run that last wrote the status file ``path`` (a
    finished stage 1.0), for a build begun again in the same cache; {} without one."""
    if not path:
        return {}
    try:
        with open(path) as f:
            st = json.load(f)
        return {s["key"]: (1.0 if s.get("finished") else float(s.get("fraction") or 0.0))
                for s in st.get("stages", ()) if s.get("planned")}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def _count(x) -> str:
    if x >= 1e7:                                # bytes: in MB
        return "{:,} MB".format(int(round(x / 1e6)))
    return "{:,}".format(int(round(x))) if x >= 100 or x == int(x) else "%.1f" % x


_FORKING = threading.local()
_OLD_STREAMS = []


def _before_fork() -> None:
    # No thread of ours may be inside a line's write while the process is copied. The copy
    # has the stream's lock as it was, held by a thread that does not exist there, and the
    # forked worker then waits for ever at its next flush of that stream: multiprocessing
    # flushes both standard streams when a worker ends. A build of Germany stood so for
    # twenty minutes (Dec 19): a job was forked in the second the heartbeat wrote its line.
    # Every line of a tracker is written under its lock, so the fork takes the locks first.
    held = []
    for t in list(_ACTIVE):
        t._lock.acquire()
        held.append(t._lock)
    _FORKING.held = held


def _after_fork_in_parent() -> None:
    held, _FORKING.held = getattr(_FORKING, "held", ()), []
    for lock in reversed(held):
        lock.release()


def _fresh_std_streams() -> None:
    """In a forked worker: new objects for the standard streams. Whatever thread of the
    parent wrote to one of them at the fork (a warning, a print outside a tracker), the old
    object's lock may be held for ever and its buffer holds text that is the parent's to
    write. Only the process's own streams are replaced; one that a caller put in their
    place (a test, the app) is left alone."""
    for name, fd in (("stdout", 1), ("stderr", 2)):
        old = getattr(sys, name, None)
        if old is None or old is not getattr(sys, "__%s__" % name, None):
            continue
        try:
            new = open(fd, "w", buffering=1, encoding=old.encoding, errors=old.errors, closefd=False)
        except (OSError, ValueError, AttributeError, LookupError):
            continue
        _OLD_STREAMS.append(old)                # never closed: closing would wait for its lock
        setattr(sys, name, new)
        setattr(sys, "__%s__" % name, new)


def _after_fork_in_child() -> None:
    # a forked worker must not print the parent's progress or write its status file
    for t in _ACTIVE:
        t._alive = False
        t._lock = threading.RLock()
    del _ACTIVE[:]
    _FORKING.held = []
    _fresh_std_streams()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(before=_before_fork, after_in_parent=_after_fork_in_parent,
                        after_in_child=_after_fork_in_child)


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


def plan(progress, key: str, scale: float, cached: Optional[float] = None) -> None:
    if isinstance(progress, Tracker):
        progress.plan(key, scale, cached)


def plan_units(progress, key: str, sizes: dict, cached=None, workers: Optional[int] = None) -> None:
    """``plan`` for a stage over units of ``sizes`` ({unit: MB}) of which those in ``cached``
    come from the build cache (None: not known, ``Tracker.plan`` guesses); with
    ``workers``, the units run in that many processes (``parallel_scale``), else one
    after another."""
    if not isinstance(progress, Tracker):
        return
    if cached is None:
        progress.plan(key, parallel_scale(sizes.values(), workers) if workers else float(sum(sizes.values())))
        return
    cached = set(cached)
    todo = [v for k, v in sizes.items() if k not in cached]
    kept = [v for k, v in sizes.items() if k in cached]
    if workers:
        progress.plan(key, parallel_scale(todo, workers), parallel_scale(kept, workers))
    else:
        progress.plan(key, float(sum(todo)), float(sum(kept)))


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
