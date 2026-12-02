"""Destination entry (LIT) for a region subset: countries that are left out are cut from
the country lists (ROADMAP M6b).

The LIT keeps a country's towns, streets and POIs in its own run of blocks; the only
references into such a run from outside the POI part come from blocks 0 and 1, the
country-name lists (checked with ``lit_country.incoming_index``). The lists:

* block 0, root record (type 1): one item per language (117), whose field ``60.2`` points
  at that language's country-name list and field ``64`` holds its length (38, or 0 for lists
  that are not counted);
* name pages (type 48) of 38 names in blocks 0 and 1, one per language;
* the list of all names in all languages (505), with a letter index (type 50) and a
  second-level index for ``S`` (field 81 = the first letter, items by second letter).

A cut removes the names of left-out countries from these pages, drops pages that become
empty, points every letter-index item at the first remaining name of its group (the page
when that name opens a page, as the original does) and drops items whose group is empty,
updates the counts (``101`` of an index, ``64`` of a language), and renumbers the entries of
both blocks. Every other block stays as it is: a left-out country's blocks, its POIs and
the POI indexes are still on the disc, only no list leads to them (cutting them out to
save space needs the POI part rebuilt).

Country codes: the country table in block 1 (raw tables with id 7000, one row per country)
starts each row with the country's first LIT block and holds the NAVTEQ code at byte 14,
the same two letters that start the XAC tile codes (``FR``, ``MO``, ``AU``, ``SP`` …).
"""
from __future__ import annotations

from typing import Optional

from .lit import LitError
from .lit_records import Ref
from .lit_writer import encode_block, set_page_names

NAME_PAGE, LETTER_INDEX, END = 48, 50, 128
F_COUNT, F_LIST, F_LANG_COUNT, F_FIRST, F_TARGET = 101, 60, 64, 45, 60
COUNTRY_TABLE_ID = 7000


def country_blocks(lit) -> dict:
    """{NAVTEQ country code: first LIT block of the country}, from the country table."""
    out = {}
    for r in lit.decode_block(1).records:
        if r.type == 24 and r.get(33) == COUNTRY_TABLE_ID:
            v = bytes(r.get(32))
            out[v[14:16].decode("latin-1")] = int.from_bytes(v[0:2], "big")
    if len(out) < 2:
        raise LitError("country table not found in block 1")
    return out


def _letter_bytes(v) -> bytes:
    if isinstance(v, int):
        return bytes([v])
    return v.encode("latin-1") if isinstance(v, str) else bytes(v)


def _raws(page) -> list:
    out, prev = [], b""
    for i in range(len(page.items)):
        raw = prev[:page.get(53, item=i)] + bytes(page.get(59, item=i))
        out.append(raw)
        prev = raw
    return out


def _all_refs(s):
    from .lit_country import _all_refs as refs
    return refs(s)


def _list_after(records, k: int, count: int) -> list:
    """The pages (and nested indexes) of the list a letter index at ``records[k]`` heads:
    records after it until ``count`` names are covered."""
    out, n = [], 0
    for r in records[k + 1:]:
        if n >= count:
            break
        if r.type == NAME_PAGE:
            n += len(r.items)
        elif r.type != LETTER_INDEX:
            raise LitError("a letter index list ends early")
        out.append(r)
    if n != count:
        raise LitError("a letter index counts %d names, its pages %d" % (count, n))
    return out


