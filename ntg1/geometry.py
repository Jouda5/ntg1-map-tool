"""Port of explorer/Sources/Geometry.swift — ED722 projection, vector-block
node/link decoding, and cross-block topology resolution."""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Optional

from .core import Item, Section, ascii_str, demand, hex_str, signed32, uint


class ED722Projection:
    identifier = "ED722-angular-v1"
    maximumLatitude = 85.0511287798066

    @staticmethod
    def geographic(x: float, y: float) -> tuple[float, float]:
        return (x / 72000, y * 0.000009)

    @staticmethod
    def native_lonlat(longitude: float, latitude: float) -> tuple[float, float]:
        return (longitude * 72000, latitude / 0.000009)

    @classmethod
    def is_valid(cls, x: float, y: float) -> bool:
        lon, lat = cls.geographic(x, y)
        return math.isfinite(lon) and math.isfinite(lat) and abs(lon) <= 180 and abs(lat) <= cls.maximumLatitude

    @classmethod
    def world(cls, x: float, y: float) -> tuple[float, float]:
        lon, lat = cls.geographic(x, y)
        latitude = min(cls.maximumLatitude, max(-cls.maximumLatitude, lat)) * math.pi / 180
        return ((lon + 180) / 360, 0.5 + math.log(math.tan(math.pi / 4 + latitude / 2)) / (2 * math.pi))

    @classmethod
    def native_world(cls, wx: float, wy: float) -> tuple[float, float]:
        longitude = wx * 360 - 180
        latitude = math.atan(math.sinh((wy - 0.5) * 2 * math.pi)) * 180 / math.pi
        return cls.native_lonlat(longitude, latitude)

    @staticmethod
    def recognizes(header: bytes, name: str) -> bool:
        return (len(header) >= 100 and TileBounds.header(header) is not None
                and name.startswith("ED722_") and ascii_str(header[28:33]) == "ED722")


@dataclass
class TileBounds:
    minX: int
    minY: int
    maxX: int
    maxY: int

    def contains(self, x: float, y: float) -> bool:
        return self.minX <= x <= self.maxX and self.minY <= y <= self.maxY

    def to_json(self) -> dict:
        return {"minX": self.minX, "minY": self.minY, "maxX": self.maxX, "maxY": self.maxY}

    @staticmethod
    def header(data: bytes) -> Optional["TileBounds"]:
        if len(data) < 100 or ascii_str(data[0:16]).strip() != "XAC HEADER" or uint(data, 20, 2, big=True) != 9:
            return None
        bounds = TileBounds(signed32(data, 84), signed32(data, 88), signed32(data, 92), signed32(data, 96))
        return bounds if bounds.minX <= bounds.maxX and bounds.minY <= bounds.maxY else None


@dataclass
class VectorBlockMetric:
    """ED722 v3 header field, validated on every source vector block. Its use in
    local routing quantities remains unresolved; geometry exports keep it explicit."""
    sectionOffset: int
    minimumY: int
    maximumY: int
    latitudeMidpointY: int
    horizontalScaleQ15: int

    @property
    def horizontalScale(self) -> float:
        return self.horizontalScaleQ15 / 32768

    @staticmethod
    def decode(payload: bytes, section_offset: int) -> "VectorBlockMetric":
        demand(len(payload) >= 28 and uint(payload, 0, 2, big=True) == 3, "Invalid vector metric header")
        low, high = signed32(payload, 8), signed32(payload, 16)
        demand(low <= high, "Unordered vector metric latitude bounds")
        return VectorBlockMetric(sectionOffset=section_offset, minimumY=low, maximumY=high,
                                  latitudeMidpointY=low + (high - low) // 2,
                                  horizontalScaleQ15=uint(payload, 2, 2, big=True))

    def to_json(self) -> dict:
        return {"sectionOffset": self.sectionOffset, "minimumY": self.minimumY, "maximumY": self.maximumY,
                "latitudeMidpointY": self.latitudeMidpointY, "horizontalScaleQ15": self.horizontalScaleQ15,
                "horizontalScale": self.horizontalScale}


