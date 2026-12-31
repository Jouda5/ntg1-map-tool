"""The optional compiled modules (``ntg1/compiled.py``): which module is loaded from
them and which is not, and, where Cython is installed, a module compiled and loaded."""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

from ntg1 import compiled

SUFFIX = compiled.suffix()


class FinderTests(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="ntg1-compiled-test-")
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.out = os.path.join(self.dir, "_compiled")
        os.makedirs(self.out)
        with open(os.path.join(self.dir, "m.py"), "w") as f:
            f.write("X = 1\n")

    def finder(self, entries):
        with open(os.path.join(self.out, compiled.MANIFEST), "w") as f:
            json.dump(entries, f)
        return compiled._Finder(self.dir, self.out, "pkg")

    def entry(self, file="m" + SUFFIX, make=True):
        if make:
            open(os.path.join(self.out, file), "wb").close()
        return {"file": file, "source": compiled.source_hash(os.path.join(self.dir, "m.py"))}

    def test_a_module_compiled_from_this_source_is_found(self):
        f = self.finder({"m": self.entry()})
        self.assertEqual(f.path_of("m"), os.path.join(self.out, "m" + SUFFIX))
        with mock.patch.dict(os.environ, {"NTG1_COMPILED": "1"}):
            spec = f.find_spec("pkg.m")
        self.assertEqual(spec.origin, os.path.join(self.out, "m" + SUFFIX))
        self.assertEqual(f.stale, [])

    def test_a_changed_source_runs_as_python(self):
        f = self.finder({"m": self.entry()})
        with open(os.path.join(self.dir, "m.py"), "a") as g:
            g.write("Y = 2\n")
        self.assertIsNone(f.path_of("m"))
        self.assertIsNone(f.find_spec("pkg.m"))
        self.assertEqual(f.stale, ["m"])

    def test_what_is_not_looked_for_there(self):
        f = self.finder({"m": self.entry(), "native": self.entry("native" + SUFFIX)})
        self.assertIsNone(f.find_spec("other.m"))           # another package
        self.assertIsNone(f.find_spec("pkg.sub.m"))
        self.assertIsNone(f.find_spec("pkg.n"))             # not in the manifest
        self.assertIsNone(f.path_of("native"))              # never compiled, whatever a manifest says
        with mock.patch.dict(os.environ, {"NTG1_COMPILED": "0"}):
            self.assertIsNone(f.find_spec("pkg.m"))

    def test_a_file_of_another_python_or_a_missing_one(self):
        f = self.finder({"m": self.entry("m.cpython-27-other.so")})
        self.assertIsNone(f.path_of("m"))
        f = self.finder({"m": self.entry(make=False, file="gone" + SUFFIX)})
        self.assertIsNone(f.path_of("m"))
        e = self.entry()
        e["file"] = "../_compiled/m" + SUFFIX                # only the module's own file there
        self.assertIsNone(self.finder({"m": e}).path_of("m"))

    def test_a_broken_manifest_is_no_manifest(self):
        with open(os.path.join(self.out, compiled.MANIFEST), "w") as f:
            f.write("{not json")
        self.assertEqual(compiled.manifest(self.out), {})
        self.assertEqual(compiled.manifest(os.path.join(self.dir, "none")), {})
        self.assertEqual(compiled._Finder(self.dir, self.out, "pkg").entries, {})

    def test_the_modules_left_out(self):
        names = compiled.modules()
        for n in compiled.LEFT_OUT + ("fldb_crc",):         # fldb_crc.c is C code of its own
            self.assertNotIn(n, names)
        self.assertIn("osm_xac", names)

    def test_what_a_build_is_told(self):
        with mock.patch.object(compiled, "_FINDER", None), mock.patch.dict(os.environ, {"NTG1_COMPILED": "1"}):
            self.assertIn("none is compiled", compiled.told())
            self.assertIn("build-modules", compiled.told())
        f = self.finder({"m": {"file": "m" + SUFFIX, "source": compiled.source_hash(os.path.join(self.dir, "m.py"))},
                         "n": {"file": "n" + SUFFIX, "source": "another"}})
        for name in ("m", "n"):
            open(os.path.join(self.out, name + SUFFIX), "w").close()
        open(os.path.join(self.dir, "n.py"), "w").close()
        with mock.patch.object(compiled, "_FINDER", f):
            with mock.patch.dict(os.environ, {"NTG1_COMPILED": "1"}):
                self.assertTrue(compiled.told().startswith("1 modules run compiled"), compiled.told())
                self.assertIn("1 changed since and run as Python: n", compiled.told())
            with mock.patch.dict(os.environ, {"NTG1_COMPILED": "0"}):
                self.assertEqual(compiled.told(), "the modules run as Python (NTG1_COMPILED=0)")

    def test_the_source_of_a_module(self):
        import types
        from ntg1 import costs
        source = os.path.join(compiled.PACKAGE, "costs.py")
        fake = types.ModuleType("ntg1.costs")
        fake.__file__ = os.path.join(compiled.DIRECTORY, "costs" + SUFFIX)
        self.assertEqual(compiled.source_path(fake), source)
        fake.__file__ = os.path.join(tempfile.gettempdir(), "no-such-dir", "costs.pyc")     # the packaged app
        self.assertIsNone(compiled.source_path(fake))
        self.assertIsNone(compiled.source_path(os))
        self.assertEqual(compiled.source_path(costs) or costs.__file__, source)


class BuildTests(unittest.TestCase):
    def test_a_module_compiled_and_loaded(self):
        try:
            import Cython                                   # noqa: F401
        except ImportError:
            self.skipTest("Cython is not installed (only python3 -m ntg1 build-modules needs it)")
        top = tempfile.mkdtemp(prefix="ntg1-compiled-test-")
        self.addCleanup(shutil.rmtree, top, True)
        package = os.path.join(top, "pkgc")
        os.makedirs(package)
        with open(os.path.join(package, "m.py"), "w") as f:
            f.write("def f(tail: list = ()):\n    return sum(x * x for x in tail)\n")
        with open(os.path.join(package, "bad.py"), "w") as f:
            f.write("def f(:\n")
        told = []
        result = compiled.build(package=package, jobs=2, report=told.append)
        self.assertIsNone(result["m"])
        self.assertIsNotNone(result["bad"])
        self.assertEqual(len(told), 2)
        self.assertEqual(sorted(compiled.manifest(os.path.join(package, "_compiled"))), ["m"])
        f = compiled._Finder(package, None, "pkgc")
        with mock.patch.dict(os.environ, {"NTG1_COMPILED": "1"}):
            spec = f.find_spec("pkgc.m")
        self.assertTrue(spec.origin.endswith(SUFFIX))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        self.addCleanup(sys.modules.pop, "pkgc.m", None)
        self.assertEqual(module.f((1, 2, 3)), 14)           # a tuple where the annotation says list
        self.assertEqual(module.f(), 0)


if __name__ == "__main__":
    unittest.main()
