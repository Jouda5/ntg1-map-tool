"""Whole regions rebuilt from OpenStreetMap: the first version with OSM data
(docs/APP.md section 12, ROADMAP "First version with OSM data").

The user picks regions as the original disc has them; every country in them is rebuilt
from OSM and the other regions are left out (``ntg1.osm_country.build_regions``, the
same as ``python3 -m ntg1 osm-regions``). The build runs in a child process of its
own: it takes hours for a large region and starts worker processes, and a cancel must
stop all of them at once. On macOS and Linux the child is forked and leads a process
group, and the group is killed; on Windows (no fork, ``ntg1.memory.can_fork``) it is a
fresh process (spawn) whose whole tree is ended with ``taskkill /T``, and the backend
runs its jobs one after another in it. The child reports by messages over a pipe;
``Progress`` turns the backend's progress lines into phase fractions."""
from __future__ import annotations

import atexit
import multiprocessing.util           # noqa: F401 - its exit handler (joins children) runs after stop_all
import os
import re
import signal
import subprocess
import sys
import time
import traceback
from typing import Optional

from .errors import ApiError
from .jobs import JobCancelled

AVAILABLE = True                        # every system since Dec 14 (Windows: in one process)
WINDOWS = os.name == "nt"
# countries built from OSM and read back in full, each on its own: all of them since Dec 24
# (docs/COUNTRIES.md "Results"; Czechia also driven in the car)
TRIED_COUNTRIES = {"AB", "AN", "AU", "BA", "BE", "BG", "CH", "CS", "CZ", "DE", "DM", "EE", "FI", "FR", "GI", "GR", "HR",
                   "HU", "IR", "IT", "LI", "LT", "LU", "LV", "MK", "MO", "NL", "NO", "PL", "PO", "RO", "SI", "SK",
                   "SM", "SP", "SW", "UK", "VA"}
# the build's own work folder (<cache>/build/<codes>) grows to about this many times the
# extracts, with the tiles' parts compressed and what a build no longer reads removed
# (Dec 19: Germany 4.9 GB -> 24.1 GB, Poland 2.4 GB -> 7.7 GB, Czechia 0.96 GB -> 6.0 GB;
# it was 16: Benelux 2.2 GB -> 32 GB)
WORK_PER_EXTRACT_BYTE = 6
# Czechia: 66 tiles in about 3 h with six workers, at most 10.7 GB (Dec 5); a rough rule
MINUTES_PER_TILE = 3.0
MINUTES_MIN = 10.0
# what a build of these extracts wants: the jobs that run at once follow the memory that
# is free, but a country's destination entry and the main process take what they take
# (Dec 19, as a 16 GB computer: Germany, 4.9 GB, 12.3 GB with all its processes; Poland,
# 2.4 GB, 8 GB)
MEMORY_BASE, MEMORY_PER_EXTRACT_BYTE, MEMORY_LEAST = 6 * 1024 ** 3, 2, 8 * 1024 ** 3
# the least any OSM build wants (the save step's warning); the OSM panel warns by the
# chosen countries' extracts (memory_wanted)
MEMORY_WANTED = MEMORY_LEAST


def memory_wanted(extract_bytes: float) -> int:
    """The computer's memory that a build of extracts of this size wants."""
    return int(max(MEMORY_LEAST, MEMORY_BASE + MEMORY_PER_EXTRACT_BYTE * extract_bytes))
WEIGHTS = {"prepare": 5, "roads": 70, "mapentry": 10, "write": 12, "verify": 3}

_TILE = r"ED722_\w{4}"
_GRAPH = re.compile(r"^%s: \d+ nodes, \d+ links from OSM$" % _TILE)
_INPUT = re.compile(r"^%s: input" % _TILE)
_LEVEL = re.compile(r"^level [34] over the group")
_LAYOUT = re.compile(r"^%s: \d+ blocks$" % _TILE)
_AGAIN = re.compile(r"built again with (.+) split$")


