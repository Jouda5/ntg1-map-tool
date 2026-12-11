"""Template-based ISO9660 + Joliet writer for the NTG1 disc layout.

The navigation discs are mkisofs images with one flat root directory, the same
file extents referenced from the primary (ISO9660) and Joliet trees, file data
packed back-to-back in LBA order from LBA 30, then 150 zero sectors (mkisofs
padding) and, on the V19 dump only, one extra zero sector after the declared
volume.

Instead of re-creating mkisofs output, ``IsoTemplate`` keeps every byte
before the first file (system area, volume descriptors, path tables, both root
directories) and only patches what a re-layout changes: each file's extent
LBA and size in both directory trees (both-endian fields), and the volume space
size in both volume descriptors. Path tables reference only the root
directory, which doesn't move. An unchanged layout therefore reproduces the
source image byte for byte (checked in tests). Limits: flat root only, files
< 4 GiB (single extent), the same file set as the template plus files added to
the root with ``add_file`` (their records go into the root directories' unused
room, their data after every other file).
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Callable, Iterable, Iterator, Optional

SECTOR = 2048
Reader = Callable[[int, int], bytes]


def _both32(value: int) -> bytes:
    return struct.pack("<I", value) + struct.pack(">I", value)


@dataclass
class IsoFile:
    name: str               # Joliet name (as shown by the readers)
    lba: int
    size: int
    records: list[int]      # absolute offsets of its directory records (primary + Joliet)


class IsoTemplate:
    def __init__(self, read: Reader, image_size: int):
        self.read = read
        self.image_size = image_size
        self.descriptors: list[int] = []   # absolute offsets of PVD / SVD sectors
        roots = self.roots = []            # (descriptor type, root LBA, root size)
        for sector in range(16, 64):
            d = read(sector * SECTOR, SECTOR)
            if d[1:6] != b"CD001":
                raise ValueError("bad volume descriptor")
            if d[0] in (1, 2):
                self.descriptors.append(sector * SECTOR)
                root = d[156:156 + 34]
                roots.append((d[0], struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0]))
            if d[0] == 255:
                break
        pvd = read(16 * SECTOR, SECTOR)
        if struct.unpack_from("<H", pvd, 128)[0] != SECTOR:
            raise ValueError("only 2048-byte blocks supported")
        self.volume_sectors = struct.unpack_from("<I", pvd, 80)[0]
        files: dict[int, IsoFile] = {}
        for kind, lba, size in roots:
            data = read(lba * SECTOR, size)
            p = 0
            while p < len(data):
                n = data[p]
                if n == 0:
                    p = (p // SECTOR + 1) * SECTOR
                    continue
                r = data[p:p + n]
                name_raw = r[33:33 + r[32]]
                if name_raw not in (b"\0", b"\1"):
                    if r[25] & 2:
                        raise ValueError("subdirectories are not supported by the template writer")
                    flba, fsize = struct.unpack_from("<I", r, 2)[0], struct.unpack_from("<I", r, 10)[0]
                    f = files.setdefault(flba, IsoFile("", flba, fsize, []))
                    if f.size != fsize:
                        raise ValueError("primary and Joliet sizes differ")
                    f.records.append(lba * SECTOR + p)
                    if kind == 2:
                        f.name = name_raw.decode("utf-16-be")
                    elif not f.name:
                        f.name = name_raw.decode("ascii").split(";")[0]
                p += n
        self.files = sorted(files.values(), key=lambda f: f.lba)
        self.first_lba = self.files[0].lba
        end = self.first_lba
        for f in self.files:
            if f.lba != end:
                raise ValueError(f"file {f.name} is not packed (LBA {f.lba}, expected {end})")
            end += (f.size + SECTOR - 1) // SECTOR
        self.files_end_lba = end
        self.pad_sectors = self.volume_sectors - end          # mkisofs: 150
        self.trailing_bytes = image_size - self.volume_sectors * SECTOR  # V19 dump: 2048
        self.head = read(0, self.first_lba * SECTOR)
        for off in [r for f in self.files for r in f.records] + self.descriptors:
            if off >= len(self.head):
                raise ValueError("metadata outside the head region")

    def file(self, name: str) -> IsoFile:
        for f in self.files:
            if f.name == name:
                return f
        raise KeyError(name)

    def add_file(self, name: str, size: int) -> IsoFile:
        """A new file in the root of both trees (``name``: as the Joliet tree shows it; the
        primary tree gets it in capitals). Its records go in at their sorted place in the
        root directories, which must have the room within their first sector (the NTG1
        discs use a few hundred of its 2,048 bytes); the records after it move down. The
        file's data comes last, after every other file; ``stream`` needs it in
        ``contents``."""
        if any(f.name.upper() == name.upper() for f in self.files):
            raise ValueError("%s is on the disc already" % name)
        if not name or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_." for c in name.upper()) \
                or name.count(".") != 1:
            raise ValueError("%r: only letters, digits, '_' and one '.'" % name)
        head = bytearray(self.head)
        new = IsoFile(name, -1, size, [])
        for kind, lba, length in self.roots:
            start = lba * SECTOR
            records, p = [], 0                      # (offset in the directory, length, identifier)
            while p < min(length, SECTOR) and head[start + p]:
                n = head[start + p]
                records.append((p, n, bytes(head[start + p + 33:start + p + 33 + head[start + p + 32]])))
                p += n
            used = p
            if any(head[start + used:start + min(length, SECTOR)]) or length > SECTOR and any(
                    self.read(start + SECTOR, length - SECTOR)[:1]):
                raise ValueError("the root directory goes on past its first sector")
            if kind == 2:
                ident = name.encode("utf-16-be")
            else:
                versioned = any(b";" in i for _, _, i in records[2:])
                ident = (name.upper() + (";1" if versioned else "")).encode("ascii")
            n = 33 + len(ident) + (1 - len(ident) % 2)
            if used + n > min(length, SECTOR):
                raise ValueError("no room for %s in the root directory" % name)
            model = records[2][0] if len(records) > 2 else records[0][0]
            rec = bytearray(n)
            rec[0] = n
            rec[18:25] = head[start + model + 18:start + model + 25]    # a file's recording time
            rec[28:32] = struct.pack("<H", 1) + struct.pack(">H", 1)     # volume sequence number
            rec[32] = len(ident)
            rec[33:33 + len(ident)] = ident
            at = next((o for o, _, i in records[2:] if _sort_key(i, kind) > _sort_key(ident, kind)), used)
            head[start + at:start + used + n] = bytes(rec) + bytes(head[start + at:start + used])
            for f in self.files:
                f.records = [r + n if start + at <= r < start + used else r for r in f.records]
            new.records.append(start + at)
        if len(head) != len(self.head):
            raise AssertionError("head size changed")
        self.head = bytes(head)
        self.files.append(new)
        return new

    def build(self, sizes: dict[str, int], keep_trailing: bool = True) -> tuple[bytes, list[int], int]:
        """Patched head, new LBAs (template order) and total image size for new file sizes."""
        head = bytearray(self.head)
        lbas, lba = [], self.first_lba
        for f in self.files:
            size = sizes.get(f.name, f.size)
            if size >= 1 << 32:
                raise ValueError(f"{f.name}: ISO9660 single-extent files must be < 4 GiB")
            lbas.append(lba)
            for off in f.records:
                head[off + 2:off + 10] = _both32(lba)
                head[off + 10:off + 18] = _both32(size)
            lba += (size + SECTOR - 1) // SECTOR
        volume = lba + self.pad_sectors
        for off in self.descriptors:
            head[off + 80:off + 88] = _both32(volume)
        total = volume * SECTOR + (self.trailing_bytes if keep_trailing else 0)
        return bytes(head), lbas, total

    def stream(self, contents: dict[str, tuple[int, Iterable[bytes]]], keep_trailing: bool = True) -> Iterator[bytes]:
        """Yield the full image. ``contents`` maps file name -> (size, chunks); missing names copy the template."""
        sizes = {name: size for name, (size, _) in contents.items()}
        head, lbas, total = self.build(sizes, keep_trailing)
        yield head
        for f, lba in zip(self.files, lbas):
            if f.lba < 0 and f.name not in contents:
                raise ValueError(f"{f.name}: an added file needs its contents")
            if f.name in contents:
                size, chunks = contents[f.name]
            else:
                size, chunks = f.size, _copy(self.read, f.lba * SECTOR, f.size)
            written = 0
            for c in chunks:
                written += len(c)
                yield c
            if written != size:
                raise ValueError(f"{f.name}: produced {written} bytes, declared {size}")
            if size % SECTOR:
                yield bytes(SECTOR - size % SECTOR)
        yield bytes(self.pad_sectors * SECTOR)
        if keep_trailing and self.trailing_bytes:
            yield bytes(self.trailing_bytes)


def _sort_key(ident: bytes, kind: int) -> bytes:
    """Directory order: by name, then extension (ISO 9660 9.3), the version left out."""
    if kind == 2:
        return ident
    base = ident.split(b";")[0]
    name, _, ext = base.partition(b".")
    return name.ljust(32, b" ") + b"." + ext


def _copy(read: Reader, offset: int, size: int, chunk: int = 4 * 1024 * 1024) -> Iterator[bytes]:
    p = 0
    while p < size:
        n = min(chunk, size - p)
        yield read(offset + p, n)
        p += n
