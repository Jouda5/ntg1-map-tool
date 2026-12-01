"""LOCAL POIS section: POI names/addresses, categories, positions and road links.

Verified on every intact LOCAL POIS section on the disc (2,812 sections, 3,040,978
POIs): each text stream is consumed byte-exactly and every 16-POI record block
exactly fills the space up to the next block offset. See docs/POI-DECODING.md.
"""
from __future__ import annotations

from .core import Section, demand, signed32, uint
from .names import NameDecoder

# Text fields that follow a POI name, in stream order, keyed by their flag bit
# (high byte of the POI's word). Bit 0x20 never occurs on the disc.
POI_FIELDS = ((0x01, "postcode"), (0x02, "city"), (0x04, "street"), (0x08, "houseNumber"),
              (0x10, "phone"), (0x20, "field20"), (0x40, "brand"), (0x80, "extra"))


# Category ID -> English label, as stored in the category table of ED722a.LIT
# (each entry: u16 ID, u16 length, label). Every category used by any LOCAL POIS
# section on the disc is listed; 74 is defined but never used.
CATEGORY_NAMES = {
    1: "MOTORWAY ACCESS", 2: "M-WAY JUNCTION", 5: "CAR RENTAL", 7: "STATION", 9: "LIBRARY",
    10: "POST OFFICE", 11: "BUS STATION", 12: "CASINO", 13: "HIST. MONUMENT", 15: "SHOPPING CENTRE",
    16: "ICE SKATING", 17: "FERRY/AUTORAIL", 18: "AIRPORT", 21: "PARK/RECREATION", 22: "ATM CASH",
    24: "LAW COURT", 25: "COMPANY BRANCH", 27: "GOLF COURSE", 29: "HOTEL/MOTEL", 30: "CINEMA",
    31: "HOSPITAL", 32: "GROCERY STORE", 33: "EXHIBITION CENTRE", 34: "MUSEUM", 37: "AERODROME",
    38: "PARK & RIDE", 39: "M.-S. CAR PARK", 40: "CAR PARK", 41: "LOCAL TRAIN", 44: "REST AREA",
    45: "POLICE STATION", 46: "RESTAURANT", 47: "SCHOOL", 50: "SKI RESORT", 51: "WINERY",
    52: "BOWLING CENTRE", 53: "ACTIVE SPORTS", 54: "STADIUM/ARENA", 55: "CITY HALL",
    56: "PETROL STATION", 57: "THEATRE", 58: "TOURIST INFO", 59: "TOURIST SITE", 60: "UNIV./COLLEGE",
    62: "AMUSEMENT PARK", 63: "MARINA", 68: "NIGHTLIFE", 69: "MERCEDES-BENZ DEALER", 72: "BORDER XING",
    73: "M-WAY SERVICES", 74: "PARKING FACIL.", 93: "EMBASSY",
}

# Restaurant (category 46) cuisine ID -> English label, from the cuisine table in
# ED722a.LIT (same entry format). A restaurant's "extra" field holds this ID as a
# bare number; the match was checked against restaurant names for every value in use
# (9 = trattorias/pizzerias, 27 = McDonald's/Burger King, 3 = China/wok, ...).
CUISINE_NAMES = {
    1: "AMERICAN CUISINE", 2: "CALIFORNIAN CUISINE", 3: "CHINESE CUISINE",
    4: "CONTINENTAL CUISINE", 5: "FRENCH CUISINE", 6: "GERMAN CUISINE", 7: "GREEK CUISINE",
    8: "INDIAN CUISINE", 9: "ITALIAN CUISINE", 10: "JAPANESE CUISINE", 11: "MEXICAN CUISINE",
    12: "OTHER TYPES OF CUISINE", 13: "SEAFOOD", 14: "THAI CUISINE", 15: "VEGETARIAN CUISINE",
    16: "VIETNAMESE CUISINE", 18: "AUSTRIAN CUISINE", 19: "BARBECUE", 20: "BELGIAN CUISINE",
    22: "BREWERY PUB", 23: "BRITISH CUISINE", 24: "CAJUN/CARIBBEAN CUISINE", 25: "DUTCH CUISINE",
    26: "EAST EUROPEAN CUISINE", 27: "FAST FOOD", 28: "GRILL", 29: "HAWAIIAN/POLY. CUISINE",
    30: "HUNGARIAN CUISINE", 31: "INDONES./MALAYS. CUISINE", 32: "JEWISH/KOSHER CUISINE",
    33: "KOREAN CUISINE", 34: "LATIN AMERICAN CUISINE", 35: "MALTESE CUISINE",
    36: "MIDDLE EASTERN CUISINE", 37: "FILIPINO CUISINE", 38: "POLISH CUISINE",
    39: "PORTUGUESE CUISINE", 40: "RUSSIAN CUISINE", 41: "SANDWICHES", 42: "SCANDINAVIAN CUISINE",
    43: "SOUTH AMERICAN CUISINE", 44: "S. EAST ASIAN CUISINE", 45: "TEX-MEX CUISINE",
    46: "SURINAMESE CUISINE", 47: "SPANISH CUISINE", 48: "STEAK HOUSE", 49: "SWISS CUISINE",
    50: "TURKISH CUISINE", 51: "AFRICAN CUISINE", 52: "CANADIAN CUISINE",
    53: "INTERNATIONAL CUISINE", 54: "BOHEMIAN CUISINE", 55: "BALKAN CUISINE",
    56: "FINNISH CUISINE", 57: "AUSTRALIAN CUISINE", 73: "SNACKS & BEVERAGES", 101: "NIGHTLIFE",
    102: "COFFEE SHOP",
}