# How much a country's data grows when it is rebuilt from OpenStreetMap (Dec 21, the
# discs built so far; routing members original -> OSM): Germany 296 -> 394 MB (+33 %),
# Benelux 96 -> 119 MB (+24 %), Czechia 47 -> 55 MB (+19 %), Luxembourg +50 % of 2.4 MB;
# destination entry and the map's roads grow a little too (Czechia: +3 MB). GROWTH covers
# all of it, on the high side. A country the original covers thinly grows with its
# extract instead: the western Balkans (Albania, Bosnia, Serbia, North Macedonia) had
# 2.8 MB of roads and 67 MB from OSM, about 6-12 % of their extracts.
GROWTH = 0.40
GROWTH_PER_EXTRACT_BYTE = 0.06


def growth(code: str, road_bytes: int, extract_bytes: Optional[int]) -> int:
    """How many bytes the disc gains when country ``code`` (``road_bytes`` of original
    road data) is rebuilt from its extracts (``extract_bytes`` in all, None when not all
    are downloaded yet)."""
    g = GROWTH * road_bytes
    if extract_bytes:
        g = max(g, GROWTH_PER_EXTRACT_BYTE * extract_bytes - road_bytes)
    return int(g)


def size(analysis, plan_: dict, base_bytes: int) -> dict:
    """The size estimate of an OSM build: ``base_bytes`` (the disc with the plan's regions
    and the original data, ``Analysis.estimate``) plus each rebuilt country's ``growth``.
    For a disc of some regions it is on the high side: the OSM build blanks more of the
    map outside them (Dec 21: Germany alone 1.45 GB, this estimate 1.68 GB); for the whole
    of Europe it is close (Luxembourg from OSM: V19 + 1.7 MB)."""
    from ntg1 import osm_country as oc
    present = {e["path"]: e["bytes"] for e in plan_["extracts"]}
    per = {}
    for c in plan_["countries"]:
        parts = [present.get(p) for p in oc.country(c).extracts]
        extract = sum(parts) if parts and all(b is not None for b in parts) else None
        per[c] = growth(c, getattr(analysis, "road_bytes", {}).get(c, 0), extract)
    total = int(base_bytes + sum(per.values()))
    from .analysis import CAPACITY
    return {"iso_bytes": total, "base_bytes": int(base_bytes), "growth_bytes": total - int(base_bytes),
            "per_country": per, "capacity_bytes": CAPACITY, "fits": total <= CAPACITY}


def extracts_dir() -> str:
    from . import paths
    return os.path.join(paths.cache_dir(), "osm")


def build_cache(codes) -> str:
    from . import paths
    return os.path.join(paths.cache_dir(), "build", "-".join(codes))


def splits_dir() -> str:
    """Where a build keeps the tile splits it made, for the next build of the same
    selection (``ntg1.osm_country.splits_file``: a text file of a few KB a selection).
    Outside the build caches, which the user may delete."""
    from . import paths
    return os.path.join(paths.cache_dir(), "splits")


def phases(opts: dict) -> list:
    keys = ["prepare", "roads", "mapentry", "write"] + (["verify"] if opts["verify"] else [])
    return [(k, WEIGHTS[k]) for k in keys]


def command(source: str, out: str, regions: Optional[list], opts: dict, countries: Optional[list] = None) -> str:
    """The equivalent command line: ``osm-regions`` when every country of the regions is
    rebuilt, else ``osm-countries`` with the regions kept (``regions`` None: the whole
    disc is kept)."""
    if regions is None:
        parts = ["python3", "-m", "ntg1", "osm-countries", source, ",".join(countries), out]
    elif countries is None:
        parts = ["python3", "-m", "ntg1", "osm-regions", source, ",".join(str(r) for r in regions), out]
    else:
        parts = ["python3", "-m", "ntg1", "osm-countries", source, ",".join(countries), out,
                 "--regions", ",".join(str(r) for r in regions)]
    if not opts["keep_trailing"]:
        parts.append("--no-trailing")
    return " ".join('"%s"' % p if " " in p else p for p in parts)


def chosen(disc, analysis, regions: list, keep_original=()) -> tuple:
    """(every country of the regions, the countries rebuilt from OSM): all but those in
    ``keep_original``, which keep the disc's own map data."""
    from ntg1 import osm_country as oc
    every = oc.region_codes(disc, regions, analysis.table)
    unknown = sorted(set(keep_original) - set(every))
    if unknown:
        raise ApiError("bad_request", detail="not a country of the chosen regions: %s" % " ".join(unknown))
    return every, [c for c in every if c not in set(keep_original)]


