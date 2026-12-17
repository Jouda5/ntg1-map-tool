"""Relayout a detailed tile with every reference moved along (test disc ``relayout-monaco``).

``relayout_members(disc, tile)`` returns new member bytes for the tile's ``_1`` member and
every member that points into it (see ``xac_refs``); ``check(disc, tile, members)``
decodes the result with the normal readers and compares what each reference resolves to
(coordinates of links and nodes) with the original.
"""
from __future__ import annotations

from typing import Optional
from struct import pack, pack_into, unpack_from

from .core import demand
from . import xac_refs, xac_tile


def _sections(disc, member):
    return disc.inspect(member).sections


def _rebuild(disc, member, replace: dict) -> bytes:
    """Member bytes with sections replaced ({section offset: new framed bytes})."""
    data = bytearray()
    for s in _sections(disc, member):
        data += replace.get(s.offset) or disc.read(member.offset + s.offset, s.size)
    tail = member.size - sum(s.size for s in _sections(disc, member))
    if tail:
        data += disc.read(member.offset + member.size - tail, tail)
    return bytes(data)


def block_ids(disc, member) -> list:
    return [unpack_from(">H", disc.read(member.offset + s.offset + 20 + 32, 2))[0]
            for s in _sections(disc, member) if s.name == "VEKTORBLOCK"]


def names_blocks(disc, m, wanted: set) -> bool:
    """Whether a border tail in the member names a node of the blocks ``wanted``."""
    from . import xac_vector as xv
    for s in _sections(disc, m):
        if s.name != "VEKTORBLOCK":
            continue
        raw = disc.read(m.offset + s.offset + 20, s.size - 20)
        origin = unpack_from(">2i", raw, 20)
        for g in xv.parse_block(raw).groups:
            for rn in g.nodes:
                f = xv.node_fields(rn.words, origin)
                if f.tail and any(f.tail[1 + 2 * k] in wanted for k in range(4)):
                    return True
    return False


NEIGHBOUR_PAD = 20000       # how far apart the boxes of two detailed tiles that share a border node may be


def beside(box, m_box) -> bool:
    """Whether a detailed tile's box (its header's, +84) is near enough to ``box`` for the
    two to share a border node (``neighbours``)."""
    pad = NEIGHBOUR_PAD
    return not (m_box[0] > box[2] + pad or m_box[2] < box[0] - pad or m_box[1] > box[3] + pad or m_box[3] < box[1] - pad)


def neighbours(disc, member, ids) -> list:
    """Members (any level) whose border tails name a node of these block ids."""
    found = []
    header = disc.read(member.offset, 100)
    box = unpack_from(">4i", header, 84)
    wanted = set(ids)
    for m in disc.members:
        if m is member or not (m.name.endswith(".xac") or m.name.endswith(".b")):
            continue
        if m.name.endswith(".xac") and not beside(box, unpack_from(">4i", disc.read(m.offset, 100), 84)):
            continue
        if names_blocks(disc, m, wanted):
            found.append(m)
    return found