# Rest area (category 44) "64=N" value -> type. INFERRED from POI names only: no value
# table for it was found in ED722a.LIT (its attribute list does name a "rest area type").
REST_AREA_TYPES = {
    2: "PARKING ONLY",           # PARKPLATZ ..., P52
    3: "REST AREA",              # RASTPLATZ ..., P3, AIRE
    4: "SERVICE AREA",           # RASTSTATION, LKW-HOF, M-RAST
    5: "SCENIC VIEWPOINT",       # MIRADOR, PARC, AIRE DE REPOS (only 19 on the disc)
}


def subcategory(category: int, extra: str | None) -> dict | None:
    """Sub-type carried in a POI's "extra" field: a comma-separated list whose bare
    number is the restaurant cuisine and whose "64=N" item is the rest-area type.
    Other keyed items ($R=1 on golf/restaurants, $2=0/1 on petrol stations) are
    not decoded and stay in the raw field."""
    if not extra:
        return None
    for item in extra.split(","):
        if category == 46 and item.isdigit():
            cid = int(item)
            return {"id": cid, "name": CUISINE_NAMES.get(cid), "kind": "cuisine", "inferred": False}
        if category == 44 and item.startswith("64=") and item[3:].isdigit():
            tid = int(item[3:])
            return {"id": tid, "name": REST_AREA_TYPES.get(tid), "kind": "rest area type", "inferred": True}
    return None


