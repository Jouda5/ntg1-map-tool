"""Minimal OpenStreetMap PBF reader (standard library only; ROADMAP M4/M5).

Reads the ``.osm.pbf`` format (https://wiki.openstreetmap.org/wiki/PBF_Format):
a sequence of ``[u32 length][BlobHeader][Blob]``, blobs zlib-compressed
``PrimitiveBlock`` protobuf messages with a string table, dense or plain
nodes, ways and relations. Enough for importing roads and addresses; not a
general protobuf library.

    from ntg1.osm_pbf import read_osm
    data = read_osm("monaco-latest.osm.pbf", ways=lambda tags: "highway" in tags)
    data.nodes[node_id] -> (lon, lat); data.ways[way_id] -> (tags, [node ids])

Only nodes referenced by the selected ways are kept (plus tagged nodes if
``node_tags`` selects them), so country extracts fit in memory.
"""
from __future__ import annotations

import collections
import math
import os
import struct
import zlib
from dataclasses import dataclass, field
from typing import Callable, Iterator, Optional


class PbfError(ValueError):
    pass


def _varint(b: bytes, p: int) -> tuple[int, int]:
    v = shift = 0
    while True:
        c = b[p]
        p += 1
        v |= (c & 0x7F) << shift
        if c < 0x80:
            return v, p
        shift += 7


def _fields(b: bytes) -> Iterator[tuple[int, int, object]]:
    """(field number, wire type, value) of a protobuf message; length-delimited values as memoryview."""
    p, n = 0, len(b)
    mv = memoryview(b)
    while p < n:
        key, p = _varint(b, p)
        num, wt = key >> 3, key & 7
        if wt == 0:
            v, p = _varint(b, p)
        elif wt == 2:
            ln, p = _varint(b, p)
            v = mv[p:p + ln]
            p += ln
        elif wt == 1:
            v = b[p:p + 8]
            p += 8
        elif wt == 5:
            v = b[p:p + 4]
            p += 4
        else:
            raise PbfError(f"unsupported wire type {wt}")
        yield num, wt, v


def _packed(b) -> list[int]:
    b = bytes(b)
    out, p, n = [], 0, len(b)
    while p < n:
        v = shift = 0
        while True:
            c = b[p]
            p += 1
            v |= (c & 0x7F) << shift
            if c < 0x80:
                break
            shift += 7
        out.append(v)
    return out


def _zz(v: int) -> int:
    return (v >> 1) ^ -(v & 1)


def _delta_zz(values: list[int]) -> list[int]:
    out, acc = [], 0
    for v in values:
        acc += (v >> 1) ^ -(v & 1)
        out.append(acc)
    return out


# progress of ``read_osm``: called with the fraction of the reading done (both passes)
READ_PROGRESS = None


def _blob_data(blob: bytes) -> bytes:
    raw = zdata = None
    for num, _, v in _fields(blob):
        if num == 1:
            raw = bytes(v)
        elif num == 3:
            zdata = bytes(v)
    data = raw if raw is not None else zlib.decompress(zdata) if zdata is not None else None
    if data is None:
        raise PbfError("blob compression not supported (only raw and zlib)")
    return data


def _blobs(f) -> Iterator[tuple[str, int, int]]:
    """(type, offset, size) of each blob, reading only the headers."""
    while True:
        head = f.read(4)
        if not head:
            return
        (hlen,) = struct.unpack(">I", head)
        btype, dsize = "", 0
        for num, _, v in _fields(f.read(hlen)):
            if num == 1:
                btype = bytes(v).decode()
            elif num == 3:
                dsize = v
        at = f.tell()
        yield btype, at, dsize
        f.seek(at + dsize)


def header(path: str) -> dict:
    """The file's ``OSMHeader``: ``program`` (writingprogram), ``source``, ``timestamp``
    (osmosis_replication_timestamp, Unix seconds: the data's date in a Geofabrik
    extract), ``base_url`` (its replication URL); the fields the file has."""
    with open(path, "rb") as f:
        for btype, at, dsize in _blobs(f):
            if btype != "OSMHeader":
                return {}                   # the header is the first blob or missing
            f.seek(at)
            out = {}
            for num, _, v in _fields(_blob_data(f.read(dsize))):
                if num == 16:
                    out["program"] = bytes(v).decode("utf-8", "replace")
                elif num == 17:
                    out["source"] = bytes(v).decode("utf-8", "replace")
                elif num == 32:
                    out["timestamp"] = v - (1 << 64) if v >= 1 << 63 else v
                elif num == 34:
                    out["base_url"] = bytes(v).decode("utf-8", "replace")
            return out
    return {}