def cut_block(block, removed: set) -> tuple:
    """Remove names whose target is a removed country record (entry 0 of a block in
    ``removed``) from the block's name pages; fix its letter indexes. Changes the records
    in place and returns (records kept, {old entry: new entry}, {old page entry: names kept})."""
    records = block.records
    by_entry = {r.entry: r for r in records}
    # names in order, per page: (old entry, page, raw, kept?)
    keep_item = {}
    for r in records:
        if r.type == NAME_PAGE:
            for i in range(len(r.items)):
                t = r.all(F_TARGET, item=i)[-1]
                keep_item[r.entry + 1 + i] = not (t and t.entry == 0 and t.block in removed)
    page_of = {r.entry + 1 + i: r for r in records if r.type == NAME_PAGE for i in range(len(r.items))}
    text_of = {r.entry + 1 + i: t for r in records if r.type == NAME_PAGE for i, t in enumerate(block.names(r))}
    kept_page_size = {r.entry: sum(keep_item[r.entry + 1 + i] for i in range(len(r.items)))
                      for r in records if r.type == NAME_PAGE}

    def first_kept_name(r) -> Optional[int]:
        """First kept name entry of a page or nested index's list."""
        if r.type == NAME_PAGE:
            return next((r.entry + 1 + i for i in range(len(r.items)) if keep_item[r.entry + 1 + i]), None)
        return index_first.get(r.entry)

    # letter indexes, innermost (last) first, so a nested index is done before its parent
    index_first, index_alive, new_items = {}, {}, {}
    for k in reversed(range(len(records))):
        L = records[k]
        if L.type != LETTER_INDEX:
            continue
        members = _list_after(records, k, L.get(F_COUNT))
        names = [m.entry + 1 + i for m in members if m.type == NAME_PAGE for i in range(len(m.items))]
        # an item stands for the names whose character at this depth is its letter (names
        # sort without accents, so `Í` names lie among the `I` names); a nested index
        # (field 81 = the letters before) works on the next character
        depth = len(_letter_bytes(L.get(81))) if L.get(81) is not None else 0
        items = []
        for j, item in enumerate(L.items):
            target = L.get(F_TARGET, item=j).entry
            letter = _letter_bytes(L.get(83, item=j))[0]
            group = [e for e in names if keep_item[e] and len(text_of[e]) > depth
                     and ord(text_of[e][depth]) == letter]
            if not group:
                continue
            if by_entry.get(target) is not None and by_entry[target].type == LETTER_INDEX:
                new_target = target if index_alive.get(target) else None
            else:
                s = group[0]
                page = page_of[s]
                new_target = page.entry if s == first_kept_name(page) else s
            if new_target is not None:
                items.append((item, new_target))
        kept_names = [e for e in names if keep_item[e]]
        index_alive[L.entry] = bool(kept_names)
        index_first[L.entry] = kept_names[0] if kept_names else None
        new_items[L.entry] = (items, len(kept_names))

    # apply: pages, then indexes; drop empty pages and dead indexes
    out = []
    for r in records:
        if r.type == NAME_PAGE:
            raws = _raws(r)
            kept = [i for i in range(len(r.items)) if keep_item[r.entry + 1 + i]]
            if not kept:
                continue
            if len(kept) != len(r.items):
                r.items = [r.items[i] for i in kept]
                r._kept = kept
                set_page_names(r, [raws[i] for i in kept])
        elif r.type == LETTER_INDEX:
            if not index_alive[r.entry]:
                continue
            items, count = new_items[r.entry]
            if len(items) != len(r.items) or count != r.get(F_COUNT) or index_first[r.entry] != r.get(F_FIRST).entry \
                    or any(t != r.get(F_TARGET, item=j).entry for j, (_, t) in enumerate(items)):
                r._index = (items, count, index_first[r.entry])
        out.append(r)

    # renumber
    remap, e = {}, 0
    for r in out:
        old = r.entry
        remap[old] = e
        kept = getattr(r, "_kept", range(len(r.items)))
        if r.type == LETTER_INDEX and hasattr(r, "_index"):
            kept = None
        if kept is not None:
            for new_i, old_i in enumerate(kept):
                remap[old + 1 + old_i] = e + 1 + new_i
        r.entry = e
        if r.type == LETTER_INDEX and hasattr(r, "_index"):
            items, _, _ = r._index
            e += 1 + len(items)
        else:
            e += 1 + len(r.items)
    return out, remap, {r.entry: len(r.items) for r in out if r.type == NAME_PAGE}


