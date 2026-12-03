"""Generate default-profile street search order, references and FBB topology."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from struct import pack

from .core import demand
from .global_locality_index import DEFAULT_WEIGHTS


@dataclass(frozen=True)
class SearchName:
    id: str
    text: str
    class_code: int
    parent: str | None
    parent_upper_bits: int
    normalize_to_parent: bool = False
    tag: str | None = None


@dataclass(frozen=True)
class SearchScope:
    group: int
    root: str


@dataclass(frozen=True)
class CompiledStreetSearch:
    records: tuple[SearchName, ...]
    name_ids: dict[str, int]
    street_records: tuple[dict, ...]
    anchor_ordinals: tuple[int, ...]
    parents: tuple[int, ...]
    mmi: bytes
    trees: tuple[dict, ...]


def _text(text):
    demand(type(text) is str, 'Street search text must be Latin-1')
    try:
        raw = text.encode('latin1')
    except UnicodeEncodeError:
        demand(False, 'Street search text must be Latin-1')
    demand(0 < len(raw) <= 223 and b'\0' not in raw and b'\x02' not in raw,
           'Nonempty NUL/terminator-free street text up to 223 bytes required')
    return raw


def _weights(raw):
    return bytes(value for byte in raw for value in DEFAULT_WEIGHTS[2*byte:2*byte+2] if value)


def _node_width(value):
    demand(type(value) is int and 0 <= value < 1 << 25, 'FBB value outside 25-bit encoding')
    return next(2+extra for extra in range(4) if value < 1 << (4+7*extra))


def _node(char, value, last, leaf, width):
    demand(width == _node_width(value), 'Canonical FBB width required')
    extra = width-2
    control = (128 if last else 0) | (64 if leaf else 0) | (16 if extra else 0)
    return bytes((char, control | (value >> (7*extra)))) + bytes(
        ((value >> (7*shift)) & 127) | (128 if shift else 0) for shift in reversed(range(extra)))


def _tree(texts, eligible):
    """Partition prefixes until their matches fit one sixteen-name anchor.

    Siblings follow earliest physical match, rather than raw character order:
    the original empty/proper-prefix path descends through the first sibling.
    Duplicate complete text can span anchors and still uses its earliest one.
    """
    nodes, lists = [], deque([(None, b'', eligible)])
    while lists:
        owner, prefix, matches = lists.popleft()
        if owner is not None:
            nodes[owner]['child'] = len(nodes)
        buckets = {}
        for index in matches:
            char = texts[index][len(prefix)] if len(prefix) < len(texts[index]) else 0
            buckets.setdefault(char, []).append(index)
        ordered = sorted(buckets, key=lambda char: (buckets[char][0], char))
        for ordinal, char in enumerate(ordered):
            members = buckets[char]
            leaf = char == 0 or members[0]//16 == members[-1]//16
            at = len(nodes)
            demand(at < 32767, 'Generated tree exceeds the FBB1 u16 body extent')
            nodes.append(dict(byte=char, last=ordinal == len(ordered)-1, child=None,
                              anchor=members[0]//16 if leaf else None, width=2))
            if not leaf:
                lists.append((at, prefix+bytes((char,)), members))
    # Widening only increases intervening distances; the fixed point terminates.
    for _ in range(3*len(nodes)+1):
        offsets, cursor = [], 0
        for node in nodes:
            offsets.append(cursor); cursor += node['width']
        changed = False
        for index, node in enumerate(nodes):
            value = node['anchor'] if node['child'] is None else offsets[node['child']]-offsets[index]-2
            width = _node_width(value)
            demand(width >= node['width'], 'FBB width relaxation must be monotonic')
            if width != node['width']:
                node['width'] = width; changed = True
        if not changed:
            break
    else:
        demand(False, 'FBB width relaxation did not terminate')
    demand(0 < cursor <= 65535, 'Generated tree exceeds the FBB1 u16 body extent')
    body = bytearray()
    for index, node in enumerate(nodes):
        value = node['anchor'] if node['child'] is None else offsets[node['child']]-offsets[index]-2
        demand(node['child'] is None or value >= node['width']-2, 'FBB child overlaps its parent encoding')
        body += _node(node['byte'], value, node['last'], node['child'] is None, node['width'])
    return bytes(body), tuple(dict(node, offset=offsets[index]) for index, node in enumerate(nodes))


def compile_street_search(records, scopes, *, reserved_word, skip_empty=False):
    """Resolve stable identities after default weight/raw-tie sorting.

    Semantic class codes, parent/tag relationships, parent upper bits, root/group
    selection and reserved word remain explicit inputs. Auxiliary value semantics
    are not established: this emits an absent auxiliary table for the declared
    lookup dependency, not a general whole-member admission policy.
    ``skip_empty``: a scope without eligible names gets no tree (a table that lost names).
    """
    records, scopes = tuple(records), tuple(scopes)
    demand(len(records) <= 65536 and all(type(r) is SearchName and type(r.id) is str and r.id for r in records)
           and len({r.id for r in records}) == len(records), 'Unique street identities must fit u16')
    demand(type(reserved_word) is int and 0 <= reserved_word <= 65535, 'MMI reserved word outside u16')
    identities = {r.id for r in records}
    texts = {}
    for record in records:
        texts[record.id] = _text(record.text)
        demand(type(record.class_code) is int and 0 <= record.class_code <= 65535
               and type(record.parent_upper_bits) is int and 0 <= record.parent_upper_bits < 64
               and type(record.normalize_to_parent) is bool, 'Explicit class/parent metadata required')
        demand((record.parent is None or type(record.parent) is str and record.parent in identities)
               and (record.tag is None or type(record.tag) is str and record.tag in identities)
               and (not record.normalize_to_parent or record.parent is not None),
               'Parent/tag identities must resolve; normalization requires a parent')
    demand(len({r.class_code for r in records}) <= 255, 'Native nonzero catalog count must fit u8')
    ordered = tuple(sorted(records, key=lambda r: (_weights(texts[r.id]), texts[r.id])))
    name_ids = {r.id: i for i, r in enumerate(ordered)}
    parents = tuple(0x3ffff if r.parent is None else name_ids[r.parent] for r in ordered)
    # A preorder interval represents each subtree after checking the forest.
    # It avoids walking long parent chains for every scope and name.
    sentinel = len(ordered)
    children = [[] for _ in range(sentinel+1)]
    for index, parent in enumerate(parents):
        children[sentinel if parent == 0x3ffff else parent].append(index)
    starts, ends = [0]*(sentinel+1), [0]*(sentinel+1)
    stack, clock = [(sentinel, False)], 0
    while stack:
        index, leaving = stack.pop()
        if leaving:
            ends[index] = clock
        else:
            starts[index] = clock
            clock += 1
            stack.append((index, True))
            stack.extend((child, False) for child in reversed(children[index]))
    demand(clock == sentinel+1, 'Nonterminating street parent ancestry')
    demand(all(type(s) is SearchScope and type(s.group) is int and s.group in (10, 11)
               and type(s.root) is str and s.root in identities for s in scopes)
           and len({(s.group, s.root) for s in scopes}) == len(scopes), 'Unique supported ZE root/group scopes required')
    normalized = tuple(parents[i] if r.normalize_to_parent else i for i, r in enumerate(ordered))
    def eligible(index, root, group):
        return (ordered[index].class_code & 255 == group
                and starts[normalized[root]] <= starts[normalized[index]] < ends[normalized[root]])
    trees, envelope = [], bytearray()
    raw_texts = tuple(texts[r.id] for r in ordered)
    previous_group = None
    for scope in sorted(scopes, key=lambda s: (s.group, name_ids[s.root])):
        root = name_ids[scope.root]
        matches = [i for i in range(len(ordered)) if eligible(i, root, scope.group)]
        if skip_empty and not matches:
            continue
        demand(matches, 'A requested search scope has no eligible names')
        body, nodes = _tree(raw_texts, matches)
        if scope.group != previous_group:
            envelope += b'FBBT'+pack('>H', scope.group)
            previous_group = scope.group
        envelope += b'FBB1'+pack('>HH', root, len(body))+body
        trees.append(dict(group=scope.group, root=root, root_identity=scope.root,
                          eligible=tuple(matches), body=body, nodes=nodes))
    envelope += b'FBBx'
    parent_bytes = b''.join(((r.parent_upper_bits << 18) | parents[i]).to_bytes(3, 'big') for i, r in enumerate(ordered))
    fbb_offset = (60+len(parent_bytes)+3) & ~3
    envelope += bytes(-(fbb_offset+len(envelope)) % 4)
    mmi = b'ZE-NAMEN-MMI    '+pack('>IHH9I', fbb_offset+len(envelope)-20, 2, reserved_word,
        len(ordered), 60, len(parent_bytes), fbb_offset, len(envelope), 0, 0, 0, 0)
    mmi += parent_bytes+bytes(fbb_offset-60-len(parent_bytes))+envelope
    street_records = tuple(dict(text_bytes=texts[r.id].hex(), class_code=r.class_code,
        b5=r.normalize_to_parent, tag=None if r.tag is None else name_ids[r.tag], trailer=None, trailer_width=0)
        for r in ordered)
    return CompiledStreetSearch(ordered, name_ids, street_records, tuple(range(0, len(ordered), 16)), parents, bytes(mmi), tuple(trees))