def blocks(path: str, _report=None) -> Iterator[bytes]:
    """Decompressed ``OSMData`` blobs (PrimitiveBlock bytes). ``_report(bytes read, file
    size)`` after each blob."""
    size = os.path.getsize(path) if _report else 0
    with open(path, "rb") as f:
        while True:
            if _report:
                _report(f.tell(), size)
            head = f.read(4)
            if not head:
                return
            (hlen,) = struct.unpack(">I", head)
            btype, dsize = "", 0
            for num, _, v in _fields(f.read(hlen)):
                if num == 1:
                    btype = bytes(v).decode()
                elif num == 3:
                    dsize = v
            data = _blob_data(f.read(dsize))
            if btype == "OSMData":
                yield data


@dataclass
class OsmData:
    nodes: dict = field(default_factory=dict)        # id -> (lon, lat)
    node_tags: dict = field(default_factory=dict)    # id -> tags, for selected tagged nodes
    ways: dict = field(default_factory=dict)         # id -> (tags, [node ids])
    relations: dict = field(default_factory=dict)    # id -> (tags, [(type, ref, role)])


def _parse_block(data: bytes, want_nodes: Optional[set], node_tags, ways, relations, out: OsmData,
                 box: Optional[tuple] = None, way_ids: Optional[set] = None) -> None:
    strings: list[str] = []
    gran, lat_off, lon_off = 100, 0, 0
    groups = []
    for num, _, v in _fields(data):
        if num == 1:
            strings = [bytes(s).decode("utf-8", "replace") for n2, _, s in _fields(bytes(v)) if n2 == 1]
        elif num == 2:
            groups.append(bytes(v))
        elif num == 17:
            gran = v
        elif num == 19:
            lat_off = v
        elif num == 20:
            lon_off = v
    for g in groups:
        for num, _, v in _fields(g):
            if num == 2 and (want_nodes is not None or node_tags is not None or box is not None):     # DenseNodes
                ids = lats = lons = kv = None
                for n2, _, v2 in _fields(bytes(v)):
                    if n2 == 1:
                        ids = _delta_zz(_packed(v2))
                    elif n2 == 8:
                        lats = _delta_zz(_packed(v2))
                    elif n2 == 9:
                        lons = _delta_zz(_packed(v2))
                    elif n2 == 10:
                        kv = _packed(v2)
                k = 0
                for i, nid in enumerate(ids or []):
                    tags = None
                    if kv is not None:
                        while k < len(kv) and kv[k] != 0:
                            if node_tags is not None:
                                tags = tags or {}
                                tags[strings[kv[k]]] = strings[kv[k + 1]]
                            k += 2
                        k += 1
                    keep = want_nodes is not None and nid in want_nodes
                    if box is not None:
                        lon, lat = 1e-9 * (lon_off + gran * lons[i]), 1e-9 * (lat_off + gran * lats[i])
                        inside = box[0] <= lon <= box[2] and box[1] <= lat <= box[3]
                        keep = keep or inside
                        if inside and tags and node_tags is not None and node_tags(tags):
                            out.node_tags[nid] = tags
                    elif tags and node_tags is not None and node_tags(tags):
                        out.node_tags[nid] = tags
                        keep = True
                    if keep:
                        out.nodes[nid] = (1e-9 * (lon_off + gran * lons[i]), 1e-9 * (lat_off + gran * lats[i]))
            elif num == 1 and (want_nodes is not None or node_tags is not None or box is not None):   # plain Node
                nid = lat = lon = 0
                keys = vals = []
                for n2, _, v2 in _fields(bytes(v)):
                    if n2 == 1:
                        nid = _zz(v2)
                    elif n2 == 2:
                        keys = _packed(v2)
                    elif n2 == 3:
                        vals = _packed(v2)
                    elif n2 == 8:
                        lat = _zz(v2)
                    elif n2 == 9:
                        lon = _zz(v2)
                tags = {strings[a]: strings[b] for a, b in zip(keys, vals)}
                keep = want_nodes is not None and nid in want_nodes
                if box is not None:
                    lo, la = 1e-9 * (lon_off + gran * lon), 1e-9 * (lat_off + gran * lat)
                    inside = box[0] <= lo <= box[2] and box[1] <= la <= box[3]
                    keep = keep or inside
                    if inside and tags and node_tags is not None and node_tags(tags):
                        out.node_tags[nid] = tags
                elif tags and node_tags is not None and node_tags(tags):
                    out.node_tags[nid] = tags
                    keep = True
                if keep:
                    out.nodes[nid] = (1e-9 * (lon_off + gran * lon), 1e-9 * (lat_off + gran * lat))
            elif num == 3 and ways is not None:                                      # Way
                wid, keys, vals, refs = 0, [], [], []
                for n2, _, v2 in _fields(bytes(v)):
                    if n2 == 1:
                        wid = v2
                    elif n2 == 2:
                        keys = _packed(v2)
                    elif n2 == 3:
                        vals = _packed(v2)
                    elif n2 == 8:
                        refs = _delta_zz(_packed(v2))
                tags = {strings[a]: strings[b] for a, b in zip(keys, vals)}
                if ways(tags) or (way_ids is not None and wid in way_ids):
                    out.ways[wid] = (tags, refs)
            elif num == 4 and relations is not None:                                 # Relation
                rid, keys, vals, roles, mems, types = 0, [], [], [], [], []
                for n2, _, v2 in _fields(bytes(v)):
                    if n2 == 1:
                        rid = v2
                    elif n2 == 2:
                        keys = _packed(v2)
                    elif n2 == 3:
                        vals = _packed(v2)
                    elif n2 == 8:
                        roles = _packed(v2)
                    elif n2 == 9:
                        mems = _delta_zz(_packed(v2))
                    elif n2 == 10:
                        types = _packed(v2)
                tags = {strings[a]: strings[b] for a, b in zip(keys, vals)}
                if relations(tags):
                    kinds = ("node", "way", "relation")
                    out.relations[rid] = (tags, [(kinds[t], m, strings[r]) for t, m, r in zip(types, mems, roles)])


