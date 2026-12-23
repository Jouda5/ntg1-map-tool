"""The computer's memory, and forked jobs that fit in it.

Why (Dec 7, the Mac Pro, 48 GB): the Benelux build ran "tile input and level 2" in 11
workers sized at 3.5 GB each (``osm_country.default_workers`` then). Its largest tiles (the
heaviest go first) took 3 to 12.6 GB each, about 84 GB in all; macOS compressed what did
not fit until its compressor was full, showed the out-of-memory dialog (with the build's
memory under Terminal, the app it was started from) and stopped responding. The build's
own lines said "7.7 GB workers, 10 GB free" the whole time: they showed the resident set,
which on macOS leaves out compressed pages, and counted inactive pages as free.

So:

* ``footprint(pid)`` is a process's memory with its compressed and swapped pages (macOS:
  ``phys_footprint``, what Activity Monitor shows; Linux: resident + swapped, what several
  processes hold split among them);
* ``own_bytes(pid)`` is what a process alone holds, what a job adds to the memory in use: a
  forked job begins with all of its parent's pages, and a page is its own once it writes to it;
* ``available()`` is the memory still there without compressing or swapping: on macOS
  the physical memory less wired, anonymous and compressed pages *at their uncompressed
  size*, so memory squeezed into the compressor counts as used, not as free (and less
  what this process freed and the system has not taken back, ``_darwin_reusable``);
  Linux ``MemAvailable``;
* ``run_forked`` runs jobs in forked processes, one process a job, starting a job only
  while the memory it is expected to need is available (an estimate from the jobs' own
  peaks so far, per byte of ``size``), and when memory runs short anyway it stops the job
  started last and runs it again later. One job always runs, so a computer too small for
  two still finishes, more slowly.

Windows has no ``fork`` (``can_fork``): a build there runs its jobs one after another in
its own process. ``NTG1_NO_FORK=1`` does the same on macOS and Linux, to check that way.
"""
from __future__ import annotations

import os
import sys
import time
from typing import Callable, Optional

GB = 1 << 30
# memory kept free when starting a job: max(this, this fraction of the computer's memory)
RESERVE_BYTES, RESERVE_FRACTION = 2 * GB, 0.08
# below this (max of the two) the job started last is stopped and runs again later
CRITICAL_BYTES, CRITICAL_FRACTION = 1 * GB, 0.04
# a job's estimate before any job has finished: this many bytes per byte of its size, or
# ``DEFAULT_JOB_BYTES`` for a job without a size; then the largest peak seen per byte, plus
# (the prior: the steepest line a build's jobs have shown is 21.5 per byte, a tile's input
# before Dec 18; at 40 a stage's largest job ran alone until it ended, minutes of a stage)
PRIOR_PER_SIZE, DEFAULT_JOB_BYTES, MARGIN = 24.0, 4 * GB, 1.15
TICK = 0.5                      # seconds between looks at the memory


def can_fork() -> bool:
    """Whether jobs may run in forked processes (they share the parent's memory as it
    was): not on Windows, which has no ``fork``, and not with ``NTG1_NO_FORK`` set to
    anything but 0 (a build as on Windows, to check that way elsewhere)."""
    if os.environ.get("NTG1_NO_FORK", "0") not in ("", "0"):
        return False
    import multiprocessing
    return "fork" in multiprocessing.get_all_start_methods()


def process_context():
    """The multiprocessing context for a process of its own that is given everything it
    needs as arguments: ``fork`` where ``can_fork``, else ``spawn`` (a fresh interpreter;
    the arguments and the target must pickle)."""
    import multiprocessing
    return multiprocessing.get_context("fork" if can_fork() else "spawn")


# -- the computer ------------------------------------------------------------------------------

def _real_total() -> Optional[int]:
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (AttributeError, ValueError, OSError):
        pass
    if os.name == "nt":
        st = _windows_status()
        return st.total if st else None
    return None


