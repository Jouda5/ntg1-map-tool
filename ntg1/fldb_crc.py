"""Firmware-backed FLDB member CRC calculation and little-endian storage.

Matches SH helpers2385126/2379864/51552 in the two retained NTG1 images.
Unaligned members require the actual bytes read through the rounded word end;
padding is never guessed (on the disc, padding after a member is zero).
"""
import struct

_WORDS = struct.Struct(">I").iter_unpack


def update(value, data):
    """Continue a CRC over whole big-endian words (len(data) % 4 == 0). With the compiled
    library (``native.checksum``) in C, else ``update_python``: the same value."""
    if len(data) & 3:
        raise ValueError('update() needs whole 4-byte words')
    if len(data) >= 1024:
        from . import native
        compiled = native.checksum()
        if compiled is not None:
            return compiled(value, bytes(data), len(data) >> 2)
    return update_python(value, data)


def update_python(value, data):
    """``update`` in Python (about 1.5 million words a second)."""
    if len(data) & 3:
        raise ValueError('update() needs whole 4-byte words')
    for (word,) in _WORDS(data):
        carry = value & 0x80000000
        value = (value << 1) & 0xffffffff
        if carry:
            value ^= 0x04c11db7
        value = (value + 0xc7 + word) & 0xffffffff
    return value


def calculate(data,*,padding=b''):
    if not isinstance(data,bytes) or not isinstance(padding,bytes):
        raise TypeError('CRC input and explicit padding must be bytes')
    required=(-len(data))&3
    if len(padding)!=required:
        raise ValueError('Actual padding bytes required through four-byte boundary')
    return update(0, data+padding)


def encode(data,*,padding=b''):
    return calculate(data,padding=padding).to_bytes(4,'little')


def verify(data,stored,*,padding=b''):
    if not isinstance(stored,bytes) or len(stored)!=4:
        raise ValueError('Exactly four serialized CRC bytes required')
    return stored==encode(data,padding=padding)
