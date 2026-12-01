"""Serialize declared compact hierarchy block lists; membership is external."""
from struct import pack

from .core import demand


def encode_compact_blocks(ordinals, command_class):
    """Encode increasing u16 ordinals with NTG1's absolute escape at low6=63.

    Classes 1 and 2 occur in retained source maps. Class 3 is admitted by the
    original reader when requested and remains a controlled runtime profile.
    This function does not choose which blocks belong to a hierarchy path.
    """
    demand(type(command_class) is int and 1 <= command_class <= 3,
           'Compact command class must be one, two or three')
    previous = 0
    result = bytearray()
    for index, ordinal in enumerate(ordinals):
        demand(type(ordinal) is int and 0 <= ordinal <= 65535
               and (index == 0 or ordinal > previous),
               'Compact block ordinals must be increasing u16 values')
        delta = ordinal - previous
        if delta <= 62:
            result.append((command_class << 6) | delta)
        else:
            result += bytes([(command_class << 6) | 63]) + pack('>H', ordinal)
        previous = ordinal
    return bytes(result)
