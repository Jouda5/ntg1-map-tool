"""ntg1app build preconditions (no full build here: that takes minutes)."""
from __future__ import annotations

import os
import stat
import tempfile
import unittest
from unittest import mock

from ntg1app.errors import ApiError


class OutputCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env = mock.patch.dict(os.environ, {"NTG1_CACHE_DIR": os.path.join(self.tmp.name, "cache")})
        self.env.start()
        from ntg1app.service import Session
        self.s = Session()
        self.folder = os.path.join(self.tmp.name, "out")
        os.makedirs(self.folder)

    def tearDown(self):
        os.chmod(self.folder, stat.S_IRWXU)
        self.env.stop()
        self.tmp.cleanup()

    def codes(self, name, folder=None):
        r = self.s.check_output({"output_dir": folder or self.folder, "output_name": name})
        return [p["code"] for p in r["problems"]], r

    def test_fine(self):
        codes, r = self.codes("new")
        self.assertEqual(codes, [])
        self.assertEqual(r["path"], os.path.join(self.folder, "new.iso"))

    def test_exists(self):
        open(os.path.join(self.folder, "x.iso"), "wb").close()
        self.assertEqual(self.codes("x.iso")[0], ["output_exists"])
        open(os.path.join(self.folder, "y.iso.partial"), "wb").close()
        self.assertEqual(self.codes("y.iso")[0], ["output_exists"])

    def test_bad_names(self):
        for name in ("", "a/b.iso", "..", "a\\b.iso"):
            with self.assertRaises(ApiError) as e:
                self.codes(name)
            self.assertEqual(e.exception.code, "bad_name" if name else "bad_name", name)

    @unittest.skipIf(os.name == "nt" or (hasattr(os, "geteuid") and os.geteuid() == 0), "permissions")
    def test_not_writable(self):
        os.chmod(self.folder, stat.S_IRUSR | stat.S_IXUSR)
        self.assertEqual(self.codes("x.iso")[0], ["output_not_writable"])

    def test_source(self):
        src = os.path.join(self.folder, "source.iso")
        open(src, "wb").close()
        self.s.profile = {"path": os.path.realpath(src)}
        self.assertEqual(self.codes("source.iso")[0], ["output_is_source"])

    def test_build_needs_a_disc(self):
        with self.assertRaises(ApiError) as e:
            self.s.build({"regions": [0], "output_dir": self.folder, "output_name": "a.iso"})
        self.assertEqual(e.exception.code, "no_disc")
        with self.assertRaises(ApiError) as e:
            self.s.build({"regions": [0], "output_dir": self.folder, "output_name": "a.iso", "options": {"x": True}})
        self.assertEqual(e.exception.code, "bad_request")


class PipelineTests(unittest.TestCase):
    def test_phases(self):
        from ntg1app import pipeline
        opts = {"gdb": True, "lit": False, "keep_trailing": True, "verify": True, "deep_check": False}
        self.assertEqual([k for k, _ in pipeline.phases(opts)], ["xac", "gdb", "write", "verify"])

    def test_command(self):
        from ntg1app import pipeline
        opts = {"gdb": False, "lit": True, "keep_trailing": False, "verify": True, "deep_check": False}
        self.assertEqual(pipeline.command("/a/src.iso", "/b/my disc.iso", [0, 3], opts),
                         'python3 -m ntg1 subset /a/src.iso "/b/my disc.iso" 0,3 --keep-gdb --no-trailing')


if __name__ == "__main__":
    unittest.main()
