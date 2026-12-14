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

import hashlib
import os
import struct
from typing import Iterator, Optional

from . import fldb
from .core import Disc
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

    def add_member(self, member_name: str, data: bytes, beside: str) -> None:
        """A new member in the archive that holds ``beside``."""
        container = self.container_of(beside)
        if container.startswith(PROTECTED_ARCHIVES):
            raise PermissionError(f"{container} carries software/firmware and must stay byte-identical")
        fldb.add(self.archive(container), member_name, data)
        self.changed.add(container)
        self._md5_cache.pop(container, None)
        self._stamped.discard(container)

    def remove_member(self, member_name: str) -> None:
        container = self.container_of(member_name)
        if container.startswith(PROTECTED_ARCHIVES):
            raise PermissionError(f"{container} carries software/firmware and must stay byte-identical")
        fldb.remove(self.archive(container), member_name)
        self.changed.add(container)
        self._md5_cache.pop(container, None)
        self._stamped.discard(container)

    def add_root_file(self, name: str, data: bytes) -> None:
        """A new file in the disc's root, its data after every other file (the OSM licence
        notice, ``ntg1/odbl.py``). The loader skips root files that are not FLDB archives,
        as it does the manifest; the manifest does not list it."""
        if not any(f.name.upper() == name.upper() for f in self.template.files):
            self.template.add_file(name, len(data))
        else:                                   # a source built by us: the notice is replaced
            name = next(f.name for f in self.template.files if f.name.upper() == name.upper())
        self.root_files[name] = data

    # -- output ------------------------------------------------------------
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

    def manifest(self) -> bytes:
        item = self._manifest_item()
        raw = self.source.read(item.offset, item.size)
        lines = raw.split(b"\r\n")
        out = []
        for line in lines:
            if line and b" *" in line:
                digest, name = line.split(b" *", 1)
                cname = name.decode("latin1")
                match = next((n for n in self.changed if n.lower() == cname.lower()), None)
                if match:
                    line = self._archive_md5(match).encode() + b" *" + name
            out.append(line)
        new = b"\r\n".join(out)
        assert len(new) == len(raw)
        return new

    def contents(self) -> dict:
        files = {}
        for name in self.changed:
            self._stamp(name)
            a = self.archive(name)
            files[name] = (a.size(), a.stream())
        if self.changed:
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


def stream_sha256(chunks: Iterator[bytes]) -> tuple[str, int]:
    h, n = hashlib.sha256(), 0
    for c in chunks:
        h.update(c)
        n += len(c)
    return h.hexdigest(), n
