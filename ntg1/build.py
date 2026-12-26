"""Disc builder: source ISO + member replacements -> new ISO.

Pipeline: every FLDB archive with a changed member is rebuilt with
``ntg1.fldb`` (re-layout, new member CRCs), the vendor ``.md5`` manifest is
regenerated for the changed archives, and the ISO is re-laid out with
``ntg1.iso.IsoTemplate``. Everything else is copied from the source
byte for byte.

Safety rule (docs/BRICK-RISK.md): the software and GPS archives are never
modified. ``DiscBuilder`` refuses to touch them.
"""
from __future__ import annotations

import datetime
import hashlib
import os
import re
import struct
from typing import Iterator, Optional

from . import fldb
from .core import Disc, UNLISTED_KINDS
from .iso import IsoTemplate

PROTECTED_ARCHIVES = ("E10-40_", "GPS")   # navigation software and GPS firmware


class DiscBuilder:
    def __init__(self, source: Disc):
        self.source = source
        self.template = IsoTemplate(source.read, source.size)
        self.containers = {c.name: c for c in source.containers}
        self.archives: dict[str, fldb.Archive] = {}
        self.changed: set[str] = set()
        self._md5_cache: dict[str, str] = {}
        self.root_files: dict[str, bytes] = {}   # files added to the disc's root (``add_root_file``)
        # A rebuilt archive whose members differ from the source's gets a new creation
        # time (its ID for the unit, ``fldb.directory_stamp``), or the unit takes the disc
        # for the one it saw before. ``keep_archive_ids`` keeps the source's times;
        # ``stamp_reference`` compares with another disc's archives instead of the source's.
        self.keep_archive_ids = False
        self.stamp_reference: Optional[Disc] = None
        self._stamped: set[str] = set()
        # The database stamp (``database_stamp``): the unit keeps the data it loaded from a
        # disc (tiles, tile table) across disc changes and restarts while this stamp is the
        # same, so a disc whose map members differ from the source's gets a new one.
        self.keep_database_stamp = False
        self._database_stamped = False
        self.database_stamp: Optional[str] = None    # the new stamp once written, else None

    # -- edits -------------------------------------------------------------
    def archive(self, container_name: str) -> fldb.Archive:
        if container_name not in self.archives:
            c = self.containers[container_name]
            self.archives[container_name] = fldb.parse(lambda o, n, _c=c: self.source.read(_c.offset + o, n), c.size)
        return self.archives[container_name]

    def container_of(self, member_name: str) -> str:
        for m in self.source.members:
            if m.name == member_name:
                return m.parent
        raise KeyError(member_name)

    def replace_member(self, member_name: str, data: bytes) -> None:
        container = self.container_of(member_name)
        if container.startswith(PROTECTED_ARCHIVES):
            raise PermissionError(f"{container} carries software/firmware and must stay byte-identical")
        fldb.replace(self.archive(container), member_name, data)
        self.changed.add(container)
        self._md5_cache.pop(container, None)
        self._stamped.discard(container)
        self._database_stamped = False

    def add_member(self, member_name: str, data: bytes, beside: str) -> None:
        """A new member in the archive that holds ``beside``."""
        container = self.container_of(beside)
        if container.startswith(PROTECTED_ARCHIVES):
            raise PermissionError(f"{container} carries software/firmware and must stay byte-identical")
        fldb.add(self.archive(container), member_name, data)
        self.changed.add(container)
        self._md5_cache.pop(container, None)
        self._stamped.discard(container)
        self._database_stamped = False

    def remove_member(self, member_name: str) -> None:
        container = self.container_of(member_name)
        if container.startswith(PROTECTED_ARCHIVES):
            raise PermissionError(f"{container} carries software/firmware and must stay byte-identical")
        fldb.remove(self.archive(container), member_name)
        self.changed.add(container)
        self._md5_cache.pop(container, None)
        self._stamped.discard(container)
        self._database_stamped = False

    def add_root_file(self, name: str, data: bytes) -> None:
        """A new file in the disc's root, its data after every other file (the OSM licence
        notice, ``ntg1/odbl.py``). The loader skips root files that are not FLDB archives,
        as it does the manifest. Only text notices are exempt from the manifest."""
        # Some non-ASCII letters become ASCII when the primary tree uppercases them.
        if not name.isascii():
            raise ValueError("A root attachment needs an ASCII file name")
        kind = name.rpartition(".")[2].lower()
        if kind == "md5" or kind == "db" or kind.startswith("db_") or any(
                m.parent.lower() == name.lower() for m in self.source.members):
            raise ValueError("A root attachment cannot replace an archive or the manifest")
        if not any(f.name.upper() == name.upper() for f in self.template.files):
            self.template.add_file(name, len(data))
        else:                                   # a source built by us: the notice is replaced
            name = next(f.name for f in self.template.files if f.name.upper() == name.upper())
        self.root_files[name] = data

    # -- output ------------------------------------------------------------
    def _map_key(self, disc_state: bool) -> bytes:
        """SHA-256 over every map archive's member records (name, size, CRC), as built
        (``disc_state`` False: as on the source). Archive IDs and member offsets are left out."""
        h = hashlib.sha256()
        for c in sorted(self.source.containers, key=lambda c: c.name):
            if c.name.startswith(PROTECTED_ARCHIVES) or c.size < fldb.TABLE_OFFSET:
                continue
            head = self.source.read(c.offset, fldb.TABLE_OFFSET)
            if head[20:24] != b"FLDB":
                continue
            if disc_state and c.name in self.archives:
                directory = self.archive(c.name).directory()
            else:
                count = struct.unpack_from("<I", head, 12)[0]
                directory = self.source.read(c.offset + fldb.TABLE_OFFSET, count * fldb.RECORD_SIZE)
            h.update(c.name.encode("latin1") + b"\0")
            for i in range(0, len(directory), fldb.RECORD_SIZE):
                h.update(directory[i + 4:i + fldb.RECORD_SIZE])      # size, name, CRC
        return h.digest()

    def _member_data(self, name: str) -> bytes:
        a = self.archive(self.container_of(name))
        m = next(m for m in a.members if m.name == name)
        return m.read(0, m.size)

    def _stamp_database(self) -> None:
        """A new database stamp in the XACDB header and the GDB's copy of it when the map
        members differ from the source's (see ``database_stamp``)."""
        if self._database_stamped or self.keep_database_stamp or not self.changed:
            return
        xah = next((m.name for m in self.source.members if m.name.lower().endswith(".xah")), None)
        gdb = next((m.name for m in self.source.members if m.name.lower().endswith(".gdb")), None)
        if xah is None or gdb is None:
            self._database_stamped = True
            return
        new_key = self._map_key(True)
        if new_key != self._map_key(False):
            x = bytearray(self._member_data(xah))
            g = bytearray(self._member_data(gdb))
            source_xah = self.source.read(next(m for m in self.source.members if m.name == xah).offset, 0x40)
            stamp = database_stamp(read_database_stamp(source_xah), new_key)
            write_database_stamp(x, g, stamp)
            self.replace_member(xah, bytes(x))
            self.replace_member(gdb, bytes(g))
            self.database_stamp = stamp
        self._database_stamped = True

    def _stamp(self, name: str) -> None:
        """Give a changed archive a new creation time if its members differ (see __init__)."""
        if name in self._stamped:
            return
        a = self.archive(name)
        reference = self.stamp_reference or self.source
        c = next((c for c in reference.containers if c.name == name), None)
        if c is None:
            raise KeyError(f"{name} is not on the reference disc")
        head = reference.read(c.offset, fldb.TABLE_OFFSET)
        source_time, count = struct.unpack_from("<I", head, 8)[0], struct.unpack_from("<I", head, 12)[0]
        directory = a.directory()
        same = directory == reference.read(c.offset + fldb.TABLE_OFFSET, count * fldb.RECORD_SIZE)
        if not self.keep_archive_ids:
            a.set_timestamp(source_time if same else fldb.directory_stamp(source_time, directory))
        self._stamped.add(name)

    def _manifest_item(self):
        return next(c for c in self.source.containers if c.kind == "md5")

    def _archive_md5(self, name: str) -> str:
        self._stamp(name)
        if name not in self._md5_cache:
            h = hashlib.md5()
            for chunk in self.archive(name).stream():
                h.update(chunk)
            self._md5_cache[name] = h.hexdigest()
        return self._md5_cache[name]

    def _root_payloads(self) -> dict:
        return {name.lower(): (name, data) for name, data in self.root_files.items()
                if name.rpartition(".")[2].lower() not in UNLISTED_KINDS}

    def manifest(self) -> bytes:
        self._stamp_database()
        item = self._manifest_item()
        raw = self.source.read(item.offset, item.size)
        lines = raw.split(b"\r\n")
        out = []
        extra = self._root_payloads()
        for line in lines:
            if line and b" *" in line:
                digest, name = line.split(b" *", 1)
                cname = name.decode("latin1")
                match = next((n for n in self.changed if n.lower() == cname.lower()), None)
                if match:
                    line = self._archive_md5(match).encode() + b" *" + name
                elif cname.lower() in extra:
                    _, data = extra.pop(cname.lower())
                    line = hashlib.md5(data).hexdigest().encode() + b" *" + name
            out.append(line)
        new = b"\r\n".join(out)
        assert len(new) == len(raw)
        for name, data in sorted(extra.values()):
            if new and not new.endswith(b"\r\n"):
                new += b"\r\n"
            new += hashlib.md5(data).hexdigest().encode() + b" *" + name.encode("ascii") + b"\r\n"
        return new

    def contents(self) -> dict:
        self._stamp_database()
        files = {}
        for name in sorted(self.changed):
            self._stamp(name)
            a = self.archive(name)
            files[name] = (a.size(), a.stream())
        if self.changed or self._root_payloads():
            m = self.manifest()
            files[self._manifest_item().name] = (len(m), iter([m]))
        for name, data in self.root_files.items():
            files[name] = (len(data), iter([data]))
        return files

    def stream(self, keep_trailing: bool = True) -> tuple[int, Iterator[bytes]]:
        contents = self.contents()
        _, _, total = self.template.build({k: v[0] for k, v in contents.items()}, keep_trailing)
        return total, self.template.stream(contents, keep_trailing)

    def write(self, path: str, keep_trailing: bool = True, progress=None) -> str:
        """Write the image to a new file; returns its SHA-256. ``progress(done, total,
        detail)`` reports bytes written; it may raise to stop, and the partial file is
        removed."""
        if os.path.exists(path):
            raise FileExistsError(path)
        if os.path.realpath(path) == os.path.realpath(self.source.path):
            raise ValueError("refusing to overwrite the source image")
        total, chunks = self.stream(keep_trailing)
        h = hashlib.sha256()
        written = 0
        tmp = path + ".partial"
        try:
            with open(tmp, "xb") as f:
                for chunk in chunks:
                    f.write(chunk)
                    h.update(chunk)
                    written += len(chunk)
                    if progress:
                        progress(min(written, total), total, "")
            if written != total:
                raise ValueError(f"wrote {written} bytes, expected {total}")
            os.rename(tmp, path)
        except BaseException:
            if os.path.exists(tmp):
                os.remove(tmp)
            raise
        return h.hexdigest()


