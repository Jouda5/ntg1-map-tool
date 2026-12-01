import Foundation

// Bounded reader for the established address consumer contracts. Coordinates
// stay in native units. This does not generate addresses or infer legal travel.
enum AddressReadError: Error, LocalizedError {
    case invalid(String)
    var errorDescription: String? { if case let .invalid(message) = self { return message }; return nil }
}

enum AddressBytes {
    static func require(_ ok: Bool, _ message: String) throws {
        if !ok { throw AddressReadError.invalid(message) }
    }
    static func read(_ bytes: [UInt8], _ at: Int, _ width: Int = 2) throws -> Int {
        try require(width > 0 && width <= 4 && at >= 0 && at <= bytes.count && width <= bytes.count - at,
                    "Truncated address field")
        return bytes[at..<at+width].reduce(0) { ($0 << 8) | Int($1) }
    }
    static func put(_ value: Int, _ width: Int) -> [UInt8] {
        (0..<width).reversed().map { UInt8((value >> (8 * $0)) & 255) }
    }
    static func hex(_ bytes: [UInt8]) -> String { bytes.map { String(format: "%02x", $0) }.joined() }
    static func point(_ vector: [UInt8], _ at: Int) throws -> [UInt8] {
        let header = try read(vector, at)
        try require(header >> 14 != 3, "Invalid coordinate marker")
        var dx: Int, dy: Int, annotation = 0
        if header & 0xc000 == 0x8000 {
            let width = header & 0x2000 != 0 ? 3 : 2, bias = 1 << (8 * width + 3)
            dx = try ((header & 15) << (8 * width)) + read(vector, at+2, width) - bias
            dy = try (((header >> 4) & 15) << (8 * width)) + read(vector, at+2+width, width) - bias
            if header & 0x1000 != 0 {
                let metadata = at+2+2*width
                var count = (header >> 8) & 15
                if count == 15 { count = try read(vector, metadata) + 1 }
                annotation = try ((read(vector, metadata+2*count) >> 8) & 31) - 16
            }
        } else {
            dx = (header & 0x7fff) - 0x4000
            dy = try read(vector, at+2) - 0x8000
        }
        let x = try (read(vector, 40, 4) + dx) & 0xffffffff
        let y = try (read(vector, 44, 4) + dy) & 0xffffffff
        let scale = try read(vector, 22)
        return put(x, 4) + put(y, 4) + [0, UInt8(annotation & 255)] + put(scale, 2)
    }
    static func midpoint(_ primary: [UInt8], _ secondary: [UInt8]) throws -> [UInt8] {
        try require(primary.count == 12 && secondary.count == 12, "Native point size")
        var result = primary
        for at in [0, 4] {
            let sum = try UInt32(truncatingIfNeeded: read(primary, at, 4) + read(secondary, at, 4))
            // Arithmetic shift is floor division after the firmware's 32-bit wrap.
            let half = Int(Int32(bitPattern: sum) >> 1)
            result.replaceSubrange(at..<at+4, with: put(half, 4))
        }
        let scale = try read(primary, 10)/2 + read(secondary, 10)/2
        result.replaceSubrange(10..<12, with: put(scale, 2))
        return result
    }
}

struct AddressRoadKey: Hashable {
    let block: Int
    let offset: Int
}
struct AddressAlias: Codable {
    let streetID: Int
    let targetStreetID: Int
    let distance: Int
}
struct AddressSelection: Codable {
    var status = -1
    var index = -1
    let requestedHouseNumber: Int
    let selection: String
    var queriedStreetID: Int?
    var canonicalStreetID: Int?
    var aliases: [AddressAlias]?
    var groupIndex: Int?
    var reference = 0
    var pointHex = String(repeating: "00", count: 12)
    var sourcePointHex: String?
    var targetPointHex: String?
    var nativeX: Int?
    var nativeY: Int?
    var nativeScale: Int?
    var roadRecordOffset: Int?
}

final class AddressPositionReader {
    private let base: Int
    private var vectors: [[UInt8]] = []
    private var vectorOffsets: [Int] = []
    private var roads: [AddressRoadKey: (source: [UInt8], target: [UInt8])] = [:]
    private var streets: [Int: AddressRoadKey] = [:]
    private var house: [UInt8]?
    private typealias B = AddressBytes

