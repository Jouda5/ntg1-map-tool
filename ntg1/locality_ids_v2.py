"""Bounded ORTSNAMEN class/parent IDs; no text or section generation."""
from __future__ import annotations
from dataclasses import dataclass
from .core import demand

SENTINEL=0x3ffff


@dataclass(frozen=True)
class LocalityId:
    encoded_id: int
    class_code: int
    flags: int
    parent_ordinal: int
    one_hop_id: int
    catalog_word: int | None

    @property
    def one_hop_valid(self):
        return (self.one_hop_id&SENTINEL)!=SENTINEL


@dataclass(frozen=True)
class LocalityIdTable:
    group: int
    version: int
    profile_word: int
    records: tuple[LocalityId,...]


def read_locality_ids(frame: bytes,group: int) -> LocalityIdTable:
    """Read supplied group's class/parent rows and original one-hop ID policy.

    The group is explicit runtime input. The header profile word is retained;
    no filename/header-to-runtime-group initialization is inferred. Class codes
    are numeric. This reader neither decodes locality text nor generates a
    complete ORT member. A terminal parent remains a qualified sentinel ID.
    """
    demand(type(frame) is bytes and len(frame)>=104,'Complete locality frame required')
    demand(type(group) is int and 0<=group<=127,'Locality group must be 0 to 127')
    demand(frame[:16] in (b'ORTSNAMEN       ',b'GR ORTSNAMEN    '),'Unsupported locality frame kind')
    u=lambda at:int.from_bytes(frame[at:at+4],'big')
    demand(u(16)+20==len(frame),'Locality frame extent differs from stored size')
    version=int.from_bytes(frame[20:22],'big');demand(version in (2,3),'Unsupported locality version')
    count=u(60);demand(count<=SENTINEL,'Locality count exceeds encoded ordinal space')
    def region(offset_at,size_at,expected,padded=False):
        # padded: the size may be rounded up to 4 bytes with zeros (the catalogs of
        # odd length in ED722_1/2/5/6/8/11/13/14.ort: 2 * count + 2)
        start,size=u(offset_at),u(size_at)
        fits=size==expected or padded and size==expected+(-expected)%4 and not any(frame[start+expected:start+size])
        demand(start>=104 and fits and start<=len(frame) and size<=len(frame)-start,'Invalid locality row extent')
        return start,size
    demand(u(36)==count and u(72)==count,'Unsupported unequal locality word/parent counts')
    words=region(40,44,2*count);parents=region(76,80,3*count)
    catalog=None
    if version==3:
        demand((0<count and 0<u(92)<=127) or count==0 and u(92)<=127,'Unsupported locality catalog count')
        catalog=region(96,100,2*u(92),padded=True)
    regions=[words,parents]+([catalog] if catalog else [])
    for i,(a,n) in enumerate(regions):
        for b,m in regions[i+1:]:demand(n==0 or m==0 or a+n<=b or b+m<=a,'Overlapping locality row regions')
    result=[]
    for ordinal in range(count):
        high,flags=frame[words[0]+2*ordinal:words[0]+2*ordinal+2]
        catalog_word=None
        if catalog:
            demand(high<u(92),'Locality catalog ordinal outside table')
            catalog_word=int.from_bytes(frame[catalog[0]+2*high:catalog[0]+2*high+2],'big')
            code=catalog_word&255
        else:code=high&15
        at=parents[0]+3*ordinal;parent=int.from_bytes(frame[at:at+3],'big')&SENTINEL
        demand(parent<count or parent==SENTINEL,'Locality parent ordinal outside table')
        identity=(group<<18)|ordinal
        result.append(LocalityId(identity,code,flags,parent,(group<<18)|parent if flags&32 else identity,catalog_word))
    return LocalityIdTable(group,version,int.from_bytes(frame[22:24],'big'),tuple(result))
