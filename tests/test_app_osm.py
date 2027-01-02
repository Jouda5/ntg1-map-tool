"""ntg1app.osm and ntg1app.downloads: the OpenStreetMap build of whole regions in the app.

The build itself (hours for a large region, extracts needed) is checked by hand
(docs/APP-PLAN.md A9); here: the progress lines, the child process with its result and
its cancel, the downloads against a local server, the plan and the API checks."""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from ntg1app import osm
from ntg1app.errors import ApiError
from ntg1app.jobs import Job, JobCancelled


class ProgressTests(unittest.TestCase):
    def test_lines(self):
        p = osm.Progress(tiles=2, countries=1)
        self.assertEqual(p.feed("renumbering the kept regions"), ("prepare", 0, 0))
        self.assertEqual(p.feed("cutting luxembourg-latest.osm.pbf into 2 tiles' parts"), ("prepare", 0, 0))
        self.assertEqual(p.feed("ED722_LU00: 1200 nodes, 3400 links from OSM"), ("roads", 1, 8))
        p.feed("ED722_LU02: 1100 nodes, 3000 links from OSM")
        self.assertEqual(p.feed("ED722_LU00: 1200 nodes, 3401 links with the border nodes' roads agreed"),
                         ("roads", 2, 8))
        p.feed("ED722_LU00: input, 200 level-2 links")
        p.feed("ED722_LU02: input")
        p.feed("level 3 over the group: {'LU00': 10}")
        p.feed("level 4 over the group: {'LU00': 5}")
        p.feed("ED722_LU00: 30 blocks")
        self.assertEqual(p.feed("ED722_LU02: 20 blocks"), ("roads", 8, 8))
        self.assertEqual(p.feed("destination entry LU: {'streets': 3}"), ("mapentry", 1, 6))
        for layer in range(5):
            out = p.feed("map layer %d: {}" % layer)
        self.assertEqual(out, ("mapentry", 6, 6))

    def test_restart_with_a_split(self):
        p = osm.Progress(tiles=3, countries=1)
        p.feed("ED722_LU00: 1 nodes, 94135 links from OSM")
        out = p.feed("More links than a tile can hold (66300): ED722_LU00 94135; built again with LU00 split")
        self.assertEqual(out, ("roads", 0, 14))         # 4 tiles now: 3 x 4 + 2

    def test_phase_seconds(self):
        self.assertEqual(osm.phase_seconds({"prepare": 10.0, "roads": 12.0, "write": 20.5}, 30.0),
                         {"prepare": 2.0, "roads": 8.5, "write": 9.5})

    def test_command_and_phases(self):
        opts = {"keep_trailing": False, "verify": True}
        self.assertEqual(osm.command("/a b/v19.iso", "/o/x.iso", [1, 3], opts),
                         'python3 -m ntg1 osm-regions "/a b/v19.iso" 1,3 /o/x.iso --no-trailing')
        self.assertEqual(osm.command("/v19.iso", "/o/x.iso", [6], {"keep_trailing": True}, ["CZ"]),
                         "python3 -m ntg1 osm-countries /v19.iso CZ /o/x.iso --regions 6")
        self.assertEqual(osm.command("/v19.iso", "/o/x.iso", None, {"keep_trailing": True}, ["CZ", "DE"]),
                         "python3 -m ntg1 osm-countries /v19.iso CZ,DE /o/x.iso")     # the whole disc kept
        self.assertEqual([k for k, _ in osm.phases(opts)], ["prepare", "roads", "mapentry", "write", "verify"])
        self.assertEqual([k for k, _ in osm.phases({"verify": False})], ["prepare", "roads", "mapentry", "write"])


