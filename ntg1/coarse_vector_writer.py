"""Write bounded coarse vectors with explicit precomputed scalar/cost inputs."""
from __future__ import annotations

from dataclasses import dataclass
from struct import pack,pack_into,unpack_from

from .core import demand
from .detailed_vector_writer import EncodedVector,encode_detailed_vector
from .quantity_codec import encode_base4_exact


@dataclass(frozen=True)
class CoarseQuantities:
    scalar: int
    second: int | None
    scalar_exponent: int | None = None
    second_exponent: int | None = None


def encode_coarse_vector(nodes, links, quantities, *, runtime_id, attribute_identity,
                         dimension=2, has_second=True, first_runtime_id=None):
    """Encode one version-3 compact group in dimensions 2, 3 or 4.

    Each link requires exact supplied quantities keyed by its semantic ID.
    This derives storage/relocation, not path aggregation, compiler partitions,
    class membership, physical units or a complete map member.
    """
    nodes,links=tuple(nodes),tuple(links)
    demand(type(dimension) is int and dimension in (2,3,4),'Coarse dimension must be 2, 3 or 4')
    demand(type(has_second) is bool,'Second-quantity presence must be explicit')
    first=runtime_id if first_runtime_id is None else first_runtime_id
    demand(type(first) is int and type(runtime_id) is int and 0<=first<=runtime_id<=65535,
           'Coarse runtime ID/base outside ordered u16 domain')
    base=encode_detailed_vector(nodes,links,runtime_id=runtime_id,attribute_identity=attribute_identity)
    demand(type(quantities) is dict and set(quantities)=={link.id for link in links},
           'Exactly one explicit quantity input per link is required')
    tails={}
    for link in links:
        value=quantities[link.id]
        demand(isinstance(value,CoarseQuantities),'Typed coarse quantities required')
        demand((value.second is not None)==has_second,'Second quantity disagrees with vector presence')
        demand(has_second or value.second_exponent is None,'Absent second quantity has no exponent')
        codes=[encode_base4_exact(value.scalar,exponent=value.scalar_exponent)]
        if has_second:codes.append(encode_base4_exact(value.second,exponent=value.second_exponent))
        # The original reader consumes quantities after the direct ATTRIBUTE
        # header. Numeric words share the outer forward-payload continuation.
        tails[base.forward_offsets[link.id]+4]=pack('>'+'H'*len(codes),
            *(code|(0x8000 if i+1<len(codes) else 0) for i,code in enumerate(codes)))

    def relocate(offset):return offset+sum(len(raw) for at,raw in tails.items() if at<=offset)

    node_offsets={name:relocate(at) for name,at in base.node_offsets.items()}
    forwards={name:relocate(at) for name,at in base.forward_offsets.items()}
    reverses={name:relocate(at) for name,at in base.reverse_offsets.items()}
    used=96+6*len(nodes)+6*len(links)
    demand(len(base.vector)==(used+3)//4*4,'Complete compact base layout')
    demand(relocate(used)<=32768,'Coarse payload exceeds 14-bit word addressing')
    patches={}
    for i,node in enumerate(nodes):
        end=base.node_offsets[nodes[i+1].id] if i+1<len(nodes) else used
        patches[end-2]=node_offsets[node.id]//2
    for link in links:
        at=base.forward_offsets[link.id]
        patches[at]=0xc000|node_offsets[link.end]//2
        patches[at+2]=0x8000|unpack_from('>H',base.vector,at+2)[0]
        patches[base.reverse_offsets[link.id]]=0x4000|forwards[link.id]//2
    vector=bytearray(base.vector[:96])
    pack_into('>H',vector,54,first)
    vector[57]=2*(dimension%4)
    vector[61]=0x80 if has_second else 0
    for at in range(96,used,2):
        vector.extend(tails.get(at,b''))
        vector.extend(pack('>H',patches[at]) if at in patches else base.vector[at:at+2])
    vector.extend(bytes(-len(vector)%4))
    pack_into('>I',vector,16,len(vector)-20)
    return EncodedVector(bytes(vector),base.attributes,node_offsets,forwards,reverses)
