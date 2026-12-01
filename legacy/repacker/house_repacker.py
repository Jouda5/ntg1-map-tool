"""Source-preserving HAUSNUMMERN inverse; no new address generation.

Widths, record order and placement are source choices. Exact 00 00 records are
unassigned opaque controls, not validated links: they invalidate chain state.
"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from ntg1.core import Section
from ntg1.housenumbers import HouseNumberDecoder


def require(ok, message):
    if not ok:
        raise ValueError(message)


@dataclass(frozen=True)
class HouseReference:
    block: int
    word: int
    width: int
    previous: tuple | None
    more: bool

    def encode(self):
        require(0 <= self.block <= 255 and 0 <= self.word <= 0x3fff,
                'House reference outside representable address range')
        if self.width == 3:
            value = bytes((0x40 | (self.word >> 8), self.word & 255, self.block))
        else:
            require(self.width in (1, 2) and self.previous is not None and
                    self.previous[0] == self.block, 'House relative reference without safe base')
            delta = self.word - self.previous[1]
            bias = 16 if self.width == 1 else 4096
            require(-bias <= delta < bias, 'House delta exceeds retained width')
            packed = delta + bias
            value = (bytes((packed,)) if self.width == 1 else
                     bytes((0x20 | (packed >> 8), packed & 255)))
        return bytes((value[0] | (0x80 if self.more else 0),)) + value[1:]


@dataclass(frozen=True)
class HouseSide:
    nibble: int
    first: int
    last: int

    def encode(self):
        n, a, b = self.nibble, self.first, self.last
        if n in (1, 5, 9):
            require(a == b, 'House single has unequal endpoints')
            return a.to_bytes(2 if n == 5 else 1, 'big')
        if n in (2, 3):
            return bytes((a, b))
        if n in (10, 11):
            step = 1 if n == 10 else 2
            require((b-a) % step == 0 and -128 <= (b-a)//step <= 127,
                    'House wide range step/count outside retained form')
            return a.to_bytes(2, 'big') + bytes(((b-a)//step + 128,))
        require(12 <= n <= 15 and -8 <= a <= 7 and -8 <= b <= 7,
                'House derived-side shift bounds')
        return bytes(((a+8)*16 + b+8,))


WIDTHS = (0, 1, 2, 2, 0, 2, 4, 4, 2, 2, 3, 3, 1, 1, 1, 1)


def parse_house(payload, section_offset, name_count, vectors, associations, Part):
    """Return parts/stats; offsets in parts exclude the 20-byte section frame."""
    def num(at, width=4):
        require(0 <= at and at+width <= len(payload), 'House header/index truncated')
        return int.from_bytes(payload[at:at+width], 'big')

    require(len(payload) >= 28 and num(0, 2) == 5, 'Unsupported house header')
    count, table, table_size = num(4), num(8)-20, num(12)
    start, size = num(20)-20, num(24)
    require(count == name_count+1 and table_size == 3*count, 'House street/index count mismatch')
    require(28 <= table and table+table_size <= start and start+size <= len(payload),
            'House regions overlap or exceed section')
    bounds = [num(table+3*i, 3) for i in range(count)]
    require(bounds[0] == 0 and bounds[-1] == size and
            all(a <= b for a, b in zip(bounds, bounds[1:])), 'House index bounds/order')
    parts = [Part(0, 'house version', 'uint', 5, 2)]
    stats = dict(records=name_count, nonempty_records=0, groups=0, references=0,
                 absolute_references=0, short_deltas=0, long_deltas=0,
                 unresolved_records=[], unresolved_side_bytes=0, side_forms={},
                 address_entry_count=num(16), index_bytes=table_size, record_bytes=size)
    side_forms = Counter()
    previous = None
    parsed_chains = {}
    encoded_lengths = []
    for name_id, (lo, hi) in enumerate(zip(bounds, bounds[1:])):
        begin, end = start+lo, start+hi
        if begin == end:
            encoded_lengths.append(0)
            continue
        stats['nonempty_records'] += 1
        if payload[begin:end] == b'\0\0':
            parts.append(Part(begin, 'house unresolved zero record', 'opaque', payload[begin:end]))
            stats['unresolved_records'].append(name_id)
            previous = None
            encoded_lengths.append(2)
            continue
        p, record_parts, chains = begin, [], []
        while p < end:
            flags = payload[p]
            record_parts.append(Part(p, 'house side flags', 'uint', flags, 1));p += 1
            for nibble in (flags & 15, flags >> 4):
                width = WIDTHS[nibble]
                require(p+width <= end, 'House side truncated')
                data = payload[p:p+width]
                side_forms[str(nibble)] += 1
                if nibble in (6, 7, 8):
                    record_parts.append(Part(p, 'house unresolved side bytes', 'opaque', data))
                    stats['unresolved_side_bytes'] += width
                elif width:
                    at = p
                    if nibble == 9:
                        record_parts.append(Part(p, 'house unresolved side modifier', 'opaque', data[:1]))
                        stats['unresolved_side_bytes'] += 1
                        at += 1;data = data[1:]
                    if nibble in (1, 5, 9):
                        a = b = int.from_bytes(data, 'big')
                    elif nibble in (2, 3):
                        a, b = data
                    elif nibble in (10, 11):
                        a = int.from_bytes(data[:2], 'big')
                        b = a + (data[2]-128)*(1 if nibble == 10 else 2)
                    else:
                        a, b = (data[0] >> 4)-8, (data[0] & 15)-8
                    record_parts.append(Part(at, 'house side values', 'house_side', HouseSide(nibble, a, b)))
                p += width
            chain = []
            while True:
                require(p < end, 'House reference chain truncated')
                head = payload[p]
                width = (1, 2, 3, 3)[(head >> 5) & 3]
                require(p+width <= end, 'House reference truncated')
                if width == 3:
                    target = (payload[p+2], ((head & 63) << 8) | payload[p+1])
                else:
                    require(previous is not None, 'House relative reference without safe base')
                    delta = (head & 31)-16 if width == 1 else ((head & 31)*256 + payload[p+1])-4096
                    target = (previous[0], previous[1]+delta)
                block, word = target
                require(0 <= block < len(vectors) and 2*word in vectors[block].forwards,
                        'House reference misses exact forward descriptor')
                require(name_id in associations.get((block, 2*word), set()),
                        'House reference does not carry its street ID')
                ref = HouseReference(block, word, width, previous, bool(head & 128))
                record_parts.append(Part(p, 'house link reference', 'house_reference', ref))
                previous = target;chain.append(target);p += width
                stats['references'] += 1
                stats[{1:'short_deltas', 2:'long_deltas', 3:'absolute_references'}[width]] += 1
                if not ref.more:
                    break
            stats['groups'] += 1
            chains.append(chain)
        require(p == end, 'House record consumption')
        parts.extend(record_parts)
        encoded_lengths.append(sum(len(part.encode()) for part in record_parts))
        parsed_chains[name_id] = chains
    # Recreate every index entry from the serialized record sizes, including empty
    # and explicitly opaque records. Physical gaps and placement remain preserved.
    cursor = 0
    for i, length in enumerate([*encoded_lengths, 0]):
        parts.append(Part(table+3*i, 'house derived record offset', 'uint', cursor, 3))
        cursor += length
    require(cursor == size, 'House encoded record size mismatch')
    for at, label, value in [(4, 'house derived index count', len(encoded_lengths)+1),
                             (8, 'house section-relative index offset', table+20),
                             (12, 'house derived index size', 3*(len(encoded_lengths)+1)),
                             (20, 'house section-relative payload offset', table+table_size+(start-table-table_size)+20),
                             (24, 'house derived payload size', cursor)]:
        parts.append(Part(at, label, 'uint', value, 4))
    # Production reader is a separate cross-check. Its unresolved zero-record
    # pseudo-links are deliberately excluded and never used to restore our state.
    decoded = HouseNumberDecoder.decode(b'\0'*20 + payload,
                                       Section('HAUSNUMMERN', section_offset, len(payload)+20, 5, 0))
    require(not decoded['unparsed'], 'Production house reader rejected a record')
    for name_id, chains in parsed_chains.items():
        require(chains == [g.chain for g in decoded['streets'][name_id]], 'House reader chain mismatch')
    stats['side_forms'] = dict(sorted(side_forms.items(), key=lambda kv:int(kv[0])))
    return parts, stats
