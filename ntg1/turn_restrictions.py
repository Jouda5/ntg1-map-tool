"""Turn restrictions and z-levels in the node records of a vector block (ROADMAP M4/M5).

An extended node record (``0x8000`` prefix word) may carry metadata words after its
coordinates. Bits 11-8 of the prefix word count the **restriction words**, bit 12 adds one
**z-level word** after them (bit 13 adds one more word, not seen in the tiles checked).

* Restriction words hold one byte per forbidden turn, ``(to << 4) | from``, where ``from`` and
  ``to`` index the node's link entries (forward and reverse entries in their stored order).
  ``0xFF`` pads the last word. No byte names a U-turn (``to == from``), and a turn that a
  one-way already forbids is left out. Checked against 1,700 OSM restrictions of Luxembourg:
  ``no_*`` restrictions are found at 151 of 196 matched nodes with words, ``only_*`` ones
  forbid the other exits.
* The z-level word is ``(16 + level) << 8``: ``0x1100`` on bridges (OSM layer 1), ``0x0F00``
  and ``0x0E00`` in tunnels (layers -1 and -2).
"""
from __future__ import annotations

from typing import Iterable, Optional

from .core import demand

PAD = 0xFF


def decode(flags: int, metadata: list) -> tuple:
    """(forbidden turns as [(from entry, to entry)], z-level or None) of a node record.
    ``flags`` are bits 13-8 of the prefix word."""
    count = flags & 15
    demand(count != 15, "Escaped metadata count is not a restriction list")
    turns = []
    for w in metadata[:count]:
        for b in (w >> 8, w & 0xFF):
            if b != PAD:
                turns.append((b & 15, b >> 4))
    z = None
    if flags & 0x10:
        z = (metadata[count] >> 8) - 16
    return turns, z


def encode(turns: Iterable, z: Optional[int] = None) -> tuple:
    """(flags, metadata words) for a node with these forbidden turns and z-level; (0, [])
    when there is nothing to store."""
    data = sorted({(t << 4) | f for f, t in turns if f != t})
    demand(all(f <= MAX_ENTRY and t <= MAX_ENTRY for f, t in turns), "Link entry index out of range")
    demand(len(data) <= MAX_TURNS, "Too many turn restrictions at one node")
    if len(data) % 2:
        data.append(PAD)
    words = [(data[i] << 8) | data[i + 1] for i in range(0, len(data), 2)]
    flags = len(words)
    if z:
        demand(-16 < z < 16, "z-level out of range")
        words.append((16 + z) << 8)
        flags |= 0x10
    return flags, words


MAX_ENTRY, MAX_TURNS = 14, 28


def fitting(turns: Iterable) -> list:
    """The turns ``encode`` can write: a turn at the 16th link of a node, or a 29th turn,
    is left out. V19 has seven links at a node at most (3.3 million nodes of 91 tiles); OSM
    has 26 at the toll station of Spain's AP-6, whose lanes part at one node, and the one
    turn forbidden there stopped the country's build (Dec 23)."""
    return sorted({t for t in turns if max(t) <= MAX_ENTRY})[:MAX_TURNS]


def from_decoded(decoded) -> set:
    """Forbidden turns of a tile read with ``GeometryDecoder.decode`` as
    {(node point index, from edge record offset, to edge record offset)}."""
    from .geometry import GeometryDecoder
    sections = sorted({r.sectionOffset for r in decoded.records})
    out = set()
    for r in decoded.records:
        if r.pointIndex is None or r.coordinateWords != 3 or not (r.words[0] >> 8) & 15:
            continue
        layout = GeometryDecoder.node_layout(r)
        turns, _ = decode((r.words[0] >> 8) & 0x3F, layout.metadata)
        edges = []
        for lf in layout.links:
            tag = lf.word & 0xC000
            if tag == 0xC000:
                edges.append(r.recordOffset + 2 * lf.position)
            elif tag == 0x4000:
                edges.append(r.sectionOffset + 2 * (lf.word & 0x3FFF))
            else:
                edges.append(sections[lf.payload[0]] + 2 * (lf.word & 0x3FFF))
        for f, t in turns:
            out.add((r.pointIndex, edges[f], edges[t]))
    return out


def _allowed(word: int, entry_end: int) -> bool:
    from .local_records import travel
    return travel(word, entry_end) in (0, 1)


def from_osm(osm, links: dict) -> tuple:
    """Forbidden turns from the OSM ``type=restriction`` relations for a graph whose nodes are
    OSM node ids: ``links`` maps link id -> (from node, to node, way id, attribute word).
    Returns ({(node, from link, to link)}, report). Restrictions with a via way, a
    condition, or a way that does not end at the via node are left out; so are turns a
    one-way already forbids."""
    at = {}
    for lid, (a, b, wid, word) in links.items():
        at.setdefault(a, []).append((lid, 0))
        at.setdefault(b, []).append((lid, 1))
    out, report = set(), {"relations": 0, "used": 0, "skipped": 0}
    for tags, members in osm.relations.values():
        kind = tags.get("restriction")
        if tags.get("type") != "restriction" or not kind:
            continue
        report["relations"] += 1
        if "motorcar" in tags.get("except", "").split(";"):
            report["skipped"] += 1
            continue
        via = [m for t, m, role in members if role == "via"]
        frm = [m for t, m, role in members if role == "from" and t == "way"]
        to = [m for t, m, role in members if role == "to" and t == "way"]
        vias = [m for t, m, role in members if role == "via" and t == "node"]
        if len(via) != 1 or len(vias) != 1 or len(frm) != 1 or len(to) != 1 or vias[0] not in at:
            report["skipped"] += 1
            continue
        node = vias[0]
        here = at[node]
        f_cands = [(lid, end) for lid, end in here if links[lid][2] == frm[0]]
        t_cands = [(lid, end) for lid, end in here if links[lid][2] == to[0]]
        if len(f_cands) != 1 or len(t_cands) != 1:
            report["skipped"] += 1
            continue
        f_link, f_end = f_cands[0]
        if kind.startswith("no_"):
            exits = [t_cands[0]]
        elif kind.startswith("only_"):
            keep = set(t_cands)
            exits = [(lid, end) for lid, end in here if (lid, end) not in keep]
        else:
            report["skipped"] += 1
            continue
        used = False
        for t_link, t_end in exits:
            if (t_link, t_end) == (f_link, f_end):
                continue                                  # no U-turn entries
            # arrive on f_link (walked from its other end), leave on t_link from this end
            if not _allowed(links[f_link][3], 1 - f_end) or not _allowed(links[t_link][3], t_end):
                continue
            out.add((node, f_link, t_link))
            used = True
        report["used"] += used
    return out, report


def node_metadata(tile, forbidden: set) -> dict:
    """{node: (flags, metadata words)} for ``xac_tile.TileInput``, with link entries in the
    order ``xac_tile.build_blocks`` stores them (forward at ``a``, reverse at ``b``, in the
    order of ``tile.links``); the turns that fit (``fitting``)."""
    entries = {}
    for i, l in tile.links.items():
        entries.setdefault(l.a, []).append(i)
        entries.setdefault(l.b, []).append(i)
    per_node = {}
    for node, f, t in forbidden:
        idx = entries[node]
        if idx.count(f) != 1 or idx.count(t) != 1:
            continue                                      # a loop link: ambiguous entry
        per_node.setdefault(node, []).append((idx.index(f), idx.index(t)))
    return {n: encode(turns) for n, turns in ((n, fitting(v)) for n, v in per_node.items()) if turns}
