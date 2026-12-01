"""Load a bounded address reader from a verified ISO and its own L1 table."""
from __future__ import annotations

from .address_position_numeric import NumericAddressPositionReader as AddressPositionReader
from .core import demand


class DiscAddressReader:
    def __init__(self, disc, item):
        demand(disc.content_is_verified, 'Address lookup requires a fully verified ISO')
        demand(item.kind == 'xac' and item.name.endswith('_1.xac'),
               'Address lookup currently supports detailed (_1.xac) members')
        demand(item.size >= 100 and disc.missing(item.offset, item.size) == 0,
               'Address member is truncated or has unresolved bytes')
        member = disc.read(item.offset, item.size)
        demand(member[:16].rstrip(b' \0') == b'XAC HEADER'
               and int.from_bytes(member[20:22], 'big') == 9, 'Unsupported XAC header')
        section = int.from_bytes(member[76:78], 'big')
        globals_ = [m for m in disc.members if m.name == 'ED722.xah']
        demand(len(globals_) == 1, 'Expected one ED722 global member')
        global_item = globals_[0]
        tables = [s for s in disc.inspect(global_item).sections if s.name == 'XAC-STRUKTUR L1']
        demand(len(tables) == 1 and tables[0].missing == 0, 'Expected one intact L1 vector table')
        table = tables[0]
        demand(table.size >= 24 and (table.size - 24) % 44 == 0, 'Unsupported L1 table record layout')
        demand(section < (table.size - 24) // 44, 'Member section absent from L1 table')
        start = global_item.offset + table.offset
        header = disc.read(start, 24)
        demand(header[:16].rstrip(b' \0') == b'XAC-STRUKTUR L1'
               and int.from_bytes(header[16:20], 'big') + 20 == table.size,
               'L1 table frame mismatch')
        pair_at = 24 + 44 * section + 16
        pair = disc.read(start + pair_at, 4)
        count, base = int.from_bytes(pair[:2], 'big'), int.from_bytes(pair[2:], 'big')
        frames = [s for s in disc.inspect(item).sections if s.name == 'VEKTORBLOCK']
        demand(count == len(frames) and count > 0, 'L1 vector count disagrees with member')
        self.reader = AddressPositionReader(member, runtime_vector_base=base)
        self.frames, self.base = frames, base
        self.provenance = dict(member=item.name, section=section, runtimeVectorBase=base,
                               vectorCount=count, table='XAC-STRUKTUR L1',
                               tablePairISOOffset=start + pair_at)

    def lookup(self, street_ids: list[int], number: int) -> dict:
        result = self.reader.lookup(street_ids, number)
        result['provenance'] = dict(self.provenance)
        if result['status'] == 0:
            ordinal = ((result['reference'] >> 16) - self.base) & 65535
            demand(ordinal < len(self.frames), 'Selected vector outside member')
            result['roadRecordOffset'] = self.frames[ordinal].offset + (result['reference'] & 32766)
            # Existing map viewers use signed native coordinate values.
            result['mapPoint'] = {axis: value if value < 0x80000000 else value - 0x100000000
                                  for axis, value in (('x', result['nativeX']), ('y', result['nativeY']))}
        return result