XACDB_STAMP_AT = 0x28        # ED722.xah: "YYYYMMDDhhmmss", then two NULs and the database name
XACDB_NAME_AT = 0x38


def read_database_stamp(xah: bytes) -> str:
    if xah[:12] != b"XACDB HEADER":
        raise ValueError("not an XACDB header")
    stamp = xah[XACDB_STAMP_AT:XACDB_STAMP_AT + 14].decode("latin1")
    datetime.datetime.strptime(stamp, "%Y%m%d%H%M%S")
    return stamp


def database_stamp(source_stamp: str, key: bytes) -> str:
    """The database stamp of a built disc: the source's + 1 s .. 2^24 s (about 194 days),
    taken from the map members (``key``), so a rebuild of the same map gets the same stamp.

    The unit names a database by this stamp (XACDB header +0x28, the struct the firmware
    compares 16 bytes of; a copy sits in the GDB header). Vendor updates change it; ours
    kept V19's, so the unit kept the previous disc's tiles and tile table after a disc
    change and calculated the first routes on them (docs/HARDWARE-TESTS.md, v7b)."""
    then = datetime.datetime.strptime(source_stamp, "%Y%m%d%H%M%S")
    seconds = 1 + int.from_bytes(key[:4], "big") % (1 << 24)
    return (then + datetime.timedelta(seconds=seconds)).strftime("%Y%m%d%H%M%S")


def write_database_stamp(xah: bytearray, gdb: bytearray, stamp: str) -> None:
    """Put ``stamp`` into the XACDB header and into the GDB header's copy (14 digits, two
    NULs and the database name, within its first 4 KiB)."""
    read_database_stamp(bytes(xah))
    name = bytes(xah[XACDB_NAME_AT:XACDB_NAME_AT + 16]).split(b"\0", 1)[0]
    hits = [m.start() for m in re.finditer(rb"\d{14}\0\0" + re.escape(name) + rb"\0", bytes(gdb[:4096]))]
    if len(hits) != 1:
        raise ValueError(f"GDB: {len(hits)} copies of the database stamp")
    value = stamp.encode("ascii")
    assert len(value) == 14 and value.isdigit()
    xah[XACDB_STAMP_AT:XACDB_STAMP_AT + 14] = value
    gdb[hits[0]:hits[0] + 14] = value


def stream_sha256(chunks: Iterator[bytes]) -> tuple[str, int]:
    h, n = hashlib.sha256(), 0
    for c in chunks:
        h.update(c)
        n += len(c)
    return h.hexdigest(), n
