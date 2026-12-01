"""Requested-number membership for the firmware-backed one-group lookup API."""
from __future__ import annotations

from .core import demand
from .house_lookup import lookup_house_numbers


def find_house_number(frame: bytes, street_id: int, number: int) -> dict:
    """Return the matching group and all its existing road references, if any.

    This tests membership only. It does not choose a point among the group's
    roads, infer an address position or produce a route destination.
    """
    demand(type(number) is int and 0 <= number <= 0x7FFFFFFF,
           "House-number query must be a nonnegative signed integer")
    result = lookup_house_numbers(frame, street_id)
    groups = []
    for group in result['groups']:
        side = group['right']
        first, last = side['first'], side['last']
        if min(first, last) <= number <= max(first, last) and (number - first) % side['step'] == 0:
            groups.append(group)
    result.update(requestedHouseNumber=number, matched=bool(groups), groups=groups)
    return result