def relayout_members(disc, tile: str, extra_members=(), neighbour_members=None) -> dict:
    """New bytes for the members touched by relaying out ``tile`` (e.g. "ED722_MO00").
    ``extra_members`` are global POI and ``.v`` members to check for references."""
    from .attributes import AttributeDictionary
    dictionary = AttributeDictionary.decode(disc).words
    members = {m.name: m for m in disc.members}
    m1 = members[tile + "_1.xac"]
    secs = _sections(disc, m1)
    vsecs = [s for s in secs if s.name == "VEKTORBLOCK"]
    raws = [disc.read(m1.offset + s.offset + 20, s.size - 20) for s in vsecs]
    payloads, remap = xac_tile.relayout_within_blocks(raws, dictionary)
    ids = block_ids(disc, m1)
    out = {}

    # the tile itself
    replace = {}
    for s, p in zip(vsecs, payloads):
        demand(len(p) == s.size - 20, "Block size changed")
        replace[s.offset] = disc.read(m1.offset + s.offset, 20) + p
    for s in secs:
        raw = disc.read(m1.offset + s.offset, s.size)
        if s.name == "ZE-NAMEN":
            replace[s.offset] = raw[:20] + xac_refs.remap_names(raw[20:], remap)
        elif s.name == "HAUSNUMMERN":
            replace[s.offset] = xac_refs.remap_house_numbers(raw, remap)
        elif s.name == "LOCAL POIS":
            replace[s.offset] = raw[:20] + xac_refs.remap_pois(raw[20:], remap)
    out[m1.name] = _rebuild(disc, m1, replace)

    # the level-2 tile and the level-3/4 units
    m2 = members.get(tile + "_2.xac")
    if m2:
        rep = {s.offset: xac_refs.remap_layer_refs(disc.read(m2.offset + s.offset, s.size), remap)
               for s in _sections(disc, m2) if s.name == "LAYER 1 VERWEISE"}
        out[m2.name] = _rebuild(disc, m2, rep)
    tile_number = unpack_from(">H", disc.read(m1.offset + 76, 2))[0]
    for m in disc.members:
        if not m.name.endswith(".v"):
            continue
        off = _unit_refs(disc, m, tile_number)
        if off is None:
            continue
        s = next(s for s in _sections(disc, m) if s.offset == off)
        demand(s.name == "LAYER 1 VERWEISE", "Unit table does not point at a reference section")
        out[m.name] = _rebuild(disc, m, {off: xac_refs.remap_layer_refs(disc.read(m.offset + off, s.size), remap)})

    # neighbours' border tails
    for m in (neighbour_members if neighbour_members is not None else neighbours(disc, m1, ids)):
        rep = {}
        for s in _sections(disc, m):
            if s.name == "VEKTORBLOCK":
                raw = disc.read(m.offset + s.offset, s.size)
                new = xac_refs.remap_border_tails(raw[20:], ids, remap)
                if new != raw[20:]:
                    rep[s.offset] = raw[:20] + new
        if rep:
            out[m.name] = _rebuild(disc, m, rep)

    # global POIs
    for name in extra_members:
        m = members[name]
        rep = {}
        for s in _sections(disc, m):
            if s.name == "GLOBAL POIS":
                raw = disc.read(m.offset + s.offset, s.size)
                new = xac_refs.remap_pois(raw[20:], remap, global_ids=ids)
                if new != raw[20:]:
                    rep[s.offset] = raw[:20] + new
        if rep:
            out[m.name] = _rebuild(disc, m, rep)

    # ED722.xah: the tile row holds the offsets of the sections after HAUSNUMMERN
    delta = len(out[m1.name]) - m1.size
    if delta:
        out["ED722.xah"] = _xah_offsets(disc, members["ED722.xah"], tile_number, m1, out[m1.name])
    return out


def _units(disc, member) -> list:
    """Tile numbers of the units of a ``.b`` (16-byte entries) or ``.v`` (12-byte) container."""
    return [t for t, _, _ in _unit_table(disc, member)]


def _unit_table(disc, member) -> list:
    """(tile number, member offset, size) per unit of a ``.b`` container (16-byte entries:
    tile, offset, size, names size) or ``.v`` container (12-byte entries: tile, offset,
    size), entries from byte 24. The offset is the unit's first VEKTORBLOCK or its
    LAYER 1 VERWEISE section; a tile without roads at that level has an empty unit."""
    s0 = _sections(disc, member)[0]
    h = disc.read(member.offset + s0.offset, s0.size)
    n = unpack_from(">H", h, 22)[0]
    stride = 16 if member.name.endswith(".b") else 12
    return [(unpack_from(">H", h, 24 + stride * i)[0],) + unpack_from(">2I", h, 24 + stride * i + 4)
            for i in range(n)]


def _unit_refs(disc, member, tile_number: int):
    """The section offset of a tile's LAYER 1 VERWEISE unit in a ``.v`` container, or None."""
    for t, off, size in _unit_table(disc, member):
        if t == tile_number and size:
            s = next((s for s in _sections(disc, member) if s.offset == off), None)
            return off if s is not None and s.name == "LAYER 1 VERWEISE" else None
    return None


def _xah_offsets(disc, xah, tile_number: int, old_member, new_bytes: bytes) -> bytes:
    """Update the tile's XAC-STRUKTUR row: section offsets and sizes of the new member."""
    data = bytearray(disc.read(xah.offset, xah.size))
    st = next(s for s in _sections(disc, xah) if s.name == "XAC-STRUKTUR")
    row = st.offset + 24 + 84 * tile_number
    old = {s.name: (s.offset, s.size) for s in _sections(disc, old_member)}
    new, at = {}, 0
    while at < len(new_bytes):
        name = new_bytes[at:at + 16].decode("latin-1").strip()
        size = unpack_from(">I", new_bytes, at + 16)[0] + 20
        new.setdefault(name, (at, size))
        at += size
    fields = {20: "ZE-NAMEN", 28: "ZE-NAMEN-MMI", 36: "HAUSNUMMERN", 44: "LOCAL POIS", 60: "RASTERINFOS"}
    for off, name in fields.items():
        if name not in old:
            continue
        o, sz = unpack_from(">2I", data, row + off)
        demand((o, sz) == old[name], "XAC-STRUKTUR row does not hold %s where expected" % name)
        pack_into(">2I", data, row + off, *new[name])
    return bytes(data)