    init(member: [UInt8], runtimeVectorBase: Int) throws {
        try B.require((0...65535).contains(runtimeVectorBase), "Runtime base outside unsigned 16-bit range")
        base = runtimeVectorBase
        var frames: [String: [UInt8]] = [:], cursor = 0
        while cursor < member.count {
            try B.require(member.count-cursor >= 20, "Truncated member frame")
            let size = try B.read(member, cursor+16, 4) + 20
            try B.require(size <= member.count-cursor, "Member frame outside input")
            var nameBytes = Array(member[cursor..<cursor+16])
            while nameBytes.last == 0 || nameBytes.last == 32 { nameBytes.removeLast() }
            let name = String(decoding: nameBytes, as: UTF8.self)
            let frame = Array(member[cursor..<cursor+size])
            if name == "VEKTORBLOCK" {
                try B.require(B.read(frame, 52) == (base + vectors.count) & 65535,
                              "Runtime vector base disagrees with vector identity")
                vectorOffsets.append(cursor); vectors.append(frame)
            } else {
                try B.require(frames[name] == nil, "Duplicate member frame")
                frames[name] = frame
            }
            cursor += size
        }
        try B.require(!vectors.isEmpty, "Member has no vectors")
        roads = try Self.endpoints(vectors)
        house = frames["HAUSNUMMERN"]
        if let ze = frames["ZE-NAMEN"] { streets = try readStreets(ze) }
    }

    private static func endpoints(_ vectors: [[UInt8]]) throws -> [AddressRoadKey: (source: [UInt8], target: [UInt8])] {
        var forwards: [AddressRoadKey: (owner: AddressRoadKey, target: Int)] = [:]
        var reverses: [(AddressRoadKey, AddressRoadKey)] = []
        var points: [AddressRoadKey: [UInt8]] = [:]
        for (block, vector) in vectors.enumerated() {
            try B.require(vector.count >= 100 && vector.count <= 32788 && vector.count % 2 == 0,
                          "Unsupported vector length")
            try B.require(B.read(vector, 20) == 3, "Unsupported vector version")
            var group = 76, nodes = 0, links = 0
            while true {
                let marker = try B.read(vector, group), count = marker & 0x3fff
                let following = try B.read(vector, group+2), end = following == 0 ? vector.count : following
                try B.require(marker >> 14 == 3 && count > 0 && group+20 < end && end <= vector.count && end % 2 == 0,
                              "Invalid vector group extent")
                var trailer = end-2
                if try following == 0 && B.read(vector, trailer) == 0 { trailer -= 2 }
                for _ in 0..<count {
                    let at = try B.read(vector, trailer)*2
                    try B.require(group+20 <= at && at < trailer, "Invalid node backlink")
                    let header = try B.read(vector, at)
                    try B.require(header >> 14 != 3, "Invalid node coordinate marker")
                    var cursor = at+4
                    if header & 0x8000 != 0 {
                        var metadata = (header >> 8) & 15
                        if metadata == 15 {
                            try B.require(header & 0x3000 == 0, "Unsupported extended metadata flags")
                            metadata = try B.read(vector, at+6)+1
                        } else {
                            metadata += (header & 0x1000 != 0 ? 1 : 0) + (header & 0x2000 != 0 ? 1 : 0)
                        }
                        cursor = at+6+2*metadata
                    }
                    try B.require(cursor <= trailer, "Truncated node coordinates or metadata")
                    let owner = AddressRoadKey(block: block, offset: at)
                    points[owner] = try B.point(Array(vector.prefix(trailer)), at)
                    nodes += 1
                    while cursor < trailer {
                        let descriptor = cursor, word = try B.read(vector, cursor)
                        cursor += 2
                        if word == 0 {
                            try B.require(trailer-descriptor == 18, "Invalid boundary tail")
                            cursor = trailer; break
                        }
                        let kind = word >> 14, target = (word & 0x3fff)*2
                        if kind == 3 {
                            try B.require(descriptor < 32768, "Forward descriptor outside runtime offset range")
                            while true {
                                try B.require(cursor+2 <= trailer, "Unterminated forward payload")
                                let payload = try B.read(vector, cursor); cursor += 2
                                if payload & 0x8000 == 0 { break }
                            }
                            forwards[AddressRoadKey(block: block, offset: descriptor)] = (owner, target)
                            links += 1
                        } else if kind == 1 || kind == 2 {
                            var peer = block
                            if kind == 2 {
                                try B.require(cursor+2 <= trailer, "Truncated reverse peer")
                                peer = try B.read(vector, cursor); cursor += 2
                            }
                            try B.require(peer < vectors.count, "Reverse peer outside member")
                            reverses.append((AddressRoadKey(block: peer, offset: target), owner))
                        } else { throw AddressReadError.invalid("Invalid node descriptor") }
                    }
                    try B.require(cursor == trailer, "Node coverage mismatch")
                    trailer = at-2
                }
                try B.require(trailer+2 == group+20, "Group coverage mismatch")
                if following == 0 { break }
                group = following
            }
            try B.require(nodes == B.read(vector, 50) && links == B.read(vector, 48), "Vector count mismatch")
        }
        var result: [AddressRoadKey: (source: [UInt8], target: [UInt8])] = [:]
        for (key, target) in reverses {
            guard let forward = forwards[key], forward.target == target.offset,
                  let sourcePoint = points[forward.owner], let targetPoint = points[target] else {
                throw AddressReadError.invalid("Descriptor reciprocity mismatch")
            }
            try B.require(result[key] == nil, "Duplicate reverse descriptor")
            result[key] = (sourcePoint, targetPoint)
        }
        try B.require(result.count == forwards.count, "Incomplete descriptor endpoints")
        return result
    }

