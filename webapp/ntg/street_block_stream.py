"""Encode modern ZE block trailers and rebuild their containing name stream."""
from struct import pack

from .core import Section, demand
from .names import NameDecoder


def encode_block_trailer(blocks):
    """Encode an ordered, nonempty sequence of unsigned 15-bit local blocks."""
    blocks = tuple(blocks)
    demand(blocks and all(type(block) is int and 0 <= block <= 32767 for block in blocks),
           'Nonempty unsigned 15-bit block sequence required')
    output = bytearray()
    for index, block in enumerate(blocks):
        continuation = 128 if index+1 < len(blocks) else 0
        if block < 126:
            output.append(continuation | block)
        elif block <= 381:
            output.extend((continuation | 126, block-126))
        else:
            output.append(continuation | 127)
            output.extend(block.to_bytes(2, 'big'))
    return bytes(output)


def decode_block_trailer(raw, cursor=0, end=None):
    """Consume the lead-byte continuation and its separate extension bytes."""
    demand(type(raw) is bytes and type(cursor) is int, 'Byte trailer and integer cursor required')
    end = len(raw) if end is None else end
    demand(type(end) is int and 0 <= cursor < end <= len(raw), 'Block trailer bounds')
    blocks = []
    while True:
        demand(cursor < end, 'Truncated block trailer continuation')
        lead = raw[cursor]
        cursor += 1
        code = lead & 127
        width = 0 if code < 126 else code-125
        demand(cursor+width <= end, 'Truncated escaped block trailer')
        if code < 126:
            value = code
        elif code == 126:
            value = 126+raw[cursor]
        else:
            value = int.from_bytes(raw[cursor:cursor+2], 'big') & 32767
        cursor += width
        blocks.append(value)
        if lead < 128:
            return blocks, cursor


def _header(frame):
    demand(type(frame) is bytes and len(frame) >= 100 and frame[:16] == b'ZE-NAMEN        '
           and int.from_bytes(frame[16:20], 'big')+20 == len(frame), 'Complete framed ZE names required')
    section = Section('ZE-NAMEN', 0, len(frame), 2, 0)
    body = frame[20:]
    header = NameDecoder._header(body, section)
    demand(int.from_bytes(frame[60:64], 'big') == header['count'], 'Matching ZE physical and stream counts required')
    return body, header


def decode_block_names(frame):
    """Read all ZE names with the original modern block-list trailer grammar."""
    body, header = _header(frame)
    tokens = NameDecoder._tokens(body, header)
    stream = body[header['encoded_offset']:header['encoded_offset']+header['encoded_size']]
    words = header['word_offset']
    previous, cursor, result = b'', 0, []
    for index in range(header['count']):
        word = int.from_bytes(body[words+2*index:words+2*index+2], 'big')
        reuse = word & 31
        demand(reuse <= len(previous), 'Block-name reuse exceeds previous text')
        start = cursor
        text = bytearray(previous[:reuse])
        while not text or text[-1] != 2:
            demand(cursor < len(stream), 'Truncated block-name text')
            code = stream[cursor]
            cursor += 1
            if code == 1:
                demand(cursor < len(stream), 'Truncated block-name literal')
                text.append(stream[cursor])
                cursor += 1
            elif code == 2:
                text.append(2)
            elif code == 3:
                demand(cursor < len(stream), 'Truncated block-name run length')
                count = stream[cursor]
                cursor += 1
                demand(cursor+count <= len(stream), 'Truncated block-name run')
                text.extend(stream[cursor:cursor+count])
                cursor += count
            else:
                demand(code >= 6, 'Unsupported block-name control')
                text.extend(tokens[code-6])
        demand(2 not in text[:-1], 'Embedded block-name terminator')
        previous = bytes(text)
        tag = None
        if word & 64:
            demand(cursor+2 <= len(stream), 'Truncated block-name tag')
            tag = int.from_bytes(stream[cursor:cursor+2], 'big')
            cursor += 2
        trailer_start = cursor
        blocks = []
        if word & 128:
            blocks, cursor = decode_block_trailer(stream, cursor)
        result.append(dict(nameID=index, text=bytes(text[:-1]).decode('latin1'), byteStart=start, byteEnd=cursor,
                           reuse=reuse, area=word >> 8, tag=tag, blockOrdinals=blocks,
                           trailerBytes=list(stream[trailer_start:cursor])))
    demand(cursor == len(stream), 'Block names must consume the complete stream')
    starts = {name['byteStart'] for name in result if name['reuse'] == 0}
    for index in range(header['anchors']):
        at = header['anchor_offset']+12*index+8
        demand(int.from_bytes(body[at:at+4], 'big') in starts, 'Block-name anchor misses a prefix reset')
    return result


