"""Source-preserving ZE-NAMEN inverse; no dictionary, sorting or key generation."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass


def require(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class TextOp:
    kind: str
    value: object = None

    def encode(self):
        if self.kind == 'token':
            require(0 <= self.value < 250, 'Name token index')
            return bytes([self.value + 6])
        if self.kind == 'literal':
            require(0 <= self.value <= 255, 'Name literal byte')
            return bytes([1, self.value])
        if self.kind == 'run':
            require(isinstance(self.value, bytes) and len(self.value) <= 255, 'Name literal-run length')
            return bytes([3, len(self.value)]) + self.value
        require(self.kind == 'end' and self.value is None, 'Name operation kind')
        return b'\x02'


@dataclass(frozen=True)
class NameRecord:
    reuse: int
    area: int
    b5: bool
    operations: tuple[TextOp, ...]
    tag: int | None = None
    trailer: int | None = None
    trailer_width: int = 0

    def word(self):
        require(0 <= self.reuse <= 31 and 0 <= self.area <= 255, 'Name word field range')
        return (self.area << 8) | (int(self.b5) << 5) | self.reuse | (0x40 if self.tag is not None else 0) | (0x80 if self.trailer is not None else 0)

    def encode(self):
        out = b''.join(op.encode() for op in self.operations)
        if self.tag is not None:
            require(0 <= self.tag <= 65535, 'Name tag range')
            out += self.tag.to_bytes(2, 'big')
        if self.trailer is None:
            require(self.trailer_width == 0, 'Absent name trailer has width')
        else:
            require(self.trailer_width > 0 and 0 <= self.trailer < 1 << (7 * self.trailer_width), 'Name trailer width/value')
            out += bytes(((self.trailer >> (7 * i)) & 127) | (128 if i + 1 < self.trailer_width else 0)
                         for i in range(self.trailer_width))
        return out

    def expand(self, previous, dictionary):
        require(self.reuse <= len(previous), 'Name prefix exceeds previous text')
        name = previous[:self.reuse]
        for op in self.operations:
            require(not name.endswith(b'\x02'), 'Name operation after terminator')
            op.encode()  # Validate operand bounds before indexing.
            if op.kind == 'token':
                name += dictionary[op.value]
            elif op.kind == 'literal':
                name += bytes([op.value])
            elif op.kind == 'run':
                name += op.value
            else:
                name += b'\x02'
        require(name.endswith(b'\x02'), 'Missing name terminator')
        return name


@dataclass(frozen=True)
class NameWords:
    records: tuple[NameRecord, ...]

    def encode(self):
        return b''.join(r.word().to_bytes(2, 'big') for r in self.records)


@dataclass(frozen=True)
class NameStream:
    records: tuple[NameRecord, ...]

    def encode(self):
        return b''.join(r.encode() for r in self.records)


def parse_names(words, dictionary_raw, stream):
    require(len(words) % 2 == 0 and len(dictionary_raw) == 2500, 'Name table/dictionary size')
    dictionary = []
    for at in range(0, 2500, 10):
        token = bytearray()
        for value in dictionary_raw[at:at + 10]:
            if value == 0:
                break
            token.append(value)
            if value == 2:
                break
        dictionary.append(bytes(token))
    p, previous, records, decoded = 0, b'', [], []
    stats = Counter(names=len(words) // 2, word_bytes=len(words), stream_bytes=len(stream),
                    prefix_names=0, zero_text_names=0, zero_byte_names=0, b5_names=0,
                    tags=0, trailers=0, nonminimal_trailers=0, token_ops=0, literal_ops=0, run_ops=0, end_ops=0)

    def take(size):
        nonlocal p
        require(p + size <= len(stream), 'Truncated name stream')
        data = stream[p:p + size]
        p += size
        return data

    for at in range(0, len(words), 2):
        word = int.from_bytes(words[at:at + 2], 'big')
        reuse, start, operations = word & 31, p, []
        require(reuse <= len(previous), 'Name prefix exceeds previous text')
        name = previous[:reuse]
        while not name.endswith(b'\x02'):
            code = take(1)[0]
            if code >= 6:
                op = TextOp('token', code - 6)
                name += dictionary[code - 6]
            elif code == 1:
                value = take(1)[0]
                op = TextOp('literal', value)
                name += bytes([value])
            elif code == 3:
                value = take(take(1)[0])
                op = TextOp('run', value)
                name += value
            else:
                require(code == 2, 'Reserved name control')
                op = TextOp('end')
                name += b'\x02'
            operations.append(op)
            stats[op.kind + '_ops'] += 1
        tag = int.from_bytes(take(2), 'big') if word & 0x40 else None
        trailer, width = None, 0
        if word & 0x80:
            trailer = 0
            while True:
                byte = take(1)[0]
                trailer |= (byte & 127) << (7 * width)
                width += 1
                if byte < 128:
                    break
        record = NameRecord(reuse, word >> 8, bool(word & 32), tuple(operations), tag, trailer, width)
        require(record.expand(previous, dictionary) == name and record.encode() == stream[start:p], 'Name inverse mismatch')
        records.append(record)
        decoded.append(dict(nameID=at // 2, text=name[:-1].decode('latin-1'), byteStart=start,
                            reuse=reuse, area=word >> 8, tag=tag, trailer=trailer, reliable=True))
        previous = name
        stats['prefix_names'] += reuse > 0
        stats['zero_text_names'] += not operations
        stats['zero_byte_names'] += start == p
        stats['b5_names'] += record.b5
        stats['tags'] += tag is not None
        stats['trailers'] += trailer is not None
        stats['nonminimal_trailers'] += trailer is not None and width > max(1, (trailer.bit_length() + 6) // 7)
    require(p == len(stream), 'Unconsumed name stream')
    words_model, stream_model = NameWords(tuple(records)), NameStream(tuple(records))
    require(words_model.encode() == words and stream_model.encode() == stream, 'Name table inverse mismatch')
    return words_model, stream_model, decoded, dict(stats)