    private func readStreets(_ ze: [UInt8]) throws -> [Int: AddressRoadKey] {
        try B.require(ze.count >= 88 && B.read(ze, 20) == 2, "Unsupported street header")
        let count = try B.read(ze, 36, 4), words = try B.read(ze, 40, 4)
        let start = try B.read(ze, 64, 4), size = try B.read(ze, 68, 4)
        let anchors = try B.read(ze, 24, 4), anchorAt = try B.read(ze, 28, 4)
        let dictionary = try B.read(ze, 52, 4)
        try B.require(count == B.read(ze, 60, 4), "Inconsistent ZE name counts")
        try B.require(words >= 20 && words <= ze.count && count <= (ze.count-words)/2 && B.read(ze, 44, 4) == count*2,
                      "Invalid street word table")
        try B.require(start >= 20 && start <= ze.count && size <= ze.count-start, "Invalid street text region")
        try B.require(anchorAt >= 20 && anchorAt <= ze.count && anchors <= (ze.count-anchorAt)/12 && B.read(ze, 32, 4) == anchors*12,
                      "Invalid street anchors")
        try B.require(B.read(ze, 48, 4) == 250 && B.read(ze, 56, 4) == 2500 && dictionary >= 20 && dictionary <= ze.count && 2500 <= ze.count-dictionary,
                      "Invalid street dictionary")
        var tokens: [[UInt8]] = []
        for i in 0..<250 {
            var token: [UInt8] = []
            for byte in ze[dictionary+10*i..<dictionary+10*i+10] {
                if byte == 0 { break }; token.append(byte); if byte == 2 { break }
            }
            tokens.append(token)
        }
        let end = start+size
        var cursor = start, previous: [UInt8] = [], blocks: [[Int]] = []
        for index in 0..<count {
            let word = try B.read(ze, words+2*index), prefix = word & 31
            try B.require(prefix <= previous.count, "Invalid compressed name prefix")
            var text = Array(previous.prefix(prefix))
            while text.last != 2 {
                try B.require(cursor < end, "Truncated name stream")
                let code = Int(ze[cursor]); cursor += 1
                switch code {
                case 1:
                    try B.require(cursor < end, "Truncated name literal"); text.append(ze[cursor]); cursor += 1
                case 2: text.append(2)
                case 3:
                    try B.require(cursor < end, "Truncated name run")
                    let length = Int(ze[cursor]); cursor += 1
                    try B.require(length <= end-cursor, "Truncated name run bytes")
                    text.append(contentsOf: ze[cursor..<cursor+length]); cursor += length
                case 6...255: text.append(contentsOf: tokens[code-6])
                default: throw AddressReadError.invalid("Unsupported name text opcode")
                }
                try B.require(text.count <= 224, "Name exceeds native cache record")
            }
            previous = text
            if word & 64 != 0 { cursor += 2 }
            var record: [Int] = []
            if word & 128 != 0 {
                while true {
                    try B.require(cursor < end, "Truncated name block trailer")
                    let head = Int(ze[cursor]), code = head & 127; cursor += 1
                    var block = code
                    if code == 126 {
                        try B.require(cursor < end, "Truncated escaped block byte")
                        block = 126 + Int(ze[cursor]); cursor += 1
                    } else if code == 127 {
                        try B.require(cursor+2 <= end, "Truncated escaped block word")
                        block = try B.read(ze, cursor) & 32767; cursor += 2
                    }
                    record.append(block)
                    if head & 128 == 0 { break }
                }
            }
            try B.require(cursor <= end, "Truncated name tag")
            blocks.append(record)
        }
        try B.require(cursor == end, "Name stream coverage mismatch")
        var result: [Int: AddressRoadKey] = [:]
        cursor = try B.read(ze, 80, 4)
        let associationSize = try B.read(ze, 84, 4)
        try B.require(cursor >= 20 && cursor <= ze.count && associationSize >= 8 && associationSize <= ze.count-cursor,
                      "Street association bounds")
        let associationEnd = cursor+associationSize
        var groups = 0, links = 0, terminated = false
        while cursor+8 <= associationEnd {
            if ze[cursor..<cursor+8].allSatisfy({ $0 == 255 }) {
                try B.require(cursor+8 == associationEnd, "Unexpected association trailer")
                terminated = true; break
            }
            let block = try B.read(ze, cursor), length = try B.read(ze, cursor+4, 4)
            try B.require(block < vectors.count && length % 2 == 0 && length <= associationEnd-cursor-8,
                          "Invalid street association block")
            var name: Int?
            for at in stride(from: cursor+8, to: cursor+8+length, by: 2) {
                let word = try B.read(ze, at)
                if word & 0x8000 != 0 {
                    name = word & 0x7fff
                    try B.require(name! < count, "Street name ID outside table"); groups += 1
                } else {
                    guard let id = name else { throw AddressReadError.invalid("Street link without name") }
                    try B.require(word >= 20 && word % 2 == 0, "Invalid street link address")
                    let key = AddressRoadKey(block: block, offset: word)
                    try B.require(roads[key] != nil, "ZE association does not reference a forward descriptor")
                    if !blocks[id].isEmpty && result[id] == nil { result[id] = key }
                    links += 1
                }
            }
            cursor = (cursor+8+length+3) & ~3
            try B.require(cursor <= associationEnd, "Association alignment outside region")
        }
        try B.require(terminated && groups == B.read(ze, 72, 4) && links == B.read(ze, 76, 4),
                      "Street association count or termination mismatch")
        for (name, key) in result {
            try B.require(blocks[name].first == key.block, "First name trailer block disagrees with associations")
        }
        return result
    }

