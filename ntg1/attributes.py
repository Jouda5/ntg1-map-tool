"""Port of explorer/Sources/Attributes.swift — link attribute dictionary and payload decoding."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .core import demand, hex_str, uint
from .costs import Base4Quantity


@dataclass
class AttributeDictionary:
    identityWord: int
    words: list

    @staticmethod
    def decode(disc) -> "AttributeDictionary":
        demand(disc.content_is_verified or disc.knownMap, "Attributes require a fully verified ISO")
        item = next((m for m in disc.members if m.name == "ED722.xah"), None)
        demand(item is not None, "No intact attribute dictionary")
        section = next((s for s in disc.inspect(item).sections if s.name == "ATTRIBUTE" and s.missing == 0), None)
        demand(section is not None, "No intact attribute dictionary")
        b = disc.read(item.offset + section.offset + 20, section.size - 20)
        demand(len(b) == 8200 and uint(b, 0, 2, big=True) == 1, "Unsupported attribute dictionary")
        return AttributeDictionary(identityWord=uint(b, 4, big=True),
                                    words=[uint(b, p, big=True) for p in range(8, len(b), 4)])


class StoredLinkEnd:
    """Which stored end (not travel direction) a local reference occupies."""
    FROM = "from"
    TO = "to"

    @staticmethod
    def bit(end: str) -> int:
        return 0 if end == StoredLinkEnd.FROM else 1

    @staticmethod
    def from_bit(value: int) -> str:
        return StoredLinkEnd.FROM if value == 0 else StoredLinkEnd.TO


@dataclass
class LocalLinkEndpointSelection:
    source: str
    target: str
    # Multiple reciprocal records may share endpoint tags. This is not an
    # assertion that their still-opaque control/prefix fields are equivalent.
    compatibleReciprocalRecords: int

    def to_json(self) -> dict:
        return {"source": self.source, "target": self.target,
                "compatibleReciprocalRecords": self.compatibleReciprocalRecords}


@dataclass
class LocalWideSummaryWord:
    """Empirical ED722 detailed-summary storage rule, not a permission bit decoder."""
    sourceMask = 0x1c18  # bits 3, 4, 10, 11 and 12
    sourceLinkedBits: int
    unassignedBits: int

    @classmethod
    def decode(cls, word: int) -> "LocalWideSummaryWord":
        demand(0 <= word <= 0x7fff, "Wide summary word exceeds u15")
        unassigned_mask = 0x7fff ^ cls.sourceMask
        return cls(sourceLinkedBits=word & cls.sourceMask, unassignedBits=word & unassigned_mask)

    def to_json(self) -> dict:
        return {"sourceLinkedBits": self.sourceLinkedBits, "unassignedBits": self.unassignedBits}


@dataclass
class LocalLinkReference:
    tailWordOffset: int
    controlWord: int  # Header bits 0..<13; bits 13/14 are regenerated.
    prefixValues: list  # Three u15 values when bit 8 is set, otherwise none.
    targetDescriptorByteOffset: int
    targetLowBit: int
    explicitBlockOrdinal: Optional[int]
    wideSummaryWord: Optional[LocalWideSummaryWord] = None
    resolvedTargetByteOffset: Optional[int] = None
    endpointSelection: Optional[LocalLinkEndpointSelection] = None

    def resolve(self, source_section_offset: int, block_offsets: list) -> int:
        demand(20 <= self.targetDescriptorByteOffset <= 0x7ffe and self.targetDescriptorByteOffset % 2 == 0,
               "Invalid local descriptor byte offset")
        if self.explicitBlockOrdinal is not None:
            demand(0 <= self.explicitBlockOrdinal < len(block_offsets),
                   "Local reference block ordinal out of range")
            base = block_offsets[self.explicitBlockOrdinal]
        else:
            base = source_section_offset
        return base + self.targetDescriptorByteOffset

    def to_json(self) -> dict:
        # Candidate suffix quantities (Base4Quantity), not confirmed physical units:
        # prefixValues[1]/[2] on wide records appear to be a per-connection cost-like
        # number and a length-like number, respectively -- unverified.
        candidates = None
        if len(self.prefixValues) == 3:
            try:
                candidates = [Base4Quantity.decode(self.prefixValues[1]), Base4Quantity.decode(self.prefixValues[2])]
            except Exception:
                candidates = None
        return {"tailWordOffset": self.tailWordOffset, "controlWord": self.controlWord,
                "prefixValues": self.prefixValues, "targetDescriptorByteOffset": self.targetDescriptorByteOffset,
                "targetLowBit": self.targetLowBit, "explicitBlockOrdinal": self.explicitBlockOrdinal,
                "wideSummaryWord": self.wideSummaryWord.to_json() if self.wideSummaryWord else None,
                "resolvedTargetByteOffset": self.resolvedTargetByteOffset,
                "endpointSelection": self.endpointSelection.to_json() if self.endpointSelection else None,
                "candidateQuantities": candidates}


class LocalLinkTail:
    """Detailed-link (_1.xac) tail records: which nearby links this link
    connects to, and at which stored endpoint. Addresses and reciprocal
    endpoint groups are decoded; wide-record summary bits 3/4/10/11/12 match
    the link's own expanded attribute word, the rest are unassigned."""

    # This API is for detailed _1.xac tails only. Higher-level quantity suffixes
    # require their own framing and are not consumed by this parser.
    @staticmethod
    def parse(words: list, mode: int) -> list:
        demand(1 <= mode <= 3 and len(words) >= 2, "Missing or unsupported local link tail")
        demand(all(0 <= w <= 65535 for w in words) and words[-1] & 0x8000 == 0
               and all(w & 0x8000 != 0 for w in words[:-1]), "Invalid local-tail outer continuation")
        result: list[LocalLinkReference] = []
        at = 0
        while at < len(words):
            start = at
            header = words[at] & 0x7fff
            wide = header & 0x0100 != 0
            prefix_count = 3 if wide else 0
            size = 2 + prefix_count + (1 if header & 0x2000 != 0 else 0)
            demand(size <= len(words) - at, "Truncated local link reference")
            prefix = [w & 0x7fff for w in words[at + 1:at + 1 + prefix_count]]
            target = words[at + 1 + prefix_count] & 0x7fff
            block = (words[at + size - 1] & 0x7fff) if header & 0x2000 != 0 else None
            demand(target & 0x7ffe >= 20, "Local reference targets section header")
            result.append(LocalLinkReference(
                tailWordOffset=start, controlWord=header & 0x1fff, prefixValues=prefix,
                targetDescriptorByteOffset=target & 0x7ffe, targetLowBit=target & 1, explicitBlockOrdinal=block,
                wideSummaryWord=LocalWideSummaryWord.decode(prefix[0]) if wide else None))
            at += size
            demand((header & 0x4000 != 0) == (at < len(words)), "Local reference list termination mismatch")
        return result

    # The caller supplies each target descriptor's records pointing back to the
    # source descriptor. End tags describe storage orientation, not legal travel.
    @staticmethod
    def endpoint_selections(records: list, mode: int, reciprocals: list) -> list:
        demand(bool(records) and len(records) == len(reciprocals) and 1 <= mode <= 3,
               "Missing local endpoint context")
        result: list[LocalLinkEndpointSelection] = []
        for r, reverse in zip(records, reciprocals):
            demand(0 <= r.targetLowBit <= 1, "Invalid target endpoint bit")
            target = 1 - r.targetLowBit
            peers = [p for p in reverse if bool(p.prefixValues) == bool(r.prefixValues)]
            demand(all(0 <= p.targetLowBit <= 1 for p in peers), "Invalid reciprocal endpoint bit")
            if not r.prefixValues:
                source = (r.controlWord >> 5) & 1
                compatible = sum(1 for p in peers
                                  if ((p.controlWord >> 5) & 1) == target and 1 - p.targetLowBit == source)
                demand(compatible > 0, "No reciprocal short reference with matching endpoint tags")
            else:
                sides = set(1 - p.targetLowBit for p in peers)
                demand(len(sides) == 1, "Missing or ambiguous reciprocal wide-reference source endpoint")
                source = next(iter(sides))
                compatible = len(peers)
            result.append(LocalLinkEndpointSelection(source=StoredLinkEnd.from_bit(source),
                                                       target=StoredLinkEnd.from_bit(target),
                                                       compatibleReciprocalRecords=compatible))
        demand(LocalLinkTail.mode_for_endpoints([r.source for r in result]) == mode,
               "Local endpoint groups disagree with payload mode")
        return result

    # Payload mode bits name the occupied stored-link ends: bit 0 from, bit 1
    # to. Lists are serialized to-end first, then from-end, preserving each
    # group's internal order. This does not encode travel permissions.
    @staticmethod
    def mode_for_endpoints(endpoints: list) -> int:
        demand(bool(endpoints) and all(StoredLinkEnd.bit(a) >= StoredLinkEnd.bit(b)
               for a, b in zip(endpoints, endpoints[1:])),
               "Local endpoint groups must be nonempty and ordered to then from")
        mode = 0
        for e in endpoints:
            mode |= 1 << StoredLinkEnd.bit(e)
        return mode