def _set(fields, fid, sub, value) -> None:
    for f in fields:
        if f.id == fid and (sub is None or f.sub == sub):
            f.value = value
            return
    raise LitError("field %d not found" % fid)


def _finish(block, records, remap, schema, remaps: dict) -> bytes:
    """Rewrite references (this block's through ``remap``, others through ``remaps``),
    letter indexes and controls; encode."""
    from .lit_build import controls_for
    own = block.index

    def fix(f):
        v = f.value
        m = remap if v.block == own else remaps.get(v.block)
        if m is not None:
            if v.entry not in m:
                raise LitError("reference to removed entry %s" % v)
            f.value = Ref(v.block, m[v.entry])

    for r in records:
        if hasattr(r, "_index"):
            items, count, first = r._index
            r.items = [item for item, _ in items]
            for item, (_, target) in zip(r.items, items):
                _set(item, F_TARGET, None, Ref(own, target))
            _set(r.fields, F_COUNT, None, count)
            _set(r.fields, F_FIRST, None, Ref(own, first))
            for f in r.fields:          # the new targets are old entries; renumber below
                pass
            r.controls = controls_for(r)
            del r._index
        for f in _all_refs(r):
            fix(f)
        if hasattr(r, "_kept"):
            del r._kept
    block.records = records
    block.entry_count = sum(1 + len(r.items) for r in records if r.type != END)
    return encode_block(schema, block)


def cut_countries(lit, keep_codes: set) -> tuple:
    """New bytes of LIT blocks 0 and 1 with every country whose code is not in
    ``keep_codes`` cut from the country lists. Returns ({block: bytes}, report)."""
    codes = country_blocks(lit)
    removed = {b for c, b in codes.items() if c not in keep_codes}
    schema = lit.schema()
    b0, b1 = lit.decode_block(0), lit.decode_block(1)
    recs1, remap1, sizes1 = cut_block(b1, removed)
    recs0, remap0, sizes0 = cut_block(b0, removed)
    # language counts (field 64 of the root items) follow the pages they count
    root = recs0[0]
    if root.type != 1:
        raise LitError("block 0 does not start with the root record")
    for item in root.items:
        target = next(f.value for f in item if f.id == F_LIST)
        n = next((f for f in item if f.id == F_LANG_COUNT), None)
        if n is None or not n.value:
            continue
        sizes, remap = (sizes0, remap0) if target.block == 0 else (sizes1, remap1)
        if target.entry not in remap:
            raise LitError("a language's country list is empty")
        n.value = sizes[remap[target.entry]]
    out = {0: _finish(b0, recs0, remap0, schema, {1: remap1}),
           1: _finish(b1, recs1, remap1, schema, {0: remap0})}
    report = {"countries kept": len(codes) - len(removed), "countries cut": len(removed),
              "names": sum(sizes0.values()) + sum(sizes1.values())}
    return out, report


def check(lit_blocks: dict, lit, keep_codes: set) -> dict:
    """Read the cut blocks back: every name in them targets a kept country (or another
    block's entry), every letter index item points at a name of its letter group."""
    from .lit_records import decode_block
    codes = country_blocks(lit)
    kept = {b for c, b in codes.items() if c in keep_codes}
    removed = set(codes.values()) - kept
    schema = lit.schema()
    res = {"names": 0, "countries": set()}
    for b, data in lit_blocks.items():
        blk = decode_block(schema, data, b)
        for r in blk.records:
            for f in _all_refs(r):
                v = f.value
                if v.block == b and blk.entry(v.entry) is None:
                    raise LitError("block %d: reference %s lands on no entry" % (b, v))
                if v.entry == 0 and v.block in removed:
                    raise LitError("block %d still points at a cut country (%d)" % (b, v.block))
                if v.entry == 0 and v.block in kept:
                    res["countries"].add(v.block)
            if r.type == NAME_PAGE:
                res["names"] += len(r.items)
    res["countries"] = len(res["countries"])
    return res