@dataclass
class MapPoint:
    x: int
    y: int
    sectionOffset: int
    recordOffset: int
    # Experimental: for extended-coordinate (6-byte) nodes, the first metadata
    # word after the coordinates. Two constant values recur identically across
    # independent tiles (Belgrade + Nice/Monaco) and correlate with real OSM
    # `layer` tag sign: 0x1100 with mean layer +0.51 (elevated/bridge-like),
    # 0x0f00 with mean layer -0.50 (depressed/tunnel-like) -- see
    # webapp/analysis/ (removed; see git history before 2026-12)node_metadata*.py. Not a confirmed vendor field.
    gradeHint: Optional[str] = None

    def to_json(self) -> dict:
        return {"x": self.x, "y": self.y, "sectionOffset": self.sectionOffset, "recordOffset": self.recordOffset,
                "gradeHint": self.gradeHint}


@dataclass
class MapEdge:
    from_: int
    to: int
    recordOffset: int
    crossBlock: bool = False
    nameIDs: list = field(default_factory=list)
    attributeWords: list = field(default_factory=list)
    reverseRecordOffset: Optional[int] = None
    payloadReferenceOffset: Optional[int] = None
    attributeDecoding: Optional[dict] = None
    # Experimental: derived from bits 29+25 of the shared attribute dictionary word.
    # Empirically correlated (Spearman r=-0.65, n=2735) against real OSM road class
    # in Belgrade (ED722_CS0Y_1.xac) -- see webapp/analysis/ (removed; see git history before 2026-12). Not a confirmed field
    # from vendor documentation; treat as a rendering hint, not ground truth.
    roadTier: Optional[int] = None
    # Experimental: derived from bits 7,6,5 of the shared attribute dictionary word.
    # Empirically correlated (Spearman r=-0.56, n=2686) against real OSM maxspeed
    # tags in Belgrade -- lower value = higher observed speed, matching the shape
    # of NAVSTREETS' Speed Category domain (1=fastest..8=slowest). Not a confirmed
    # field from vendor documentation.
    speedCategory: Optional[int] = None
    # Experimental: bits 12 and 17 of the shared attribute dictionary word, read
    # together. bit12 alone was cross-checked against real OSM lanes tags on two
    # independent tiles (bit12=1 -> single-lane-per-direction in 65-93% of
    # matches, bit12=0 -> multi-lane in 85-95%). bit17 is a newer, single-tile
    # (Belgrade) finding: it orders real lane counts even better alone (Spearman
    # r=+0.53 vs bit12's r=-0.48), and the two bits are strongly complementary
    # -- (bit12=1,bit17=0) medians 2 lanes skewed toward 1-2, (bit12=0,bit17=0)
    # medians 2 skewed toward 2-3, (bit12=0,bit17=1) medians 3 skewed toward
    # 3-4+ -- matching the *shape* of NAVSTREETS' 3-value Lane Category domain
    # (1 / 2-3 / 4+), though boundaries overlap and this isn't a confirmed
    # vendor field. The fourth combination (bit12=1,bit17=1) was never observed
    # in this data.
    laneHint: Optional[str] = None
    # Unconfirmed "potential one-way" lean: bit 16 of the shared attribute
    # dictionary word. bit16=False matched real OSM oneway status 93-95% of the
    # time across 3 independent cities (Belgrade/Nice/Berlin); the inverse
    # (bit16=True -> bidirectional) was much weaker and inconsistent (39-69%),
    # and correlation with roadTier flips sign between cities -- so this is a
    # real, reproducible lean, not a confirmed Direction-of-Travel field.
    bit16: Optional[bool] = None
    # Newer, Belgrade-only (not yet cross-city-checked) direction-of-travel lean.
    # NAVSTREETS' real DIR_TRAVEL field is 3-valued (F/T/B -- forward-only,
    # reverse-only, both) per real NAVTEQ source data (github.com/geofabrik/
    # morituri, plugins/navteq/navteq2osm_tag_parser.hpp). In practice OSM
    # mappers essentially never use the reversed (T) tag -- they reverse the
    # way's own geometry instead -- so only "any restriction" vs "none" is
    # testable against real ground truth, not which end is restricted.
    # bit10 orders that better than bit16 alone in Belgrade (phi=+0.52 vs
    # bit16's -0.46) and the two bits are mostly opposite of each other
    # (agree only 20% of the time) -- combined, oneway rate was 98% at
    # (bit10=1,bit16=0), 87% at (1,1), 69% at (0,0), 45% at (0,1). Shown as an
    # ordinal lean, not a replacement for bit16's own already cross-city-
    # checked hedge.
    dirTravelHint: Optional[str] = None
    # Unconfirmed "potential Multiply Digitised" lean (NAVSTREETS Sec. 6.1.73):
    # a >3m physical median means opposing carriageways are digitized as two
    # separate, nearby, roughly-parallel links instead of one link with a
    # Divider flag. bit13=True enriched 4-20x for a geometrically-detected
    # parallel-edge partner across 3 independent cities (Belgrade 15%->56%,
    # Nice 8%->49%, Berlin 2%->43%), independent of laneHint. Precision and
    # recall both vary by city -- not confirmed, but the direction is
    # consistent everywhere tested.
    multiplyDigitisedHint: Optional[bool] = None
    # Decoded text for each of nameIDs, from NameDecoder.street_names_by_id (exact
    # ZE-NAMEN grammar -- see names.py::decode_all).
    streetNames: list = field(default_factory=list)
    # Raw ETA-KOSTEN lookup, structural only. `costPrimaryIndex` is an empirical
    # formula (top 3 address bits from the shared attribute word's bits
    # 10-12/0-2/5-7) into the 512-entry primary cost table; `costPrimaryValue`
    # is the raw u32 stored there. Neither the index formula's real meaning nor
    # the value's unit/routing role is confirmed -- see ntg/costs.py.
    costPrimaryIndex: Optional[int] = None
    costPrimaryValue: Optional[int] = None

    def to_json(self) -> dict:
        return {"from": self.from_, "to": self.to, "recordOffset": self.recordOffset,
                "crossBlock": self.crossBlock, "nameIDs": self.nameIDs,
                "attributeWords": self.attributeWords, "reverseRecordOffset": self.reverseRecordOffset,
                "payloadReferenceOffset": self.payloadReferenceOffset,
                "attributeDecoding": self.attributeDecoding, "roadTier": self.roadTier,
                "speedCategory": self.speedCategory, "laneHint": self.laneHint, "bit16": self.bit16,
                "dirTravelHint": self.dirTravelHint,
                "multiplyDigitisedHint": self.multiplyDigitisedHint, "streetNames": self.streetNames,
                "costPrimaryIndex": self.costPrimaryIndex, "costPrimaryValue": self.costPrimaryValue}


