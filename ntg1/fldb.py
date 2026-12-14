"""FLDB archive model and writer (every ``*.DB*`` payload file on the disc).

Layout, all little-endian (observed on all 9 V19 archives):

    +0x000  u32 member-table offset (0x220)
    +0x004  u32 1
    +0x008  u32 creation time, Unix seconds (e.g. 0x450A9F47 = 2006-09-15 for the
            software archive, whose !dbinfo says "date 15-09-2006 13:58")
    +0x00C  u32 member count
    +0x010  u32 member-record size (36)
    +0x014  "FLDB"
    +0x020  optional "!dbinfo0001" text block (cdlabel/cdtitle/DB=n/3 ...), NUL padded
    +0x220  member records, 36 bytes each:
              +0 u32 payload offset (from archive start)  +4 u32 payload length
              +8 char[24] name (NUL terminated)           +32 u32 member CRC (fldb_crc)
    payloads: in record order; the first starts at the next 2,048-byte boundary
              after the table, each following one at the next boundary after
              the previous payload; the archive ends at the boundary after the
              last payload. All padding is zero.

``build`` reproduces this layout exactly. Unchanged archives rebuild
byte-identical, which is checked in tests.
"""
from __future__ import annotations

import hashlib
import struct
from dataclasses import dataclass, field
from typing import Callable, Iterable, Iterator, Optional

from . import fldb_crc

SECTOR = 2048
TABLE_OFFSET = 0x220
RECORD_SIZE = 36
CHUNK = 4 * 1024 * 1024

Reader = Callable[[int, int], bytes]  # (offset, size) -> bytes


def align(n: int, a: int = SECTOR) -> int:
    return (n + a - 1) // a * a


@dataclass
class Member:
    """One archive member. ``read(offset, size)`` supplies its bytes lazily."""
    name: str
    size: int
    read: Reader
    crc: Optional[int] = None  # known CRC for these exact bytes + zero padding; computed if None

    @classmethod
    def from_bytes(cls, name: str, data: bytes) -> "Member":
        return cls(name, len(data), lambda o, n, _d=data: _d[o:o + n])

    def chunks(self) -> Iterator[bytes]:
        p = 0
        while p < self.size:
            n = min(CHUNK, self.size - p)
            yield self.read(p, n)
            p += n

    def compute_crc(self) -> int:
        # The CRC is word-based; feed whole words and finish with zero padding.
        value, carry = 0, b""
        for chunk in self.chunks():
            data = carry + chunk
            cut = len(data) & ~3
            value = fldb_crc.update(value, data[:cut])
            carry = data[cut:]
        if carry:
            value = fldb_crc.update(value, carry + bytes(4 - len(carry)))
        return value


@dataclass
class Archive:
    header: bytes                      # bytes 0 .. 0x220 (count field is rewritten on build)
    members: list[Member] = field(default_factory=list)

    @property
    def timestamp(self) -> int:
        return struct.unpack_from("<I", self.header, 8)[0]

    def set_timestamp(self, value: int) -> None:
        self.header = self.header[:8] + struct.pack("<I", value & 0xFFFFFFFF) + self.header[12:]

    @property
    def dbinfo(self) -> str:
        return self.header[32:TABLE_OFFSET].split(b"\0", 1)[0].decode("latin1")

    def layout(self) -> tuple[list[int], int]:
        """Payload offsets and total archive size."""
        offsets, at = [], align(TABLE_OFFSET + RECORD_SIZE * len(self.members))
        for m in self.members:
            offsets.append(at)
            at = align(at + m.size)
        return offsets, at

    def size(self) -> int:
        return self.layout()[1]

    def directory(self) -> bytes:
        offsets, _ = self.layout()
        out = bytearray()
        for m, off in zip(self.members, offsets):
            name = m.name.encode("ascii")
            if len(name) > 23:
                raise ValueError(f"member name too long for FLDB: {m.name}")
            crc = m.crc if m.crc is not None else m.compute_crc()
            m.crc = crc
            out += struct.pack("<II", off, m.size) + name.ljust(24, b"\0") + struct.pack("<I", crc)
        return bytes(out)

    def stream(self) -> Iterator[bytes]:
        """The complete archive as a sequence of byte chunks."""
        header = bytearray(self.header)
        struct.pack_into("<I", header, 0, TABLE_OFFSET)
        struct.pack_into("<I", header, 12, len(self.members))
        struct.pack_into("<I", header, 16, RECORD_SIZE)
        offsets, total = self.layout()
        head = bytes(header) + self.directory()
        first = offsets[0] if offsets else align(len(head))
        yield head + bytes(first - len(head))
        at = first
        for m, off in zip(self.members, offsets):
            assert at == off
            written = 0
            for chunk in m.chunks():
                written += len(chunk)
                yield chunk
            if written != m.size:
                raise ValueError(f"member {m.name}: reader returned {written} bytes, expected {m.size}")
            end = align(off + m.size)
            if end > off + m.size:
                yield bytes(end - off - m.size)
            at = end
        assert at == total


