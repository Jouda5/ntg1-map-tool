"""Canonical version-3 absence profile of GR POSTLEITZAHL.

All sixteen admitted source members use this empty profile. Populated postcode
tables and their entity/address associations are intentionally unsupported.
"""
from .core import demand


def encode_postcodes(records) -> bytes:
    demand(isinstance(records,(list,tuple)) and len(records)==0,
           'Only an explicitly empty postcode table is supported')
    raw=bytearray(104)
    raw[:16]=b'GR POSTLEITZAHL '
    raw[16:20]=(84).to_bytes(4,'big');raw[20:22]=(3).to_bytes(2,'big')
    # Six count/offset/size triples, followed by one offset/size pair.
    for at in (28,40,52,64,76,88,96):raw[at:at+4]=(104).to_bytes(4,'big')
    return bytes(raw)