class SizeTests(unittest.TestCase):
    def test_growth(self):
        # by the original road data, or by the extract where the original is thin
        self.assertEqual(osm.growth("DE", 295_500_000, None), int(osm.GROWTH * 295_500_000))
        self.assertEqual(osm.growth("DE", 295_500_000, 4_902_000_000), int(osm.GROWTH * 295_500_000))
        self.assertEqual(osm.growth("CS", 1_400_000, 244_000_000), int(osm.GROWTH_PER_EXTRACT_BYTE * 244_000_000 - 1_400_000))

    def test_size(self):
        from types import SimpleNamespace
        from ntg1app.analysis import CAPACITY
        a = SimpleNamespace(road_bytes={"CZ": 46_700_000, "DE": 295_500_000})
        plan = {"countries": ["CZ"], "extracts": [{"path": "europe/czech-republic", "bytes": None}]}
        with mock.patch("ntg1.osm_country.country", lambda c: SimpleNamespace(extracts=["europe/czech-republic"])):
            s = osm.size(a, plan, 4_670_652_416)
            self.assertEqual(s["per_country"], {"CZ": int(osm.GROWTH * 46_700_000)})
            self.assertEqual(s["iso_bytes"], 4_670_652_416 + s["growth_bytes"])
            self.assertTrue(s["fits"])                    # Czechia on the whole disc fits a DVD
            de = osm.size(a, {"countries": ["DE"], "extracts": []}, 4_670_652_416)
            self.assertFalse(de["fits"])                  # Germany does not
            self.assertEqual(de["capacity_bytes"], CAPACITY)


def _fake_child(conn, source, regions, path, keep_trailing, cache, extracts, verify=True, countries=None):
    """Stands in for the build: a few lines, a written file, the result."""
    code = 1
    try:
        for line in ("renumbering the kept regions", "ED722_LU00: 5 nodes, 9 links from OSM",
                     "ED722_LU00: input", "ED722_LU00: 3 blocks", "destination entry LU: {}"):
            conn.send(("line", line))
        with open(path, "wb") as f:
            f.write(b"x" * 4096)
        conn.send(("write", 4096, 4096))
        conn.send(("done", {"sha256": "ab" * 32, "report": {"split_pairs": []}, "country_tiles": {"LU": 1}}))
        code = 0
    finally:
        os._exit(code)


def _slow_child(conn, source, regions, path, keep_trailing, cache, extracts, verify=True, countries=None):
    if hasattr(os, "setpgrp"):
        os.setpgrp()
    with open(path + ".partial", "wb") as f:
        f.write(b"partial")
    conn.send(("line", "ED722_LU00: 5 nodes, 9 links from OSM"))
    # a worker of the build: must end with it
    worker = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])
    with open(path + ".worker.new", "w") as f:
        f.write(str(worker.pid))
    os.replace(path + ".worker.new", path + ".worker")
    time.sleep(600)
    os._exit(0)


def _alive(pid: int) -> bool:
    """Whether a process runs (not a zombie, not ended)."""
    if os.name == "nt":
        import ctypes
        k = ctypes.windll.kernel32
        handle = k.OpenProcess(0x1000, False, pid)          # QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259  # STILL_ACTIVE
        finally:
            k.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    try:
        with open("/proc/%d/stat" % pid) as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return True


def _failing_child(conn, source, regions, path, keep_trailing, cache, extracts, verify=True, countries=None):
    conn.send(("error", "InvalidError", "a half of a split tile is still too large (more than one split per "
               "tile is not done yet): ED722_ZZ00", "Traceback …"))
    os._exit(1)


def _child_without_numbers(conn, source, regions, path, keep_trailing, cache, extracts, verify=True, countries=None):
    conn.send(("error", "NoBlockNumbers", "Not enough spare block numbers: …", "Traceback …"))
    os._exit(1)


def _child_with_fakes(*args, **kwargs):
    """The real child with the disc and the build stood in, also in a fresh process (spawn),
    where the test's patches do not reach."""
    with mock.patch("ntg1.core.Disc", _FakeDisc), mock.patch("ntg1.osm_country.build_regions", _fake_build_regions):
        _REAL_CHILD(*args, **kwargs)


_REAL_CHILD = osm._child


class _FakeDisc:
    def __init__(self, path, require_full_integrity=True):
        self.path = path

    def verify_full_integrity(self, use_cache=True):
        pass


class _FakeBuilder:
    database_stamp = "20180101120000"

    def write(self, path, keep_trailing=True, progress=None):
        with open(path, "wb") as f:
            f.write(b"x" * 4096)
        for done in (0, 2 * 10 ** 9, 4 * 10 ** 9):    # as if 4 GB: reading back is planned at that size
            progress(done, 4 * 10 ** 9, "")
        return "cd" * 32


