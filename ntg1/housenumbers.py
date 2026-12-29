"""HAUSNUMMERN section: house numbers per street, attached to road links.

One record per street name ID of the tile's ZE-NAMEN section, holding a sequence of
address groups. A group carries a left-side and a right-side house-number descriptor
plus a chain of references to the VEKTORBLOCK link records the numbers sit on.

The descriptors are read as the original software reads them (house_numeric_reader; its
forms are in docs/archive/REA-HOUSE-NUMERIC-ENCODER.md). Verified on every intact
HAUSNUMMERN section on the disc: every record is consumed byte-exactly by this grammar,
and every resolved link reference points at a link record that carries the record's own
street name ID. See docs/archive/HOUSE-NUMBERS.md.
"""
from __future__ import annotations

from .core import Section, demand, uint
from .house_numeric_reader import read_sides

# Length of one position-chain element, by bits 5-6 of its first byte. Bit 7 of that
# byte means "another element follows".
_CHAIN_LENGTH = {0x00: 1, 0x20: 2, 0x40: 3, 0x60: 3}

# Shape names for the decoded side descriptors.
NONE, SINGLE, RUN, STEP2 = "none", "single", "run", "step2"


class HouseNumberSide:
    """One side of the street for one address group.

    The group's low nibble is the left side of the link in its stored from->to
    direction and the high nibble the right side: checked against OSM address
    positions on two independent tiles, 98% of low-nibble numbers fall left of
    the link and 97% of high-nibble numbers fall right of it.
    """

    def __init__(self, nibble: int, data: bytes, side: dict):
        """``side``: the first and last number and the step, as ``read_sides`` gives them."""
        self.nibble = nibble
        self.data = data
        self.first, self.last, self.step = side["first"], side["last"], side["step"]
        self.kind = (NONE if self.first is None else SINGLE if self.first == self.last
                     else STEP2 if self.step == 2 else RUN)

    def numbers(self) -> list:
        if self.first is None:
            return []
        step = self.step if self.last >= self.first else -self.step
        return list(range(self.first, self.last + step, step))

    def to_json(self) -> dict:
        return {"kind": self.kind, "first": self.first, "last": self.last,
                "step": self.step, "flags": self.nibble,
                "raw": " ".join("%02X" % b for b in self.data)}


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
            low, high, middle, q = read_sides(rec, p)
            demand(q < n, "House-number group runs past its record")
            left = HouseNumberSide(flags & 15, rec[p + 1:middle], low)
            right = HouseNumberSide(flags >> 4, rec[middle:q], high)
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