class PoiDecoder:
    @staticmethod
    def _header(b: bytes) -> dict:
        demand(len(b) >= 1160 and uint(b, 0, 2, big=True) == 9, "Unsupported LOCAL POIS header")
        count = uint(b, 4, big=True)
        h = {
            "count": count,
            "text_offset": uint(b, 8, big=True) - 20, "text_size": uint(b, 12, big=True),
            "word_offset": uint(b, 16, big=True) - 20, "word_size": uint(b, 20, big=True),
            "dictionary_offset": uint(b, 46, big=True) - 20, "dictionary_count": uint(b, 44, 2, big=True),
            "record_offset": uint(b, 56, big=True) - 20, "record_size": uint(b, 60, big=True),
            "block_count": uint(b, 64, big=True),
            "block_table_offset": uint(b, 68, big=True) - 20, "block_table_size": uint(b, 72, big=True),
        }
        demand(h["word_size"] == 2 * count, "POI word table size")
        demand(h["dictionary_count"] == 250, "POI dictionary size")
        demand(h["block_count"] == (count + 15) // 16 and h["block_table_size"] == 3 * h["block_count"],
               "POI block table size")
        for key in ("text", "word", "record", "block_table"):
            off = h[key + "_offset"]
            size = h[key + "_size"]
            demand(0 <= off and off + size <= len(b), f"POI {key} region bounds")
        return h

    @staticmethod
    def reference_points(b: bytes) -> list[dict]:
        return [{"x": signed32(b, 76 + 10 * i), "y": signed32(b, 80 + 10 * i),
                 "word": uint(b, 84 + 10 * i, 2, big=True)} for i in range(4)]

    # Names are front-coded exactly like ZE-NAMEN (reuse = low byte of the word);
    # each flagged field is a separate, non-front-coded string with the same codes.
    @staticmethod
    def _texts(b: bytes, h: dict) -> list[dict]:
        tokens = NameDecoder._tokens(b, h)
        encoded = b[h["text_offset"]:h["text_offset"] + h["text_size"]]
        end = len(encoded)
        p = 0

        def read(prefix: bytes) -> bytes:
            nonlocal p
            s = prefix
            while not s.endswith(b"\x02"):
                demand(p < end, "POI text runs past stream")
                code = encoded[p]
                if code == 1:
                    s += encoded[p + 1:p + 2]
                    p += 2
                elif code == 2:
                    s += b"\x02"
                    p += 1
                elif code == 3:
                    s += encoded[p + 2:p + 2 + encoded[p + 1]]
                    p += 2 + encoded[p + 1]
                else:
                    demand(code >= 6, "Unexpected control byte in POI text")
                    s += tokens[code - 6]
                    p += 1
            return s

        out = []
        prev = b""
        for i in range(h["count"]):
            word = uint(b, h["word_offset"] + 2 * i, 2, big=True)
            reuse = word & 0xFF
            demand(reuse <= len(prev), "POI name reuse longer than previous name")
            name = read(prev[:reuse])
            prev = name
            fields = {}
            for bit, key in POI_FIELDS:
                if word >> 8 & bit:
                    fields[key] = read(b"")[:-1].decode("latin-1")
            out.append({"name": name[:-1].decode("latin-1"), "fields": fields})
        demand(p == end, "POI text not consumed exactly")
        return out

    @staticmethod
    def reference_extension(raw: bytes, *, global_references: bool = False) -> dict:
        """Decode the v37 paired-width subset, preserving all bytes for a writer.

        Unknown controls/layouts are opaque; partial interpretations never escape.
        Reference order is storage order, not established travel or access order.
        """
        demand(len(raw) >= 4 and uint(raw, 0, 2, big=True) == len(raw), "POI extension size")
        count = uint(raw, 2, 2, big=True)
        result = {"rawHex": raw.hex(), "referenceCount": count, "status": "decoded", "references": []}

        def opaque(reason: str) -> dict:
            return {**result, "status": "opaque", "reason": reason, "references": []}

        p = 4
        for group in range(0, count, 2):
            if p >= len(raw):
                return opaque("missing control")
            control = raw[p]
            p += 1
            if group + 1 == count and control & 0xF0:
                return opaque("unused control nibble")
            for slot in range(min(2, count - group)):
                nibble = control >> (4 * slot) & 15
                if nibble & 8:
                    return opaque("unknown control bit")
                pw, ow = 1 + (nibble & 3), 1 + (nibble >> 2 & 1)
                if p + pw + ow > len(raw):
                    return opaque("reference bounds")
                prefix = uint(raw, p, pw, big=True)
                result["references"].append({"byteOffset": p, "linkBlock": None if global_references else prefix,
                                             "linkPrefix": prefix, "linkPrefixBytes": pw,
                                             "linkOffset": uint(raw, p + pw, ow, big=True), "linkOffsetBytes": ow})
                p += pw + ow
        if p != len(raw):
            return opaque("unconsumed bytes")
        return result

    # Record: flags, link flags, dx, dy, z, [extra], cityNameID, link, [extension].
    #   flags bits 1:0 / 3:2  width-1 of the signed dx / dy offset (1-4 bytes)
    #   flags bit 4           z is 2 bytes instead of 1
    #   flags bits 6:5        reference point (header offset 76, 4 x 10 bytes)
    #   flags bit 7           one extra byte after z (meaning unknown)
    #   link bit 0            first city-associated value is 2 bytes instead of 1.
    #                         A name ID locally; global meaning remains unverified.
    #   link bit 1            raw cityReferenceExtra u16 follows (GLOBAL POIS; unknown meaning)
    #   LOCAL link bit 4     offset width minus 1; block is always one byte.
    #                         Short references are block:u8 + offset:u8, not a bare u16.
    #   GLOBAL bits 3:2      global vector-block ID width minus 1 (big-endian).
    #   GLOBAL bit 4         offset width minus 1, as for local references.
    #                         Offset is relative to the vector section start.
    #   link bit 7            extension: u16 size, u16 reference count, paired-width controls
    @staticmethod
    def _records(b: bytes, h: dict, *, global_references: bool = False) -> list[dict]:
        refs = PoiDecoder.reference_points(b)
        base = h["record_offset"]
        offsets = [int.from_bytes(b[h["block_table_offset"] + 3 * i:h["block_table_offset"] + 3 * i + 3], "big")
                   for i in range(h["block_count"])] + [h["record_size"]]

        def signed(p: int, n: int) -> int:
            v = int.from_bytes(b[p:p + n], "big")
            return v - (1 << (8 * n)) if v >> (8 * n - 1) else v

        out = []
        for block in range(h["block_count"]):
            p = base + offsets[block]
            end = base + offsets[block + 1]
            n = min(16, h["count"] - 16 * block)
            categories = b[p:p + n]
            p += n
            for j in range(n):
                demand(p + 2 <= end, "POI record past block")
                flags, link_flags = b[p], b[p + 1]
                p += 2
                wx, wy, wz = 1 + (flags & 3), 1 + (flags >> 2 & 3), 1 + (flags >> 4 & 1)
                dx = signed(p, wx)
                dy = signed(p + wx, wy)
                z = int.from_bytes(b[p + wx + wy:p + wx + wy + wz], "big")
                p += wx + wy + wz
                record_extra = None
                if flags & 0x80:
                    demand(p < end, "POI extra byte past block")
                    record_extra = b[p]
                    p += 1
                wc = 2 if link_flags & 1 else 1
                city = int.from_bytes(b[p:p + wc], "big")
                p += wc
                city_reference_extra = None
                if link_flags & 2:
                    demand(p + 2 <= end, "POI city extra past block")
                    city_reference_extra = uint(b, p, 2, big=True)
                    p += 2
                if global_references:
                    pw, ow = 1 + (link_flags >> 2 & 3), 1 + (link_flags >> 4 & 1)
                else:
                    demand(link_flags & 0x0E == 0, "Unsupported local POI reference flags")
                    pw, ow = 1, 1 + (link_flags >> 4 & 1)
                demand(p + pw + ow <= end, "POI reference past block")
                link_prefix = int.from_bytes(b[p:p + pw], "big") if pw else None
                link_offset = uint(b, p + pw, ow, big=True)
                p += pw + ow
                link_block = link_prefix if not global_references else None
                extension = 0
                reference_extension = None
                if link_flags & 0x80:
                    extension = uint(b, p, 2, big=True)
                    demand(extension >= 4, "POI extension size")
                    demand(p + extension <= end, "POI extension past block")
                    reference_extension = PoiDecoder.reference_extension(b[p:p + extension], global_references=global_references)
                    p += extension
                demand(p <= end, "POI record past block")
                ref = refs[flags >> 5 & 3]
                out.append({"category": categories[j], "categoryName": CATEGORY_NAMES.get(categories[j]),
                            "x": ref["x"] + dx, "y": ref["y"] + dy,
                            "reference": flags >> 5 & 3, "z": z, "recordExtra": record_extra, "cityNameID": city,
                            "cityReferenceExtra": city_reference_extra,
                            "linkBlock": link_block, "linkPrefix": link_prefix, "linkPrefixBytes": pw,
                            "linkOffset": link_offset,
                            "extensionBytes": extension, "referenceExtension": reference_extension,
                            "flags": flags, "linkFlags": link_flags})
            demand(p == end, "POI block not filled exactly")
        return out

    @staticmethod
    def decode(b: bytes, *, global_references: bool = False) -> list[dict]:
        h = PoiDecoder._header(b)
        texts = PoiDecoder._texts(b, h)
        records = PoiDecoder._records(b, h, global_references=global_references)
        return [{"poiID": i, **t, **r, "subcategory": subcategory(r["category"], t["fields"].get("extra"))}
                for i, (t, r) in enumerate(zip(texts, records))]

    # Country-level POIs (motorway exits/junctions/services, border crossings, airports)
    # live in ED722_<n>.poi members, each holding one GLOBAL POIS section in the same
    # format. Their linkPrefix is a global vector-block ID (section header +52),
    # not a member-local block ordinal. Cross-member navigation is not resolved here.
    @staticmethod
    def decode_global(disc) -> list[dict]:
        out = []
        for item in sorted((m for m in disc.members if m.kind == "poi"), key=lambda m: m.name):
            for section in disc.inspect(item).sections:
                if section.name != "GLOBAL POIS" or section.missing:
                    continue
                for poi in PoiDecoder.decode(disc.read(item.offset + section.offset + 20, section.size - 20),
                                             global_references=True):
                    poi["source"] = item.name
                    out.append(poi)
        return out

    @staticmethod
    def decode_item(disc, item, sections: list[Section]) -> list[dict]:
        section = next((s for s in sections if s.name == "LOCAL POIS" and s.missing == 0), None)
        if section is None:
            return []
        return PoiDecoder.decode(disc.read(item.offset + section.offset + 20, section.size - 20))
