"""Structured vector coverage for the unchanged-member writer.

Uses the established GeometryDecoder framing and ports the coordinate inverse
from Geometry.swift. Source coordinate mode is retained. This generates no
new relationships, quantities, attribute payloads or metadata semantics.
"""
from __future__ import annotations

from dataclasses import dataclass
import struct

from ntg1.geometry import GeometryDecoder, PayloadReference


def require(condition, message):
    if not condition:
        raise ValueError(message)


def u16(data, at):
    require(0 <= at and at + 2 <= len(data), 'Vector word outside payload')
    return int.from_bytes(data[at:at + 2], 'big')


@dataclass(frozen=True)
class Coordinates:
    x: int
    y: int
    origin_x: int
    origin_y: int
    # None means compact. Otherwise the unresolved upper prefix byte is kept.
    prefix: int | None = None

    def encode(self):
        dx, dy = self.x - self.origin_x, self.y - self.origin_y
        if self.prefix is None:
            require(-16384 <= dx <= 16383 and -32768 <= dy <= 32767,
                    'Coordinate outside compact range')
            return struct.pack('>HH', dx + 16384, dy + 32768)
        require(0x80 <= self.prefix <= 0xbf, 'Unsupported extended prefix')
        require(-524288 <= dx <= 524287 and -524288 <= dy <= 524287,
                'Coordinate outside signed20 range')
        high = ((dy >> 16) + 8) * 16 + (dx >> 16) + 8
        return bytes((self.prefix, high)) + struct.pack('>HH', dx & 65535, dy & 65535)


