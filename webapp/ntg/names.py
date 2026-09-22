"""Port of explorer/Sources/Names.swift — street/POI name tables and street/link associations."""
from __future__ import annotations

from typing import Optional

from .core import Section, demand, uint


class NameDecoder:
    @staticmethod
    def associations(b: bytes, section_offset: int, vector_offsets: list) -> dict:
        demand(len(b) >= 68 and uint(b, 0, 2, big=True) == 2, "Unsupported street association header")
        names = uint(b, 16, big=True)
        start = uint(b, 60, big=True) - 20
        size = uint(b, 64, big=True)
        demand(0 <= start <= len(b) and size >= 8 and size <= len(b) - start, "Street association bounds")
        end = start + size
        p = start
        links: list[dict] = []
        groups = 0
        declared_groups = uint(b, 52, big=True)
        declared_links = uint(b, 56, big=True)
        rebuilt = bytearray()

        def emit(value: int, width: int):
            for i in reversed(range(width)):
                rebuilt.append((value >> (8 * i)) & 255)

        terminated = False
        while p + 8 <= end:
            if all(x == 255 for x in b[p:p + 8]):
                demand(p + 8 == end, "Unexpected association trailer")
                rebuilt.extend([255] * 8)
                terminated = True
                break
            block = uint(b, p, 2, big=True)
            length = uint(b, p + 4, big=True)
            demand(block < len(vector_offsets) and length % 2 == 0 and length <= end - p - 8,
                   "Invalid street association block")
            emit(block, 2)
            emit(uint(b, p + 2, 2, big=True), 2)
            emit(length, 4)
            name = None
            for at in range(p + 8, p + 8 + length, 2):
                word = uint(b, at, 2, big=True)
                if word & 0x8000 != 0:
                    name = word & 0x7fff
                    demand(name < names, "Street name ID outside table")
                    groups += 1
                    emit(0x8000 | name, 2)
                else:
                    demand(name is not None and word >= 20 and word % 2 == 0,
                           "Street link without name or invalid address")
                    link_offset = vector_offsets[block] + word
                    links.append({"nameID": name, "blockOrdinal": block, "linkOffset": link_offset,
                                  "sourceOffset": section_offset + 20 + at})
                    emit(link_offset - vector_offsets[block], 2)
            next_p = (p + 8 + length + 3) & ~3
            demand(next_p <= end, "Association alignment outside region")
            rebuilt.extend(b[p + 8 + length:next_p])
            p = next_p
        demand(terminated and groups == declared_groups and len(links) == declared_links,
               "Street association count or termination mismatch")
        demand(bytes(rebuilt) == b[start:end], "Street association round-trip mismatch")
        return {"links": links, "groups": groups, "declaredGroups": declared_groups,
                "declaredLinks": declared_links, "roundTripVerified": True}

    # ZE-NAMEN compressed-name grammar (verified on every ZE-NAMEN section on the disc:
    # 2,843 sections / 10,958,419 names, each stream consumed byte-exactly and all 686,194
    # search anchors landing on a name start; Belgrade names cross-checked against OSM).
    #
    # Names are sorted and front-coded. The per-name 16-bit word table (header +20/+24,
    # one word per declared name) drives the walk:
    #   bits 0-4  reuse: copy this many characters of the previous name. The previous
    #             name's terminating 0x02 counts, so reuse == len(prev) + 1 is an exact
    #             duplicate (same street in another area) with no bytes in the stream.
    #   bit 5     unknown flag, set on area/place names
    #   bit 6     a 2-byte big-endian tag follows the text (ties place names to ZE-NAMEN-MMI)
    #   bit 7     a trailer varint follows (high bit = continuation), set on street names
    #   bits 8-15 area/place ID
    # Text bytes: 6-255 are dictionary tokens (code - 6; a token's own 0x02 ends the name),
    # 0x01 XX is one Latin-1 literal character, 0x02 ends the name, and 0x03 LL is followed
    # by LL raw bytes (digits and punctuation, e.g. "BLOK 21", "LAZAREVACKI DRUM 2. RED").
    # Search anchors key the folded form (Ö -> OE, '-' -> ' ', digits 0xE0 + d).
    @staticmethod
    def _tokens(b: bytes, h: dict) -> list[bytes]:
        tokens = []
        for i in range(h["dictionary_count"]):
            entry = b[h["dictionary_offset"] + i * 10: h["dictionary_offset"] + i * 10 + 10]
            out = bytearray()
            for ch in entry:
                if ch == 0:
                    break
                out.append(ch)
                if ch == 2:
                    break
            tokens.append(bytes(out))
        return tokens

    # Per-anchor decode for LOCAL POIS, whose stream layout (no reuse table) is not yet
    # verified; anchors there are self-contained so this reads them in isolation.
    @staticmethod
    def _decode_from(encoded: bytes, tokens: list, start: int) -> Optional[str]:
        out = bytearray()
        p = start
        while p < len(encoded):
            code = encoded[p]
            if code == 1 and p + 1 < len(encoded):
                out.append(encoded[p + 1])
                p += 2
                continue
            if code == 3 and p + 1 < len(encoded):
                out += encoded[p + 2:p + 2 + encoded[p + 1]]
                p += 2 + encoded[p + 1]
                continue
            if code < 6:
                break
            token = tokens[code - 6]
            out += token
            p += 1
            if token.endswith(b"\x02"):
                break
        return out.rstrip(b"\x02").decode("latin-1") or None

    @staticmethod
    def _header(b: bytes, section: Section) -> dict:
        street = section.name == "ZE-NAMEN"
        demand(len(b) >= 64 and (street or section.name == "LOCAL POIS"), "Unsupported name section")
        demand(uint(b, 0, 2, big=True) == (2 if street else 9), "Unsupported name version")
        count = uint(b, 16 if street else 4, big=True)
        anchors = uint(b, 4 if street else 24, big=True)
        anchor_offset = uint(b, 8 if street else 28, big=True) - 20
        anchor_size = uint(b, 12 if street else 32, big=True)
        dictionary_count = uint(b, 28 if street else 44, 4 if street else 2, big=True)
        dictionary_offset = uint(b, 32 if street else 46, big=True) - 20
        dictionary_size = uint(b, 36 if street else 50, big=True)
        encoded_offset = uint(b, 44 if street else 8, big=True) - 20
        encoded_size = uint(b, 48 if street else 12, big=True)

        def fits(offset: int, size: int) -> bool:
            return offset >= 0 and size >= 0 and offset <= len(b) and size <= len(b) - offset

        demand(anchors <= len(b) // 12 and anchor_size == anchors * 12 and fits(anchor_offset, anchor_size),
               "Invalid name search index")
        demand(dictionary_count == 250 and dictionary_size == 2500 and fits(dictionary_offset, dictionary_size),
               "Unsupported name dictionary")
        demand(fits(encoded_offset, encoded_size), "Invalid compressed name region")
        h = {"count": count, "anchors": anchors, "anchor_offset": anchor_offset,
             "dictionary_count": dictionary_count, "dictionary_offset": dictionary_offset,
             "encoded_offset": encoded_offset, "encoded_size": encoded_size}
        if street:
            h["word_offset"] = uint(b, 20, big=True) - 20
            demand(uint(b, 24, big=True) == count * 2 and fits(h["word_offset"], count * 2),
                   "Invalid name reuse table")
        return h

    # Exact walk of a ZE-NAMEN stream; see the grammar above. Raises InvalidError unless
    # the stream is consumed exactly and every search anchor is a name start.
    @staticmethod
    def decode_all(b: bytes, section: Section) -> list[dict]:
        h = NameDecoder._header(b, section)
        demand("word_offset" in h, "Only ZE-NAMEN has a reuse table")
        tokens = NameDecoder._tokens(b, h)
        encoded = b[h["encoded_offset"]:h["encoded_offset"] + h["encoded_size"]]
        end = len(encoded)
        results: list[dict] = []
        prev = b""
        p = 0
        for i in range(h["count"]):
            word = uint(b, h["word_offset"] + 2 * i, 2, big=True)
            reuse = word & 0x1F
            demand(reuse <= len(prev), "Name reuse longer than previous name")
            name = prev[:reuse]
            start = p
            while not name.endswith(b"\x02"):
                demand(p < end, "Compressed name runs past stream")
                code = encoded[p]
                if code == 1:
                    demand(p + 2 <= end, "Literal escape past stream")
                    name += encoded[p + 1:p + 2]
                    p += 2
                elif code == 2:
                    name += b"\x02"
                    p += 1
                elif code == 3:
                    demand(p + 2 <= end and p + 2 + encoded[p + 1] <= end, "Raw run past stream")
                    name += encoded[p + 2:p + 2 + encoded[p + 1]]
                    p += 2 + encoded[p + 1]
                else:
                    demand(code >= 6, "Unexpected control byte in name text")
                    name += tokens[code - 6]
                    p += 1
            tag = None
            if word & 0x40:
                demand(p + 2 <= end, "Name tag past stream")
                tag = uint(encoded, p, 2, big=True)
                p += 2
            trailer = None
            if word & 0x80:
                trailer = 0
                shift = 0
                while True:
                    demand(p < end, "Name trailer past stream")
                    trailer |= (encoded[p] & 0x7F) << shift
                    shift += 7
                    p += 1
                    if encoded[p - 1] & 0x80 == 0:
                        break
            results.append({"nameID": i, "text": name[:-1].decode("latin-1"), "byteStart": start,
                            "reuse": reuse, "area": word >> 8, "tag": tag, "trailer": trailer,
                            "reliable": True})
            prev = name
        demand(p == end, "Compressed names not consumed exactly")
        starts = {r["byteStart"] for r in results if r["reuse"] == 0}
        for i in range(h["anchors"]):
            demand(uint(b, h["anchor_offset"] + i * 12 + 8, big=True) in starts,
                   "Search anchor is not a name start")
        return results

    @staticmethod
    def table(b: bytes, section: Section) -> dict:
        h = NameDecoder._header(b, section)
        count, anchors = h["count"], h["anchors"]
        anchor_offset, dictionary_count = h["anchor_offset"], h["dictionary_count"]
        dictionary_offset, encoded_offset, encoded_size = h["dictionary_offset"], h["encoded_offset"], h["encoded_size"]

        entries: list[dict] = []
        tokens = NameDecoder._tokens(b, h)
        encoded = b[encoded_offset:encoded_offset + encoded_size]
        names = NameDecoder.decode_all(b, section) if "word_offset" in h else []
        by_start = {n["byteStart"]: n["text"] for n in names if n["reuse"] == 0}

        def readable(chunk: bytes) -> str:
            end = chunk.find(0)
            data = chunk if end == -1 else chunk[:end]
            return "".join(chr(v) if 32 <= v < 127 else "<%02X>" % v for v in data)

        for i in range(anchors):
            p = anchor_offset + i * 12
            relative = uint(b, p + 8, big=True)
            demand(relative < encoded_size, "Search anchor outside compressed names")
            decoded = by_start[relative] if names else NameDecoder._decode_from(encoded, tokens, relative)
            entries.append({"offset": section.offset + 20 + p, "label": f"Search anchor {i}",
                            "value": f"{readable(b[p:p + 8])} → encoded +{relative} ⇒ {decoded}",
                            "decodedName": decoded, "decodedComplete": decoded is not None})
        for n in names:
            entries.append({"offset": section.offset + 20 + encoded_offset + n["byteStart"],
                            "label": f"Name {n['nameID']}", "value": n["text"]})
        for i in range(dictionary_count):
            p = dictionary_offset + i * 10
            entries.append({"offset": section.offset + 20 + p, "label": "Token %02X" % (i + 6),
                            "value": readable(b[p:p + 10])})
        return {"offset": section.offset, "section": section.name, "declaredNames": count,
                "encodedOffset": section.offset + 20 + encoded_offset, "encodedSize": encoded_size,
                "entries": entries}

    @staticmethod
    def decode(disc, item) -> list:
        if not (disc.content_is_verified or disc.knownMap):
            return []
        out = []
        for s in disc.inspect(item).sections:
            if s.name in ("ZE-NAMEN", "LOCAL POIS") and s.missing == 0:
                out.append(NameDecoder.table(disc.read(item.offset + s.offset + 20, s.size - 20), section=s))
        return out

    # Street name IDs on links (see associations()) index into the same declared-name
    # list that decode_all walks.
    @staticmethod
    def street_names_by_id(b: bytes, section: Section) -> dict[int, dict]:
        return {r["nameID"]: r for r in NameDecoder.decode_all(b, section)}
