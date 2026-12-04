"""Streets of a country that fills many LIT blocks, updated in place (ROADMAP M6).

A larger country's destination-entry data is a chain of blocks (Luxembourg: 24) in which
every commune has its street list, the list's street records, its localities and its
postcodes, all pointing at one another (docs/LIT.md, "A country in many blocks"). This
module does not regenerate that; it makes the smallest change that brings the roads of
rebuilt routing tiles into it:

* a street the data has (same name, a record within ``MATCH_M`` of the road) keeps its
  records; a record whose position is no longer on the road moves onto it, and house
  numbers the road has in OpenStreetMap are added to the nearest record;
* a street the data lacks gets a name in the street list of the commune around it (at
  its place in the list's order, the letter indexes follow), a street record with its
  position, house numbers and crossing streets, and a place in the street set of the
  locality around it; the boxes of commune and locality widen to hold it;
* everything else stays: streets the roads no longer have, postcodes, POIs. Every
  reference in the country's blocks and in the blocks that point into them is moved to
  the new entry numbers.

Blocks keep their numbers and grow; none may pass the largest block of the file.
"""
from __future__ import annotations

import bisect
import functools
from collections import Counter, defaultdict
from typing import Optional

from .lit import LitError
from .lit_build import controls_for
from .lit_country import _TYPE_WORDS, _all_refs, house_struct
from .lit_records import Field, Record, Ref, Struct, decode_block, house_numbers
from .lit_writer import encode_block, encode_text, set_page_names
from .model import distance_m

TOWN, STREET, GROUP, PAGE, SET, INDEX, END = 3, 7, 6, 48, 49, 50, 128
PAGE_ITEMS = 50             # most names on a page
MATCH_M = 400.0             # a record of the same name this near the road is the road's
KEEP_M = 60.0               # ... and keeps its position when it is this near
NEAR_M = 1500.0             # a new street joins the commune of a street record this near
JOIN_M = 300.0              # pieces of one name this near each other are one street
PLACE_M = 2000.0            # a village address goes to a record named like the village this near
EXPAND = {"Ä": "AE", "Ö": "OE", "Ü": "UE", "ß": "SS"}
UMLAUTS = "ÄÖÜ"
PUNCTUATION = " '.,-"


def collation_key(text: str, umlauts_last: bool = False) -> list:
    """The order of the name lists: Ä, Ö, Ü as AE, OE, UE; space and punctuation before
    letters, digits after them (measured on Luxembourg's 630 lists). ``umlauts_last``:
    Ä, Ö, Ü as letters of their own after Z, the order of the Czech lists (all 6,252
    of them follow it, 19 of them break the other rule)."""
    out = []
    for ch in text:
        if umlauts_last and ch in UMLAUTS:
            out.append(100 + ord("Z") + 1 + UMLAUTS.index(ch))
            continue
        for c in EXPAND.get(ch, ch):
            if c in PUNCTUATION:
                out.append(PUNCTUATION.index(c))
            elif c.isdigit():
                out.append(200 + ord(c))
            elif "A" <= c <= "Z":
                out.append(100 + ord(c))
            else:
                out.append(50 + ord(c) % 40)
    return out


class _To:
    """A reference to a record, or to one of its items, that gets its number at the end."""
    __slots__ = ("record", "item")

    def __init__(self, record, item=None):
        self.record, self.item = record, item


class BlockTooLarge(LitError):
    """A block that would pass the largest block of the file after the update."""

    def __init__(self, block: int, size: int, limit: int):
        super().__init__("block %d would have %d bytes, more than any block of the file" % (block, size))
        self.block, self.size, self.limit = block, size, limit