@dataclass(frozen=True)
class Descriptor:
    tag: int
    target_byte: int  # section-relative bytes, converted to stored word units
    block: int | None = None

    def encode(self):
        require(self.tag in (0x4000, 0x8000, 0xc000), 'Unsupported descriptor tag')
        require(20 <= self.target_byte <= 0x7ffe and self.target_byte % 2 == 0,
                'Invalid descriptor word address')
        require((self.block is not None) == (self.tag == 0x8000), 'Descriptor block-width mismatch')
        data = struct.pack('>H', self.tag | self.target_byte // 2)
        return data if self.block is None else data + struct.pack('>H', self.block)


@dataclass(frozen=True)
class BoundarySlots:
    slots: tuple[tuple[int, int], ...]  # global block ID, section-relative node BYTES

    def encode(self):
        require(len(self.slots) == 4, 'Boundary requires four slots')
        data = bytearray(b'\0\0')
        for i, (block, offset) in enumerate(self.slots):
            require(0 <= block <= 65535 and ((block, offset) == (0, 0) or
                    20 <= offset <= 0x7ffe and offset % 2 == 0), 'Invalid boundary slot')
            data.extend(struct.pack('>HH', block, offset | (0x8000 if i < 3 else 0)))
        return bytes(data)


@dataclass
class VectorModel:
    parts: list
    nodes: dict
    forwards: dict
    reverses: dict
    stats: dict
    reuse: dict


def parse_vector(payload, section_offset, Part):
    """Return disjoint structured parts; unassigned header bytes remain gaps."""
    decoded = GeometryDecoder.block(payload, section_offset)
    require(decoded.skippedNodes == 0, 'Node outside group bounds')
    ox, oy = struct.unpack_from('>ii', payload, 20)
    parts, nodes, forwards, reverses, reuse = [], {}, {}, {}, {}
    stats = dict(groups=0, nodes=len(decoded.records), extended_nodes=0, metadata_words=0,
                 forward_descriptors=0, local_reverse_descriptors=0, cross_reverse_descriptors=0,
                 boundary_nodes=0, nonempty_boundary_slots=0, payload_references=0)
    # Block decoder supplies precise backlink-framed records, not pointer scanning.
    for record in decoded.records:
        start = record.recordOffset - section_offset - 20
        end = start + 2 * len(record.words)
        require(record.nodeIndex * 2 == start + 20 and u16(payload, end) == record.nodeIndex,
                'Node backlink disagrees with record address')
        point = decoded.points[record.pointIndex]
        coords = Coordinates(point.x, point.y, ox, oy,
                             record.words[0] >> 8 if record.coordinateWords == 3 else None)
        parts.append(Part(start, 'node coordinates', 'coordinates', coords))
        stats['extended_nodes'] += coords.prefix is not None
        nodes[start + 20] = record
        layout = GeometryDecoder.node_layout(record)  # raises on unsupported prefix/count/tail layout
        metadata_start = start + record.coordinateWords * 2
        if layout.metadata:
            parts.append(Part(metadata_start, 'node metadata (unresolved)', 'opaque',
                              payload[metadata_start:metadata_start + 2 * len(layout.metadata)]))
            stats['metadata_words'] += len(layout.metadata)
        for field in layout.links:
            at = start + field.position * 2
            address = at + 20
            tag = field.word & 0xc000
            target = (field.word & 0x3fff) * 2
            block = field.payload[0] if tag == 0x8000 else None
            parts.append(Part(at, 'link descriptor', 'descriptor', Descriptor(tag, target, block)))
            if tag == 0xc000:
                forwards[address] = (target, field.payload)
                stats['forward_descriptors'] += 1
                payload_end = at + 2 + 2 * len(field.payload)
                parts.append(Part(at + 2, 'link attribute/local payload (unresolved)', 'opaque', payload[at + 2:payload_end]))
                earlier = PayloadReference.target_word(field.payload[0], address // 2)
                if earlier is not None:
                    reuse[address] = earlier * 2
                    stats['payload_references'] += 1
            else:
                reverses[address] = (target, block, start + 20)
                stats['cross_reverse_descriptors' if block is not None else 'local_reverse_descriptors'] += 1
        if layout.tail:
            boundary = GeometryDecoder.boundary_node(record, u16(payload, 32))
            slots = tuple((s.blockID, s.nodeByteOffset) for s in boundary.slots)
            parts.append(Part(end - 2 * len(layout.tail), 'boundary peer slots', 'boundary', BoundarySlots(slots)))
            stats['boundary_nodes'] += 1
            stats['nonempty_boundary_slots'] += sum(slot != (0, 0) for slot in slots)
        parts.append(Part(end, 'node backlink (section word address)', 'uint', (start + 20) // 2, 2))
    # Derive group counts and next pointers from the framed records/group positions.
    group = 56
    while True:
        nxt = u16(payload, group + 2)
        end = len(payload) if nxt == 0 else nxt - 20
        members = [r for address, r in nodes.items() if group + 20 <= address - 20 < end]
        require(members, 'Empty vector group')
        count = len(members)
        require(count <= 0x3fff and count == u16(payload, group) & 0x3fff, 'Group node count mismatch')
        parts.extend([Part(group, 'group marker and derived node count', 'uint', 0xc000 | count, 2),
                      Part(group + 2, 'next group section byte offset', 'uint', 0 if nxt == 0 else end + 20, 2)])
        for at, label in zip(range(group + 4, group + 20, 4), ['min X', 'min Y', 'max X', 'max Y']):
            parts.append(Part(at, 'group ' + label, 'int', struct.unpack_from('>i', payload, at)[0], 4))
        # Only the established final zero alignment word may sit after a backlink.
        last = members[-1]
        record_end = last.recordOffset - section_offset - 20 + len(last.words) * 2 + 2
        if record_end != end:
            require(nxt == 0 and end - record_end == 2 and u16(payload, record_end) == 0,
                    'Unaccounted vector group suffix')
            parts.append(Part(record_end, 'final vector alignment (preserved)', 'opaque', payload[record_end:end]))
        stats['groups'] += 1
        if nxt == 0:
            break
        group = end
    require(stats['forward_descriptors'] == decoded.declaredLinks, 'Vector forward count mismatch')
    for source, target in reuse.items():
        require(target in forwards and target < source and target not in reuse,
                'Payload reuse must address an earlier direct forward descriptor')
    return VectorModel(parts, nodes, forwards, reverses, stats, reuse)


def validate_member_vectors(models):
    """Resolve local/cross-block reverse descriptors without interpreting travel."""
    owners = {}
    for ordinal, model in enumerate(models):
        for _, (target, block, node) in model.reverses.items():
            other = ordinal if block is None else block
            require(0 <= other < len(models) and (block is None or other != ordinal),
                    'Invalid cross-block ordinal')
            require(target in models[other].forwards, 'Reverse reference misses forward descriptor')
            require(models[other].forwards[target][0] == node, 'Reciprocal endpoint mismatch')
            owners.setdefault((other, target), []).append((ordinal, node))
    for ordinal, model in enumerate(models):
        for address in model.forwards:
            require(len(owners.get((ordinal, address), [])) == 1, 'Forward descriptor lacks unique reciprocal')
    return owners
