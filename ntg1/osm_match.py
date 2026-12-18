"""Match XAC links to OpenStreetMap ways (ROADMAP M4/M5).

    python3 -m ntg1 osm-match ISO OSM.pbf TILE [TILE ...]   # report: bit rates per OSM road class, one-way check

For each link of a detailed tile: three points along it (20, 50, 80 %) are
snapped to the nearest OSM highway segment within ``max_distance`` metres;
the link matches a way when at least two points land on it and the link is
parallel to it (|cos| >= 0.85). The result records whether the link is stored
in the way's direction. On Monaco and Luxembourg 86,703 of 101,000 links
match, and 92 % of matches where both sides are named agree on the name.
"""
from __future__ import annotations

import collections
import math

from .geometry import GeometryDecoder

M_LAT=111320.0
class _Grid:
    """``build_index``'s index: each segment once (``segs``), and its number under the
    cells its box touches. ``get(cell)`` gives the segments of the nine cells around
    ``cell`` in the order they were added: what the index held under ``cell`` when each
    segment was filed under every cell around its box (``build_index_wide``)."""

    def __init__(self):
        self.cells = {}                 # (cx, cy) -> array of segment numbers, rising
        self.segs = []                  # number -> (way, its segment, a, b)

    def get(self, key, default=()):
        cx, cy = key
        cells = self.cells
        found = [c for c in (cells.get((x, y)) for x in (cx - 1, cx, cx + 1) for y in (cy - 1, cy, cy + 1)) if c]
        if not found:
            return default
        segs = self.segs
        if len(found) == 1:
            return [segs[n] for n in found[0]]
        return [segs[n] for n in sorted(set().union(*found))]


def build_index(osm, cell=0.0005):
    """Grid index (cells of ``cell`` degrees) of the segments of the ways with a
    ``highway`` tag, for ``near``: ``get((cx, cy), ())`` gives the segments whose box
    comes within a cell of that cell, in the ways' order.

    (Until Dec 18 a dict with each segment under every cell around its box, nine or
    more: 3 GB and 50 of the 74 seconds of a large Polish tile's input,
    ``build_index_wide``. This one holds a segment once and looks into nine cells.)"""
    from array import array
    grid = _Grid()
    cells, segs = grid.cells, grid.segs
    for wid, (tags, refs) in osm.ways.items():
        if "highway" not in tags:
            continue
        for i in range(len(refs) - 1):
            a = osm.nodes.get(refs[i])
            b = osm.nodes.get(refs[i + 1])
            if not a or not b:
                continue
            x0, x1 = sorted((a[0], b[0]))
            y0, y1 = sorted((a[1], b[1]))
            number = len(segs)
            segs.append((wid, i, a, b))
            for cx in range(int(x0 / cell), int(x1 / cell) + 1):
                for cy in range(int(y0 / cell), int(y1 / cell) + 1):
                    c = cells.get((cx, cy))
                    if c is None:
                        c = cells[(cx, cy)] = array("I")
                    c.append(number)
    return grid, cell


def build_index_wide(osm, cell=0.0005):
    """Grid index (cells of ``cell`` degrees) of the segments of the ways with a
    ``highway`` tag. (Until Dec 14 every way of ``osm`` was in it, the outlines of
    buildings with an address too: a link beside a house was matched to the house and
    then not used, 3 % of Luxembourg's links, and the outlines were most of the index.)

    The index as a dict with each segment under every cell around its box, as it was
    until Dec 18: the tests' reference for ``build_index``."""
    idx=collections.defaultdict(list)
    for wid,(tags,refs) in osm.ways.items():
        if "highway" not in tags: continue
        for i in range(len(refs)-1):
            a=osm.nodes.get(refs[i]); b=osm.nodes.get(refs[i+1])
            if not a or not b: continue
            x0,x1=sorted((a[0],b[0])); y0,y1=sorted((a[1],b[1]))
            for cx in range(int(x0/cell)-1,int(x1/cell)+2):
                for cy in range(int(y0/cell)-1,int(y1/cell)+2):
                    idx[(cx,cy)].append((wid,i,a,b))
    return idx,cell
