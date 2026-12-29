"""A tile's sides from the tiles' kept points (``osm_xac.tile_sides`` with ``side_points``, the
plain decode) against every tile decoded in full (``tile_sides_whole``); the border nodes from
the plain decode."""
from __future__ import annotations

import pickle
import unittest

from tests.support import disc, require_iso


def _state(sides) -> bytes:
    return pickle.dumps(sorted((k, repr(v)) for k, v in vars(sides).items() if k != "_hot"))


class KeptSidePointsTests(unittest.TestCase):
    TILES = ("ED722_MO00", "ED722_LU01")

    @classmethod
    def setUpClass(cls):
        require_iso()

    def test_the_same_sides_with_and_without_a_cache(self):
        from ntg1 import osm_xac as ox
        kept, made = {}, []

        def keep(name, make):
            if name not in kept:
                made.append(name)
                kept[name] = pickle.loads(pickle.dumps(make()))      # as from a file
            return kept[name]
        for t in self.TILES:
            whole = ox.tile_sides_whole(disc(), t)
            self.assertEqual(_state(ox.tile_sides(disc(), t)), _state(whole), t)
            self.assertEqual(_state(ox.tile_sides(disc(), t, kept=keep)), _state(whole), t)
        before = list(made)
        self.assertEqual(len(made), len(set(made)))
        for t in self.TILES:                        # a second time: nothing read again
            ox.tile_sides(disc(), t, kept=keep)
        self.assertEqual(made, before)
        self.assertTrue(all(n.endswith("-points") for n in made))

    def test_the_plain_decode_has_the_same_nodes_and_links(self):
        from ntg1.geometry import GeometryDecoder
        for t in self.TILES:
            m = next(m for m in disc().members if m.name == t + "_1.xac")
            full, plain = GeometryDecoder.decode(disc(), m), GeometryDecoder.decode(disc(), m, plain=True)
            self.assertEqual([(p.x, p.y, p.recordOffset) for p in plain.points],
                             [(p.x, p.y, p.recordOffset) for p in full.points])
            self.assertEqual([(e.from_, e.to, e.recordOffset) for e in plain.edges],
                             [(e.from_, e.to, e.recordOffset) for e in full.edges])
            self.assertEqual([(b.recordOffset, [s.is_empty for s in b.slots]) for b in plain.boundaryNodes],
                             [(b.recordOffset, [s.is_empty for s in b.slots]) for b in full.boundaryNodes])
            self.assertTrue(all(e.attributeDecoding is None for e in plain.edges))

    def test_the_border_nodes_are_the_same(self):
        from ntg1 import osm_xac as ox
        from ntg1.geometry import GeometryDecoder
        for t in self.TILES:
            m = next(m for m in disc().members if m.name == t + "_1.xac")
            self.assertEqual(ox.old_border_nodes(disc(), m.name),
                             ox.old_border_nodes(disc(), m.name, GeometryDecoder.decode(disc(), m)))


class NeighbourTests(unittest.TestCase):
    """Which tiles a tile's sides ask (``osm_xac.side_neighbours``): every tile whose roads can
    lie in the part of the extract the tile is built from."""

    class _Disc:
        def __init__(self, boxes):
            from collections import namedtuple
            from struct import pack
            member = namedtuple("member", "name offset")
            self.members = [member(n + "_1.xac", 200 * i) for i, n in enumerate(boxes)]
            self.data = b"".join((b"\0" * 84 + pack(">4i", *b)).ljust(200, b"\0") for b in boxes.values())

        def read(self, offset, size):
            return self.data[offset:offset + size]

    def test_a_tile_within_the_clip_margin_is_a_neighbour(self):
        from ntg1 import osm_xac as ox
        from ntg1.model import native
        x, y = native(ox.CLIP_MARGIN, ox.CLIP_MARGIN)
        self.assertEqual(ox.side_pad(), (x + ox.SIDE_PAD, y + ox.SIDE_PAD))
        # north Evia and Skopelos: two tiles 4.9 km apart, each within the other's part of the extract
        d = self._Disc({"A": (0, 0, 50000, 30000),
                        "NEAR": (1000, 30000 + 4900, 60000, 70000),          # 4.9 km to the north
                        "EDGE": (50000 + x + ox.SIDE_PAD, 0, 90000, 30000),  # just within, to the east
                        "FAR": (50000 + x + ox.SIDE_PAD + 1, 0, 90000, 30000),
                        "NORTH": (0, 30000 + y + ox.SIDE_PAD + 1, 50000, 90000)})
        self.assertEqual([m.name for m in ox.side_neighbours(d, "A")], ["NEAR_1.xac", "EDGE_1.xac"])
        self.assertEqual([m.name for m in ox.side_neighbours(d, "NEAR")], ["A_1.xac", "EDGE_1.xac", "FAR_1.xac", "NORTH_1.xac"])


class RoadFilterTests(unittest.TestCase):
    def test_the_roads_a_country_is_built_with(self):
        from ntg1 import osm_country as oc
        from ntg1.osm_tile import VEHICLE, minor_roads
        cases = [{"highway": k} for k in sorted(VEHICLE) + ["footway", "construction"]] + [
            {}, {"building": "yes"}, {"highway": "service", "service": "driveway"},
            {"highway": "service", "service": "parking_aisle"}, {"highway": "service", "service": "alley"},
            {"highway": "track", "tracktype": "grade1"}, {"highway": "track", "tracktype": "grade3"}]
        for tags in cases:
            self.assertEqual(bool(oc.roads(tags)),
                             bool(tags.get("highway") in VEHICLE - oc.LEFT_OUT or minor_roads(tags)), tags)


if __name__ == "__main__":
    unittest.main()