def _real_available() -> Optional[int]:
    try:
        if sys.platform == "darwin":
            vm = _darwin_vm()
            if vm is None:
                return None
            used = vm["wired"] + vm["anonymous"] + vm["compressed"] - _darwin_reusable() - _waiting_reusable()
            return max(0, (_real_total() or 0) - used)
        if os.path.exists("/proc/meminfo"):
            with open("/proc/meminfo") as f:
                for line in f:
                    if line.startswith("MemAvailable:"):
                        return int(line.split()[1]) * 1024
            return None
        if os.name == "nt":
            st = _windows_status()
            return st.free if st else None
    except (OSError, ValueError):
        pass
    return None


# NTG1_PRETEND_MEMORY_GB=16: take this computer for one with that much memory, to see on
# a large one what a build does on a small one. ``total`` is that much, and ``available``
# is what is available here less a fixed amount: what was available when it was first
# asked, less what such a computer has to give with ``PRETEND_OTHER_GB`` in use by the
# rest (NTG1_PRETEND_OTHER_GB overrides). So the worker counts and the scheduler act as
# there, and the build's lines show the memory left there: a build whose "free" reaches
# zero would compress or swap. (The processes still have this computer's real memory:
# nothing gets slow or fails here.)
PRETEND_OTHER_GB = 5.0
_PRETEND: list = []             # [(total, bytes of the available that do not exist) or None]


def _pretended(want_gb, other_gb, real: Optional[int], free: Optional[int]) -> Optional[tuple]:
    """(total, held back) for a pretended computer of ``want_gb`` GB with ``other_gb`` in
    use by the rest, on one with ``real`` bytes of which ``free`` are available now; None
    for none, or one no smaller than this."""
    try:
        want = int(float(want_gb or 0) * GB)
        other = int(float(other_gb if other_gb not in (None, "") else PRETEND_OTHER_GB) * GB)
    except ValueError:
        return None
    if want <= 0 or not real or want >= real or free is None:
        return None
    return want, max(0, free - max(0, want - other))


def _pretend() -> Optional[tuple]:
    if not _PRETEND:            # once, in the first process that asks: its forks take it over
        gb = os.environ.get("NTG1_PRETEND_MEMORY_GB")
        _PRETEND.append(_pretended(gb, os.environ.get("NTG1_PRETEND_OTHER_GB"), _real_total(), _real_available())
                        if gb else None)
    return _PRETEND[0]


def total() -> Optional[int]:
    """The computer's memory in bytes, None if unknown."""
    p = _pretend()
    return p[0] if p else _real_total()


def available() -> Optional[int]:
    """Bytes that can still be had without compressing or swapping (module notes), None
    where unknown."""
    free = _real_available()
    p = _pretend()
    return max(0, free - p[1]) if p and free is not None else free


def footprint(pid: Optional[int] = None) -> Optional[int]:
    """A process's memory in bytes, its compressed and swapped pages included (module
    notes); None where unknown or the process is gone."""
    pid = os.getpid() if pid is None else pid
    try:
        if sys.platform == "darwin":
            return _darwin_footprint(pid)
        if os.path.exists("/proc/%d/smaps_rollup" % pid):    # shared pages split among sharers
            pss = 0
            with open("/proc/%d/smaps_rollup" % pid) as f:
                for line in f:
                    if line.startswith(("Pss:", "SwapPss:")):
                        pss += int(line.split()[1]) * 1024
            return pss
        if os.name == "nt":
            return _windows_footprint(pid)
        if os.path.exists("/proc/%d/status" % pid):
            rss = swap = 0
            with open("/proc/%d/status" % pid) as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        rss = int(line.split()[1]) * 1024
                    elif line.startswith("VmSwap:"):
                        swap = int(line.split()[1]) * 1024
            return rss + swap
    except (OSError, ValueError):
        pass
    return None


def own_bytes(pid: Optional[int] = None) -> Optional[int]:
    """The bytes a process shares with no other, its swapped pages included: what ends with
    it, and what a forked job has added since its start. ``footprint`` where the system does
    not tell them apart; None where unknown or the process is gone.

    A job was measured by its ``footprint``, in which a page that n processes hold counts for
    a n-th. The disc of Poland and the Baltic countries was put together by a process of 5.6 GB
    (Dec 23): a job beside it alone was 2.8 GB for that, of which 50 to 120 MB were its own,
    the estimate for the next went to 2.9 GB, and with 8 GB free the jobs ran one or two at a
    time instead of twelve. The fewer there were, the larger each looked."""
    pid = os.getpid() if pid is None else pid
    try:
        with open("/proc/%d/smaps_rollup" % pid) as f:
            return 1024 * sum(int(line.split()[1]) for line in f
                              if line.startswith(("Private_Clean:", "Private_Dirty:", "SwapPss:")))
    except (OSError, ValueError):
        return footprint(pid)