class PayloadReference:
    @staticmethod
    def target_word(first_word: int, descriptor_word: int) -> Optional[int]:
        demand(0 <= first_word <= 65535 and descriptor_word >= 10, "Invalid payload header address or word")
        if first_word & 0x0800 == 0:
            return None
        distance = first_word & 0x07ff
        target = descriptor_word - distance
        demand(distance > 0 and target >= 10, "Payload reference outside earlier section data")
        return target


@dataclass
class MapRecord:
    nodeIndex: int
    sectionOffset: int
    recordOffset: int
    coordinateWords: int
    words: list
    pointIndex: Optional[int] = None

    def to_json(self) -> dict:
        return {"nodeIndex": self.nodeIndex, "sectionOffset": self.sectionOffset,
                "recordOffset": self.recordOffset, "coordinateWords": self.coordinateWords,
                "words": self.words, "pointIndex": self.pointIndex}


DEFAULT_INTERPRETATION = ("Experimental node/link geometry in native database coordinates. Lines join "
                           "reciprocal references within and across blocks of this tile. Link orientation "
                           "describes storage, not travel direction. Curved shapes, road classes, "
                           "restrictions and geographic projection are not decoded.")


@dataclass
class DecodedMap:
    coordinateSystem: Optional[str] = None
    tileBounds: Optional[TileBounds] = None
    points: list = field(default_factory=list)
    edges: list = field(default_factory=list)
    vectorBlockMetrics: list = field(default_factory=list)
    decodedBlocks: int = 0
    skippedBlocks: int = 0
    skippedNodes: int = 0
    declaredNodes: int = 0
    declaredLinks: int = 0
    notes: list = field(default_factory=list)
    records: list = field(default_factory=list)
    matchedLinks: int = 0
    crossBlockLinks: int = 0
    linksWithoutCoordinates: int = 0
    nameAssociations: Optional[dict] = None
    unmatchedNameLinks: int = 0
    boundaryNodes: list = field(default_factory=list)
    pois: list = field(default_factory=list)
    # {link recordOffset: [address group, ...]} from the tile's HAUSNUMMERN section.
    houseNumbers: dict = field(default_factory=dict)
    houseNumberEntries: int = 0
    unparsedHouseNumberRecords: int = 0
    interpretation: str = DEFAULT_INTERPRETATION

    def to_json(self, include_records: bool = False) -> dict:
        out = {
            "coordinateSystem": self.coordinateSystem,
            "tileBounds": self.tileBounds.to_json() if self.tileBounds else None,
            "points": [p.to_json() for p in self.points],
            "edges": [e.to_json() for e in self.edges],
            "vectorBlockMetrics": [m.to_json() for m in self.vectorBlockMetrics],
            "decodedBlocks": self.decodedBlocks, "skippedBlocks": self.skippedBlocks,
            "skippedNodes": self.skippedNodes, "declaredNodes": self.declaredNodes,
            "declaredLinks": self.declaredLinks, "notes": self.notes,
            "matchedLinks": self.matchedLinks, "crossBlockLinks": self.crossBlockLinks,
            "linksWithoutCoordinates": self.linksWithoutCoordinates,
            "nameAssociations": self.nameAssociations, "unmatchedNameLinks": self.unmatchedNameLinks,
            "pois": self.pois, "houseNumbers": self.houseNumbers,
            "houseNumberEntries": self.houseNumberEntries,
            "unparsedHouseNumberRecords": self.unparsedHouseNumberRecords,
            "interpretation": self.interpretation,
        }
        if include_records:
            out["records"] = [r.to_json() for r in self.records]
        return out


