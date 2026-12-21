"""ntg1app.server: token, Host check, static files, state, file listing, request checks."""
from __future__ import annotations

import http.client
import json
import os
import tempfile
import threading
import unittest


class ServerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.old_cache = os.environ.get("NTG1_CACHE_DIR")
        os.environ["NTG1_CACHE_DIR"] = os.path.join(cls.tmp.name, "cache")
        from ntg1app.server import App, make_server
        from ntg1app.service import Session
        cls.app = App(Session(), "secret-token", 0, stay=True)
        cls.httpd = make_server(cls.app)
        cls.thread = threading.Thread(target=cls.httpd.serve_forever, kwargs={"poll_interval": 0.1}, daemon=True)
        cls.thread.start()
        cls.folder = os.path.join(cls.tmp.name, "files")
        os.makedirs(os.path.join(cls.folder, "Sub"))
        os.makedirs(os.path.join(cls.folder, ".hidden"))
        for name in ("b.iso", "A.ISO", "notes.txt"):
            with open(os.path.join(cls.folder, name), "wb") as f:
                f.write(b"x" * 10)

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        if cls.old_cache is None:
            os.environ.pop("NTG1_CACHE_DIR", None)
        else:
            os.environ["NTG1_CACHE_DIR"] = cls.old_cache
        cls.tmp.cleanup()

    def request(self, method, path, body=None, token="secret-token", host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.app.port, timeout=10)
        headers = {"Host": host or "127.0.0.1:%d" % self.app.port}
        if token:
            headers["X-NTG1-Token"] = token
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        c.request(method, path, body=data, headers=headers)
        r = c.getresponse()
        raw = r.read()
        c.close()
        return r.status, r.getheader("Content-Type") or "", raw

    def json(self, method, path, body=None, **kw):
        status, _, raw = self.request(method, path, body, **kw)
        return status, json.loads(raw.decode())

    def test_quit_answers_before_it_quits(self):
        # ``quit`` ends the process soon after it is set, so it is set only once the
        # answer is written (a reply cut off halfway failed the CI smoke test, Dec 21)
        seen = []
        real_set = self.app.quit.set
        self.app.quit.set = lambda: (seen.append(self.app.quit_requested.is_set()), real_set())
        try:
            status, out = self.json("POST", "/api/quit", {"force": True})
            self.assertEqual((status, out), (200, {"ok": True}))
            self.assertTrue(self.app.quit.wait(5))
            self.assertEqual(seen, [True])
        finally:
            del self.app.quit.set
            self.app.quit.clear()
            self.app.quit_requested.clear()

    def test_token_required(self):
        self.assertEqual(self.request("GET", "/api/state", token=None)[0], 403)
        self.assertEqual(self.request("GET", "/api/state", token="wrong")[0], 403)
        self.assertEqual(self.request("GET", "/api/state?t=secret-token", token=None)[0], 200)

    def test_host_checked(self):
        self.assertEqual(self.request("GET", "/api/state", host="evil.example:80")[0], 403)
        self.assertEqual(self.request("GET", "/", host="evil.example")[0], 403)
        self.assertEqual(self.request("GET", "/api/state", host="localhost:%d" % self.app.port)[0], 200)

    def test_state_shape(self):
        status, s = self.json("GET", "/api/state")
        self.assertEqual(status, 200)
        self.assertEqual(set(s), {"app", "settings", "disc", "analysis", "job", "last_result"})
        self.assertEqual(s["app"]["capacity_bytes"], 4700372992)
        self.assertIsNone(s["disc"])

    def test_static_files(self):
        status, ctype, raw = self.request("GET", "/", token=None)
        self.assertEqual(status, 200)
        self.assertTrue(ctype.startswith("text/html"))
        self.assertIn(b'type="module"', raw)
        status, ctype, _ = self.request("GET", "/js/main.js", token=None)
        self.assertEqual((status, ctype.split(";")[0]), (200, "text/javascript"))
        self.assertEqual(self.request("GET", "/css/app.css", token=None)[1].split(";")[0], "text/css")

    def test_no_path_traversal(self):
        for p in ("/../pyproject.toml", "/%2e%2e/pyproject.toml", "/js/../../server.py", "/../../README.md"):
            self.assertEqual(self.request("GET", p, token=None)[0], 404, p)

    def test_fs_list(self):
        from urllib.parse import quote
        status, d = self.json("GET", "/api/fs/list?mode=iso&path=" + quote(self.folder))
        self.assertEqual(status, 200)
        self.assertEqual([e["name"] for e in d["entries"]], ["Sub", "A.ISO", "b.iso"])
        self.assertTrue(d["writable"])
        status, d = self.json("GET", "/api/fs/list?mode=dir&path=" + quote(self.folder))
        self.assertEqual([e["name"] for e in d["entries"]], ["Sub"])
        status, d = self.json("GET", "/api/fs/list?mode=iso&path=" + quote(os.path.join(self.folder, "nope")))
        self.assertEqual((status, d["error"]["code"]), (400, "fs_unreadable"))

    def test_open_errors(self):
        status, d = self.json("POST", "/api/disc/open", {"path": os.path.join(self.folder, "missing.iso")})
        self.assertEqual((status, d["error"]["code"]), (400, "fs_unreadable"))
        status, d = self.json("POST", "/api/estimate", {"regions": [1]})
        self.assertEqual((status, d["error"]["code"]), (409, "no_disc"))

    def test_unknown_keys_rejected(self):
        status, d = self.json("POST", "/api/estimate", {"regions": [1], "content": {}})
        self.assertEqual((status, d["error"]["code"]), (400, "bad_request"))
        status, d = self.json("POST", "/api/build", {"regions": [1], "output_dir": self.folder,
                                                      "output_name": "x.iso", "options": {"pois": False}})
        self.assertEqual((status, d["error"]["code"]), (400, "bad_request"))
        status, d = self.json("PUT", "/api/settings", {"colour": "red"})
        self.assertEqual((status, d["error"]["code"]), (400, "bad_request"))

    def test_settings_saved(self):
        status, d = self.json("PUT", "/api/settings", {"advanced": True})
        self.assertEqual((status, d["settings"]["advanced"]), (200, True))
        with open(os.path.join(os.environ["NTG1_CACHE_DIR"], "app-settings.json")) as f:
            self.assertTrue(json.load(f)["advanced"])
        self.json("PUT", "/api/settings", {"advanced": False})

    def test_unknown_route(self):
        self.assertEqual(self.request("GET", "/api/nothing")[0], 404)
        self.assertEqual(self.request("POST", "/api/state")[0], 405)


class OpenErrorTests(unittest.TestCase):
    """Opening files that are not NTG1 disc images (job errors)."""

    def run_open(self, data: bytes):
        import time
        from unittest import mock
        from ntg1app.service import Session
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {"NTG1_CACHE_DIR": tmp}):
            path = os.path.join(tmp, "f.iso")
            with open(path, "wb") as f:
                f.write(data)
            s = Session()
            job = s.open_disc(path)
            end = time.time() + 10
            while job.state == "running" and time.time() < end:
                time.sleep(0.02)
            s.close_disc()
            return job

    def test_small_file(self):
        job = self.run_open(b"hello")
        self.assertEqual((job.state, job.error["code"]), ("error", "not_iso"))

    def test_not_an_iso(self):
        job = self.run_open(b"\x01" * (40 * 2048))
        self.assertEqual((job.state, job.error["code"]), ("error", "not_iso"))


if __name__ == "__main__":
    unittest.main()
