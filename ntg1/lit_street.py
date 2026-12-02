"""Add one street to a town's street list in the LIT (destination entry).

``lit_country.rebuild_streets`` regenerates whole blocks but handles only blocks whose
lists are simple; larger countries (Czechia, Germany …) also have lists that start with a
target set. Adding a single street needs much less: the town's list is one name page (up to
50 names, no letter index), and its street records follow in name order, each with its
crossing streets as items (references to names on the same page). This module

* inserts the name into the page at its sorted place (front coding recomputed),
* inserts a street record (position, crossings) after the record of the name before it,
* adds the new street as a crossing to the streets it crosses,
* renumbers the block's entries and patches the blocks that point into it
  (``lit_country.incoming_index``).

The postcode list of a small town points at the same street page, so the street is found
by postcode too.
"""
from __future__ import annotations

from typing import Optional

from .lit import LitError
from .lit_build import controls_for
from .lit_country import _all_refs, _copy, _stored, collation_key, patch_references
from .lit_records import Field, Ref
from .lit_writer import encode_block, encode_text, set_page_names

NAME_PAGE, STREET, END = 48, 7, 128
PAGE_NAMES = 50


class _New:
    """Placeholder for a reference to an entry that gets its number at renumbering."""

    def __init__(self, key):
        self.key = key


def _raws(page) -> list:
    out, prev = [], b""
    for i in range(len(page.items)):
        raw = prev[:page.get(53, item=i)] + bytes(page.get(59, item=i))
        out.append(raw)
        prev = raw
    return out


def add_street(lit, block_index: int, town_entry: int, name: str, native_point: tuple,
               crossings: tuple = (), incoming: Optional[dict] = None) -> tuple:
    """New bytes of ``block_index`` (and of the blocks pointing into it) with street
    ``name`` (as the disc writes it, for example ``U SKOLY``) added to the town at
    ``town_entry``. ``crossings``: names of streets on the same list it crosses.
    Returns ({block: bytes}, report)."""
    block = lit.decode_block(block_index)
    town, item = block.entry(town_entry)
    if town is None or item is not None or town.type != 3:
        raise LitError("no town record at %d:%d" % (block_index, town_entry))
    head_ref = town.get(54, 7)
    if not head_ref or head_ref.block != block_index:
        raise LitError("the town's street list is not in this block")
    page, item = block.entry(head_ref.entry)
    if page.type != NAME_PAGE or item is not None:
        raise LitError("the town's street list is not a single name page")
    if len(page.items) >= PAGE_NAMES:
        raise LitError("the town's street list is full (letter index lists are not supported)")
    names = block.names(page)
    if name in names:
        raise LitError("%s is already listed" % name)
    raw = encode_text(block.tokens, name, strict=True)
    k = sum(1 for n in names if collation_key(n) < collation_key(name))
    targets = [page.all(60, item=i)[-1] for i in range(len(page.items))]
    by_entry = {r.entry: r for r in block.records}
    streets = [by_entry.get(t.entry) if t.block == block_index else None for t in targets]
    if any(s is None or s.type != STREET for s in streets):
        raise LitError("a name on the page does not lead to a street record in this block")

    # old entry numbers of every record and item, to renumber afterwards
    for r in block.records:
        r._old = [r.entry] + [r.entry + 1 + i for i in range(len(r.items))]

    # the new street record, modelled on a street of the same town
    template = next((s for s in streets if s.get(52) is None and s.get(62) is None), streets[0])
    street = _copy(template)
    street.fields = [f for f in street.fields if f.id not in (52, 61, 62)]
    for f in street.fields:
        if f.id == 34:
            f.value = _stored(block, native_point)
        elif f.id == 85:
            f.value = 0
    member = next((it[0] for s in streets for it in s.items if it and it[0].id == 86), None)
    fid, sub = (member.id, member.sub) if member is not None else (86, 0)
    crossing_items = []
    for c in crossings:
        if c not in names:
            continue
        crossing_items.append([Field(fid, sub, _New(("name", names.index(c))))])
        s = streets[names.index(c)]               # the crossing street lists the new one too
        s.items.append([Field(fid, sub, _New(("name", "new")))])
        s._old.append(None)
        s.controls = controls_for(s)
    street.items = crossing_items
    street.controls = controls_for(street)
    street._old = [None] * (1 + len(street.items))

    # the name, at its sorted place
    raws = _raws(page)
    raws.insert(k, raw)
    page.items.insert(k, [Field(53, 0, 0), Field(59, 0, b""), Field(60, 0, _New(("street",)))])
    page._old.insert(1 + k, None)
    set_page_names(page, raws)

    # the record after the street of the name before it (records are in name order)
    after = streets[k - 1] if k > 0 else None
    at = block.records.index(after) + 1 if after is not None else block.records.index(streets[0])
    block.records.insert(at, street)

    # renumber
    remap, e = {}, 0
    for r in block.records:
        for i, old in enumerate(r._old):
            if old is not None:
                remap[old] = e + i
        r.entry = e
        e += 1 + len(r.items)
    name_entry = page.entry + 1 + k
    new_names = {i: page.entry + 1 + (i if i < k else i + 1) for i in range(len(names))}

    def resolve(v):
        if isinstance(v, _New):
            if v.key == ("street",):
                return Ref(block_index, street.entry)
            if v.key == ("name", "new"):
                return Ref(block_index, name_entry)
            return Ref(block_index, new_names[v.key[1]])
        if isinstance(v, Ref) and v.block == block_index:
            if v.entry not in remap:
                raise LitError("reference to an unknown entry %s" % v)
            return Ref(block_index, remap[v.entry])
        return v

    def fix(s):
        for lst in [s.fields] + s.items:
            for f in lst:
                if isinstance(f.value, (_New, Ref)):
                    f.value = resolve(f.value)
                elif hasattr(f.value, "fields"):
                    fix(f.value)

    for r in block.records:
        fix(r)
        del r._old
    block.entry_count = sum(1 + len(r.items) for r in block.records if r.type != END)
    data = encode_block(lit.schema(), block)
    if len(data) >= 0x10000:
        raise LitError("block %d would exceed 64 KB" % block_index)
    out = {block_index: data}
    sources = sorted(incoming.get(block_index, set())) if incoming is not None else []
    out.update(patch_references(lit, block_index, remap, sources))
    report = {"name entry": name_entry, "street entry": street.entry, "crossings": len(crossing_items),
              "blocks patched": len(out) - 1, "block bytes": len(data)}
    return out, report
