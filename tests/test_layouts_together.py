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


class NumbersTests(unittest.TestCase):
    def test_extra_block_numbers_as_one_after_another(self):
        """``numbers_in_turn`` hands each tile the numbers the serial loop would: the
        first of what the tiles before it left, as many as it took of the whole list;
        the tile that stops the serial loop stops it."""
        rnd = random.Random(7)
        for trial in range(300):
            tiles = ["T%02d" % i for i in range(rnd.randrange(1, 12))]
            spare = rnd.sample(range(100, 400), rnd.randrange(0, 14))
            counts = {t: rnd.choice((0, 0, 0, 1, 2, 5)) for t in tiles}
            if trial % 7 == 0:
                counts[rnd.choice(tiles)] = 99          # too much data whatever it is given
            # one after another: the first counts[t] of what is left, or the build stops
            left, want, stops = list(spare), {}, None
            for t in tiles:
                if counts[t] > len(left):
                    stops = t
                    break
                want[t], left = left[:counts[t]], left[counts[t]:]
            # at the same time: each is given all of them
            took = {t: None if counts[t] > len(spare) else spare[:counts[t]] for t in tiles}
            got, stopped = ox.numbers_in_turn(tiles, spare, took)
            self.assertEqual(stopped, stops, (trial, counts, spare))
            if stops is None:
                self.assertEqual(got, want)
            else:
                self.assertEqual(got, {t: want[t] for t in tiles[:tiles.index(stops)]})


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

    def test_numbers_exchanged_are_the_numbers_given(self):
        """A tile that takes extra blocks, laid out with one list of spare numbers and
        its numbers exchanged for those of another list (``with_numbers``), is the tile
        laid out with the other list: its members, what it gives the members of others,
        its report."""
        from unittest import mock
        from ntg1 import xac_tile
        t = "ED722_MO00"
        sides = ox.tile_sides(self.disc, t)

        def lay_out(numbers):
            rep = {}
            with mock.patch.object(xac_tile, "BLOCK_BYTES", 12000):       # small blocks: Monaco needs six
                own, state = ox.build(self.disc, t, self.osm, sides, report=rep, spare=numbers, own_only=True)
            return own, state, rep
        first = lay_out(self.spare)
        took = [i for ids in first[2]["extra_blocks"].values() for i in ids]
        self.assertGreaterEqual(len(took), 2)
        self.assertEqual(took, self.spare[:len(took)])
        other = self.spare[5:6] + self.spare[40:]           # not in a row, and one of them a number the first took
        second = lay_out(other)
        self.assertNotEqual(second[0], first[0])
        got = ox.with_numbers(pickle.loads(pickle.dumps(first)), dict(zip(took, other)))
        self.assertEqual(got[2]["blocks_added"], other[:len(took)])
        self.assertEqual(sorted(got[0]), sorted(second[0]))
        self.assertEqual([n for n in got[0] if got[0][n] != second[0][n]], [])
        self.assertEqual(sorted(got[1]), sorted(second[1]))
        self.assertEqual([k for k in got[1] if got[1][k] != second[1][k]], [])
        self.assertEqual(got[2], second[2])
        self.assertIs(ox.with_numbers(first, {}), first)            # nothing to exchange

    def test_one_tile(self):
        """Laid out from the disc and put together alone, a tile is the tile ``build``
        gives: its own members, the neighbour's, the global POIs, the tile table."""
        got = self.compare(["ED722_MO00"])
        for name in ("ED722_MO00_1.xac", "ED722_MO00_2.xac", "ED722_FR9E_1.xac", "ED722_0.poi", "ED722.xah"):
            self.assertIn(name, got)

    def test_its_own_old_member_among_those_that_name_it(self):
        """The scan for the members that name a tile's blocks can find the tile's own
        level 2 as it was (an unused slot left at zero, and the tile that holds block 0:
        a piece of Germany's first tile). One after another nothing in it changes and
        the new member stays; put together likewise."""
        t = "ED722_MO00"
        own, state, rep = pickle.loads(pickle.dumps(self.own(t)))
        self.assertNotIn(t + "_2.xac", state["neighbours"])
        state["neighbours"] = state["neighbours"] + [t + "_2.xac"]
        want, _ = self.one_after_another([t])
        got = ox._merge_layouts(self.disc, [t], {t: (own, state, rep)})
        self.assertEqual(sorted(got), sorted(want))
        self.assertEqual([n for n in want if got[n] != want[n]], [])

    @unittest.skipUnless(SLOW, "set NTG1_SLOW_TESTS=1 (about eight minutes)")
    def test_two_neighbours_in_either_order(self):
        """Two tiles that share old border nodes and street links: the one laid out
        second reads its old members as the first left them. Put together from layouts
        of the disc as it was, both orders give what one after another gives."""
        for order in (["ED722_MO00", "ED722_FR9E"], ["ED722_FR9E", "ED722_MO00"]):
            self.compare(order)


if __name__ == "__main__":
    unittest.main()
