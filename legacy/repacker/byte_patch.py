"""Length-preserving byte overlays with mandatory exact source preconditions.

This module performs no IO and grants no image or mutation authorization.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Patch:
    offset: int
    before: bytes
    after: bytes

    def __post_init__(self):
        if type(self.offset) is not int or self.offset < 0:
            raise ValueError('Nonnegative integer patch offset required')
        if type(self.before) is not bytes or type(self.after) is not bytes or not self.before or len(self.before) != len(self.after):
            raise ValueError('Nonempty equal-length explicit before/after bytes required')


def validate(patches, size):
    ordered = sorted(patches, key=lambda patch:patch.offset)
    end = 0
    for patch in ordered:
        if patch.offset < end or patch.offset+len(patch.before) > size:
            raise ValueError('Patch overlaps or exceeds source extent')
        end = patch.offset+len(patch.before)
    return tuple(ordered)


def overlay(data, offset, patches):
    if type(data) is not bytes or type(offset) is not int or offset < 0:
        raise ValueError('Explicit source chunk and nonnegative offset required')
    result = bytearray(data)
    for patch in patches:
        low = max(offset, patch.offset)
        high = min(offset+len(data), patch.offset+len(patch.before))
        if low >= high:
            continue
        a, b = low-offset, high-offset
        p = low-patch.offset
        if data[a:b] != patch.before[p:p+high-low]:
            raise ValueError('Patch source precondition mismatch at '+str(low))
        result[a:b] = patch.after[p:p+high-low]
    return bytes(result)
