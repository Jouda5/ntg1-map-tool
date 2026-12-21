"""The build job: a region subset of the open disc written to a new image
(docs/APP.md section 5.4). The selection and options give the same bytes as
``python3 -m ntg1 subset``."""
from __future__ import annotations

import os
import time

from .errors import ApiError
from .jobs import JobCancelled

# measured Dec 6 on a network share (regions 0,1,2,3,5,14): road data 134 s, map display 23 s,
# destination entry 10 s, writing 142 s, checking 4-60 s (fast while the file is cached)
WEIGHTS = {"xac": 40, "gdb": 7, "lit": 3, "write": 42, "verify": 8, "deep": 300}


def phases(opts: dict) -> list:
    keys = ["xac"]
    if opts["gdb"]:
        keys.append("gdb")
    if opts["lit"]:
        keys.append("lit")
    keys.append("write")
    if opts["verify"]:
        keys.append("verify")
    if opts["deep_check"]:
        keys.append("deep")
    return [(k, WEIGHTS[k]) for k in keys]


def command(source: str, out: str, regions: list, opts: dict) -> str:
    """The equivalent command line."""
    parts = ["python3", "-m", "ntg1", "subset", source, out, ",".join(str(r) for r in regions)]
    if not opts["gdb"]:
        parts.append("--keep-gdb")
    if not opts["lit"]:
        parts.append("--keep-lit")
    if not opts["keep_trailing"]:
        parts.append("--no-trailing")
    return " ".join('"%s"' % p if " " in p else p for p in parts)


def _rename_failed(path: str) -> str:
    base = path[:-4] if path.lower().endswith(".iso") else path
    target, n = base + ".failed.iso", 2
    while os.path.exists(target):
        target, n = "%s.failed-%d.iso" % (base, n), n + 1
    os.rename(path, target)
    return target


def build(job, session, regions: list, path: str, opts: dict) -> dict:
    from ntg1 import subset as ss
    from ntg1.core import Disc, InvalidError
    from . import paths
    from .service import json_safe
    disc, analysis = session.disc, session.analysis
    stamp = time.strftime("%Y%m%d-%H%M%S")
    log_path = os.path.join(paths.logs_dir(), "build-%s.log" % stamp)
    try:
        job.log_file = open(log_path, "w", encoding="utf-8")
    except OSError:
        log_path = None
    job.log_line("source %s" % disc.path)
    job.log_line("output %s" % path)
    job.log_line("regions %s, options %s" % (",".join(map(str, regions)),
                                             ", ".join("%s=%s" % kv for kv in sorted(opts.items()))))
    seconds, t0 = {}, time.time()
    current = {"phase": None, "since": t0}

    def enter(phase):
        now = time.time()
        if current["phase"]:
            seconds[current["phase"]] = round(now - current["since"], 1)
            job.log_line("%s done in %.0f s" % (current["phase"], now - current["since"]))
        current["phase"], current["since"] = phase, now
        job.set_phase(phase)

    def phase_progress(phase, done, total, detail=""):
        if phase != current["phase"]:
            enter(phase)
        job.progress(done, total, detail)

    enter("xac")
    b, s = ss.builder(disc, set(regions), progress=phase_progress, gdb=opts["gdb"], lit=opts["lit"],
                      cells=analysis.cells)
    for k, v in s.report.items():
        job.log_line("%s: %s" % (k, v))
    enter("write")
    try:
        sha = b.write(path, keep_trailing=opts["keep_trailing"], progress=job.progress)
    except FileExistsError:
        raise ApiError("output_exists", vars={"path": path})
    stamp = b.database_stamp
    del b
    size = os.path.getsize(path)
    job.log_line("wrote %s (%d bytes), sha256 %s" % (path, size, sha))
    job.log_line("database stamp %s" % (stamp or "of the source disc (map unchanged)"))
    result = {"path": path, "bytes": size, "sha256": sha, "verified_files": None, "checked": False,
              "deep": None, "regions": regions, "options": opts, "tiles": len(s.keep),
              "countries": sorted(s.country_codes()), "report": json_safe(s.report),
              "seconds": seconds, "log_path": log_path,
              "command": command(disc.path, path, regions, opts)}
    try:
        if opts["verify"]:
            enter("verify")
            out = Disc(path, require_full_integrity=False)
            try:
                out.verify_full_integrity(use_cache=False, progress=job.progress)
                result["verified_files"] = out.verifiedMD5Count
                result["checked"] = True
                job.log_line("%d manifest checksums match" % out.verifiedMD5Count)
                if opts["deep_check"]:
                    enter("deep")
                    result["deep"] = deep_check(job, out, s, analysis, opts)
            finally:
                out.close()
    except JobCancelled:
        job.error = {"code": "cancelled_unchecked", "message": "", "detail": "", "vars": {"path": path}}
        raise
    except (InvalidError, ValueError, KeyError) as e:
        failed = _rename_failed(path)
        raise ApiError("check_failed", detail="%s: %s" % (type(e).__name__, e), vars={"path": failed})
    now = time.time()
    if current["phase"]:
        seconds[current["phase"]] = round(now - current["since"], 1)
    seconds["total"] = round(now - t0, 1)
    job.log_line("finished in %.0f s" % (now - t0))
    return result


def deep_check(job, out, s, analysis, opts) -> dict:
    """The thorough read-back checks of docs/SUBSETS.md: block numbers and border slots,
    map tiles, destination lists."""
    from ntg1 import subset as ss
    res = {}
    table = ss.tile_table(out, strict=False)
    counts = ss.check(out, sorted(s.keep), table, progress=lambda d, t, c: job.progress(d, t, "road data " + c))
    res["road"] = dict(counts)
    job.log_line("road data: %s" % res["road"])
    everything = s.keep_regions == set(analysis.table.region.values())
    if opts["gdb"] and not everything:
        from ntg1 import subset_gdb as sg
        from ntg1.gdb import GdbFile
        job.progress(0, 1, "map display")
        res["gdb"] = sg.check(GdbFile.from_disc(out), analysis.gdb)
        job.log_line("map display: %s" % res["gdb"])
    if opts["lit"] and not everything:
        from ntg1 import subset_lit as sl
        from ntg1.lit import LitFile
        job.progress(0, 1, "destination entry")
        lit = LitFile.from_disc(out)
        r = sl.check({0: lit.block(0), 1: lit.block(1)}, lit, s.country_codes())
        res["lit"] = r
        job.log_line("destination entry: %s" % r)
    job.progress(1, 1, "")
    return res
