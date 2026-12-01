"""Unify direct dictionaries for complete generated detailed/coarse vectors."""
from __future__ import annotations

from dataclasses import dataclass
from struct import pack,pack_into,unpack_from

from .core import demand
from .detailed_vector_writer import EncodedVector


@dataclass(frozen=True)
class SharedVectorAttributes:
    vectors: tuple[EncodedVector, ...]
    attributes: bytes
    words: tuple[int, ...]


def unify_direct_vector_attributes(vectors, *, attribute_identity):
    """Intern used words in vector/physical-descriptor order and remap indices.

    This accepts the generated V3 straight-link profile with direct category/
    direction words. It preserves each continuation flag, numeric tail and every
    address. Extended dictionary fields and relationship headers refuse.
    """
    vectors=tuple(vectors)
    demand(vectors and all(isinstance(v,EncodedVector) for v in vectors),
           'Complete generated vectors are required')
    demand(type(attribute_identity) is int and 0<=attribute_identity<=0xffffffff,
           'Shared ATTRIBUTE identity outside u32')
    words,index,patches=[],{},[]
    for encoded in vectors:
        raw,attribute=encoded.vector,encoded.attributes
        demand(type(raw) is bytes and len(raw)>=96 and raw[:16]==b'VEKTORBLOCK     '
               and int.from_bytes(raw[16:20],'big')+20==len(raw)
               and int.from_bytes(raw[20:22],'big')==3,'Complete version-3 generated frame required')
        demand(type(attribute) is bytes and len(attribute)==8220 and attribute[:16]==b'ATTRIBUTE       '
               and attribute[16:24]==pack('>IHH',8200,1,0),'Complete direct ATTRIBUTE version 1 required')
        demand(set(encoded.forward_offsets)==set(encoded.reverse_offsets)
               and len(encoded.forward_offsets)==int.from_bytes(raw[48:50],'big')
               and len(encoded.node_offsets)==int.from_bytes(raw[50:52],'big'),
               'Generated layout must cover every declared node/link')
        offsets=list(encoded.forward_offsets.values())
        demand(all(type(at) is int and at%2==0 and 96<=at<=len(raw)-4 for at in offsets)
               and len(set(offsets))==len(offsets),'Distinct physical forward descriptors required')
        changes=[]
        for at in sorted(offsets):
            descriptor,header=unpack_from('>HH',raw,at)
            demand(descriptor&0xc000==0xc000 and header&0x7800==0,
                   'Only direct generated forward ATTRIBUTE headers are supported')
            value=unpack_from('>I',attribute,28+4*(header&2047))[0]
            demand(value&~31==0 and 1<=value&7<=7,'Extended or absent direct attribute word is unsupported')
            if value not in index:
                demand(len(words)<2048,'Shared ATTRIBUTE exceeds 2048 words')
                index[value]=len(words);words.append(value)
            changes.append((at+2,(header&0x8000)|index[value]))
        patches.append(changes)
    attributes=b'ATTRIBUTE       '+pack('>IHHI',8200,1,0,attribute_identity)
    attributes+=b''.join(pack('>I',word) for word in words)+bytes(4*(2048-len(words)))
    output=[]
    for encoded,changes in zip(vectors,patches):
        raw=bytearray(encoded.vector)
        for at,word in changes:pack_into('>H',raw,at,word)
        output.append(EncodedVector(bytes(raw),attributes,dict(encoded.node_offsets),
            dict(encoded.forward_offsets),dict(encoded.reverse_offsets)))
    return SharedVectorAttributes(tuple(output),attributes,tuple(words))
