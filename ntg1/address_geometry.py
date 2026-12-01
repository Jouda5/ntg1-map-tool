"""Place explicit numeric address points on named generated straight roads.

Left/right here is geometric relative to the actual forward descriptor. It is
not a claim about the low/high numeric slot in the proprietary HNR format.
No nearest-road guess, interpolation, range filling or HNR bytes are emitted.
"""
from dataclasses import dataclass

from .core import demand
from .geometry import GeometryDecoder
from .house_numeric_codec import NumberRange
from .names import NameDecoder
from .street_associations import StreetBlock, _vector_layout
from .street_block_stream import decode_block_names


@dataclass(frozen=True)
class NumericAddressPoint:
    id: str
    street: str
    road: tuple[str, str]
    number: int
    x: int
    y: int


@dataclass(frozen=True)
class PlacedNumericAddress:
    id: str
    street: str
    name_id: int
    block: str
    road: str
    number: int
    x: int
    y: int
    side: str
    block_ordinal: int
    road_record_offset: int
    start_node: str
    end_node: str
    cross_product: int
    projection_numerator: int
    segment_length_squared: int


def place_numeric_addresses(names, blocks, street_frame, points, *, max_distance):
    """Derive geometric sides from actual emitted endpoints and ZE ownership.

    Coordinates and the distance limit use the supplied native coordinate
    plane, not metres. An explicit road identity is required. Each witness
    must project strictly inside its straight segment, be off its centreline
    and lie within the caller's positive distance limit. Exact integer tests
    avoid rounding/tolerance-based side choices. Input identity/order and
    duplicate numbers or coordinates belonging to distinct IDs are retained.
    """
    names, blocks, points = tuple(names), tuple(blocks), tuple(points)
    demand(len(names) <= 32768 and all(type(n) is str and n for n in names)
           and len(set(names)) == len(names), 'Unique ordered address street identities required')
    demand(type(max_distance) is int and 0 < max_distance <= 0x7fffffff,
           'Positive native-plane address distance limit required')
    decoded = decode_block_names(street_frame)
    demand(len(decoded) == len(names), 'Street identity inventory must cover the complete ZE table')
    ids = {name: index for index, name in enumerate(names)}
    roads, offsets, block_ids, end = {}, [], set(), 0
    for ordinal, block in enumerate(blocks):
        demand(type(block) is StreetBlock and type(block.id) is str and block.id and block.id not in block_ids
               and type(block.section_offset) is int and end <= block.section_offset <= 0xffffffff
               and block.section_offset % 4 == 0, 'Unique ordered nonoverlapping address blocks required')
        _vector_layout(block.vector)
        end = block.section_offset+len(block.vector.vector)
        demand(end <= 0x100000000, 'Address vector exceeds member addressing')
        block_ids.add(block.id); offsets.append(block.section_offset)
        graph = GeometryDecoder.block(block.vector.vector[20:], section_offset=0)
        GeometryDecoder.topology(graph, [0])
        points_by_offset = {p.recordOffset:p for p in graph.points}
        node_ids = {offset:identity for identity,offset in block.vector.node_offsets.items()}
        edges = {edge.recordOffset:edge for edge in graph.edges}
        for identity, at in block.vector.forward_offsets.items():
            edge = edges[at]
            a, b = graph.points[edge.from_], graph.points[edge.to]
            demand(a.recordOffset in points_by_offset and b.recordOffset in points_by_offset,
                   'Address road needs two complete physical endpoint nodes')
            roads[block.id,identity] = dict(ordinal=ordinal, offset=block.section_offset+at,
                start=node_ids[a.recordOffset], end=node_ids[b.recordOffset],
                a=(a.x,a.y), b=(b.x,b.y), owners=set())
    physical = {(r['ordinal'],r['offset']):r for r in roads.values()}
    for link in NameDecoder.associations(street_frame[20:],0,offsets)['links']:
        key = link['blockOrdinal'],link['linkOffset']
        demand(key in physical, 'Street association must target a real forward address descriptor')
        physical[key]['owners'].add(link['nameID'])
    result, seen = [], set()
    for point in points:
        demand(type(point) is NumericAddressPoint and type(point.id) is str and point.id and point.id not in seen
               and type(point.street) is str and point.street in ids
               and type(point.road) is tuple and len(point.road) == 2
               and all(type(part) is str and part for part in point.road) and point.road in roads,
               'Unique address point and explicit known street/road identities required')
        demand(type(point.number) is int and type(point.x) is int and type(point.y) is int
               and -(1 << 31) <= point.x < 1 << 31 and -(1 << 31) <= point.y < 1 << 31,
               'Integer address number and signed-32-bit witness coordinates required')
        NumberRange(point.number,point.number)
        road = roads[point.road]
        demand(ids[point.street] in road['owners'], 'Address road must own the exact serialized street identity')
        ax,ay = road['a']; bx,by = road['b']
        dx,dy = bx-ax,by-ay
        length2 = dx*dx+dy*dy
        projection = (point.x-ax)*dx+(point.y-ay)*dy
        cross = dx*(point.y-ay)-dy*(point.x-ax)
        demand(length2 > 0 and 0 < projection < length2,
               'Address witness must project strictly inside a nondegenerate straight road')
        demand(cross != 0, 'Centreline address witness has no geometric side')
        demand(cross*cross <= max_distance*max_distance*length2,
               'Address witness exceeds its declared native-plane road distance')
        result.append(PlacedNumericAddress(point.id,point.street,ids[point.street],*point.road,
            point.number,point.x,point.y,'left' if cross > 0 else 'right',road['ordinal'],road['offset'],
            road['start'],road['end'],cross,projection,length2))
        seen.add(point.id)
    return tuple(result)