class Session:
    """The decoded blocks of one country, open for changes. ``budgets``: {block: bytes}
    lower than the file's largest block, for blocks that came out too large before."""

    def __init__(self, lit, first: int, last: int, budgets: Optional[dict] = None):
        self.lit, self.first, self.last = lit, first, last
        self.blocks = {i: lit.decode_block(i) for i in range(first, last + 1)}
        self.sizes = {i: len(lit.block(i)) for i in self.blocks}
        self.limit = max(size for _, size in lit.blocks())
        self.budgets = budgets or {}
        self.key = collation_key            # see choose_collation
        self.old = {}                   # (block, old entry) -> (record, item or None)
        self.where = {}                 # id(record) -> block
        self.changed = {}               # id(record) -> record: controls to compute again
        self.raws = {}                  # id(name page) -> raw names
        self.grown = Counter()          # block -> estimated bytes added
        self.holder = {}                # id(item) -> the record that holds it now (after a page split)
        for bi, b in self.blocks.items():
            for r in b.records:
                self.where[id(r)] = bi
                self.old[(bi, r.entry)] = (r, None)
                for k, item in enumerate(r.items):
                    self.old[(bi, r.entry + 1 + k)] = (r, item)
        self.group_members = set()      # ids of the records that follow a group record
        for bi, b in self.blocks.items():
            for r in b.records:
                if r.type == GROUP:
                    for m in self.following(r, r.get(69, default=0)):
                        self.group_members.add(id(m))

    # -- reading --
    def hit(self, ref) -> tuple:
        if isinstance(ref, _To):
            record, item = ref.record, ref.item
        else:
            found = self.old.get((ref.block, ref.entry))
            if found is None:
                raise LitError("reference %s leaves the country's blocks" % ref)
            record, item = found
        return (record, item) if item is None else (self.holder.get(id(item), record), item)

    def inside(self, ref) -> bool:
        return isinstance(ref, _To) or (ref is not None and bool(ref) and self.first <= ref.block <= self.last)

    def following(self, record, n: int) -> list:
        """The n records after ``record``, on into the next block."""
        bi = self.where[id(record)]
        recs = self.blocks[bi].records
        k = next(i for i, r in enumerate(recs) if r is record) + 1
        out = []
        while len(out) < n:
            if k >= len(recs) or recs[k].type == END:
                bi += 1
                if bi > self.last:
                    raise LitError("records run past the country's last block")
                recs, k = self.blocks[bi].records, 0
                continue
            out.append(recs[k])
            k += 1
        return out

    def page_raws(self, page) -> list:
        raws = self.raws.get(id(page))
        if raws is None:
            raws, prev = [], b""
            for i in range(len(page.items)):
                raw = prev[:page.get(53, item=i, default=0)] + bytes(page.get(59, item=i, default=b""))
                raws.append(raw)
                prev = raw
            self.raws[id(page)] = raws
        return raws

    def name_text(self, page, item) -> str:
        k = next(i for i, it in enumerate(page.items) if it is item)
        return self.blocks[self.where[id(page)]].text(self.page_raws(page)[k])

    def native(self, record, xy) -> tuple:
        return self.blocks[self.where[id(record)]].native(xy)

    def stored(self, block: int, point) -> Optional[tuple]:
        b = self.blocks[block]
        x, y = round((point[0] - b.x0) / (1 << b.shift)), round((point[1] - b.y0) / (1 << b.shift))
        limit = (1 << b.coord_bits) - 1
        return (x, y) if 0 <= x <= limit and 0 <= y <= limit else None

    def room(self, block: int, need: int) -> bool:
        return self.sizes[block] + self.grown[block] + need + 256 <= self.budgets.get(block, self.limit)

    def touch(self, record, grow: int = 0) -> None:
        self.changed[id(record)] = record
        self.grown[self.where[id(record)]] += grow

    def insert_record(self, block: int, at: int, record, grow: int) -> None:
        self.blocks[block].records.insert(at, record)
        self.where[id(record)] = block
        self.touch(record, grow)

    # -- writing --
    def finish(self) -> tuple:
        """({block: bytes} of the blocks that changed, {block: {old entry: new entry}})."""
        place, item_place = {}, {}
        for bi, b in self.blocks.items():
            e = 0
            for r in b.records:
                place[id(r)] = (bi, e)
                for k, item in enumerate(r.items):
                    item_place[id(item)] = (bi, e + 1 + k)
                e += 1 + len(r.items)

        def new_ref(v):
            record, item = self.hit(v)
            at = place.get(id(record)) if item is None else item_place.get(id(item))
            if at is None:
                raise LitError("a reference points at an entry that is gone")
            return Ref(*at)

        remap = defaultdict(dict)
        for (bi, old), (record, item) in self.old.items():
            at = place.get(id(record)) if item is None else item_place.get(id(item))
            if at is None or at[0] != bi:
                raise LitError("entry %d:%d left its block" % (bi, old))
            remap[bi][old] = at[1]

        def fix(s: Struct):
            for lst in [s.fields] + s.items:
                for f in lst:
                    if isinstance(f.value, _To) or (isinstance(f.value, Ref) and self.inside(f.value)):
                        f.value = new_ref(f.value)
                    elif isinstance(f.value, Struct):
                        fix(f.value)

        out = {}
        schema = self.lit.schema()
        for bi, b in self.blocks.items():
            for r in b.records:
                fix(r)
                r.entry = place[id(r)][1]
            for r in b.records:
                if id(r) in self.changed:
                    if r.type == PAGE:
                        set_page_names(r, self.page_raws(r))
                    else:
                        r.controls = controls_for(r)
            b.entry_count = sum(1 + len(r.items) for r in b.records if r.type != END)
            data = encode_block(schema, b)
            if data != self.lit.block(bi):
                if len(data) > self.limit:
                    raise BlockTooLarge(bi, len(data), self.limit)
                out[bi] = data
        return out, {bi: {o: n for o, n in m.items() if o != n} for bi, m in remap.items() if any(o != n for o, n in m.items())}


def patch_outside(lit, remap: dict, sources) -> dict:
    """New bytes of the blocks in ``sources`` whose references into renumbered blocks move."""
    out, schema = {}, lit.schema()
    for b in sorted(sources):
        blk = lit.decode_block(b)
        changed = False
        for r in blk.records:
            for f in _all_refs(r):
                new = remap.get(f.value.block, {}).get(f.value.entry)
                if new is not None:
                    f.value = Ref(f.value.block, new)
                    changed = True
        if changed:
            out[b] = encode_block(schema, blk)
    return out


# -- lists ----------------------------------------------------------------------------------