    private struct HouseGroup {
        let first: Int, last: Int, step: Int, key: AddressRoadKey, groupIndex: Int
    }
    private func groups(_ frame: [UInt8], _ street: Int) throws -> (Int, [AddressAlias], [HouseGroup]) {
        let tag = Array("HAUSNUMMERN".utf8)
        try B.require(frame.count >= 48 && Array(frame.prefix(16)) == tag + Array(repeating: 32, count: 16-tag.count), "Not a house-number frame")
        try B.require(B.read(frame, 20) == 5 && B.read(frame, 16, 4)+20 == frame.count, "Unsupported house-number frame")
        let count = try B.read(frame, 24, 4), table = try B.read(frame, 28, 4), tableSize = try B.read(frame, 32, 4)
        let entries = try B.read(frame, 36, 4), payload = try B.read(frame, 40, 4), size = try B.read(frame, 44, 4)
        try B.require(count >= 1 && table >= 48 && table <= frame.count && tableSize == 3*count && tableSize <= frame.count-table && table+tableSize <= payload,
                      "Invalid house-number index")
        try B.require(payload <= frame.count && size <= frame.count-payload && B.read(frame, table, 3) == 0,
                      "Invalid house-number payload")
        let bounds = try (0..<count).map { try B.read(frame, table+3*$0, 3) }
        try B.require(bounds.last == size && zip(bounds, bounds.dropFirst()).allSatisfy({ $0 <= $1 }), "Invalid house-number record bounds")
        try B.require(street >= 0 && street < count-1, "House-number street ID outside index")
        if entries == 0 || entries >= 0x80000000 { return (street, [], []) }
        var canonical = street, aliases: [AddressAlias] = []
        while bounds[canonical] < bounds[canonical+1] && frame[payload+bounds[canonical]] == 0 {
            var cursor = payload+bounds[canonical]+1, distance = 0, ended = false
            let end = payload+bounds[canonical+1]
            while cursor < end {
                let byte = Int(frame[cursor]); cursor += 1
                distance = distance*128 + (byte & 127)
                try B.require(distance <= 0xffffffff, "House-number alias distance overflows uint32")
                if byte < 128 { ended = true; break }
            }
            try B.require(ended && cursor == end, "House-number alias must contain one complete distance")
            let target = canonical-1-distance
            try B.require(target >= 0 && target < canonical, "House-number alias target outside earlier streets")
            aliases.append(AddressAlias(streetID: canonical, targetStreetID: target, distance: distance))
            canonical = target
        }
        var cursor = payload+bounds[canonical], block: Int?, wordIndex: Int?, result: [HouseGroup] = []
        let end = payload+bounds[canonical+1]
        while cursor < end {
            let flags = Int(frame[cursor]); cursor += 1
            try B.require([0x10, 0x20, 0x30].contains(flags), "Unsupported house-number side profile")
            let width = flags == 0x10 ? 1 : 2, step = flags == 0x30 ? 2 : 1
            try B.require(cursor+width < end, "House-number group runs past its record")
            let first = Int(frame[cursor]), last = Int(frame[cursor+width-1]); cursor += width
            try B.require(first >= 1 && last >= 1, "Unsupported zero address endpoint")
            try B.require((last-first) % step == 0, "Unsupported mixed-parity step2 endpoints")
            var firstKey: AddressRoadKey?
            while true {
                try B.require(cursor < end, "House-number link chain runs past its record")
                let head = Int(frame[cursor]), kind = head & 0x60
                let length = kind == 0 ? 1 : (kind == 0x20 ? 2 : 3)
                try B.require(length <= end-cursor, "House-number link reference runs past its record")
                if length == 3 {
                    try B.require(frame[cursor+2] < 128, "Unsupported extended absolute block")
                    wordIndex = ((head & 63) << 8) | Int(frame[cursor+1]); block = Int(frame[cursor+2])
                } else {
                    guard let prior = wordIndex else { throw AddressReadError.invalid("First group requires an absolute reference") }
                    let delta = length == 2 ? ((head & 31) << 8 | Int(frame[cursor+1]))-4096 : (head & 31)-16
                    wordIndex = (prior+delta) & 0x7fff
                }
                if firstKey == nil { firstKey = AddressRoadKey(block: block!, offset: wordIndex!*2) }
                cursor += length
                if head & 128 == 0 { break }
            }
            result.append(HouseGroup(first: first, last: last, step: step, key: firstKey!, groupIndex: result.count))
        }
        return (canonical, aliases, result)
    }

