"""Declared synthetic inputs; no source text or compression recipe fixtures."""
from copy import deepcopy


def row(text=b'STREET', area=0, b5=False, tag=None, trailer=None, width=0):
    return dict(text_bytes=text.hex(), area=area, b5=b5, tag=tag,
                trailer=None if trailer is None else str(trailer), trailer_width=width)


def fixture(records, anchors=(), groups=()):
    return dict(records=records, anchors=[dict(record_index=i, key_hex=i.to_bytes(8, 'big').hex()) for i in anchors],
                reserved_word=4660, header_words=[0, 65535, 0xffffffff], stream_record_word=len(records), dictionary_bytes=(b'TOKEN\x02\0\0\0\0' + b'\0' * 2490).hex(),
                vectors=[dict(section_offset=400, section_size=120, forward_offsets=[80, 84, 100]),
                         dict(section_offset=800, section_size=140, forward_offsets=[90, 94])], groups=list(groups))


def synthetic_cases():
    cases = []
    def add(name, value):
        cases.append(dict(id=name, input=value))
    add('empty', fixture([]))
    add('one', fixture([row(b'')], [0]))
    add('duplicates', fixture([row(b'SAME') for _ in range(33)], [0, 16, 32]))
    add('boundary31', fixture([row(b'A' * 40 + bytes([65 + i])) for i in range(17)], [0, 16]))
    add('long-runs', fixture([row(b'A' * 600), row(b'A' * 599 + b'B'), row(b'\0\x01\x03\xff'), row(b'')], [0, 2]))
    add('metadata', fixture([row(b'SAME', 255, True, 65535, (1 << 80) + 17, 12), row(b'SAME', 1, False, 0, 0, 3),
                              row(b'SAME', 2, True), row(b'X', 3, False, None, (1 << 63) - 1, 9),
                              row(b'X', 4, False, None, 0, 256)], [0, 3]))
    add('no-anchors', fixture([row(b'SAME'), row(b'SAME'), row(b'')] ))
    groups = [dict(block=0, unknown_word=65535, entries=[dict(name_id=0), dict(forward_offset=80), dict(forward_offset=84), dict(name_id=1), dict(forward_offset=100)]),
              dict(block=1, unknown_word=123, entries=[dict(name_id=2), dict(forward_offset=90), dict(forward_offset=94)]),
              dict(block=1, unknown_word=0, entries=[])]
    add('associations', fixture([row(b'ONE'), row(b'TWO'), row(b'THREE')], [0, 2], groups))
    add('marker-boundary', fixture([row(b'') for _ in range(32768)], [0, 32767],
                                  [dict(block=0, unknown_word=0, entries=[dict(name_id=32767), dict(forward_offset=80)])]))
    edit = fixture([row(b'EDIT STREET %02d' % i) for i in range(35)], [0, 16, 32],
                   [dict(block=0, unknown_word=0, entries=[dict(name_id=1), dict(forward_offset=80), dict(name_id=32), dict(forward_offset=100)])])
    add('edit-baseline', deepcopy(edit))
    edit['records'][1]['text_bytes'] = b'EDIT STREET 01 EXTENSION'.hex()
    add('edit-expanded', edit)
    return cases
