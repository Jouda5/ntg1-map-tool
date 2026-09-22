"""Port of explorer/Sources/Directory.swift (TileDirectory portion used by the interactive explorer)."""
from __future__ import annotations

from dataclasses import dataclass, field

from .core import ascii_str, demand, uint


@dataclass
class VectorBlockPartitions:
    """XAC v9 header offsets partition a contiguous vector-block region. Their
    routing/display meanings are deliberately not assigned here."""
    member: str
    base: int
    span: int
    blockOffsets: list
    cutoffBytes: list
    cutoffOrdinals: list
    # Fields 164 and 168 subdivide the first and third partition bands.
    # These names describe placement only, not navigation behavior.
    subcutoffBytes: list
    subcutoffOrdinals: list

    def to_json(self) -> dict:
        return {"member": self.member, "base": self.base, "span": self.span,
                "blockOffsets": self.blockOffsets, "cutoffBytes": self.cutoffBytes,
                "cutoffOrdinals": self.cutoffOrdinals, "subcutoffBytes": self.subcutoffBytes,
                "subcutoffOrdinals": self.subcutoffOrdinals}

    @staticmethod
    def decode(disc, item) -> "VectorBlockPartitions":
        demand(item.size >= 172 and disc.missing(item.offset, 172) == 0,
               "Truncated or unresolved vector partition header")
        header = disc.read(item.offset, 172)
        blocks = [s for s in disc.inspect(item).sections if s.name == "VEKTORBLOCK"]
        return VectorBlockPartitions.parse(header=header, blocks=blocks, member=item.name, member_size=item.size)

    @staticmethod
    def parse(header: bytes, blocks: list, member: str, member_size: int) -> "VectorBlockPartitions":
        demand(len(header) >= 172 and ascii_str(header[0:16]).strip() == "XAC HEADER" and uint(header, 20, 2, big=True) == 9,
               "Unsupported vector partition header")
        header_size = uint(header, 16, big=True) + 20
        demand(header_size >= 172 and header_size <= member_size, "Invalid XAC header size")
        base, span = uint(header, 116, big=True), uint(header, 120, big=True)
        demand(len(blocks) == uint(header, 112, big=True), "Vector partition count mismatch")
        if not blocks:
            demand(base == 0xffffffff and span == 0, "Invalid empty vector region")
        else:
            demand(base >= header_size and base % 4 == 0 and base <= member_size and span <= member_size - base,
                   "Vector region outside member")
            cursor = base
            for block in blocks:
                demand(block.name == "VEKTORBLOCK" and block.offset == cursor and block.size >= 24
                       and block.size % 4 == 0 and block.size <= member_size - cursor,
                       "Invalid or noncontiguous vector region")
                cursor += block.size
            demand(cursor == base + span, "Vector partition span mismatch")

        starts = [b.offset - base for b in blocks] + [span]
        cutoff_bytes = [uint(header, off, big=True) for off in range(124, 140, 4)]
        demand(all(a <= b for a, b in zip(cutoff_bytes, cutoff_bytes[1:])), "Unordered vector cutoffs")
        cutoff_ordinals = []
        for value in cutoff_bytes:
            demand(value in starts, "Vector cutoff misses block boundary")
            cutoff_ordinals.append(starts.index(value))

        subcutoff_bytes = [uint(header, off, big=True) for off in (164, 168)]
        subcutoff_ordinals = []
        for value in subcutoff_bytes:
            demand(value in starts, "Vector subcutoff misses block boundary")
            subcutoff_ordinals.append(starts.index(value))
        demand(subcutoff_ordinals[0] <= cutoff_ordinals[0]
               and cutoff_ordinals[1] <= subcutoff_ordinals[1] <= cutoff_ordinals[2],
               "Vector subcutoff outside partition band")
        return VectorBlockPartitions(member=member, base=base, span=span, blockOffsets=[b.offset for b in blocks],
                                      cutoffBytes=cutoff_bytes, cutoffOrdinals=cutoff_ordinals,
                                      subcutoffBytes=subcutoff_bytes, subcutoffOrdinals=subcutoff_ordinals)


@dataclass
class TileDirectory:
    neighbors: dict = field(default_factory=dict)
    memberTiles: dict = field(default_factory=dict)
    tileMembers: dict = field(default_factory=dict)
    asymmetricPairs: list = field(default_factory=list)
    omittedHeaders: list = field(default_factory=list)
    sourceOffset: int = 0

    def direct_members(self, name: str) -> list:
        tile_id = self.memberTiles.get(name)
        if tile_id is None:
            return []
        out = []
        for other in self.neighbors.get(tile_id, []):
            out.extend(self.tileMembers.get(other, []))
        return sorted(out)

    @staticmethod
    def parse(b: bytes) -> dict:
        demand(len(b) >= 6 and len(b) % 2 == 0 and uint(b, 0, 2, big=True) == 1, "Unsupported neighbor directory")
        rows: dict[int, list] = {}
        current: list[int] = []
        padding = False
        for at in range(4, len(b), 2):
            w = uint(b, at, 2, big=True)
            if w == 65535:
                if not current:
                    padding = True
                    continue
                demand(not padding and current[0] not in rows, "Duplicate or misplaced tile directory row")
                rows[current[0]] = current[1:]
                current = []
            else:
                demand(not padding, "Data after neighbor-directory padding")
                current.append(w)
        demand(not current, "Unterminated neighbor list")
        for tid, ns in rows.items():
            demand(len(set(ns)) == len(ns) and tid not in ns and all(n in rows for n in ns),
                   "Invalid neighbor references")
        return rows

    @staticmethod
    def decode(disc) -> "TileDirectory":
        demand(disc.content_is_verified or disc.knownMap, "Tile directory requires a fully verified ISO")
        xah = next((m for m in disc.members if m.name == "ED722.xah"), None)
        demand(xah is not None, "No intact neighbor directory")
        section = next((s for s in disc.inspect(xah).sections if s.name == "NACHBARN" and s.missing == 0), None)
        demand(section is not None, "No intact neighbor directory")
        result = TileDirectory()
        result.sourceOffset = xah.offset + section.offset
        result.neighbors = TileDirectory.parse(disc.read(xah.offset + section.offset + 20, section.size - 20))
        for item in disc.members:
            if item.kind != "xac":
                continue
            if item.size < 100 or disc.missing(item.offset, 100) != 0:
                result.omittedHeaders.append(item.name)
                continue
            b = disc.read(item.offset, 100)
            if ascii_str(b[0:16]).strip() != "XAC HEADER" or uint(b, 20, 2, big=True) != 9:
                result.omittedHeaders.append(item.name)
                continue
            tile_id = uint(b, 76, 2, big=True)
            demand(tile_id in result.neighbors, "Tile header ID absent from neighbor directory")
            result.memberTiles[item.name] = tile_id
            result.tileMembers.setdefault(tile_id, []).append(item.name)
        for tid in sorted(result.neighbors.keys()):
            for other in result.neighbors[tid]:
                if tid not in result.neighbors.get(other, []):
                    result.asymmetricPairs.append([tid, other])
        return result

    def to_json(self) -> dict:
        return {
            "neighborCount": len(self.neighbors),
            "asymmetricPairs": self.asymmetricPairs,
            "omittedHeaders": self.omittedHeaders,
        }