class PagedList:
    """A sorted list: one page, or a letter index over pages. The pages are name pages
    (type 48) or, for a locality's streets, sets of names of its commune's list (type 49)."""

    def __init__(self, session: Session, head_ref, owner=None):
        self.s, self.owner = session, owner
        head, item = session.hit(head_ref)
        if item is not None:
            raise LitError("a list head is an item")
        self.head, self.indexes, self.pages = head, [], []
        if head.type in (PAGE, SET):
            self.pages = [head]
        elif head.type == INDEX:
            self.indexes = [head]
            left = head.get(101)
            for r in self._after(head):
                if r.type == INDEX:
                    self.indexes.append(r)
                elif r.type in (PAGE, SET):
                    self.pages.append(r)
                    left -= len(r.items)
                else:
                    raise LitError("a type-%d record inside a list" % r.type)
                if left <= 0:
                    break
            if left:
                raise LitError("a list's pages do not add up to its count")
        else:
            raise LitError("a list starts with a type-%d record" % head.type)
        self.kind = self.pages[0].type
        self.changed = False
        if any(p.type != self.kind for p in self.pages):
            raise LitError("a list with pages of two kinds")

    def _after(self, record):
        bi = self.s.where[id(record)]
        recs = self.s.blocks[bi].records
        k = next(i for i, r in enumerate(recs) if r is record) + 1
        while True:
            if k >= len(recs) or recs[k].type == END:
                bi += 1
                if bi > self.s.last:
                    return
                recs, k = self.s.blocks[bi].records, 0
                continue
            yield recs[k]
            k += 1

    def members(self, page) -> list:
        """The fields of a set that name its members, one per item."""
        return [f for f in page.fields if f.id == 86]

    def text(self, page, k: int) -> str:
        if self.kind == PAGE:
            return self.s.blocks[self.s.where[id(page)]].text(self.s.page_raws(page)[k])
        record, item = self.s.hit(self.members(page)[k].value)
        return self.s.name_text(record, item)

    def entries(self) -> list:
        """[(text, page, item)] in list order."""
        return [(self.text(p, k), p, item) for p in self.pages for k, item in enumerate(p.items)]

    def simple(self) -> bool:
        """Only what this module writes: plain names or members, one target each."""
        for p in self.pages:
            if self.kind == PAGE:
                if p.controls[0] & 0x06 or any([(f.id, f.sub) for f in it] != [(53, 0), (59, 0), (60, 0)] for it in p.items):
                    return False
            else:
                if len(self.members(p)) != len(p.items) or any(len(it) != 1 or it[0].id != 60 for it in p.items) \
                        or any(f.id not in (56, 102, 86) for f in p.fields):
                    return False
        return True

    # -- the letter indexes --
    def _prefix(self, index) -> str:
        raw = index.get(81)
        return self.s.blocks[self.s.where[id(index)]].text(raw) if raw else ""

    def index_content(self) -> list:
        """What each index holds by the rule: [(index, count, first, [(letter, target)])];
        a target is (record, item or None). An index lists the letters that follow its
        prefix, in list order; a letter leads to its own index if it has one, else to the
        page that starts with its first name, else to that name."""
        entries = self.entries()
        prefixes = {self._prefix(ix): ix for ix in self.indexes}
        out = []
        for ix in self.indexes:
            p = self._prefix(ix)
            group = [e for e in entries if e[0].startswith(p)]
            letters, seen = [], set()
            for text, page, item in group:
                if len(text) <= len(p) or text[len(p)] in seen:
                    continue
                seen.add(text[len(p)])
                sub = prefixes.get(p + text[len(p)])
                target = (sub, None) if sub is not None else ((page, None) if page.items[0] is item else (page, item))
                letter = ord(text[len(p)])      # stored as a number below 0x80, else as one byte
                letters.append((letter if letter < 0x80 else bytes((letter,)), target))
            out.append((ix, len(group), (group[0][1], group[0][2]) if group else None, letters))
        return out

    def index_matches(self) -> bool:
        for ix, count, first, letters in self.index_content():
            if ix.get(101) != count or first is None or self.s.hit(ix.get(45)) != first:
                return False
            have = [(ix.get(83, item=i), self.s.hit(ix.get(60, item=i))) for i in range(len(ix.items))]
            if [(l, (id(t[0]), id(t[1]))) for l, t in have] != [(l, (id(t[0]), id(t[1]))) for l, t in letters]:
                return False
        return True

    def write_indexes(self) -> None:
        for ix, count, first, letters in self.index_content():
            if any([(f.id, f.sub) for f in it] != [(83, 0), (60, 0)] for it in ix.items):
                raise LitError("unexpected letter-index item")
            before = len(ix.items)
            for f in ix.fields:
                if f.id == 101:
                    f.value = count
                elif f.id == 45:
                    f.value = _To(*first)
            old = {ix.get(83, item=i): ix.items[i] for i in range(len(ix.items))}
            items = []
            for letter, target in letters:
                item = old.get(letter) or [Field(83, 0, letter), Field(60, 0, None)]
                item[1].value = _To(*target)
                items.append(item)
            gone = [it for it in ix.items if not any(it is x for x in items)]
            if gone:
                raise LitError("a letter left its index")
            ix.items[:] = items
            self.s.touch(ix, 4 * (len(items) - before))

    # -- adding --
    def insert(self, text: str, make) -> Optional[tuple]:
        """Add an entry at its place in the order. ``make(page)`` returns (member value or
        raw name, target value). Returns (page, item), or None when there is no room."""
        entries = self.entries()
        keys = [self.s.key(e[0]) for e in entries]
        at = bisect.bisect_right(keys, self.s.key(text))
        if at < len(entries):
            page = entries[at][1]
            k = next(i for i, it in enumerate(page.items) if it is entries[at][2])
            if k == 0 and at > 0 and len(entries[at - 1][1].items) < PAGE_ITEMS and len(page.items) >= PAGE_ITEMS:
                page = entries[at - 1][1]
                k = len(page.items)
        else:
            page, k = self.pages[-1], len(self.pages[-1].items)
        if len(page.items) >= PAGE_ITEMS:
            if not self.indexes and not self._index():
                return None             # a single page or set that is full
            page, k = self._split(page, k)
            if page is None:
                return None
        block = self.s.where[id(page)]
        first, target = make(page)
        if first is None:
            return None
        if self.kind == PAGE:
            if not self.s.room(block, len(first) + 6):
                return None
            item = [Field(53, 0, 0), Field(59, 0, b""), Field(60, 0, target)]
            page.items.insert(k, item)
            self.s.page_raws(page).insert(k, first)
            self.s.touch(page, len(first) + 6)
            self.changed = True
        else:
            if not self.s.room(block, 10):
                return None
            item = [Field(60, 0, target)]
            members = self.members(page)
            at = lambda f: next(i for i, x in enumerate(page.fields) if x is f)
            pos = at(members[k]) if k < len(members) else (at(members[-1]) + 1 if members else len(page.fields))
            page.fields.insert(pos, Field(86, 0, first))
            page.items.insert(k, item)
            self.s.touch(page, 10)
            self.changed = True
        return page, item

    def _index(self) -> bool:
        """A letter index for a list that was one page and is full: the index becomes the
        head of the list and the owner of its pages."""
        page = self.pages[0]
        block = self.s.where[id(page)]
        if self.kind != PAGE or self.owner is None or self.owner.get(54, 7) is None or not self.s.room(block, 64):
            return False
        index = Record(INDEX, [Field(56, 0, 1), Field(102, 0, _To(self.owner)), Field(101, 0, len(page.items)),
                               Field(45, 0, _To(page, page.items[0]))], [])
        recs = self.s.blocks[block].records
        self.s.insert_record(block, next(i for i, r in enumerate(recs) if r is page), index, 16)
        for f in page.fields:
            if f.id == 102:
                f.value = _To(index)
            elif f.id == 56:
                f.value = 0
        page.controls[0] &= ~1          # field 56 is bit 0 of a name page's type byte
        for f in self.owner.fields:
            if f.id == 54 and f.sub == 7:
                f.value = _To(index)
        self.s.touch(page)
        self.head, self.indexes, self.changed = index, [index], True
        return True

    def _split(self, page, k: int) -> tuple:
        """Two pages for a full one; returns the page and position for entry ``k``."""
        block = self.s.where[id(page)]
        if not self.s.room(block, 16):
            return None, None
        half = len(page.items) // 2
        new = Record(page.type, [Field(f.id, f.sub, f.value) for f in page.fields if f.id != 86], page.items[half:])
        new.controls = list(page.controls)
        del page.items[half:]
        for item in new.items:
            self.s.holder[id(item)] = new
        if self.kind == PAGE:
            raws = self.s.page_raws(page)
            self.s.raws[id(new)] = raws[half:]
            del raws[half:]
        else:
            members = self.members(page)
            for f in members[half:]:
                page.fields.remove(f)
                new.fields.append(f)
        recs = self.s.blocks[block].records
        self.s.insert_record(block, next(i for i, r in enumerate(recs) if r is page) + 1, new, 8)
        self.s.touch(page)
        self.pages.insert(next(i for i, p in enumerate(self.pages) if p is page) + 1, new)
        self.changed = True
        return (page, k) if k <= half else (new, k - half)


