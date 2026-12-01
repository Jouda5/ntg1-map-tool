"""Established XAC v9 header inverses for unchanged-member reconstruction.

Partition ordinals and the first global block ID remain source choices. Sizes,
addresses, counts and consecutive IDs derive from the parsed vector inventory.
"""
from ntg1.core import Section
from ntg1.directory import VectorBlockPartitions


def require(condition, message):
    if not condition:
        raise ValueError(message)


def partition_fields(base, block_sizes, cutoffs, subcutoffs):
    """Return member-relative field positions and u32 values; sizes include frames."""
    require(len(cutoffs) == 4 and len(subcutoffs) == 2, 'Invalid partition arity')
    order = [0, subcutoffs[0], cutoffs[0], cutoffs[1], subcutoffs[1],
             cutoffs[2], cutoffs[3], len(block_sizes)]
    require(all(isinstance(x, int) for x in order) and
            all(a <= b for a, b in zip(order, order[1:])), 'Invalid partition ordinals')
    require(len(block_sizes) <= 0xffffffff, 'Vector count exceeds u32')
    starts = [0]
    for size in block_sizes:
        require(isinstance(size, int) and 24 <= size <= 0xffffffff and size % 4 == 0,
                'Invalid vector block size')
        starts.append(starts[-1] + size)
        require(starts[-1] <= 0xffffffff, 'Vector span exceeds u32')
    if block_sizes:
        require(172 <= base <= 0xffffffff and base % 4 == 0 and
                base + starts[-1] <= 0xffffffff, 'Invalid vector base or end')
    else:
        require(base == 0xffffffff, 'Empty vector region requires absent-base sentinel')
    fields = {112: len(block_sizes), 116: base, 120: starts[-1]}
    fields.update(zip((124, 128, 132, 136), (starts[x] for x in cutoffs)))
    fields.update(zip((164, 168), (starts[x] for x in subcutoffs)))
    return fields


LABELS = {100: 'XAC derived node count', 104: 'XAC derived link count',
          108: 'XAC first global block ID', 112: 'XAC derived vector count',
          116: 'XAC member-relative vector base', 120: 'XAC vector region byte span',
          **{at: 'XAC vector-base-relative cutoff ' + str(i)
             for i, at in enumerate((124, 128, 132, 136))},
          **{at: 'XAC vector-base-relative subcutoff ' + str(i)
             for i, at in enumerate((164, 168))}}


def parse_xac_header(raw, rows, models, Part):
    require(sum(name == 'XAC HEADER' for _, name, _ in rows) == 1,
            'Multiple XAC headers unsupported')
    vectors = [(at, payload) for at, name, payload in rows if name == 'VEKTORBLOCK']
    blocks = [Section('VEKTORBLOCK', at, len(payload) + 20, 3, 0) for at, payload in vectors]
    parsed = VectorBlockPartitions.parse(raw[:20 + len(rows[0][2])], blocks, '', len(raw))
    sizes = [block.size for block in blocks]
    base = blocks[0].offset if blocks else 0xffffffff
    fields = partition_fields(base, sizes, parsed.cutoffOrdinals, parsed.subcutoffOrdinals)
    first_id = (int.from_bytes(vectors[0][1][32:34], 'big') if vectors
                else int.from_bytes(raw[108:112], 'big'))
    require(0 <= first_id <= 65535 and first_id + max(0, len(blocks) - 1) <= 65535,
            'Global block ID range exceeds u16')
    for ordinal, (at, payload) in enumerate(vectors):
        require(int.from_bytes(payload[32:34], 'big') == first_id + ordinal and
                int.from_bytes(payload[34:36], 'big') == first_id,
                'Vector global ID sequence or repeated base mismatch')
    fields.update({100: sum(models[at].stats['nodes'] for at, _ in vectors),
                   104: sum(models[at].stats['forward_descriptors'] for at, _ in vectors),
                   108: first_id})
    require(all(0 <= value <= 0xffffffff for value in fields.values()), 'XAC value exceeds u32')
    parts = [Part(at - 20, LABELS[at], 'uint', value, 4) for at, value in sorted(fields.items())]
    stats = dict(base=base, span=sum(sizes), block_offsets=[b.offset for b in blocks], block_sizes=sizes,
                 cutoff_ordinals=parsed.cutoffOrdinals, subcutoff_ordinals=parsed.subcutoffOrdinals,
                 first_global_id=first_id, nodes=fields[100], links=fields[104],
                 regenerated_header_bytes=48, regenerated_vector_id_bytes=4 * len(blocks),
                 source_supplied_fields=['partition and subpartition ordinals', 'first global block ID'])
    return parts, stats
