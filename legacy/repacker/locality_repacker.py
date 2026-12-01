"""Bounded version-3 ZF-NAMEN inverse using explicit global ZF-TOKEN identity.

High word bytes are unassigned record classes, not street area IDs. Anchor keys,
trailing rows and alignment remain opaque. No text/class/key generation or edits.
"""
from dataclasses import dataclass
import hashlib
from name_repacker import parse_names


def require(ok,message):
    if not ok:raise ValueError(message)


def uint(b,at,width=4):
    require(0<=at and at+width<=len(b),'Locality field bounds')
    return int.from_bytes(b[at:at+width],'big')


@dataclass(frozen=True)
class LocalityDictionary:
    identity: int
    raw: bytes

    @classmethod
    def parse(cls,framed):
        require(len(framed)==2528 and framed[:16]==b'ZF-TOKEN        ' and uint(framed,16)==2508 and
                uint(framed,20,2)==1 and uint(framed,22,2)==250,'Unsupported global ZF-TOKEN table')
        return cls(uint(framed,24),framed[28:])


def parse_locality(payload,dictionary,Part):
    require(len(payload)>=56 and uint(payload,0,2)==3,'Unsupported ZF-NAMEN header')
    require(uint(payload,40)==dictionary.identity,'ZF-NAMEN/ZF-TOKEN identity mismatch')
    anchor_count,word_count,name_count,tail_count=[uint(payload,at) for at in (4,16,28,44)]
    regions=[(label,uint(payload,at)-20,uint(payload,at+4)) for label,at in
             [('anchors',8),('words',20),('stream',32),('tail',48)]]
    require(all(56<=at and at%4==0 and at+size<=len(payload) for _,at,size in regions),'Locality region bounds/alignment')
    require(all(a+size<=b for (_,a,size),(_,b,_) in zip(regions,regions[1:])),'Locality regions overlap/order')
    (an,asize),(wn,wsize),(sn,ssize),(tn,tsize)=[r[1:] for r in regions]
    require(asize==12*anchor_count and wsize==2*word_count and word_count==name_count and tsize==4*tail_count,
            'Locality region counts')
    require(tn+tsize==len(payload),'Locality trailing extent differs')
    words=payload[wn:wn+wsize];stream=payload[sn:sn+ssize]
    # Only prefix-length low bytes are evidenced in this cohort; do not infer
    # optional tag/trailer flags merely because street names have those flags.
    require(all(words[i]&0xe0==0 for i in range(1,len(words),2)), 'Unestablished locality word flags')
    word_model,stream_model,decoded,stats=parse_names(words,dictionary.raw,stream)
    records=[dict(index=r['nameID'],text_bytes=r['text'].encode('latin-1').hex(),
                  display_latin1=r['text'],stream_offset=r['byteStart'],prefix_length=r['reuse'],
                  record_class=r['area']) for r in decoded]
    resets={r['stream_offset'] for r in records if r['prefix_length']==0}
    anchors=[]
    known=[Part(0,'locality version','uint',3,2)]
    for at,label,value in [(4,'locality derived anchor count',asize//12),(16,'locality derived word count',len(records)),
                          (28,'locality derived record count',len(records)),(40,'locality global dictionary identity',dictionary.identity),
                          (44,'locality derived tail row count',tsize//4)]:
        known.append(Part(at,label,'uint',value,4))
    for (label,start,size),at in zip(regions,(8,20,32,48)):
        known.extend([Part(at,'locality '+label+' section byte offset','uint',start+20,4),
                      Part(at+4,'locality '+label+' size','uint',size,4)])
    for at in range(an,an+asize,12):
        target=uint(payload,at+8)
        require(target in resets,'Locality anchor misses prefix-reset record')
        known.append(Part(at+8,'locality anchor stream byte offset','uint',target,4))
        anchors.append(dict(key_hex=payload[at:at+8].hex(),stream_offset=target))
    if words:known.append(Part(wn,'structured locality words','name_words',word_model))
    if stream:known.append(Part(sn,'structured locality stream','name_stream',stream_model))
    summary=dict(records=len(records),anchors=anchor_count,tail_rows=tail_count,dictionary_identity=dictionary.identity,
                 dictionary_sha256=hashlib.sha256(dictionary.raw).hexdigest(),word_bytes=wsize,stream_bytes=ssize,
                 prefix_records=stats['prefix_names'],zero_byte_records=stats['zero_byte_names'],
                 token_ops=stats['token_ops'],literal_ops=stats['literal_ops'],run_ops=stats['run_ops'],end_ops=stats['end_ops'],
                 record_classes=sorted({r['record_class'] for r in records}),decoded_records=records,anchor_targets=anchors)
    return known,summary