def encode_street_block_stream(frame, vector_offsets):
    """Generate block memberships and relocate the complete ZE frame.

    The input is a complete trailer-free ZE frame from the name/association
    writer. Text, classes, tags, keys, dictionary and road associations retain
    their declared values. Numeric header fields and stream pointers regenerate.
    """
    body, header = _header(frame)
    section = Section('ZE-NAMEN', 0, len(frame), 2, 0)
    names = NameDecoder.decode_all(body, section)
    demand(all(name['trailer'] is None for name in names), 'Block stream requires absent input trailers')
    offsets = tuple(vector_offsets)
    demand(all(type(offset) is int and 0 <= offset <= 0xffffffff and offset % 4 == 0 for offset in offsets)
           and all(a < b for a, b in zip(offsets, offsets[1:])), 'Ordered physical vector offsets required')
    regions = [(int.from_bytes(frame[at:at+4], 'big'), int.from_bytes(frame[at+4:at+8], 'big'))
               for at in (28, 40, 52, 64, 80)]
    demand(all(100 <= at <= len(frame) and size <= len(frame)-at for at, size in regions)
           and all(at+size <= following for (at, size), (following, _) in zip(regions, regions[1:])),
           'Ordered complete ZE regions required')
    catalog_count = int.from_bytes(frame[88:92], 'big')
    catalog_at = int.from_bytes(frame[92:96], 'big')
    catalog_size = int.from_bytes(frame[96:100], 'big')
    demand(catalog_count <= 256 and catalog_at == sum(regions[-1])
           and catalog_size == (2*catalog_count+3)&~3 and catalog_at+catalog_size == len(frame)
           and all(name['area'] < catalog_count for name in names)
           and not any(frame[catalog_at+2*catalog_count:]), 'Complete ZE catalog and extent required')
    memberships = [[] for _ in names]
    previous_block = -1
    associations = NameDecoder.associations(body, 0, offsets)
    for row in associations['links']:
        block = row['blockOrdinal']
        demand(previous_block <= block <= 32767, 'Canonical unsigned 15-bit association block order required')
        previous_block = block
        values = memberships[row['nameID']]
        if not values or values[-1] != block:
            values.append(block)
    stream_at, stream_size = regions[3]
    original_stream = frame[stream_at:stream_at+stream_size]
    stream, starts, words = bytearray(), [], bytearray(frame[regions[1][0]:sum(regions[1])])
    for index, name in enumerate(names):
        starts.append(len(stream))
        stop = names[index+1]['byteStart'] if index+1 < len(names) else len(original_stream)
        stream += original_stream[name['byteStart']:stop]
        if memberships[index]:
            words[2*index+1] |= 128
            stream += encode_block_trailer(memberships[index])
    resets = {name['byteStart']: index for index, name in enumerate(names) if name['reuse'] == 0}
    anchors = bytearray()
    for index in range(header['anchors']):
        at = regions[0][0]+12*index
        old_start = int.from_bytes(frame[at+8:at+12], 'big')
        demand(old_start in resets, 'Input anchor must identify a unique reset record')
        anchors += frame[at:at+8]+starts[resets[old_start]].to_bytes(4, 'big')
    dictionary = frame[regions[2][0]:sum(regions[2])]
    links = frame[regions[4][0]:sum(regions[4])]
    parts = (bytes(anchors), bytes(words), dictionary, bytes(stream), links)
    locations, cursor = [], 100
    for index, part in enumerate(parts):
        if index >= 2:
            cursor = (cursor+3)&~3
        locations.append(cursor)
        cursor += len(part)
    tail = frame[catalog_at:catalog_at+catalog_size]
    catalog_offset = cursor
    cursor += len(tail)
    fields = (header['anchors'], locations[0], len(anchors), len(names), locations[1], len(words),
              250, locations[2], len(dictionary), len(names), locations[3], len(stream),
              associations['declaredGroups'], associations['declaredLinks'], locations[4], len(links))
    demand(cursor-20 <= 0xffffffff and all(0 <= value <= 0xffffffff for value in fields), 'Generated ZE frame exceeds u32')
    output = bytearray(cursor)
    output[:16] = b'ZE-NAMEN        '
    output[16:88] = pack('>IHH16I', cursor-20, 2, int.from_bytes(frame[22:24], 'big'), *fields)
    output[88:100] = pack('>3I', catalog_count, catalog_offset, len(tail))
    for at, part in zip(locations, parts):
        output[at:at+len(part)] = part
    output[catalog_offset:] = tail
    return bytes(output)
