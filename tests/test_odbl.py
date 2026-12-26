"""The OpenStreetMap licence notice on the disc (ntg1/odbl.py) and the root file it needs
(ntg1/iso.py ``IsoTemplate.add_file``, ``DiscBuilder.add_root_file``), on a small image
laid out like the NTG1 discs (mkisofs: one flat root in a primary and a Joliet tree)."""
from __future__ import annotations

import hashlib
import os
import struct
import tempfile
import unittest
import zlib

from tests.test_osm import field, tiny_pbf

SECTOR = 2048


def _both32(v: int) -> bytes:
    return struct.pack("<I", v) + struct.pack(">I", v)


def _record(ident: bytes, lba: int, size: int, flags: int = 0) -> bytes:
    n = 33 + len(ident) + (1 - len(ident) % 2)
    r = bytearray(n)
    r[0] = n
    r[2:10] = _both32(lba)
    r[10:18] = _both32(size)
    r[18:25] = bytes([126, 10, 27, 12, 0, 0, 4])          # 2026-10-27 12:00:00 +01:00
    r[25] = flags
    r[28:32] = struct.pack("<H", 1) + struct.pack(">H", 1)
    r[32] = len(ident)
    r[33:33 + len(ident)] = ident
    return bytes(r)


def small_image(files: dict, pad: int = 3, trailing: int = 0) -> bytes:
    """An image with ``files`` ({Joliet name: data}) in the order given, from LBA 30."""
    first = 30
    lbas, lba = {}, first
    for name, data in files.items():
        lbas[name] = lba
        lba += (len(data) + SECTOR - 1) // SECTOR
    volume = lba + pad
    image = bytearray(volume * SECTOR + trailing)
    roots = {1: 23, 2: 24}
    for kind, sector in ((1, 16), (2, 17)):
        d = bytearray(SECTOR)
        d[0], d[1:6], d[6] = kind, b"CD001", 1
        d[80:88] = _both32(volume)
        d[128:132] = struct.pack("<H", SECTOR) + struct.pack(">H", SECTOR)
        if kind == 2:
            d[88:91] = b"%/E"
        d[156:190] = _record(b"\0", roots[kind], SECTOR, 2)
        image[sector * SECTOR:(sector + 1) * SECTOR] = d
    image[18 * SECTOR:18 * SECTOR + 6] = b"\xffCD001"
    for kind, lba in roots.items():
        recs = _record(b"\0", lba, SECTOR, 2) + _record(b"\1", lba, SECTOR, 2)
        for name in sorted(files, key=(lambda n: n.upper()) if kind == 1 else (lambda n: n.encode("utf-16-be"))):
            ident = (name.upper() + ";1").encode() if kind == 1 else name.encode("utf-16-be")
            recs += _record(ident, lbas[name], len(files[name]))
        image[lba * SECTOR:lba * SECTOR + len(recs)] = recs
    for name, data in files.items():
        image[lbas[name] * SECTOR:lbas[name] * SECTOR + len(data)] = data
    return bytes(image)