# -- the country's streets ------------------------------------------------------------------

class Commune:
    def __init__(self, session: Session, record):
        self.s, self.record = session, record
        self.streets = PagedList(session, record.get(54, 7), record)
        self.usable = self.streets.kind == PAGE and self.streets.simple() and self.streets.index_matches()
        self.names = []                 # (text, page, item, [street records])
        for text, page, item in self.streets.entries():
            self.names.append((text, page, item, self._records(item[-1].value)))
        self.localities = []            # (locality record, PagedList or None)
        self.sets_of = defaultdict(list)    # id(street record) -> [index into localities]
        ref, seen = record.get(521), set()
        while ref and ref not in seen:
            seen.add(ref)
            loc, _ = session.hit(ref)
            lst = None
            head = loc.get(54, 7)
            if head and session.inside(head) and session.hit(head)[0].type in (SET, INDEX):
                try:
                    lst = PagedList(session, head)
                except LitError:
                    lst = None
                if lst is not None and not (lst.kind == SET and lst.simple() and lst.index_matches()):
                    lst = None
            if lst is not None:
                for page in lst.pages:
                    for item in page.items:
                        for r in self._records(item[0].value):
                            self.sets_of[id(r)].append(len(self.localities))
            self.localities.append((loc, lst))
            ref = loc.get(520)

    def _records(self, ref, depth: int = 0) -> list:
        """The street records a name, a group or a set leads to."""
        if ref is None or not self.s.inside(ref) or depth > 4:
            return []
        r, item = self.s.hit(ref)
        if item is not None:
            return []
        if r.type == STREET:
            return [r]
        if r.type == GROUP:
            out = []
            for m in self.s.following(r, r.get(69, default=0)):
                out += [m] if m.type == STREET else self._records(_To(m), depth + 1)
            return out
        if r.type == SET:
            return [x for it in r.items for x in self._records(it[-1].value, depth + 1)]
        return []


def choose_collation(session: Session, found: list):
    """Set ``session.key`` to the order the country's own lists follow: the one of
    ``collation_key`` under which none of them is out of order (Luxembourg's rule when
    both or neither fit)."""
    def fits(key):
        return all(all(key(a[0]) <= key(b[0]) for a, b in zip(c.names, c.names[1:])) for c in found)
    last = functools.partial(collation_key, umlauts_last=True)
    session.key = last if not fits(collation_key) and fits(last) else collation_key
    return session.key


def communes(session: Session) -> list:
    return [Commune(session, r) for b in session.blocks.values() for r in list(b.records)
            if r.type == TOWN and r.get(57) == 1 and r.get(54, 7) is not None and session.inside(r.get(54, 7))]


def _numbers(record) -> Optional[set]:
    """The house numbers of a street record; None when they are stored in a form this
    module does not rewrite (explicit ranges, letters)."""
    hn = record.get(52, 10)
    if hn is None:
        return set()
    plain = [(139, 0), (515, 0)]            # an item of the packed form: field 139 = 0, then the number
    if any(f.value for f in hn.fields) or any([(f.id, f.value if f.id == 139 else 0) for f in it] != plain for it in hn.items):
        return None
    out = set()
    for a, b, step in house_numbers(hn):
        if b - a > 20000:
            return None
        out.update(range(a, b + 1, step))
    return out


