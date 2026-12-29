"""A country that outgrows its destination-entry blocks moves to new blocks at the end of
the LIT (ROADMAP M6, docs/LIT.md "New block numbers").

The records of a country are one run of blocks (``lit_update``), and an update can only
spread them over the blocks the run has. NAVTEQ had almost no streets in Albania, Bosnia,
Serbia and Montenegro and North Macedonia (one to four blocks each), so their streets
from OpenStreetMap do not fit. Every reference names a block by its number, so a block
cannot be put in between; a run can be **appended**:

* the country's blocks are copied, in order, to the block numbers after the last block
  of the file, each reference inside the run moved by the same distance, and empty
  blocks follow them for the update to spread into (``relocate``);
* every block that points into the run (the country lists in blocks 0 and 1, the POI
  blocks that point back at names, the global POI index: ``incoming_index``) is patched
  to the new numbers, and the country table in block 1 (raw tables with id 7000, whose
  rows start with the country's first block and entry) names the new first block in
  every row that named the old one;
* the old blocks stay as they were, unreferenced, so that anything that still reads
  them finds what it found before.

Firmware (V19 application, Dec 12): the country table is read in one place,
``0c437b98``, which looks a row up by the XAC country id (row bytes 4-5) and takes the
country record's block and entry from bytes 0-3 (used by ``CISGdbLitLocDescTransform``
and the voice-entry list handler); the main directory allocates one 8-byte slot per 256
blocks for any count up to 2^24 (``0c1c71a8``). Nothing found takes a country's extent
from block numbers. The 44,401 blocks of V19 fill 174 directories, which hold 44,544,
so up to 143 blocks are added without a new directory.
"""
from __future__ import annotations

from typing import Optional

from .lit import LitError, TokenTable
from .lit_country import _all_refs
from .lit_records import Ref, decode_block
from .lit_writer import encode_block

COUNTRY_TABLE_ID = 7000
END = 128


def block_count(lit) -> int:
    return len(lit.blocks())


def _moved(first: int, last: int, at: int):
    return lambda b: at + b - first if first <= b <= last else b


def _move_refs(block, move) -> None:
    for r in block.records:
        for f in _all_refs(r):
            if f.value and move(f.value.block) != f.value.block:
                f.value = Ref(move(f.value.block), f.value.entry)


def empty_block(like, index: int):
    """A block with no records (only the end marker), on the grid of block ``like``."""
    from copy import deepcopy
    from .lit_records import Block
    end = [r for r in like.records if r.type == END]
    if len(end) != 1:
        raise LitError("block %d has no end marker" % like.index)
    marker = deepcopy(end[0])
    marker.entry = 0
    return Block(index, 0, like.shift, like.coord_bits, like.x0, like.y0, TokenTable({}, 0), [marker])


def patch_country_table(block, first: int, new_first: int) -> int:
    """The rows of the country table (raw tables with id 7000 in ``block``) that start with
    ``first`` start with ``new_first``. Returns the number of rows changed."""
    n = 0
    for r in block.records:
        if r.type == 24 and r.get(33) == COUNTRY_TABLE_ID:
            for f in r.fields:
                if f.id == 32:
                    v = bytes(f.value)
                    if int.from_bytes(v[0:2], "big") == first:
                        f.value = new_first.to_bytes(2, "big") + v[2:]
                        n += 1
    return n


def _each_by_itself(lit, fn, blocks: list, weight: Optional[dict] = None) -> list:
    """[``fn(some of blocks)``], the blocks in their order: in worker processes where
    ``lit_update`` has them (``lit_update.WORKERS``), else ``[fn(blocks)]``. For work
    that takes each block by itself and gives back bytes or counts."""
    from . import lit_update
    if not lit_update._forked(len(blocks)):
        return [fn(blocks)]
    if weight is None:
        sizes = [size for _, size in lit.blocks()]
        weight = {b: sizes[b] for b in blocks if b < len(sizes)}
    return lit_update._in_jobs(fn, blocks, weight=weight)


def relocate(lit, first: int, last: int, extra: int, incoming: dict) -> tuple:
    """The country in blocks ``first`` ... ``last`` of ``lit`` copied to the blocks after the
    last one, with ``extra`` empty blocks after it. Returns ({block: bytes} of the new
    blocks and of every block that changes with them, (new first, new last), {block:
    sources}: ``incoming`` for the new numbering). ``incoming`` itself is not changed."""
    from .lit_update import patch_outside
    schema = lit.schema()
    at = block_count(lit)
    n = last - first + 1
    move = _moved(first, last, at)
    out, entries = {}, {}

    def copies(blocks) -> list:
        """[(block, its entries, the bytes of its copy)]"""
        done = []
        for b in blocks:
            blk = lit.decode_block(b)
            count = blk.entry_count
            _move_refs(blk, move)
            blk.index = move(b)
            done.append((b, count, encode_block(schema, blk)))
        return done
    for part in _each_by_itself(lit, copies, list(range(first, last + 1))):
        for b, count, data in part:
            entries[b] = count
            out[move(b)] = data
    tail = decode_block(schema, out[at + n - 1], at + n - 1)
    for k in range(extra):
        out[at + n + k] = encode_block(schema, empty_block(tail, at + n + k))
    # the blocks that point into the run: every entry of it moves to the same entry of its copy
    remap = {b: {e: (move(b), e) for e in range(entries[b])} for b in range(first, last + 1)}
    sources = set()
    for b in range(first, last + 1):
        sources |= set(incoming.get(b, ()))
    sources -= set(range(first, last + 1))
    out.update(patch_outside(lit, remap, sources))
    # the country table names the country's first block
    from .lit_update import Patched
    table_block = 1
    blk = Patched(lit, out).decode_block(table_block)
    if not patch_country_table(blk, first, at):
        raise LitError("the country table has no row for block %d" % first)
    out[table_block] = encode_block(schema, blk)
    new_incoming = {}
    run = set(range(first, last + 1))
    for t, src in incoming.items():
        if t in run:
            continue                    # nothing points at the old blocks any more
        new_incoming[t] = {move(s) for s in src} if run.intersection(src) else src
    for b in run:
        new_incoming[move(b)] = {move(s) for s in incoming.get(b, ())}
    return out, (at, at + n + extra - 1), new_incoming


