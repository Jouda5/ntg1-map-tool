"""FLDB archive writer, ISO template writer and disc builder.

Full-image checks (~1 min each) run only with NTG1_SLOW=1:
- rename via the builder equals the legacy rename image
- ``python3 -m ntg1 roundtrip`` covers rebuilding every archive.
"""
import hashlib
import os
import struct
import unittest

from tests import support

SLOW = os.environ.get("NTG1_SLOW") == "1"


def container(name):
    return next(c for c in support.disc().containers if c.name == name)


def parse_archive(name):
    from ntg1 import fldb
    c = container(name)
    return fldb.parse(lambda o, n: support.disc().read(c.offset + o, n), c.size)


class ArchiveWriter(unittest.TestCase):
    def rebuilt_md5(self, archive):
        h = hashlib.md5()
        for chunk in archive.stream():
            h.update(chunk)
        return h.hexdigest()

    def test_unchanged_archives_rebuild_identically(self):
        for name in ("GPS7_A412.DB", "GPS222.DB", "E10-40_3067_EU.DB", "SDB_1873b.DB"):
            with self.subTest(name):
                a = parse_archive(name)
                self.assertEqual(a.size(), container(name).size)
                self.assertEqual(self.rebuilt_md5(a), support.disc().expectedMD5[name.lower()])

    def test_recomputed_crcs_match_stored(self):
        a = parse_archive("kN172EUx13_2.db_XAC")
        for m in a.members[:40]:
            with self.subTest(m.name):
                stored = m.crc
                self.assertEqual(m.compute_crc(), stored)

    def test_header_fields(self):
        a = parse_archive("E10-40_3067_EU.DB")
        self.assertIn("cdlabel E10-40_3067_EU", a.dbinfo)
        self.assertEqual(a.timestamp, 1158324039)  # 2006-09-15, matches the dbinfo date

    def test_growing_a_member_relayouts_the_rest(self):
        from ntg1 import fldb
        a = parse_archive("kN172EUx13_2.db_XAC")
        before, _ = a.layout()
        i = next(i for i, m in enumerate(a.members) if m.name == "ED722_VA01_1.xac")
        old = a.members[i]
        data = old.read(0, old.size) + bytes(5000)
        fldb.replace(a, old.name, data)
        after, total = a.layout()
        self.assertEqual(after[:i + 1], before[:i + 1])
        self.assertTrue(all(x > y for x, y in zip(after[i + 1:], before[i + 1:])))
        self.assertTrue(all(o % fldb.SECTOR == 0 for o in after))
        directory = a.directory()
        off, size = struct.unpack_from("<II", directory, i * 36)
        self.assertEqual((off, size), (after[i], len(data)))
        self.assertEqual(struct.unpack_from("<I", directory, i * 36 + 32)[0],
                         __import__("ntg1.fldb_crc", fromlist=["x"]).calculate(data, padding=bytes((-len(data)) & 3)))


    def test_removing_a_member_shifts_the_rest(self):
        from ntg1 import fldb
        a = parse_archive("kN172EUx13_2.db_XAC")
        before, _ = a.layout()
        names = [m.name for m in a.members]
        i = names.index("ED722_VA01_1.xac")
        fldb.remove(a, "ED722_VA01_1.xac")
        after, total = a.layout()
        self.assertEqual([m.name for m in a.members], names[:i] + names[i + 1:])
        self.assertEqual(after[:i], before[:i])
        self.assertEqual(after[i], before[i])          # the next member takes the freed slot
        self.assertTrue(all(o % fldb.SECTOR == 0 for o in after))
        directory = a.directory()
        self.assertEqual(len(directory), 36 * len(a.members))
        with self.assertRaises(KeyError):
            fldb.remove(a, "ED722_VA01_1.xac")


class IsoTemplateWriter(unittest.TestCase):
    def setUp(self):
        from ntg1.iso import IsoTemplate
        self.t = IsoTemplate(support.disc().read, support.disc().size)

    def test_layout_matches_source(self):
        t = self.t
        self.assertEqual(len(t.files), 10)
        self.assertEqual((t.first_lba, t.pad_sectors, t.trailing_bytes), (30, 150, 2048))
        head, lbas, total = t.build({})
        self.assertEqual(head, t.head)
        self.assertEqual(total, support.disc().size)
        self.assertEqual(lbas, [f.lba for f in t.files])

    def test_resize_patches_both_trees_and_volume(self):
        t = self.t
        f = t.file("kN172EUx13_2.db_XAC")
        head, lbas, total = t.build({f.name: f.size + 3 * 2048})
        for rec in f.records:
            self.assertEqual(struct.unpack_from("<I", head, rec + 10)[0], f.size + 3 * 2048)
            self.assertEqual(struct.unpack_from(">I", head, rec + 14)[0], f.size + 3 * 2048)
        nxt = t.files[t.files.index(f) + 1]
        self.assertEqual(lbas[t.files.index(nxt)], nxt.lba + 3)
        for desc in t.descriptors:
            self.assertEqual(struct.unpack_from("<I", head, desc + 80)[0], t.volume_sectors + 3)
        self.assertEqual(total, support.disc().size + 3 * 2048)


