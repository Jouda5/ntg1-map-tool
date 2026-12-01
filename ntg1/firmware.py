"""Navigation software packages (``E10-40_*.DB`` members ``B003067x0.XBD/XB1D``).

Package layout (all four packages on V16/V19):

    +0      2,048-byte prefix (package identifiers)
    +2048   3,184-byte loader (identical in all packages)
    +5232   16-byte wrapper, big-endian: magic 0xE5564B32 ("\\xe5VK2"),
            wrapper+body size, load address, entry address
    +5248   compressed body (NRV2D-style LZ, see ``unpack``)
    ...     trailer (preserved, meaning unknown)

The decoded body is a raw big-endian SuperH image mapped at the load address
(0x0C002000 for all known packages). Open it with REA/Rizin as
``-a sh -b 32 -m 0x0c002000`` and ``e cfg.bigendian=true``.

``unpack`` is derived from the firmware's own loader routine and was
cross-checked against an independent C implementation on all four packages
(see docs/archive/SOFTWARE-DECOMPRESSION.md).
"""
from __future__ import annotations

from dataclasses import dataclass

LOADER_END = 5232
WRAPPER_MAGIC = 0xE5564B32
MASK = 0xFFFFFFFF


class DecodeError(ValueError):
    pass


@dataclass
class Package:
    prefix: bytes          # bytes 0..5232 (identifiers + loader)
    size: int              # wrapper word 1: wrapper + compressed body size
    load_address: int
    entry_address: int
    body: bytes            # compressed body
    trailer: bytes

    @property
    def loader(self) -> bytes:
        return self.prefix[2048:LOADER_END]


def split_package(raw: bytes) -> Package:
    if len(raw) < LOADER_END + 16:
        raise DecodeError("package too short")
    words = [int.from_bytes(raw[LOADER_END + i:LOADER_END + i + 4], "big") for i in range(0, 16, 4)]
    if words[0] != WRAPPER_MAGIC:
        raise DecodeError(f"bad wrapper magic {words[0]:#010x}")
    stop = LOADER_END + words[1]
    if words[1] < 16 or stop > len(raw):
        raise DecodeError("wrapper size out of bounds")
    return Package(raw[:LOADER_END], words[1], words[2], words[3], raw[LOADER_END + 16:stop], raw[stop:])


def unpack(data: bytes, cap: int = 32 * 1024 * 1024) -> tuple[bytes, dict]:
    """Decompress a package body. Returns (output, stats)."""
    if not isinstance(data, bytes) or not 0 < cap <= 32 * 1024 * 1024 or len(data) > 8 * 1024 * 1024:
        raise DecodeError("input/output domain")
    pos = 0
    buffer = 0
    bits = 0
    out = bytearray()
    previous = 1
    literals = matches = 0

    def byte() -> int:
        nonlocal pos
        if pos == len(data):
            raise DecodeError("input exhausted")
        value = data[pos]
        pos += 1
        return value

    def bit() -> int:
        nonlocal buffer, bits
        bits += 1
        if bits > 16 * len(data) + 128:
            raise DecodeError("control-bit budget")
        buffer = (buffer * 2) & MASK
        if buffer & 255 == 0:
            buffer = byte() * 2 + 1
        return (buffer >> 8) & 1

    def checked(v: int) -> int:
        if not 0 <= v <= MASK:
            raise DecodeError("prefix overflow")
        return v

    while True:
        while bit():
            if len(out) >= cap:
                raise DecodeError("output cap")
            out.append(byte())
            literals += 1
        code = 1
        while True:
            code = checked(2 * code + bit())
            if bit():
                break
            code = checked(2 * (code - 1) + bit())
        if code == 2:
            distance = previous
            seed = bit()
        else:
            if code < 3:
                raise DecodeError("offset prefix")
            encoded = checked((code - 3) * 256 + byte())
            if encoded == MASK:
                return bytes(out), dict(consumed=pos, output_size=len(out), control_bits=bits,
                                        literals=literals, matches=matches, end_marker=True)
            seed = (~encoded) & 1
            distance = (encoded >> 1) + 1
            previous = distance
        length = 2 * seed + bit()
        if length == 0:
            length = 1
            while True:
                length = checked(2 * length + bit())
                if bit():
                    break
            length = checked(length + 2)
        length += int(distance > 0x500) + 1
        if distance > len(out):
            raise DecodeError("lookbehind")
        if length > cap - len(out):
            raise DecodeError("output cap")
        for _ in range(length):
            out.append(out[-distance])
        matches += 1


def decode_package(raw: bytes) -> tuple[bytes, Package]:
    """Split and decompress a software package; returns (image, package)."""
    package = split_package(raw)
    image, _ = unpack(package.body)
    return image, package
