"""Generate direct-block ZE trailers from emitted street associations."""
from .core import Section, demand
from .names import NameDecoder


def with_street_block_trailers(records, street_frame, vector_offsets):
    """Return literal-serializer records with one trailer entry per road block.

    The frame comes from the same ordered records and the canonical association
    writer. Direct block values 0 through 125 share the literal serializer's
    base-128 byte layout. Escaped block forms need their own stream codec.
    """
    records, offsets = tuple(records), tuple(vector_offsets)
    demand(type(street_frame) is bytes and len(street_frame) >= 100
           and street_frame[:16] == b'ZE-NAMEN        '
           and int.from_bytes(street_frame[16:20], 'big')+20 == len(street_frame),
           'Complete framed ZE street names required')
    demand(all(type(offset) is int and offset >= 0 and offset % 4 == 0 for offset in offsets)
           and all(a < b for a, b in zip(offsets, offsets[1:])), 'Physical vector order required')
    body = street_frame[20:]
    actual = NameDecoder.decode_all(body, Section('ZE-NAMEN', 0, len(street_frame), 2, 0))
    demand(len(actual) == len(records), 'Trailer input must cover the complete ZE name table')
    for record, name in zip(records, actual):
        demand(type(record) is dict and record.get('text_bytes') == name['text'].encode('latin1').hex()
               and record.get('tag') == name['tag'] and record.get('trailer') is None
               and record.get('trailer_width') == 0 and name['trailer'] is None,
               'Trailer generation requires matching names with absent trailers')
    per_name = [[] for _ in records]
    last_block = -1
    for row in NameDecoder.associations(body, 0, offsets)['links']:
        block = row['blockOrdinal']
        demand(last_block <= block <= 125, 'Canonical direct-block associations required')
        last_block = block
        blocks = per_name[row['nameID']]
        if not blocks or blocks[-1] != block:
            blocks.append(block)
    result = []
    for record, blocks in zip(records, per_name):
        updated = dict(record)
        if blocks:
            # Keep the width even when the last block contributes zero bits.
            value = sum(block << (7*index) for index, block in enumerate(blocks))
            updated.update(trailer=str(value), trailer_width=len(blocks))
        result.append(updated)
    return result
