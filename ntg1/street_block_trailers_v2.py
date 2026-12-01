"""Generate direct-block trailers while checking the complete name metadata."""
from .core import demand
from .street_block_trailers import with_street_block_trailers as generate


def with_street_block_trailers(records, street_frame, vector_offsets):
    records = tuple(records)
    generated = generate(records, street_frame, vector_offsets)
    catalog_count = int.from_bytes(street_frame[88:92], 'big')
    catalog_offset = int.from_bytes(street_frame[92:96], 'big')
    words_offset = int.from_bytes(street_frame[40:44], 'big')
    demand(catalog_count <= 256 and catalog_offset >= 100
           and catalog_offset + 2 * catalog_count <= len(street_frame),
           'Complete generated ZE class catalog required')
    for index, record in enumerate(records):
        word = int.from_bytes(street_frame[words_offset + 2*index:words_offset + 2*index + 2], 'big')
        ordinal = word >> 8
        demand(ordinal < catalog_count, 'Name class ordinal outside generated catalog')
        code_offset = catalog_offset + 2*ordinal
        code = int.from_bytes(street_frame[code_offset:code_offset + 2], 'big')
        demand(type(record.get('class_code')) is int and record['class_code'] == code
               and type(record.get('b5')) is bool and record['b5'] == bool(word & 32),
               'Trailer records must retain their serialized class and parent-normalization flag')
    return generated
