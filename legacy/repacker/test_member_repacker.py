"""Dependency-boundary and malformed-input tests for the restricted writer."""
from dataclasses import replace
import struct
import unittest

from member_repacker import (Associations, AssociationGroup, inventory, parse_member,
                             repack, sha)
from ntg1.core import InvalidError


def section(name, payload):
    return name.encode().ljust(16, b' ') + struct.pack('>I', len(payload)) + payload


def fixture():
    header = bytearray(176)
    struct.pack_into('>H', header, 0, 9)
    header[8:13] = b'ED722'
    vector = bytearray(56)
    struct.pack_into('>HHiiiiiiHH', vector, 0, 3, 1234, -10, -20, 10, 20, 0, 0, 2, 2)
    vector.extend(struct.pack('>HHiiii', 0xc002, 0, -10, -20, 10, 20))
    vector.extend(struct.pack('>12H', 0x4000, 0x8000, 0xc036, 1, 0x4038, 0x30,
                              0x4001, 0x8000, 0xc030, 1, 0x4032, 0x36))
    struct.pack_into('>HH', vector, 32, 7, 7)
    # Member-relative header fields; vector sizes include their 20-byte frames.
    struct.pack_into('>10I', header, 80, 2, 2, 7, 1, len(header) + 20,
                     len(vector) + 20, 0, len(vector) + 20, len(vector) + 20, len(vector) + 20)
    struct.pack_into('>II', header, 144, 0, len(vector) + 20)
    # One name, two real forward descriptors, a nonzero alignment pad.
    associations = Associations((AssociationGroup(0, b'\x12\x34', ((True, 0), (False, 100), (False, 112)), b'\xaa\xbb'),))
    anchors = b'A\0\0\0\0\0\0\0' + struct.pack('>I', 0)
    words, dictionary, encoded = b'\0\0', b'\0' * 2500, b'\x01A\x02'
    payload = bytearray(68)
    struct.pack_into('>H', payload, 0, 2)
    struct.pack_into('>I', payload, 4, 1)
    struct.pack_into('>I', payload, 16, 1)
    struct.pack_into('>I', payload, 28, 250)
    struct.pack_into('>I', payload, 40, 1)
    struct.pack_into('>II', payload, 52, 1, 2)
    for at, data in [(8, anchors), (20, words), (32, dictionary), (44, encoded), (60, associations.encode())]:
        # Association parser aligns payload-relative offsets.
        if at == 60:
            payload.extend(b'\x77' * (-len(payload) % 4))
        struct.pack_into('>II', payload, at, len(payload) + 20, len(data))
        payload.extend(data)
    return section('XAC HEADER', header) + section('VEKTORBLOCK', vector) + section('ZE-NAMEN', payload)


class MemberRepackerTests(unittest.TestCase):
    def setUp(self):
        self.raw = fixture()
        self.sections = parse_member(self.raw)

    def test_rebuild_and_inventory_cover_every_byte(self):
        self.assertEqual(repack(self.sections, sha(self.raw), len(self.raw)), self.raw)
        p = 0
        for span in inventory(self.sections):
            self.assertEqual(span['offset'], p)
            p += span['size']
        self.assertEqual(p, len(self.raw))
        assoc = next(p for p in self.sections[-1].parts if p.codec == 'associations')
        self.assertEqual(assoc.value.groups[0].unknown, b'\x12\x34')
        self.assertEqual(assoc.value.groups[0].padding, b'\xaa\xbb')

    def test_same_size_known_field_change_rejected(self):
        vector = self.sections[1]
        parts = tuple(replace(p, value=p.value + 1) if p.label == 'Q15 scale' else p for p in vector.parts)
        changed = (self.sections[0], replace(vector, parts=parts), self.sections[2])
        with self.assertRaisesRegex(ValueError, 'Mutation unsupported'):
            repack(changed, sha(self.raw), len(self.raw))

    def test_same_size_opaque_change_rejected(self):
        header = self.sections[0]
        part = header.parts[0]
        changed = replace(part, value=part.value[:-1] + b'\x01')
        with self.assertRaisesRegex(ValueError, 'Mutation unsupported'):
            repack((replace(header, parts=(changed, *header.parts[1:])), *self.sections[1:]), sha(self.raw), len(self.raw))

    def test_relocation_and_reordering_rejected(self):
        with self.assertRaisesRegex(ValueError, 'relocation'):
            repack((self.sections[1], self.sections[0], self.sections[2]), sha(self.raw), len(self.raw))
        with self.assertRaisesRegex(ValueError, 'relocation'):
            repack((replace(self.sections[0], offset=2), *self.sections[1:]), sha(self.raw), len(self.raw))

    def test_resize_rejected(self):
        header = self.sections[0]
        with self.assertRaisesRegex(ValueError, 'resize'):
            repack((replace(header, parts=(replace(header.parts[0], value=b'1234'),)), *self.sections[1:]), sha(self.raw), len(self.raw))

    def test_truncation_and_oversized_section(self):
        for raw in (self.raw[:-1], self.raw[:18], self.raw[:16] + b'\xff' * 4 + self.raw[20:]):
            with self.assertRaises(ValueError):
                parse_member(raw)

    def test_wrong_identity_or_version(self):
        for at in (20, 28):
            raw = bytearray(self.raw)
            raw[at] ^= 1
            with self.assertRaises(ValueError):
                parse_member(bytes(raw))

    def test_overlapping_name_regions(self):
        raw = bytearray(self.raw)
        base = self.sections[-1].offset + 20
        # Make word table overlap anchors; decoder would otherwise accept a zero word.
        raw[base + 20:base + 24] = raw[base + 8:base + 12]
        with self.assertRaises(ValueError):
            parse_member(bytes(raw))

    def test_bad_association_target_and_name_id(self):
        base = self.sections[-1].offset + 20
        assoc = next(p for p in self.sections[-1].parts if p.codec == 'associations')
        for at, value in ((8, 0x8001), (10, 0x7ffe), (10, 21)):
            raw = bytearray(self.raw)
            struct.pack_into('>H', raw, base + assoc.offset + at, value)
            with self.assertRaises((ValueError, InvalidError)):
                parse_member(bytes(raw))

    def test_count_mismatch_and_bad_terminator(self):
        base = self.sections[-1].offset + 20
        raw = bytearray(self.raw)
        struct.pack_into('>I', raw, base + 56, 3)
        for changed in (bytes(raw), self.raw[:-1] + b'\0'):
            with self.assertRaises((ValueError, InvalidError)):
                parse_member(changed)


if __name__ == '__main__':
    unittest.main()
