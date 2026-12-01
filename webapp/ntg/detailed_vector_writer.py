"""Write a detailed vector block from a small graph in native coordinates."""
from __future__ import annotations

from dataclasses import dataclass
from math import cos, floor, pi
from struct import pack, pack_into

from .core import demand


# A local target at the stored from end uses selector 1. A target at the
# stored to end uses selector 0. In the checked normal guard profile, the
# original consumer admits departure from the corresponding end.
DIRECTION_CODE = {'both': 0, 'forward': 1, 'reverse': 2, 'closed': 3}


@dataclass(frozen=True)
class GraphNode:
    id: str
    x: int
    y: int


@dataclass(frozen=True)
class GraphLink:
    id: str
    start: str
    end: str
    direction: str
    category: int


@dataclass(frozen=True)
class EncodedVector:
    vector: bytes
    attributes: bytes
    node_offsets: dict[str, int]
    forward_offsets: dict[str, int]
    reverse_offsets: dict[str, int]


def _frame(label, payload):
    return label.ljust(16, b' ') + pack('>I', len(payload)) + payload


def encode_detailed_vector(nodes, links, *, runtime_id, attribute_identity):
    """Encode one compact-coordinate group and its direct ATTRIBUTE dictionary.

    Offsets refer to the complete framed vector. Input link order sets the
    incidence order within each node. This writer emits straight detailed
    links without local reference tails. Link direction bits target the
    checked normal guard profile.
    """
    nodes, links = tuple(nodes), tuple(links)
    demand(0 < len(nodes) <= 0x3fff and len(links) <= 0xffff, 'Unsupported vector counts')
    demand(type(runtime_id) is int and 0 <= runtime_id <= 0xffff, 'Vector ID outside u16')
    demand(type(attribute_identity) is int and 0 <= attribute_identity <= 0xffffffff,
           'ATTRIBUTE identity outside u32')

    incidence = {}
    for node in nodes:
        demand(isinstance(node, GraphNode) and isinstance(node.id, str) and node.id and node.id not in incidence,
               'Invalid or duplicate graph node ID')
        demand(type(node.x) is int and -(1 << 31) <= node.x < 1 << 31
               and type(node.y) is int and 0 <= node.y < 10_000_000,
               'Coordinates outside the supported northern vector domain')
        incidence[node.id] = []

    attribute_index = {}
    seen_links = set()
    for link in links:
        demand(isinstance(link, GraphLink) and isinstance(link.id, str) and link.id and link.id not in seen_links,
               'Invalid or duplicate graph link ID')
        demand(link.start in incidence and link.end in incidence and link.start != link.end,
               'Link needs two distinct graph nodes')
        demand(link.direction in DIRECTION_CODE and type(link.category) is int and 1 <= link.category <= 7,
               'Unsupported link direction or category')
        seen_links.add(link.id)
        incidence[link.start].append((link, True))
        incidence[link.end].append((link, False))
        word = link.category | (DIRECTION_CODE[link.direction] << 3)
        attribute_index.setdefault(word, len(attribute_index))

    min_x = min(n.x for n in nodes)
    max_x = max(n.x for n in nodes)
    min_y = min(n.y for n in nodes)
    max_y = max(n.y for n in nodes)
    demand(max_x - min_x <= 32767 and max_y - min_y <= 65535, 'Graph exceeds compact coordinate bounds')
    origin_x = min_x + (max_x - min_x + 1) // 2
    origin_y = min_y + (max_y - min_y + 1) // 2
    metric_y = min_y + (max_y - min_y) // 2
    scale = floor(32768 * (125 / 81) * cos(metric_y * 0.000009 * pi / 180))

    offsets, forward, reverse = {}, {}, {}
    cursor = 96  # 20-byte frame, 56-byte vector header, 20-byte group header
    for node in nodes:
        offsets[node.id] = cursor
        cursor += 4
        for link, outgoing in incidence[node.id]:
            (forward if outgoing else reverse)[link.id] = cursor
            cursor += 4 if outgoing else 2
        cursor += 2  # node backlink
    demand(cursor <= 32768, 'Vector exceeds 14-bit word addressing')

    header = bytearray(56)
    pack_into('>HHiiiiiiHHH', header, 0, 3, scale, min_x, min_y, max_x, max_y,
              origin_x, origin_y, len(links), len(nodes), runtime_id)
    header[37] = 2  # serialized mode one, detailed dimension
    payload = header + pack('>HHiiii', 0xc000 | len(nodes), 0, min_x, min_y, max_x, max_y)
    for node in nodes:
        payload += pack('>HH', node.x - origin_x + 16384, node.y - origin_y + 32768)
        for link, outgoing in incidence[node.id]:
            if outgoing:
                word = link.category | (DIRECTION_CODE[link.direction] << 3)
                payload += pack('>HH', 0xc000 | (offsets[link.end] // 2), attribute_index[word])
            else:
                payload += pack('>H', 0x4000 | (forward[link.id] // 2))
        payload += pack('>H', offsets[node.id] // 2)
    payload += bytes(-len(payload) % 4)
    dictionary = pack('>HHI', 1, 0, attribute_identity)
    dictionary += b''.join(pack('>I', word) for word in attribute_index)
    dictionary += bytes(4 * (2048 - len(attribute_index)))
    return EncodedVector(_frame(b'VEKTORBLOCK', payload), _frame(b'ATTRIBUTE', dictionary),
                         offsets, forward, reverse)