def _fake_build_regions(disc, regions, report, progress=None, cache=None, extracts=None, remember=None):
    """The backend's progress calls (ntg1.osm_country.plan and the stages), no build."""
    assert remember == osm.splits_dir(), remember   # the app's builds keep their splits for the next
    from ntg1 import progress as P
    for key in ("roads", "layout"):
        P.plan(progress, key, 2)
    P.plan(progress, "write", 4000)                 # MB, the source disc's size
    P.plan(progress, "verify", 4000)
    P.start(progress, "roads", 2)
    P.advance(progress, "roads", 1, "ED722_LU00: 5 nodes, 9 links from OSM")
    P.advance(progress, "roads", 1, "ED722_LU02: 5 nodes, 9 links from OSM")
    P.finish(progress, "roads")
    P.finish(progress, "layout")                    # from the cache
    report.update(split_pairs=[], new_border_pairs=0, extra_blocks={}, country_tiles={"LU": ["LU00", "LU02"]})
    return _FakeBuilder()


class _Modes:
    """Run the class's tests as the system does (fork where there is one) and, where it
    has fork, also as on Windows (``NTG1_NO_FORK``: a fresh child process, spawn)."""
    no_fork = False

    def setUp(self):
        if self.no_fork:
            patcher = mock.patch.dict(os.environ, {"NTG1_NO_FORK": "1"})
            patcher.start()
            self.addCleanup(patcher.stop)


class BackendStateTests(_Modes, unittest.TestCase):
    """The real child, with the backend's build stood in: its progress state reaches the job."""

    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "out.iso")

    def tearDown(self):
        self.tmp.cleanup()

    def run_osm(self, verify):
        job = Job(1, "build", osm.phases({"verify": verify}))
        with mock.patch.object(osm, "_child", _child_with_fakes):
            out = osm.run(job, "/nowhere.iso", [3], self.path, True, 2, 1, self.tmp.name, self.tmp.name,
                          poll=0.05, verify=verify)
        return job, out

    def test_state_reaches_the_job(self):
        job, out = self.run_osm(verify=False)
        self.assertEqual(out["sha256"], "cd" * 32)
        st = job.backend
        stages = {s["key"]: s for s in st["stages"]}
        self.assertTrue(stages["roads"]["finished"] and stages["write"]["finished"])
        self.assertFalse(stages["verify"]["planned"])   # the check is off: no time planned for it
        self.assertEqual(st["percent"], 100.0)
        self.assertEqual(stages["write"]["total"], 4 * 10 ** 9)
        self.assertEqual([s["key"] for s in osm.stage_seconds(st)], ["roads", "layout", "write"])
        self.assertTrue(osm.stage_seconds(st)[1]["reused"])
        self.assertIn("age_s", job.to_json()["backend"])
        self.assertTrue(os.path.exists(os.path.join(self.tmp.name, "progress.json")))
        self.assertTrue(any("ED722_LU02" in line for line in job.log))
        self.assertTrue(any("database stamp 20180101120000" in line for line in job.log))

    def test_verify_planned_when_checked(self):
        job, _ = self.run_osm(verify=True)
        stages = {s["key"]: s for s in job.backend["stages"]}
        self.assertTrue(stages["verify"]["planned"])
        self.assertLess(job.backend["percent"], 100.0)
        st = osm.with_verify(job.backend, 2048, 4096, 10.0, now=job.backend["updated"] + 10)
        v = {s["key"]: s for s in st["stages"]}["verify"]
        self.assertEqual((v["done"], v["fraction"], v["finished"]), (2048, 0.5, False))
        self.assertEqual(st["eta_s"], 10)
        self.assertEqual(st["elapsed_s"], job.backend["elapsed_s"] + 10)
        self.assertGreaterEqual(st["percent"], job.backend["percent"])
        self.assertIsNone(st["memory"]["own"])          # the child and its workers are gone
        done = osm.with_verify(job.backend, 4096, 4096, 20.0)
        self.assertEqual(done["percent"], 100.0)
        self.assertEqual(done["eta_s"], 0)


