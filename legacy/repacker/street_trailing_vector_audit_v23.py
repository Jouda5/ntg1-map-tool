"""Raw vector descriptor context, adapted from frozen v16 traversal."""
def check(ok, message):
    if not ok:raise ValueError(message)

def vector_context(payload, section_offset):
    """Independent raw vector walk; imports neither writer nor GeometryDecoder."""

    def word(at):
        check(0 <= at and at + 2 <= len(payload), 'Audit vector word bounds')
        return int.from_bytes(payload[at:at + 2], 'big')

    def integer(at):
        return int.from_bytes(payload[at:at + 4], 'big', signed=True)
    stats = dict(groups=0, nodes=0, extended_nodes=0, metadata_words=0, forward_descriptors=0, local_reverse_descriptors=0, cross_reverse_descriptors=0, boundary_nodes=0, nonempty_boundary_slots=0, payload_references=0)
    forwards, reverses, reuse = ({}, {}, {})
    group, seen = (56, set())
    while True:
        check(group not in seen, 'Audit group cycle')
        seen.add(group)
        check(word(group) >> 14 == 3, 'Audit group marker')
        count, following = (word(group) & 16383, word(group + 2))
        end = following - 20 if following else len(payload)
        check(count > 0 and group + 20 < end <= len(payload), 'Audit group bounds')
        bounds = [integer(group + at) for at in (4, 8, 12, 16)]
        trailer = end - 2
        if following == 0 and word(trailer) == 0:
            trailer -= 2
        for _ in range(count):
            start = word(trailer) * 2 - 20
            check(group + 20 <= start < trailer, 'Audit backlink bounds')
            first = word(start)
            extended = bool(first & 32768)
            size = 6 if extended else 4
            check(start + size <= trailer, 'Audit coordinate bounds')
            if extended:
                dx = word(start + 2) + (first % 16 - 8) * 65536
                dy = word(start + 4) + (first // 16 % 16 - 8) * 65536
                check(first >> 14 == 2, 'Audit prefix mode')
                metadata_count = first >> 8 & 15
                optional = (first >> 12 & 1) + (first >> 13 & 1)
                if metadata_count == 15:
                    check(optional == 0, 'Audit extended count optional flags')
                    metadata_count = word(start + 6) + 1
                else:
                    metadata_count += optional
                stats['extended_nodes'] += 1
            else:
                dx, dy, metadata_count = (first - 16384, word(start + 2) - 32768, 0)
            x, y = (integer(20) + dx, integer(24) + dy)
            check(bounds[0] <= x <= bounds[2] and bounds[1] <= y <= bounds[3], 'Audit node bounds')
            p = start + size
            check(p + metadata_count * 2 <= trailer, 'Audit metadata bounds')
            stats['metadata_words'] += metadata_count
            p += metadata_count * 2
            while p < trailer:
                value = word(p)
                if value == 0:
                    check(trailer - p == 18, 'Audit boundary tail length')
                    for slot in range(4):
                        block, address = (word(p + 2 + slot * 4), word(p + 4 + slot * 4))
                        check(bool(address & 32768) == (slot < 3), 'Audit boundary flags')
                        target = address & 32767
                        check((block, target) == (0, 0) or (target >= 20 and target % 2 == 0), 'Audit boundary address')
                        stats['nonempty_boundary_slots'] += (block, target) != (0, 0)
                    stats['boundary_nodes'] += 1
                    p = trailer
                    break
                kind, target, at = (value >> 14, (value & 16383) * 2, p)
                check(kind in (1, 2, 3), 'Audit descriptor tag')
                p += 2
                if kind == 3:
                    forwards[at + 20] = target
                    stats['forward_descriptors'] += 1
                    header = word(p)
                    if header & 2048:
                        distance = header & 2047
                        check(distance > 0, 'Audit zero payload distance')
                        reuse[at + 20] = at + 20 - 2 * distance
                        stats['payload_references'] += 1
                    while p < trailer and word(p) & 32768:
                        p += 2
                    check(p < trailer, 'Audit payload unterminated')
                    p += 2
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
        check(target < source and target in forwards and (target not in reuse), 'Audit payload target')
    return dict(section_offset=section_offset, section_size=len(payload) + 20, forward_offsets=sorted(forwards))
