"""Version-5 numeric address groups, independently checked against firmware.

Controls are preserved as raw values. This reader assigns neither physical
road sides nor locality/postcode relationships, and does not infer counts.
"""
from __future__ import annotations

from .core import demand


class _Cursor:
    def __init__(self, data, start, end):
        self.data,self.position,self.end=data,start,end

    def integer(self, width=1):
        demand(0<width<=4 and self.position+width<=self.end, 'Truncated house-number field')
        value=int.from_bytes(self.data[self.position:self.position+width], 'big')
        self.position+=width
        return value

    def wide(self):
        value=self.integer()
        for _ in range(4):
            byte=self.integer();value=(value<<7)|(byte&127)
            demand(value<=0x7fffffff, 'House number exceeds positive signed integer domain')
            if byte<128:return value
        demand(False, 'Unsupported overlong house number')

    def side(self, nibble, left=None):
        if not nibble:return dict(flags=0,classification=0,first=None,last=None,step=1)
        step=2 if nibble in (3,7,9,11,13,15) else 1
        if nibble==1:first=last=self.integer()
        elif nibble in (2,3):first,last=self.integer(),self.integer()
        elif nibble==5:first=last=self.wide()
        elif nibble in (6,7):first,last=self.integer(2),self.integer(2)
        elif nibble in (8,9):
            head,tail=self.integer(),self.integer()
            first=((head&3)<<8)|tail;last=first+((head>>2)-32)*step
        elif nibble in (10,11):
            first=self.integer(2);last=first+(self.integer()-128)*step
        elif nibble in (12,13):
            demand(left is not None and left['first'] is not None, 'Derived range requires a left numeric side')
            byte=self.integer();first=left['first']+(byte>>4)-8;last=left['last']+(byte&15)-8
        elif nibble in (14,15):first,last=self.wide()+65536,self.wide()+65536
        else:
            demand(False, 'Unsupported house-number descriptor')
        demand(1<=first<=0x7fffffff and 1<=last<=0x7fffffff, 'Unsupported nonpositive or overflowing range')
        demand((last-first)%step==0, 'Unsupported mixed-parity range')
        return dict(flags=nibble,classification=5 if first==last else nibble,first=first,last=last,step=step)


def read_sides(record: bytes, at: int) -> tuple:
    """The group whose flags byte is at ``at`` in a street's record: its left and its right side,
    where the left one's bytes end, and where the right one's do and the chain of links starts."""
    cursor = _Cursor(record, at + 1, len(record))
    left = cursor.side(record[at] & 15)
    middle = cursor.position
    right = cursor.side(record[at] >> 4, left)
    return left, right, middle, cursor.position


def read_numeric_groups(frame: bytes, street_id: int) -> dict:
    """Read one indexed street, resolving backward aliases and reference carry.

Frame-relative byte offsets identify group/chain boundaries. Links use local
block and word index, before runtime-base addition or road-existence checks.
Unknown low-4 controls are exposed without assigning display semantics.
"""
    demand(isinstance(frame,bytes) and len(frame)>=48, 'Complete house-number frame required')
    def u(at,n=4):return int.from_bytes(frame[at:at+n],'big')
    demand(frame[:16]==b'HAUSNUMMERN'.ljust(16,b' ') and u(16)+20==len(frame), 'House-number frame mismatch')
    demand(u(20,2)==5, 'Numeric reader supports version 5')
    count,table,table_size,entries,payload,size=(u(at) for at in (24,28,32,36,40,44))
    demand(count>=1 and table>=48 and table_size==3*count and table+table_size<=payload
           and payload+size<=len(frame), 'Invalid house-number index or payload bounds')
    offsets=[u(table+3*i,3) for i in range(count)]
    demand(offsets[0]==0 and offsets[-1]==size and all(a<=b for a,b in zip(offsets,offsets[1:])), 'Invalid house-number index coverage')
    demand(type(street_id) is int and 0<=street_id<count-1, 'Street ID outside house-number index')
    result=dict(status=-1,queriedStreetID=street_id,canonicalStreetID=street_id,aliases=[],groups=[],controls=[],terminalControl=0)
    if not 0<entries<0x80000000:return result
    canonical=street_id
    while offsets[canonical]<offsets[canonical+1] and frame[payload+offsets[canonical]]==0:
        c=_Cursor(frame,payload+offsets[canonical]+1,payload+offsets[canonical+1]);distance=0
        while True:
            byte=c.integer();distance=(distance<<7)|(byte&127)
            demand(distance<=0xffffffff, 'House-number alias overflows uint32')
            if byte<128:break
        demand(c.position==c.end, 'House-number alias has trailing bytes')
        target=canonical-1-distance
        demand(0<=target<canonical, 'House-number alias outside earlier streets')
        result['aliases'].append(dict(streetID=canonical,targetStreetID=target,distance=distance));canonical=target
    result['canonicalStreetID']=canonical
    cursor=_Cursor(frame,payload+offsets[canonical],payload+offsets[canonical+1])
    block=word=None;control=0
    while cursor.position<cursor.end:
        start=cursor.position;flag=cursor.integer();low,high=flag&15,flag>>4
        demand(flag!=0, 'Unsupported zero flag within numeric stream')
        if low==4:
            control=high;result['controls'].append(dict(frameOffset=start,value=control));continue
        demand(low not in (12,13), 'Derived descriptors are supported only on the right')
        left=cursor.side(low);right=cursor.side(high,left)
        chain_start=cursor.position;links=[]
        while True:
            head=cursor.integer()
            if head&64:
                word=((head&63)<<8)|cursor.integer();upper=cursor.integer()
                block=((upper&127)<<8)|cursor.integer() if upper&128 else upper
            else:
                demand(block is not None, 'First house-number reference must be absolute')
                delta=(((head&31)<<8)|cursor.integer())-4096 if head&32 else (head&31)-16
                word=(word+delta)&0x7fff
            links.append(dict(block=block,wordIndex=word))
            if not head&128:break
        result['groups'].append(dict(groupIndex=len(result['groups']),frameOffset=start,frameEnd=cursor.position,
            flags=flag,control=control,left=left,right=right,chainOffset=chain_start,links=links))
    result['terminalControl']=control
    result['status']=0 if result['groups'] else -1
    return result


def find_numeric_group(frame: bytes, street_ids: list[int], number: int) -> dict:
    """First group in candidate order matching either numeric slot; no position."""
    demand(type(number) is int and 0<=number<=0x7fffffff, 'House-number query outside signed nonnegative domain')
    for index,street in enumerate(street_ids):
        result=read_numeric_groups(frame,street)
        for group in result['groups']:
            if any(side['first'] is not None and min(side['first'],side['last'])<=number<=max(side['first'],side['last'])
                   and (number-side['first'])%side['step']==0 for side in (group['left'],group['right'])):
                return dict(index=index,queriedStreetID=street,canonicalStreetID=result['canonicalStreetID'],group=group)
    return dict(index=-1,group=None)