def plan(disc, analysis, regions: list, keep_original=()) -> dict:
    """What an OSM build of these regions needs: countries (each with its tiles and
    whether it was tried), extracts (present or not), tiles, a rough time, the work
    space, and whether this was tried. ``keep_original``: countries of the regions that
    keep the disc's own data (``osm-countries … --regions``)."""
    from ntg1 import osm_country as oc
    from . import fsbrowse
    every, codes = chosen(disc, analysis, regions, keep_original)
    folder = extracts_dir()
    extracts, seen = [], set()
    for c in codes:
        for p in oc.country(c).extracts:
            if p in seen:
                continue
            seen.add(p)
            f = oc.extract_file(p, folder)
            extracts.append({"name": os.path.basename(f), "path": p, "url": oc.extract_url(p), "file": f,
                             "present": os.path.exists(f),
                             "bytes": os.path.getsize(f) if os.path.exists(f) else None})
    counts = {c: len(oc.country_tiles(disc, c, analysis.table)) for c in every}
    tiles = sum(counts[c] for c in codes)
    minutes = max(MINUTES_MIN, tiles * MINUTES_PER_TILE) if codes else 0
    image = os.path.getsize(disc.path) if getattr(disc, "path", None) and os.path.exists(disc.path) else 4.7e9
    guess = estimate(tiles, sum(e["bytes"] or 0 for e in extracts) / 1e6, image / 1e6) if codes else {
        "seconds": 0, "measured": False}
    # the extracts still to download count at a guess of 500 MB each
    size = sum(e["bytes"] or 500e6 for e in extracts)
    work = WORK_PER_EXTRACT_BYTE * size
    cache_root = os.path.dirname(folder)
    probe = cache_root
    while probe and not os.path.isdir(probe) and os.path.dirname(probe) != probe:
        probe = os.path.dirname(probe)
    return {"available": AVAILABLE, "regions": regions, "countries": codes,
            "region_countries": [{"code": c, "tiles": counts[c], "osm": c in set(codes),
                                  "tried": c in TRIED_COUNTRIES} for c in every],
            "keep_original": [c for c in every if c not in set(codes)], "tiles": tiles,
            "extracts": extracts, "missing": sum(1 for e in extracts if not e["present"]),
            "folder": folder, "tested": bool(codes) and set(codes) <= TRIED_COUNTRIES,
            "untried": [c for c in codes if c not in TRIED_COUNTRIES],
            "work_bytes": int(work), "work_free_bytes": fsbrowse.free_bytes(probe) if probe else None,
            "minutes_rough": int(round(minutes)), "memory_wanted_bytes": memory_wanted(size),
            "seconds_estimate": int(round(max(MINUTES_MIN * 60, guess["seconds"]))) if codes else 0,
            "estimate_measured": guess["measured"]}


# -- this computer's build speed (ntg1/progress.py) ----------------------------------------------

def timings(path: Optional[str] = None) -> list:
    """The build speed this computer measured, stage by stage, in build order: the rates
    ``ntg1.progress.Tracker`` keeps in ``~/.cache/ntg1/timings.json`` and uses for its
    estimates. [{key, label, unit, rate (seconds per unit), seconds, scale, when}]."""
    import json
    from ntg1.progress import OSM_STAGES, TIMINGS_FILE
    try:
        with open(path or TIMINGS_FILE) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return []
    out = []
    for key, label, unit, _ in OSM_STAGES:
        v = data.get(key) if isinstance(data, dict) else None
        try:
            rate = float(v["rate"])
        except (TypeError, KeyError, ValueError):
            continue
        out.append({"key": key, "label": label, "unit": v.get("unit") or unit, "rate": rate,
                    "seconds": v.get("seconds"), "scale": v.get("scale"), "when": v.get("when")})
    return out


