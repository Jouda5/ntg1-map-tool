"""Port of explorer/Sources/Directory.swift (TileDirectory portion used by the interactive explorer)."""
from __future__ import annotations

from dataclasses import dataclass, field

from .core import ascii_str, demand, uint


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
