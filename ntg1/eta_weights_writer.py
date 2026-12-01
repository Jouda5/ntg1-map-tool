"""Frame explicit original-profile ETA weights; no speed/unit inference."""
from struct import pack
from .core import demand


def encode_eta_weights(primary, auxiliary):
    primary,auxiliary=tuple(primary),tuple(auxiliary)
    demand(len(primary)==512 and len(auxiliary)==8
           and all(type(value) is int and 0<=value<=0xffffffff for value in primary+auxiliary),
           'ETA requires 512 primary and eight auxiliary unsigned32 weights')
    return (b'ETA-KOSTEN      '+pack('>IHH4I',2100,1,0,40,2048,2088,32)
            +b''.join(pack('>I',value) for value in primary+auxiliary))