class NeedsTests(unittest.TestCase):
    def test_memory_wanted_by_the_extracts(self):
        g = 1024 ** 3
        self.assertEqual(osm.memory_wanted(48e6), 8 * g)                    # Luxembourg: a small laptop
        self.assertEqual(osm.memory_wanted(0.96e9), 8 * g)                  # Czechia
        self.assertLessEqual(osm.memory_wanted(2.44e9), 12 * g)             # Poland
        self.assertGreater(osm.memory_wanted(4.90e9), 12 * g)               # Germany: measured 12.3 GB of its own
        self.assertLessEqual(osm.memory_wanted(4.90e9), 16 * g)
        self.assertLessEqual(osm.memory_wanted(5.13e9), 16 * g)             # France


class TimingsTests(unittest.TestCase):
    def test_timings_and_estimate(self):
        import json
        from ntg1 import osm_country as oc
        from ntg1.progress import OSM_STAGES
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "timings.json")
            self.assertEqual(osm.timings(path), [])
            base = osm.estimate(10, 100.0, 1000.0, path, workers=4)
            rates = {k: r for k, _, _, r in OSM_STAGES}
            parts = oc.PART_PER_EXTRACT * 100.0          # 10 tiles of 40 MB on 4 workers: 3 rounds
            share = parts / 4
            self.assertAlmostEqual(base["seconds"], rates["renumber"] + rates["index"]
                                   + 100 * (rates["cut"] + rates["entry"] + rates["map"])
                                   + 1000 * (rates["assemble"] + rates["write"] + rates["verify"])
                                   + share * (rates["roads"] + rates["input"])
                                   + parts * (rates["level3"] + rates["level4"] + rates["layout"]))
            self.assertFalse(base["measured"])
            with open(path, "w") as f:
                json.dump({"roads": {"rate": 30.0, "seconds": 400.0, "scale": 4.0, "unit": "share MB",
                                     "when": "2026-12-07 08:52"},
                           "layout": {"rate": 200.0, "unit": "tile"},          # an old unit: not used
                           "bogus": {"rate": "x"}}, f)
            rows = osm.timings(path)
            self.assertEqual([r["key"] for r in rows], ["roads", "layout"])
            self.assertEqual(rows[0]["when"], "2026-12-07 08:52")
            own = osm.estimate(10, 100.0, 1000.0, path, workers=4)
            self.assertAlmostEqual(own["seconds"] - base["seconds"], share * (30.0 - rates["roads"]))
            self.assertTrue(own["measured"])            # most of the time is the roads at this computer's rate


class RunTests(_Modes, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "out.iso")
        self.job = Job(1, "build", osm.phases({"verify": False}))

    def tearDown(self):
        self.tmp.cleanup()

    def run_osm(self):
        return osm.run(self.job, "/nowhere.iso", [3], self.path, True, 1, 1, self.tmp.name, self.tmp.name, poll=0.05)

    def test_result(self):
        with mock.patch.object(osm, "_child", _fake_child):
            out = self.run_osm()
        self.assertEqual(out["sha256"], "ab" * 32)
        self.assertEqual(self.job.phase, "write")
        self.assertEqual((self.job.done, self.job.total), (4096, 4096))
        self.assertTrue(any("destination entry LU" in line for line in self.job.log))
        self.assertEqual(os.path.getsize(self.path), 4096)

    def test_cancel_stops_the_child_and_its_workers(self):
        def cancel_soon():
            for _ in range(200):
                if os.path.exists(self.path + ".worker"):
                    break
                time.sleep(0.05)
            self.job.cancel()
        threading.Thread(target=cancel_soon, daemon=True).start()
        t0 = time.time()
        with mock.patch.object(osm, "_child", _slow_child), self.assertRaises(JobCancelled):
            self.run_osm()
        self.assertLess(time.time() - t0, 15)
        self.assertFalse(os.path.exists(self.path + ".partial"))
        with open(self.path + ".worker") as f:
            worker = int(f.read())
        for _ in range(50):                             # gone (reaped by init, or a zombie no more)
            if not _alive(worker):
                break
            time.sleep(0.1)
        self.assertFalse(_alive(worker))

    def test_stop_all_on_quit(self):
        out = {}

        def build():
            try:
                self.run_osm()
            except BaseException as e:      # noqa: B902
                out["error"] = e
        with mock.patch.object(osm, "_child", _slow_child):
            t = threading.Thread(target=build, daemon=True)
            t.start()
            for _ in range(200):
                if os.path.exists(self.path + ".worker"):
                    break
                time.sleep(0.05)
            self.assertEqual(len(osm._RUNNING), 1)
            osm.stop_all()
            t.join(15)
        self.assertFalse(t.is_alive())
        self.assertEqual(osm._RUNNING, {})
        self.assertFalse(os.path.exists(self.path + ".partial"))
        self.assertIsInstance(out["error"], ApiError)   # the child is gone without a result

    def test_tile_too_large(self):
        with mock.patch.object(osm, "_child", _failing_child), self.assertRaises(ApiError) as e:
            self.run_osm()
        self.assertEqual(e.exception.code, "osm_tile_too_large")

    def test_no_block_numbers(self):
        with mock.patch.object(osm, "_child", _child_without_numbers), self.assertRaises(ApiError) as e:
            self.run_osm()
        self.assertEqual(e.exception.code, "osm_no_block_numbers")