def read_osm(path: str, ways: Optional[Callable[[dict], bool]] = None,
             relations: Optional[Callable[[dict], bool]] = None,
             node_tags: Optional[Callable[[dict], bool]] = None, workers: int = 1,
             way_ids: Optional[set] = None) -> OsmData:
    """Selected ways (and relations, tagged nodes) with the coordinates of their nodes.

    Two passes: ways and relations first, then the nodes they need (left out when no
    node is needed). ``way_ids``: ways also taken by id, whatever their tags (with
    ``ways``). ``workers`` > 1: the blocks of each pass are decoded in that many forked
    processes (where there is ``fork``), with the same result in the same order."""
    out = OsmData()
    hook = READ_PROGRESS
    first = ways is not None or relations is not None
    if workers > 1 and _can_fork():
        return _read_osm_parallel(path, ways, relations, node_tags, workers, hook, first, way_ids)
    if first:
        report = (lambda at, size: hook(0.5 * at / max(size, 1))) if hook else None
        for data in blocks(path, report):
            _parse_block(data, None, None, ways, relations, out, way_ids=way_ids)
    want = {n for _, refs in out.ways.values() for n in refs}
    want |= {m for _, members in out.relations.values() for t, m, _ in members if t == "node"}
    if first and not want and node_tags is None:
        if hook:
            hook(1.0)
        return out
    report = (lambda at, size: hook((0.5 if first else 0.0) + (0.5 if first else 1.0) * at / max(size, 1))) if hook else None
    for data in blocks(path, report):
        _parse_block(data, want, node_tags, None, None, out)
    if hook:
        hook(1.0)
    return out


def _can_fork() -> bool:
    import multiprocessing
    return "fork" in multiprocessing.get_all_start_methods()


# what the forked readers of ``_read_osm_parallel`` work on (inherited, not pickled)
_PASS: dict = {}
# blobs a reader decodes per task, in file order (about 8,000 objects a blob)
READ_CHUNK = 8


def _read_chunk(spans: list) -> OsmData:
    part = OsmData()
    j = _PASS
    with open(j["path"], "rb") as f:
        for at, size in spans:
            f.seek(at)
            _parse_block(_blob_data(f.read(size)), j["want"], j["node_tags"], j["ways"], j["relations"], part,
                         way_ids=j.get("way_ids"))
    return part