# -- checking ---------------------------------------------------------------------------

def overlay(disc, replaced: dict, added: Optional[dict] = None):
    """A Disc view in which the named members have new bytes (for reading them back with
    the normal decoders before an image is built). ``added``: {new member name: (bytes,
    the member whose archive it joins)}, as ``tile_add`` returns them."""
    import copy
    from .core import Disc
    view = Disc.__new__(Disc)
    view.__dict__.update(disc.__dict__)
    base = getattr(disc, "overlay_end", disc.size)      # a view of a view puts its bytes behind
    blobs, members = [], []
    for m in disc.members:
        if m.name in replaced:
            m = copy.copy(m)
            m.offset, m.size = base + sum(len(b) for b in blobs), len(replaced[m.name])
            blobs.append(replaced[m.name])
        members.append(m)
    by_name = {m.name: m for m in disc.members}
    for name, (data, beside) in (added or {}).items():
        m = copy.copy(by_name[beside])
        m.name, m.offset, m.size = name, base + sum(len(b) for b in blobs), len(data)
        blobs.append(data)
        members.append(m)
        by_name[name] = m               # a later added member may join the archive of this one
    view.members = members
    extra = b"".join(blobs)
    view.overlay_end = base + len(extra)

    def read(start, count, _read=disc.read):
        if start >= base:
            return extra[start - base:start - base + count]
        return _read(start, count)
    view.read = read
    view.missing = lambda start, length: 0 if start >= base else disc.missing(start, length)
    return view


class Live:
    """A Disc view (``view``) whose members are replaced one at a time (``put``): the disc
    as a row of changes has left it so far. ``overlay`` makes a new view with a copy of
    all the new bytes for every state; this one takes the changes as they come (the
    layouts of a country's tiles change a few members each, hundreds of times)."""

    def __init__(self, disc):
        from .core import Disc
        view = Disc.__new__(Disc)
        view.__dict__.update(disc.__dict__)
        self.view = view
        base = self._base = getattr(disc, "overlay_end", disc.size)   # a view of a view puts its bytes behind
        view.overlay_end = base
        view.members = list(disc.members)
        self._at = {m.name: i for i, m in enumerate(view.members)}
        self._starts, self._blobs, self._slot = [], [], {}
        starts, blobs = self._starts, self._blobs

        def read(start, count, _read=disc.read):
            if start >= base:
                import bisect
                i = bisect.bisect_right(starts, start) - 1
                return blobs[i][start - starts[i]:start - starts[i] + count]
            return _read(start, count)
        view.read = read
        view.missing = lambda start, length: 0 if start >= base else disc.missing(start, length)

    def member(self, name: str):
        return self.view.members[self._at[name]]

    def put(self, name: str, data: bytes) -> None:
        """The member has these bytes from now on."""
        import copy
        i = self._at[name]
        if name in self._slot:
            self._blobs[self._slot[name]] = b""         # its bytes before are read no more
        m = copy.copy(self.view.members[i])
        m.offset, m.size = self.view.overlay_end, len(data)
        self._slot[name] = len(self._blobs)
        self._starts.append(m.offset)
        self._blobs.append(data)
        self.view.overlay_end += max(len(data), 1)
        self.view.members[i] = m