@unittest.skipIf(os.name == "nt", "Windows has no fork: the classes above run as there")
class BackendStateNoForkTests(BackendStateTests):
    no_fork = True


@unittest.skipIf(os.name == "nt", "Windows has no fork: the classes above run as there")
class RunNoForkTests(RunTests):
    no_fork = True


class _Files(BaseHTTPRequestHandler):
    files = {}

    def do_HEAD(self):
        data = self.files.get(self.path)
        if data is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()

    def do_GET(self):
        data = self.files.get(self.path)
        if data is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass                        # the cancel test stops reading

    def log_message(self, *a):
        pass


class DownloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), _Files)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = "http://127.0.0.1:%d" % cls.httpd.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        data = os.urandom(3 << 20)
        _Files.files = {"/europe/x-latest.osm.pbf": data,
                        "/europe/x-latest.osm.pbf.md5": (hashlib.md5(data).hexdigest() + "  x-latest.osm.pbf\n").encode(),
                        "/europe/y-latest.osm.pbf": b"abc",
                        "/europe/y-latest.osm.pbf.md5": b"0" * 32 + b"  y-latest.osm.pbf\n"}
        self.data = data

    def tearDown(self):
        self.tmp.cleanup()

    def item(self, name):
        return {"name": name + "-latest.osm.pbf", "url": self.base + "/europe/%s-latest.osm.pbf" % name,
                "file": os.path.join(self.tmp.name, "osm", name + "-latest.osm.pbf")}

    def test_download_checked(self):
        from ntg1app import downloads
        job = Job(1, "download", [("download", 1)])
        out = downloads.fetch(job, [self.item("x")])
        self.assertEqual(out, {"files": ["x-latest.osm.pbf"], "bytes": len(self.data)})
        with open(self.item("x")["file"], "rb") as f:
            self.assertEqual(f.read(), self.data)
        self.assertTrue(os.path.exists(self.item("x")["file"] + ".md5"))
        self.assertEqual((job.done, job.total), (len(self.data), len(self.data)))

    def test_progress_counts_all_files(self):
        from ntg1app import downloads
        data2 = os.urandom(1 << 20)
        _Files.files["/europe/w-latest.osm.pbf"] = data2
        _Files.files["/europe/w-latest.osm.pbf.md5"] = (hashlib.md5(data2).hexdigest() + "  w\n").encode()
        job = Job(1, "download", [("download", 1)])
        seen = []
        real = job.progress
        job.progress = lambda done, total, detail="": (seen.append((done, total)), real(done, total, detail))
        downloads.fetch(job, [self.item("x"), self.item("w")])
        whole = len(self.data) + len(data2)
        self.assertTrue(all(total == whole for _, total in seen), seen[:3])   # the whole size from the start
        self.assertEqual(seen[-1], (whole, whole))
        self.assertEqual([d for d, _ in seen], sorted(d for d, _ in seen))

    def test_bad_md5_leaves_nothing(self):
        from ntg1app import downloads
        job = Job(1, "download", [("download", 1)])
        with self.assertRaises(ApiError) as e:
            downloads.fetch(job, [self.item("y")])
        self.assertEqual(e.exception.code, "download_failed")
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "osm")), [])

    def test_missing_file(self):
        from ntg1app import downloads
        with self.assertRaises(ApiError) as e:
            downloads.fetch(Job(1, "download", [("download", 1)]), [self.item("z")])
        self.assertEqual(e.exception.code, "download_failed")

    def test_cancel_leaves_nothing(self):
        from ntg1app import downloads
        job = Job(1, "download", [("download", 1)])
        real = job.progress

        def progress(done, total, detail=""):
            if done:
                job.cancel()            # halfway through the file
            real(done, total, detail)
        job.progress = progress
        with mock.patch.object(downloads, "CHUNK", 1 << 16), self.assertRaises(JobCancelled):
            downloads.fetch(job, [self.item("x")])
        self.assertEqual(os.listdir(os.path.join(self.tmp.name, "osm")), [])


