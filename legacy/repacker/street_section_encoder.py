"""Standalone street storage from text and explicit metadata/dependencies.

No compressed operation, prefix, count, region or anchor-pointer input exists.
The production member writer remains unchanged-only.
"""
import struct
from name_repacker import NameRecord, TextOp


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(value, upper, label):
    require(type(value) is int and 0 <= value <= upper, label + ' range/type')
    return value


def unhex(value, label, size=None):
    require(type(value) is str, label + ' hex type')
    try:
        raw = bytes.fromhex(value)
    except ValueError as e:
        raise ValueError(label + ' hex') from e
    require(raw.hex() == value and (size is None or len(raw) == size), label + ' hex/size')
    return raw


def validate_input(value):
    require(type(value) is dict and set(value) == {'records', 'anchors', 'dictionary_bytes', 'reserved_word', 'groups', 'vectors', 'header_words', 'stream_record_word'}, 'Street input schema')
    require(all(type(value[k]) is list for k in ('records', 'anchors', 'groups', 'vectors')), 'Street input arrays')
    dictionary = unhex(value['dictionary_bytes'], 'Dictionary', 2500)
    integer(value['reserved_word'], 65535, 'Reserved word')
    integer(value['stream_record_word'], 0xffffffff, 'Unresolved stream-record word')
    require(type(value['header_words']) is list and len(value['header_words']) == 3, 'Header extension words')
    for word in value['header_words']:integer(word, 0xffffffff, 'Header extension word')
    records = value['records']
    for r in records:
        require(type(r) is dict and set(r) == {'text_bytes', 'area', 'b5', 'tag', 'trailer', 'trailer_width'}, 'Street record schema')
        require(b'\x02' not in unhex(r['text_bytes'], 'Text'), 'Embedded text terminator')
        integer(r['area'], 255, 'Area')
        require(type(r['b5']) is bool, 'Bit5 boolean')
        if r['tag'] is not None:
            integer(r['tag'], 65535, 'Tag')
        integer(r['trailer_width'], 256, 'Trailer width')
        if r['trailer'] is None:
            require(r['trailer_width'] == 0, 'Absent trailer width')
        else:
            t = r['trailer']
            require(type(t) is str and t.isascii() and t.isdecimal() and str(int(t)) == t, 'Canonical decimal trailer')
            require(r['trailer_width'] > 0 and int(t) < 1 << (7 * r['trailer_width']), 'Trailer value/width')
    last = -1
    for a in value['anchors']:
        require(type(a) is dict and set(a) == {'record_index', 'key_hex'}, 'Anchor input schema')
        index = integer(a['record_index'], 0xffffffff, 'Anchor ordinal')
        require(last < index < len(records), 'Anchor ordinals must be increasing/in range')
        unhex(a['key_hex'], 'Anchor key', 8)
        last = index
    require(len(value['vectors']) <= 65536, 'Vector context count')
    for v in value['vectors']:
        require(type(v) is dict and set(v) == {'section_offset', 'section_size', 'forward_offsets'}, 'Vector context schema')
        integer(v['section_offset'], 0xffffffff, 'Vector offset')
        integer(v['section_size'], 0xffffffff, 'Vector size')
        require(v['section_size'] >= 20 and type(v['forward_offsets']) is list, 'Vector context extent/array')
        last = -1
        for at in v['forward_offsets']:
            integer(at, 32766, 'Forward descriptor')
            require(last < at and 20 <= at < v['section_size'] and at % 2 == 0, 'Forward descriptor extent/order')
            last = at
    for g in value['groups']:
        require(type(g) is dict and set(g) == {'block', 'unknown_word', 'entries'} and type(g['entries']) is list, 'Association group schema')
        block = integer(g['block'], 65535, 'Association block')
        require(block < len(value['vectors']), 'Association block outside context')
        integer(g['unknown_word'], 65535, 'Association unknown word')
        active = False
        forwards = set(value['vectors'][block]['forward_offsets'])
        for e in g['entries']:
            require(type(e) is dict and len(e) == 1, 'Association entry schema')
            if 'name_id' in e:
                name = integer(e['name_id'], 32767, 'Association name ID')
                require(name < len(records), 'Association name ID outside table')
                active = True
            else:
                require(set(e) == {'forward_offset'}, 'Association entry kind')
                target = integer(e['forward_offset'], 32766, 'Association target')
                require(active and target in forwards, 'Association must follow marker and hit forward descriptor')
    return dictionary


def serialize_street(value):
    dictionary = validate_input(value)
    anchors = {a['record_index'] for a in value['anchors']}
    words, stream, starts, previous = bytearray(), bytearray(), [], b''
    for i, r in enumerate(value['records']):
        text = bytes.fromhex(r['text_bytes']) + b'\x02'
        reuse = 0
        if i and i not in anchors:
            while reuse < min(31, len(previous), len(text)) and previous[reuse] == text[reuse]:
                reuse += 1
        suffix = text[reuse:]
        ops = () if not suffix else tuple(TextOp('run', suffix[at:min(at + 255, len(suffix) - 1)])
                    for at in range(0, len(suffix) - 1, 255)) + (TextOp('end'),)
        record = NameRecord(reuse, r['area'], r['b5'], ops, r['tag'], None if r['trailer'] is None else int(r['trailer']), r['trailer_width'])
        starts.append(len(stream))
        words.extend(record.word().to_bytes(2, 'big'));stream.extend(record.encode())
        previous = text
    anchor_bytes = b''.join(bytes.fromhex(a['key_hex']) + starts[a['record_index']].to_bytes(4, 'big') for a in value['anchors'])
    associations, markers, links = bytearray(), 0, 0
    for g in value['groups']:
        entries = bytearray()
        for e in g['entries']:
            marker = 'name_id' in e
            markers += marker;links += not marker
            entries.extend(((e['name_id'] | 32768) if marker else e['forward_offset']).to_bytes(2, 'big'))
        associations.extend(struct.pack('>HHI', g['block'], g['unknown_word'], len(entries)) + entries)
        associations.extend(b'\0' * (-len(associations) % 4))
    associations.extend(b'\xff' * 8)
    pieces = (anchor_bytes, bytes(words), dictionary, bytes(stream), bytes(associations))
    positions, cursor = [], 100
    for i, raw in enumerate(pieces):
        if i >= 2:
            cursor = (cursor + 3) & ~3
        positions.append(cursor);cursor += len(raw)
    count = len(value['records'])
    fields = (len(anchors), positions[0], len(anchor_bytes), count, positions[1], len(words), 250, positions[2], 2500,
              value['stream_record_word'], positions[3], len(stream), markers, links, positions[4], len(associations))
    require(cursor - 20 <= 0xffffffff and all(0 <= f <= 0xffffffff for f in fields), 'Street u32 extent')
    out = bytearray(cursor);out[:16] = b'ZE-NAMEN        '
    struct.pack_into('>IHH16I', out, 16, cursor - 20, 2, value['reserved_word'], *fields)
    struct.pack_into('>3I', out, 88, *value['header_words'])
    for at, raw in zip(positions, pieces):
        out[at:at + len(raw)] = raw
    return bytes(out)
