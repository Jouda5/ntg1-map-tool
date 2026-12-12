"""Where the memory of the map stage goes (docs/PERFORMANCE.md, "Memory of the map").

Runs ``osm_country.build`` as ``osm-countries`` / ``osm-regions`` does, with the map
always computed (never from the build cache, never written to it), measures what the
main process holds when the map starts, samples its footprint while the map runs and,
after each map layer, the size of the area test's caches. Stops after the map unless
``--full``.

    python3 tools/map_memory.py ISO LU --splits LU00:ZZ00,LU02:ZZ01 --cache DIR [--tracemalloc]
    python3 tools/map_memory.py ISO --regions 1,2,3 --cache DIR

Lines go to stdout, flushed.
"""
from __future__ import annotations

import gc
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from ntg1 import gdb_country, osm_country, memory as M      # noqa: E402

GB = 1 << 30
T0 = time.time()


def say(*a):
    print("[%7.1fs] " % (time.time() - T0) + " ".join(str(x) for x in a), flush=True)


def fp() -> str:
    return "%.2f GB" % ((M.footprint() or 0) / GB)


def deep(obj, limit: int = 200_000_000) -> int:
    """Bytes of an object graph (containers, instances' __dict__ and __slots__), each
    object once."""
    seen, stack, total = set(), [obj], 0
    while stack and len(seen) < limit:
        o = stack.pop()
        i = id(o)
        if i in seen:
            continue
        seen.add(i)
        total += sys.getsizeof(o)
        if isinstance(o, dict):
            stack.extend(o.keys())
            stack.extend(o.values())
        elif isinstance(o, (list, tuple, set, frozenset)):
            stack.extend(o)
        elif isinstance(o, (str, bytes, bytearray, int, float, bool, type(None))):
            pass
        else:
            d = getattr(o, "__dict__", None)
            if d is not None:
                stack.append(d)
            for s in getattr(type(o), "__slots__", ()) or ():
                if hasattr(o, s):
                    stack.append(getattr(o, s))
    return total


class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.peak, self.running, self.trace = 0, True, []

    def run(self):
        last = 0
        while self.running:
            f = M.footprint() or 0
            self.peak = max(self.peak, f)
            if time.time() - last > 60:
                self.trace.append((round(time.time() - T0), round(f / GB, 2)))
                last = time.time()
            time.sleep(1)


captured = {}


def main(argv):
    from ntg1.__main__ import _open
    iso = argv[0]
    rest = argv[1:]
    full = "--full" in rest
    tm = "--tracemalloc" in rest
    rest = [x for x in rest if x not in ("--full", "--tracemalloc")]
    codes, opts = [], {}
    if rest and not rest[0].startswith("--"):
        codes = rest.pop(0).split(",")
    opts = dict(zip(rest[::2], rest[1::2]))
    disc = _open(iso)
    regions = {int(x) for x in opts["--regions"].split(",")} if "--regions" in opts else None
    if not codes:
        codes = osm_country.region_codes(disc, regions)
    splits = [tuple(x.split(":")) for x in opts["--splits"].split(",")] if "--splits" in opts else ()
    cache = os.path.expanduser(opts["--cache"])
    say("codes", codes, "regions", regions, "cache", cache, "start", fp())

    real_stage = osm_country._stage_cached

    def stage_cached(c, name, make):
        if name.startswith("map-"):
            return make(), False
        return real_stage(c, name, make)
    osm_country._stage_cached = stage_cached

    real_key = osm_country.stage_key

    def stage_key(replaced, added, report, *a):
        captured.update(replaced=replaced, added=added)
        return real_key(replaced, added, report, *a)
    osm_country.stage_key = stage_key

    real_area = gdb_country.report_area

    def report_area(report):
        a = real_area(report)
        captured.setdefault("areas", []).append(a)
        return a
    gdb_country.report_area = report_area

    real_gdb = gdb_country.gdb_for_tiles
    sampler = Sampler()

    def gdb_for_tiles(gdb, report, osm=None, progress=None, include=None, left_out=None, land_use=None):
        gc.collect()
        say("map starts:", fp())
        roads = [v["roads"] for v in report.values() if isinstance(v, dict) and "roads" in v]
        say("  report roads: %d tiles, %d roads, %.2f GB" % (len(roads), sum(map(len, roads)), deep(roads) / GB))
        say("  report sides: %d, %.2f GB" % (len(report["sides"]), deep(report["sides"]) / GB))
        say("  report whole: %.2f GB" % (deep(report) / GB))
        say("  left-out segments: %d, %.2f GB" % (len(left_out or ()), deep(left_out or []) / GB))
        say("  land use: %d items, %.2f GB" % (len(land_use or ()), deep(land_use or []) / GB))
        rep, add = captured.get("replaced") or {}, captured.get("added") or {}
        say("  routing members: %d replaced %.2f GB, %d added %.2f GB" % (
            len(rep), sum(map(len, rep.values())) / GB, len(add), sum(len(v[0]) for v in add.values()) / GB))
        sampler.start()
        if tm:
            import tracemalloc
            tracemalloc.start(1)
        t = time.time()

        def step(line):
            a = (captured.get("areas") or [None])[-1]
            extra = ""
            if a is not None:
                cells = getattr(a, "around", None) or list(getattr(a, "answers", {}).values())
                extra = " | area cache %d points, %d cell answers (%d sides)" % (
                    len(a.cache), sum(len(d) for d in cells), len(a.sides))
            say("  %s | %s, peak %.2f GB%s" % (line[:60], fp(), sampler.peak / GB, extra))
            if tm:
                import tracemalloc
                snap = tracemalloc.take_snapshot()
                for s in snap.statistics("lineno")[:12]:
                    say("     %8.1f MB %7d  %s" % (s.size / 1e6, s.count, s.traceback))
            if progress:
                progress(line)
        out = real_gdb(gdb, report, osm, step, include, left_out, land_use)
        a = (captured.get("areas") or [None])[-1]
        say("map done in %.0f s: %d tiles %.2f GB; now %s, peak %.2f GB" % (
            time.time() - t, len(out), sum(map(len, out.values())) / GB, fp(), sampler.peak / GB))
        if a is not None:
            say("  area: cache %.2f GB, cell answers %.2f GB, cells %.2f GB" % (
                deep(a.cache) / GB, deep(getattr(a, "around", None) or getattr(a, "answers", None)) / GB,
                deep(getattr(a, "cells", None) or getattr(a, "owners", None)) / GB))
        say("  footprint trace (s, GB):", sampler.trace)
        if not full:
            sampler.running = False
            raise SystemExit(0)
        return out
    gdb_country.gdb_for_tiles = gdb_for_tiles

    from ntg1.progress import Tracker
    report = {}
    tracker = Tracker(status_file=os.path.join(cache, "progress.json"), every=60)
    try:
        osm_country.build(disc, codes, regions, report, progress=tracker, cache=cache, splits=splits,
                          workers=int(opts.get("--workers", osm_country.WORKERS)))
    finally:
        tracker.close("map_memory done")
    say("built, peak during map %.2f GB" % (sampler.peak / GB))


if __name__ == "__main__":
    main(sys.argv[1:])
