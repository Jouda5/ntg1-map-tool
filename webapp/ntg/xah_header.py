"""Version5 XACDB header storage with the original supported width profile.

Original initialization accepts the 32/12/16/12/16/10/18 signature. Several
metadata meanings, later section requirements and complete image generation
remain separate contracts; encoding this frame does not initialize a database.
"""
from __future__ import annotations
from .core import demand

NTG_WIDTHS=bytes((32,32,32,12,16,12,16,10,18,0,0,0))


def encode_xah_header_v5(*, section_count, word76, collation_mode=2,
                         label0=b'', label16=b''):
    """Return a120-byte framed header; field76 retains its opaque storage name.

    The original root narrows the two32-bit count fields to16 bits and rejects
    more than4092 sections. This encoder requires representable values instead
    of silently losing high bits. Field92 is zero under this bounded profile.
    Selector2 is present in the retained admitted source header; selectors0..3
    are accepted by the original control API. Labels are raw bounded fields.
    """
    demand(type(section_count) is int and 0<=section_count<=4092,'XAH section count outside supported0..4092')
    demand(type(word76) is int and 0<=word76<=65535,'XAH field76 outside16-bit runtime storage')
    demand(type(collation_mode) is int and 0<=collation_mode<=3,'Unsupported XAH collation selector')
    for value in (label0,label16):
        demand(type(value) is bytes and len(value)<=16,'XAH labels must be raw fields of at most16 bytes')
    raw=bytearray(120);raw[:16]=b'XACDB HEADER    ';raw[16:20]=(100).to_bytes(4,'big');raw[20:22]=(5).to_bytes(2,'big')
    raw[24:40]=label0.ljust(16,b'\0');raw[40:56]=label16.ljust(16,b'\0')
    raw[72:76]=section_count.to_bytes(4,'big');raw[76:80]=word76.to_bytes(4,'big')
    raw[104:108]=collation_mode.to_bytes(4,'big');raw[108:120]=NTG_WIDTHS
    return bytes(raw)