def resolved(disc, tile: str, global_poi_members=()) -> dict:
    """What every reference into the tile resolves to, as coordinates."""
    from .geometry import GeometryDecoder
    from .higher_levels import DetailedIndex, read_references
    from .housenumbers import HouseNumberDecoder
    from .names import NameDecoder
    from .pois import PoiDecoder
    from . import xac_vector as xv
    members = {m.name: m for m in disc.members}
    m1 = members[tile + "_1.xac"]
    g = GeometryDecoder.decode(disc, m1)
    secs = _sections(disc, m1)
    vo = [s.offset for s in secs if s.name == "VEKTORBLOCK"]
    link_xy = {}
    for e in g.edges:
        a, b = g.points[e.from_], g.points[e.to]
        link_xy[e.recordOffset] = ((a.x, a.y), (b.x, b.y), e.attributeDecoding["expandedDictionaryWord"])
    out = {"links": sorted(link_xy.values()), "notes": list(g.notes)}
    ze = next(s for s in secs if s.name == "ZE-NAMEN")
    assoc = NameDecoder.associations(disc.read(m1.offset + ze.offset + 20, ze.size - 20), ze.offset, vo)
    out["names"] = sorted((l["nameID"], link_xy[l["linkOffset"]]) for l in assoc["links"])
    hn = HouseNumberDecoder.decode_item(disc, m1, disc.inspect(m1))
    hs = next(s for s in secs if s.name == "HAUSNUMMERN")
    raw = disc.read(m1.offset + hs.offset, hs.size)
    count, t_off = unpack_from(">2I", raw, 24)
    p_off = unpack_from(">I", raw, 40)[0]
    bounds = [int.from_bytes(raw[t_off + 3 * i:t_off + 3 * i + 3], "big") for i in range(count)]
    aliases = {i: raw[p_off + bounds[i]:p_off + bounds[i + 1]] for i in range(count - 1)
               if raw[p_off + bounds[i]:p_off + bounds[i] + 1] == b"\0"}
    out["house_aliases"] = sorted(aliases.items())          # records 00 nn: alias of an earlier street
    out["house"] = sorted((nid, i, tuple(link_xy.get(r["recordOffset"]) for r in row["links"]))
                          for nid, rows in hn["streets"].items() for i, row in enumerate(rows)
                          if nid not in aliases)
    pois = PoiDecoder.decode_item(disc, m1, secs)
    out["pois"] = [(p["poiID"], link_xy.get(vo[p["linkBlock"]] + p["linkOffset"]) if p["linkBlock"] is not None
                    and p["linkBlock"] < len(vo) else None,
                    tuple(link_xy.get(vo[r["linkBlock"]] + r["linkOffset"]) for r in
                          (p["referenceExtension"] or {}).get("references", []))) for p in pois]
    index = DetailedIndex(g, vo)
    m2 = members.get(tile + "_2.xac")
    if m2:
        s = next(s for s in _sections(disc, m2) if s.name == "LAYER 1 VERWEISE")
        out["level2"] = [tuple(link_xy[l][:2] if o else link_xy[l][1::-1] for l, o in index.expand_path(p))
                         for p in read_references(disc.read(m2.offset + s.offset, s.size))]
    tile_number = unpack_from(">H", disc.read(m1.offset + 76, 2))[0]
    for m in disc.members:
        off = _unit_refs(disc, m, tile_number) if m.name.endswith(".v") else None
        if off is not None:
            s = next(s for s in _sections(disc, m) if s.offset == off)
            out[m.name] = [tuple(link_xy[l][:2] if o else link_xy[l][1::-1] for l, o in index.expand_path(p))
                           for p in read_references(disc.read(m.offset + s.offset, s.size))]
    ids = block_ids(disc, m1)
    node_xy = {}
    for p in g.points:
        node_xy[(vo.index(p.sectionOffset), p.recordOffset - p.sectionOffset)] = (p.x, p.y)
    for m in neighbours(disc, m1, ids):
        refs = []
        for s in _sections(disc, m):
            if s.name != "VEKTORBLOCK":
                continue
            raw = disc.read(m.offset + s.offset + 20, s.size - 20)
            origin = unpack_from(">2i", raw, 20)
            for gr in xv.parse_block(raw).groups:
                for rn in gr.nodes:
                    f = xv.node_fields(rn.words, origin)
                    if f.tail:
                        for k in range(4):
                            if f.tail[1 + 2 * k] == 0 and f.tail[2 + 2 * k] & 0x7FFF == 0:
                                continue        # an empty slot (block 0 is a real block on a subset disc)
                            if f.tail[1 + 2 * k] in ids:
                                key = (ids.index(f.tail[1 + 2 * k]), f.tail[2 + 2 * k] & 0x7FFF)
                                refs.append(((f.x, f.y), k, node_xy.get(key)))
        out["border " + m.name] = sorted(refs, key=str)
    for name in global_poi_members:
        m = members[name]
        refs = []
        for s in _sections(disc, m):
            if s.name == "GLOBAL POIS":
                for p in PoiDecoder.decode(disc.read(m.offset + s.offset + 20, s.size - 20), global_references=True):
                    for r in [p] + list((p["referenceExtension"] or {}).get("references", [])):
                        if r["linkPrefix"] in ids:
                            refs.append((p["poiID"], link_xy.get(vo[ids.index(r["linkPrefix"])] + r["linkOffset"])))
        out["global " + name] = refs
    return out