def estimate(tiles: int, extract_mb: float, image_mb: float, path: Optional[str] = None,
             workers: Optional[int] = None) -> dict:
    """The time of an OSM build of whole regions from nothing as the progress tracker plans
    it at the start (``ntg1.osm_country.plan``): each stage's scale times its rate, this
    computer's own rate where it has one in the stage's unit. The tiles' parts of the
    extracts are not cut yet, so each tile counts as an even share of the extracts.
    {"seconds", "measured": True when most of the time comes from measured rates}."""
    from ntg1 import osm_country as oc
    from ntg1.progress import TIMINGS_FILE, Tracker
    t = Tracker(sink=lambda line: None, every=0, status_file=None, timings_file=path or TIMINGS_FILE)
    try:
        part = oc.PART_PER_EXTRACT * extract_mb / tiles if tiles else 0.0
        oc._plan_routing(t, {i: part for i in range(tiles)}, workers=workers or oc.WORKERS)
        for key, scale in (("renumber", 1), ("cut", extract_mb), ("index", 1), ("entry", extract_mb),
                           ("map", extract_mb), ("assemble", image_mb), ("write", image_mb), ("verify", image_mb)):
            t.plan(key, scale)
        own = {r["key"] for r in timings(path) if r["unit"] == t.stages[r["key"]].unit}
        total = sum(s.estimate for s in t.stages.values())
        measured = sum(s.estimate for k, s in t.stages.items() if k in own)
    finally:
        t.close()
    return {"seconds": total, "measured": bool(total) and measured >= total / 2}


class Progress:
    """The backend's progress lines (``osm_country``, ``osm_xac.build_group``,
    ``gdb_country``, ``lit_update``) as phases and counts. The road phase counts each
    tile three times (its roads read, its input, its layout) and the two group levels;
    a restart with a tile split adds the new tiles and starts the count again."""

    def __init__(self, tiles: int, countries: int):
        self.tiles, self.countries = tiles, countries
        self.phase, self.done = "prepare", 0

    @property
    def total(self) -> int:
        if self.phase == "roads":
            return 3 * self.tiles + (2 if self.tiles > 1 else 0)
        if self.phase == "mapentry":
            return self.countries + 5
        return 0

    def feed(self, line: str) -> tuple:
        """(phase, done, total) after a progress line."""
        m = _AGAIN.search(line)
        if m:
            self.phase, self.done = "roads", 0
            self.tiles += len(m.group(1).split(","))
        elif _GRAPH.match(line) or _INPUT.match(line) or _LEVEL.match(line) or _LAYOUT.match(line):
            if self.phase == "prepare":
                self.phase, self.done = "roads", 0
            self.done += 1
        elif line.startswith("destination entry ") or line.startswith("map layer "):
            if self.phase != "mapentry":
                self.phase, self.done = "mapentry", 0
            self.done += 1
        total = self.total
        return self.phase, min(self.done, total), total


# -- the child process ----------------------------------------------------------------------