def check_relocated(lit, first: int, last: int, at: int, blocks: dict) -> dict:
    """Read a ``relocate`` result back: each copied block, and each block outside that
    changed, encodes to the original bytes when its references into the copy are moved
    back; the country table names the new first block. Raises ``LitError``."""
    schema = lit.schema()
    n = last - first + 1
    back = lambda b: first + b - at if at <= b < at + n else b
    count = {"blocks_copied": 0, "blocks_outside": 0, "empty_blocks": 0}

    def read_back(some) -> list:
        """What each of the blocks ``some`` is: a key of ``count``."""
        kinds = []
        for b in some:
            blk = decode_block(schema, blocks[b], b)
            if b >= at + n:
                if blk.entry_count:
                    raise LitError("block %d after the copy is not empty" % b)
                kinds.append("empty_blocks")
                continue
            _move_refs(blk, back)
            if b == 1:
                patch_country_table(blk, at, first)
            blk.index = back(b)
            if encode_block(schema, blk) != lit.block(blk.index):
                raise LitError("block %d is not block %d with its references moved" % (b, blk.index))
            kinds.append("blocks_copied" if b >= at else "blocks_outside")
        return kinds
    for part in _each_by_itself(lit, read_back, sorted(blocks), {b: len(data) for b, data in blocks.items()}):
        for kind in part:
            count[kind] += 1
    if count["blocks_copied"] != n:
        raise LitError("%d of %d blocks copied" % (count["blocks_copied"], n))
    return count


def trim(lit, first: int, last: int, moved: dict, new: dict) -> int:
    """The last block of the run that holds entries after the update; ``moved`` (the copy)
    and ``new`` (the update) lose the empty blocks after it (they are at the end of the
    file, so no number changes). A block that ``lit`` itself has stays, empty."""
    from .lit_update import Patched
    p = Patched(Patched(lit, moved), new)
    while last > first and last >= block_count(lit) and p.decode_block(last).entry_count == 0:
        if last != block_count(p) - 1:
            raise LitError("an empty block %d is not the last of the file" % last)
        moved.pop(last, None)
        new.pop(last, None)
        p = Patched(Patched(lit, moved), new)
        last -= 1
    return last


def without_blocks(incoming: dict, first: int) -> None:
    """``incoming`` (``lit_country.incoming_index``) without the blocks from ``first`` on, which the
    file has no more (``trim``): neither as blocks that something points into nor as sources."""
    for b in [b for b in incoming if b >= first]:
        del incoming[b]
    for b, sources in incoming.items():
        if max(sources, default=0) >= first:
            incoming[b] = {s for s in sources if s < first}


def blocks_needed(stats: dict, blocks: int, limit: int, margin: int) -> int:
    """Blocks for a country whose update came out ``short_of_room_bytes`` short of its
    ``blocks``: its bytes and what was refused, a quarter more, one block of slack."""
    need = stats.get("country_bytes", 0) + stats.get("short_of_room_bytes", 0)
    per = limit - 2 * margin
    return max(blocks + 1, -(-need * 5 // (4 * per)) + 1)


def move_country(lit, first: int, last: int, update, incoming: dict, stats: Optional[dict] = None,
                 tries: int = 4) -> tuple:
    """Move the country to the end of the file and run ``update(lit, first, last,
    incoming)`` there (it returns ({block: bytes}, stats)), with more blocks until nothing
    is refused for room. Returns ({block: bytes} of the move: the copy and the blocks
    patched for it; {block: bytes} of the update on top of it; (first, last) of the run;
    the update's stats; the incoming index for the new numbering)."""
    from .lit_update import MARGIN, Patched
    n = last - first + 1
    limit = max(size for _, size in lit.blocks())
    want = blocks_needed(stats or {}, n, limit, MARGIN)
    for attempt in range(tries):
        moved, (a, z), moved_incoming = relocate(lit, first, last, want - n, incoming)
        check = check_relocated(lit, first, last, a, moved)
        there = Patched(lit, moved)
        new, upd = update(there, a, z, moved_incoming)
        if not upd.get("short_of_room_bytes"):
            break
        want = max(2 * want, blocks_needed(upd, want, limit, MARGIN))
    else:
        raise LitError("the country does not fit in %d blocks" % want)
    z = trim(lit, a, z, moved, new)
    without_blocks(moved_incoming, z + 1)
    upd["moved"] = {"from": [first, last], "to": [a, z], "blocks_added": z - a + 1 - n,
                    "tries": attempt + 1, "copy": check}
    return moved, new, (a, z), upd, moved_incoming
