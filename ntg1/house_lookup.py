"""Bounded version5 street lookup corroborated by the original SH consumer.

This additive API preserves the older section-wide viewer decoder. Its supported
profile is one right single/step2 group, rooted at an absolute road reference.
See docs/REA-HOUSE-NUMBER-CONSUMER.md for evidence and remaining generation gates.
"""
from __future__ import annotations

from .core import demand
from .housenumbers import AddressGroup, HouseNumberDecoder


def _canonical(records: list[bytes], street: int) -> tuple[int, list[dict]]:
    aliases = []
    while records[street] and records[street][0] == 0:
        raw = records[street]
        distance, end = 0, None
        for position, byte in enumerate(raw[1:], 1):
            distance = (distance << 7) | (byte & 127)
            demand(distance <= 0xFFFFFFFF, "House-number alias distance overflows uint32")
            if byte < 128:
                end = position + 1
                break
        demand(end == len(raw), "House-number alias must contain one complete distance")
        target = street - 1 - distance
        demand(0 <= target < street, "House-number alias target outside earlier streets")
        aliases.append({"streetID": street, "targetStreetID": target, "distance": distance})
        street = target
    return street, aliases


def lookup_house_numbers(frame: bytes, street_id: int) -> dict:
    """Return the supported street's numeric group and road word references.

    Status 0 means a group, -1 means an empty record or the original signed
    entry-word gate failed. InvalidError marks malformed/unsupported host input;
    it does not claim how firmware handles input outside the verified profile.
    The caller retains ownership of namespace and vector-block association.
    """
    demand(frame[:16] == b"HAUSNUMMERN".ljust(16, b" "), "Not a house-number frame")
    header = HouseNumberDecoder._header(frame)
    demand(int.from_bytes(frame[16:20], "big") + 20 == len(frame),
           "House-number frame length mismatch")
    demand(header["count"] >= 1 and header["table_offset"] >= 48
           and header["table_offset"] + header["table_size"] <= header["payload_offset"],
           "House-number index overlaps header or payload")
    first = header["table_offset"]
    demand(frame[first:first + 3] == b"\0\0\0", "House-number index must begin at zero")
    records = HouseNumberDecoder._records(frame, header)
    demand(type(street_id) is int and 0 <= street_id < len(records),
           "House-number street ID outside index")
    result = {"status": -1, "queriedStreetID": street_id,
              "canonicalStreetID": street_id, "aliases": [], "groups": []}
    # Native open compares the forwarded word as a signed 32-bit integer.
    if not 0 < header["entries"] < 0x80000000:
        return result
    target, aliases = _canonical(records, street_id)
    result.update(canonicalStreetID=target, aliases=aliases)
    record = records[target]
    if not record:
        return result
    demand(record[0] in (0x10, 0x30), "Unsupported house-number side profile")
    groups = HouseNumberDecoder._groups(record)
    demand(len(groups) == 1, "Unsupported multiple house-number groups")
    flags, left, right, chain = groups[0]
    demand(chain and len(chain[0]) == 3, "House-number lookup requires an absolute first reference")
    block, index, refs = None, None, []
    for item in chain:
        if len(item) == 3:
            index = ((item[0] & 0x3F) << 8) | item[1]
            block = item[2]
        elif len(item) == 2:
            index += (((item[0] & 0x1F) << 8) | item[1]) - 0x1000
        else:
            index += (item[0] & 0x1F) - 0x10
        demand(0 <= index <= 0x7FFF, "House-number road reference outside verified byte-offset profile")
        refs.append((block, index))
    result.update(status=0, groups=[AddressGroup(flags, left, right, refs).to_json()])
    return result
