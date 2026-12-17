"""Tiles laid out at the same time (``osm_xac.build(..., own_only=True)`` in workers,
``osm_xac._merge_layouts``) give what laying them out one after another gives: the serial
loop of ``build_group`` is the reference (docs/PERFORMANCE.md, "Tiles laid out at the same
time")."""
import copy
import os
import pickle
import random
import unittest
from types import SimpleNamespace

from ntg1 import osm_xac as ox, xac_relayout as xr
from tests.support import disc, require_iso

OSM = os.path.expanduser("~/.cache/ntg1/osm/monaco-latest.osm.pbf")
SLOW = bool(os.environ.get("NTG1_SLOW_TESTS"))         # the pair of tiles takes about eight minutes


def serial(tiles, given, counts, limit=34):
    """The numbers each tile takes one after another: the first ``counts[t]`` of what the
    tiles before it left; None from the first tile that would need more than there are."""
    left, took = list(given), {}
    for i, t in enumerate(tiles):
        if counts[t] > len(left):
            return took, t
        took[t] = left[:counts[t]]
        left = left[counts[t]:]
    return took, None


class NumbersTests(unittest.TestCase):
    def test_extra_block_numbers_as_one_after_another(self):
        """Rounds of ``numbers_due`` end with every tile holding the numbers the serial
        loop would have handed it, whatever the tiles take; the tile that stops the
        serial loop stops the rounds."""
        rnd = random.Random(7)
        for trial in range(300):
            tiles = ["T%02d" % i for i in range(rnd.randrange(1, 12))]
            spare = rnd.sample(range(100, 400), rnd.randrange(0, 14))
            counts = {t: rnd.choice((0, 0, 0, 1, 2, 5)) for t in tiles}
            want, stops = serial(tiles, spare, counts)
            given = {t: list(spare) for t in tiles}

            def lay_out(t):             # as build does: the first of what it is given, or too much data
                return None if counts[t] > len(given[t]) else given[t][:counts[t]]
            took = {t: lay_out(t) for t in tiles}
            for rounds in range(20):
                due, stopped = ox.numbers_due(tiles, spare, given, took)
                if stopped is not None or not due:
                    break
                given.update(due)
                for t in due:
                    took[t] = lay_out(t)
            self.assertLess(rounds, 12)
            self.assertEqual(stopped, stops, (trial, counts, spare))
            if stops is None:
                self.assertEqual(took, want)
                self.assertLessEqual(rounds, 1)         # one more round at most when the counts do not change

    def test_a_count_that_changes_with_what_is_given(self):
        """A tile whose need shrinks when it is given fewer numbers (the room for extra
        blocks is part of how the bands are cut): the rounds still end as the serial
        loop does."""
        tiles, spare = ["A", "B", "C"], [7, 8, 9, 10]

        def count(t, numbers):          # B takes all it is given, up to 3
            return {"A": 2, "B": min(3, len(numbers)), "C": 1}[t]
        left, want = list(spare), {}
        for t in tiles:
            want[t] = left[:count(t, left)]
            left = left[len(want[t]):]
        given = {t: list(spare) for t in tiles}
        took = {t: given[t][:count(t, given[t])] for t in tiles}
        for _ in range(6):
            due, stopped = ox.numbers_due(tiles, spare, given, took)
            self.assertIsNone(stopped)
            if not due:
                break
            given.update(due)
            took.update({t: given[t][:count(t, given[t])] for t in due})
        self.assertEqual(took, want)


