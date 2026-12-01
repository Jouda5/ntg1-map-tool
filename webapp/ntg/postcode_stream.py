"""Semantic postcode strings to version-3 indexed record streams.

The ordinal IDs are supplied by the caller, without assigning entity meaning.
This emits no section header, entry word, publication or locality association.
"""
from .core import demand


def encode_postcode_stream(owners):
    """Return (24-bit relative boundaries, payload) in supplied ID/string order.

Each owner is a list/tuple of postcode strings. Text uses the original six-bit
packed mode; numeric-looking strings retain their exact leading zeroes. The
last record for each owner has bit 7 set. Empty owners have repeated offsets.
"""
    demand(isinstance(owners,(list,tuple)) and len(owners)<=0x3ffff, 'Invalid postcode owner table')
    if not owners:return (),b''
    offsets=[0];payload=bytearray()
    for codes in owners:
        demand(isinstance(codes,(list,tuple)), 'Postcodes for each owner must be an explicit list')
        for index,text in enumerate(codes):
            demand(type(text) is str and 1<=len(text)<=15 and all(32<=ord(c)<=95 for c in text),
                   'Postcode text requires 1 to 15 characters in ASCII 0x20..0x5f')
            payload.append((128 if index+1==len(codes) else 0)|112|(len(text)-1))
            packed=0
            for char in text:packed=(packed<<6)|(ord(char)-32)
            width=(6*len(text)+7)//8
            payload.extend((packed<<(8*width-6*len(text))).to_bytes(width,'big'))
            demand(len(payload)<=0xffffff, 'Postcode stream exceeds 24-bit index space')
        offsets.append(len(payload))
    return tuple(offsets),bytes(payload)
