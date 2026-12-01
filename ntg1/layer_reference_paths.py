"""Encode absolute hierarchy paths using the verified NTG1 continuation rule.

This module stores specified physical paths. It does not choose coarse roads,
generate compact class membership, or infer legal travel permissions.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from struct import pack, unpack_from

from .core import demand
from .geometry import DecodedMap


@dataclass(frozen=True)
class DirectedRoad:
    """Member-relative forward descriptor and stored traversal selector."""

    descriptor: int
    orientation: int


@dataclass(frozen=True)
class IndexedPath:
    """A coarse relative block/byte address and one encoded detailed path."""

    block_ordinal: int
    descriptor: int
    commands: bytes


def _integer(value, low, high, message):
    demand(type(value) is int and low <= value <= high, message)


class AbsolutePathEncoder:
    """Index a complete decoded detailed graph, preserving physical incidence.

    Block offsets must have the same ordinal order as the detailed block table.
    Point indices identify nodes; equal coordinates do not merge physical ports.
    Implicit continuations use the first minimum attribute category after
    excluding the incoming key. Nodes exceeding the original seven-incidence
    buffer use explicit anchors. Every command stores at most 64 roads.
    """

    def __init__(self, graph: DecodedMap, block_offsets):
        offsets = tuple(block_offsets)
        demand(isinstance(graph, DecodedMap) and offsets and len(offsets) <= 65536,
               'A decoded detailed graph and ordered block offsets are required')
        demand(all(type(at) is int and at >= 0 for at in offsets)
               and all(a < b for a, b in zip(offsets, offsets[1:])),
               'Detailed block offsets must strictly increase')
        demand(not graph.notes and graph.skippedBlocks == graph.skippedNodes
               == graph.linksWithoutCoordinates == 0
               and graph.declaredNodes == len(graph.points)
               and graph.declaredLinks == graph.matchedLinks == len(graph.edges),
               'Incomplete detailed graph cannot generate hierarchy paths')
        ordinal = {at: i for i, at in enumerate(offsets)}
        self._roads = {}
        self._incident = defaultdict(list)
        occupied = set()
        points = set()
        for point in graph.points:
            demand(point.sectionOffset in ordinal
                   and type(point.recordOffset) is int
                   and point.recordOffset >= point.sectionOffset + 20
                   and point.recordOffset % 2 == 0
                   and point.recordOffset not in points,
                   'Invalid or duplicate physical node address')
            points.add(point.recordOffset)

        for edge in graph.edges:
            _integer(edge.from_, 0, len(graph.points) - 1, 'Invalid stored from node')
            _integer(edge.to, 0, len(graph.points) - 1, 'Invalid stored to node')
            source, target = graph.points[edge.from_], graph.points[edge.to]
            addresses = []
            for address, point in ((edge.recordOffset, source), (edge.reverseRecordOffset, target)):
                demand(type(address) is int and address not in occupied
                       and address not in points and address % 2 == 0
                       and 20 <= address - point.sectionOffset <= 0x7ffe,
                       'Invalid or overlapping physical incidence address')
                occupied.add(address)
                addresses.append(address)
            word = (edge.attributeDecoding or {}).get('expandedDictionaryWord')
            _integer(word, 0, 0xffffffff, 'Missing expanded road attribute')
            block = ordinal[source.sectionOffset]
            descriptor = edge.recordOffset - source.sectionOffset
            self._roads[edge.recordOffset] = (edge.from_, edge.to, word & 7, block, descriptor)
            self._incident[edge.from_].append((addresses[0], edge.recordOffset, 1))
            self._incident[edge.to].append((addresses[1], edge.recordOffset, 0))
        for incidence in self._incident.values():
            incidence.sort()

    def encode(self, path) -> bytes:
        path = tuple(path)
        demand(path, 'A hierarchy path must contain at least one road')
        previous_end = None
        for road in path:
            demand(isinstance(road, DirectedRoad) and type(road.descriptor) is int
                   and road.descriptor in self._roads,
                   'Hierarchy path must reference a physical forward descriptor')
            _integer(road.orientation, 0, 1, 'Stored traversal selector must be zero or one')
            a, b, *_ = self._roads[road.descriptor]
            start, end = (a, b) if road.orientation else (b, a)
            demand(previous_end is None or start == previous_end,
                   'Hierarchy path is disconnected at a physical node')
            previous_end = end

        commands = bytearray()
        cursor = 0
        while cursor < len(path):
            end = cursor + 1
            while end < len(path) and end - cursor < 64:
                current = path[end - 1]
                a, b, *_ = self._roads[current.descriptor]
                incidence = self._incident[b if current.orientation else a]
                if len(incidence) > 7:
                    break
                choices = [row for row in incidence if row[1] != current.descriptor]
                if not choices:
                    break
                _, descriptor, orientation = min(choices, key=lambda row: self._roads[row[1]][2])
                if path[end] != DirectedRoad(descriptor, orientation):
                    break
                end += 1
            first = path[cursor]
            _, _, _, block, descriptor = self._roads[first.descriptor]
            word = (block << 16) | (first.orientation << 15) | (descriptor // 2)
            if cursor == 0:
                word |= 0x4000
            commands += pack('>BI', end - cursor - 1, word)
            cursor = end
        return bytes(commands)


def encode_layer1_references(paths) -> bytes:
    """Frame and index absolute-only paths in coarse-key order.

    A row starts a new block, follows a gap larger than 254 bytes, or follows
    sixteen descriptor deltas. Compact class lists need separate generation
    evidence and are rejected by this absolute-path entry point.
    """
    paths = tuple(paths)
    demand(paths and all(isinstance(path, IndexedPath) for path in paths),
           'At least one indexed hierarchy path is required')
    for path in paths:
        _integer(path.block_ordinal, 0, 65535, 'Coarse relative block outside u16')
        _integer(path.descriptor, 20, 65534, 'Coarse descriptor outside byte addressing')
        demand(path.descriptor % 2 == 0, 'Coarse descriptor must be word aligned')
        raw = path.commands
        demand(type(raw) is bytes and raw and len(raw) % 5 == 0,
               'Only complete absolute hierarchy commands are supported')
        for at in range(0, len(raw), 5):
            word = unpack_from('>I', raw, at + 1)[0]
            demand(raw[at] < 64 and bool(word & 0x4000) == (at == 0)
                   and (word & 0x3fff) >= 10,
                   'Invalid absolute command, descriptor or path-start marker')
    paths = sorted(paths, key=lambda path: (path.block_ordinal, path.descriptor))
    demand(len({(path.block_ordinal, path.descriptor) for path in paths}) == len(paths),
           'Duplicate coarse hierarchy descriptor')
    rows, stream, count = [], bytearray(), 0
    previous = None
    for path in paths:
        delta = path.descriptor - previous.descriptor if previous else 0
        if (previous is None or path.block_ordinal != previous.block_ordinal
                or delta > 254 or len(rows[-1][3]) == 16):
            rows.append([path.block_ordinal, path.descriptor, len(stream), []])
        else:
            rows[-1][3].append(delta)
        stream += path.commands
        count += len(path.commands) // 5
        previous = path
    index = b''.join(pack('>HHI16s', block, descriptor, offset, bytes(deltas))
                     for block, descriptor, offset, deltas in rows)
    _integer(len(stream), 0, 0xffffffff, 'Hierarchy command stream exceeds u32')
    _integer(48 + len(index) + len(stream) + (-len(stream) % 4) - 20,
             0, 0xffffffff, 'Hierarchy section exceeds u32')
    payload = pack('>HH6I', 1, 0, len(rows), 48, len(index), count,
                   48 + len(index), len(stream))
    payload += index + stream + bytes(-len(stream) % 4)
    return b'LAYER 1 VERWEISE' + pack('>I', len(payload)) + payload