def _read_osm_parallel(path, ways, relations, node_tags, workers, hook, first, way_ids=None) -> OsmData:
    """``read_osm`` with each pass's blobs decoded in forked processes. Each process
    takes runs of consecutive blobs and the parts are joined in file order, so every
    dictionary gets the same entries in the same order as when read in one process."""
    import gc
    import multiprocessing
    with open(path, "rb") as f:
        spans = [(at, size) for btype, at, size in _blobs(f) if btype == "OSMData"]
    chunks = [spans[i:i + READ_CHUNK] for i in range(0, len(spans), READ_CHUNK)]
    out = OsmData()
    ctx = multiprocessing.get_context("fork")

    def run(start, share, **job):
        _PASS.clear()
        _PASS.update(path=path, **job)
        gc.collect()
        gc.freeze()                     # the readers do not copy the parent's objects to scan them
        try:
            with ctx.Pool(min(workers, len(chunks)) or 1) as pool:
                for i, part in enumerate(pool.imap(_read_chunk, chunks)):
                    out.nodes.update(part.nodes)
                    out.node_tags.update(part.node_tags)
                    out.ways.update(part.ways)
                    out.relations.update(part.relations)
                    if hook:
                        hook(start + share * (i + 1) / len(chunks))
        finally:
            gc.unfreeze()
            _PASS.clear()
    if first:
        run(0.0, 0.5, want=None, node_tags=None, ways=ways, relations=relations, way_ids=way_ids)
    want = {n for _, refs in out.ways.values() for n in refs}
    want |= {m for _, members in out.relations.values() for t, m, _ in members if t == "node"}
    if first and not want and node_tags is None:
        if hook:
            hook(1.0)
        return out
    run(0.5 if first else 0.0, 0.5 if first else 1.0, want=want, node_tags=node_tags, ways=None, relations=None)
    if hook:
        hook(1.0)
    return out


def read_osm_box(path: str, box: tuple, ways: Optional[Callable[[dict], bool]] = None,
                 relations: Optional[Callable[[dict], bool]] = None,
                 node_tags: Optional[Callable[[dict], bool]] = None,
                 cache: Optional[str] = None) -> OsmData:
    """Like ``read_osm``, clipped to ``box`` (lon min, lat min, lon max, lat max): the
    selected ways and relations that touch a node in the box, all their nodes (also
    those outside), and the selected tagged nodes inside the box. Three passes over the
    file; for a country extract use ``cache`` (a pickle file)."""
    import os
    import pickle
    if cache and os.path.exists(cache):
        with open(cache, "rb") as f:
            return pickle.load(f)
    out = OsmData()
    for data in blocks(path):                       # nodes in the box
        _parse_block(data, None, node_tags, None, None, out, box=box)
    inside = set(out.nodes)
    for data in blocks(path):                       # ways and relations, kept block by block
        found = OsmData()
        _parse_block(data, None, None, ways, relations, found)
        out.ways.update((w, v) for w, v in found.ways.items() if any(n in inside for n in v[1]))
        out.relations.update((r, v) for r, v in found.relations.items()
                             if any((t == "way" and m in out.ways) or (t == "node" and m in inside)
                                    for t, m, _ in v[1]))
    want = {n for _, refs in out.ways.values() for n in refs} - inside
    want |= {m for _, members in out.relations.values() for t, m, _ in members if t == "node"} - inside
    for data in blocks(path):                       # the rest of their nodes
        _parse_block(data, want, None, None, None, out)
    if cache:
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        with open(cache, "wb") as f:
            pickle.dump(out, f)
    return out


