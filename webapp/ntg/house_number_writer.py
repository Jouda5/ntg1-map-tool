"""Generate indexed version-5 numeric addresses for emitted street/road identities."""
from dataclasses import dataclass
from struct import pack

from .core import Section, demand
from .house_numeric_codec import NumberRange, encode_group
from .names import NameDecoder
from .street_associations import StreetBlock, _vector_layout


@dataclass(frozen=True)
class AddressRange:
    left: NumberRange | None
    right: NumberRange | None
    roads: tuple[tuple[str, str], ...]
    derive_right: bool = False


@dataclass(frozen=True)
class AddressStreet:
    id: str
    groups: tuple[AddressRange, ...] = ()
    alias_of: str | None = None


def _alias(distance):
    digits = [distance & 127]
    while distance >= 128:
        distance >>= 7
        digits.append(128 | (distance & 127))
    return b'\0' + bytes(reversed(digits))


def encode_house_numbers(names, blocks, street_frame, addresses, *, entry_word):
    """Write HNR from current ordered name IDs and actual named road descriptors.

    Missing address rows are empty index slots. Group order controls numeric
    precedence. Alias identities resolve to earlier populated rows and retain
    ownership of every canonical reference. Left/right are supplied reader
    slots. The signed entry gate at +36 remains explicitly supplied.
    """
    names, blocks, addresses = tuple(names), tuple(blocks), tuple(addresses)
    demand(len(names) <= 65536 and all(type(n) is str and n for n in names)
           and len(set(names)) == len(names), 'Unique ordered HNR name identities required')
    demand(type(entry_word) is int and 0 <= entry_word <= 0x7fffffff
           and (not addresses or entry_word > 0), 'Populated HNR requires a supplied positive signed entry word')
    demand(type(street_frame) is bytes and len(street_frame) >= 100
           and street_frame[:16] == b'ZE-NAMEN        '
           and int.from_bytes(street_frame[16:20], 'big')+20 == len(street_frame)
           and int.from_bytes(street_frame[36:40], 'big') == len(names), 'Complete matching ZE name table required')
    ids = {name: index for index, name in enumerate(names)}
    NameDecoder.decode_all(street_frame[20:], Section('ZE-NAMEN', 0, len(street_frame), 2, 0))
    offsets, roads, physical, block_ids = [], {}, {}, set()
    end = 0
    for ordinal, block in enumerate(blocks):
        demand(type(block) is StreetBlock and type(block.id) is str and block.id and block.id not in block_ids
               and type(block.section_offset) is int and end <= block.section_offset <= 0xffffffff
               and block.section_offset % 4 == 0, 'Unique ordered nonoverlapping address blocks required')
        _vector_layout(block.vector)
        block_ids.add(block.id)
        offsets.append(block.section_offset)
        end = block.section_offset+len(block.vector.vector)
        demand(end <= 0x100000000, 'Address block exceeds member addressing')
        for road, offset in block.vector.forward_offsets.items():
            key = block.id, road
            roads[key] = ordinal, offset//2
            physical[ordinal, block.section_offset+offset] = key
    ownership = {road: set() for road in roads}
    for row in NameDecoder.associations(street_frame[20:], 0, offsets)['links']:
        key = row['blockOrdinal'], row['linkOffset']
        demand(key in physical, 'ZE association misses a real forward descriptor')
        ownership[physical[key]].add(row['nameID'])
    supplied = {}
    for row in addresses:
        demand(type(row) is AddressStreet and type(row.id) is str and row.id in ids and row.id not in supplied
               and type(row.groups) is tuple and bool(row.groups) != (row.alias_of is not None),
               'One numeric or alias row per addressed street required')
        supplied[row.id] = row
    index, body, references = [0], bytearray(), {}
    for ordinal, name in enumerate(names):
        row = supplied.get(name)
        if row is not None and row.alias_of is not None:
            target = row.alias_of
            demand(type(target) is str and target in references, 'HNR alias target must be an earlier populated street')
            refs = references[target]
            demand(all(ordinal in ownership[road] for road in refs), 'Alias must own all canonical road references')
            body += _alias(ordinal-1-ids[target])
            references[name] = refs
        elif row is not None:
            refs = set()
            for group in row.groups:
                demand(type(group) is AddressRange and type(group.roads) is tuple and group.roads
                       and type(group.derive_right) is bool, 'Explicit ordered numeric group and references required')
                chain = []
                for road in group.roads:
                    demand(type(road) is tuple and len(road) == 2 and all(type(s) is str for s in road)
                           and road in roads and ordinal in ownership[road], 'Address road must carry this serialized street ID')
                    chain.append(roads[road]); refs.add(road)
                body += encode_group(group.left, group.right, chain, derive_right=group.derive_right)
            references[name] = refs
        demand(len(body) <= 0xffffff, 'HNR payload exceeds its u24 index')
        index.append(len(body))
    table = b''.join(offset.to_bytes(3, 'big') for offset in index)
    payload = (48+len(table)+3)&~3
    size = (payload+len(body)+3)&~3
    header = b'HAUSNUMMERN     '+pack('>IHH6I', size-20, 5, 0, len(index), 48, len(table), entry_word, payload, len(body))
    return header+table+bytes(payload-48-len(table))+body+bytes(size-payload-len(body))