@dataclass
class NodeRecord:
    index: int
    start: int
    end: int
    coordinateBytes: int
    point: Optional[MapPoint]


@dataclass
class LinkField:
    position: int
    word: int
    payload: list


@dataclass
class NodeLayout:
    metadata: list
    links: list
    tail: list


@dataclass
class BoundarySlot:
    blockID: int
    nodeByteOffset: int

    @property
    def is_empty(self) -> bool:
        return self.blockID == 0 and self.nodeByteOffset == 0


@dataclass
class BoundaryNode:
    blockID: int
    nodeByteOffset: int
    recordOffset: int
    slots: list


class GeometryDecoder:
    @staticmethod
    def boundary_node(record: MapRecord, block_id: int) -> Optional[BoundaryNode]:
        tail = GeometryDecoder.node_layout(record).tail
        if not tail:
            return None
        demand(len(tail) == 9 and tail[0] == 0, "Unsupported boundary-node tail")
        slots = []
        for i in range(4):
            block, word = tail[1 + i * 2], tail[2 + i * 2]
            demand((word & 0x8000 != 0) == (i < 3), "Boundary-slot continuation mismatch")
            offset = word & 0x7fff
            demand((block == 0 and offset == 0) or (offset >= 20 and offset % 2 == 0),
                   "Invalid boundary-node byte offset")
            slots.append(BoundarySlot(blockID=block, nodeByteOffset=offset))
        return BoundaryNode(blockID=block_id, nodeByteOffset=record.recordOffset - record.sectionOffset,
                             recordOffset=record.recordOffset, slots=slots)

    @staticmethod
    def node_layout(record: MapRecord) -> NodeLayout:
        words = record.words
        demand(len(words) >= record.coordinateWords, "Truncated node coordinates")
        metadata_count = 0
        if record.coordinateWords == 3:
            demand(words[0] & 0xc000 == 0x8000, "Unsupported extended node metadata mode")
            short_count = (words[0] >> 8) & 15
            optional = ((words[0] >> 12) & 1) + ((words[0] >> 13) & 1)
            if short_count == 15:
                demand(optional == 0 and len(words) > record.coordinateWords,
                       "Unsupported extended metadata-count combination")
                metadata_count = 1 + words[record.coordinateWords]
            else:
                metadata_count = short_count + optional
        wi = record.coordinateWords + metadata_count
        demand(wi <= len(words), "Truncated node metadata")
        metadata = list(words[record.coordinateWords:wi])
        links: list[LinkField] = []
        while wi < len(words):
            position, word, tag = wi, words[wi], words[wi] & 0xc000
            if word == 0:
                return NodeLayout(metadata=metadata, links=links, tail=list(words[wi:]))
            wi += 1
            if tag == 0xc000:
                start = wi
                while wi < len(words) and words[wi] & 0x8000 != 0:
                    wi += 1
                demand(wi < len(words), "Unterminated forward-link payload")
                wi += 1
                links.append(LinkField(position=position, word=word, payload=list(words[start:wi])))
            elif tag == 0x4000:
                links.append(LinkField(position=position, word=word, payload=[]))
            elif tag == 0x8000:
                demand(wi < len(words), "Truncated cross-block reverse descriptor")
                links.append(LinkField(position=position, word=word, payload=[words[wi]]))
                wi += 1
            else:
                raise Exception("Unexpected word in internal-link sequence")
        return NodeLayout(metadata=metadata, links=links, tail=[])

    @staticmethod
    def extended_coordinates(prefix: int, raw_x: int, raw_y: int, origin_x: int, origin_y: int) -> tuple[int, int]:
        return (origin_x + raw_x + ((prefix & 15) - 8) * 65536,
                origin_y + raw_y + (((prefix >> 4) & 15) - 8) * 65536)

    @staticmethod
    def block(b: bytes, section_offset: int) -> DecodedMap:
        demand(80 <= len(b) <= 32768 and len(b) % 2 == 0, "Unsupported vector block length")
        demand(uint(b, 0, 2, big=True) == 3, "Unsupported vector block version")
        outer = (signed32(b, 4), signed32(b, 8), signed32(b, 12), signed32(b, 16))
        demand(outer[0] <= outer[2] and outer[1] <= outer[3], "Invalid block bounds")
        ox, oy = signed32(b, 20), signed32(b, 24)
        result = DecodedMap()
        result.declaredNodes = uint(b, 30, 2, big=True)
        result.declaredLinks = uint(b, 28, 2, big=True)
        result.vectorBlockMetrics = [VectorBlockMetric.decode(b, section_offset=section_offset)]
        group = 56
        records: list[NodeRecord] = []
        visited: set[int] = set()
        while group + 20 <= len(b):
            demand(group not in visited, "Group loop")
            visited.add(group)
            flags, nxt = uint(b, group, 2, big=True), uint(b, group + 2, 2, big=True)
            demand(flags & 0xc000 == 0xc000, "Unrecognized group marker")
            count = flags & 0x3fff
            box = (signed32(b, group + 4), signed32(b, group + 8), signed32(b, group + 12), signed32(b, group + 16))
            demand(count > 0 and box[0] <= box[2] and box[1] <= box[3]
                   and box[0] >= outer[0] and box[1] >= outer[1] and box[2] <= outer[2] and box[3] <= outer[3],
                   "Invalid group bounds or count")
            start = group + 20
            end = len(b) if nxt == 0 else nxt - 20
            demand(end > start and end <= len(b) and end % 2 == 0, "Group boundary outside vector block")
            trailer = end - 2
            if nxt == 0 and uint(b, trailer, 2, big=True) == 0:
                trailer -= 2
            reversed_records: list[NodeRecord] = []
            for _ in range(count):
                demand(trailer >= start + 4, "Truncated node record")
                index = uint(b, trailer, 2, big=True)
                pos = index * 2 - 20
                demand(start <= pos and pos + 4 <= trailer, "Invalid node backlink")
                first, second = uint(b, pos, 2, big=True), uint(b, pos + 2, 2, big=True)
                extended = first & 0x8000 != 0
                demand((not extended) or pos + 6 <= trailer, "Truncated extended coordinate")
                xy = None
                if not extended:
                    xy = (ox + first - 16384, oy + second - 32768)
                else:
                    xy = GeometryDecoder.extended_coordinates(first, second, uint(b, pos + 4, 2, big=True), ox, oy)
                point = None
                x, y = xy
                if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
                    point = MapPoint(x=x, y=y, sectionOffset=section_offset, recordOffset=section_offset + 20 + pos)
                reversed_records.append(NodeRecord(index=index, start=pos, end=trailer,
                                                     coordinateBytes=6 if extended else 4, point=point))
                trailer = pos - 2
            demand(trailer + 2 == start, "Node chain does not account for its group")
            records.extend(reversed(reversed_records))
            if nxt == 0:
                group = len(b)
                break
            group = end
        demand(group == len(b) and len(records) == result.declaredNodes, "Block node count or coverage mismatch")

        lookup: dict[int, int] = {}
        node_by_index: dict[int, NodeRecord] = {}
        reverse_pointers: dict[int, list[int]] = {}
        for r in records:
            demand(r.index not in node_by_index, "Duplicate node address")
            node_by_index[r.index] = r
            if r.point is not None:
                lookup[r.index] = len(result.points)
                result.points.append(r.point)
            else:
                result.skippedNodes += 1
            result.records.append(MapRecord(
                nodeIndex=r.index, sectionOffset=section_offset, recordOffset=section_offset + 20 + r.start,
                coordinateWords=r.coordinateBytes // 2,
                words=[uint(b, p, 2, big=True) for p in range(r.start, r.end, 2)],
                pointIndex=lookup.get(r.index)))
            if r.point is not None and r.coordinateBytes == 6:
                try:
                    layout = GeometryDecoder.node_layout(result.records[-1])
                    if layout.metadata:
                        high_byte = (layout.metadata[0] >> 8) & 0xff
                        if high_byte == 0x11:
                            result.points[lookup[r.index]].gradeHint = "elevated"
                        elif high_byte == 0x0f:
                            result.points[lookup[r.index]].gradeHint = "depressed"
                except Exception:
                    pass
            for pos in range(r.start + r.coordinateBytes, r.end, 2):
                w = uint(b, pos, 2, big=True)
                if w & 0xc000 == 0x4000:
                    reverse_pointers.setdefault(w & 0x3fff, []).append(r.index)

        for r in records:
            from_ = lookup.get(r.index)
            if from_ is None:
                continue
            for pos in range(r.start + r.coordinateBytes, r.end, 2):
                index = (pos + 20) // 2
                w = uint(b, pos, 2, big=True)
                target = w & 0x3fff
                if w & 0xc000 != 0xc000:
                    continue
                to = lookup.get(target)
                if to is None or from_ == to:
                    continue
                owners = reverse_pointers.get(index)
                if not owners or len(owners) != 1 or owners[0] != target:
                    continue
                result.edges.append(MapEdge(from_=from_, to=to, recordOffset=section_offset + 20 + pos))

        result.decodedBlocks = 1
        for record in result.records:
            try:
                boundary = GeometryDecoder.boundary_node(record, block_id=uint(b, 32, 2, big=True))
                if boundary:
                    result.boundaryNodes.append(boundary)
            except Exception as e:
                result.notes.append(f"Node {hex_str(record.recordOffset)}: {e}")
        return result

    @staticmethod
    def topology(map_: DecodedMap, section_offsets: list[int]) -> None:
        ordinal = {offset: i for i, offset in enumerate(section_offsets)}
        table: dict[tuple, tuple] = {}  # (block,word) -> (owner,value,position)
        forward_payloads: dict[tuple, list] = {}
        for ri, r in enumerate(map_.records):
            block = ordinal.get(r.sectionOffset)
            if block is None:
                continue
            base = (r.recordOffset - r.sectionOffset) // 2
            try:
                for fld in GeometryDecoder.node_layout(r).links:
                    address = (block, base + fld.position)
                    table[address] = (ri, fld.word, fld.position)
                    if fld.word & 0xc000 == 0xc000:
                        forward_payloads[address] = fld.payload
            except Exception as e:
                map_.notes.append(f"Node {hex_str(r.recordOffset)}: {e}")

        candidates: dict[tuple, set] = {}
        reverse_addresses: dict[tuple, list] = {}
        for address, (owner, value, position) in table.items():
            r = map_.records[owner]
            tag = value & 0xc000
            other = address[0]
            if tag == 0x8000:
                if position + 1 >= len(r.words):
                    continue
                other = r.words[position + 1]
                if other >= len(section_offsets) or other == address[0]:
                    continue
            elif tag != 0x4000:
                continue
            forward = (other, value & 0x3fff)
            target = table.get(forward)
            if target is None or target[1] != (0xc000 | r.nodeIndex):
                continue
            candidates.setdefault(forward, set()).add(owner)
            reverse_addresses.setdefault(forward, []).append(address)

        map_.edges = []
        map_.matchedLinks = 0
        map_.crossBlockLinks = 0
        map_.linksWithoutCoordinates = 0
        for address in sorted(candidates.keys(), key=lambda a: (a[0], a[1])):
            owners = candidates[address]
            if len(owners) != 1:
                continue
            target_owner = next(iter(owners))
            source = table.get(address)
            if source is None:
                continue
            source_record = map_.records[source[0]]
            target_record = map_.records[target_owner]
            map_.matchedLinks += 1
            if source_record.pointIndex is None or target_record.pointIndex is None:
                map_.linksWithoutCoordinates += 1
                continue
            from_, to = source_record.pointIndex, target_record.pointIndex
            cross = source_record.sectionOffset != target_record.sectionOffset
            if cross:
                map_.crossBlockLinks += 1
            reverse = next(a for a in reverse_addresses[address] if table[a][0] == target_owner)
            payload = forward_payloads[address]
            reference_offset = None
            try:
                target = PayloadReference.target_word(first_word=payload[0], descriptor_word=address[1])
                if target is not None:
                    demand((address[0], target) in forward_payloads,
                           "Payload reference does not address a forward descriptor")
                    reference_offset = section_offsets[address[0]] + target * 2
            except Exception as e:
                map_.notes.append(f"Payload at {hex_str(section_offsets[address[0]] + address[1] * 2)}: {e}")
            map_.edges.append(MapEdge(
                from_=from_, to=to, recordOffset=section_offsets[address[0]] + address[1] * 2, crossBlock=cross,
                attributeWords=payload, reverseRecordOffset=section_offsets[reverse[0]] + reverse[1] * 2,
                payloadReferenceOffset=reference_offset))
        if map_.matchedLinks != map_.declaredLinks:
            map_.notes.append(f"Topology coverage: {map_.matchedLinks} reciprocal links matched out of "
                               f"{map_.declaredLinks} links declared by the decoded blocks.")

    @staticmethod
    def decode(disc, item: Item) -> DecodedMap:
        inspection = disc.inspect(item)
        output = DecodedMap()
        if not (disc.content_is_verified or disc.knownMap):
            output.notes = ["Geometry requires a fully verified ISO."]
            return output
        if item.size >= 100 and disc.missing(item.offset, 100) == 0:
            header = disc.read(item.offset, 100)
            output.tileBounds = TileBounds.header(header)
            if ED722Projection.recognizes(header, item.name):
                output.coordinateSystem = ED722Projection.identifier
                output.interpretation = ("Native ED722 integer coordinates; longitude = x / 72000, "
                                          "latitude = y * 0.000009, empirically checked against OSM in six "
                                          "regions. Datum metadata is not decoded. Lines join decoded nodes; "
                                          "curves, travel permissions and routing remain incomplete.")
        for section in inspection.sections:
            if section.name != "VEKTORBLOCK":
                continue
            if section.missing > 0:
                output.skippedBlocks += 1
                output.notes.append(f"{hex_str(section.offset)}: unresolved vector block omitted")
                continue
            try:
                part = GeometryDecoder.block(disc.read(item.offset + section.offset + 20, section.size - 20),
                                              section_offset=section.offset)
                base = len(output.points)
                output.points.extend(part.points)
                output.vectorBlockMetrics.extend(part.vectorBlockMetrics)
                for e in part.edges:
                    output.edges.append(MapEdge(from_=e.from_ + base, to=e.to + base, recordOffset=e.recordOffset))
                for record in part.records:
                    copy = MapRecord(nodeIndex=record.nodeIndex, sectionOffset=record.sectionOffset,
                                      recordOffset=record.recordOffset, coordinateWords=record.coordinateWords,
                                      words=record.words,
                                      pointIndex=(record.pointIndex + base) if record.pointIndex is not None else None)
                    output.records.append(copy)
                output.boundaryNodes.extend(part.boundaryNodes)
                output.notes.extend(part.notes)
                output.decodedBlocks += 1
                output.declaredNodes += part.declaredNodes
                output.declaredLinks += part.declaredLinks
                output.skippedNodes += part.skippedNodes
            except Exception as e:
                output.skippedBlocks += 1
                output.notes.append(f"{hex_str(section.offset)}: {e}")
        if inspection.consumed < item.size:
            output.notes.append(inspection.explanation)
        GeometryDecoder.topology(output, [s.offset for s in inspection.sections if s.name == "VEKTORBLOCK"])

        from .attributes import AttributeDecoder, AttributeDictionary
        try:
            # Local link/endpoint topology is only present in detailed (_1.xac) tiles.
            detailed_block_offsets = ([s.offset for s in inspection.sections if s.name == "VEKTORBLOCK"]
                                       if item.name.endswith("_1.xac") else None)
            AttributeDecoder.attach(output, AttributeDictionary.decode(disc).words,
                                     detailed_block_offsets=detailed_block_offsets)
        except Exception as e:
            output.notes.append(f"Attribute dictionary: {e}")

        try:
            from .costs import CostTables
            tables = CostTables.decode(disc)
            for edge in output.edges:
                w = edge.attributeDecoding.get("expandedDictionaryWord") if edge.attributeDecoding else None
                if w is None:
                    continue
                index = CostTables.primary_index(w)
                edge.costPrimaryIndex = index
                edge.costPrimaryValue = tables.primaryValues[index]
        except Exception as e:
            output.notes.append(f"Cost tables: {e}")

        names_section = next((s for s in inspection.sections if s.name == "ZE-NAMEN" and s.missing == 0), None)
        if names_section is not None:
            from .names import NameDecoder
            try:
                links = NameDecoder.associations(
                    disc.read(item.offset + names_section.offset + 20, names_section.size - 20),
                    section_offset=names_section.offset,
                    vector_offsets=[s.offset for s in inspection.sections if s.name == "VEKTORBLOCK"])
                output.nameAssociations = links
                by_offset: dict[int, list] = {}
                for lk in links["links"]:
                    by_offset.setdefault(lk["linkOffset"], []).append(lk)
                try:
                    name_lookup = NameDecoder.street_names_by_id(
                        disc.read(item.offset + names_section.offset + 20, names_section.size - 20),
                        names_section)
                except Exception as e:
                    name_lookup = {}
                    output.notes.append(f"Street name text: {e}")
                for edge in output.edges:
                    ids = sorted(set(lk["nameID"] for lk in by_offset.get(edge.recordOffset, [])))
                    edge.nameIDs = ids
                    edge.streetNames = [name_lookup.get(nid, {"nameID": nid, "text": None,
                                                               "byteStart": None, "reliable": False})
                                         for nid in ids]
                drawn = set(e.recordOffset for e in output.edges)
                output.unmatchedNameLinks = sum(1 for lk in links["links"] if lk["linkOffset"] not in drawn)
                if output.unmatchedNameLinks > 0:
                    output.notes.append(f"{output.unmatchedNameLinks} name associations refer to links "
                                         "without accepted visible geometry.")
            except Exception as e:
                output.notes.append(f"Street associations: {e}")

        try:
            from .pois import PoiDecoder
            vector_offsets = [s.offset for s in inspection.sections if s.name == "VEKTORBLOCK"]
            poi_link_offsets = {e.recordOffset for e in output.edges}
            for poi in PoiDecoder.decode_item(disc, item, inspection.sections):
                block = poi["linkBlock"]
                target = (vector_offsets[block] + poi["linkOffset"]
                          if block is not None and 0 <= block < len(vector_offsets) else None)
                # A zero pair points at a section header, not a road. Other
                # unresolved descriptors also retain their raw fields only.
                poi["linkRecordOffset"] = target if target in poi_link_offsets else None
                output.pois.append(poi)
        except Exception as e:
            output.notes.append(f"Local POIs: {e}")

        try:
            from .housenumbers import HouseNumberDecoder
            decoded = HouseNumberDecoder.decode_item(disc, item, inspection)
            by_link: dict = {}
            for name_id, rows in decoded.get("streets", {}).items():
                for row in rows:
                    entry = {"nameID": name_id, "flags": row["flags"],
                             "left": row["leftNumbers"], "right": row["rightNumbers"],
                             "leftKind": row["left"]["kind"], "rightKind": row["right"]["kind"]}
                    for ref in row["links"]:
                        if ref["recordOffset"] is not None:
                            by_link.setdefault(ref["recordOffset"], []).append(entry)
            output.houseNumbers = by_link
            output.houseNumberEntries = decoded.get("entries", 0)
            output.unparsedHouseNumberRecords = len(decoded.get("unparsed", []))
            if output.unparsedHouseNumberRecords:
                output.notes.append(f"{output.unparsedHouseNumberRecords} house-number records "
                                     "use a side descriptor this reader does not decode.")
        except Exception as e:
            output.notes.append(f"House numbers: {e}")

        if output.decodedBlocks == 0:
            output.notes.append("No intact, supported version-3 vector block was decoded in this file.")
        return output
