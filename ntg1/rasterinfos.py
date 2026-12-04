"""``RASTERINFOS`` of a detailed tile: the 1 km cells the tile owns (ROADMAP M5).

Payload (big-endian):

| Offset | Content |
|---|---|
| 0 | u32 ``0x00020000`` (version) |
| 4-16 | s32 x min, y min, x max, y max (native units, negative west of Greenwich); the box is two cells wider and higher than the grid |
| 20, 24 | u32 columns, rows |
| 28, 32 | u32 cell width and height, 1000 in every tile |
| 36 | runs: u16 per run, bit 15 set for a run of cells the tile does not own, bits 14-0 the length |

The grid starts at (x min, y min); every tile uses one alignment (x = 91, y = 900
modulo 1000). 34 tiles own no cell (both Vatican tiles and 32 near-empty tiles): their
raster is a 0 x 0 grid with a placeholder box at (-1330909, 3029900). Runs go column by column (west to east), south to north
within a column, and end at every column end; a zero word pads the payload to 4 bytes.
Every tile of the disc re-encodes byte for byte (2,905 tiles).

The cells of neighbouring tiles do not overlap: the raster partitions the map, so the
firmware can tell which tile a position belongs to. A tile whose roads are replaced
keeps its area, and so its raster.
"""
from __future__ import annotations

from dataclasses import dataclass
from struct import pack, unpack_from

from .core import demand

VERSION = 0x00020000
CELL = 1000


@dataclass
class Raster:
    box: tuple                  # x min, y min, x max, y max
    cols: int
    rows: int
    owned: set                  # {(column, row)}

    def cell_of(self, x: int, y: int) -> tuple:
        return (int((x - self.box[0]) // CELL), int((y - self.box[1]) // CELL))

    def covers(self, x: int, y: int) -> bool:
        return self.cell_of(x, y) in self.owned


def decode(payload: bytes) -> Raster:
    version, x0, y0, x1, y1, cols, rows, cw, ch = unpack_from(">I4i4I", payload)
    demand(version == VERSION and cw == CELL and ch == CELL, "Unsupported RASTERINFOS header")
    owned, i = set(), 0
    for (w,) in (unpack_from(">H", payload, p) for p in range(36, len(payload), 2)):
        n = w & 0x7FFF
        if not w & 0x8000:
            owned |= {(j // rows, j % rows) for j in range(i, i + n)}
        i += n
    demand(i == cols * rows, "RASTERINFOS runs do not cover the grid")
    return Raster((x0, y0, x1, y1), cols, rows, owned)


def encode(r: Raster) -> bytes:
    words = []
    for c in range(r.cols):
        run, state = 0, None
        for row in range(r.rows):
            s = (c, row) in r.owned
            if s != state and run:
                words.append(run if state else 0x8000 | run)
                run = 0
            state = s
            run += 1
        if run:
            words.append(run if state else 0x8000 | run)
    if len(words) % 2:
        words.append(0)
    return pack(">I4i4I", VERSION, *r.box, r.cols, r.rows, CELL, CELL) + pack(">%dH" % len(words), *words)
