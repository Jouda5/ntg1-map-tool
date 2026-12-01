"""Raw street-region audit, independent of the repacker and Python name reader."""
from collections import Counter


def check(condition, message):
    if not condition:
        raise ValueError(message)


def audit_streets(member, raw, sections, native, vector_audits):
    check(native['sha256'] == member['source_sha256'], 'Swift street member digest')
    name_sections = [s for s in sections if s.name == 'ZE-NAMEN']
    check([s.offset for s in name_sections] == [t['section_offset'] for t in native['tables']], 'Swift street section coverage')
    summaries = []
    for section, native_table in zip(name_sections, native['tables']):
        base = section.offset + 20
        b = raw[base:section.offset + section.size]

        def number(at, size=4):
            check(0 <= at and at + size <= len(b), 'Street audit field bounds')
            return int.from_bytes(b[at:at + size], 'big')

        check(len(b) >= 68 and number(0, 2) == 2, 'Street audit version')
        regions = [(number(at) - 20, number(at + 4)) for at in (8, 20, 32, 44, 60)]
        check(all(68 <= at and at + size <= len(b) for at, size in regions), 'Street audit region bounds')
        ordered = sorted(regions)
        check(all(a + n <= c for (a, n), (c, _) in zip(ordered, ordered[1:])), 'Street audit region overlap')
        (anchors, anchor_size), (words, word_size), (dictionary, dictionary_size), (start, size), (assoc, assoc_size) = regions
        count = number(16)
        check(word_size == count * 2 and number(28) == 250 and dictionary_size == 2500 and
              anchor_size == number(4) * 12, 'Street audit region counts')
        spans = {s['offset']: s for s in member['spans']}
        for at, length, label in [(words, word_size, 'structured name words'), (start, size, 'structured compressed names')]:
            if length:
                span = spans[base + at]
                check(span['label'] == label and span['size'] == length and span['status'] == 'regenerated' and
                      len(span.get('source_supplied_fields', [])) == 2, 'Street audit structured span')
        # All dictionary bytes, including unused token tails, must still be preserved.
        check(sum(max(0, min(s['offset'] + s['size'], base + dictionary + 2500) - max(s['offset'], base + dictionary))
                  for s in member['spans'] if s['status'] == 'preserved') == 2500, 'Street dictionary preservation')
        stats = Counter(names=count, word_bytes=word_size, stream_bytes=size, prefix_names=0,
                        zero_text_names=0, zero_byte_names=0, b5_names=0, tags=0, trailers=0,
                        nonminimal_trailers=0, token_ops=0, literal_ops=0, run_ops=0, end_ops=0)
        stream, p, previous, decoded, resets = b[start:start + size], 0, b'', [], set()

        def consume(length):
            nonlocal p
            check(p + length <= size, 'Street audit stream truncation')
            out = stream[p:p + length]
            p += length
            return out

        for i in range(count):
            w, begin = number(words + 2 * i, 2), p
            reuse = w % 32
            check(reuse <= len(previous), 'Street audit prefix bounds')
            text = previous[:reuse]
            if reuse == 0:
                resets.add(begin)
            while not text.endswith(b'\x02'):
                code = consume(1)[0]
                if code >= 6:
                    stats['token_ops'] += 1
                    for c in b[dictionary + 10 * (code - 6):dictionary + 10 * (code - 5)]:
                        if c == 0:
                            break
                        text += bytes([c])
                        if c == 2:
                            break
                elif code == 1:
                    stats['literal_ops'] += 1
                    text += consume(1)
                elif code == 3:
                    stats['run_ops'] += 1
                    text += consume(consume(1)[0])
                else:
                    check(code == 2, 'Street audit reserved control')
                    stats['end_ops'] += 1
                    text += b'\x02'
            stats['zero_text_names'] += p == begin
            tag = int.from_bytes(consume(2), 'big') if w & 64 else None
            trailer, width, trailer_bytes = None, 0, []
            if w & 128:
                trailer = 0
                while True:
                    c = consume(1)[0]
                    trailer_bytes.append(c)
                    trailer += (c % 128) * (128 ** width)
                    width += 1
                    if c < 128:
                        break
            row = dict(nameID=i, text=text[:-1].decode('latin-1'), byteStart=begin, reuse=reuse, area=w >> 8, reliable=True)
            if tag is not None:
                row['tag'] = tag
            if trailer is not None:
                # Native Int64 overflow is explicitly exported as source bytes.
                row['trailer' if trailer < (1 << 63) else 'trailerBytes'] = trailer if trailer < (1 << 63) else trailer_bytes
            decoded.append(row)
            previous = text
            stats['prefix_names'] += reuse > 0
            stats['zero_byte_names'] += begin == p
            stats['b5_names'] += bool(w & 32)
            stats['tags'] += tag is not None
            stats['trailers'] += trailer is not None
            stats['nonminimal_trailers'] += trailer is not None and width > max(1, (trailer.bit_length() + 6) // 7)
        check(p == size and decoded == native_table['names'], 'Street audit decoded names/consumption')
        for at in range(anchors, anchors + anchor_size, 12):
            check(number(at + 8) in resets, 'Street audit anchor must reset prefix')
            span = spans[base + at + 8]
            check(span['size'] == 4 and span['label'] == 'anchor stream-relative offset' and
                  span['status'] == 'regenerated', 'Street audit anchor span')
        p, links, groups = assoc, [], 0
        while p + 8 <= assoc + assoc_size and b[p:p + 8] != b'\xff' * 8:
            block, length = number(p, 2), number(p + 4)
            check(block < len(vector_audits) and length % 2 == 0 and p + 8 + length <= assoc + assoc_size,
                  'Street audit association block/length')
            active = None
            for at in range(p + 8, p + 8 + length, 2):
                value = number(at, 2)
                if value & 32768:
                    active = value & 32767
                    check(active < count, 'Street audit name ID')
                    groups += 1
                else:
                    check(active is not None and value in vector_audits[block][1], 'Street audit forward association target')
                    links.append(dict(nameID=active, blockOrdinal=block,
                                      linkOffset=vector_audits[block][0]['section_offset'] + value, sourceOffset=base + at))
            p = (p + 8 + length + 3) & ~3
        check(p + 8 == assoc + assoc_size and b[p:p + 8] == b'\xff' * 8, 'Street audit association terminator')
        check(native_table['associations'] == dict(links=links, groups=groups, declaredGroups=number(52),
              declaredLinks=number(56), roundTripVerified=True) and groups == number(52) and len(links) == number(56),
              'Street audit independent associations')
        summaries.append(dict(section_offset=section.offset, **stats))
    check(summaries == member['name_tables'], 'Street audit summary differs')