class LiveTests(unittest.TestCase):
    def test_changes_one_at_a_time_read_as_the_overlay_of_them(self):
        """``Live`` after a row of ``put`` reads like ``overlay`` of the members as they
        stand: each member's size and bytes, the others untouched, also a member put twice."""
        from ntg1.core import Disc
        rnd = random.Random(3)
        blobs = {"m%d" % i: bytes(rnd.randrange(256) for _ in range(rnd.randrange(1, 400))) for i in range(12)}
        image, members = b"", []
        for name, data in blobs.items():
            members.append(SimpleNamespace(name=name, offset=len(image) + 16, size=len(data)))
            image += b"\0" * 16 + data
        base = Disc.__new__(Disc)
        base.size, base.members = len(image), members
        base.read = lambda start, count: image[start:start + count]
        base.missing = lambda start, length: 0
        live, now = xr.Live(base), {}
        for step in range(40):
            name = rnd.choice(sorted(blobs))
            now[name] = bytes(rnd.randrange(256) for _ in range(rnd.randrange(1, 600)))
            live.put(name, now[name])
            view = xr.overlay(base, now)
            for a, b in zip(live.view.members, view.members):
                self.assertEqual((a.name, a.size), (b.name, b.size))
                self.assertEqual(live.view.read(a.offset, a.size), view.read(b.offset, b.size))
                part = max(0, min(7, a.size - 3))
                self.assertEqual(live.view.read(a.offset + 3, part), view.read(b.offset + 3, part))
            self.assertEqual(live.member(name).size, len(now[name]))
        self.assertEqual([m.size for m in base.members], [len(d) for d in blobs.values()])     # the disc itself as it was
        # a view of the view puts its bytes behind
        again = xr.overlay(live.view, {"m0": b"last"})
        self.assertEqual(again.read(again.members[0].offset, 4), b"last")
        m1 = live.member("m1")
        self.assertEqual(again.read(m1.offset, m1.size), now.get("m1", blobs["m1"]))


@unittest.skipUnless(os.path.exists(OSM), "Monaco OSM extract not downloaded")
class MergeTests(unittest.TestCase):
    """Monaco's tile and the French tile around it, from the Monaco extract."""

    @classmethod
    def setUpClass(cls):
        require_iso()
        from ntg1.osm_pbf import read_osm
        from ntg1 import subset as ss
        cls.disc = disc()
        cls.osm = read_osm(OSM, ways=lambda t: "highway" in t or "addr:housenumber" in t,
                           relations=lambda t: t.get("type") == "restriction",
                           node_tags=lambda t: "addr:housenumber" in t)
        cls.spare = ss.spare_blocks(ss.tile_table(cls.disc))
        cls.sides, cls.laid = {}, {}

    def own(self, t):
        if t not in self.laid:
            self.sides[t] = ox.tile_sides(self.disc, t)
            rep = {}
            own, state = ox.build(self.disc, t, self.osm, self.sides[t], report=rep, spare=self.spare, own_only=True)
            self.laid[t] = pickle.dumps((own, state, rep))      # the merge changes what it is given
        return pickle.loads(self.laid[t])

    def one_after_another(self, order):
        out, reports, left = {}, {}, list(self.spare)
        for t in order:
            reports[t] = {}
            out.update(ox.build(xr.overlay(self.disc, out) if out else self.disc, t, self.osm, self.sides[t],
                                report=reports[t], spare=left))
            used = {i for ids in reports[t]["extra_blocks"].values() for i in ids}
            left = [i for i in left if i not in used]
        return out, reports

    def compare(self, order):
        laid = {t: self.own(t) for t in order}
        want, reports = self.one_after_another(order)
        done = []
        got = ox._merge_layouts(self.disc, order, laid, done=done.append)
        self.assertEqual(done, order)
        self.assertEqual(sorted(got), sorted(want))
        self.assertEqual([n for n in want if got[n] != want[n]], [])
        for t in order:
            self.assertEqual(laid[t][2], reports[t])
        return got

    def test_one_tile(self):
        """Laid out from the disc and put together alone, a tile is the tile ``build``
        gives: its own members, the neighbour's, the global POIs, the tile table."""
        got = self.compare(["ED722_MO00"])
        for name in ("ED722_MO00_1.xac", "ED722_MO00_2.xac", "ED722_FR9E_1.xac", "ED722_0.poi", "ED722.xah"):
            self.assertIn(name, got)

    @unittest.skipUnless(SLOW, "set NTG1_SLOW_TESTS=1 (about eight minutes)")
    def test_two_neighbours_in_either_order(self):
        """Two tiles that share old border nodes and street links: the one laid out
        second reads its old members as the first left them. Put together from layouts
        of the disc as it was, both orders give what one after another gives."""
        for order in (["ED722_MO00", "ED722_FR9E"], ["ED722_FR9E", "ED722_MO00"]):
            self.compare(order)


if __name__ == "__main__":
    unittest.main()
