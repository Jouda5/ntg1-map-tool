"""Firmware-backed FLDB member CRC calculation and little-endian storage.

Matches SH helpers2385126/2379864/51552 in the two retained NTG1 images.
Unaligned members require the actual bytes read through the rounded word end;
padding is never guessed. This module does not authorize image emission.
"""


def calculate(data,*,padding=b''):
    if not isinstance(data,bytes) or not isinstance(padding,bytes):
        raise TypeError('CRC input and explicit padding must be bytes')
    required=(-len(data))&3
    if len(padding)!=required:
        raise ValueError('Actual padding bytes required through four-byte boundary')
    raw=data+padding;value=0
    for at in range(0,len(raw),4):
        carry=value&0x80000000
        value=(value<<1)&0xffffffff
        if carry:value^=0x04c11db7
        value=(value+0xc7+int.from_bytes(raw[at:at+4],'big'))&0xffffffff
    return value


def encode(data,*,padding=b''):
    return calculate(data,padding=padding).to_bytes(4,'little')


def verify(data,stored,*,padding=b''):
    if not isinstance(stored,bytes) or len(stored)!=4:
        raise ValueError('Exactly four serialized CRC bytes required')
    return stored==encode(data,padding=padding)
