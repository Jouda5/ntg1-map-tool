"""V19 corrects the failed v18 preservation gate with an explicit opaque footer.

Reuses the frozen storage generator; supplies no compressed operations/addresses.
No footer semantics or independence under member mutation is inferred.
"""
import struct
from street_section_encoder import serialize_street as serialize_without_footer, unhex, require


def serialize_street(value):
    require(type(value) is dict and 'footer_bytes' in value, 'Explicit street footer input')
    footer = unhex(value['footer_bytes'], 'Unassigned footer', 32)
    base = {k:v for k,v in value.items() if k != 'footer_bytes'}
    raw = bytearray(serialize_without_footer(base))
    require(len(raw) + 12 <= 0xffffffff, 'Street framed footer extent')
    struct.pack_into('>I',raw,16,len(raw) + len(footer) - 20)
    return bytes(raw) + footer
