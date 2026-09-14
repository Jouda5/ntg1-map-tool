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

    # Codes 6-255 in the compressed-name stream reference the 250-entry dictionary
    # (fragment text, e.g. " BULEVAR", " ULICA"); a dictionary entry's own 0x02 byte
    # ends that fragment early. Code 1 is a literal-character escape: the very next
    # byte is a raw ASCII character (not a dictionary index), used whenever no fragment
    # happens to start with the letter a name needs. Confirmed independently across two
    # languages/dictionaries -- byte 66 -> 'B' resolves "BELGRAD", "BEOGRAD-CUKARICA",
    # "BLOK", and "OMLADINSKIH BRIGADA" in Belgrade; byte 74 -> 'J' resolves Monaco's
    # "BOSIO, RUE JOSEPH-FRANCOIS" (Joseph-Francois Bosio) -- i.e. chr(byte), plain
    # ASCII identity. Codes 0 and 2-5 are hard name-boundary markers (contribute no
    # text); a run of several adjacent boundary codes is one boundary, not several
    # (confirmed: Belgrade's "PALILULA" / "RAKOVICA" and "OBRENOVACKI DRUM" /
    # "OMLADINSKIH..." pairs each split cleanly this way). With this, every search
    # anchor in Belgrade (16/16) and Monaco (18/18) now decodes to a complete,
    # geographically-verified name with zero leftover artifacts. What is NOT yet cracked:
    # escape bytes outside printable ASCII (e.g. anchor "BLOK <E2><E1>"'s trailing pair)
    # -- likely an accented/extended character via a different codepage -- and how a
    # non-anchor name's boundary is reached when walking the stream from scratch (i.e.
    # locating an arbitrary declared name that isn't one of the verified anchors).
    @staticmethod
    def _decode_from(encoded: bytes, dictionary: list, start: int) -> tuple[Optional[str], bool]:
        """Returns (text, complete). complete=False means decoding ran into a byte
        outside printable ASCII right after a code-1 escape (an unresolved extended
        character) -- the only case that isn't a clean stop."""
        out = []
        p = start
        complete = True
        while p < len(encoded):
            code = encoded[p]
            if code == 1:
                p += 1
                if p >= len(encoded):
                    break
                nb = encoded[p]
                p += 1
                if 32 <= nb < 127:
                    out.append(chr(nb))
                    continue
                out.append("<%02X>" % nb)
                complete = False
                break
            if code < 6:
                break
            p += 1
            entry = dictionary[code - 6]
            stopped = False
            for ch in entry:
                if ch in (0x00, 0x02):
                    stopped = ch == 0x02
                    break
                out.append(chr(ch) if 32 <= ch < 127 else "<%02X>" % ch)
            if stopped:
                break
        return "".join(out) or None, complete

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
        return {"count": count, "anchors": anchors, "anchor_offset": anchor_offset,
                "dictionary_count": dictionary_count, "dictionary_offset": dictionary_offset,
                "encoded_offset": encoded_offset, "encoded_size": encoded_size}

    # Best-effort walk of the WHOLE compressed stream (not just verified anchor
    # offsets), using the same escape + boundary rules as _decode_from. This is NOT
    # trustworthy in general: a byte-for-byte-correct walk can still find name
    # boundaries in the wrong place (proven on Belgrade: it finds 248 names against
    # 243 declared, and one of the 5 extras is a garbled duplicate immediately before
    # the real, anchor-verified "KRALJICE NATALIJE, ULICA"). So every entry here is
    # marked reliable=True ONLY when its own byte offset exactly matches a verified
    # search anchor; everything else is a best-effort guess that may be wrong, mis-
    # placed, or a fragment of a neighboring name -- shown anyway, clearly hedged, so
    # partial information beats nothing while the general grammar stays unsolved.
    @staticmethod
    def decode_sequential(b: bytes, section: Section) -> list[dict]:
        h = NameDecoder._header(b, section)
        dictionary = [b[h["dictionary_offset"] + i * 10: h["dictionary_offset"] + i * 10 + 10]
                      for i in range(h["dictionary_count"])]
        encoded = b[h["encoded_offset"]:h["encoded_offset"] + h["encoded_size"]]
        anchor_positions = set()
        for i in range(h["anchors"]):
            p = h["anchor_offset"] + i * 12
            anchor_positions.add(uint(b, p + 8, big=True))

        results: list[dict] = []
        current: list[str] = []
        p = 0
        start_pos = 0
        need_start = False  # true once a boundary has been seen but the next name's
                             # real first byte (its true byteStart) hasn't been reached yet

        def flush():
            text = "".join(current)
            if text or results:
                results.append({"nameID": len(results), "text": text or None,
                                 "byteStart": start_pos, "reliable": start_pos in anchor_positions})

        while p < len(encoded):
            code = encoded[p]
            if code == 1 and p + 1 < len(encoded) and 32 <= encoded[p + 1] < 127:
                if need_start:
                    flush()
                    current = []
                    start_pos = p
                    need_start = False
                current.append(chr(encoded[p + 1]))
                p += 2
                continue
            if code < 6:
                need_start = True
                p += 1
                continue
            if need_start:
                flush()
                current = []
                start_pos = p
                need_start = False
            entry = dictionary[code - 6]
            stopped = False
            for ch in entry:
                if ch in (0x00, 0x02):
                    stopped = ch == 0x02
                    break
                current.append(chr(ch) if 32 <= ch < 127 else "<%02X>" % ch)
            p += 1
            if stopped:
                need_start = True
        if current or need_start:
            flush()
        return [r for r in results if r["text"]]

    # These are verified table boundaries, not a complete compressed-name grammar.
    @staticmethod
    def table(b: bytes, section: Section) -> dict:
        h = NameDecoder._header(b, section)
        count, anchors = h["count"], h["anchors"]
        anchor_offset, dictionary_count = h["anchor_offset"], h["dictionary_count"]
        dictionary_offset, encoded_offset, encoded_size = h["dictionary_offset"], h["encoded_offset"], h["encoded_size"]

        entries: list[dict] = []
        dictionary = [b[dictionary_offset + i * 10: dictionary_offset + i * 10 + 10] for i in range(dictionary_count)]
        encoded = b[encoded_offset:encoded_offset + encoded_size]

        def readable(chunk: bytes) -> str:
            end = chunk.find(0)
            data = chunk if end == -1 else chunk[:end]
            return "".join(chr(v) if 32 <= v < 127 else "<%02X>" % v for v in data)

        for i in range(anchors):
            p = anchor_offset + i * 12
            relative = uint(b, p + 8, big=True)
            demand(relative < encoded_size, "Search anchor outside compressed names")
            decoded, complete = NameDecoder._decode_from(encoded, dictionary, relative)
            if not decoded:
                suffix = " ⇒ (needs preceding name -- undecoded prefix-reuse)"
            elif complete:
                suffix = f" ⇒ {decoded}"
            else:
                suffix = f" ⇒ {decoded}… (cut off by undecoded prefix-reuse)"
            entries.append({"offset": section.offset + 20 + p, "label": f"Search anchor {i}",
                            "value": f"{readable(b[p:p + 8])} → encoded +{relative}{suffix}",
                            "decodedName": decoded, "decodedComplete": complete})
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

    # Street name IDs on links (see associations()) index into the SAME declared-name
    # list as ZE-NAMEN's compressed stream. Best-effort only -- see decode_sequential.
    @staticmethod
    def street_names_by_id(b: bytes, section: Section) -> dict[int, dict]:
        return {r["nameID"]: r for r in NameDecoder.decode_sequential(b, section)}
