"""A detailed tile from OSM (ntg1/osm_tile.py, ntg1/osm_xac.py) and the reference rebuilders
(ntg1/xac_refs.py)."""
from __future__ import annotations

import collections
import os
import unittest

from tests.support import require_iso

from ntg1 import osm_tile

OSM = os.path.expanduser("~/.cache/ntg1/osm/monaco-latest.osm.pbf")


class RuleTests(unittest.TestCase):
    def test_simplify_keeps_corners_and_junctions(self):
        pts = [(0, 0), (1000, 1), (2000, 0), (2000, 2000), (2001, 4000)]
        idx = osm_tile._simplify(pts, {1}, 2.0, osm_tile._metres(43.7))
        self.assertEqual(idx, [0, 1, 2, 4])

    def test_sides(self):
        s = osm_tile.Sides([(0, 0), (100, 0)], [(10000, 0)])
        self.assertTrue(s.inside((200, 50)))
        self.assertFalse(s.inside((9000, 0)))


class DiscTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        require_iso()
        from tests.support import disc
        cls.disc = disc()

    def section(self, member, name):
        m = next(x for x in self.disc.members if x.name == member)
        s = next(s for s in self.disc.inspect(m).sections if s.name == name)
        return s, self.disc.read(m.offset + s.offset, s.size)

    def test_rebuilders_keep_content(self):
        from ntg1 import xac_refs
        from ntg1.housenumbers import HouseNumberDecoder
        from ntg1.pois import PoiDecoder
        s, hn = self.section("ED722_MO00_1.xac", "HAUSNUMMERN")
        new = xac_refs.rebuild_house_numbers(hn, lambda n, g, c: c)

        def chains(section, sec):
            return {k: [(g.flags, g.chain) for g in v] for k, v in HouseNumberDecoder.decode(section, sec)["streets"].items()}
        self.assertEqual(chains(new, s), chains(hn, s))
        _, po = self.section("ED722_MO00_1.xac", "LOCAL POIS")
        new = xac_refs.rebuild_pois(po[20:], lambda i, k, b, o: (b, o))
        key = lambda p: (p["x"], p["y"], p["linkBlock"], p["linkOffset"])
        self.assertEqual([key(p) for p in PoiDecoder.decode(new)], [key(p) for p in PoiDecoder.decode(po[20:])])
        from ntg1.names import NameDecoder
        s, ze = self.section("ED722_MO00_1.xac", "ZE-NAMEN")
        m = next(x for x in self.disc.members if x.name == "ED722_MO00_1.xac")
        vo = [x.offset for x in self.disc.inspect(m).sections if x.name == "VEKTORBLOCK"]
        by = {}
        for link in NameDecoder.associations(ze[20:], s.offset, vo)["links"]:
            b = link["blockOrdinal"]
            by.setdefault(b, {}).setdefault(link["nameID"], []).append(link["linkOffset"] - vo[b])
        self.assertEqual(xac_refs.rebuild_names(ze[20:], by), ze[20:])

    @unittest.skipUnless(os.path.exists(OSM), "Monaco OSM extract not downloaded")
    def test_monaco_from_osm(self):
        from ntg1.geometry import GeometryDecoder
        from ntg1.osm_pbf import read_osm
        from ntg1 import higher_levels as hl, osm_xac as ox, xac_relayout as xr
        osm = read_osm(OSM, ways=lambda t: "highway" in t or "addr:housenumber" in t,
                       relations=lambda t: t.get("type") == "restriction",
                       node_tags=lambda t: "addr:housenumber" in t)
        report = {}
        new = ox.build(self.disc, "ED722_MO00", osm, ox.tile_sides(self.disc, "ED722_MO00"), report=report)
        self.assertEqual(len(report["blocks"]), 3)
        self.assertEqual(report["border_level1"], 53)
        v = xr.overlay(self.disc, new)
        members = {m.name: m for m in v.members}
        g = GeometryDecoder.decode(v, members["ED722_MO00_1.xac"])
        self.assertEqual((g.notes, len(g.edges)), ([], report["links"]))
        self.assertEqual(sum(1 for p in g.pois if p.get("linkRecordOffset")), len(g.pois))
        m2 = members["ED722_MO00_2.xac"]
        g2 = GeometryDecoder.decode(v, m2)
        self.assertEqual(g2.notes, [])
        from ntg1 import local_records as lr
        wide, short = lr.disc_records(g2)                  # routing records at level 2
        self.assertGreater(len(short), 10)     # chains (wide) need 5 links through plain nodes: rare
        sec = next(s for s in v.inspect(m2).sections if s.name == "LAYER 1 VERWEISE")
        vo = [s.offset for s in v.inspect(members["ED722_MO00_1.xac"]).sections if s.name == "VEKTORBLOCK"]
        index = hl.DetailedIndex(g, vo)
        paths = hl.read_references(v.read(m2.offset + sec.offset, sec.size))
        self.assertEqual(len(paths), report["level2_links"])
        for p in paths:
            index.expand_path(p)
        r = xr.resolved(v, "ED722_MO00", ["ED722_0.poi"])
        for key in ("border ED722_FR9E_1.xac", "border ED722_FR9E_2.xac"):
            self.assertTrue(all(nxy == xy for xy, _, nxy in r[key]), key)
        self.assertTrue(all(x[1] is not None for x in r["global ED722_0.poi"]))
        # house numbers: aliases kept, every reference on a road of its own street, OSM
        # numbers added
        from ntg1 import name_order
        m1 = members["ED722_MO00_1.xac"]
        ze = next(s for s in v.inspect(m1).sections if s.name == "ZE-NAMEN")
        recs = name_order.read_names(v.read(m1.offset + ze.offset, ze.size)[20:])
        self.assertEqual(len(recs), 286 + report["new_names"])
        self.assertEqual(name_order.order(recs), list(range(len(recs))))      # search order
        aliases = dict(r["house_aliases"])
        self.assertEqual(len(aliases), 2)
        for k, rec in aliases.items():
            self.assertEqual(recs[k - 1 - rec[1]].text, recs[k].text)
        self.assertEqual(report["neighbour_name_refs"], 1)                     # FR9E's MMI
        from ntg1.housenumbers import HouseNumberDecoder
        hn = HouseNumberDecoder.decode_item(v, m1, v.inspect(m1))
        names = {e.recordOffset: e.nameIDs for e in g.edges}
        refs = [(nid, ref["recordOffset"]) for nid, rows in hn["streets"].items() if nid not in aliases
                for row in rows for ref in row["links"]]
        self.assertGreater(len(refs), 1000)
        self.assertEqual([x for x in refs if x[0] not in names.get(x[1], ())], [])
        self.assertGreater(report["house_numbers_added"], 50)
        # turn restrictions: every one stored names the via node and the from and to ways of
        # an OSM relation
        from ntg1 import turn_restrictions as tr
        from ntg1.osm_tile import native
        ways_at = collections.defaultdict(set)
        for wid, (tags, refs) in osm.ways.items():
            for n in refs:
                if n in osm.nodes:
                    ways_at[native(*osm.nodes[n])].add(wid)
        rel_at = collections.defaultdict(list)
        for tags, mem in osm.relations.values():
            via = [m for t, m, role in mem if role == "via" and t == "node"]
            if via and via[0] in osm.nodes:
                rel_at[native(*osm.nodes[via[0]])].append(
                    (tags.get("restriction", ""), {m for t, m, role in mem if role == "from"},
                     {m for t, m, role in mem if role == "to"}))
        xy = lambda i: (g.points[i].x, g.points[i].y)
        edge = {e.recordOffset: e for e in g.edges}
        ways = lambda e: ways_at[xy(edge[e].from_)] & ways_at[xy(edge[e].to)]
        stored = tr.from_decoded(g)
        self.assertEqual(len(stored), report["turn_restrictions"])
        for node, f, t in stored:
            self.assertTrue(any(fr & ways(f) and (bool(to & ways(t)) == kind.startswith("no_"))
                                for kind, fr, to in rel_at[xy(node)]), (node, f, t))


if __name__ == "__main__":
    unittest.main()