@dataclass
class PayloadParts:
    headerWord: int
    localScalarWord: Optional[int]
    dictionaryIndex: Optional[int]
    expandedDictionaryWord: Optional[int]
    highOverrideWord: Optional[int]
    lowOverrideWord: Optional[int]
    pairWords: list
    listWords: list
    localTail: list


class AttributeDecoder:
    # These are structural fields. No road-class, access or routing meanings are assigned.
    @staticmethod
    def split(payload: list, dictionary: list) -> PayloadParts:
        demand(bool(payload) and len(dictionary) == 2048, "Missing payload or dictionary")
        demand(all(0 <= p <= 65535 for p in payload), "Payload word outside u16")
        demand(payload[-1] & 0x8000 == 0 and all(p & 0x8000 != 0 for p in payload[:-1]),
               "Invalid outer payload continuation")
        header = payload[0]
        i = 1

        def take() -> int:
            nonlocal i
            demand(i < len(payload), "Truncated attribute fields")
            v = payload[i]
            i += 1
            return v

        scalar = take() if header & 0x4000 != 0 else None
        index = value = high = low = None
        pair: list = []
        listv: list = []
        if header & 0x0800 == 0:
            index = header & 0x07ff
            word = dictionary[index]
            if word & 0x80000000 != 0:
                high = take()
                word = (word & 0xffff) | ((high & 0x7fff) << 16)
            if word & 0x8000 != 0:
                low = take()
                word = (word & 0xffff0000) | (low & 0x7fff)
            if word & 0x40000000 != 0:
                pair = [take(), take()]
            if word & 0x20000000 != 0:
                while True:
                    listv.append(take())
                    if listv[-1] & 0x4000 == 0:
                        break
            value = word
        return PayloadParts(headerWord=header, localScalarWord=scalar, dictionaryIndex=index,
                             expandedDictionaryWord=value, highOverrideWord=high, lowOverrideWord=low,
                             pairWords=pair, listWords=listv, localTail=list(payload[i:]))

    @staticmethod
    def attach(map_, dictionary: list, detailed_block_offsets: Optional[list] = None, suffix_words: int = 0) -> None:
        from .geometry import GeometryDecoder, PayloadReference
        parts: dict[int, PayloadParts] = {}
        sections: dict[int, int] = {}
        for record in map_.records:
            try:
                for fld in GeometryDecoder.node_layout(record).links:
                    if fld.word & 0xc000 != 0xc000:
                        continue
                    offset = record.recordOffset + fld.position * 2
                    try:
                        parts[offset] = AttributeDecoder.split(fld.payload, dictionary)
                        sections[offset] = record.sectionOffset
                    except Exception as e:
                        map_.notes.append(f"Attribute fields at {hex_str(offset)}: {e}")
            except Exception:
                continue  # Node-layout failure is already reported by topology.

        for edge in map_.edges:
            own = parts.get(edge.recordOffset)
            section = sections.get(edge.recordOffset)
            if own is None or section is None:
                continue
            try:
                target = PayloadReference.target_word(first_word=own.headerWord,
                                                        descriptor_word=(edge.recordOffset - section) // 2)
                base_offset = (section + target * 2) if target is not None else edge.recordOffset
                base = parts.get(base_offset)
                if base is None or base.dictionaryIndex is None or base.expandedDictionaryWord is None:
                    raise Exception("Missing direct shared attribute record")
                edge.attributeDecoding = {
                    "localScalarWord": own.localScalarWord,
                    "localMode": (own.headerWord >> 12) & 3,
                    "localTail": own.localTail,
                    "sharedRecordOffset": base_offset,
                    "dictionaryIndex": base.dictionaryIndex,
                    "expandedDictionaryWord": base.expandedDictionaryWord,
                    "pairWords": base.pairWords,
                    "listWords": base.listWords,
                    "localReferences": None,
                }
                w = base.expandedDictionaryWord
                edge.roadTier = ((w >> 29) & 1) * 2 + ((w >> 25) & 1)
                edge.speedCategory = (w >> 5) & 0x7
                lane_bits = ((w >> 12) & 1, (w >> 17) & 1)
                edge.laneHint = {(1, 0): "fewer lanes (~1-2, exp.)",
                                  (0, 0): "mid lanes (~2-3, exp.)",
                                  (0, 1): "more lanes (~3-4+, exp.)"}.get(lane_bits, "lanes: unclear (exp.)")
                edge.bit16 = bool((w >> 16) & 1)
                # bits 3/4: one-way along / against the stored direction (OSM-checked, docs/ATTRIBUTES.md)
                edge.dirTravelHint = {
                    (0, 0): "two-way",
                    (1, 0): "one-way, from -> to",
                    (0, 1): "one-way, to -> from",
                    (1, 1): "closed to vehicles",
                }[((w >> 3) & 1, (w >> 4) & 1)]
                edge.multiplyDigitisedHint = bool((w >> 13) & 1)
                if detailed_block_offsets is not None and own.headerWord & 0x3000 != 0:
                    try:
                        mode = (own.headerWord >> 12) & 3
                        # higher levels: run length and cost precede the records
                        references = LocalLinkTail.parse(own.localTail[suffix_words:], mode)
                        for ref in references:
                            t = ref.resolve(section, detailed_block_offsets)
                            target_section = (detailed_block_offsets[ref.explicitBlockOrdinal]
                                               if ref.explicitBlockOrdinal is not None else section)
                            demand(parts.get(t) is not None and sections.get(t) == target_section,
                                   "Local link reference does not address a decoded forward "
                                   "descriptor in its target block")
                            ref.resolvedTargetByteOffset = t
                            if (ref.wideSummaryWord is not None
                                    and ref.wideSummaryWord.sourceLinkedBits != w & LocalWideSummaryWord.sourceMask):
                                map_.notes.append(f"Wide summary source bits at {hex_str(edge.recordOffset)} "
                                                   "disagree with expanded source attributes")
                        edge.attributeDecoding["localReferences"] = references
                    except Exception as e:
                        map_.notes.append(f"Local references at {hex_str(edge.recordOffset)}: {e}")
            except Exception as e:
                map_.notes.append(f"Attribute base at {hex_str(edge.recordOffset)}: {e}")

        if detailed_block_offsets is not None:
            lists: dict[int, list] = {}
            for edge in map_.edges:
                refs = edge.attributeDecoding.get("localReferences") if edge.attributeDecoding else None
                if refs:
                    lists[edge.recordOffset] = refs
            for edge in map_.edges:
                attrs = edge.attributeDecoding
                if not attrs or not attrs.get("localReferences"):
                    continue
                records = attrs["localReferences"]
                try:
                    reciprocals = [[p for p in lists.get(r.resolvedTargetByteOffset, [])
                                     if p.resolvedTargetByteOffset == edge.recordOffset] for r in records]
                    selections = LocalLinkTail.endpoint_selections(records, attrs["localMode"], reciprocals)
                    for j, sel in enumerate(selections):
                        records[j].endpointSelection = sel
                except Exception as e:
                    map_.notes.append(f"Local endpoint groups at {hex_str(edge.recordOffset)}: {e}")
                attrs["localReferences"] = [r.to_json() for r in records]