class PlanTests(unittest.TestCase):
    def test_region_3(self):
        from tests.support import require_iso
        require_iso()
        from types import SimpleNamespace
        from ntg1.subset import tile_table
        from tests.support import disc
        d = disc()
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"NTG1_CACHE_DIR": tmp}):
            plan = osm.plan(d, SimpleNamespace(table=tile_table(d)), [3])
            self.assertEqual((plan["countries"], plan["tiles"], plan["missing"], plan["tested"]), (["LU"], 3, 1, True))
            self.assertEqual(plan["extracts"][0]["url"], "https://download.geofabrik.de/europe/luxembourg-latest.osm.pbf")
            self.assertEqual(plan["folder"], os.path.join(tmp, "osm"))
            east = osm.plan(d, SimpleNamespace(table=tile_table(d)), [6])
            self.assertTrue(east["tested"])             # every country since Dec 24
            self.assertEqual(len(east["countries"]), 15)
            self.assertIn("europe/kosovo", [e["path"] for e in east["extracts"]])
            self.assertEqual(len(east["region_countries"]), 15)
            # Czechia alone from OSM, the rest of region 6 with the disc's own data
            others = [c for c in east["countries"] if c != "CZ"]
            cz = osm.plan(d, SimpleNamespace(table=tile_table(d)), [6], others)
            self.assertEqual((cz["countries"], cz["keep_original"], cz["tested"], cz["untried"]),
                             (["CZ"], others, True, []))
            self.assertEqual(cz["tiles"], next(c["tiles"] for c in east["region_countries"] if c["code"] == "CZ"))
            self.assertEqual([e["path"] for e in cz["extracts"]], ["europe/czech-republic"])
            self.assertEqual(cz["work_bytes"], osm.WORK_PER_EXTRACT_BYTE * 500e6)
            self.assertEqual(cz["memory_wanted_bytes"], osm.memory_wanted(500e6))
            none = osm.plan(d, SimpleNamespace(table=tile_table(d)), [6], east["countries"])
            self.assertEqual((none["countries"], none["tested"], none["extracts"], none["seconds_estimate"]),
                             ([], False, [], 0))
            with self.assertRaises(ApiError):
                osm.plan(d, SimpleNamespace(table=tile_table(d)), [3], ["CZ"])


class ServiceTests(unittest.TestCase):
    def test_build_source_checked(self):
        from ntg1app.service import Session
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"NTG1_CACHE_DIR": tmp}):
            s = Session()
            with self.assertRaises(ApiError) as e:
                s.build({"regions": [3], "output_dir": tmp, "output_name": "a.iso", "source": "web"})
            self.assertEqual(e.exception.code, "bad_request")
            with self.assertRaises(ApiError) as e:
                s.osm_plan({"regions": [3]})
            self.assertEqual(e.exception.code, "no_disc")
            with self.assertRaises(ApiError) as e:
                s.osm_plan({"regions": [3], "extra": 1})
            self.assertEqual(e.exception.code, "bad_request")
            with self.assertRaises(ApiError) as e:
                s.osm_plan({"regions": [3], "keep_original": "LU"})
            self.assertEqual(e.exception.code, "bad_request")
            with self.assertRaises(ApiError) as e:
                s.build({"regions": [3], "output_dir": tmp, "output_name": "a.iso", "keep_original": ["LU"]})
            self.assertEqual(e.exception.code, "bad_request")


if __name__ == "__main__":
    unittest.main()
