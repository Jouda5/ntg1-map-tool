"""Generate version-3 ORTSNAMEN storage from semantic records.

Order, numeric classes, one-hop parent policy, opaque tags/trailers, profile
word and eight-byte anchor keys are explicit inputs. Key/sort meaning, group
initialization, integrity and image admission belong to the surrounding writer.
The dictionary and every count, row, prefix, stream and address are generated.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass
from .core import demand


@dataclass(frozen=True)
class GlobalLocality:
    identifier: str
    text: str
    class_code: int
    parent: str | None = None
    normalize_to_parent: bool = False
    tag: int | None = None
    trailer_values: tuple[int,...] = ()


@dataclass(frozen=True)
class EncodedGlobalLocalities:
    frame: bytes
    encoded_ids: tuple[tuple[str,int],...]


def _dictionary(names):
    counts=Counter()
    for name in names:
        terminated=name+b'\2'
        for start in range(len(terminated)):
            for length in range(1,min(9,len(terminated)-start)+1):counts[terminated[start:start+length]]+=1
    tokens=sorted(counts,key=lambda token:(-counts[token]*(len(token)-1),-len(token),token))[:250]
    return tokens,b''.join(token+bytes(10-len(token)) for token in tokens)+bytes(10*(250-len(tokens)))


def _suffix(raw,tokens):
    choices=sorted(enumerate(tokens),key=lambda item:(-len(item[1]),item[0]))
    out=bytearray();at=0
    def match(offset):return next(((index,token) for index,token in choices if raw.startswith(token,offset)),None)
    while at<len(raw):
        found=match(at)
        if found:
            index,token=found;out.append(index+6);at+=len(token)
        elif raw[at]==2:out.append(2);at+=1
        else:
            end=at+1
            while end<len(raw) and end-at<255 and raw[end]!=2 and match(end) is None:end+=1
            literal=raw[at:end]
            out.extend(bytes((1,literal[0])) if len(literal)==1 else bytes((3,len(literal)))+literal)
            at=end
    return bytes(out)


def encode_global_localities(records,group,*,profile_word,anchor_keys):
    """Build a new frame and stable-key → encoded-ID table without a template.

Text is printable Latin-1, at most 223 bytes. A parent names another input key
or None (the qualified terminal sentinel). Normalization means exactly one
parent step. Tags and low-15-bit trailer values remain opaque numeric metadata.
No source dictionary, record words, counts, addresses or target IDs are inputs.
"""
    demand(type(group) is int and 0<=group<=127,'Global locality group must be 0 to 127')
    demand(type(profile_word) is int and 0<=profile_word<=65535,'Explicit global locality profile word required')
    demand(type(records) in (tuple,list),'Global locality records must be an ordered array')
    records=tuple(records);count=len(records)
    demand(count<=0x3ffff,'Global locality count exceeds ordinal space')
    demand(type(anchor_keys) in (tuple,list) and len(anchor_keys)==(count+15)//16,'Explicit global locality anchor-key count')
    demand(all(type(key) is bytes and len(key)==8 for key in anchor_keys),'Global locality keys must be eight opaque bytes')
    ids={};names=[]
    for ordinal,row in enumerate(records):
        demand(type(row) is GlobalLocality,'Global locality record type')
        demand(type(row.identifier) is str and bool(row.identifier) and row.identifier not in ids,'Unique nonempty locality identifiers required')
        demand(type(row.text) is str,'Locality text must be a string')
        try:raw=row.text.encode('latin1')
        except UnicodeEncodeError:demand(False,'Global locality text outside Latin-1')
        demand(len(raw)<=223 and all(byte>=32 for byte in raw),'Locality text must be at most 223 printable Latin-1 bytes')
        demand(type(row.class_code) is int and 0<=row.class_code<=255,'Locality numeric class range')
        demand(row.parent is None or type(row.parent) is str,'Locality parent must be an identifier or None')
        demand(type(row.normalize_to_parent) is bool,'Explicit one-hop normalization policy')
        demand(row.tag is None or type(row.tag) is int and 0<=row.tag<(1<<(16 if count<=65536 else 24)),'Locality opaque tag width')
        demand(type(row.trailer_values) is tuple and len(row.trailer_values)<=15 and all(type(v) is int and 0<=v<=32767 for v in row.trailer_values),'Locality opaque trailer list range/capacity')
        ids[row.identifier]=ordinal;names.append(raw)
    demand(all(row.parent is None or row.parent in ids for row in records),'Locality parent identifier is absent')
    classes=sorted({row.class_code for row in records})
    demand(len(classes)<=127,'Locality class catalog exceeds original byte-count profile')
    tokens,dictionary=_dictionary(names)
    words=bytearray();stream=bytearray();anchors=bytearray();parents=bytearray();previous=b''
    for ordinal,(row,name) in enumerate(zip(records,names)):
        terminated=name+b'\2';reuse=0
        if ordinal%16:
            while reuse<min(31,len(previous),len(terminated)) and previous[reuse]==terminated[reuse]:reuse+=1
        else:anchors.extend(anchor_keys[ordinal//16]+len(stream).to_bytes(4,'big'))
        flags=reuse|(32 if row.normalize_to_parent else 0)|(64 if row.tag is not None else 0)|(128 if row.trailer_values else 0)
        words.extend(bytes((classes.index(row.class_code),flags)))
        stream.extend(_suffix(terminated[reuse:],tokens))
        if row.tag is not None:stream.extend(row.tag.to_bytes(2 if count<=65536 else 3,'big'))
        for index,value in enumerate(row.trailer_values):stream.extend((value|(32768 if index+1<len(row.trailer_values) else 0)).to_bytes(2,'big'))
        parents.extend((ids[row.parent] if row.parent is not None else 0x3ffff).to_bytes(3,'big'))
        previous=terminated
    catalog=b''.join(code.to_bytes(2,'big') for code in classes)
    out=bytearray(104);out[:16]=b'ORTSNAMEN       '
    out[20:24]=b'\0\3'+profile_word.to_bytes(2,'big')
    def put(at,value):
        demand(0<=value<=0xffffffff,'Global locality frame exceeds u32 size')
        out[at:at+4]=value.to_bytes(4,'big')
    def region(offset,size,data):
        out.extend(bytes((-len(out))%4));put(offset,len(out));put(size,len(data));out.extend(data)
    for at,value in ((24,(count+15)//16),(36,count),(48,250),(60,count),(72,count),(92,len(classes))):put(at,value)
    region(28,32,anchors);region(40,44,words);region(52,56,dictionary)
    region(64,68,stream);region(76,80,parents);region(96,100,catalog)
    out.extend(bytes((-len(out))%4))
    # This new minimal profile has no supplementary region at header84/88 and
    # no opaque excess after its 250 generated dictionary entries.
    put(84,len(out));put(88,0);put(16,len(out)-20)
    return EncodedGlobalLocalities(bytes(out),tuple((row.identifier,(group<<18)|i) for i,row in enumerate(records)))
