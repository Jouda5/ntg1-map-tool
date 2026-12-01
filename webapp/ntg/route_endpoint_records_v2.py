"""Physical-node runtime endpoints on supported direct oriented anchors."""
from dataclasses import replace
from struct import pack_into

from .core import demand
from .detailed_vector_writer import EncodedVector
from .route_endpoint_records import encode_native_node_endpoint as bidirectional


def encode_native_node_endpoint(vector,road,node,*,selector,key_address):
    """Validate actual direction, then reuse unchanged kind-6 coordinate encoding.

    V1 validates all actual topology, maps, fields and compact points. Its
    category-only dictionary check is isolated using a private same-size view:
    only the selected dictionary direction bits are cleared for that check.
    This view is never emitted, loaded by firmware or used for route quantities.
    Physical geometry/keys and the generated endpoint bytes do not contain the
    direction field; native execution consumes the original emitted dictionary.
    """
    demand(isinstance(vector,EncodedVector) and type(vector.vector) is bytes
           and type(vector.attributes) is bytes and len(vector.attributes)==8220
           and type(vector.forward_offsets) is dict and type(road) is str
           and road in vector.forward_offsets,'Existing oriented anchor in a complete vector required')
    at=vector.forward_offsets[road]
    demand(type(at) is int and 0<=at<=len(vector.vector)-4,'Bounded physical anchor required')
    field=int.from_bytes(vector.vector[at+2:at+4],'big')&0x7ff
    begin=28+4*field;word=int.from_bytes(vector.attributes[begin:begin+4],'big')
    demand(word&~31==0 and 1<=word&7<=7 and type(selector) is int and selector in (0,1)
           and (word>>3==0 or word>>3==1 and selector==1 or word>>3==2 and selector==0),
           'Packed route orientation must be allowed by actual anchor direction')
    attributes=bytearray(vector.attributes);pack_into('>I',attributes,begin,word&7)
    return bidirectional(replace(vector,attributes=bytes(attributes)),road,node,selector=selector,key_address=key_address)
