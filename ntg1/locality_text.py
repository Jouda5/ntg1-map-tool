"""Version-3 global locality text and IDs for the original runtime profile 1."""
from __future__ import annotations
from dataclasses import dataclass
from .core import demand
from .locality_ids_v2 import LocalityId,read_locality_ids


@dataclass(frozen=True)
class LocalityName:
    identity: LocalityId
    text: str
    raw_text: bytes
    stream_start: int
    stream_end: int
    tag_bytes: bytes | None
    trailer_words: tuple[int,...]

    @property
    def public_buffer(self) -> bytes:
        text=self.raw_text.split(b'\0',1)[0][:223]
        return text+bytes(224-len(text))


@dataclass(frozen=True)
class LocalityTextTable:
    group: int
    profile_word: int
    records: tuple[LocalityName,...]
    anchor_keys: tuple[bytes,...]
    dictionary_extra: bytes


def read_locality_text(frame: bytes,group: int,runtime_profile: int=1) -> LocalityTextTable:
    """Read text, classes and one-hop IDs without generating section metadata.

    Tag-0 trailers use BE16 continuation words. Profile zero does not consume
    those words in the original fast reader and is refused for this format.
    Dictionary-region bytes beyond the 250 ten-byte entries remain opaque.
    """
    demand(type(runtime_profile) is int and runtime_profile==1,'Locality text requires runtime profile 1')
    ids=read_locality_ids(frame,group)
    demand(ids.version==3,'Unsupported locality text version')
    u=lambda at:int.from_bytes(frame[at:at+4],'big')
    count=len(ids.records)
    def view(offset_at,size_at):
        at,n=u(offset_at),u(size_at)
        demand(at>=104 and at<=len(frame) and n<=len(frame)-at,'Locality text region outside frame')
        return at,frame[at:at+n]
    dict_at,dictionary=view(52,56);stream_at,stream=view(64,68);anchor_at,anchors=view(28,32)
    demand(u(48)==250 and len(dictionary)>=2500,'Unsupported locality dictionary entry count/extent')
    demand(u(24)==(count+15)//16 and len(anchors)==12*u(24),'Unsupported locality anchor block layout')
    occupied=[(dict_at,len(dictionary)),(stream_at,len(stream)),(anchor_at,len(anchors)),
        (u(40),u(44)),(u(76),u(80)),(u(96),u(100))]
    for i,(a,n) in enumerate(occupied):
        for b,m in occupied[i+1:]:demand(n==0 or m==0 or a+n<=b or b+m<=a,'Overlapping locality text/metadata regions')
    tokens=[]
    for at in range(0,2500,10):
        entry=dictionary[at:at+10].split(b'\0',1)[0]
        end=entry.find(b'\2');tokens.append(entry if end<0 else entry[:end+1])
    cursor=0;previous=b'';result=[]
    def take(n):
        nonlocal cursor
        demand(n>=0 and n<=len(stream)-cursor,'Truncated locality text or metadata')
        value=stream[cursor:cursor+n];cursor+=n;return value
    for ordinal,identity in enumerate(ids.records):
        word=int.from_bytes(frame[u(40)+2*ordinal:u(40)+2*ordinal+2],'big')
        reuse=word&31;start=cursor
        demand(reuse<=len(previous),'Locality prefix exceeds previous record')
        text=bytearray(previous[:reuse])
        while not text.endswith(b'\2'):
            code=take(1)[0]
            if code==1:text.extend(take(1))
            elif code==2:text.append(2)
            elif code==3:text.extend(take(take(1)[0]))
            else:
                demand(code>=6 and bool(tokens[code-6]),'Unsupported locality text control or empty token')
                text.extend(tokens[code-6])
        tag=take(2 if count<=65536 else 3) if word&64 else None
        trailers=[]
        if word&128:
            while True:
                value=int.from_bytes(take(2),'big');trailers.append(value)
                if value&32768==0:break
        previous=bytes(text);raw=previous[:-1];public=raw.split(b'\0',1)[0][:223]
        result.append(LocalityName(identity,public.decode('latin1'),raw,start,cursor,tag,tuple(trailers)))
    demand(cursor==len(stream),'Unconsumed locality text bytes')
    keys=[]
    for block in range(u(24)):
        ordinal=16*block;at=12*block
        demand(frame[u(40)+2*ordinal+1]&31==0 and int.from_bytes(anchors[at+8:at+12],'big')==result[ordinal].stream_start,
            'Locality anchor misses its prefix-reset block')
        keys.append(anchors[at:at+8])
    return LocalityTextTable(group,ids.profile_word,tuple(result),tuple(keys),dictionary[2500:])