def _child(conn, source: str, regions: list, path: str, keep_trailing: bool, cache: str, extracts: str,
           verify: bool = True, countries: Optional[list] = None) -> None:
    """Runs in the child: build, write, report; never returns. The backend's own
    progress state (``ntg1.progress.Tracker``: percent, time left, memory, the stages)
    goes to the parent as "status" messages; reading the image back (``verify``) is the
    parent's, which carries the state on (``with_verify``)."""
    import threading
    code = 1
    lock = threading.Lock()

    def send(msg):                          # the tracker's heartbeat thread sends too
        with lock:
            conn.send(msg)
    try:
        if hasattr(os, "setpgrp"):
            os.setpgrp()                    # the worker processes it starts join this group
            signal.signal(signal.SIGTERM, signal.SIG_DFL)
        from ntg1 import osm_country as oc
        from ntg1.core import Disc
        from ntg1.progress import Tracker
        disc = Disc(source, require_full_integrity=False)
        disc.verify_full_integrity(use_cache=True)      # the backend needs a verified disc; cached
        report = {}

        class AppTracker(Tracker):
            def plan(self, key, scale, cached=None):    # no time left for a check the user turned off
                if key != "verify" or verify:
                    super().plan(key, scale, cached)
        sent = [0.0, None]

        def status(st):
            # at most every second, and at once when the stage changes
            now = time.time()
            if now - sent[0] >= 1.0 or st.get("stage") != sent[1]:
                sent[0], sent[1] = now, st.get("stage")
                send(("status", _safe(st)))
        tracker = AppTracker(sink=lambda s: send(("line", str(s))), decorate=False,
                             status_file=os.path.join(cache, "progress.json"), on_status=status)
        if countries is None:
            builder = oc.build_regions(disc, set(regions), report, progress=tracker, cache=cache, extracts=extracts,
                                       remember=splits_dir())
        else:                               # some countries keep the disc's own data
            builder = oc.build(disc, list(countries), None if regions is None else set(regions), report,
                               progress=tracker, cache=cache, extracts=extracts, remember=splits_dir())
        tracker("splits %s, %s new border pairs, %d extra blocks" % (
            report.get("split_pairs"), report.get("new_border_pairs"),
            sum(len(v) for v in report.get("extra_blocks", {}).values())))
        send(("write", 0, 0))
        tracker.start("write", None)
        last, sized = [0.0], []

        def written(done, total, detail=""):
            if not sized and total:         # the image's own size, not the source's
                sized.append(total)
                tracker.plan("write", total / 1e6)
                tracker.plan("verify", total / 1e6)
            tracker.update("write", done, total)
            now = time.time()
            if now - last[0] > 0.25 or done == total:
                last[0] = now
                send(("write", done, total))
        sha = builder.write(path, keep_trailing=keep_trailing, progress=written)
        tracker.finish("write")
        # the unit tells discs apart by this stamp and the archive IDs (ntg1.build.DiscBuilder)
        tracker("database stamp %s" % (builder.database_stamp or "of the source disc (map unchanged)"))
        tracker.close()
        send(("status", _safe(tracker.state())))      # the last state, past the once-a-second limit
        summary = {k: report.get(k) for k in ("split_pairs", "new_border_pairs", "entry", "left_out_members_touched",
                                              "subset", "border_agreement")}
        summary["extra_blocks"] = sum(len(v) for v in report.get("extra_blocks", {}).values())
        tiles = report.get("country_tiles") or {}
        send(("done", {"sha256": sha, "report": _safe(summary),
                       "country_tiles": {c: len(v) for c, v in tiles.items()}}))
        code = 0
    except BaseException as e:              # noqa: B902 - the child ends here in every case
        try:
            send(("error", type(e).__name__, str(e), traceback.format_exc()))
        except Exception:
            pass
    finally:
        try:
            conn.close()
        finally:
            os._exit(code)


def _answer(conn) -> None:
    conn.send("ok")
    conn.close()


def check_children() -> list:
    """Start a child process the way the build does (``ntg1.memory.process_context``) and a
    fresh one (spawn, as the index scan's pool on macOS), and get an answer from each: a
    packaged app must start its own processes (``multiprocessing.freeze_support``).
    [(start method, ok)]."""
    import multiprocessing
    from ntg1.memory import process_context
    out = []
    for ctx in (process_context(), multiprocessing.get_context("spawn")):
        r, w = ctx.Pipe(duplex=False)
        p = ctx.Process(target=_answer, args=(w,))
        p.start()
        w.close()
        try:
            ok = r.poll(120) and r.recv() == "ok"
        except EOFError:
            ok = False
        p.join(10)
        if p.exitcode is None:
            p.kill()
        out.append((ctx.get_start_method(), bool(ok)))
    return out


def with_verify(st: Optional[dict], done: float, total: float, seconds: float, now: Optional[float] = None) -> Optional[dict]:
    """The child's last progress state with the parent's reading back of the image as its
    "verify" stage: the stage's count, the whole percentage and the time left."""
    if not st or not st.get("stages"):
        return st
    now = time.time() if now is None else now
    st = dict(st)
    stages = [dict(s) for s in st["stages"]]
    st["stages"] = stages
    v = next((s for s in stages if s["key"] == "verify"), None)
    if v is None:
        return st
    f = min(1.0, done / total) if total else 0.0
    v.update(planned=True, done=done, total=total, fraction=round(f, 4), seconds=int(seconds), finished=f >= 1.0)
    whole = sum(s["estimate_s"] for s in stages if s["planned"])
    if whole:
        part = sum(s["estimate_s"] * s["fraction"] for s in stages if s["planned"])
        st["percent"] = round(max(st.get("percent") or 0.0, min(100.0, 100.0 * part / whole)), 1)
    left = seconds / f * (1 - f) if seconds >= 5 and f > 0.01 else v["estimate_s"] * (1 - f)
    st["elapsed_s"] = int((st.get("elapsed_s") or 0) + max(0.0, now - (st.get("updated") or now)))
    st.update(updated=now, eta_s=int(left), stage=v["label"], stage_done=done, stage_total=total,
              memory={"own": None, "workers": None, "worker_count": 0, "free": None})
    return st


