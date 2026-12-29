"""The cached destination entry and map of a country build (osm_country.stage_key,
_stage_cached): a restart after a crash in the map or the assembly reuses them."""
from __future__ import annotations

import os
import tempfile
import unittest

from tests import support  # noqa: F401  (puts the repo on sys.path)

from ntg1 import osm_country as oc


def _report(roads):
    return {"country_tiles": {"LU": ["ED722_LU00"]}, "ED722_LU00": {"roads": roads}, "map": {}}


class StageCacheTests(unittest.TestCase):
    def test_the_key_follows_the_routing_result(self):
        roads = [((0, 0), (5, 5), 3, 0, {"name": "Rue A"})]
        with tempfile.TemporaryDirectory() as extracts:
            key = oc.stage_key({"ED722_LU00_1.xac": b"abc"}, {}, _report(roads), extracts, [3], "x.iso")
            self.assertEqual(key, oc.stage_key({"ED722_LU00_1.xac": b"abc"}, {}, _report(list(roads)), extracts,
                                               [3], "x.iso"))
            changed = [
                oc.stage_key({"ED722_LU00_1.xac": b"abd"}, {}, _report(roads), extracts, [3], "x.iso"),
                oc.stage_key({"ED722_LU00_1.xac": b"abc"}, {"ED722_ZZ00_1.xac": (b"", "ED722_LU00_1.xac")},
                             _report(roads), extracts, [3], "x.iso"),
                oc.stage_key({"ED722_LU00_1.xac": b"abc"}, {}, _report(roads + roads), extracts, [3], "x.iso"),
                oc.stage_key({"ED722_LU00_1.xac": b"abc"}, {}, _report(roads), extracts, [3, 4], "x.iso"),
            ]
            self.assertEqual(len({key, *changed}), 5)
            # an extract that changes (a new download) changes the key
            path = oc.extract_file(oc.country("LU").extracts[0], extracts)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "wb") as f:
                f.write(b"pbf")
            self.assertNotEqual(key, oc.stage_key({"ED722_LU00_1.xac": b"abc"}, {}, _report(roads), extracts,
                                                  [3], "x.iso"))

    def test_the_key_works_without_source_files(self):
        """In the packaged app the modules are archived: their __file__ does not exist,
        so the key hashes their compiled code."""
        import types
        from ntg1 import latin
        fake = types.ModuleType("ntg1.latin")
        fake.__file__ = os.path.join(tempfile.gettempdir(), "no-such-dir", "latin.pyc")
        fake.__loader__ = latin.__loader__
        code = oc._module_code(fake)
        self.assertTrue(code)
        self.assertEqual(code, oc._module_code(fake))
        from ntg1 import compiled
        with open(compiled.source_path(latin) or latin.__file__, "rb") as f:      # its .py, also when it runs compiled
            self.assertEqual(oc._module_code(latin), f.read())

    def test_a_stage_is_made_once(self):
        calls = []

        def make():
            calls.append(1)
            return {"tile": b"data"}, {"layer 0": 1}
        with tempfile.TemporaryDirectory() as cache:
            first = oc._stage_cached(cache, "map-k", make)
            again = oc._stage_cached(cache, "map-k", make)
            other = oc._stage_cached(cache, "map-other", make)
        self.assertEqual(first, (({"tile": b"data"}, {"layer 0": 1}), False))
        self.assertEqual(again, (({"tile": b"data"}, {"layer 0": 1}), True))
        self.assertFalse(other[1])
        self.assertEqual(len(calls), 2)
        self.assertEqual(oc._stage_cached(None, "map-k", make)[1], False)


    def test_stale_cache_files_go_after_a_build(self):
        """``prune_cache``: what the build did not use and nothing used for days is removed;
        a file read through the cache counts as used."""
        import time
        from ntg1 import osm_xac
        with tempfile.TemporaryDirectory() as cache:
            def put(name, age_days):
                path = os.path.join(cache, name)
                with open(path, "wb") as f:
                    f.write(b"x" * 10)
                when = time.time() - age_days * 86400
                os.utime(path, (when, when))
            os.mkdir(os.path.join(cache, "clips"))
            for name, age in (("old-graph.pkl", 5), ("old-read-graph.pkl", 5), ("yesterday-input.pkl", 1),
                              ("half-written.pkl.123", 5), ("progress.json", 5)):
                put(name, age)
            started = time.time() - 60
            put("new-layout.pkl", 0)
            osm_xac.used(os.path.join(cache, "old-read-graph.pkl"))
            self.assertEqual(oc.prune_cache(cache, started, days=2.0), (2, 20))
            self.assertEqual(sorted(os.listdir(cache)), ["clips", "new-layout.pkl", "old-read-graph.pkl",
                                                         "progress.json", "yesterday-input.pkl"])
            self.assertEqual(oc.prune_cache(cache, started, days=0), (1, 10))       # at once: all it did not use
            self.assertNotIn("yesterday-input.pkl", os.listdir(cache))

if __name__ == "__main__":
    unittest.main()