    func lookup(streetIDs: [Int], number: Int) throws -> AddressSelection {
        try B.require((-0x80000000...0x7fffffff).contains(number), "House number must be a signed 32-bit integer")
        try B.require(streetIDs.allSatisfy({ (0...65535).contains($0) }), "Street candidates must be logical unsigned 16-bit IDs")
        var result = AddressSelection(requestedHouseNumber: number, selection: number > 0 ? "house-number" : "street-association")
        var selected: AddressRoadKey?
        if number > 0 {
            guard let frame = house else { throw AddressReadError.invalid("Member has no house-number frame") }
            for (index, street) in streetIDs.enumerated() {
                let (canonical, aliases, rows) = try groups(frame, street)
                if let group = rows.first(where: { min($0.first, $0.last) <= number && number <= max($0.first, $0.last) && (number-$0.first) % $0.step == 0 }) {
                    selected = group.key; result.index = index; result.queriedStreetID = street
                    result.canonicalStreetID = canonical; result.aliases = aliases; result.groupIndex = group.groupIndex
                    break
                }
            }
        } else {
            for (index, street) in streetIDs.enumerated() {
                if let key = streets[street] { selected = key; result.index = index; result.queriedStreetID = street; break }
            }
        }
        if let key = selected {
            guard let pair = roads[key] else { throw AddressReadError.invalid("Address does not reference a forward descriptor") }
            let point = try number > 0 ? B.midpoint(pair.target, pair.source) : B.midpoint(pair.source, pair.target)
            result.status = 0; result.reference = (((base+key.block) & 65535) << 16) | (key.offset & 32766)
            result.pointHex = B.hex(point); result.sourcePointHex = B.hex(pair.source); result.targetPointHex = B.hex(pair.target)
            result.nativeX = try B.read(point, 0, 4); result.nativeY = try B.read(point, 4, 4); result.nativeScale = try B.read(point, 10)
            result.roadRecordOffset = vectorOffsets[key.block]+key.offset
        }
        return result
    }
}
