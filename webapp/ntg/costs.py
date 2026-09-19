"""Port of explorer/Sources/Costs.swift — ETA-KOSTEN routing-cost table storage.

Index meanings, numeric units and routing behavior are unresolved. This is
structural decoding of raw storage, not a confirmed cost/routing model.
"""
from __future__ import annotations

from dataclasses import dataclass

from .core import demand, uint


class Base4Quantity:
    """Candidate suffix number representation, not a confirmed physical unit or cost formula."""

    @staticmethod
    def decode(code: int) -> int:
        demand(0 <= code <= 0x7fff, "Quantity code exceeds 15 bits")
        return (code & 0xfff) << (2 * (code >> 12))


@dataclass
class CostTables:
    """Raw ETA-KOSTEN storage. Index meanings, numeric units and routing behavior are unresolved."""
    reservedWord: int
    primaryValues: list
    auxiliaryValues: list

    # Empirical ED722 primary lookup. Field meanings and cost units remain
    # unassigned. The top three table address bits come from each link's
    # expanded attribute word.
    @staticmethod
    def primary_index(attribute: int) -> int:
        demand(0 <= attribute <= 0xffffffff, "Cost attribute exceeds u32")
        return ((attribute >> 10) & 7) * 64 + (attribute & 7) * 8 + ((attribute >> 5) & 7)

    @staticmethod
    def parse(b: bytes) -> "CostTables":
        demand(len(b) == 2100 and uint(b, 0, 2, big=True) == 1, "Unsupported ETA-KOSTEN layout")
        demand(uint(b, 4, big=True) == 40 and uint(b, 8, big=True) == 2048 and uint(b, 12, big=True) == 2088
               and uint(b, 16, big=True) == 32, "Unexpected cost-region offsets or lengths")
        return CostTables(reservedWord=uint(b, 2, 2, big=True),
                           primaryValues=[uint(b, p, big=True) for p in range(20, 2068, 4)],
                           auxiliaryValues=[uint(b, p, big=True) for p in range(2068, 2100, 4)])

    @staticmethod
    def decode(disc) -> "CostTables":
        demand(disc.content_is_verified or disc.knownMap, "Cost tables require a fully verified ISO")
        item = next((m for m in disc.members if m.name == "ED722.xah"), None)
        demand(item is not None, "No intact cost table")
        section = next((s for s in disc.inspect(item).sections if s.name == "ETA-KOSTEN" and s.missing == 0), None)
        demand(section is not None, "No intact cost table")
        return CostTables.parse(disc.read(item.offset + section.offset + 20, section.size - 20))

    def to_json(self) -> dict:
        return {"reservedWord": self.reservedWord, "primaryValues": self.primaryValues,
                "auxiliaryValues": self.auxiliaryValues}