_LIBC = None


def _libc():
    global _LIBC
    if _LIBC is None:
        import ctypes
        import ctypes.util
        _LIBC = ctypes.CDLL(ctypes.util.find_library("c") or "/usr/lib/libSystem.B.dylib", use_errno=True)
    return _LIBC


def _darwin_footprint(pid: int) -> Optional[int]:
    import ctypes
    buf = ctypes.create_string_buffer(512)          # rusage_info_v0 is 96 bytes
    if _libc().proc_pid_rusage(ctypes.c_int(pid), ctypes.c_int(0), buf) != 0:
        return None
    # rusage_info_v0: uuid[16], user, system, pkg_idle_wkups, interrupt_wkups, pageins,
    # wired_size, resident_size, phys_footprint, ... (uint64 each)
    return int.from_bytes(buf.raw[16 + 7 * 8:16 + 8 * 8], sys.byteorder)


def _darwin_vm() -> Optional[dict]:
    """{"wired", "anonymous", "compressed", "free", "file"} in bytes (host_statistics64;
    "compressed": the pages in the compressor at their uncompressed size)."""
    import ctypes

    class VmStatistics64(ctypes.Structure):
        _fields_ = [("free_count", ctypes.c_uint32), ("active_count", ctypes.c_uint32),
                    ("inactive_count", ctypes.c_uint32), ("wire_count", ctypes.c_uint32),
                    ("zero_fill_count", ctypes.c_uint64), ("reactivations", ctypes.c_uint64),
                    ("pageins", ctypes.c_uint64), ("pageouts", ctypes.c_uint64),
                    ("faults", ctypes.c_uint64), ("cow_faults", ctypes.c_uint64),
                    ("lookups", ctypes.c_uint64), ("hits", ctypes.c_uint64),
                    ("purges", ctypes.c_uint64), ("purgeable_count", ctypes.c_uint32),
                    ("speculative_count", ctypes.c_uint32), ("decompressions", ctypes.c_uint64),
                    ("compressions", ctypes.c_uint64), ("swapins", ctypes.c_uint64),
                    ("swapouts", ctypes.c_uint64), ("compressor_page_count", ctypes.c_uint32),
                    ("throttled_count", ctypes.c_uint32), ("external_page_count", ctypes.c_uint32),
                    ("internal_page_count", ctypes.c_uint32),
                    ("total_uncompressed_pages_in_compressor", ctypes.c_uint64)]   # natural alignment
    libc = _libc()
    libc.mach_host_self.restype = ctypes.c_uint32
    host = libc.mach_host_self()
    st = VmStatistics64()
    count = ctypes.c_uint32(ctypes.sizeof(st) // 4)
    HOST_VM_INFO64 = 4
    if libc.host_statistics64(host, HOST_VM_INFO64, ctypes.byref(st), ctypes.byref(count)) != 0:
        return None
    page = os.sysconf("SC_PAGE_SIZE")
    return {"wired": st.wire_count * page, "anonymous": st.internal_page_count * page,
            "compressed": st.total_uncompressed_pages_in_compressor * page,
            "free": (st.free_count + st.speculative_count) * page, "file": st.external_page_count * page}


def _darwin_reusable() -> int:
    """Bytes this process has freed that the system has not taken back yet. A large block
    stays mapped after ``free`` as "reusable" pages: they are not in the process's
    footprint, the system takes them when it needs memory (nothing is compressed or
    written), but until then it counts them among the anonymous pages. Germany's build
    (Dec 16): the main process read 109 tiles' split lines, about 100 MB each, and with
    a footprint of 1.6 GB had 14.2 GB of them; ``available`` said 7 GB where 21 GB were
    to be had, and the next stage ran its 416 jobs one at a time."""
    import ctypes
    try:
        libc = _libc()
        info = (ctypes.c_uint64 * 64)()         # task_vm_info: reusable is its 11th 8 bytes
        count = ctypes.c_uint32(len(info) * 2)
        libc.mach_task_self.restype = ctypes.c_uint32
        TASK_VM_INFO = 22
        if libc.task_info(libc.mach_task_self(), TASK_VM_INFO, ctypes.byref(info), ctypes.byref(count)) != 0:
            return 0
        return int(info[10])
    except (OSError, AttributeError, ValueError):
        return 0


# The reusable pages of the processes that wait for this one (``apart``): one shared cell
# of 8 bytes each, which the waiting process keeps up to date. A process can ask the
# system for its own such pages alone, and what the allocator keeps in regions that are
# partly in use it cannot give back (``give_back`` frees the large blocks only): Germany's
# main process still waited with 2.3 GB of them, and its map's process ran its jobs one
# at a time with 3.3 GB to be had (Dec 19).
_WAITING: list = []


def _waiting_reusable() -> int:
    total = 0
    for cell in _WAITING:
        try:
            total += int.from_bytes(cell[:8], "little")
        except (ValueError, TypeError):         # a closed cell
            pass
    return total


class _Waiting:
    """This process's reusable pages in a cell that the process it waits for can read
    (``cell``, None where there are no such pages to tell of): written now, and then
    twice a second from ``start()`` to ``stop()``."""

    def __init__(self):
        self.cell = self.thread = self.done = None
        if sys.platform != "darwin":
            return
        import mmap
        try:
            self.cell = mmap.mmap(-1, 8)        # shared with the processes forked from here on
        except (OSError, ValueError):
            return
        self.write()

    def write(self) -> None:
        self.cell[:8] = max(0, _darwin_reusable()).to_bytes(8, "little")

    def start(self) -> None:
        if self.cell is None:
            return
        import threading
        self.done = threading.Event()

        def keep():
            while not self.done.wait(0.5):
                self.write()
        self.thread = threading.Thread(target=keep, name="ntg1-waiting", daemon=True)
        self.thread.start()

    def stop(self) -> None:
        if self.thread is not None:
            self.done.set()
            self.thread.join()
        if self.cell is not None:
            self.cell.close()


def give_back() -> None:
    """The memory this process has freed goes back to the system now (macOS; nothing
    elsewhere). The allocator keeps freed large blocks mapped as "reusable" pages, which
    the system counts as used until it needs them. ``available`` takes this process's
    own off (``_darwin_reusable``), but no other process can know of them: a process
    that waits for another with gigabytes of such pages makes that one see so much less
    memory than there is. Seen on Germany's map as a 16 GB computer would run it (Dec
    19): the main process waited with 8 GB of them, the map's process found nothing
    available with 4 GB to be had, and ran its jobs of 0.2 GB one at a time, for hours."""
    if sys.platform != "darwin":
        return
    import ctypes
    try:
        relief = _libc().malloc_zone_pressure_relief
        relief.restype, relief.argtypes = ctypes.c_size_t, [ctypes.c_void_p, ctypes.c_size_t]
        relief(None, 0)
    except (OSError, AttributeError, ValueError):
        pass


def _windows_status():
    import ctypes

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                    ("free", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                    ("page_free", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                    ("virtual_free", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]
    status = Status(length=ctypes.sizeof(Status))
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        return status
    return None


def _windows_footprint(pid: int) -> Optional[int]:
    """A process's private bytes (committed memory of its own, paged out or not: what
    Task Manager calls the commit size), None if it cannot be asked."""
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("page_faults", wintypes.DWORD),
                    ("peak_working_set", ctypes.c_size_t), ("working_set", ctypes.c_size_t),
                    ("peak_paged_pool", ctypes.c_size_t), ("paged_pool", ctypes.c_size_t),
                    ("peak_nonpaged_pool", ctypes.c_size_t), ("nonpaged_pool", ctypes.c_size_t),
                    ("pagefile", ctypes.c_size_t), ("peak_pagefile", ctypes.c_size_t),
                    ("private", ctypes.c_size_t)]
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel32.OpenProcess(0x1000 | 0x0010, False, pid)  # QUERY_LIMITED_INFORMATION | VM_READ
    if not handle:
        return None
    try:
        c = Counters(cb=ctypes.sizeof(Counters))
        if not kernel32.K32GetProcessMemoryInfo(handle, ctypes.byref(c), c.cb):
            return None
        return int(c.private or c.pagefile)
    finally:
        kernel32.CloseHandle(handle)


def reserve(memory: Optional[int] = None) -> int:
    memory = total() if memory is None else memory
    return int(max(RESERVE_BYTES, RESERVE_FRACTION * (memory or 0)))


def critical(memory: Optional[int] = None) -> int:
    memory = total() if memory is None else memory
    return int(max(CRITICAL_BYTES, CRITICAL_FRACTION * (memory or 0)))


# -- jobs in forked processes ------------------------------------------------------------------

class WorkerDied(RuntimeError):
    """A job's process ended without a result (killed by the system: out of memory?)."""


class _Remote(Exception):
    def __init__(self, text: str):
        super().__init__(text)


_STACKS = None                  # the file ``watch_stacks`` writes (kept open)


def watch_stacks() -> None:
    """With ``NTG1_STACKS=<seconds>`` in the environment: this process writes the Python
    stack of every thread to ``<NTG1_STACKS_FILE, default ntg1-stacks>-<pid>.txt`` every
    that many seconds, so a stage that says nothing for hours shows where it is. Called
    by the command line and by every forked job (a fork does not keep the thread).
    Without the variable it does nothing.

    A thread of our own calls ``faulthandler.dump_traceback``; not
    ``dump_traceback_later``, whose timer thread a forked process inherits as a lock
    held by nobody: arming it again in the fork waits for that lock for ever (Dec 16:
    every worker of a build stood still at its first line for three hours)."""
    global _STACKS
    try:
        every = float(os.environ.get("NTG1_STACKS", "0") or 0)
    except ValueError:
        return
    if every <= 0:
        return
    import faulthandler
    import threading
    try:
        out = _STACKS = open("%s-%d.txt" % (os.environ.get("NTG1_STACKS_FILE", "ntg1-stacks"), os.getpid()), "w")
    except OSError:
        return

    def watch():
        while True:
            time.sleep(every)
            try:
                out.write("--- %s\n" % time.strftime("%H:%M:%S"))
                out.flush()
                faulthandler.dump_traceback(out, all_threads=True)
                out.flush()
            except (OSError, ValueError):
                return
    threading.Thread(target=watch, name="ntg1-stacks", daemon=True).start()


def _child(conn, fn, item, initializer) -> None:
    import gc
    # what the job inherited is not its collector's: a collection here would write into
    # every object of the process it was forked from, and so copy that process's memory.
    # (Freezing there instead, and unfreezing after, would hand a process that was forked
    # itself the objects its own parent froze for it: ``apart``.)
    gc.freeze()
    watch_stacks()
    try:
        if initializer:
            initializer()
        result = ("ok", fn(item))
    except BaseException as e:      # noqa: BLE001 - the parent raises it
        import traceback
        text = traceback.format_exc()
        try:
            import pickle
            pickle.dumps(e)
            result = ("err", e, text)
        except Exception:           # noqa: BLE001
            result = ("err", _Remote(text), text)
    try:
        conn.send(result)
    finally:
        conn.close()


class _Job:
    __slots__ = ("index", "item", "proc", "conn", "started", "peak", "now", "estimate", "size")

    def __init__(self, index, item, proc, conn, estimate, size):
        self.index, self.item, self.proc, self.conn = index, item, proc, conn
        self.started, self.peak, self.now, self.estimate, self.size = time.time(), 0, 0, estimate, size


class Budget:
    """The memory estimate of a job (``run_forked``): ``base + per_size * size``, learned
    from the jobs' peaks (each with a margin): the line over all of them that is lowest
    at their mean size (``_line_over``), and never less than the smallest peak. Before a
    job has finished the priors hold; a running job above its estimate raises it at
    once. Jobs without a size: the largest peak seen.

    (Until Dec 18 the line went from the smallest peak through the steepest rise per
    byte above it. A job of next to no input a few MB above the smallest then gave
    thousands of bytes per byte: Germany's assembly read its tiles' link ends one
    process at a time with 15 GB free, after a tile of 548 bytes.)"""

    def __init__(self, base: int = 1 * GB, per_size: float = PRIOR_PER_SIZE, default: int = DEFAULT_JOB_BYTES):
        self.base, self.per_size, self.default = base, per_size, default
        self.floor = 0                  # the smallest peak of a finished job with a size (with the margin)
        self.peaks = []                 # (size, peak) of the finished jobs
        self.live = {}                  # size -> peak of running jobs that went over their estimate
        self.running_peak = 0           # the largest peak of a running job without a size

    def estimate(self, size: Optional[float]) -> int:
        if not size:
            seen = [MARGIN * p for s, p in self.peaks if not s]
            return int(max(max(seen) if seen else self.default, MARGIN * self.running_peak))
        return int(max(self.floor, self.base + self.per_size * size))

    def _fit(self) -> None:
        sized = [(s, MARGIN * p) for s, p in self.peaks if s]
        self.floor = int(min(p for _, p in sized))
        base, self.per_size = _line_over(sized + [(s, MARGIN * p) for s, p in self.live.items()])
        self.base = int(base) + 1

    def saw(self, peak: int, size: Optional[float], finished: bool) -> None:
        """A job's memory so far (``finished``: its peak)."""
        if not peak:
            return
        if not size:
            if finished:
                self.peaks.append((None, peak))
            else:
                self.running_peak = max(self.running_peak, peak)
            return
        if finished:
            self.peaks.append((size, peak))
            self.live = {}              # those still over say so again at the next look
            self._fit()
        elif MARGIN * peak > self.estimate(size) + 1:
            if self.floor:              # with the finished jobs' peaks: the line over them and this one
                self.live[size] = max(peak, self.live.get(size, 0))
                self._fit()
            else:                       # on the priors still
                self.per_size = (MARGIN * peak - self.base) / size


def _line_over(points: list) -> tuple:
    """(a, b) of the line ``a + b * size``, a >= 0 and b >= 0, that lies over all
    ``points`` (size, peak) and is lowest at their mean size: of all such lines the one
    with the smallest estimates in sum for jobs like these. It is the edge over the mean
    size of the points' upper hull; where that edge falls, the level of the highest
    point; where it would start below zero, the ray from zero over all points."""
    top: dict = {}
    for s, p in points:
        top[s] = max(p, top.get(s, 0))
    highest = max(top.values())
    if len(top) == 1:
        return highest, 0.0
    hull: list = []
    for s, p in sorted(top.items()):            # the upper hull, by size
        while len(hull) >= 2 and ((hull[-1][0] - hull[-2][0]) * (p - hull[-2][1])
                                  - (hull[-1][1] - hull[-2][1]) * (s - hull[-2][0])) >= 0:
            hull.pop()
        hull.append((s, p))
    mean = sum(s for s, _ in points) / len(points)
    (s0, p0), (s1, p1) = next((a, b) for a, b in zip(hull, hull[1:]) if mean <= b[0])
    b = (p1 - p0) / (s1 - s0)
    if b <= 0:
        return highest, 0.0
    a = p0 - b * s0
    if a < 0:
        return 0.0, max(p / s for s, p in top.items())
    return a, b


def run_forked(fn, items: list, workers: int, order: Optional[list] = None,
               done: Optional[Callable] = None, size: Optional[Callable] = None,
               initializer: Optional[Callable] = None, report: Optional[Callable] = None,
               budget: Optional[Budget] = None, probe: Optional[dict] = None) -> list:
    """[fn(item)] in item order, each in a forked process of its own (so its memory goes
    back when it ends), at most ``workers`` at once and only as many as the memory holds
    (module notes). ``order``: the indices in the order to start them (default as given).
    ``size(item)``: what a job's memory grows with (bytes of its input), None: all alike.
    ``done(item, result)`` is called in this process as each finishes; ``report(text)``
    when jobs are held back or stopped for memory. An exception in a job is raised here
    (the job's traceback as its cause). ``probe``: {"available", "footprint", "total"}
    callables in place of the module's (tests)."""
    import multiprocessing
    from multiprocessing.connection import wait
    probe = probe or {}
    avail_of, foot_of = probe.get("available", available), probe.get("footprint", own_bytes)
    memory = probe["total"]() if "total" in probe else total()
    keep, low = reserve(memory), critical(memory)
    budget = budget or Budget()
    if not can_fork():                  # Windows: one after another, here (``initializer``
        out = [None] * len(items)       # sets up a worker process, not this one)
        for i in (order if order is not None else range(len(items))):
            out[i] = fn(items[i])
            if done:
                done(items[i], out[i])
        return out
    before = len(budget.peaks)          # a budget that comes with the peaks of earlier runs
    ctx = multiprocessing.get_context("fork")
    queue = list(order if order is not None else range(len(items)))
    out = [None] * len(items)
    running: dict = {}                  # pid -> _Job
    workers = max(1, workers)
    cap = workers                       # lowered when a job had to be stopped, raised as jobs end
    calm_after = 0.0                    # no second stop before this (the memory comes back) unless very low
    fewest = workers + 1                # the fewest jobs at once reported so far
    died = set()                        # jobs whose process ended without a result once
    most, held, looked = 0, 0.0, time.time()    # the most at once; seconds with jobs held back for memory

    def sizes(i):
        return size(items[i]) if size else None

    def start(i):
        r, w = ctx.Pipe(duplex=False)
        p = ctx.Process(target=_child, args=(w, fn, items[i], initializer), daemon=True)
        p.start()
        w.close()
        running[p.pid] = _Job(i, items[i], p, r, budget.estimate(sizes(i)), sizes(i))

    def stop(job, again: bool):
        try:
            job.proc.kill()
        except OSError:
            pass
        job.proc.join()
        job.conn.close()
        running.pop(job.proc.pid, None)
        if again:
            queue.insert(0, job.index)

    def lost(job):
        """The job's process ended without a result: killed by the system (memory)? Once it
        runs again, alone; a second time is an error."""
        job.proc.join()
        job.conn.close()
        running.pop(job.proc.pid, None)
        if job.index in died:
            raise WorkerDied("the process of %s ended twice without a result (exit %s): out of memory?"
                             % (job.item, job.proc.exitcode))
        died.add(job.index)
        queue.insert(0, job.index)
        if report:
            report("the process of %s ended without a result (exit %s); it runs again"
                   % (job.item, job.proc.exitcode))
        return 1

    try:
        while queue or running:
            # what the running jobs use now, and what they may still take
            for job in running.values():
                f = foot_of(job.proc.pid)
                if f:
                    job.now, job.peak = f, max(job.peak, f)
                    budget.saw(job.peak, job.size, finished=False)
                    job.estimate = max(job.estimate, budget.estimate(job.size))
            free = avail_of()
            if free is not None and free < low and len(running) > 1 and (time.time() >= calm_after or free < low / 2):
                last = max(running.values(), key=lambda j: j.started)
                stop(last, again=True)
                cap, calm_after = max(1, len(running)), time.time() + 3.0
                if report:
                    report("memory low (%.1f GB available): stopped %s, it runs again later; %d at once"
                           % (free / GB, last.item, cap))
                continue
            while queue and len(running) < cap:
                i = queue[0]
                need = budget.estimate(sizes(i))
                if running and free is not None:
                    if queue[0] in died:
                        break                   # a job the system ended runs alone
                    promised = sum(max(0, j.estimate - j.now) for j in running.values())
                    if free - keep - promised < need:
                        if report and len(running) < fewest:
                            fewest = len(running)
                            report("memory: %d at once (%.1f GB available, %.1f GB promised, %.1f GB for the next)"
                                   % (len(running), free / GB, promised / GB, need / GB))
                        break
                queue.pop(0)
                start(i)
            most = max(most, len(running))
            if queue and len(running) < cap:
                held += time.time() - looked
            looked = time.time()
            if not running:
                continue
            ready = wait([j.conn for j in running.values()] + [j.proc.sentinel for j in running.values()],
                         timeout=TICK)
            for job in list(running.values()):
                if job.conn in ready:
                    try:
                        msg = job.conn.recv()
                    except EOFError:
                        lost(job)
                        continue
                    job.proc.join()
                    job.conn.close()
                    running.pop(job.proc.pid, None)
                    if msg[0] == "err":
                        err = msg[1]
                        err.__cause__ = _Remote(msg[2])
                        raise err
                    budget.saw(job.peak, job.size, finished=True)
                    out[job.index] = msg[1]
                    cap = min(workers, cap + 1)
                    if done:
                        done(items[job.index], msg[1])
                elif job.proc.sentinel in ready and not job.conn.poll():
                    lost(job)
    finally:
        for job in list(running.values()):
            stop(job, again=False)
    if report and len(budget.peaks) > before:
        report(told(budget, most, held, before))
    return out


def told(budget: Budget, most: int, held: float, since: int = 0) -> str:
    """What a run's jobs took, for the log: the numbers the next estimate of such jobs
    can start from (a stage's first jobs run on a guess, ``Budget``'s priors, unless the
    budget comes from an earlier run of such jobs: then the jobs from ``since`` on are
    this run's)."""
    peaks = [p for _, p in budget.peaks[since:]]
    sized = [(s, p) for s, p in budget.peaks[since:] if s]
    text = "memory: %d jobs took %.2f to %.2f GB each, up to %d at once" % (len(peaks), min(peaks) / GB, max(peaks) / GB, most)
    if sized:
        largest = max(sized)
        text += "; the largest (%.0f MB of input) %.2f GB; estimate %.2f GB + %.1f per byte" % (
            largest[0] / 1e6, largest[1] / GB, budget.base / GB, budget.per_size)
    if held >= 1:
        text += "; %d s with jobs held back for memory" % held
    return text


_APART: list = []           # not empty: this process is the other process of an ``apart``


def apart(fn, tell=None):
    """``fn()``, in a forked process of its own where a process can fork: the memory it
    takes goes back to the system when it ends, and this process grows by the result
    alone (which is pickled across). An exception of ``fn`` is raised here, the other
    process's traceback as its cause. With ``tell``: ``fn(say)``, and what the other
    process passes to ``say`` is passed to ``tell`` in this one (progress lines)."""
    import gc
    import multiprocessing
    import pickle
    import traceback
    if not can_fork() or multiprocessing.current_process().daemon:
        return fn() if tell is None else fn(tell)
    ctx = multiprocessing.get_context("fork")
    r, w = ctx.Pipe(duplex=False)

    def work():
        r.close()
        _APART.append(True)
        if waiting.cell is not None:
            _WAITING.append(waiting.cell)       # with the cells of those that wait for the one that waits
        watch_stacks()
        try:
            value = fn() if tell is None else fn(lambda x: w.send_bytes(pickle.dumps((None, x))))
            blob = pickle.dumps((True, value), protocol=pickle.HIGHEST_PROTOCOL)
        except BaseException as e:
            try:
                blob = pickle.dumps((False, (e, traceback.format_exc())))
            except Exception:
                blob = pickle.dumps((False, (RuntimeError(repr(e)), traceback.format_exc())))
        w.send_bytes(blob)
        w.close()
    gc.collect()
    give_back()                         # this process waits: what it freed is the other's to have,
    waiting = _Waiting()                # and what it cannot give back the other is told of
    gc.freeze()                         # the other process's collector copies nothing of ours
    try:
        child = ctx.Process(target=work)
        child.start()
    finally:
        if not _APART:                  # a process that was forked like this stays as it is: what it
            gc.unfreeze()               # got from its parent was frozen there, and would thaw with its own
    waiting.start()                     # a thread, so after the fork
    w.close()
    try:
        while True:
            ok, value = pickle.loads(r.recv_bytes())
            if ok is not None:
                break
            tell(value)
    except EOFError:
        ok, value = False, (RuntimeError("the process ended without a result (out of memory?)"), "")
    finally:
        r.close()
        child.join()
        waiting.stop()
    if not ok:
        raise value[0] from RuntimeError(value[1])
    return value
