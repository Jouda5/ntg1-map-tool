"""HAUSNUMMERN section: house numbers per street, attached to road links.

One record per street name ID of the tile's ZE-NAMEN section, holding a sequence of
address groups. A group carries a left-side and a right-side house-number descriptor
plus a chain of references to the VEKTORBLOCK link records the numbers sit on.

Verified on every intact HAUSNUMMERN section on the disc: 99.8% of records are
consumed byte-exactly by this grammar, and every resolved link reference points at a
link record that carries the record's own street name ID. See docs/HOUSE-NUMBERS.md.
"""
from __future__ import annotations

from .core import Section, demand, uint

# Length of one position-chain element, by bits 5-6 of its first byte. Bit 7 of that
# byte means "another element follows".
_CHAIN_LENGTH = {0x00: 1, 0x20: 2, 0x40: 3, 0x60: 3}

# Number of payload bytes a side descriptor (one nibble of the group's flag byte)
# consumes. Bits 0-1 give the shape (0 none, 1 single number, 2 a run of consecutive
# numbers, 3 a run of every second number); bit 2 widens each number to two bytes;
# bit 3 adds one leading byte whose meaning is not established; bits 2+3 together
# mean this side's range is derived from the other side's and is always one byte.
# Widths for nibbles 8 and A are empirical: they are the only ones that let every
# record that uses them be consumed exactly, and both are rarer than 0.05%.
_SIDE_BYTES = (0, 1, 2, 2,  0, 2, 4, 4,  2, 2, 3, 3,  1, 1, 1, 1)

# Shape names for the decoded side descriptors.
NONE, SINGLE, RUN, STEP2, DERIVED, WIDE = "none", "single", "run", "step2", "derived", "wide"


class HouseNumberSide:
    """One side of the street for one address group.

    The group's low nibble is the left side of the link in its stored from->to
    direction and the high nibble the right side: checked against OSM address
    positions on two independent tiles, 98% of low-nibble numbers fall left of
    the link and 97% of high-nibble numbers fall right of it.
    """

    def __init__(self, nibble: int, data: bytes):
        self.nibble = nibble
        self.data = data
        self.kind = NONE if nibble in (0, 4) else WIDE
        self.modifier = None
        self.first = None
        self.last = None
        self.step = 1
        if nibble == 1:
            self.kind, self.first, self.last = SINGLE, data[0], data[0]
        elif nibble == 2:
            self.kind, self.first, self.last = RUN, data[0], data[1]
        elif nibble == 3:
            self.kind, self.first, self.last, self.step = STEP2, data[0], data[1], 2
        elif nibble == 5:
            self.kind = SINGLE
            self.first = self.last = (data[0] << 8) | data[1]
        elif nibble in (0x0A, 0x0B):
            # Two-byte start, then a signed count of steps biased by 0x80. On streets
            # that also carry nibble-5 wide numbers, the two-byte reading matches the
            # street's own number scale in 7,900 of 8,031 cases, and only the stepped
            # end keeps a step-2 range on one parity (the raw delta is odd half the
            # time, so "first + delta" would flip parity).
            self.step = 1 if nibble == 0x0A else 2
            self.kind = RUN if nibble == 0x0A else STEP2
            self.first = (data[0] << 8) | data[1]
            self.last = self.first + self.step * (data[2] - 0x80)
        elif nibble == 9:
            # A leading byte of unknown meaning, then a one-byte number. The number is
            # fixed by magnitude: it lands inside the street's own number range for
            # 93.7% of these fields, against 0.1% for a two-byte reading. The leading
            # byte is near-unique per address point and does not track the number, the
            # enclosing range, or the position within it -- see docs/HOUSE-NUMBERS.md.
            self.kind, self.first, self.last = SINGLE, data[1], data[1]
            self.modifier = data[0]
        elif nibble & 0x0C == 0x0C:
            self.kind = DERIVED

    def numbers(self) -> list:
        if self.first is None or self.last is None:
            return []
        step = self.step if self.last >= self.first else -self.step
        if (self.last - self.first) % step:
            out = [self.first, self.last]
        else:
            out = list(range(self.first, self.last + step, step))
        # A derived range can be shifted below 1, and a handful of nibble-9 fields
        # carry a zero number byte; 0.004% of sides, never a real house number.
        return [n for n in out if n >= 1]

    def to_json(self) -> dict:
        return {"kind": self.kind, "first": self.first, "last": self.last,
                "step": self.step, "flags": self.nibble, "modifier": self.modifier,
                "raw": " ".join("%02X" % b for b in self.data)}


def _resolve_derived(left: HouseNumberSide, right: HouseNumberSide) -> None:
    """A DERIVED side takes the other side's range shifted by two signed nibbles.

    The byte holds (first offset, last offset), each biased by 8, so 0x97 on a
    1-9 odd range on the other side gives 2-8 on this one.
    """
    for side, other in ((left, right), (right, left)):
        if side is None or other is None or side.kind != DERIVED or other.first is None:
            continue
        byte = side.data[0]
        side.first = other.first + (byte >> 4) - 8
        side.last = other.last + (byte & 15) - 8
        side.step = other.step
        side.kind = STEP2 if other.step == 2 else RUN


class AddressGroup:
    """One address point or range, with the links it belongs to."""

    def __init__(self, flags: int, left: HouseNumberSide, right: HouseNumberSide, chain: list):
        self.flags = flags
        self.left = left
        self.right = right
        self.chain = chain          # [(block, wordIndex), ...]

    def to_json(self) -> dict:
        return {"flags": self.flags, "left": self.left.to_json(), "right": self.right.to_json(),
                "leftNumbers": self.left.numbers(), "rightNumbers": self.right.numbers(),
                "links": [{"block": b, "wordIndex": i} for (b, i) in self.chain]}


