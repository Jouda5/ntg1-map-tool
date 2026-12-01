from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from byte_patch import Patch
from fixed_rename_image import _checked_copy, _check_member


class ImageWriterTests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.source = Path(self.folder.name)/'source'
        self.destination = Path(self.folder.name)/'output'
        self.raw = b'abcdefghijklmnop'
        self.source.write_bytes(self.raw)
        self.sha = sha256(self.raw).hexdigest()

    def copy(self, patches, checksum=None):
        return _checked_copy(self.source, self.destination, patches, checksum or self.sha, len(self.raw))

    def test_source_unchanged_and_exact_separate_output(self):
        result = self.copy([Patch(2, b'cdef', b'CDEF')])
        self.assertEqual(self.source.read_bytes(), self.raw)
        self.assertEqual(self.destination.read_bytes(), b'abCDEFghijklmnop')
        self.assertEqual(result['expected_changed_bytes'], 4)
        self.assertEqual(result['output_sha256'], sha256(self.destination.read_bytes()).hexdigest())

    def test_wrong_source_hash_leaves_no_output(self):
        with self.assertRaisesRegex(ValueError, 'Source SHA256'):
            self.copy([], '0'*64)
        self.assertFalse(self.destination.exists())

    def test_stale_offset_leaves_no_output(self):
        with self.assertRaisesRegex(ValueError, 'precondition'):
            self.copy([Patch(3, b'cdef', b'CDEF')])
        self.assertFalse(self.destination.exists())

    def test_existing_destination_is_preserved(self):
        self.destination.write_bytes(b'KEEP')
        with self.assertRaisesRegex(ValueError, 'overwrite'):
            self.copy([])
        self.assertEqual(self.destination.read_bytes(), b'KEEP')

    def test_source_as_destination_refuses(self):
        with self.assertRaisesRegex(ValueError, 'must differ'):
            _checked_copy(self.source, self.source, [], self.sha, len(self.raw))
        self.assertEqual(self.source.read_bytes(), self.raw)

    def test_symlink_destination_is_preserved(self):
        self.destination.symlink_to(self.source)
        with self.assertRaises(ValueError):
            self.copy([])
        self.assertTrue(self.destination.is_symlink())
        self.assertEqual(self.source.read_bytes(), self.raw)

    def test_unsupported_or_resized_member_refuses(self):
        for member in (bytes(12136), bytes(12135)):
            with self.subTest(size=len(member)), self.assertRaisesRegex(ValueError, 'Unsupported mutation'):
                _check_member(member)


if __name__ == '__main__':
    unittest.main()
