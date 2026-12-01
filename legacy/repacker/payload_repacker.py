"""Established attribute/local-tail inverses for unchanged detailed members.

Ports AttributeDecoder.encodeDirect and LocalLinkTail.encode from Attributes.swift.
Dictionary choice, expanded packed fields, quantities and unassigned controls
are supplied by the source. This is not an attribute/cost/relationship generator.
"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass, replace
import struct

from ntg1.attributes import AttributeDecoder, LocalLinkTail


def require(ok,message):
    if not ok:raise ValueError(message)


@dataclass(frozen=True)
class LocalRecord:
    control: int
    prefix: tuple[int, ...]
    target: int  # even section-relative BYTE address, not a word index
    low_bit: int
    block: int | None

    def values(self,more):
        require(0<=self.control<=0x1fff,'Local control exceeds field')
        require(len(self.prefix)==(3 if self.control&0x100 else 0) and
                all(0<=w<=0x7fff for w in self.prefix),'Local prefix width/value')
        require(20<=self.target<=0x7ffe and self.target%2==0 and self.low_bit in (0,1),'Local target address/bit')
        result=[self.control|(0x4000 if more else 0)|(0x2000 if self.block is not None else 0),
                *self.prefix,self.target|self.low_bit]
        if self.block is not None:
            require(0<=self.block<=0x7fff,'Local block exceeds field')
            result.append(self.block)
        return result


@dataclass(frozen=True)
class AttributePayload:
    descriptor: int  # section-relative bytes
    mode: int
    scalar: int | None
    dictionary: tuple[int, ...]
    index: int | None
    expanded: int | None
    pair: tuple[int, ...]
    values_list: tuple[int, ...]
    reference_target: int | None
    local: tuple[LocalRecord, ...]

    def words(self):
        require(0<=self.mode<=3,'Invalid local mode')
        require((self.mode!=0)==bool(self.local),'Detailed mode/tail mismatch')
        require(len(self.dictionary)==2048 and all(0<=w<=0xffffffff for w in self.dictionary),'Invalid dictionary')
        header=self.mode<<12
        if self.scalar is not None:
            require(0<=self.scalar<=0x7fff,'Scalar exceeds field')
            header|=0x4000
        if self.reference_target is not None:
            require(self.index is None and self.expanded is None and not self.pair and not self.values_list,
                    'Reference must not serialize inherited shared fields')
            require(self.descriptor>=20 and self.reference_target>=20 and
                    self.descriptor%2==self.reference_target%2==0,'Payload reference word alignment')
            distance=(self.descriptor-self.reference_target)//2
            require(1<=distance<=2047,'Payload reference distance')
            header|=0x800|distance
        else:
            require(self.index is not None and 0<=self.index<2048,'Invalid dictionary index')
            require(self.expanded is not None and 0<=self.expanded<=0xffffffff and
                    self.expanded&0x80008000==0,'Expanded word contains escape flags')
            header|=self.index
        values=[header]+([] if self.scalar is None else [self.scalar])
        if self.reference_target is None:
            template=self.dictionary[self.index];expanded=self.expanded
            for mask,shift in ((0x80000000,16),(0x8000,0)):
                word=(expanded>>shift)&0xffff
                if template&mask:values.append(word)
                else:require(word==((template>>shift)&0xffff),'Dictionary cannot represent expanded field')
            require(len(self.pair)==(2 if expanded&0x40000000 else 0) and
                    all(0<=w<=0x7fff for w in self.pair),'Invalid pair extension')
            require(bool(self.values_list)==bool(expanded&0x20000000) and
                    all(0<=w<=0x3fff for w in self.values_list),'Invalid list extension')
            values.extend(self.pair)
            values.extend(w|(0x4000 if i+1<len(self.values_list) else 0) for i,w in enumerate(self.values_list))
        for i,record in enumerate(self.local):values.extend(record.values(i+1<len(self.local)))
        require(all(0<=w<=0x7fff for w in values),'Payload value exceeds u15')
        return [w|(0x8000 if i+1<len(values) else 0) for i,w in enumerate(values)]

    def encode(self):
        words=self.words()
        return struct.pack('>'+'H'*len(words),*words)


def integrate_payloads(models,offsets,dictionary,Part):
    require(len(dictionary)==2048 and all(0<=w<=0xffffffff for w in dictionary),'Invalid attribute dictionary')
    dictionary=tuple(dictionary)
    payloads={};parsed_local={};stats={}
    for ordinal,model in enumerate(models):
        counts=Counter(payloads=0,direct=0,references=0,scalars=0,high_overrides=0,low_overrides=0,
                       pair_extensions=0,list_extensions=0,local_records=0,wide_records=0,explicit_blocks=0,
                       endpoint_groups_validated=0)
        for address,(_,words) in model.forwards.items():
            split=AttributeDecoder.split(words,dictionary)
            mode=(split.headerWord>>12)&3
            local=LocalLinkTail.parse(split.localTail,mode) if mode else []
            require(mode!=0 or not split.localTail,'Unsupported mode-zero detailed suffix')
            value=AttributePayload(address,mode,None if split.localScalarWord is None else split.localScalarWord&0x7fff,
                                   dictionary,split.dictionaryIndex,split.expandedDictionaryWord,
                                   tuple(w&0x7fff for w in split.pairWords),tuple(w&0x3fff for w in split.listWords),
                                   model.reuse.get(address),tuple(LocalRecord(r.controlWord,tuple(r.prefixValues),
                                      r.targetDescriptorByteOffset,r.targetLowBit,r.explicitBlockOrdinal) for r in local))
            require(value.words()==words,'Attribute/local payload reconstruction differs')
            payloads[ordinal,address]=value;parsed_local[ordinal,address]=local
            counts['payloads']+=1;counts['direct' if value.index is not None else 'references']+=1
            counts['scalars']+=value.scalar is not None
            counts['high_overrides']+=split.highOverrideWord is not None
            counts['low_overrides']+=split.lowOverrideWord is not None
            counts['pair_extensions']+=bool(value.pair);counts['list_extensions']+=bool(value.values_list)
            counts['local_records']+=len(local);counts['wide_records']+=sum(bool(r.prefixValues) for r in local)
            counts['explicit_blocks']+=sum(r.explicitBlockOrdinal is not None for r in local)
        stats[ordinal]=counts
    # Validate target address space before considering reciprocal endpoint tags.
    for key,local in parsed_local.items():
        ordinal,address=key
        for record in local:
            target_block=ordinal if record.explicitBlockOrdinal is None else record.explicitBlockOrdinal
            require(0<=target_block<len(models),'Local block ordinal out of range')
            require((target_block,record.targetDescriptorByteOffset) in payloads,'Local target misses forward descriptor')
            record.resolvedTargetByteOffset=offsets[target_block]+record.targetDescriptorByteOffset
    by_absolute={offsets[b]+a:rows for (b,a),rows in parsed_local.items()}
    for key,local in parsed_local.items():
        ordinal,address=key;value=payloads[key]
        base=value if value.reference_target is None else payloads.get((ordinal,value.reference_target))
        require(base is not None and base.index is not None,'Missing direct shared attribute base')
        if local:
            reverse=[[r for r in by_absolute[record.resolvedTargetByteOffset]
                      if r.resolvedTargetByteOffset==offsets[ordinal]+address] for record in local]
            selections=LocalLinkTail.endpoint_selections(local,value.mode,reverse)
            mode=LocalLinkTail.mode_for_endpoints([r.source for r in selections])
            payloads[key]=replace(value,mode=mode)
            stats[ordinal]['endpoint_groups_validated']+=1
            for record in local:
                if record.prefixValues:
                    require(record.prefixValues[0]&0x1c18==base.expanded&0x1c18,'Wide source-linked summary bits disagree')
        payloads[key].encode()
    for ordinal,model in enumerate(models):
        replacement={address-18:value for (block,address),value in payloads.items() if block==ordinal}
        model.parts=[Part(p.offset,'structured attribute/local payload','attributes',replacement[p.offset])
                     if p.label=='link attribute/local payload (unresolved)' else p for p in model.parts]
    return {offsets[b]:dict(counts) for b,counts in stats.items()}