def osm_streets(roads: list, addresses: list) -> list:
    """The named streets of built roads: [{"name", "key", "points", "nodes", "numbers":
    [(point, number)], "crossing": {keys}}]. Pieces of one name that touch, or lie within
    ``JOIN_M`` of each other, are one street."""
    from .model_osm import normalize_name
    by_key = defaultdict(list)
    at_node = defaultdict(set)
    for a, b, word, pair, tags in roads:
        if tags and tags.get("name") and a != b:
            key = normalize_name(tags["name"])
            if key:
                by_key[key].append((a, b, tags["name"]))
                at_node[a].add(key)
                at_node[b].add(key)
    cell = 400
    out, where = [], defaultdict(list)
    for key, segs in by_key.items():
        parent = {}

        def find(x):
            while parent.setdefault(x, x) != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        grid = defaultdict(list)
        for a, b, _ in segs:
            parent[find(a)] = find(b)
            for p in (a, b):
                grid[(p[0] // cell, p[1] // cell)].append(p)
        for (cx, cy), pts in grid.items():
            for gx in (cx - 1, cx, cx + 1):
                for gy in (cy - 1, cy, cy + 1):
                    for q in grid.get((gx, gy), ()):
                        if find(q) != find(pts[0]) and any(distance_m(p, q) <= JOIN_M for p in pts):
                            parent[find(q)] = find(pts[0])
        groups = defaultdict(list)
        for a, b, name in segs:
            groups[find(a)].append((a, b, name))
        for members in groups.values():
            nodes = {p for a, b, _ in members for p in (a, b)}
            names = Counter(name for _, _, name in members)
            street = {"name": names.most_common(1)[0][0], "key": key, "points": sorted(nodes), "nodes": nodes,
                      "segments": [(a, b) for a, b, _ in members],
                      "numbers": [], "crossing": {k for n in nodes for k in at_node[n]} - {key}}
            for p in nodes:
                where[(key, p[0] // cell, p[1] // cell)].append((p, len(out)))
            out.append(street)
    for point, street, number in addresses:
        key = normalize_name(street)
        best = None
        cx, cy = point[0] // cell, point[1] // cell
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for p, i in where.get((key, gx, gy), ()):
                    d = distance_m(point, p)
                    if d <= JOIN_M and (best is None or d < best[0]):
                        best = (d, i)
        if best:
            out[best[1]]["numbers"].append((point, number))
    return out


def _nearest(points: list, p) -> tuple:
    best = min(points, key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)
    return distance_m(best, p), best


class _Roads:
    """Is there a road near a point?"""

    def __init__(self, roads: list, cell: int = 128):
        self.cell = cell
        self.grid = defaultdict(list)
        for a, b, word, pair, tags in roads:
            for gx in range(min(a[0], b[0]) // cell, max(a[0], b[0]) // cell + 1):
                for gy in range(min(a[1], b[1]) // cell, max(a[1], b[1]) // cell + 1):
                    self.grid[(gx, gy)].append((a, b))

    def near(self, p, metres: float) -> bool:
        reach = int(metres // self.cell) + 1
        cx, cy = p[0] // self.cell, p[1] // self.cell
        segments = [sg for gx in range(cx - reach, cx + reach + 1) for gy in range(cy - reach, cy + reach + 1)
                    for sg in self.grid.get((gx, gy), ())]
        return bool(segments) and _nearest_on(segments, p)[0] <= metres


def _nearest_on(segments: list, p) -> tuple:
    """(metres, the point) of the road nearest to ``p``."""
    best = None
    for a, b in segments:
        dx, dy = b[0] - a[0], b[1] - a[1]
        ll = dx * dx + dy * dy
        t = 0.0 if ll == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ll))
        q = (a[0] + t * dx, a[1] + t * dy)
        d = (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2
        if best is None or d < best[0]:
            best = (d, q)
    return distance_m(best[1], p), (round(best[1][0]), round(best[1][1]))


def update_streets(lit, first: int, last: int, roads: list, addresses: list, incoming: dict,
                   report: Optional[dict] = None, places: list = (), budgets: Optional[dict] = None) -> dict:
    """New bytes of every block that changes when the streets of ``roads`` (built roads:
    ``osm_xac.build_group``'s ``report[tile]["roads"]``) and the house numbers of
    ``addresses`` (``osm_house_numbers.address_points``) are brought into the country in
    blocks ``first`` … ``last``. ``incoming``: ``lit_country.incoming_index``.
    ``places``: addresses of villages without street names
    (``osm_house_numbers.place_points``); each number goes to the nearest street record
    named like its place, within ``PLACE_M`` (the disc's street for such a village).
    ``budgets``: see ``Session``."""
    from .model_osm import normalize_name
    from .street_names import disc_text
    report = report if report is not None else {}
    count = Counter()
    s = Session(lit, first, last, budgets)
    all_communes = communes(s)
    choose_collation(s, all_communes)
    by_key = defaultdict(list)          # normalized name -> [(commune, name entry index, record, native position)]
    cell = 2000
    grid = defaultdict(list)            # all street records by place
    for c in all_communes:
        for i, (text, page, item, records) in enumerate(c.names):
            for r in records:
                pos = s.native(r, r.get(34))
                by_key[normalize_name(text)].append((c, i, r, pos))
                grid[(pos[0] // cell, pos[1] // cell)].append((pos, c, r))
    count["communes"], count["lists_not_usable"] = len(all_communes), sum(1 for c in all_communes if not c.usable)
    count["street_names"] = sum(len(c.names) for c in all_communes)
    streets = osm_streets(roads, addresses)
    count["osm_streets"] = len(streets)
    all_roads = _Roads(roads)

    new_item = {}                       # (id(commune), key) -> _To of the new name
    numbered = set()                    # ids of the records that got house numbers
    added = []                          # (street, commune, name ref, record)
    for st in streets:
        near = [(d, c, i, r, pos) for c, i, r, pos in by_key.get(st["key"], ())
                for d in [_nearest_on(st["segments"], pos)[0]] if d <= MATCH_M]
        if near:
            count["matched"] += 1
            for d, c, i, r, pos in near:
                if d > KEEP_M and not all_roads.near(pos, KEEP_M):
                    spot = s.stored(s.where[id(r)], _nearest_on(st["segments"], pos)[1])
                    if spot is not None:
                        for f in r.fields:
                            if f.id == 34:
                                f.value = spot
                        s.touch(r)
                        count["positions_moved"] += 1
            # house numbers the records lack, each to the record nearest to it
            have = {id(r): _numbers(r) for _, _, _, r, _ in near}
            known = set().union(*[v for v in have.values() if v])
            extra = defaultdict(set)
            for point, number in st["numbers"]:
                if number in known or number >= 1 << 20:
                    continue
                d, c, i, r, pos = min(near, key=lambda n: distance_m(n[4], point))
                if have[id(r)] is None:
                    count["numbers_not_added"] += 1
                else:
                    extra[id(r)].add(number)
            for d, c, i, r, pos in near:
                more = extra.get(id(r))
                if not more or id(r) in numbered:
                    continue
                if not s.room(s.where[id(r)], 2 * len(more) + 4):
                    count["numbers_not_added"] += len(more)
                    continue
                hs = house_struct(have[id(r)] | more)
                r.fields = [f for f in r.fields if not (f.id == 52 and f.sub == 10)] + [Field(52, 10, hs)]
                s.touch(r, 2 * len(more) + 4)
                count["numbers_added"] += len(more)
                count["records_with_new_numbers"] += 1
                numbered.add(id(r))
            continue

        # a street the data lacks
        centre = (sum(p[0] for p in st["points"]) / len(st["points"]), sum(p[1] for p in st["points"]) / len(st["points"]))
        anchor = _nearest(st["points"], centre)[1]
        best = None
        cx, cy = anchor[0] // cell, anchor[1] // cell
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for pos, c, r in grid.get((gx, gy), ()):
                    d = _nearest(st["points"], pos)[0]
                    if d <= NEAR_M and (best is None or d < best[0]):
                        best = (d, c, r)
        text = disc_text(st["name"])
        plain = text.replace(",", " ").split()
        if best is None:
            count["new_far_from_any_street"] += 1
            continue
        if not plain or all(w in _TYPE_WORDS for w in plain) or any(w in text for w in ("PARKING", "ENTREE", "SORTIE")):
            count["new_not_an_address"] += 1
            continue
        _, c, neighbour = best
        if not c.usable:
            count["new_list_not_usable"] += 1
            continue
        if any(t == text or normalize_name(t) == st["key"] for t, _, _, _ in c.names):
            count["new_same_name_elsewhere_in_commune"] += 1
            continue
        # the street record: before the record of the next name in the list
        keys = [s.key(n[0]) for n in c.names]
        at = bisect.bisect_right(keys, s.key(text))
        spot_record = None
        for text2, page2, item2, records2 in c.names[at:]:
            if not s.inside(item2[-1].value):
                continue
            target, sub = s.hit(item2[-1].value)
            if sub is None and target.type in (STREET, GROUP) and id(target) not in s.group_members:
                spot_record = target
                break
        after = 0
        if spot_record is None:         # the last name of the list: after the record of a name before it
            for text2, page2, item2, records2 in reversed(c.names[:at]):
                if not s.inside(item2[-1].value):
                    continue
                target, sub = s.hit(item2[-1].value)
                if sub is None and target.type == STREET and id(target) not in s.group_members:
                    spot_record, after = target, 1
                    break
        if spot_record is None:
            count["new_no_place_for_record"] += 1
            continue
        block = s.where[id(spot_record)]
        position = s.stored(block, anchor)
        numbers = {n for _, n in st["numbers"] if n < 1 << 20}
        hs = house_struct(numbers) if numbers else None
        need = 10 + (2 * len(numbers) + 4 if hs else 0)
        if position is None:
            count["new_outside_the_block_area"] += 1
            continue
        if not s.room(block, need):
            count["new_no_room"] += 1
            continue
        record = Record(STREET, [Field(34, 0, position), Field(85, 0, 0)] + ([Field(52, 10, hs)] if hs else []), [])
        why = []
        name_page = c.streets.insert(text, lambda page: (_encode(s, page, text, why), _To(record)))
        if name_page is None:
            count["new_name_not_writable" if why else "new_no_room"] += 1
            continue
        recs = s.blocks[block].records
        s.insert_record(block, next(i for i, r in enumerate(recs) if r is spot_record) + after, record, need)
        c.names.insert(at, (text, name_page[0], name_page[1], [record]))
        new_item[(id(c), st["key"])] = name_ref = _To(*name_page)
        added.append((st, c, name_ref, record))
        count["added"] += 1
        count["added_with_numbers"] += 1 if hs else 0
        _widen(s, c.record, anchor)
        # the localities the neighbouring street belongs to
        for li in c.sets_of.get(id(neighbour), ()):
            loc, lst = c.localities[li]
            if lst.insert(text, lambda page: (_To(*name_page), _To(record))) is None:
                count["locality_set_full"] += 1
            else:
                count["added_to_locality"] += 1
                _widen(s, loc, anchor)

    # addresses of villages without street names: on the record named like the village
    extra = defaultdict(set)
    for point, place, number in places:
        if number >= 1 << 20:
            continue
        near = [(distance_m(pos, point), r) for c, i, r, pos in by_key.get(normalize_name(place), ())]
        near = [n for n in near if n[0] <= PLACE_M]
        if not near:
            count["place_numbers_without_record"] += 1
            continue
        extra[id(min(near, key=lambda n: n[0])[1])].add(number)
    records_by_id = {id(r): r for keyed in by_key.values() for _, _, r, _ in keyed}
    for rid, more in extra.items():
        r = records_by_id[rid]
        have = _numbers(r)
        if have is None:
            count["numbers_not_added"] += len(more)
            continue
        more = more - have
        if not more:
            continue
        if not s.room(s.where[rid], 2 * len(more) + 4):
            count["numbers_not_added"] += len(more)
            continue
        hs = house_struct(have | more)
        r.fields = [f for f in r.fields if not (f.id == 52 and f.sub == 10)] + [Field(52, 10, hs)]
        s.touch(r, 2 * len(more) + 4)
        count["place_numbers_added"] += len(more)
        count["place_records_with_new_numbers"] += 1

    # crossings of the new streets, both ways
    for st, c, name_ref, record in added:
        for key in sorted(st["crossing"]):
            other = new_item.get((id(c), key))
            other_record = None
            if other is not None:
                other_record = next(r for x, cc, ref, r in added if ref is other)
            else:
                hits = [(i, n) for i, n in enumerate(c.names) if normalize_name(n[0]) == key and n[3]]
                if len(hits) == 1:
                    other = _To(hits[0][1][1], hits[0][1][2])
                    other_record = min(hits[0][1][3], key=lambda r: _nearest(st["points"], s.native(r, r.get(34)))[0])
            if other is None:
                continue
            if _add_crossing(s, record, other):
                count["crossings"] += 1
            if other_record is not None:
                _add_crossing(s, other_record, name_ref)

    # lists that changed: letter indexes, and the towns' "last name" references
    for c in all_communes:
        for owner, lst in [(c.record, c.streets)] + [x for x in c.localities if x[1] is not None]:
            if not lst.changed:
                continue
            if lst.indexes:
                lst.write_indexes()
            last_page = lst.pages[-1]
            last_name = _To(last_page, last_page.items[-1])
            same = owner.get(42, 7) == owner.get(43, 7)
            for f in owner.fields:
                if f.id == 43 and f.sub == 7 or (same and f.id == 42 and f.sub == 7):
                    f.value = last_name
    blocks, remap = s.finish()
    sources = set()
    for b in remap:
        sources |= set(incoming.get(b, ()))
    outside = patch_outside(lit, remap, {b for b in sources if not first <= b <= last})
    count["blocks_changed"], count["blocks_outside_changed"] = len(blocks), len(outside)
    count["largest_block"] = max(len(d) for d in blocks.values()) if blocks else 0
    blocks.update(outside)
    report.update(count)
    report["renumbered"] = remap
    return blocks


def _add_crossing(s: Session, record, name_ref) -> bool:
    """List the street named by ``name_ref`` as a crossing of ``record``, at its place: a
    record's crossings are in the order of the street list."""
    if any(len(it) != 1 or it[0].id != 86 or not s.inside(it[0].value) for it in record.items) \
            or not s.room(s.where[id(record)], 3):
        return False
    target = s.hit(name_ref)
    if any(s.hit(it[0].value) == target for it in record.items):
        return False
    key = s.key(s.name_text(*target))
    at = sum(1 for it in record.items if s.key(s.name_text(*s.hit(it[0].value))) <= key)
    record.items.insert(at, [Field(86, 0, name_ref)])
    s.touch(record, 3)
    return True


def _widen(s: Session, town, point) -> None:
    """A town's box (fields 62 and 61) reaches a new street of the town."""
    spot = s.stored(s.where[id(town)], point)
    low, high = town.get(62), town.get(61)
    if spot is None or low is None or high is None:
        return
    for f in town.fields:
        if f.id == 62:
            f.value = (min(low[0], spot[0]), min(low[1], spot[1]))
        elif f.id == 61:
            f.value = (max(high[0], spot[0]), max(high[1], spot[1]))


def _encode(s: Session, page, text: str, why: Optional[list] = None) -> Optional[bytes]:
    block = s.blocks[s.where[id(page)]]
    raw = encode_text(block.tokens, text)
    if block.text(raw) == text:
        return raw
    if why is not None:
        why.append(text)
    return None


def country_blocks(lit, name: str) -> tuple:
    """(first, last) block of the country called ``name`` in the LIT's English list."""
    from .lit_records import iter_names
    root = lit.decode_block(0).records[0]
    english = next(it for it in root.items if bytes(next(f.value for f in it if f.id == 55)) == b"eng")
    starts = {}
    for text, target, _, _, _ in iter_names(lit, next(f.value for f in english if f.id == 60), {}):
        starts[target.block] = text
    order = sorted(starts)
    first = next(b for b in order if starts[b] == name)
    later = [b for b in order if b > first]
    if later:
        return first, later[0] - 1
    directory = root.get(74)            # the POI category directory follows the last country
    return first, directory.block - 1


def lit_for_tiles(lit, country: str, report: dict, osm, incoming: dict) -> dict:
    """New LIT blocks for ``country`` (its name in the English country list) from the
    roads of a ``build_group`` report and the address points of ``osm``; the result is
    read back and compared (``check_update``). ``report["entry"]`` gets the counts."""
    from .gdb_country import built_roads
    from .osm_house_numbers import address_points, place_points
    first, last = country_blocks(lit, country)
    roads, addresses, places = built_roads(report), address_points(osm, places=False), place_points(osm)
    # a block that comes out larger than the file's largest is done again with a lower
    # budget, so that additions to it stop earlier (they are counted as not added)
    budgets = {}
    for attempt in range(8):
        stats = {}
        try:
            blocks = update_streets(lit, first, last, roads, addresses, incoming, stats, places=places, budgets=budgets)
            break
        except BlockTooLarge as e:
            budgets[e.block] = budgets.get(e.block, e.limit) - (e.size - e.limit) - 256
    else:
        raise LitError("blocks too large after %d attempts: %s" % (attempt + 1, sorted(budgets)))
    stats["blocks_held_back"] = dict(budgets)
    report["entry"] = stats
    stats["check"] = check_update(lit, first, last, blocks, stats["renumbered"])
    return blocks


# -- checking a result ----------------------------------------------------------------------

class Patched:
    """A LIT with some blocks replaced, for reading a result back before it is written."""

    def __init__(self, lit, new_blocks: dict):
        self.lit, self.new = lit, new_blocks
        self.header = lit.header

    def schema(self):
        return self.lit.schema()

    def block(self, index: int) -> bytes:
        return self.new.get(index) or self.lit.block(index)

    def blocks(self) -> list:
        return [(off, len(self.new[i]) if i in self.new else size) for i, (off, size) in enumerate(self.lit.blocks())]

    def decode_block(self, index: int):
        return decode_block(self.schema(), self.new[index], index) if index in self.new else self.lit.decode_block(index)


def check_update(lit, first: int, last: int, new_blocks: dict, remap: dict) -> dict:
    """Read an ``update_streets`` result back and compare it with the original: every old
    entry is the same thing at its new number, every reference in and into the country
    lands on an entry, the lists are in order with indexes that follow the rule, and no
    street lost a house number or a crossing. Raises ``LitError`` on a fault; returns
    counts."""
    after_lit = Patched(lit, new_blocks)
    old, new = Session(lit, first, last), Session(after_lit, first, last)
    count = Counter()

    def sig(s: Session, record, item):
        return (record.type, item is None, s.name_text(record, item) if record.type == PAGE and item is not None else None)

    for (b, e), (record, item) in old.old.items():
        hit = new.old.get((b, remap.get(b, {}).get(e, e)))
        if hit is None or sig(old, record, item) != sig(new, *hit):
            raise LitError("entry %d:%d is not the same thing after the update" % (b, e))
        count["old_entries_in_place"] += 1
    outside = {}

    def exists(ref) -> bool:
        if first <= ref.block <= last:
            return (ref.block, ref.entry) in new.old
        if ref.block not in outside:
            outside[ref.block] = after_lit.decode_block(ref.block)
        return outside[ref.block].entry(ref.entry) is not None

    for bi, b in new.blocks.items():
        if b.entry_count != sum(1 + len(r.items) for r in b.records if r.type != END):
            raise LitError("block %d: entry count" % bi)
        for r in b.records:
            for f in _all_refs(r):
                if f.value:
                    if not exists(f.value):
                        raise LitError("block %d entry %d: reference %s leads nowhere" % (bi, r.entry, f.value))
                    count["references_inside"] += 1
    for bi in sorted(b for b in new_blocks if not first <= b <= last):
        before, after = lit.decode_block(bi), after_lit.decode_block(bi)
        refs_a = [f.value for r in before.records for f in _all_refs(r)]
        refs_b = [f.value for r in after.records for f in _all_refs(r)]
        if len(refs_a) != len(refs_b):
            raise LitError("block %d: references lost" % bi)
        for a, b in zip(refs_a, refs_b):
            want = Ref(a.block, remap.get(a.block, {}).get(a.entry, a.entry)) if a else a
            if b != want:
                raise LitError("block %d: reference %s became %s" % (bi, a, b))
            count["references_from_outside"] += 1 if a and first <= a.block <= last else 0

    before, after = {id(c.record): c for c in communes(old)}, communes(new)
    new.key = choose_collation(old, list(before.values()))
    for c in after:
        keys = [new.key(n[0]) for n in c.names]
        if keys != sorted(keys) or not c.usable:
            raise LitError("a street list is out of order or its index does not follow the rule")
        if any(not n[3] for n in c.names if new.inside(n[2][-1].value)):
            raise LitError("a street name without a street record")
        for owner, lst in [(c.record, c.streets)] + list(c.localities):
            if lst is None:
                continue
            last_page = lst.pages[-1]
            if new.hit(owner.get(43, 7)) != (last_page, last_page.items[-1]):
                raise LitError("a town's last-name reference is not the last name")
            if lst.kind == SET:
                members = [(f.value.block, f.value.entry) for p in lst.pages for f in lst.members(p)]
                if members != sorted(members):
                    raise LitError("a locality's streets are not in the order of the commune's list")
        count["names"] += len(c.names)
        count["street_records"] += len({id(r) for n in c.names for r in n[3]})
        count["locality_sets"] += sum(1 for _, lst in c.localities if lst is not None)
        count["names_in_locality_sets"] += sum(len(p.items) for _, lst in c.localities if lst is not None for p in lst.pages)
    count["communes"] = len(after)
    if len(after) != len(before):
        raise LitError("communes lost")
    for (b, e), (record, item) in old.old.items():
        if record.type != STREET or item is not None:
            continue
        now, _ = new.old[(b, remap.get(b, {}).get(e, e))]
        had, has = _numbers(record), _numbers(now)
        if had is not None and (has is None or not had <= has):
            raise LitError("street record %d:%d lost house numbers" % (b, e))
        count["house_numbers"] += len(has or ())
        count["house_numbers_before"] += len(had or ())
        crossed = {new.hit(Ref(v.block, remap.get(v.block, {}).get(v.entry, v.entry)))[1] is not None and
                   (v.block, remap.get(v.block, {}).get(v.entry, v.entry)) for it in record.items for v in [it[0].value]
                   if it[0].id == 86 and old.inside(v)}
        crosses = {(it[0].value.block, it[0].value.entry) for it in now.items if it[0].id == 86}
        if not {x for x in crossed if x} <= crosses:
            raise LitError("street record %d:%d lost a crossing" % (b, e))
        was = [(it[0].value.block, it[0].value.entry) for it in record.items if it[0].id == 86]
        order = [(it[0].value.block, it[0].value.entry) for it in now.items if it[0].id == 86]
        if was == sorted(was) and order != sorted(order):
            raise LitError("street record %d:%d: crossings out of order" % (b, e))
    count["blocks"] = len(new_blocks)
    count["largest_block"] = max(len(d) for d in new_blocks.values())
    return dict(count)
