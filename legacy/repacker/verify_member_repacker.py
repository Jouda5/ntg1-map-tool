"""Verify whole-member equality and span accounting without importing the writer."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ntg1.core import Disc
from verify_street_repacker import audit_streets
from verify_xac_repacker import audit_xac
from verify_house_repacker import audit_houses
from verify_locality import audit_locality
from verify_packed_locality_tail import audit_tail, storage_spans
from verify_locality_tail_order import audit_order, storage_spans as generated_storage_spans
from verify_locality_anchors import audit_anchors, storage_spans as anchor_storage_spans


def check(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def audit_vector(payload, section_offset, spans, structured_payloads=False):
    """Independent raw vector walk; imports neither writer nor GeometryDecoder."""
    def word(at):
        check(0 <= at and at + 2 <= len(payload), 'Audit vector word bounds')
        return int.from_bytes(payload[at:at + 2], 'big')

    def integer(at):
        return int.from_bytes(payload[at:at + 4], 'big', signed=True)

    stats = dict(groups=0, nodes=0, extended_nodes=0, metadata_words=0,
                 forward_descriptors=0, local_reverse_descriptors=0, cross_reverse_descriptors=0,
                 boundary_nodes=0, nonempty_boundary_slots=0, payload_references=0)
    expected, forwards, reverses, reuse = {}, {}, {}, {}

    def expect(at, size, label, status='regenerated'):
        expected[section_offset + 20 + at] = (size, label, status)

    group, seen = 56, set()
    while True:
        check(group not in seen, 'Audit group cycle')
        seen.add(group)
        check(word(group) >> 14 == 3, 'Audit group marker')
        count, following = word(group) & 16383, word(group + 2)
        end = following - 20 if following else len(payload)
        check(count > 0 and group + 20 < end <= len(payload), 'Audit group bounds')
        bounds = [integer(group + at) for at in (4, 8, 12, 16)]
        expect(group, 2, 'group marker and derived node count')
        expect(group + 2, 2, 'next group section byte offset')
        for at, label in zip((4, 8, 12, 16), ('min X', 'min Y', 'max X', 'max Y')):
            expect(group + at, 4, 'group ' + label)
        trailer = end - 2
        if following == 0 and word(trailer) == 0:
            expect(trailer, 2, 'final vector alignment (preserved)', 'preserved')
            trailer -= 2
        for _ in range(count):
            start = word(trailer) * 2 - 20
            check(group + 20 <= start < trailer, 'Audit backlink bounds')
            expect(trailer, 2, 'node backlink (section word address)')
            first = word(start)
            extended = bool(first & 32768)
            size = 6 if extended else 4
            check(start + size <= trailer, 'Audit coordinate bounds')
            if extended:
                dx = word(start + 2) + ((first % 16) - 8) * 65536
                dy = word(start + 4) + (((first // 16) % 16) - 8) * 65536
                check(first >> 14 == 2, 'Audit prefix mode')
                metadata_count = (first >> 8) & 15
                optional = ((first >> 12) & 1) + ((first >> 13) & 1)
                if metadata_count == 15:
                    check(optional == 0, 'Audit extended count optional flags')
                    metadata_count = word(start + 6) + 1
                else:
                    metadata_count += optional
                stats['extended_nodes'] += 1
            else:
                dx, dy, metadata_count = first - 16384, word(start + 2) - 32768, 0
            x, y = integer(20) + dx, integer(24) + dy
            check(bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3], 'Audit node bounds')
            expect(start, size, 'node coordinates')
            p = start + size
            check(p + metadata_count * 2 <= trailer, 'Audit metadata bounds')
            if metadata_count:
                expect(p, metadata_count * 2, 'node metadata (unresolved)', 'preserved')
            stats['metadata_words'] += metadata_count
            p += metadata_count * 2
            while p < trailer:
                value = word(p)
                if value == 0:
                    check(trailer - p == 18, 'Audit boundary tail length')
                    for slot in range(4):
                        block, address = word(p + 2 + slot * 4), word(p + 4 + slot * 4)
                        check(bool(address & 32768) == (slot < 3), 'Audit boundary flags')
                        target = address & 32767
                        check((block, target) == (0, 0) or target >= 20 and target % 2 == 0, 'Audit boundary address')
                        stats['nonempty_boundary_slots'] += (block, target) != (0, 0)
                    expect(p, 18, 'boundary peer slots')
                    stats['boundary_nodes'] += 1
                    p = trailer
                    break
                kind, target, at = value >> 14, (value & 16383) * 2, p
                check(kind in (1, 2, 3), 'Audit descriptor tag')
                expect(at, 4 if kind == 2 else 2, 'link descriptor')
                p += 2
                if kind == 3:
                    forwards[at + 20] = target
                    stats['forward_descriptors'] += 1
                    header = word(p)
                    if header & 0x800:
                        distance = header & 0x7ff
                        check(distance > 0, 'Audit zero payload distance')
                        reuse[at + 20] = at + 20 - 2 * distance
                        stats['payload_references'] += 1
                    while p < trailer and word(p) & 32768:
                        p += 2
                    check(p < trailer, 'Audit payload unterminated')
                    p += 2
                    expect(at + 2, p - at - 2, 'structured attribute/local payload' if structured_payloads else 'link attribute/local payload (unresolved)',
                           'regenerated' if structured_payloads else 'preserved')
                else:
                    block = None
                    if kind == 2:
                        check(p + 2 <= trailer, 'Audit cross-block truncation')
                        block = word(p)
                        p += 2
                    reverses[at + 20] = (target, block, start + 20)
                    stats['cross_reverse_descriptors' if kind == 2 else 'local_reverse_descriptors'] += 1
            check(p == trailer, 'Audit node consumption')
            trailer = start - 2
            stats['nodes'] += 1
        check(trailer + 2 == group + 20, 'Audit group record coverage')
        stats['groups'] += 1
        if not following:
            break
        group = end
    check(stats['nodes'] == word(30) and stats['forward_descriptors'] == word(28), 'Audit vector counts')
    for source, target in reuse.items():
        check(target < source and target in forwards and target not in reuse, 'Audit payload target')
    relevant_labels = {row[1] for row in expected.values()}
    actual = {s['offset']: (s['size'], s['label'], s['status']) for s in spans
              if s['section'] == 'VEKTORBLOCK' and section_offset + 20 <= s['offset'] < section_offset + 20 + len(payload)
              and s['label'] in relevant_labels}
    check(actual == expected, 'Audit structured vector inventory differs')
    # Extended prefix preservation must be accounted for even though coordinates regenerate.
    for span in spans:
        if span['offset'] in expected and span['label'] == 'node coordinates':
            nested = span.get('preserved_subspans', [])
            check(nested == ([dict(offset=span['offset'], size=1, label='unresolved extended-prefix metadata byte')]
                             if span['size'] == 6 else []), 'Audit coordinate-prefix accounting')
    return dict(section_offset=section_offset, **stats), forwards, reverses


def audit_payloads(member, original, swift, forward_addresses):
    check(swift['sha256']==member['source_sha256'], 'Swift member digest')
    rows=swift['payloads']
    check({r['offset'] for r in rows}==forward_addresses and len(rows)==len(forward_addresses), 'Swift payload coverage')
    spans={s['offset']:s for s in member['spans']}
    stats={b['section_offset']:Counter(payloads=0,direct=0,references=0,scalars=0,high_overrides=0,low_overrides=0,
            pair_extensions=0,list_extensions=0,local_records=0,wide_records=0,explicit_blocks=0,endpoint_groups_validated=0)
           for b in member['vector_blocks']}
    for row in rows:
        at=row['offset'];words=row['words'];parts=row['parts'];local=row['local'];count=stats[row['section_offset']]
        encoded=b''.join(w.to_bytes(2,'big') for w in words)
        check(row['inverse_exact'] and original[at+2:at+2+len(encoded)]==encoded, 'Swift payload bytes/inverse')
        span=spans[at+2]
        check(span['label']=='structured attribute/local payload' and span['status']=='regenerated' and
              span['size']==len(encoded) and len(span.get('source_supplied_fields',[]))==4, 'Payload span/retained fields')
        is_direct=parts.get('dictionaryIndex') is not None
        check(is_direct==(row['shared_record']==at) and row['shared_record'] in forward_addresses, 'Shared attribute base')
        count['payloads']+=1;count['direct' if is_direct else 'references']+=1
        count['scalars']+=parts.get('localScalarWord') is not None
        count['high_overrides']+=parts.get('highOverrideWord') is not None
        count['low_overrides']+=parts.get('lowOverrideWord') is not None
        count['pair_extensions']+=bool(parts['pairWords']);count['list_extensions']+=bool(parts['listWords'])
        count['local_records']+=len(local);count['wide_records']+=sum(bool(r['prefixValues']) for r in local)
        count['explicit_blocks']+=sum(r.get('explicitBlockOrdinal') is not None for r in local)
        count['endpoint_groups_validated']+=bool(local)
        for r in local:
            check(r['resolvedTargetByteOffset'] in forward_addresses and r.get('endpointSelection') is not None,
                  'Swift local target/endpoint coverage')
    check([dict(section_offset=off,**value) for off,value in stats.items()]==member['payload_blocks'], 'Payload summary differs')


def verify(iso, directory, payload_audit=None, name_audit=None, xac_audit=None, house_audit=None, locality_audit=None, tail_audit=None):
    report = json.loads((directory / 'report.json').read_text())
    check(report['algorithm_sha256'] == digest(Path(__file__).with_name('member_repacker.py').read_bytes()), 'Writer changed since run')
    for name, expected in report.get('implementation_files', {}).items():
        check(digest((Path(__file__).resolve().parents[1] / name).read_bytes()) == expected, 'Implementation dependency changed: ' + name)
    native = json.loads(payload_audit.read_bytes()) if payload_audit is not None else None
    if 'attribute_dictionary' in report:
        check(native is not None and native['verified_manifest_files']==9, 'Version 3 requires a verified Swift payload audit')
    street_native = json.loads(name_audit.read_bytes()) if name_audit is not None else None
    if any('name_tables' in m for m in report['members']):
        check(street_native is not None and street_native['verified_manifest_files'] == 9, 'Version 4 requires a verified Swift street audit')
    header_native = json.loads(xac_audit.read_bytes()) if xac_audit is not None else None
    if any('xac_header' in m for m in report['members']):
        check(header_native is not None and header_native['verified_manifest_files'] == 9, 'Version 6 requires a verified Swift XAC audit')
    house_native = json.loads(house_audit.read_bytes()) if house_audit is not None else None
    if any(m.get('house_numbers') for m in report['members']):
        check(house_native is not None and house_native['verified_manifest_files'] == 9, 'Version 7 requires a verified Swift house audit')
    locality_native = json.loads(locality_audit.read_bytes()) if locality_audit is not None else None
    if 'locality_dictionary' in report:
        check(locality_native is not None and locality_native['verified_manifest_files'] == 9, 'Locality integration requires a verified Swift audit')
    tail_native = json.loads(tail_audit.read_bytes()) if tail_audit is not None else None
    if any('locality_tail_tables' in m for m in report['members']):
        check(tail_native is not None and tail_native['verified_manifest_files'] == 9, 'Packed tail integration requires a verified Swift audit')
        check(tail_native['dictionary_section_sha256'] == report['locality_dictionary']['sha256'], 'Packed tail dictionary differs')
    disc = Disc(str(iso))
    try:
        check(disc.verifiedMD5Count == report['verified_manifest_files'] == 9, 'Source admission')
        check(disc.expectedMD5 == report['vendor_md5'], 'Source manifest differs')
        if 'locality_dictionary' in report:
            evidence = report['locality_dictionary']
            item = next(m for m in disc.members if m.name == evidence['member'])
            section = next(s for s in disc.inspect(item).sections if s.name == 'ZF-TOKEN')
            dictionary_raw = disc.read(item.offset + section.offset, section.size)
            check(section.offset == evidence['section_offset'] and item.offset + section.offset == evidence['iso_offset'] and
                  len(dictionary_raw) == evidence['size'] and digest(dictionary_raw) == evidence['sha256'] == locality_native['dictionary_section_sha256'] and
                  dictionary_raw == (directory / 'ZF-TOKEN.section.bin').read_bytes() and
                  digest(dictionary_raw[28:]) == evidence['token_bytes_sha256'] and int.from_bytes(dictionary_raw[24:28], 'big') == evidence['identity'],
                  'Locality dictionary provenance differs')
        if 'attribute_dictionary' in report:
            evidence=report['attribute_dictionary']
            item=next(m for m in disc.members if m.name=='ED722.xah')
            section=next(s for s in disc.inspect(item).sections if s.name=='ATTRIBUTE')
            offset=item.offset+section.offset+20
            raw=disc.read(offset,section.size-20)
            check(offset==evidence['iso_offset'] and len(raw)==8200==evidence['size'] and digest(raw)==evidence['sha256'], 'Dictionary source dependency')
            check(raw==(directory/'ATTRIBUTE.payload.bin').read_bytes() and raw[:2]==b'\0\1' and
                  int.from_bytes(raw[4:8],'big')==evidence['identity_word'] and evidence['entries']==2048, 'Dictionary snapshot/header')
        for result in report['members']:
            item = next(m for m in disc.members if m.name == result['member'])
            original = disc.read(item.offset, item.size)
            rebuilt = (directory / item.name).read_bytes()
            check(item.offset == result['iso_offset'] and item.size == result['size'], 'Source location differs')
            check(digest(original) == result['source_sha256'] == result['output_sha256'] == digest(rebuilt), 'Digest differs')
            check(original == rebuilt and result['byte_equal'] is True, 'Whole-member comparison')
            cursor, preserved = 0, 0
            framing = {s.offset: s for s in disc.inspect(item).sections}
            header_count = 0
            for span in result['spans']:
                at, size = span['offset'], span['size']
                check(at == cursor and size > 0 and at + size <= len(original), 'Span gap/overlap/bounds')
                check(span['status'] in ('preserved', 'regenerated'), 'Unknown span status')
                if span['label'] == 'section label and payload length':
                    s = framing[at]
                    check(size == 20 and span['section'] == s.name and
                          original[at:at + 16] == s.name.encode().ljust(16, b' ') and
                          int.from_bytes(original[at + 16:at + 20], 'big') + 20 == s.size,
                          'Section framing differs')
                    header_count += 1
                else:
                    check(digest(original[at:at + size]) == span['sha256'], 'Span hash differs')
                if span['status'] == 'preserved':
                    preserved += size
                nested_end = at
                for nested in span.get('preserved_subspans', []):
                    check(span['status'] == 'regenerated' and nested_end <= nested['offset'] and
                          nested['size'] > 0 and nested['offset'] + nested['size'] <= at + size,
                          'Nested preservation bounds/overlap')
                    nested_end = nested['offset'] + nested['size']
                    preserved += nested['size']
                cursor += size
            check(cursor == len(original) and header_count == result['sections'] == len(framing), 'Incomplete inventory')
            check(preserved == result['preserved_bytes'] and len(original) - preserved == result['regenerated_bytes'], 'Coverage totals differ')
            audits = []
            for section in framing.values():
                if section.name == 'VEKTORBLOCK':
                    payload = original[section.offset + 20:section.offset + section.size]
                    audits.append(audit_vector(payload, section.offset, result['spans'], 'attribute_dictionary' in report))
            check([a[0] for a in audits] == result['vector_blocks'], 'Audit vector summary differs')
            if 'xac_header' in result:
                header = audit_xac(original, list(framing.values()), audits, result['spans'])
                check(header == result['xac_header'], 'Audit XAC summary differs')
                matches = [m for m in header_native['members'] if m['member'] == item.name]
                check(len(matches) == 1 and matches[0]['sha256'] == result['source_sha256'] and
                      matches[0]['xac_header'] == header and matches[0]['inverse_exact'] is True,
                      'Swift XAC audit differs')
            reciprocal_counts = {}
            for ordinal, (_, _, reverses) in enumerate(audits):
                for target, block, node in reverses.values():
                    other = ordinal if block is None else block
                    check(0 <= other < len(audits) and (block is None or other != ordinal), 'Audit block ordinal')
                    check(audits[other][1].get(target) == node, 'Audit reciprocal mismatch')
                    reciprocal_counts[other, target] = reciprocal_counts.get((other, target), 0) + 1
            check(reciprocal_counts == {(i, address): 1 for i, (_, forwards, _) in enumerate(audits) for address in forwards},
                  'Audit unique reciprocal coverage')
            if 'attribute_dictionary' in report:
                matches=[m for m in native['members'] if m['member']==item.name]
                check(len(matches)==1,'Missing/duplicate Swift member')
                forward_addresses={a[0]['section_offset']+address for a in audits for address in a[1]}
                audit_payloads(result,original,matches[0],forward_addresses)
            if 'name_tables' in result:
                matches = [m for m in street_native['members'] if m['member'] == item.name]
                check(len(matches) == 1, 'Missing/duplicate Swift street member')
                audit_streets(result, original, list(framing.values()), matches[0], audits)
            if 'house_numbers' in result:
                house_match = None
                if result['house_numbers']:
                    matches = [m for m in house_native['members'] if m['member'] == item.name]
                    check(len(matches) == 1, 'Missing/duplicate Swift house member')
                    house_match = matches[0]
                audit_houses(result, original, list(framing.values()), audits, house_match)
            if 'locality_tables' in result:
                tables, tails, generations, anchors = [], [], [], []
                tail_enabled = 'locality_tail_tables' in result
                generation_enabled = 'locality_tail_generations' in result
                anchors_enabled = 'locality_anchor_generations' in result
                check(anchors_enabled or not any(s['label']=='generated locality anchor stream byte offset' for s in result['spans']), 'Missing generated anchor inventory')
                check(not generation_enabled or tail_enabled, 'Missing legacy tail table inventory')
                check(generation_enabled or not any(s['label']=='generated locality tail code' for s in result['spans']), 'Missing generated tail inventory')
                check(tail_enabled or not any(s['label']=='structured locality tail code' for s in result['spans']), 'Missing packed tail table inventory')
                for section in framing.values():
                    if section.name != 'ZF-NAMEN':
                        continue
                    matches = [m for m in locality_native['members'] if m['member'] == item.name]
                    check(len(matches) == 1, 'Missing/duplicate native locality member')
                    table = audit_locality(original[section.offset:section.offset+section.size], dictionary_raw,
                                           section.offset, anchor_storage_spans(result['spans']) if anchors_enabled else generated_storage_spans(result['spans']) if generation_enabled else storage_spans(result['spans']) if tail_enabled else result['spans'], matches[0])
                    if anchors_enabled:
                        check('anchor_generation' in matches[0], 'Missing native generated anchors')
                        anchor = audit_anchors(original[section.offset:section.offset+section.size], table, section.offset, result['spans'], matches[0])
                        anchors.append(dict(section_offset=section.offset, **anchor))
                    if tail_enabled:
                        native_rows = [m for m in tail_native['members'] if m['member'] == item.name]
                        check(len(native_rows) == 1, 'Missing/duplicate native packed tail member')
                        audit_locality(original[section.offset:section.offset+section.size], dictionary_raw, native=native_rows[0])
                        tail = audit_tail(original[section.offset:section.offset+section.size], table, section.offset, None if generation_enabled else result['spans'], native_rows[0])
                        tails.append(dict(section_offset=section.offset, **tail))
                        if generation_enabled:
                            generated = audit_order(original[section.offset:section.offset+section.size], table, section.offset, result['spans'], native_rows[0])
                            generations.append(dict(section_offset=section.offset, **generated))
                    tables.append(dict(section_offset=section.offset, **table))
                check(tables == result['locality_tables'], 'Locality table summary differs')
                if tail_enabled:
                    check(tails == result['locality_tail_tables'], 'Packed tail summary differs')
                if generation_enabled:
                    check(generations == result['locality_tail_generations'], 'Generated tail summary differs')
                if anchors_enabled:
                    check(anchors == result['locality_anchor_generations'], 'Generated anchor summary differs')
            print(f'{item.name}: {len(original):,} bytes equal; complete span coverage verified')
    finally:
        disc.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('iso', type=Path)
    parser.add_argument('directory', type=Path)
    parser.add_argument('--payload-audit',type=Path)
    parser.add_argument('--name-audit', type=Path)
    parser.add_argument('--xac-audit', type=Path)
    parser.add_argument('--house-audit', type=Path)
    parser.add_argument('--locality-audit', type=Path)
    parser.add_argument('--tail-audit', type=Path)
    args = parser.parse_args()
    verify(args.iso, args.directory, args.payload_audit, args.name_audit, args.xac_audit, args.house_audit, args.locality_audit, args.tail_audit)
