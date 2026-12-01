"""Restricted ED722 detailed-member repacker: unchanged output only.

This is a Phase 5A foundation, not a new-road or POI writer. Known section
framing, vector header scalars and street associations are serialized from
fields. Every other byte belongs to an explicitly inventoried preserved span.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc, Section
from ntg1.names import NameDecoder
from vector_repacker import parse_vector, validate_member_vectors
from payload_repacker import integrate_payloads
from name_repacker import parse_names
from xac_repacker import parse_xac_header
from house_repacker import parse_house
from locality_repacker import LocalityDictionary, parse_locality
from packed_locality_tail import integrate_tail, analyze_tail as analyze_packed_tail
from locality_tail_order import integrate_generated_tail
from locality_anchor_generator import integrate_generated_anchors, FIELDS as ANCHOR_FIELDS
from ntg1.attributes import AttributeDictionary


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def number(data, offset, width=4):
    require(0 <= offset and offset + width <= len(data), 'Truncated field')
    return int.from_bytes(data[offset:offset + width], 'big')


@dataclass(frozen=True)
class AssociationGroup:
    block: int
    unknown: bytes
    # Entries are (is_name_marker, name_id_or_descriptor_byte_offset).
    entries: tuple[tuple[bool, int], ...]
    padding: bytes

    def encode(self):
        words = b''.join(struct.pack('>H', value | (0x8000 if marker else 0))
                         for marker, value in self.entries)
        require(len(self.unknown) == 2, 'Association unknown-word size changed')
        return struct.pack('>H', self.block) + self.unknown + struct.pack('>I', len(words)) + words + self.padding


@dataclass(frozen=True)
class Associations:
    groups: tuple[AssociationGroup, ...]

    @property
    def name_count(self):
        return sum(marker for group in self.groups for marker, _ in group.entries)

    @property
    def link_count(self):
        return sum(not marker for group in self.groups for marker, _ in group.entries)

    def encode(self):
        return b''.join(group.encode() for group in self.groups) + b'\xff' * 8


def parse_associations(payload, start, size, name_count, vector_offsets, vector_sizes):
    end = start + size
    require(start >= 68 and size >= 8 and end <= len(payload), 'Association region bounds')
    groups = []
    p = start
    while p + 8 <= end:
        if payload[p:p + 8] == b'\xff' * 8:
            require(p + 8 == end, 'Association trailing bytes')
            return Associations(tuple(groups))
        block, length = number(payload, p, 2), number(payload, p + 4)
        require(block < len(vector_offsets) and length % 2 == 0 and p + 8 + length <= end,
                'Association block/length')
        entries, active = [], False
        for at in range(p + 8, p + 8 + length, 2):
            word = number(payload, at, 2)
            marker = bool(word & 0x8000)
            value = word & 0x7fff
            if marker:
                require(value < name_count, 'Name ID outside table')
                active = True
            else:
                require(active and 20 <= value < vector_sizes[block] and value % 2 == 0,
                        'Invalid association descriptor address')
            entries.append((marker, value))
        q = p + 8 + length
        next_p = (q + 3) & ~3
        require(next_p <= end, 'Association padding outside region')
        groups.append(AssociationGroup(block, payload[p + 2:p + 4], tuple(entries), payload[q:next_p]))
        p = next_p
    raise ValueError('Missing association terminator')


@dataclass(frozen=True)
class Part:
    offset: int  # payload-relative
    label: str
    codec: str
    value: object
    width: int = 0

    def encode(self):
        if self.codec == 'opaque':
            return self.value
        if self.codec in ('uint', 'int'):
            return self.value.to_bytes(self.width, 'big', signed=self.codec == 'int')
        if self.codec in ('associations', 'coordinates', 'descriptor', 'boundary', 'attributes', 'name_words', 'name_stream', 'house_side', 'house_reference', 'packed_locality_tail', 'generated_locality_tail'):
            return self.value.encode()
        raise ValueError('Unknown part codec')


@dataclass(frozen=True)
class MemberSection:
    offset: int
    name: str
    payload_size: int
    parts: tuple[Part, ...]
    vector_stats: dict | None = None
    payload_stats: dict | None = None
    name_stats: dict | None = None
    xac_stats: dict | None = None
    house_stats: dict | None = None
    locality_stats: dict | None = None
    locality_tail_stats: dict | None = None
    locality_tail_generation_stats: dict | None = None
    locality_anchor_generation_stats: dict | None = None

    def encode(self):
        payload = bytearray()
        for part in self.parts:
            require(part.offset == len(payload), 'Part moved, overlaps or leaves a gap')
            payload.extend(part.encode())
        require(len(payload) == self.payload_size, 'Payload resize unsupported')
        label = self.name.encode('ascii')
        require(0 < len(label) <= 16, 'Invalid section name')
        return label.ljust(16, b' ') + struct.pack('>I', len(payload)) + payload


def frame(raw):
    rows, p = [], 0
    while p < len(raw):
        require(p + 24 <= len(raw), 'Truncated section header/payload')
        label = raw[p:p + 16]
        require(all(32 <= x <= 95 for x in label) and any(65 <= x <= 90 for x in label),
                'Unsupported section label')
        name = label.decode('ascii').rstrip(' ')
        require(name.encode('ascii').ljust(16, b' ') == label, 'Noncanonical section label')
        size = number(raw, p + 16)
        require(size >= 4 and p + 20 + size <= len(raw), 'Section bounds')
        rows.append((p, name, raw[p + 20:p + 20 + size]))
        p += 20 + size
    require(rows and rows[0][1] == 'XAC HEADER' and number(rows[0][2], 0, 2) == 9,
            'Only version-9 detailed XAC members supported')
    require(rows[0][2][8:13] == b'ED722', 'Only ED722 supported')
    return rows


def complete_parts(payload, known, label):
    """Partition every byte exactly once; gaps are preserved, never guessed."""
    result, p = [], 0
    for part in sorted(known, key=lambda item: item.offset):
        encoded = part.encode()
        require(p <= part.offset and part.offset + len(encoded) <= len(payload), 'Overlapping/out-of-range parts')
        if p < part.offset:
            result.append(Part(p, label + ': preserved bytes', 'opaque', payload[p:part.offset]))
        require(encoded == payload[part.offset:part.offset + len(encoded)], 'Field reconstruction mismatch')
        result.append(part)
        p = part.offset + len(encoded)
    if p < len(payload):
        result.append(Part(p, label + ': preserved bytes', 'opaque', payload[p:]))
    return tuple(result)


def parse_member(raw, dictionary=None, locality_dictionary=None, locality_tail=False, locality_tail_order=False, locality_anchors=False):
    require(not locality_tail_order or locality_dictionary is not None, 'Tail generation requires a locality dictionary')
    require(not locality_anchors or locality_dictionary is not None, 'Anchor generation requires a locality dictionary')
    rows = frame(raw)
    vectors = [(p, len(b) + 20) for p, name, b in rows if name == 'VEKTORBLOCK']
    offsets, sizes = [r[0] for r in vectors], [r[1] for r in vectors]
    models = {p: parse_vector(b, p, Part) for p, name, b in rows if name == 'VEKTORBLOCK'}
    validate_member_vectors(list(models.values()))
    header_parts, header_stats = parse_xac_header(raw, rows, models, Part)
    payload_stats = integrate_payloads(list(models.values()),offsets,dictionary,Part) if dictionary is not None else {}
    result = []
    for offset, name, payload in rows:
        known = []
        name_stats = None
        locality_stats = None
        locality_tail_stats = None
        locality_tail_generation_stats = None
        locality_anchor_generation_stats = None
        if name == 'XAC HEADER':
            known.extend(header_parts)
        elif name == 'ZF-NAMEN' and locality_dictionary is not None:
            known, locality_stats = parse_locality(payload, locality_dictionary, Part)
            if locality_tail_order:
                locality_tail_stats = analyze_packed_tail(b' ' * 20 + payload, locality_stats)
                known, locality_tail_generation_stats = integrate_generated_tail(payload, known, locality_stats, Part)
            elif locality_tail:
                known, locality_tail_stats = integrate_tail(payload, known, locality_stats, Part)
            if locality_anchors:
                known, locality_anchor_generation_stats = integrate_generated_anchors(payload, known, locality_stats, Part)
        elif name == 'VEKTORBLOCK':
            require(len(payload) >= 56 and number(payload, 0, 2) == 3, 'Unsupported vector header')
            model = models[offset]
            known.extend(model.parts)
            known.extend([Part(32, 'derived global block ID', 'uint', header_stats['first_global_id'] + offsets.index(offset), 2),
                          Part(34, 'repeated first global block ID', 'uint', header_stats['first_global_id'], 2)])
            for at, label, width in [(0, 'version', 2), (2, 'Q15 scale', 2), (28, 'link count', 2), (30, 'node count', 2)]:
                value = model.stats['nodes'] if at == 30 else model.stats['forward_descriptors'] if at == 28 else number(payload, at, width)
                known.append(Part(at, label, 'uint', value, width))
            for at, label in zip(range(4, 28, 4), ['min X', 'min Y', 'max X', 'max Y', 'reference X', 'reference Y']):
                known.append(Part(at, label, 'int', int.from_bytes(payload[at:at + 4], 'big', signed=True), 4))
        elif name == 'ZE-NAMEN':
            require(len(payload) >= 68 and number(payload, 0, 2) == 2, 'Unsupported street header')
            section = Section(name, offset, len(payload) + 20, 2, 0)
            names = NameDecoder.decode_all(payload, section)
            # Existing reader independently checks group counts and name/link framing.
            checked = NameDecoder.associations(payload, offset, offsets)
            count = len(names)
            regions = [(label, number(payload, at) - 20, number(payload, at + 4)) for label, at in
                       [('anchors', 8), ('name words', 20), ('dictionary', 32), ('compressed names', 44), ('associations', 60)]]
            ordered = sorted(regions, key=lambda row: row[1])
            require(all(start >= 68 and start + length <= len(payload) for _, start, length in ordered), 'Name region bounds')
            require(all(a[1] + a[2] <= b[1] for a, b in zip(ordered, ordered[1:])), 'Overlapping name regions')
            word_region, dictionary_region, stream_region = [payload[start:start + size] for _, start, size in regions[1:4]]
            word_model, stream_model, decoded, name_stats = parse_names(word_region, dictionary_region, stream_region)
            require(decoded == names, 'Street decoder mismatch')
            for region, codec, model in [(regions[1], 'name_words', word_model), (regions[3], 'name_stream', stream_model)]:
                if region[2]:
                    known.append(Part(region[1], 'structured ' + region[0], codec, model))
            assoc_start, assoc_size = regions[-1][1:]
            associations = parse_associations(payload, assoc_start, assoc_size, count, offsets, sizes)
            for group in associations.groups:
                for marker, target in group.entries:
                    if not marker:
                        require(target in list(models.values())[group.block].forwards, 'Street association misses forward descriptor')
            require(associations.name_count == checked['groups'] and associations.link_count == len(checked['links']), 'Association reader mismatch')
            known.append(Part(0, 'street version', 'uint', 2, 2))
            for at, label, value in [(4, 'anchor count', regions[0][2] // 12), (16, 'name count', count),
                                     (28, 'dictionary count', regions[2][2] // 10),
                                     (52, 'association name count', associations.name_count),
                                     (56, 'association link count', associations.link_count)]:
                known.append(Part(at, label, 'uint', value, 4))
            for (label, start, length), at in zip(regions, [8, 20, 32, 44, 60]):
                known.extend([Part(at, label + ' section-relative offset', 'uint', start + 20, 4),
                              Part(at + 4, label + ' size', 'uint', length, 4)])
            # Keys and dictionary stay inventoried opaque; text source choices are explicit.
            # Only anchor addresses have established address semantics in this writer.
            for at in range(regions[0][1], regions[0][1] + regions[0][2], 12):
                known.append(Part(at + 8, 'anchor stream-relative offset', 'uint', number(payload, at + 8), 4))
            known.append(Part(assoc_start, 'street association groups', 'associations', associations))
        result.append(MemberSection(offset, name, len(payload), complete_parts(payload, known, name),
                                    models[offset].stats if offset in models else None, payload_stats.get(offset), name_stats,
                                    header_stats if name == 'XAC HEADER' else None,
                                    locality_stats=locality_stats, locality_tail_stats=locality_tail_stats,
                                    locality_tail_generation_stats=locality_tail_generation_stats,
                                    locality_anchor_generation_stats=locality_anchor_generation_stats))
    # Address records depend on the validated street table and exact descriptors.
    houses = [s for s in result if s.name == 'HAUSNUMMERN']
    if houses:
        from dataclasses import replace
        names = [s for s in result if s.name == 'ZE-NAMEN']
        require(len(houses) == 1 and len(names) == 1, 'Ambiguous house/street sections')
        street = names[0]
        targets = {}
        for part in street.parts:
            if part.codec == 'associations':
                for group in part.value.groups:
                    active = None
                    for marker, value in group.entries:
                        if marker:
                            active = value
                        else:
                            targets.setdefault((group.block, value), set()).add(active)
        house = houses[0]
        payload = raw[house.offset+20:house.offset+20+house.payload_size]
        parts, stats = parse_house(payload, house.offset, street.name_stats['names'],
                                   list(models.values()), targets, Part)
        result[result.index(house)] = replace(house, parts=complete_parts(payload, parts, house.name), house_stats=stats)
    return tuple(result)


def repack(sections, expected_sha256, expected_size):
    """The public mutation gate: even same-size changes fail before any write."""
    out = bytearray()
    for section in sections:
        require(section.offset == len(out), 'Section relocation/reordering unsupported')
        out.extend(section.encode())
    result = bytes(out)
    require(len(result) == expected_size and sha(result) == expected_sha256,
            'Mutation unsupported: this writer only permits unchanged source reconstruction')
    return result


def inventory(sections):
    spans = []
    for section in sections:
        spans.append(dict(offset=section.offset, size=20, section=section.name,
                          status='regenerated', label='section label and payload length'))
        for part in section.parts:
            base = section.offset + 20 + part.offset
            spans.append(dict(offset=base, size=len(part.encode()), section=section.name,
                              status='preserved' if part.codec == 'opaque' else 'regenerated', label=part.label,
                              sha256=sha(part.encode())))
            if part.codec in ('name_words', 'name_stream'):
                spans[-1]['source_supplied_fields'] = (['prefix reuse length', 'area byte and unresolved bit 5'] if part.codec == 'name_words'
                                                       else ['dictionary/token and literal choices', 'tag/trailer values and trailer width'])
                if section.name == 'ZF-NAMEN':
                    spans[-1]['source_supplied_fields'] = (['prefix reuse length', 'unassigned record-class byte'] if part.codec == 'name_words'
                                                          else ['global dictionary/token and literal choices', 'source text bytes and record order'])
            if part.codec == 'packed_locality_tail':
                spans[-1]['source_supplied_fields'] = ['canonical code target selected from source text',
                                                       'tail row order; external/code-class meanings remain unassigned']
            if part.codec == 'generated_locality_tail' or (section.locality_tail_generation_stats is not None and
                    part.label in ('locality derived tail row count', 'locality tail size')):
                spans[-1]['source_supplied_fields'] = ['source text, class bytes and text-record order; external/code-class meanings remain unassigned']
            if section.locality_anchor_generation_stats is not None and part.label in (
                    'generated locality anchor stream byte offset', 'locality derived anchor count', 'locality anchors size'):
                spans[-1]['source_supplied_fields'] = list(ANCHOR_FIELDS)
            if part.codec == 'attributes':
                spans[-1]['source_supplied_fields'] = ['dictionary choice/expanded packed fields', 'scalar and pair/list values',
                                                       'local controls and three wide-prefix values', 'record order/width and target low bit']
            if part.codec == 'coordinates' and part.value.prefix is not None:
                spans[-1]['preserved_subspans'] = [dict(offset=base, size=1, label='unresolved extended-prefix metadata byte')]
            if part.codec == 'associations':
                # Nested opaque spans are reported separately, not counted twice.
                nested, p = [], base
                for group in part.value.groups:
                    nested.append(dict(offset=p + 2, size=2, label='unassigned association word'))
                    end = p + 8 + 2 * len(group.entries)
                    if group.padding:
                        nested.append(dict(offset=end, size=len(group.padding), label='association alignment bytes'))
                    p = end + len(group.padding)
                spans[-1]['preserved_subspans'] = nested
    return spans


def run(iso, destination, member_names):
    require(not destination.exists(), 'Destination exists; choose a new directory')
    disc = Disc(str(iso))  # Full vendor-manifest verification; input opened read-only.
    try:
        require(disc.verifiedMD5Count == 9, 'Expected nine verified ED722 payloads')
        attribute_member = next(m for m in disc.members if m.name == 'ED722.xah')
        attribute_section = next(s for s in disc.inspect(attribute_member).sections if s.name == 'ATTRIBUTE')
        attribute_offset = attribute_member.offset + attribute_section.offset + 20
        attribute_raw = disc.read(attribute_offset, attribute_section.size - 20)
        dictionary = AttributeDictionary.decode(disc)
        locality_section = next(s for s in disc.inspect(attribute_member).sections if s.name == 'ZF-TOKEN')
        locality_offset = attribute_member.offset + locality_section.offset
        locality_raw = disc.read(locality_offset, locality_section.size)
        locality_dictionary = LocalityDictionary.parse(locality_raw)
        locality_evidence = dict(member=attribute_member.name, section_offset=locality_section.offset,
                                 iso_offset=locality_offset, size=len(locality_raw), sha256=sha(locality_raw),
                                 identity=locality_dictionary.identity, token_bytes_sha256=sha(locality_dictionary.raw))
        dictionary_evidence = dict(member=attribute_member.name, section_offset=attribute_section.offset,
                                   iso_offset=attribute_offset, size=len(attribute_raw), sha256=sha(attribute_raw),
                                   identity_word=dictionary.identityWord, entries=len(dictionary.words))
        results, outputs = [], []
        for member_name in member_names:
            matches = [item for item in disc.members if item.name == member_name]
            require(len(matches) == 1 and Path(member_name).name == member_name, 'Ambiguous/invalid member')
            item = matches[0]
            raw = disc.read(item.offset, item.size)
            sections = parse_member(raw, dictionary.words, locality_dictionary, locality_tail=True, locality_tail_order=True, locality_anchors=True)
            inspection = disc.inspect(item)
            require(inspection.consumed == len(raw) and
                    [(s.offset, s.name, s.size) for s in inspection.sections] ==
                    [(s.offset, s.name, s.payload_size + 20) for s in sections], 'Independent framing mismatch')
            rebuilt = repack(sections, sha(raw), len(raw))
            require(rebuilt == raw, 'Whole-member byte comparison failed')
            spans = inventory(sections)
            preserved = sum(s['size'] for s in spans if s['status'] == 'preserved')
            preserved += sum(p['size'] for s in spans for p in s.get('preserved_subspans', []))
            results.append(dict(member=member_name, iso_offset=item.offset, size=len(raw),
                                source_sha256=sha(raw), output_sha256=sha(rebuilt), byte_equal=True,
                                sections=len(sections), preserved_bytes=preserved,
                                regenerated_bytes=len(raw) - preserved, spans=spans,
                                vector_blocks=[dict(section_offset=s.offset, **s.vector_stats) for s in sections if s.vector_stats is not None],
                                payload_blocks=[dict(section_offset=s.offset, **s.payload_stats) for s in sections if s.payload_stats is not None],
                                name_tables=[dict(section_offset=s.offset, **s.name_stats) for s in sections if s.name_stats is not None],
                                xac_header=sections[0].xac_stats,
                                house_numbers=[dict(section_offset=s.offset, **s.house_stats) for s in sections if s.house_stats is not None],
                                locality_tables=[dict(section_offset=s.offset, **s.locality_stats) for s in sections if s.locality_stats is not None],
                                locality_tail_tables=[dict(section_offset=s.offset, **s.locality_tail_stats) for s in sections if s.locality_tail_stats is not None],
                                locality_tail_generations=[dict(section_offset=s.offset, **s.locality_tail_generation_stats) for s in sections if s.locality_tail_generation_stats is not None],
                                locality_anchor_generations=[dict(section_offset=s.offset, **s.locality_anchor_generation_stats) for s in sections if s.locality_anchor_generation_stats is not None]))
            outputs.append((member_name, rebuilt))
        report = dict(scope='restricted unchanged detailed-member reconstruction; no POI decoding',
                      iso=disc.path, verified_manifest_files=disc.verifiedMD5Count, vendor_md5=disc.expectedMD5,
                      algorithm_sha256=sha(Path(__file__).read_bytes()),
                      implementation_files={name: sha((Path(__file__).resolve().parents[1] / name).read_bytes())
                                            for name in ('work/member_repacker.py', 'work/vector_repacker.py', 'work/payload_repacker.py', 'work/name_repacker.py', 'work/xac_repacker.py', 'work/house_repacker.py', 'work/locality_repacker.py', 'work/packed_locality_tail.py', 'work/locality_tail_order.py', 'work/locality_anchor_generator.py',
                                                         'ntg1/attributes.py',
                                                         'ntg1/geometry.py', 'ntg1/names.py', 'ntg1/core.py', 'ntg1/directory.py', 'ntg1/housenumbers.py')},
                      attribute_dictionary=dictionary_evidence, locality_dictionary=locality_evidence, members=results,
                      unsupported=['all mutations including same-size changes', 'relocation', 'new roads',
                                   'POI removal', 'container/disc writing', 'hardware compatibility'])
        destination.mkdir(parents=True)
        with (destination / 'ATTRIBUTE.payload.bin').open('xb') as f:
            f.write(attribute_raw)
        with (destination / 'ZF-TOKEN.section.bin').open('xb') as f:
            f.write(locality_raw)
        for member_name, rebuilt in outputs:
            with (destination / member_name).open('xb') as f:
                f.write(rebuilt)
        with (destination / 'report.json').open('x') as f:
            json.dump(report, f, indent=2, sort_keys=True)
        print(json.dumps([{k: r[k] for k in ('member', 'size', 'byte_equal', 'regenerated_bytes', 'preserved_bytes')} for r in results], indent=2))
    finally:
        disc.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--members', nargs='+', default=['ED722_VA01_1.xac', 'ED722_MO00_1.xac'])
    args = parser.parse_args()
    run(args.iso, args.destination, args.members)
