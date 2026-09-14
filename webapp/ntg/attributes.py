"""Port of explorer/Sources/Attributes.swift — link attribute dictionary and payload decoding."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .core import demand, hex_str, uint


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
    def attach(map_, dictionary: list) -> None:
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
                }
                w = base.expandedDictionaryWord
                edge.roadTier = ((w >> 29) & 1) * 2 + ((w >> 25) & 1)
                edge.speedCategory = (w >> 5) & 0x7
                edge.laneHint = "narrow" if (w >> 12) & 1 else "wide"
                edge.bit16 = bool((w >> 16) & 1)
                edge.multiplyDigitisedHint = bool((w >> 13) & 1)
            except Exception as e:
                map_.notes.append(f"Attribute base at {hex_str(edge.recordOffset)}: {e}")
