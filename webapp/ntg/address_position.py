"""Bounded NTG1 address positions in native coordinates.

See docs/ADDRESS-POSITION-API.md for evidence and scope. This reader does not
generate addresses, infer travel permissions, or convert native units to GPS.
"""
from __future__ import annotations

from .core import Section, demand
from .house_groups import find_house_number_group
from .names import NameDecoder


def _uint(raw: bytes, at: int, width: int = 2) -> int:
    demand(0 <= at and at + width <= len(raw), 'Truncated address-position field')
    return int.from_bytes(raw[at:at + width], 'big')


def _native_point(vector: bytes, at: int) -> bytes:
    """Exact output of the established coordinate consumer, including wrap."""
    header = _uint(vector, at)
    demand(header >> 14 != 3, 'Invalid coordinate marker')
    annotation = 0
    if header & 0xc000 == 0x8000:
        width = 3 if header & 0x2000 else 2
        bias = 1 << (8 * width + 3)
        dx = ((header & 15) << (8 * width)) + _uint(vector, at + 2, width) - bias
        dy = (((header >> 4) & 15) << (8 * width)) + _uint(vector, at + 2 + width, width) - bias
        if header & 0x1000:
            metadata = at + 2 + 2 * width
            count = (header >> 8) & 15
            if count == 15:
                count = _uint(vector, metadata) + 1
            annotation = ((_uint(vector, metadata + 2 * count) >> 8) & 31) - 16
    else:
        dx = (header & 0x7fff) - 0x4000
        dy = _uint(vector, at + 2) - 0x8000
    x = (_uint(vector, 40, 4) + dx) & 0xffffffff
    y = (_uint(vector, 44, 4) + dy) & 0xffffffff
    return (x.to_bytes(4, 'big') + y.to_bytes(4, 'big')
            + bytes((0, annotation & 255)) + vector[22:24])


