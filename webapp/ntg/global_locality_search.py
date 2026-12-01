"""Bounded original default-engine global locality query policy.

Mode and trailing star select distinct original branches. In particular the
mode-zero star helper has an asymmetric converted-string return; it is not a
universal conventional prefix predicate. Runtime/file/image initialization and
alternate engine policies remain outside this data-level API.
"""
from __future__ import annotations
from dataclasses import dataclass
from .core import demand
from .locality_text import read_locality_text
from .global_locality_index import default_locality_weights


@dataclass(frozen=True)
class GlobalLocalitySearchResult:
    encoded_id: int
    class_code: int
    catalog_high: int
    group_values: tuple[int,...]
    text: str


def _upper(raw):
    return bytes(byte-32 if 97<=byte<=122 or 224<=byte<=254 and byte!=247 else byte for byte in raw)


def _weights(raw):return default_locality_weights(raw.decode('latin1'))


def _compare(left,right,count=32767):
    a,b=_weights(left),_weights(right)
    if count<=len(left):
        a=_weights(left[:count])
        if b.startswith(a):return (left[:count]>right[:count])-(left[:count]<right[:count])
    if a==b:return (left>right)-(left<right)
    return -2 if a<b else 2


def lookup_global_locality(frame,group,query,mode=0):
    """Return the original bounded mode result, or None for an untouched miss.

    The mode is a signed sixteen-bit truth test within an ABI word. Trailing *
    is stripped independently. Numeric group/trailer metadata remains opaque;
    the result is the physical locality ID, before one-parent normalization.
    """
    demand(type(query) is str,'Global locality query must be a string')
    try:raw=query.encode('latin1')
    except UnicodeEncodeError:demand(False,'Global locality query outside Latin-1')
    demand(len(raw)<=223 and b'\0' not in raw,'Global locality query must be NUL-free and at most223 bytes')
    demand(type(mode) is int and -(1<<31)<=mode<(1<<32),'Global locality mode must be an ABI word')
    table=read_locality_text(frame,group);rows=table.records
    demand(all(len(r.raw_text)<=223 and b'\0' not in r.raw_text and len(r.trailer_words)<=15 for r in rows),'Unsupported global locality result text/list profile')
    demand(all(rows[i].stream_start<0x1000000 for i in range(0,len(rows),16)),'Global locality anchor offset exceeds validated key-NUL boundary')
    if not rows or not raw:return None
    star=raw.endswith(b'*');raw=raw[:-1] if star else raw
    # Original wrapper9 caps eight source bytes; a generated table key contains
    # eight emitted weights. Expansions and ignored bytes are kept distinct.
    key=_weights(raw[:8]);low,high,index=0,len(table.anchor_keys)-1,0
    def compare_anchor(i):
        anchor=table.anchor_keys[i].split(b'\0',1)[0];n=min(len(key),len(anchor))
        return (key[:n]>anchor[:n])-(key[:n]<anchor[:n])
    while low<=high:
        index=(low+high)//2;value=compare_anchor(index)
        if value==0:
            if index:index-=1
            break
        if value<0:high=index-1
        else:low=index+1
    while index and compare_anchor(index)<=0:index-=1
    normalized=_upper(raw);relaxed=bool(mode&65535)
    for ordinal in range(16*index,len(rows)):
        row=rows[ordinal];candidate=_upper(row.raw_text) if len(normalized)>222 else row.raw_text
        value=_compare(candidate,normalized);accept=False
        if relaxed:
            accept=-1<=value<=1 or value>1 and star
            if value>1 and not star:break
        else:
            if value==0:accept=True
            elif value>0:
                if not star:break
                if _compare(candidate,normalized,len(normalized))==0:accept=True
                else:
                    converted=_weights(candidate)
                    demand(len(converted)<=223,'Original global query helper exceeds validated temporary text capacity')
                    # Original3244440 returns1 on this second equality and0
                    # on nonmatch; its caller accepts0. Preserve that policy.
                    accept=_compare(converted,normalized,len(normalized))!=0
        if accept:
            return GlobalLocalitySearchResult(row.identity.encoded_id,row.identity.class_code,
                (row.identity.catalog_word or 0)>>8,tuple(v&32767 for v in row.trailer_words) or (group,),row.text)
    return None