def _read(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def sample_files() -> dict:
    payloads = {"E10-40_1_EU.DB": b"software" * 300, "kN172EUx13_0.db_XAC": bytes(range(256)) * 20,
                "SDB_1.DB": b"voice" * 5}
    manifest = b"\r\n".join(hashlib.md5(d).hexdigest().encode() + b" *" + n.encode() for n, d in payloads.items())
    return {"W211_High_1.md5": manifest + b"\r\n", **payloads}


class RootFile(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.files = sample_files()
        self.source = os.path.join(self.dir.name, "source.iso")
        with open(self.source, "wb") as f:
            f.write(small_image(self.files))

    def open(self, path):
        from ntg1.core import Disc
        d = Disc(path, require_full_integrity=False)
        self.addCleanup(d.close)
        return d

    def test_binary_root_file_is_checked_after_add_and_replace(self):
        from ntg1.build import DiscBuilder
        path = self.source
        for i, data in enumerate((b"sample", b"new sample")):
            builder = DiscBuilder(self.open(path))
            builder.add_root_file("EXTRA.BIN", data)
            path = os.path.join(self.dir.name, "extra%d.iso" % i)
            builder.write(path)
            disc = self.open(path)
            disc.verify_full_integrity(use_cache=False)
            self.assertEqual(disc.expectedMD5["extra.bin"], hashlib.md5(data).hexdigest())
            self.assertEqual(disc.verifiedMD5Count, 4)

    def test_existing_archive_and_manifest_are_not_extra_files(self):
        from ntg1.build import DiscBuilder
        builder = DiscBuilder(self.open(self.source))
        for name in ("SDB_1.DB", "W211_High_1.md5"):
            with self.assertRaises(ValueError):
                builder.add_root_file(name, b"")
        self.assertEqual(builder.root_files, {})

    def test_attachment_name_must_be_ascii_before_uppercasing(self):
        from ntg1.build import DiscBuilder
        builder = DiscBuilder(self.open(self.source))
        for name in ("straße.bin", "ı.bin"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                builder.add_root_file(name, b"data")
        self.assertEqual(builder.root_files, {})

    def test_unchanged_layout_is_byte_identical(self):
        from ntg1.iso import IsoTemplate
        raw = _read(self.source)
        t = IsoTemplate(lambda o, n: raw[o:o + n], len(raw))
        self.assertEqual(b"".join(t.stream({})), raw)

    def test_added_file_in_both_trees_sorted_and_last(self):
        from ntg1.build import DiscBuilder
        from ntg1.iso import IsoTemplate
        text = b"Map data (c) OpenStreetMap contributors\r\n" * 70        # more than a sector
        b = DiscBuilder(self.open(self.source))
        b.add_root_file("OSM_LICENSE.TXT", text)
        out = os.path.join(self.dir.name, "out.iso")
        b.write(out)
        d = self.open(out)
        by_name = {c.name: c for c in d.containers}
        self.assertEqual(sorted(by_name), sorted(list(self.files) + ["OSM_LICENSE.TXT"]))
        self.assertEqual(d.read(by_name["OSM_LICENSE.TXT"].offset, len(text)), text)
        for name, data in self.files.items():
            self.assertEqual(d.read(by_name[name].offset, by_name[name].size), data)
        self.assertEqual(max(by_name.values(), key=lambda c: c.offset).name, "OSM_LICENSE.TXT")
        d.verify_full_integrity(use_cache=False)          # the manifest does not list it
        self.assertEqual(d.verifiedMD5Count, 3)
        raw = _read(out)
        t = IsoTemplate(lambda o, n: raw[o:o + n], len(raw))   # both trees agree on it
        self.assertEqual(t.file("OSM_LICENSE.TXT").size, len(text))
        self.assertEqual(len(t.file("OSM_LICENSE.TXT").records), 2)
        for kind, lba, _ in t.roots:                     # the records stay in directory order
            names, p = [], lba * SECTOR
            while raw[p]:
                n = raw[p]
                names.append(raw[p + 33:p + 33 + raw[p + 32]])
                p += n
            from ntg1.iso import _sort_key
            self.assertEqual(names[2:], sorted(names[2:], key=lambda i: _sort_key(i, kind)))
            self.assertIn(b"OSM_LICENSE.TXT;1" if kind == 1 else "OSM_LICENSE.TXT".encode("utf-16-be"), names)
        self.assertEqual(struct.unpack_from("<I", raw, 16 * SECTOR + 80)[0] * SECTOR, len(raw))

    def test_the_same_name_twice_and_bad_names(self):
        from ntg1.iso import IsoTemplate
        raw = _read(self.source)
        t = IsoTemplate(lambda o, n: raw[o:o + n], len(raw))
        with self.assertRaises(ValueError):
            t.add_file("sdb_1.db", 3)
        for bad in ("OSM LICENSE.TXT", "LICENSE", "A.B.C", "ČÁST.TXT"):
            with self.assertRaises(ValueError):
                t.add_file(bad, 3)

    def test_a_full_root_directory_is_refused(self):
        from ntg1.iso import IsoTemplate
        files = {("F%03d.DB" % i): b"x" for i in range(41)}     # 41 Joliet records fill 2 KB
        raw = small_image(files)
        t = IsoTemplate(lambda o, n: raw[o:o + n], len(raw))
        with self.assertRaises(ValueError):
            t.add_file("OSM_LICENSE.TXT", 10)

    def test_an_added_file_needs_its_data(self):
        from ntg1.iso import IsoTemplate
        raw = _read(self.source)
        t = IsoTemplate(lambda o, n: raw[o:o + n], len(raw))
        t.add_file("OSM_LICENSE.TXT", 10)
        with self.assertRaises(ValueError):
            b"".join(t.stream({}))

    def test_a_source_with_the_notice_gets_it_replaced(self):
        from ntg1.build import DiscBuilder
        b = DiscBuilder(self.open(self.source))
        b.add_root_file("OSM_LICENSE.TXT", b"first")
        first = os.path.join(self.dir.name, "first.iso")
        b.write(first)
        b = DiscBuilder(self.open(first))
        b.add_root_file("OSM_LICENSE.TXT", b"second notice")
        second = os.path.join(self.dir.name, "second.iso")
        b.write(second)
        d = self.open(second)
        c = next(c for c in d.containers if c.name == "OSM_LICENSE.TXT")
        self.assertEqual(d.read(c.offset, c.size), b"second notice")
        self.assertEqual(len(d.containers), 5)


class Notice(unittest.TestCase):
    def test_text(self):
        from ntg1 import odbl
        text = odbl.notice(["BE", "NL", "LU", "BE"], dates={"europe/belgium": "2026-12-09 21:21 UTC"}).decode("ascii")
        self.assertIn("(c) OpenStreetMap contributors", text)
        self.assertIn(odbl.COPYRIGHT_URL, text)
        self.assertIn(odbl.LICENCE_URL, text)
        self.assertEqual(text.count("    BE  Belgium"), 1)
        self.assertIn("europe/belgium      data as of 2026-12-09 21:21 UTC", text)
        self.assertIn("\r\neurope/luxembourg".replace("\r\n", "\r\n    "), text)
        self.assertNotIn("\n", text.replace("\r\n", ""))
        self.assertEqual(odbl.notice(["LU"], dates={}), odbl.notice(["LU"], dates={}))   # no build date

    def test_dates_from_the_extracts(self):
        from ntg1 import odbl
        from ntg1.osm_country import extract_file
        head = field(4, b"OsmSchema-V0.6") + field(16, b"osmium/1.16") + field(32, 1796851260)
        blob = field(2, len(head)) + field(3, zlib.compress(head))
        header = field(1, b"OSMHeader") + field(3, len(blob))
        with tempfile.TemporaryDirectory() as d:
            with open(extract_file("europe/luxembourg", d), "wb") as f:
                f.write(struct.pack(">I", len(header)) + header + blob + tiny_pbf())
            from ntg1.osm_pbf import header as read_header
            self.assertEqual(read_header(extract_file("europe/luxembourg", d)),
                             {"program": "osmium/1.16", "timestamp": 1796851260})
            text = odbl.notice(["LU"], d).decode()
            self.assertIn("europe/luxembourg  data as of 2026-12-09 21:21 UTC", text)
            with open(os.path.join(d, "plain.osm.pbf"), "wb") as f:
                f.write(tiny_pbf())                     # no header blob
            self.assertEqual(odbl.extract_date(os.path.join(d, "plain.osm.pbf")), "")
            self.assertEqual(odbl.extract_date(os.path.join(d, "missing.osm.pbf")), "")


if __name__ == "__main__":
    unittest.main()
