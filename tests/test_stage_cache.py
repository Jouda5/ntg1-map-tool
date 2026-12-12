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


if __name__ == "__main__":
    unittest.main()
