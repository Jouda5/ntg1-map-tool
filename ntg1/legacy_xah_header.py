"""Bounded storage encoder for legacy XACDB HEADER versions1..3.

The field names retain their serialized offsets because their complete map
semantics remain unresolved. Labels are raw sixteen-byte source fields; original
publication applies bounded C-string copying. Version3's DWORD at68 is narrowed
to a runtime WORD. This encoder supplies the framed header, not later sections
or a complete database initializer contract.
"""
from __future__ import annotations
from .core import demand


def encode_legacy_xah_header(version, *, label0=b'', label16=b'', word58=0,
                             word62=0, dword68=None):
    """Encode the minimal complete legacy frame with zero reserved bytes.

    Versions1/2 occupy68 bytes; version3 occupies72, including all four bytes
    read at68. Raw labels may contain NUL; bytes after it are serialized but are
    zero-padded by the original bounded publication routine. Semantic count,
    language and compatibility constraints must be resolved by the map profile.
    """
    demand(type(version) is int and version in (1,2,3),'Unsupported legacy XAH header version')
    for value in (label0,label16):
        demand(type(value) is bytes and len(value)<=16,'XAH labels must be raw fields of at most16 bytes')
    for value in (word58,word62):
        demand(type(value) is int and 0<=value<=65535,'XAH WORD field outside16 bits')
    if version==3:
        demand(type(dword68) is int and 0<=dword68<=0xffffffff,'Version3 requires a32-bit field at68')
    else:
        demand(dword68 is None,'Field68 is outside the supported version1/2 layout')
    size=72 if version==3 else 68
    raw=bytearray(size);raw[:16]=b'XACDB HEADER    '
    raw[16:20]=(size-20).to_bytes(4,'big');raw[20:22]=version.to_bytes(2,'big')
    raw[24:40]=label0.ljust(16,b'\0');raw[40:56]=label16.ljust(16,b'\0')
    raw[58:60]=word58.to_bytes(2,'big');raw[62:64]=word62.to_bytes(2,'big')
    if version==3:raw[68:72]=dword68.to_bytes(4,'big')
    return bytes(raw)