def stage_seconds(st: Optional[dict]) -> list:
    """[{key, label, seconds, reused}] of the stages that ran (reused: from the build cache)."""
    out = []
    for s in (st or {}).get("stages") or []:
        if s.get("planned") and s.get("finished"):
            out.append({"key": s["key"], "label": s["label"], "seconds": s.get("seconds") or 0,
                        "reused": (s.get("seconds") or 0) < 1})
    return out


_RUNNING = {}                               # child pid -> (process, output path)


def stop_all() -> None:
    """Stop every build child (the app quits): no build may outlive the app."""
    for pid, (proc, path) in list(_RUNNING.items()):
        _stop(proc)
        _RUNNING.pop(pid, None)
        try:
            os.remove(path + ".partial")
        except OSError:
            pass


atexit.register(stop_all)


def _safe(x):
    import json
    return json.loads(json.dumps(x, default=str))


def _stop(proc) -> None:
    """End the child and every worker it started."""
    if WINDOWS:
        # the whole tree; no window flashes up from a windowed app
        try:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=30, creationflags=0x08000000)
        except (OSError, subprocess.SubprocessError):
            pass
        proc.join(5.0)
        if proc.exitcode is None:
            proc.kill()
            proc.join(5.0)
        return
    for sig, wait in ((signal.SIGTERM, 5.0), (signal.SIGKILL, 5.0)):
        for kill in (os.killpg, os.kill):   # the group, and the child in case it has none yet
            try:
                kill(proc.pid, sig)
            except (ProcessLookupError, PermissionError):
                pass
        proc.join(wait)
        if proc.exitcode is not None:
            return


def run(job, source: str, regions: list, path: str, keep_trailing: bool, tiles: int, countries: int,
        cache: str, extracts: str, poll: float = 0.5, verify: bool = False, codes: Optional[list] = None) -> dict:
    """Build in a child process; ``job`` gets the phases and lines. Returns the child's
    result dict. ``regions`` None: the whole disc is kept. ``codes``: the countries
    rebuilt when not every country of the regions is (None: all of them). A cancel stops the child and its workers and removes the
    partial file."""
    import warnings
    from ntg1.memory import process_context
    if not AVAILABLE:
        raise ApiError("osm_unavailable")
    ctx = process_context()
    parent, child = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_child, args=(child, source, regions, path, keep_trailing, cache, extracts),
                       kwargs={"verify": verify, "countries": codes})
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)     # fork from a threaded process
        proc.start()
    child.close()
    _RUNNING[proc.pid] = (proc, path)
    running = True
    progress = Progress(tiles, countries)
    job.set_phase("prepare")
    result = None
    try:
        while True:
            if job.cancel_requested:
                raise JobCancelled()
            if not parent.poll(poll):
                continue
            try:
                msg = parent.recv()
            except EOFError:
                proc.join()
                running = False
                status = proc.exitcode
                if not WINDOWS and status == -signal.SIGKILL:
                    raise ApiError("osm_memory", detail="the build process was killed (out of memory?)")
                raise ApiError("osm_failed", detail="the build process ended without a result (status %s)" % status,
                               vars={"what": "status %s" % status})
            kind = msg[0]
            if kind == "line":
                job.log_line(msg[1])
                phase, done, total = progress.feed(msg[1])
                if phase != job.phase:
                    job.set_phase(phase)
                job.progress(done, total, msg[1])
            elif kind == "status":
                job.backend = msg[1]
            elif kind == "write":
                if job.phase != "write":
                    job.set_phase("write")
                job.progress(msg[1], msg[2])
            elif kind == "done":
                result = msg[1]
                break
            elif kind == "error":
                _, name, text, tb = msg
                job.log_line("%s: %s" % (name, text))
                if name == "TileTooLarge" or "too large" in text:
                    raise ApiError("osm_tile_too_large", detail=tb, vars={"what": text})
                if name == "NoBlockNumbers":
                    raise ApiError("osm_no_block_numbers", detail=tb, vars={"what": text})
                if "extracts not found" in text:
                    raise ApiError("osm_extracts_missing", detail=tb)
                if name == "MemoryError":
                    raise ApiError("osm_memory", detail=tb)
                raise ApiError("osm_failed", detail=tb, vars={"what": "%s: %s" % (name, text)})
    except BaseException:
        if running:
            _stop(proc)
            running = False
        for p in (path + ".partial",):
            try:
                os.remove(p)
            except OSError:
                pass
        raise
    finally:
        _RUNNING.pop(proc.pid, None)
        parent.close()
        if running:
            proc.join()
    return result


