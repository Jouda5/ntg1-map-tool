"""Generate the bounded kind-6 runtime endpoint record from an emitted road.

This describes native routing inputs, not an on-disc map section. Coordinates
are native-plane values. The initial contract accepts an actual endpoint node
of a direct bidirectional detailed road, including supported local-reference
tails; arbitrary snapping and fractional/off-road positions remain separate.
"""
from dataclasses import dataclass
from struct import pack_into, unpack_from

from .core import demand
from .detailed_vector_writer import EncodedVector
from .geometry import GeometryDecoder
from .attributes import AttributeDecoder


@dataclass(frozen=True)
class NativePointEndpoint:
    record: bytes
    key: bytes
    packed_key: int
    point: tuple[int, int, int, int]


def encode_native_node_endpoint(vector, road, node, *, selector, key_address):
    """Resolve a physical node and anchor, then emit one original kind-6 row.

    The selector is the packed anchor orientation, retained in both queue node
    keys. Native reverse search separately inverts its geometry-read selector.
    The caller supplies storage for the one-key array; the record points to it.
    """
    demand(isinstance(vector,EncodedVector),'Complete emitted vector required')
    raw,attributes=vector.vector,vector.attributes
    demand(type(raw) is bytes and len(raw)>=100 and raw[:16]==b'VEKTORBLOCK     '
           and int.from_bytes(raw[16:20],'big')+20==len(raw)
           and raw[20:22]==b'\0\3' and raw[57]==2,
           'Supported complete detailed vector frame required')
    demand(type(attributes) is bytes and len(attributes)==8220
           and attributes[:24]==b'ATTRIBUTE       '+(8200).to_bytes(4,'big')+b'\0\1\0\0',
           'Complete direct ATTRIBUTE frame required')
    demand(type(selector) is int and selector in (0,1),'Exact packed selector bit required')
    demand(type(key_address) is int and 0<key_address<=0xfffffffc and key_address%4==0,
           'Aligned nonzero one-key array address required')
    maps=(vector.node_offsets,vector.forward_offsets,vector.reverse_offsets)
    demand(all(type(m) is dict and all(type(k) is str and k and type(v) is int for k,v in m.items())
               and len(set(m.values()))==len(m) for m in maps),
           'Complete distinct semantic relocation maps required')
    demand(type(road) is str and road in vector.forward_offsets
           and type(node) is str and node in vector.node_offsets,'Existing physical road/node identities required')
    graph=GeometryDecoder.block(raw[20:],0)
    GeometryDecoder.topology(graph,[0])
    words=unpack_from('>2048I',attributes,28)
    AttributeDecoder.attach(graph,words,[0])
    demand(not graph.notes and len(graph.points)==graph.declaredNodes and len(graph.edges)==graph.declaredLinks,
           'Complete actual detailed geometry/attribute topology required')
    by_offset={edge.recordOffset:edge for edge in graph.edges}
    demand(set(vector.node_offsets.values())=={p.recordOffset for p in graph.points}
           and set(vector.forward_offsets.values())==set(by_offset)
           and set(vector.forward_offsets)==set(vector.reverse_offsets)
           and all(vector.reverse_offsets[name]==by_offset[offset].reverseRecordOffset
                   for name,offset in vector.forward_offsets.items()),
           'Relocation maps must cover actual points and reciprocal descriptors')
    edge=by_offset[vector.forward_offsets[road]]
    word=edge.attributeDecoding['expandedDictionaryWord']
    demand(1<=word<=7,'Only direct bidirectional category words supported for endpoint generation')
    chosen=next(p for p in graph.points if p.recordOffset==vector.node_offsets[node])
    demand(chosen.recordOffset in (graph.points[edge.from_].recordOffset,graph.points[edge.to].recordOffset),
           'Requested node must be a physical endpoint of its actual anchor road')
    demand(all(raw[p.recordOffset]&0x80==0 for p in graph.points),'Only compact metadata-free points supported')
    offset=edge.recordOffset
    demand(0<=offset<=32766 and offset%2==0,'Packed physical descriptor must fit supported key')
    runtime=int.from_bytes(raw[52:54],'big')
    packed=(runtime<<16)|offset|selector
    scale=int.from_bytes(raw[22:24],'big')
    point=(chosen.x,chosen.y,0,scale)
    record=bytearray(80)
    pack_into('>I',record,0,6)
    pack_into('>III',record,16,1,1,key_address)
    pack_into('>iiHH',record,28,*point)
    return NativePointEndpoint(bytes(record),packed.to_bytes(4,'big'),packed,point)
