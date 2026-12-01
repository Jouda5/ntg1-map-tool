"""Bind semantic street identities to complete generated detailed vectors."""
from __future__ import annotations

from dataclasses import dataclass
from struct import pack

from .core import demand
from .detailed_vector_writer import EncodedVector
from .geometry import GeometryDecoder


@dataclass(frozen=True)
class StreetBlock:
    id: str
    section_offset: int
    vector: EncodedVector
    unknown_word: int


@dataclass(frozen=True)
class RoadNames:
    block: str
    road: str
    names: tuple[str, ...]


@dataclass(frozen=True)
class EncodedStreetAssociations:
    data: bytes
    marker_count: int
    link_count: int
    name_ids: dict[str, int]
    groups: tuple[dict, ...]
    vectors: tuple[dict, ...]


def _identity(value):
    return type(value) is str and bool(value)


def _vector_layout(encoded):
    """Validate physical descriptors rather than trusting a relocation map."""
    demand(isinstance(encoded, EncodedVector), 'A complete generated vector is required')
    raw = encoded.vector
    demand(type(raw) is bytes and 100 <= len(raw) <= 32768 and len(raw) % 4 == 0
           and raw[:16] == b'VEKTORBLOCK     '
           and int.from_bytes(raw[16:20], 'big') + 20 == len(raw)
           and raw[57] == 2 and raw[61] == 0,
           'Only complete generated detailed frames are supported')
    graph = GeometryDecoder.block(raw[20:], section_offset=0)
    GeometryDecoder.topology(graph, [0])
    demand(not graph.notes and not graph.skippedNodes
           and len(graph.points) == graph.declaredNodes
           and len(graph.edges) == graph.declaredLinks,
           'Every generated node and reciprocal link must decode')
    for record in graph.records:
        layout = GeometryDecoder.node_layout(record)
        demand(record.coordinateWords == 2 and not layout.metadata and not layout.tail
               and all((field.word & 0xc000 == 0xc000 and len(field.payload) == 1
                        and field.payload[0] & 0xf800 == 0)
                       or (field.word & 0xc000 == 0x4000 and not field.payload)
                       for field in layout.links),
               'Only compact direct detailed links are supported')
    maps = (encoded.node_offsets, encoded.forward_offsets, encoded.reverse_offsets)
    demand(all(type(m) is dict and all(_identity(k) and type(v) is int for k, v in m.items())
               and len(set(m.values())) == len(m) for m in maps),
           'Distinct semantic identities and physical addresses are required')
    forwards = {e.recordOffset: e.reverseRecordOffset for e in graph.edges}
    demand(set(encoded.node_offsets.values()) == {p.recordOffset for p in graph.points}
           and set(encoded.forward_offsets.values()) == set(forwards)
           and set(encoded.forward_offsets) == set(encoded.reverse_offsets)
           and all(encoded.reverse_offsets[k] == forwards[v]
                   for k, v in encoded.forward_offsets.items()),
           'Relocation maps must cover the actual nodes and reciprocal descriptors')
    demand(all(20 <= at <= 32766 and at % 2 == 0 for at in forwards),
           'Street forward offsets must fit the unmarked u15 field')
    return tuple(sorted(forwards))


def encode_street_associations(names, blocks, road_names):
    """Generate association groups from complete named/unnamed road coverage.

    Ordered name identities select table ordinals. Block order must be physical
    member order. All roads require one explicit RoadNames row, including roads
    with no names. Names may have no roads (for example, a supplied place row).
    Repeated text is represented by distinct identities; aliases remain distinct
    assignments. Each nonempty block emits one group, with its unknown u16 word
    explicitly supplied. This does not generate name metadata or MMI topology.
    """
    names, blocks, road_names = tuple(names), tuple(blocks), tuple(road_names)
    demand(len(names) <= 32768 and all(_identity(n) for n in names)
           and len(set(names)) == len(names), 'Unique ordered street identities must fit u15')
    demand(len(blocks) <= 65536 and all(isinstance(b, StreetBlock) and _identity(b.id) for b in blocks)
           and len({b.id for b in blocks}) == len(blocks), 'Unique street block identities must fit u16')
    name_ids = {name: i for i, name in enumerate(names)}
    all_roads, vectors = set(), []
    end = 0
    for block in blocks:
        demand(type(block.section_offset) is int and end <= block.section_offset <= 0xffffffff
               and block.section_offset % 4 == 0
               and type(block.unknown_word) is int and 0 <= block.unknown_word <= 65535,
               'Ordered nonoverlapping aligned vector offsets and explicit group u16 required')
        offsets = _vector_layout(block.vector)
        end = block.section_offset + len(block.vector.vector)
        demand(end <= 0x100000000, 'Vector extent exceeds member u32 addressing')
        vectors.append(dict(section_offset=block.section_offset, section_size=len(block.vector.vector),
                            forward_offsets=list(offsets)))
        all_roads.update((block.id, road) for road in block.vector.forward_offsets)
    assignments = {}
    for row in road_names:
        demand(isinstance(row, RoadNames) and _identity(row.block) and _identity(row.road)
               and type(row.names) is tuple and all(_identity(n) and n in name_ids for n in row.names)
               and len(set(row.names)) == len(row.names), 'Explicit unique known street names required')
        key = (row.block, row.road)
        demand(key in all_roads and key not in assignments, 'Unknown or duplicate physical road identity')
        assignments[key] = frozenset(row.names)
    demand(set(assignments) == all_roads, 'Every physical road needs explicit named or unnamed coverage')

    data, groups, markers, links = bytearray(), [], 0, 0
    for ordinal, block in enumerate(blocks):
        entries, words = [], []
        roads = sorted(block.vector.forward_offsets, key=block.vector.forward_offsets.__getitem__)
        by_name = {}
        for road in roads:
            for name in assignments[block.id, road]:
                by_name.setdefault(name_ids[name], []).append(block.vector.forward_offsets[road])
        for name_id in sorted(by_name):
            entries.append(dict(name_id=name_id))
            words.append(0x8000 | name_id)
            markers += 1
            for offset in by_name[name_id]:
                entries.append(dict(forward_offset=offset))
                words.append(offset)
                links += 1
        if words:
            demand(len(words) * 2 <= 0xffffffff, 'Association group length exceeds u32')
            data += pack('>HHI', ordinal, block.unknown_word, len(words) * 2)
            data += b''.join(pack('>H', word) for word in words)
            data += bytes(-len(data) % 4)
            groups.append(dict(block=ordinal, unknown_word=block.unknown_word, entries=entries))
    data += b'\xff' * 8
    demand(markers <= 0xffffffff and links <= 0xffffffff and len(data) <= 0xffffffff,
           'Street association counts or extent exceed u32')
    return EncodedStreetAssociations(bytes(data), markers, links, name_ids, tuple(groups), tuple(vectors))
