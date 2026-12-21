"""The app's state and actions, without HTTP: the server maps requests onto a Session.

One disc is open at a time; one job (open or build) runs at a time. Estimates run in the
request thread and are refused while a job runs, because the analysis' GDB reader keeps a
cache that is not thread-safe."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import sys
import threading
from typing import Optional

from . import __version__, analysis as an, fsbrowse, osm, paths, pngio
from .errors import ApiError
from .jobs import JobRunner

ESTIMATE_KEYS = {"regions", "gdb", "lit", "keep_trailing", "coverage"}
BUILD_KEYS = {"regions", "output_dir", "output_name", "options", "source", "keep_original"}
SOURCES = ("original", "osm")
OPTION_DEFAULTS = {"gdb": True, "lit": True, "keep_trailing": True, "verify": True, "deep_check": False}
SPACE_MARGIN = 1.05
MEMORY_WANTED = 8 * 1024 ** 3


def physical_memory() -> Optional[int]:
    try:
        return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    except (AttributeError, ValueError, OSError):
        pass
    if os.name == "nt":
        try:
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(st)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return int(st.ullTotalPhys)
        except Exception:
            pass
    return None


def json_safe(x):
    return json.loads(json.dumps(x, default=str))


def _bool(body: dict, key: str, default: bool) -> bool:
    v = body.get(key, default)
    if not isinstance(v, bool):
        raise ApiError("bad_request", detail="%s must be true or false" % key)
    return v


def _codes(body: dict, key: str = "keep_original") -> list:
    """A list of country codes in the request (empty when not given)."""
    codes = body.get(key, [])
    if not isinstance(codes, list) or not all(isinstance(c, str) and 1 <= len(c) <= 3 for c in codes):
        raise ApiError("bad_request", detail="%s must be a list of country codes" % key)
    return codes


def _unknown(body: dict, allowed: set, what: str) -> None:
    extra = sorted(set(body) - allowed)
    if extra:
        raise ApiError("bad_request", detail="unknown %s keys: %s" % (what, ", ".join(extra)))


class Session:
    def __init__(self):
        self.lock = threading.RLock()
        self.settings = paths.load_settings()
        self.runner = JobRunner()
        self.disc = None
        self.profile: Optional[dict] = None
        self.verified = False
        self.analysis: Optional[an.Analysis] = None
        self.last_result: Optional[dict] = None
        self._estimates = {}
        self._coverage = {}

    # -- state ---------------------------------------------------------------------------
    def app_info(self) -> dict:
        return {"version": __version__, "platform": sys.platform, "machine": platform.machine(),
                "python": platform.python_version(), "capacity_bytes": an.CAPACITY,
                "memory_bytes": physical_memory(), "memory_wanted_bytes": MEMORY_WANTED,
                "cache_dir": paths.cache_dir(), "home": fsbrowse.home(), "sep": os.sep,
                "osm_available": osm.AVAILABLE, "osm_memory_wanted_bytes": osm.MEMORY_WANTED,
                "timings": osm.timings()}

    def disc_json(self) -> Optional[dict]:
        if self.profile is None:
            return None
        d = dict(self.profile)
        d["verified"] = self.verified
        d["output_dir"] = self.default_output_dir()
        return d

    def state(self) -> dict:
        job = self.runner.current
        with self.lock:
            return {"app": self.app_info(), "settings": dict(self.settings),
                    "disc": self.disc_json(),
                    "analysis": self.analysis.to_json() if self.analysis else None,
                    "job": job.to_json() if job else None,
                    "last_result": self.last_result}

    def update_settings(self, body: dict) -> dict:
        _unknown(body, set(paths.DEFAULT_SETTINGS), "settings")
        with self.lock:
            for k, v in body.items():
                if not isinstance(v, type(paths.DEFAULT_SETTINGS[k])):
                    raise ApiError("bad_request", detail="bad value for %s" % k)
                self.settings[k] = v
            paths.save_settings(self.settings)
            return dict(self.settings)

    def _remember(self, key: str, folder: str) -> None:
        with self.lock:
            self.settings[key] = folder
            paths.save_settings(self.settings)

    # -- disc ----------------------------------------------------------------------------
    def _forget_disc(self) -> None:
        if self.disc is not None:
            try:
                self.disc.close()
            except Exception:
                pass
        self.disc, self.profile, self.verified, self.analysis = None, None, False, None
        self._estimates.clear()
        self._coverage.clear()

    def close_disc(self) -> None:
        if self.runner.running:
            raise ApiError("job_running", 409)
        with self.lock:
            self._forget_disc()

    def open_disc(self, path: str, use_cache: bool = True):
        if not isinstance(path, str) or not path:
            raise ApiError("bad_request", detail="path missing")
        path = os.path.abspath(os.path.expanduser(path))
        if not os.path.isfile(path):
            raise ApiError("fs_unreadable", detail="not a file: %s" % path, vars={"path": path})
        if self.runner.running:
            raise ApiError("job_running", 409)
        with self.lock:
            same = self.disc is not None and self.profile and self.profile["path"] == os.path.realpath(path)
            if not same:
                self._forget_disc()
        self._remember("last_source_dir", os.path.dirname(path))
        phases = [("parse", 1), ("verify", 60), ("analyse", 39)]
        return self.runner.start("open", phases, lambda job: self._open_job(job, path, use_cache))

    def _open_job(self, job, path: str, use_cache: bool) -> dict:
        from ntg1.core import Disc, InvalidError
        job.set_phase("parse")
        job.log_line("opening %s" % path)
        with self.lock:
            d = self.disc
        if d is None:
            try:
                d = Disc(path, require_full_integrity=False)
            except InvalidError as e:
                msg = str(e)
                code = "not_iso" if ("ISO" in msg and ("bounds" in msg or "volume descriptor" in msg)) else "not_ntg1"
                raise ApiError(code, detail=msg, vars={"path": path})
            except OSError as e:
                raise ApiError("fs_unreadable", detail=str(e), vars={"path": path})
            except (ValueError, KeyError, IndexError) as e:
                raise ApiError("not_iso", detail="%s: %s" % (type(e).__name__, e), vars={"path": path})
            if not d.members:
                d.close()
                raise ApiError("not_ntg1", detail="no FLDB archives", vars={"path": path})
            prof = an.profile(d)
            with self.lock:
                self.disc, self.profile, self.verified = d, prof, False
        prof = self.profile
        job.log_line("%s, software %s, %d members" % (prof["label"], prof["software"], prof["members"]))
        if not prof["supported"]:
            raise ApiError(prof["reason"] or "unsupported_disc", vars={"label": prof["label"]})
        job.set_phase("verify")
        try:
            d.verify_full_integrity(use_cache=use_cache, progress=job.progress)
        except InvalidError as e:
            msg = str(e)
            name = msg.split(":", 1)[1].strip() if "MD5 mismatch" in msg else ""
            raise ApiError("damaged_image", detail=msg, vars={"file": name})
        with self.lock:
            self.verified = True
        job.log_line("%d of %d files match their checksums" % (d.verifiedMD5Count, len(d.expectedMD5)))
        job.set_phase("analyse")
        if self.analysis is None:
            a = an.build_analysis(d, prof["fingerprint"], progress=job.progress)
            with self.lock:
                self.analysis = a
            job.log_line("analysis ready: %d regions, %d countries" % (len(a.regions), len(a.countries)))
        return {"disc": self.disc_json()}

    def require_analysis(self) -> an.Analysis:
        if self.analysis is None or self.disc is None:
            raise ApiError("no_disc", 409)
        return self.analysis

    def preview_png(self) -> bytes:
        return pngio.png_gray(self.require_analysis().preview)

    # -- estimate ------------------------------------------------------------------------
    def _regions(self, body: dict) -> list:
        regions = body.get("regions")
        if not isinstance(regions, list) or not all(isinstance(r, int) and not isinstance(r, bool) for r in regions):
            raise ApiError("bad_request", detail="regions must be a list of numbers")
        a = self.require_analysis()
        unknown = set(regions) - a.all_regions
        if unknown:
            raise ApiError("bad_request", detail="unknown regions %s" % sorted(unknown))
        if not regions:
            raise ApiError("no_regions")
        return sorted(set(regions))

    def estimate(self, body: dict) -> dict:
        _unknown(body, ESTIMATE_KEYS, "estimate")
        regions = self._regions(body)
        gdb = _bool(body, "gdb", True)
        _bool(body, "lit", True)                    # does not change the size
        keep_trailing = _bool(body, "keep_trailing", True)
        coverage = _bool(body, "coverage", False)
        if self.runner.running:
            raise ApiError("job_running", 409)
        with self.lock:
            a = self.require_analysis()
            key = (tuple(regions), gdb, keep_trailing)
            if key not in self._estimates:
                self._estimates[key] = a.estimate(self.disc, set(regions), gdb, keep_trailing)
            out, replace = self._estimates[key]
            out = dict(out)
            out["coverage_url"] = None
            if coverage:
                sel = hashlib.sha1(repr((tuple(regions), gdb)).encode()).hexdigest()[:16]
                if sel not in self._coverage:
                    self._coverage[sel] = pngio.png_gray(a.coverage(replace))
                out["coverage_url"] = "/api/preview/coverage.png?sel=" + sel
            return out

    def coverage_png(self, sel: str) -> bytes:
        with self.lock:
            if sel not in self._coverage:
                raise ApiError("not_found", 404)
            return self._coverage[sel]

    # -- output and build ----------------------------------------------------------------
    def default_output_dir(self) -> str:
        last = self.settings.get("last_output_dir") or ""
        if last and fsbrowse.is_writable(last):
            return last
        if self.profile:
            src = os.path.dirname(self.profile["path"])
            if fsbrowse.is_writable(src):
                return src
        docs = os.path.join(fsbrowse.home(), "Documents")
        return docs if os.path.isdir(docs) else fsbrowse.home()

    def output_path(self, folder, name) -> str:
        if not isinstance(folder, str) or not folder or not isinstance(name, str):
            raise ApiError("bad_request", detail="output folder and name are needed")
        name = name.strip()
        if (not name or name in (".", "..") or "/" in name or "\\" in name or os.sep in name
                or (os.altsep and os.altsep in name) or "\0" in name):
            raise ApiError("bad_name", vars={"name": name})
        if not name.lower().endswith(".iso"):
            name += ".iso"
        return os.path.join(os.path.abspath(os.path.expanduser(folder)), name)

    def check_output(self, body: dict) -> dict:
        """Problems with an output choice, without starting anything: {path, problems,
        free_bytes, need_bytes, memory_bytes}. ``problems``: [{code, vars}]."""
        _unknown(body, {"output_dir", "output_name", "regions", "gdb", "keep_trailing", "source", "keep_original"},
                 "output")
        path = self.output_path(body.get("output_dir"), body.get("output_name"))
        folder = os.path.dirname(path)
        problems = []
        if not fsbrowse.is_writable(folder):
            problems.append({"code": "output_not_writable", "vars": {"path": folder}})
        if os.path.exists(path) or os.path.exists(path + ".partial"):
            problems.append({"code": "output_exists", "vars": {"path": path}})
        if self.profile and os.path.realpath(path) == os.path.realpath(self.profile["path"]):
            problems = [p for p in problems if p["code"] != "output_exists"]
            problems.append({"code": "output_is_source", "vars": {"path": path}})
        need = None
        if "regions" in body and body.get("source") == "osm":
            size = self.osm_plan({"regions": body["regions"], "keep_original": body.get("keep_original", [])})["size"]
            need = int(size["iso_bytes"] * SPACE_MARGIN)
        elif "regions" in body:
            est = self.estimate({"regions": body["regions"], "gdb": body.get("gdb", True),
                                 "keep_trailing": body.get("keep_trailing", True)})
            need = int(est["iso_bytes"] * SPACE_MARGIN)
        free = fsbrowse.free_bytes(folder) if os.path.isdir(folder) else None
        if need is not None and free is not None and free < need:
            problems.append({"code": "not_enough_space", "vars": {"need": need, "free": free}})
        return {"path": path, "problems": problems, "free_bytes": free, "need_bytes": need,
                "memory_bytes": physical_memory()}

    def build(self, body: dict):
        from . import pipeline
        _unknown(body, BUILD_KEYS, "build")
        options = body.get("options", {})
        if not isinstance(options, dict):
            raise ApiError("bad_request", detail="options must be an object")
        _unknown(options, set(OPTION_DEFAULTS), "option")
        opts = {k: _bool(options, k, v) for k, v in OPTION_DEFAULTS.items()}
        source = body.get("source", "original")
        if source not in SOURCES:
            raise ApiError("bad_request", detail="source must be one of %s" % ", ".join(SOURCES))
        keep_original = _codes(body)
        if keep_original and source != "osm":
            raise ApiError("bad_request", detail="keep_original is for source osm")
        regions = self._regions(body)
        if self.runner.running:
            raise ApiError("job_running", 409)
        if not self.verified:
            raise ApiError("no_disc", 409, detail="the disc is not verified")
        if source == "osm":
            from . import osm
            if not osm.AVAILABLE:
                raise ApiError("osm_unavailable")
            # the region subset's switches and checks do not apply: the OSM step always
            # cuts the map and destination entry to the regions
            opts.update(gdb=True, lit=True, deep_check=False)
            info = osm.plan(self.disc, self.analysis, regions, keep_original)
            if not info["countries"]:
                raise ApiError("osm_no_countries")
            if info["missing"]:
                raise ApiError("osm_extracts_missing", vars={"n": info["missing"]})
        check = self.check_output({"output_dir": body.get("output_dir"), "output_name": body.get("output_name"),
                                   "regions": regions, "gdb": opts["gdb"], "keep_trailing": opts["keep_trailing"],
                                   "source": source, "keep_original": keep_original})
        if check["problems"]:
            p = check["problems"][0]
            raise ApiError(p["code"], vars=p["vars"])
        path = check["path"]
        self._remember("last_output_dir", os.path.dirname(path))
        with self.lock:
            self.last_result = None

        def finish(job):
            if job.state == "done":
                with self.lock:
                    self.last_result = job.result
        if source == "osm":
            from . import osm
            return self.runner.start("build", osm.phases(opts),
                                     lambda job: osm.build(job, self, regions, path, opts, keep_original),
                                     on_finish=finish)
        return self.runner.start("build", pipeline.phases(opts),
                                 lambda job: pipeline.build(job, self, regions, path, opts), on_finish=finish)

    # -- OpenStreetMap -------------------------------------------------------------------
    def osm_plan(self, body: dict) -> dict:
        """What an OSM build of the regions needs (``osm.plan``); ``keep_original``: the
        countries of the regions that keep the disc's own data."""
        from . import osm
        _unknown(body, {"regions", "keep_original"}, "osm")
        keep_original = _codes(body)
        regions = self._regions(body)
        with self.lock:
            a = self.require_analysis()
            out = osm.plan(self.disc, a, regions, keep_original)
            out["size"] = osm.size(a, out, self._base_estimate(regions)["iso_bytes"])
            return out

    def _base_estimate(self, regions: list, keep_trailing: bool = True) -> dict:
        """The estimate of a disc of these regions with the original data (cached)."""
        key = (tuple(sorted(regions)), True, keep_trailing)
        if key not in self._estimates:
            self._estimates[key] = self.require_analysis().estimate(self.disc, set(regions), True, keep_trailing)
        return self._estimates[key][0]

    def osm_download(self, body: dict):
        """Start downloading the extracts the regions need that are not there yet."""
        from . import downloads, osm
        plan = self.osm_plan(body)
        items = [e for e in plan["extracts"] if not e["present"]]
        if not items:
            raise ApiError("bad_request", detail="nothing to download")
        if self.runner.running:
            raise ApiError("job_running", 409)
        return self.runner.start("download", [("download", 1)], lambda job: downloads.fetch(job, items))

    def clear_cache(self) -> dict:
        """Delete the analysis files of the cache folder (not the open disc's analysis in
        memory)."""
        if self.runner.running:
            raise ApiError("job_running", 409)
        removed = 0
        folder = paths.cache_dir()
        for name in os.listdir(folder):
            if name.startswith("analysis-") and name.endswith(".npz"):
                try:
                    os.remove(os.path.join(folder, name))
                    removed += 1
                except OSError:
                    pass
        return {"removed": removed}