def directory_stamp(source_time: int, directory: bytes) -> int:
    """The creation time for an archive whose member directory differs from its source's.

    The unit's CD manager keeps its table of an archive's members across disc changes
    and warm restarts ("nobss" memory) and knows the archive again by this field (it
    prints it as the archive's ID): a disc whose archives carry the same times and
    member counts as the disc before is taken for that disc, and its members are read
    at the old disc's offsets (car test of czechia-osm v7, Dec 14: the old map stayed,
    then "can't read DVD"). The new time is the source's plus 1 to 2**24 seconds,
    taken from a hash of the new directory (member offsets, sizes and CRCs), so the
    same content gets the same time and other content another one."""
    digest = hashlib.sha256(directory).digest()
    return (source_time + 1 + int.from_bytes(digest[:4], "big") % (1 << 24)) & 0xFFFFFFFF


def parse(read: Reader, size: int) -> Archive:
    """Parse an archive whose bytes are available through ``read`` (relative offsets)."""
    head = read(0, TABLE_OFFSET)
    table, one, _, count, stride = struct.unpack_from("<5I", head, 0)
    if head[20:24] != b"FLDB" or table != TABLE_OFFSET or stride != RECORD_SIZE:
        raise ValueError("not a supported FLDB archive")
    raw = read(TABLE_OFFSET, count * RECORD_SIZE)
    members = []
    for i in range(count):
        off, length = struct.unpack_from("<II", raw, i * RECORD_SIZE)
        name = raw[i * RECORD_SIZE + 8:i * RECORD_SIZE + 32].split(b"\0", 1)[0].decode("ascii")
        crc = struct.unpack_from("<I", raw, i * RECORD_SIZE + 32)[0]
        if off + length > size:
            raise ValueError(f"member {name} outside archive")
        members.append(Member(name, length, (lambda o, n, _b=off: read(_b + o, n)), crc))
    return Archive(head, members)


def remove(archive: Archive, name: str) -> None:
    """Drop one member; the following members move up (directory and layout are rebuilt)."""
    for i, m in enumerate(archive.members):
        if m.name == name:
            del archive.members[i]
            return
    raise KeyError(name)


def add(archive: Archive, name: str, data: bytes) -> None:
    """Append a member (the unit finds members by name: a hash index and a linear scan of
    the directory, so the place in the directory does not matter)."""
    if any(m.name == name for m in archive.members):
        raise KeyError(f"{name} is in the archive already")
    if len(name.encode("ascii")) > 23:
        raise ValueError("member name longer than 23 characters")
    archive.members.append(Member.from_bytes(name, data))


def replace(archive: Archive, name: str, data: bytes) -> None:
    """Swap one member's content (CRC recomputed on build)."""
    for i, m in enumerate(archive.members):
        if m.name == name:
            archive.members[i] = Member.from_bytes(name, data)
            return
    raise KeyError(name)
