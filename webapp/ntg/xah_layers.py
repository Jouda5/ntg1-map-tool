"""Encode contiguous value ranges and their XAC-STRUKTUR L1–L4 frames."""
from dataclasses import dataclass
from struct import pack
from typing import Tuple

from .core import demand


@dataclass(frozen=True)
class XahLayerRow:
    """One section's inputs for one layer.

    The two tuples hold the raw DWORDs at +0..+15 and +20..+43.
    The encoder derives the range start from preceding counts.
    """

    count: int
    prefix_words: Tuple[int, ...] = (0, 0, 0, 0)
    suffix_words: Tuple[int, ...] = (0, 0, 0, 0, 0, 0)


@dataclass(frozen=True)
class XahLayerFrames:
    value_count: int
    frames: Tuple[bytes, ...]


def encode_xah_layers(sections, *, omitted=()):
    """Return version 1 frames and the total for XACDB HEADER field +76.

    Each section contains four XahLayerRow inputs in selector order.
    Starts advance in section order, then selector order. To omit a layer,
    all its rows must have zero counts and zero metadata.
    """
    sections = tuple(tuple(rows) for rows in sections)
    omitted = tuple(omitted)
    demand(1 <= len(sections) <= 4092, 'XAH layer section count outside 1..4092')
    demand(all(type(layer) is int and 1 <= layer <= 4 for layer in omitted)
           and len(set(omitted)) == len(omitted), 'Invalid omitted XAH selectors')
    columns = [bytearray() for _ in range(4)]
    start = 0
    for rows in sections:
        demand(len(rows) == 4, 'Expected four XAH layers per section')
        for selector, row in enumerate(rows, 1):
            demand(isinstance(row, XahLayerRow), 'Invalid XAH layer row')
            demand(type(row.count) is int and 0 <= row.count <= 65535 - start,
                   'XAH range count or total outside unsigned 16-bit storage')
            demand(len(row.prefix_words) == 4 and len(row.suffix_words) == 6,
                   'Wrong XAH layer metadata width')
            words = (*row.prefix_words, *row.suffix_words)
            demand(all(type(word) is int and 0 <= word <= 0xffffffff for word in words),
                   'XAH layer metadata outside unsigned 32-bit storage')
            if selector in omitted:
                demand(row.count == 0 and not any(words), 'Omitted XAH layer has content')
                continue
            columns[selector - 1] += pack('>4I2H6I', *row.prefix_words, row.count, start, *row.suffix_words)
            start += row.count
    frames = []
    for selector, rows in enumerate(columns, 1):
        if selector in omitted:
            continue
        name = f'XAC-STRUKTUR L{selector} '.encode('ascii')
        frames.append(name + pack('>IHH', len(rows) + 4, 1, selector) + rows)
    return XahLayerFrames(start, tuple(frames))
