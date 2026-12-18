"""The streamed cut of an extract (``osm_cut.cut``) against the whole extract read and
split (``osm_pbf.read_osm`` + ``split``), which stays as the reference."""
import os
import shutil
import tempfile
import unittest

from tests import support  # noqa: F401  (puts the repository on sys.path)

from ntg1 import osm_cut, osm_pbf

MONACO = os.path.expanduser("~/.cache/ntg1/osm/monaco-latest.osm.pbf")
SELECT = dict(ways=lambda t: "highway" in t or "addr:housenumber" in t,
              relations=lambda t: t.get("type") == "restriction",
              node_tags=lambda t: "addr:housenumber" in t)


def point(tags):
    return "highway" not in tags


def address(tags):
    return "addr:housenumber" in tags


def candidate(tags):
    return tags.get("highway") in ("pedestrian", "footway")


def boxes_over(osm, nx=3, ny=3, gap=0.25) -> dict:
    """Boxes over the middle of the extract's nodes with gaps between them and a rim
    left out, so that ways lie in several boxes, in none, and join ways of a box from
    outside."""
    xs = sorted(p[0] for p in osm.nodes.values())
    ys = sorted(p[1] for p in osm.nodes.values())
    x0, x1 = xs[len(xs) // 10], xs[-len(xs) // 10]
    y0, y1 = ys[len(ys) // 10], ys[-len(ys) // 10]
    w, h = (x1 - x0) / nx, (y1 - y0) / ny
    return {"T%d%d" % (i, j): (x0 + i * w, y0 + j * h, x0 + (i + 1 - gap) * w + (0.5 * w if i == 0 else 0),
                               y0 + (j + 1 - gap) * h)
            for i in range(nx) for j in range(ny)}


def same_part(test, got, want, key):
    test.assertEqual(list(got.ways.items()), list(want.ways.items()), key)
    test.assertEqual(list(got.relations.items()), list(want.relations.items()), key)
    test.assertEqual(list(got.node_tags.items()), list(want.node_tags.items()), key)
    test.assertEqual(list(got.nodes.items()), list(want.nodes.items()), key)


class CutTests(unittest.TestCase):
    path = MONACO
    chunk = 1                           # Monaco has few blocks: one a task

    def setUp(self):
        if not os.path.exists(self.path):
            self.skipTest("no extract %s" % self.path)
        self.tmp = tempfile.mkdtemp(prefix="ntg1-cut-test-")
        self.saved = osm_pbf.READ_CHUNK
        osm_pbf.READ_CHUNK = self.chunk

    def tearDown(self):
        osm_pbf.READ_CHUNK = self.saved
        shutil.rmtree(self.tmp, ignore_errors=True)

    def cut(self, boxes, name, workers):
        where = os.path.join(self.tmp, name)
        os.makedirs(where)
        files = {k: os.path.join(where, k + ".osm.pkl") for k in boxes}
        stats = osm_cut.cut(self.path, boxes, files, point=point, address=address, candidate=candidate,
                            addresses_file=os.path.join(where, "addresses"),
                            left_out_file=os.path.join(where, "left-out"), workers=workers, **SELECT)
        self.assertEqual(sorted(os.listdir(where)), sorted([k + ".osm.pkl" for k in boxes] + ["addresses", "left-out"]))
        return files, where, stats

    def test_the_parts_of_the_whole_extract_split(self):
        osm = osm_pbf.read_osm(self.path, **SELECT)
        boxes = boxes_over(osm)
        whole = osm_pbf.split(osm, boxes, joined=True)
        files, where, stats = self.cut(boxes, "serial", 1)
        self.assertEqual(stats["ways"], len(osm.ways))
        self.assertEqual(stats["nodes"], len(osm.nodes))
        kinds = set()
        for key in boxes:
            want = osm_cut.compact(whole[key], point)
            same_part(self, osm_pbf.load_part(files[key]), want, key)
            kinds |= {(bool(want.ways), bool(want.node_tags), bool(want.relations))}
        self.assertIn((True, True, True), kinds)
        self.assertGreater(stats["joined_ways"], 0)
        # the same joined ways as the reference: those of a part with no node in any box
        inside = {n for n, (lo, la) in osm.nodes.items()
                  if any(b[0] <= lo <= b[2] and b[1] <= la <= b[3] for b in boxes.values())}
        joined = {w for part in whole.values() for w, (_, refs) in part.ways.items() if not inside & set(refs)}
        self.assertEqual(stats["joined_ways"], len(joined))
        # what destination entry and the map read of the extract
        from ntg1.osm_house_numbers import _raw_addresses
        self.assertEqual([(xy, tags) for _, _, xy, tags in osm_cut.records(os.path.join(where, "addresses"))],
                         _raw_addresses(osm))
        self.assertEqual(list(osm_cut.records(os.path.join(where, "left-out"))),
                         [(w, tags, [osm.nodes[n] for n in refs if n in osm.nodes])
                          for w, (tags, refs) in osm.ways.items() if candidate(tags)])

    def test_destination_entry_reads_the_addresses_file(self):
        """``lit_update.entry_points_of`` on the file's records: ``entry_points`` of the extract."""
        from ntg1.lit_update import entry_points, entry_points_of
        osm = osm_pbf.read_osm(self.path, **SELECT)
        _, where, _ = self.cut(boxes_over(osm, 1, 1), "entry", 1)
        got = entry_points_of((xy, tags) for _, _, xy, tags in osm_cut.records(os.path.join(where, "addresses")))
        self.assertEqual(got, entry_points(osm))
        from ntg1.osm_house_numbers import address_points, place_points
        self.assertEqual(got, (address_points(osm, places=False), place_points(osm)))
        self.assertGreater(len(got[0]), 100)

    def test_in_processes_as_in_one(self):
        if not osm_pbf._can_fork():
            self.skipTest("no fork")
        osm = osm_pbf.read_osm(self.path, ways=SELECT["ways"])
        boxes = boxes_over(osm)
        one, where1, _ = self.cut(boxes, "one", 1)
        many, where3, _ = self.cut(boxes, "many", 3)
        for key in boxes:
            with open(one[key], "rb") as a, open(many[key], "rb") as b:
                self.assertEqual(a.read(), b.read(), key)
        for name in ("addresses", "left-out"):
            self.assertEqual(list(osm_cut.records(os.path.join(where1, name))),
                             list(osm_cut.records(os.path.join(where3, name))))

    def test_a_part_read_either_way(self):
        import pickle
        osm = osm_pbf.read_osm(self.path, ways=lambda t: "highway" in t)
        new, old = os.path.join(self.tmp, "new.osm.pkl"), os.path.join(self.tmp, "old.osm.pkl")
        osm_pbf.save_part(new, osm)
        with open(old, "wb") as f:
            pickle.dump(osm, f, protocol=pickle.HIGHEST_PROTOCOL)
        for name in (new, old):
            same_part(self, osm_pbf.load_part(name), osm, name)
        self.assertEqual(osm_pbf.part_size(old), os.path.getsize(old))
        self.assertEqual(osm_pbf.part_size(new), osm_pbf.PART_WEIGHT * os.path.getsize(old))
        self.assertLess(os.path.getsize(new), os.path.getsize(old))


class ReadersTests(unittest.TestCase):
    def test_as_many_readers_as_the_free_memory_holds(self):
        from ntg1 import osm_cut
        GB = 1 << 30
        self.assertEqual(osm_cut.readers_now(17, 100, available=18 * GB, reserve=4 * GB), 17)
        self.assertEqual(osm_cut.readers_now(17, 5, available=18 * GB, reserve=4 * GB), 5)
        # a 16 GB computer in Germany's later phases: 10 GB free less the 4.9 GB table
        self.assertEqual(osm_cut.readers_now(13, 100, available=int(5.1 * GB), reserve=2 * GB), 4)
        self.assertEqual(osm_cut.readers_now(13, 100, available=1 * GB, reserve=2 * GB), 1)
        self.assertGreaterEqual(osm_cut.readers_now(3, 100), 1)         # this computer's own numbers


@unittest.skipUnless(os.environ.get("NTG1_SLOW_TESTS"), "set NTG1_SLOW_TESTS=1 (a minute or two)")
class LuxembourgCutTests(CutTests):
    path = os.path.expanduser("~/.cache/ntg1/osm/luxembourg-latest.osm.pbf")
    chunk = 8


if __name__ == "__main__":
    unittest.main()
