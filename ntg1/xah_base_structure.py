"""Storage encoding of the base XAC-STRUKTUR version 3 frame."""
from __future__ import annotations

from .core import demand

BASE_STRUCTURE_NAME = b'XAC-STRUKTUR    '
BASE_RECORD_BYTES = 84


def encode_xah_base_structure_v3(records, *, section_count):
    """Frame one fixed-size raw base record per header section.

    Frame +22 is the byte stride, while the number of rows comes from
    XACDB HEADER. Raw record fields are supplied by the caller; this
    function does not derive their semantics or write the L1–L4 frames.
    """
    demand(type(section_count) is int and 1 <= section_count <= 4092,
           'XAH base structure section count outside supported 1..4092')
    records = tuple(records)
    demand(len(records) == section_count, 'Base structure row count differs from XAH header count')
    demand(all(type(row) is bytes and len(row) == BASE_RECORD_BYTES for row in records),
           'XAH version 3 base records must be 84 raw bytes')
    payload = b'\x00\x03' + BASE_RECORD_BYTES.to_bytes(2, 'big') + b''.join(records)
    return BASE_STRUCTURE_NAME + len(payload).to_bytes(4, 'big') + payload
