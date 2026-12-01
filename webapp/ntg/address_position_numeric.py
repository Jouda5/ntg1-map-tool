"""Address positions using the corrected numeric reader and established geometry.

Unknown vector registration outside this member is an explicit host boundary.
Only an independently supplied known-missing block may be skipped in a chain.
"""
from __future__ import annotations
from .address_position import AddressPositionReader,_uint,_midpoint
from .house_numeric_reader import read_numeric_groups
from .core import demand


class NumericAddressPositionReader(AddressPositionReader):
    def __init__(self, member: bytes, *, runtime_vector_base: int, known_missing_blocks=()):
        super().__init__(member,runtime_vector_base=runtime_vector_base)
        self._vector_offsets=[];cursor=0
        while cursor<len(member):
            size=_uint(member,cursor+16,4)+20
            if member[cursor:cursor+16].rstrip(b' \0')==b'VEKTORBLOCK':self._vector_offsets.append(cursor)
            cursor+=size
        self._missing=set(known_missing_blocks)
        demand(all(type(b) is int and len(self._vector_offsets)<=b<=32767 for b in self._missing),
               'Known-missing block must be outside the supplied member vector interval')

    def lookup(self, street_ids: list[int], number: int) -> dict:
        demand(type(number) is int and -0x80000000<=number<=0x7fffffff, 'House number must be a signed 32-bit integer')
        demand(isinstance(street_ids,(list,tuple)) and all(type(s) is int and 0<=s<=65535 for s in street_ids),
               'Street candidates must be logical unsigned 16-bit IDs')
        if number<=0:return super().lookup(street_ids,number)
        demand(self._house is not None, 'Member has no house-number frame')
        result=dict(status=-1,index=-1,requestedHouseNumber=number,selection='house-number',
                    reference=0,pointHex=bytes(12).hex(),group=None)
        for index,street in enumerate(street_ids):
            parsed=read_numeric_groups(self._house,street)
            for group in parsed['groups']:
                matches=any(s['first'] is not None and min(s['first'],s['last'])<=number<=max(s['first'],s['last'])
                            and (number-s['first'])%s['step']==0 for s in (group['left'],group['right']))
                if not matches:continue
                key=None
                for ref in group['links']:
                    block=ref['block']
                    if block<len(self._vector_offsets):
                        key=(block,(2*ref['wordIndex'])&32766);break
                    demand(block in self._missing, 'Address references a vector outside the loaded member; registration is unknown')
                demand(key is not None, 'Selected address chain has no available registered vector')
                demand(key in self._roads, 'Address does not reference a forward descriptor')
                source,target=self._roads[key];point=_midpoint(target,source)
                result.update(status=0,index=index,queriedStreetID=street,canonicalStreetID=parsed['canonicalStreetID'],
                    aliases=parsed['aliases'],group=group,groupIndex=group['groupIndex'],
                    reference=(((self._base+key[0])&65535)<<16)|key[1],pointHex=point.hex(),
                    sourcePointHex=source.hex(),targetPointHex=target.hex(),nativeX=_uint(point,0,4),nativeY=_uint(point,4,4),
                    nativeScale=_uint(point,10),roadRecordOffset=self._vector_offsets[key[0]]+key[1])
                return result
        return result