def build(job, session, regions: list, path: str, opts: dict, keep_original=()) -> dict:
    """The build job for ``source: osm`` (pipeline.build for the original data).
    ``keep_original``: countries of the regions that keep the disc's own data."""
    from ntg1.core import Disc, InvalidError
    from . import paths
    from .pipeline import _rename_failed
    disc, analysis = session.disc, session.analysis
    info = plan(disc, analysis, regions, keep_original)
    if not info["countries"]:
        raise ApiError("osm_no_countries")
    # every region kept: the whole disc, nothing cut or renumbered (``osm-countries``
    # without --regions)
    whole = set(regions) == set(getattr(analysis, "all_regions", ()) or ())
    keep = None if whole else regions
    codes = info["countries"] if info["keep_original"] or whole else None
    if info["missing"]:
        raise ApiError("osm_extracts_missing", vars={"n": info["missing"]})
    stamp = time.strftime("%Y%m%d-%H%M%S")
    log_path = os.path.join(paths.logs_dir(), "build-%s.log" % stamp)
    try:
        job.log_file = open(log_path, "w", encoding="utf-8")
    except OSError:
        log_path = None
    job.log_line("source %s" % disc.path)
    job.log_line("output %s" % path)
    job.log_line("regions %s from OpenStreetMap: countries %s, %d tiles" % (
        ",".join(map(str, regions)), " ".join(info["countries"]), info["tiles"]))
    if info["keep_original"]:
        job.log_line("original map data kept for %s" % " ".join(info["keep_original"]))
    t0 = time.time()
    out = run(job, disc.path, keep, path, opts["keep_trailing"], info["tiles"], len(info["countries"]),
              build_cache(info["countries"]), info["folder"], verify=opts["verify"], codes=codes)
    size = os.path.getsize(path)
    job.log_line("wrote %s (%d bytes), sha256 %s" % (path, size, out["sha256"]))
    new_tiles = len((out["report"] or {}).get("split_pairs") or [])
    kept = sum(r["tiles"] for r in analysis.regions if r["id"] in set(regions))
    result = {"path": path, "bytes": size, "sha256": out["sha256"], "verified_files": None, "checked": False,
              "deep": None, "regions": regions, "options": opts, "tiles": kept + new_tiles,
              "countries": info["countries"], "keep_original": info["keep_original"], "report": out["report"],
              "seconds": {}, "log_path": log_path,
              "source": "osm", "command": command(disc.path, path, keep, opts, codes)}
    try:
        if opts["verify"]:
            job.set_phase("verify")
            check = Disc(path, require_full_integrity=False)
            base, since = job.backend, time.time()

            def checked(done, total, detail=""):
                job.backend = with_verify(base, done, total, time.time() - since)
                job.progress(done, total, detail)
            try:
                check.verify_full_integrity(use_cache=False, progress=checked)
                result["verified_files"] = check.verifiedMD5Count
                result["checked"] = True
                job.log_line("%d manifest checksums match" % check.verifiedMD5Count)
            finally:
                check.close()
    except JobCancelled:
        job.error = {"code": "cancelled_unchecked", "message": "", "detail": "", "vars": {"path": path}}
        raise
    except (InvalidError, ValueError, KeyError) as e:
        failed = _rename_failed(path)
        raise ApiError("check_failed", detail="%s: %s" % (type(e).__name__, e), vars={"path": failed})
    now = time.time()
    result["stages"] = stage_seconds(job.backend)
    result["peak_memory"] = (job.backend or {}).get("peak_memory")
    result["seconds"] = phase_seconds(job.phase_started, now)
    result["seconds"]["total"] = round(now - t0, 1)
    job.log_line("finished in %.0f s" % (now - t0))
    return result


def phase_seconds(started: dict, now: float) -> dict:
    """{phase: seconds} from the times the phases started."""
    order = sorted(started.items(), key=lambda kv: kv[1])
    ends = [t for _, t in order[1:]] + [now]
    return {k: round(end - t, 1) for (k, t), end in zip(order, ends)}
