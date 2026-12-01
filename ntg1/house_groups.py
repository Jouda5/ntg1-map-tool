"""Version5 right-side group iteration and first matching street candidate.

The original caller/iterator evidence is in docs/REA-HOUSE-GROUP-LOOKUP.md.
This additive API leaves historical viewer/writer dependencies unchanged.
"""
from __future__ import annotations

from .core import demand
from .house_lookup import _canonical
from .housenumbers import AddressGroup, HouseNumberDecoder


def read_house_number_groups(frame: bytes, street_id: int) -> dict:
    """Read supported positive right single/run/step2 groups for one street.

    Chains may continue with relative references between groups. The first
    reference in the canonical record must be absolute. Unsupported/malformed
    input raises InvalidError as a host profile boundary.
    """
    demand(frame[:16] == b'HAUSNUMMERN'.ljust(16,b' '), 'Not a house-number frame')
    header = HouseNumberDecoder._header(frame)
    demand(int.from_bytes(frame[16:20],'big') + 20 == len(frame), 'House-number frame length mismatch')
    demand(header['count'] >= 1 and header['table_offset'] >= 48
           and header['table_offset'] + header['table_size'] <= header['payload_offset'],
           'House-number index overlaps header or payload')
    table = header['table_offset']
    demand(frame[table:table+3] == b'\0\0\0', 'House-number index must begin at zero')
    records = HouseNumberDecoder._records(frame,header)
    demand(type(street_id) is int and 0 <= street_id < len(records), 'House-number street ID outside index')
    result = dict(status=-1,queriedStreetID=street_id,canonicalStreetID=street_id,aliases=[],groups=[])
    if not 0 < header['entries'] < 0x80000000:
        return result
    target,aliases = _canonical(records,street_id)
    result.update(canonicalStreetID=target,aliases=aliases)
    record = records[target]
    if not record:
        return result
    start = header['payload_offset'] + int.from_bytes(frame[table+3*target:table+3*target+3],'big')
    block,index,position,groups = None,None,0,[]
    for flags,left,right,chain in HouseNumberDecoder._groups(record):
        demand(flags in (0x10,0x20,0x30), 'Unsupported house-number side profile')
        demand(right.first >= 1 and right.last >= 1, 'Unsupported zero address endpoint')
        demand(flags != 0x30 or (right.last-right.first)%2 == 0, 'Unsupported mixed-parity step2 endpoints')
        numeric_bytes = 2 if flags == 0x10 else 3
        refs = []
        for item in chain:
            if len(item) == 3:
                demand(item[2] < 128, 'Unsupported extended absolute block')
                index = ((item[0]&63)<<8)|item[1]
                block = item[2]
            else:
                demand(index is not None, 'First group requires an absolute reference')
                delta = (((item[0]&31)<<8)|item[1])-4096 if len(item)==2 else (item[0]&31)-16
                index = (index+delta)&0x7FFF
            refs.append((block,index))
        end = position + numeric_bytes + sum(map(len,chain))
        row = AddressGroup(flags,left,right,refs).to_json()
        row.update(groupIndex=len(groups),frameOffset=start+position,frameEnd=start+end)
        groups.append(row)
        position = end
    demand(position == len(record), 'House-number groups do not consume complete record')
    result.update(status=0,groups=groups)
    return result


def find_house_number_group(frame: bytes, street_ids: list[int], number: int) -> dict:
    """Find the first matching group in the first matching logical street.

    The list order determines precedence, matching the original caller. Each
    candidate is a logical ID in this one frame's namespace. This returns all
    of the selected group's road references, without selecting an address point.
    """
    demand(type(number) is int and 0 <= number <= 0x7FFFFFFF,
           'House-number query must be a nonnegative signed integer')
    for index,street in enumerate(street_ids):
        result = read_house_number_groups(frame,street)
        for group in result['groups']:
            side = group['right']
            if min(side['first'],side['last']) <= number <= max(side['first'],side['last']) and (number-side['first'])%side['step']==0:
                return dict(index=index,requestedHouseNumber=number,queriedStreetID=street,
                            canonicalStreetID=result['canonicalStreetID'],aliases=result['aliases'],group=group)
    return dict(index=-1,requestedHouseNumber=number,group=None)