class HouseNumberDecoder:
    @staticmethod
    def _header(b: bytes) -> dict:
        demand(len(b) >= 48, "HAUSNUMMERN section too short")
        demand(uint(b, 20, 2, big=True) == 5, "Unsupported house-number version")
        h = {"count": uint(b, 24, big=True), "table_offset": uint(b, 28, big=True),
             "table_size": uint(b, 32, big=True), "entries": uint(b, 36, big=True),
             "payload_offset": uint(b, 40, big=True), "payload_size": uint(b, 44, big=True)}
        demand(h["table_size"] == 3 * h["count"], "House-number index size does not match its count")
        demand(h["table_offset"] + h["table_size"] <= len(b), "House-number index outside section")
        demand(h["payload_offset"] + h["payload_size"] <= len(b), "House-number payload outside section")
        return h

    @staticmethod
    def _records(b: bytes, h: dict) -> list:
        t, p = h["table_offset"], h["payload_offset"]
        bounds = [int.from_bytes(b[t + 3 * i:t + 3 + 3 * i], "big") for i in range(h["count"])]
        demand(all(bounds[i] <= bounds[i + 1] for i in range(len(bounds) - 1)),
               "House-number index is not monotonic")
        demand(not bounds or bounds[-1] == h["payload_size"],
               "House-number index does not end at the payload size")
        return [b[p + bounds[i]:p + bounds[i + 1]] for i in range(len(bounds) - 1)]

    @staticmethod
    def _groups(rec: bytes) -> list:
        """Split one street's record into address groups, or raise InvalidError."""
        out, p, n = [], 0, len(rec)
        while p < n:
            flags = rec[p]
            lo, hi = flags & 15, flags >> 4
            width = _SIDE_BYTES[lo] + _SIDE_BYTES[hi]
            q = p + 1 + width
            demand(q < n, "House-number group runs past its record")
            left = HouseNumberSide(lo, rec[p + 1:p + 1 + _SIDE_BYTES[lo]])
            right = HouseNumberSide(hi, rec[p + 1 + _SIDE_BYTES[lo]:q])
            _resolve_derived(left, right)
            chain = []
            while True:
                demand(q < n, "House-number link chain runs past its record")
                head = rec[q]
                length = _CHAIN_LENGTH[head & 0x60]
                demand(q + length <= n, "House-number link reference runs past its record")
                chain.append(rec[q:q + length])
                q += length
                if not head & 0x80:
                    break
            out.append((flags, left, right, chain))
            p = q
        return out

    @staticmethod
    def decode(b: bytes, section: Section) -> dict:
        """Decode a whole HAUSNUMMERN section (20-byte frame included).

        Returns {"streets": {nameID: [AddressGroup, ...]}, "unparsed": [nameID, ...],
        "aliases": {nameID: the earlier name whose record it shares}, ...}.
        Link references are front-coded across the whole section, so records are walked
        in order and the running (block, word index) is carried between them.
        """
        demand(section.name == "HAUSNUMMERN", "Not a house-number section")
        h = HouseNumberDecoder._header(b)
        streets, unparsed, aliases = {}, [], {}
        block, index = None, None
        for name_id, rec in enumerate(HouseNumberDecoder._records(b, h)):
            if not rec:
                continue
            if rec[:1] == b"\0":
                # an alias: the street shares the record of an earlier one (00, then how
                # many names back, less one, in 7-bit groups); it holds no links itself
                distance = 0
                for byte in rec[1:]:
                    distance = (distance << 7) | (byte & 127)
                aliases[name_id] = name_id - 1 - distance
                continue
            try:
                raw = HouseNumberDecoder._groups(rec)
            except Exception:
                unparsed.append(name_id)
                # Link addresses are front-coded across records. A rejected record
                # may contain an absolute reference before the malformed suffix,
                # so the old running address is no longer safe for later deltas.
                # Wait for the next absolute reference to re-establish it.
                block, index = None, None
                continue
            groups = []
            for flags, left, right, chain in raw:
                refs = []
                for item in chain:
                    if len(item) == 3:
                        index = ((item[0] & 0x3F) << 8) | item[1]
                        block = item[2]
                    elif index is None:
                        continue
                    elif len(item) == 2:
                        index += (((item[0] & 0x1F) << 8) | item[1]) - 0x1000
                    else:
                        index += (item[0] & 0x1F) - 0x10
                    refs.append((block, index))
                groups.append(AddressGroup(flags, left, right, refs))
            streets[name_id] = groups
        return {"streets": streets, "unparsed": unparsed, "entries": h["entries"],
                "records": h["count"] - 1, "aliases": aliases}

    @staticmethod
    def decode_item(disc, item, inspection) -> dict:
        """Decode the tile's HAUSNUMMERN section and resolve links to file offsets."""
        section = next((s for s in inspection.sections
                        if s.name == "HAUSNUMMERN" and s.missing == 0), None)
        if section is None:
            return {}
        vector = [s.offset for s in inspection.sections if s.name == "VEKTORBLOCK"]
        result = HouseNumberDecoder.decode(disc.read(item.offset + section.offset, section.size), section)
        out = {}
        for name_id, groups in result["streets"].items():
            rows = []
            for g in groups:
                row = g.to_json()
                for ref in row["links"]:
                    b = ref["block"]
                    ref["recordOffset"] = (vector[b] + ref["wordIndex"] * 2
                                           if b is not None and b < len(vector) else None)
                rows.append(row)
            out[name_id] = rows
        return {"streets": out, "unparsed": result["unparsed"], "entries": result["entries"]}