def split(osm: OsmData, boxes: dict, cell: float = 0.25, joined: bool = False) -> dict:
    """{key: the part of ``osm`` around ``boxes[key]``} in one pass over ``osm``: the same
    ways, relations, nodes and tagged nodes as ``clip``, each in ``osm``'s order (a
    country's tiles, cut from one extract). ``joined``: also the ways that share a node
    with those ways, so that every node of a way in the box is a junction exactly when
    it is one in ``osm`` (roads simplified between junctions come out the same)."""
    keys = list(boxes)
    grid = collections.defaultdict(list)            # cell -> [(bit, box)]
    for i, k in enumerate(keys):
        b = boxes[k]
        for cx in range(int(math.floor(b[0] / cell)), int(math.floor(b[2] / cell)) + 1):
            for cy in range(int(math.floor(b[1] / cell)), int(math.floor(b[3] / cell)) + 1):
                grid[(cx, cy)].append((1 << i, b))
    inside = {}                                     # node -> bits of the boxes it is in
    for n, (lo, la) in osm.nodes.items():
        m = 0
        for bit, b in grid.get((math.floor(lo / cell), math.floor(la / cell)), ()):
            if b[0] <= lo <= b[2] and b[1] <= la <= b[3]:
                m |= bit
        if m:
            inside[n] = m
    need = dict(inside)
    way_bits = {}
    for w, (_, refs) in osm.ways.items():
        m = 0
        for n in refs:
            m |= inside.get(n, 0)
        if m:
            way_bits[w] = m
            for n in refs:
                need[n] = need.get(n, 0) | m
    if joined:
        ring = {}
        for w, (_, refs) in osm.ways.items():
            if w not in way_bits:
                m = 0
                for n in refs:
                    m |= need.get(n, 0)
                if m:
                    ring[w] = m
        for w, m in ring.items():
            way_bits[w] = m
            for n in osm.ways[w][1]:
                need[n] = need.get(n, 0) | m
    rel_bits = {}
    for r, (_, members) in osm.relations.items():
        m = 0
        for t, ref, _ in members:
            m |= way_bits.get(ref, 0) if t == "way" else inside.get(ref, 0) if t == "node" else 0
        if m:
            rel_bits[r] = m
            for t, ref, _ in members:
                if t == "node":
                    need[ref] = need.get(ref, 0) | m
    out = [OsmData() for _ in keys]
    bits_of = {}

    def parts(m):
        if m not in bits_of:
            bits_of[m] = [out[i] for i in range(len(keys)) if m >> i & 1]
        return bits_of[m]
    for w, v in osm.ways.items():
        if w in way_bits:
            for o in parts(way_bits[w]):
                o.ways[w] = v
    for r, v in osm.relations.items():
        if r in rel_bits:
            for o in parts(rel_bits[r]):
                o.relations[r] = v
    for n, xy in osm.nodes.items():
        m = need.get(n)
        if m:
            for o in parts(m):
                o.nodes[n] = xy
    for n, t in osm.node_tags.items():
        m = inside.get(n)
        if m:
            for o in parts(m):
                o.node_tags[n] = t
    return dict(zip(keys, out))


def clip(osm: OsmData, box: tuple) -> OsmData:
    """The part of ``osm`` around ``box`` (lon min, lat min, lon max, lat max): ways and
    relations touching a node inside, all their nodes, and tagged nodes inside."""
    inside = {n for n, (lo, la) in osm.nodes.items() if box[0] <= lo <= box[2] and box[1] <= la <= box[3]}
    out = OsmData()
    out.ways = {w: v for w, v in osm.ways.items() if any(n in inside for n in v[1])}
    out.relations = {r: v for r, v in osm.relations.items()
                     if any((t == "way" and m in out.ways) or (t == "node" and m in inside) for t, m, _ in v[1])}
    need = inside | {n for _, refs in out.ways.values() for n in refs}
    need |= {m for _, members in out.relations.values() for t, m, _ in members if t == "node"}
    out.nodes = {n: osm.nodes[n] for n in need if n in osm.nodes}
    out.node_tags = {n: t for n, t in osm.node_tags.items() if n in inside}
    return out


# -- a tile's part of an extract, kept in a file ---------------------------------------------------

# what a part of ``osm_cut.cut`` weighs against one of ``split`` pickled as it is (the unit
# the build's memory and time estimates were measured in): its pickle is about this much
# smaller, the address buildings' outlines being left out (Luxembourg, Dec 14)
PART_WEIGHT = 2.0


def save_part(path: str, osm: OsmData) -> None:
    """``osm`` pickled and compressed into ``path`` (gzip, level 1: about 2.2 times
    smaller in a few seconds), the same bytes for the same content."""
    import gzip
    import pickle
    with open(path + ".new", "wb") as f:
        with gzip.GzipFile(filename="", mode="wb", compresslevel=1, fileobj=f, mtime=0) as z:
            pickle.dump(osm, z, protocol=pickle.HIGHEST_PROTOCOL)
    os.replace(path + ".new", path)


def load_part(path: str) -> OsmData:
    """A part written by ``save_part``, or one pickled as it is (the parts of builds
    before Dec 14, and of ``osm_xac.write_clips``)."""
    import gzip
    import pickle
    with open(path, "rb") as f:
        if f.read(2) == b"\x1f\x8b":
            f.seek(0)
            with gzip.GzipFile(fileobj=f, mode="rb") as z:
                return pickle.load(z)
        f.seek(0)
        return pickle.load(f)


def part_size(path: str) -> float:
    """The size of a part in the bytes of a pickled ``split`` part, whatever its form:
    what the estimates of a build's time and memory count in."""
    with open(path, "rb") as f:
        if f.read(2) != b"\x1f\x8b":
            return float(os.path.getsize(path))
        f.seek(-4, os.SEEK_END)
        return PART_WEIGHT * struct.unpack("<I", f.read(4))[0]