def _midpoint(primary: bytes, secondary: bytes) -> bytes:
    demand(len(primary) == len(secondary) == 12, 'Native point size')
    result = bytearray(primary)
    for at in (0, 4):
        value = (_uint(primary, at, 4) + _uint(secondary, at, 4)) & 0xffffffff
        if value & 0x80000000:
            value -= 0x100000000
        result[at:at + 4] = ((value // 2) & 0xffffffff).to_bytes(4, 'big')
    scale = _uint(primary, 10) // 2 + _uint(secondary, 10) // 2
    result[10:12] = scale.to_bytes(2, 'big')
    return bytes(result)


def _name_blocks(ze: bytes) -> list[list[int]]:
    """Consume name records and the original escaped block-trailer grammar."""
    body = ze[20:]
    header = NameDecoder._header(body, Section('ZE-NAMEN', 0, len(ze), 2, 0))
    tokens = NameDecoder._tokens(body, header)
    cursor = header['encoded_offset']
    end = cursor + header['encoded_size']
    previous, result = b'', []
    for index in range(header['count']):
        word = _uint(body, header['word_offset'] + 2 * index)
        prefix = word & 31
        demand(prefix <= len(previous), 'Invalid compressed name prefix')
        text = bytearray(previous[:prefix])
        while not text or text[-1] != 2:
            demand(cursor < end, 'Truncated name stream')
            code = body[cursor]
            cursor += 1
            if code == 1:
                demand(cursor < end, 'Truncated name literal')
                text.append(body[cursor])
                cursor += 1
            elif code == 2:
                text.append(2)
            elif code == 3:
                demand(cursor < end, 'Truncated name run')
                count = body[cursor]
                cursor += 1
                demand(cursor + count <= end, 'Truncated name run bytes')
                text.extend(body[cursor:cursor + count])
                cursor += count
            else:
                demand(code >= 6, 'Unsupported name text opcode')
                text.extend(tokens[code - 6])
            demand(len(text) <= 224, 'Name exceeds native cache record')
        previous = bytes(text)
        if word & 64:
            cursor += 2
        blocks = []
        if word & 128:
            while True:
                demand(cursor < end, 'Truncated name block trailer')
                head = body[cursor]
                cursor += 1
                code = head & 127
                if code < 126:
                    block = code
                elif code == 126:
                    demand(cursor < end, 'Truncated escaped block byte')
                    block = 126 + body[cursor]
                    cursor += 1
                else:
                    demand(cursor + 2 <= end, 'Truncated escaped block word')
                    block = _uint(body, cursor) & 32767
                    cursor += 2
                blocks.append(block)
                if not head & 128:
                    break
        demand(cursor <= end, 'Truncated name tag')
        result.append(blocks)
    demand(cursor == end, 'Name stream coverage mismatch')
    return result


def _endpoints(vectors: list[bytes]) -> dict:
    """Resolve all forward descriptors through unique reciprocal descriptors.

    This uses topology framing only, without treating attribute or routing
    payloads as known travel semantics. Malformed topology fails closed.
    """
    forward, reverse, points = {}, [], {}
    for block, vector in enumerate(vectors):
        demand(len(vector) >= 100 and len(vector) % 2 == 0
               and len(vector) <= 32788, 'Unsupported vector length')
        demand(_uint(vector, 20) == 3, 'Unsupported vector version')
        group, nodes, links = 76, 0, 0
        while True:
            marker = _uint(vector, group)
            count, following = marker & 0x3fff, _uint(vector, group + 2)
            end = following or len(vector)
            demand(marker >> 14 == 3 and count > 0 and group + 20 < end <= len(vector)
                   and end % 2 == 0, 'Invalid vector group extent')
            trailer = end - 2
            if not following and _uint(vector, trailer) == 0:
                trailer -= 2
            for _ in range(count):
                at = _uint(vector, trailer) * 2
                demand(group + 20 <= at < trailer, 'Invalid node backlink')
                header = _uint(vector, at)
                demand(header >> 14 != 3, 'Invalid node coordinate marker')
                if header & 0x8000:
                    # Compact/long coordinates differ by one word. Extended
                    # metadata combinations beyond the retained graph grammar
                    # remain explicit host refusals.
                    metadata = (header >> 8) & 15
                    if metadata == 15:
                        demand(not header & 0x3000, 'Unsupported extended metadata flags')
                        metadata = _uint(vector, at + 6) + 1
                    else:
                        metadata += bool(header & 0x1000) + bool(header & 0x2000)
                    cursor = at + 6 + 2 * metadata
                else:
                    cursor = at + 4
                demand(cursor <= trailer, 'Truncated node coordinates or metadata')
                points[block, at] = _native_point(vector[:trailer], at)
                nodes += 1
                while cursor < trailer:
                    descriptor = cursor
                    word = _uint(vector, cursor)
                    cursor += 2
                    if word == 0:
                        demand(trailer - descriptor == 18, 'Invalid boundary tail')
                        cursor = trailer
                        break
                    kind, target = word >> 14, word & 0x3fff
                    if kind == 3:
                        demand(descriptor < 32768, 'Forward descriptor outside runtime offset range')
                        while True:
                            demand(cursor + 2 <= trailer, 'Unterminated forward payload')
                            payload = _uint(vector, cursor)
                            cursor += 2
                            if not payload & 0x8000:
                                break
                        forward[block, descriptor] = ((block, at), target * 2)
                        links += 1
                    elif kind in (1, 2):
                        peer = block
                        if kind == 2:
                            demand(cursor + 2 <= trailer, 'Truncated reverse peer')
                            peer = _uint(vector, cursor)
                            cursor += 2
                        demand(peer < len(vectors), 'Reverse peer outside member')
                        reverse.append(((peer, target * 2), (block, at)))
                    else:
                        demand(False, 'Invalid node descriptor')
                demand(cursor == trailer, 'Node coverage mismatch')
                trailer = at - 2
            demand(trailer + 2 == group + 20, 'Group coverage mismatch')
            if not following:
                break
            group = following
        demand(nodes == _uint(vector, 50) and links == _uint(vector, 48), 'Vector count mismatch')
    result = {}
    for key, target in reverse:
        demand(key in forward and forward[key][1] == target[1], 'Descriptor reciprocity mismatch')
        demand(key not in result, 'Duplicate reverse descriptor')
        source = forward[key][0]
        result[key] = (points[source], points[target])
    demand(result.keys() == forward.keys(), 'Incomplete descriptor endpoints')
    return result


class AddressPositionReader:
    """Read addresses in one complete member and its known vector namespace.

    Supply runtime_vector_base from XAC-STRUKTUR, not from a guessed sequence.
    lookup accepts logical street IDs and a signed 32-bit house number. Positive
    values use the supported version-5 right-side HNR groups; zero/negative
    values select the first ZE association. Invalid/unsupported structures raise
    InvalidError; a supported lookup miss returns status -1 and zero outputs.
    """

    def __init__(self, member: bytes, *, runtime_vector_base: int):
        demand(type(runtime_vector_base) is int and 0 <= runtime_vector_base <= 65535,
               'Runtime vector base must be an explicit unsigned 16-bit value')
        self._base = runtime_vector_base
        frames, vectors, offsets = {}, [], []
        cursor = 0
        while cursor < len(member):
            demand(cursor + 20 <= len(member), 'Truncated member frame')
            size = _uint(member, cursor + 16, 4) + 20
            demand(size <= len(member) - cursor, 'Member frame outside input')
            name = member[cursor:cursor + 16].rstrip(b' \0')
            frame = member[cursor:cursor + size]
            if name == b'VEKTORBLOCK':
                demand(_uint(frame, 52) == (runtime_vector_base + len(vectors)) & 65535,
                       'Runtime vector base disagrees with vector identity')
                vectors.append(frame)
                offsets.append(cursor)
            else:
                demand(name not in frames, 'Duplicate member frame')
                frames[name] = (cursor, frame)
            cursor += size
        demand(vectors, 'Member has no vectors')
        self._roads = _endpoints(vectors)
        self._house = frames.get(b'HAUSNUMMERN', (0, None))[1]
        self._streets = {}
        self._names = 0
        if b'ZE-NAMEN' in frames:
            at, ze = frames[b'ZE-NAMEN']
            self._names = _uint(ze, 60, 4)
            demand(self._names == _uint(ze, 36, 4), 'Inconsistent ZE name counts')
            blocks = _name_blocks(ze)
            rows = NameDecoder.associations(ze[20:], at, offsets)['links']
            for row in rows:
                block = row['blockOrdinal']
                key = (block, row['linkOffset'] - offsets[block])
                demand(key in self._roads, 'ZE association does not reference a forward descriptor')
                name = row['nameID']
                if blocks[name]:
                    self._streets.setdefault(name, key)
            for name, key in self._streets.items():
                demand(blocks[name][0] == key[0], 'First name trailer block disagrees with associations')

    def lookup(self, street_ids: list[int], number: int) -> dict:
        demand(type(number) is int and -0x80000000 <= number <= 0x7fffffff,
               'House number must be a signed 32-bit integer')
        demand(isinstance(street_ids, (list, tuple)) and
               all(type(street) is int and 0 <= street <= 65535 for street in street_ids),
               'Street candidates must be logical unsigned 16-bit IDs')
        result = dict(status=-1, index=-1, requestedHouseNumber=number,
                      selection='house-number' if number > 0 else 'street-association',
                      reference=0, pointHex=bytes(12).hex(), group=None)
        key = None
        if number > 0:
            demand(self._house is not None, 'Member has no house-number frame')
            chosen = find_house_number_group(self._house, street_ids, number)
            if chosen['index'] >= 0:
                group = chosen['group']
                demand(group['links'], 'Selected house-number group has no references')
                ref = group['links'][0]
                key = (ref['block'], ref['wordIndex'] * 2)
                result.update(chosen)
        else:
            for index, street in enumerate(street_ids):
                if street in self._streets:
                    key = self._streets[street]
                    result.update(index=index, queriedStreetID=street)
                    break
        if key is not None:
            demand(key in self._roads, 'Address does not reference a forward descriptor')
            source, target = self._roads[key]
            point = _midpoint(target, source) if number > 0 else _midpoint(source, target)
            result.update(status=0, reference=(((self._base + key[0]) & 65535) << 16) | (key[1] & 32766),
                          pointHex=point.hex(), nativeX=_uint(point, 0, 4), nativeY=_uint(point, 4, 4),
                          nativeScale=_uint(point, 10), sourcePointHex=source.hex(), targetPointHex=target.hex())
        return result