class Builder(unittest.TestCase):
    def test_software_archives_are_protected(self):
        from ntg1.build import DiscBuilder
        b = DiscBuilder(support.disc())
        for name in ("B00306710.XBD", "A222.GP4"):
            with self.assertRaises(PermissionError):
                b.replace_member(name, b"x")

    def test_remove_member_is_protected_and_marks_archive(self):
        from ntg1.build import DiscBuilder
        b = DiscBuilder(support.disc())
        with self.assertRaises(PermissionError):
            b.remove_member("B00306710.XBD")
        b.remove_member("ED722_VA00_2.xac")
        self.assertEqual(b.changed, {"kN172EUx13_2.db_XAC"})
        self.assertNotIn("ED722_VA00_2.xac", [m.name for m in b.archive("kN172EUx13_2.db_XAC").members])

    def test_manifest_changes_only_the_edited_archive(self):
        from ntg1.build import DiscBuilder
        b = DiscBuilder(support.disc())
        data = support.member_bytes("ED722_VA01_1.xac") + bytes(100)
        b.replace_member("ED722_VA01_1.xac", data)
        item = b._manifest_item()
        old = support.disc().read(item.offset, item.size).split(b"\r\n")
        new = b.manifest().split(b"\r\n")
        changed = [(o, n) for o, n in zip(old, new) if o != n]
        self.assertEqual(len(changed), 1)
        self.assertTrue(changed[0][1].endswith(b"*kN172EUx13_2.db_XAC"))

    def test_changed_archive_gets_a_new_id(self):
        """The unit knows an archive by its creation time (the CD manager's ID): a changed
        archive must not carry the source's, or the disc is taken for the one before."""
        from ntg1.build import DiscBuilder
        name = "kN172EUx13_2.db_XAC"
        source_time = parse_archive(name).timestamp

        def built_time(data):
            b = DiscBuilder(support.disc())
            b.replace_member("ED722_VA01_1.xac", data)
            b.manifest()
            head = next(b.archive(name).stream())
            return struct.unpack_from("<I", head, 8)[0]

        original = support.member_bytes("ED722_VA01_1.xac")
        grown = built_time(original + bytes(100))
        self.assertNotEqual(grown, source_time)
        self.assertTrue(source_time < grown <= source_time + (1 << 24))
        self.assertEqual(built_time(original + bytes(100)), grown)       # same content, same ID
        self.assertNotEqual(built_time(original + bytes(200)), grown)    # other content, other ID
        self.assertEqual(built_time(original), source_time)              # members as on the source

    def test_keep_archive_ids(self):
        from ntg1.build import DiscBuilder
        name = "kN172EUx13_2.db_XAC"
        b = DiscBuilder(support.disc())
        b.keep_archive_ids = True
        b.replace_member("ED722_VA01_1.xac", support.member_bytes("ED722_VA01_1.xac") + bytes(100))
        b.contents()
        head = next(b.archive(name).stream())
        self.assertEqual(struct.unpack_from("<I", head, 8)[0], parse_archive(name).timestamp)

    @unittest.skipUnless(SLOW, "set NTG1_SLOW=1 for full-image checks")
    def test_builder_reproduces_legacy_rename_image(self):
        from ntg1.build import DiscBuilder, stream_sha256
        from ntg1.core import Disc
        ren = Disc(support.research_output("outputs/restricted-rename-2026-10-27/mbndvdca-entg1v19_vatican_rename.iso"),
                   require_full_integrity=False)
        m = next(x for x in ren.members if x.name == "ED722_VA01_1.xac")
        b = DiscBuilder(support.disc())
        b.keep_archive_ids = True        # the legacy image kept the original archive times
        b.replace_member(m.name, ren.read(m.offset, m.size))
        digest, n = stream_sha256(b.stream()[1])
        self.assertEqual(digest, "30d5831a8968ac6dad2f3d890d06c5bd6bd311eb709f3e4376ce0f610769d34c")


if __name__ == "__main__":
    unittest.main()
