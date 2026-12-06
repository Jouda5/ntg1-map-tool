"""ntg1app.osm and ntg1app.downloads: the OpenStreetMap build of whole regions in the app.

The build itself (hours for a large region, extracts needed) is checked by hand
(docs/APP-PLAN.md A9); here: the progress lines, the child process with its result and
its cancel, the downloads against a local server, the plan and the API checks."""
from __future__ import annotations

import hashlib
import os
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
        self.assertEqual([k for k, _ in osm.phases(opts)], ["prepare", "roads", "mapentry", "write", "verify"])
        self.assertEqual([k for k, _ in osm.phases({"verify": False})], ["prepare", "roads", "mapentry", "write"])


def _fake_child(conn, source, regions, path, keep_trailing, cache, extracts):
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


def _slow_child(conn, source, regions, path, keep_trailing, cache, extracts):
    os.setpgrp()
    with open(path + ".partial", "wb") as f:
        f.write(b"partial")
    conn.send(("line", "ED722_LU00: 5 nodes, 9 links from OSM"))
    if os.fork() == 0:                  # a worker of the build: must end with it
        with open(path + ".worker", "w") as f:
            f.write(str(os.getpid()))
        time.sleep(600)
        os._exit(0)
    time.sleep(600)
    os._exit(0)


def _failing_child(conn, source, regions, path, keep_trailing, cache, extracts):
    conn.send(("error", "InvalidError", "a half of a split tile is still too large (more than one split per "
               "tile is not done yet): ED722_ZZ00", "Traceback …"))
    os._exit(1)


@unittest.skipUnless(osm.AVAILABLE, "needs fork")
class RunTests(unittest.TestCase):
    def setUp(self):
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
        time.sleep(0.3)
        with self.assertRaises(ProcessLookupError):     # gone (reaped by init, or a zombie no more)
            for _ in range(50):
                os.kill(worker, 0)
                time.sleep(0.1)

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


class _Files(BaseHTTPRequestHandler):
    files = {}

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
        job.cancel()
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
            self.assertFalse(east["tested"])
            self.assertEqual(len(east["countries"]), 15)
            self.assertIn("europe/kosovo", [e["path"] for e in east["extracts"]])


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


if __name__ == "__main__":
    unittest.main()
