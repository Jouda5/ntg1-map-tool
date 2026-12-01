"""Experimental compiler policy: exact sums of original detailed-link quantities.

This defines a new link-additive policy. It is not an inferred vendor compiler
rule, physical-unit assignment or complete relationship/hierarchy generator.
"""
from dataclasses import dataclass
from math import isqrt

from .core import demand
from .geometry import GeometryDecoder
from .quantity_codec import encode_base4_exact
from .street_associations import StreetBlock, _vector_layout


@dataclass(frozen=True)
class DirectedRoad:
    block: str
    road: str
    reverse: bool = False


@dataclass(frozen=True)
class NativeLinkQuantity:
    road: DirectedRoad
    source: str
    target: str
    source_point: tuple[int, int]
    target_point: tuple[int, int]
    descriptor_offset: int
    attribute: int
    primary_index: int
    primary_coefficient: int
    scalar: int
    second: int


@dataclass(frozen=True)
class NativePathQuantity:
    id: str
    source: str
    target: str
    scalar: int
    second: int
    scalar_code: int
    second_code: int
    links: tuple[NativeLinkQuantity, ...]


def _magnitude(a, b, scale):
    """Nonwrapping compact-vector subset of the established original math."""
    dx = b[0]-a[0]
    dy = b[1]-a[1]
    demand(abs(dx) <= 32767 and abs(dy) <= 65535 and 0 < scale <= 65535,
           'Compact native quantity inputs required')
    x = 0 if dx == 0 else max(1,(abs(dx)*(2*scale)+scale) >> 16)
    y = abs(dy)
    if x == y and x <= 32767:
        return (x*92682+32767) >> 16
    square = x*x+y*y
    root = isqrt(square)
    return root+(square-root*root > root)


def compile_native_path_quantities(blocks, node_identities, coefficients, paths, *, allowed_turns):
    """Generate exact coarse inputs from actual named directed detailed roads.

    Every physical node has an explicit source-neutral junction identity. A
    shared identity must have identical emitted coordinates. Paths and allowed
    turns are explicit semantic inputs, not source block lists. Direction bits
    use the established normal-guard profile; other legal-travel policies and
    relationship applicability remain separate compiler dependencies.

    Quantities use original detailed-link arithmetic and the supplied positive
    ETA primary coefficients. Per-link multiplication must not wrap, and both
    path sums must fit exact base-four storage without invented rounding.
    """
    blocks, coefficients, allowed_turns = tuple(blocks), tuple(coefficients), tuple(allowed_turns)
    demand(len(coefficients) == 512 and all(type(c) is int and 0 < c <= 0xffffffff for c in coefficients),
           'Exactly 512 positive unsigned primary ETA coefficients required')
    demand(type(node_identities) is dict and all(type(k) is tuple and len(k) == 2
           and all(type(s) is str and s for s in k) and type(v) is str and v for k,v in node_identities.items()),
           'Explicit stable junction identity per physical node required')
    roads, physical_nodes, junctions, block_ids, end = {}, set(), {}, set(), 0
    for block in blocks:
        demand(type(block) is StreetBlock and type(block.id) is str and block.id and block.id not in block_ids
               and type(block.section_offset) is int and end <= block.section_offset <= 0xffffffff
               and block.section_offset % 4 == 0, 'Unique ordered nonoverlapping quantity vectors required')
        _vector_layout(block.vector)
        raw, attribute = block.vector.vector, block.vector.attributes
        end = block.section_offset+len(raw)
        demand(end <= 0x100000000 and type(attribute) is bytes and len(attribute) == 8220
               and attribute[:16] == b'ATTRIBUTE       '
               and int.from_bytes(attribute[16:20],'big')+20 == len(attribute)
               and attribute[20:24] == b'\0\1\0\0', 'Complete direct ATTRIBUTE dictionary required')
        block_ids.add(block.id)
        graph = GeometryDecoder.block(raw[20:],0)
        GeometryDecoder.topology(graph,[0])
        local_ids = {at:identity for identity,at in block.vector.node_offsets.items()}
        nodes = {}
        for point in graph.points:
            key = block.id,local_ids[point.recordOffset]
            demand(key in node_identities, 'Every emitted quantity node needs a junction identity')
            physical_nodes.add(key)
            identity = node_identities[key]
            coords = point.x,point.y
            demand(identity not in junctions or junctions[identity] == coords,
                   'Shared junction identity must have exactly matching emitted coordinates')
            junctions[identity] = coords
            nodes[point.recordOffset] = identity
        edges = {edge.recordOffset:edge for edge in graph.edges}
        scale = int.from_bytes(raw[22:24],'big')
        for identity,offset in block.vector.forward_offsets.items():
            edge = edges[offset]
            a,b = graph.points[edge.from_],graph.points[edge.to]
            index = int.from_bytes(raw[offset+2:offset+4],'big')
            demand(index < 2048,'Direct quantity ATTRIBUTE index required')
            word = int.from_bytes(attribute[28+4*index:32+4*index],'big')
            demand(word & ~31 == 0 and 1 <= word & 7 <= 7,'Only established direct category/direction attributes supported')
            primary = 64*((word >> 10)&7)+8*(word&7)+((word >> 5)&7)
            coefficient = coefficients[primary]
            scalar = _magnitude((a.x,a.y),(b.x,b.y),scale)
            product = scalar*coefficient
            demand(scalar > 0 and product <= 0xffffffff,'Nondegenerate links and nonwrapping ETA products required')
            roads[block.id,identity] = dict(source=nodes[a.recordOffset],target=nodes[b.recordOffset],
                a=(a.x,a.y),b=(b.x,b.y),offset=block.section_offset+offset,word=word,
                primary=primary,coefficient=coefficient,scalar=scalar,second=product)
    demand(physical_nodes == set(node_identities), 'Junction identities must cover exactly the emitted nodes')

    def directed(value):
        demand(type(value) is DirectedRoad and type(value.block) is str and type(value.road) is str
               and type(value.reverse) is bool and (value.block,value.road) in roads,
               'Known typed directed road required')
        road = roads[value.block,value.road]
        direction = road['word'] >> 3
        demand(direction == 0 or (direction == 1 and not value.reverse) or (direction == 2 and value.reverse),
               'Road traversal violates its established direction attribute')
        a,b = (road['b'],road['a']) if value.reverse else (road['a'],road['b'])
        source,target = (road['target'],road['source']) if value.reverse else (road['source'],road['target'])
        return NativeLinkQuantity(value,source,target,a,b,road['offset'],road['word'],
            road['primary'],road['coefficient'],road['scalar'],road['second'])

    turns = set()
    for turn in allowed_turns:
        demand(type(turn) is tuple and len(turn) == 2, 'Explicit directed turn pair required')
        left,right = directed(turn[0]),directed(turn[1])
        demand(left.target == right.source and turn not in turns,'Unique connected permitted turn required')
        turns.add(turn)
    demand(type(paths) is dict and all(type(key) is str and key for key in paths),'Stable ordered quantity path IDs required')
    result = []
    for identity,path in paths.items():
        demand(type(path) is tuple and path,'Nonempty ordered directed quantity path required')
        links = tuple(directed(step) for step in path)
        for index in range(1,len(links)):
            demand(links[index-1].target == links[index].source
                   and (path[index-1],path[index]) in turns,'Path needs an explicit connected permitted turn')
        scalar = sum(link.scalar for link in links)
        second = sum(link.second for link in links)
        result.append(NativePathQuantity(identity,links[0].source,links[-1].target,scalar,second,
            encode_base4_exact(scalar),encode_base4_exact(second),links))
    return tuple(result)
