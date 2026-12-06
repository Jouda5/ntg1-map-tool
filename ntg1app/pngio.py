"""A minimal PNG writer for 8-bit greyscale images (no dependency besides numpy)."""
from __future__ import annotations

import struct
import zlib


def _chunk(kind: bytes, data: bytes) -> bytes:
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def png_gray(a) -> bytes:
    """PNG bytes of a 2-D ``uint8`` numpy array (row 0 at the top)."""
    import numpy as np
    a = np.ascontiguousarray(a, dtype=np.uint8)
    if a.ndim != 2:
        raise ValueError("png_gray needs a 2-D array")
    h, w = a.shape
    raw = b"".join(b"\0" + a[i].tobytes() for i in range(h))
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
            + _chunk(b"IDAT", zlib.compress(raw, 9)) + _chunk(b"IEND", b""))
