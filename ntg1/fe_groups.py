"""Version 4 FE GRUPPEN storage for a declared partition of XAH sections."""
from dataclasses import dataclass
from struct import pack
from typing import Tuple

from .core import demand


@dataclass(frozen=True)
class FeGroup:
    key: int
    ort_group: int
    flags: int
    ordinal: int
    sections: Tuple[int, ...]


def encode_fe_groups_v4(groups, *, section_count):
    """Write a complete disjoint partition with key 1 available for default selection."""
    groups = tuple(groups)
    demand(type(section_count) is int and 1 <= section_count <= 4092,
           'FE section count outside 1..4092')
    demand(1 <= len(groups) <= 100, 'FE group count outside 1..100')
    keys = set()
    assigned = set()
    rows = bytearray()
    for row in groups:
        demand(isinstance(row, FeGroup), 'Invalid FE group row')
        demand(type(row.key) is int and 1 <= row.key <= 65535 and row.key not in keys,
               'Invalid or repeated FE key')
        demand(type(row.ort_group) is int and 0 <= row.ort_group <= 127,
               'FE group outside supported ORT domain')
        demand(type(row.flags) is int and 0 <= row.flags <= 7, 'Unsupported FE flags')
        demand(type(row.ordinal) is int and 0 <= row.ordinal <= 0x3ffff,
               'FE ordinal outside the 18-bit name domain')
        members = tuple(row.sections)
        demand(members and all(type(i) is int and 0 <= i < section_count for i in members),
               'Empty or invalid FE section list')
        demand(all(a < b for a, b in zip(members, members[1:])),
               'FE section IDs must be in strictly increasing order')
        demand(assigned.isdisjoint(members), 'Overlapping FE section lists')
        keys.add(row.key)
        assigned.update(members)
        rows += b'LD' + pack('>HHBBIH', 14 + 2*len(members), row.key, row.ort_group,
                             row.flags, row.ordinal, len(members))
        rows += pack('>' + 'H'*len(members), *members)
    demand(1 in keys and len(assigned) == section_count, 'Missing default FE key or unassigned section')
    rows += bytes(-len(rows) % 4)
    payload = pack('>H6xIH2x', 4, 36, len(groups)) + rows
    return b'FE GRUPPEN      ' + pack('>I', len(payload)) + payload
