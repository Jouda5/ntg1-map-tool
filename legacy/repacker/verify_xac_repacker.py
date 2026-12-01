"""Independent raw XAC/header inventory checks; imports no writer or header reader."""


def check(condition, message):
    if not condition:
        raise ValueError(message)


def audit_xac(raw, sections, vectors, spans):
    def u32(at):
        check(0 <= at and at + 4 <= len(raw), 'Audit XAC bounds')
        return int.from_bytes(raw[at:at + 4], 'big')

    header = sections[0]
    check(header.name == 'XAC HEADER' and header.offset == 0 and header.size >= 172,
          'Audit XAC header framing')
    blocks = [s for s in sections if s.name == 'VEKTORBLOCK']
    sizes = [s.size for s in blocks]
    base = blocks[0].offset if blocks else 0xffffffff
    relative = [0]
    for block in blocks:
        check(block.offset == base + relative[-1] and block.size >= 76 and block.size % 4 == 0,
              'Audit vector region layout')
        relative.append(relative[-1] + block.size)
    check(len(vectors) == len(blocks) and
          [v[0]['section_offset'] for v in vectors] == [b.offset for b in blocks], 'Audit vector traversal coverage')
    counts = [sum(v[0][key] for v in vectors) for key in ('nodes', 'forward_descriptors')]
    first_id = int.from_bytes(raw[blocks[0].offset + 52:blocks[0].offset + 54], 'big') if blocks else u32(108)
    check(first_id <= 65535 and first_id + max(0, len(blocks) - 1) <= 65535, 'Audit global ID range')
    values = {100: counts[0], 104: counts[1], 108: first_id,
              112: len(blocks), 116: base, 120: relative[-1]}
    check(all(u32(at) == value for at, value in values.items()), 'Audit XAC counts/base/span/ID')
    cutoffs, subs = [], []
    for positions, result in (((124, 128, 132, 136), cutoffs), ((164, 168), subs)):
        for at in positions:
            value = u32(at)
            check(value in relative, 'Audit cutoff is not a byte boundary')
            result.append(relative.index(value))
    order = [0, subs[0], cutoffs[0], cutoffs[1], subs[1], cutoffs[2], cutoffs[3], len(blocks)]
    check(all(a <= b for a, b in zip(order, order[1:])), 'Audit partition order')
    labels = {100: 'XAC derived node count', 104: 'XAC derived link count',
              108: 'XAC first global block ID', 112: 'XAC derived vector count',
              116: 'XAC member-relative vector base', 120: 'XAC vector region byte span'}
    labels.update({at: 'XAC vector-base-relative cutoff ' + str(i) for i, at in enumerate((124, 128, 132, 136))})
    labels.update({at: 'XAC vector-base-relative subcutoff ' + str(i) for i, at in enumerate((164, 168))})
    expected, cursor = {}, 20
    for at, label in sorted(labels.items()):
        if cursor < at:
            expected[cursor] = (at - cursor, 'XAC HEADER: preserved bytes', 'preserved')
        expected[at] = (4, label, 'regenerated')
        cursor = at + 4
    if cursor < header.size:
        expected[cursor] = (header.size - cursor, 'XAC HEADER: preserved bytes', 'preserved')
    actual = {s['offset']: (s['size'], s['label'], s['status']) for s in spans
              if 20 <= s['offset'] < header.size}
    check(actual == expected, 'Audit XAC inventory differs')
    by_offset = {s['offset']: s for s in spans}
    for ordinal, block in enumerate(blocks):
        for at, value, label in ((block.offset + 52, first_id + ordinal, 'derived global block ID'),
                                 (block.offset + 54, first_id, 'repeated first global block ID')):
            check(int.from_bytes(raw[at:at + 2], 'big') == value, 'Audit block ID sequence')
            span = by_offset.get(at, {})
            check((span.get('size'), span.get('label'), span.get('status')) == (2, label, 'regenerated'),
                  'Audit block ID inventory differs')
    return dict(base=base, span=sum(sizes), block_offsets=[b.offset for b in blocks], block_sizes=sizes,
                cutoff_ordinals=cutoffs, subcutoff_ordinals=subs, first_global_id=first_id,
                nodes=counts[0], links=counts[1], regenerated_header_bytes=48,
                regenerated_vector_id_bytes=4 * len(blocks),
                source_supplied_fields=['partition and subpartition ordinals', 'first global block ID'])