def near(idx,cell,p,coslat):
    best=None
    for seg in idx.get((int(p[0]/cell),int(p[1]/cell)),()):
        wid,i,a,b=seg
        ax,ay=(a[0]-p[0])*coslat*M_LAT,(a[1]-p[1])*M_LAT
        bx,by=(b[0]-p[0])*coslat*M_LAT,(b[1]-p[1])*M_LAT
        dx,dy=bx-ax,by-ay; L=dx*dx+dy*dy
        t=0 if L==0 else max(0,min(1,-(ax*dx+ay*dy)/L))
        qx,qy=ax+t*dx,ay+t*dy; dd=math.hypot(qx,qy)
        if best is None or dd<best[0]: best=(dd,wid,i,(dx,dy))
    return best
def match_tile(disc, member, osm, idx, cell, maxd=12.0):
    """Matched links of one detailed tile: dicts with edge, length (m), way id, tags, same_dir."""
    t=next(m for m in disc.members if m.name==member)
    g=GeometryDecoder.decode(disc,t)
    pts=[(p.x/72000.0, p.y*0.000009) for p in g.points]
    out=[]
    for e in g.edges:
        if e.attributeDecoding is None: continue
        a,b=pts[e.from_],pts[e.to]
        coslat=math.cos(math.radians((a[1]+b[1])/2))
        ex,ey=(b[0]-a[0])*coslat*M_LAT,(b[1]-a[1])*M_LAT
        length=math.hypot(ex,ey)
        if length<3: continue
        votes=collections.Counter(); dirs=[]
        for f in (0.2,0.5,0.8):
            p=(a[0]+f*(b[0]-a[0]), a[1]+f*(b[1]-a[1]))
            r=near(idx,cell,p,coslat)
            if r and r[0]<=maxd:
                votes[r[1]]+=1
                dx,dy=r[3]; c=(ex*dx+ey*dy)/(length*math.hypot(dx,dy)+1e-9)
                dirs.append((r[1],c))
        if not votes: continue
        wid,n=votes.most_common(1)[0]
        if n<2: continue
        cs=[c for w,c in dirs if w==wid]
        c=sum(cs)/len(cs)
        if abs(c)<0.85: continue
        out.append(dict(tile=member, edge=e, length=length, way=wid, tags=osm.ways[wid][0], same_dir=c>0))
    return out, g


def report(disc, osm, tiles) -> str:
    """Bit rates of the expanded attribute word per OSM road class, and the one-way check."""
    from .link_attributes import osm_direction
    idx, cell = build_index(osm)
    rows = []
    for t in tiles:
        rows += match_tile(disc, t, osm, idx, cell)[0]
    by = collections.defaultdict(list)
    for r in rows:
        by[r["tags"]["highway"]].append(r["edge"].attributeDecoding["expandedDictionaryWord"])
    out = [f"{len(rows)} links matched", "class            n  " + " ".join(f"{b:>3d}" for b in range(31, -1, -1))]
    for h, ws in sorted(by.items(), key=lambda kv: -len(kv[1])):
        if len(ws) >= 20:
            out.append(f"{h:15s}{len(ws):6d} " + " ".join(f"{round(100 * sum((w >> b) & 1 for w in ws) / len(ws)):3d}"
                                                         for b in range(31, -1, -1)))
    tab = collections.Counter()
    for r in rows:
        w = r["edge"].attributeDecoding["expandedDictionaryWord"]
        want = osm_direction(r["tags"], r["same_dir"])
        got = {(0, 0): "both", (1, 0): "forward", (0, 1): "backward", (1, 1): "closed"}[((w >> 3) & 1, (w >> 4) & 1)]
        tab[(want, got)] += 1
    out.append("one-way (OSM -> XAC bits 3/4): " + ", ".join(f"{a}->{b}: {n}" for (a, b), n in sorted(tab.items())))
    return "\n".join(out)
