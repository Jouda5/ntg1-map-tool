"""Exact base-four storage; physical units and aggregation are caller inputs."""
from __future__ import annotations

from .core import demand

MAX_QUANTITY = 4095 * 4**7


def decode_base4(code: int) -> int:
    demand(type(code) is int and 0 <= code <= 0x7fff, 'Quantity code outside u15')
    return (code % 4096) * 4**(code // 4096)


def encode_base4_exact(value: int, *, exponent: int | None = None) -> int:
    """Use an explicit exponent, or the smallest exact representable exponent.

    An explicit exponent preserves noncanonical aliases during reconstruction.
    Inexact values refuse instead of choosing an unproved rounding policy.
    """
    demand(type(value) is int and 0 <= value <= MAX_QUANTITY, 'Quantity outside exact storage range')
    demand(exponent is None or type(exponent) is int and 0 <= exponent <= 7,
           'Quantity exponent outside 0..7')
    for selected in range(8) if exponent is None else (exponent,):
        mantissa, remainder = divmod(value, 4**selected)
        if not remainder and mantissa <= 4095:
            return selected * 4096 + mantissa
    raise ValueError('Quantity requires an unproved rounding rule or a different exponent')
