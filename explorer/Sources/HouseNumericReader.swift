import Foundation

// Additive version-5 numeric reader. Control values have no assigned UI meaning.
enum HouseNumericError: Error { case invalid(String) }
struct NumericSide: Codable {
    let flags: Int, classification: Int
    let first: Int?, last: Int?
    let step: Int
    func contains(_ number: Int) -> Bool {
        guard let a = first, let b = last else { return false }
        return min(a,b) <= number && number <= max(a,b) && (number-a) % step == 0
    }
    // Encode absent endpoints explicitly, matching the Python API's JSON null.
    enum CodingKeys: String, CodingKey { case flags, classification, first, last, step }
    func encode(to encoder: Encoder) throws {
        var box = encoder.container(keyedBy: CodingKeys.self)
        try box.encode(flags, forKey: .flags); try box.encode(classification, forKey: .classification)
        try box.encode(first, forKey: .first); try box.encode(last, forKey: .last); try box.encode(step, forKey: .step)
    }
}
struct NumericLink: Codable { let block: Int, wordIndex: Int }
struct NumericAlias: Codable { let streetID: Int, targetStreetID: Int, distance: Int }
struct NumericControl: Codable { let frameOffset: Int, value: Int }
struct NumericGroup: Codable {
    let groupIndex: Int, frameOffset: Int, frameEnd: Int, flags: Int, control: Int
    let left: NumericSide, right: NumericSide
    let chainOffset: Int
    let links: [NumericLink]
}
struct NumericStreet: Codable {
    var status = -1
    let queriedStreetID: Int
    var canonicalStreetID: Int
    var aliases: [NumericAlias] = [], groups: [NumericGroup] = [], controls: [NumericControl] = []
    var terminalControl = 0
}

enum HouseNumericReader {
    private static func require(_ value: Bool, _ message: String) throws {
        if !value { throw HouseNumericError.invalid(message) }
    }
    private struct Cursor {
        let bytes: [UInt8], end: Int
        var position: Int
        mutating func take(_ width: Int = 1) throws -> Int {
            try require(width > 0 && width <= 4 && position >= 0 && position <= end && width <= end-position,
                        "Truncated numeric field")
            var value = 0
            for i in position..<position+width { value = value * 256 + Int(bytes[i]) }
            position += width
            return value
        }
        mutating func wide() throws -> Int {
            var value = try take()
            for _ in 0..<4 {
                let byte = try take(); value = value * 128 + (byte & 127)
                try require(value <= 0x7fffffff, "Numeric overflow")
                if byte < 128 { return value }
            }
            throw HouseNumericError.invalid("Overlong numeric integer")
        }
        mutating func side(_ nibble: Int, left: NumericSide? = nil) throws -> NumericSide {
            if nibble == 0 { return NumericSide(flags: 0, classification: 0, first: nil, last: nil, step: 1) }
            let step = [3,7,9,11,13,15].contains(nibble) ? 2 : 1
            var first: Int, last: Int
            switch nibble {
            case 1: first = try take(); last = first
            case 2,3: first = try take(); last = try take()
            case 5: first = try wide(); last = first
            case 6,7: first = try take(2); last = try take(2)
            case 8,9:
                let a = try take(), b = try take()
                first = (a & 3) * 256 + b; last = first + ((a >> 2)-32)*step
            case 10,11: first = try take(2); last = try first + (take()-128)*step
            case 12,13:
                guard let a = left?.first, let b = left?.last else { throw HouseNumericError.invalid("Derived side lacks left range") }
                let packed = try take(); first = a + (packed >> 4)-8; last = b + (packed & 15)-8
            case 14,15: first = try wide()+65536; last = try wide()+65536
            default: throw HouseNumericError.invalid("Unsupported descriptor")
            }
            try require(first >= 1 && first <= 0x7fffffff && last >= 1 && last <= 0x7fffffff,
                        "Unsupported nonpositive or overflowing range")
            try require((last-first) % step == 0, "Mixed-parity range")
            return NumericSide(flags: nibble, classification: first == last ? 5 : nibble, first: first, last: last, step: step)
        }
    }

    static func read(_ frame: [UInt8], streetID: Int) throws -> NumericStreet {
        try require(frame.count >= 48, "Complete frame required")
        func integer(_ at: Int, _ width: Int = 4) throws -> Int {
            var c = Cursor(bytes: frame, end: frame.count, position: at); return try c.take(width)
        }
        let magic = Array("HAUSNUMMERN".utf8) + [UInt8](repeating: 32, count: 5)
        try require(Array(frame.prefix(16)) == magic && integer(16)+20 == frame.count, "Frame mismatch")
        try require(integer(20,2) == 5, "Version 5 required")
        let count = try integer(24), table = try integer(28), tableSize = try integer(32)
        let entries = try integer(36), payload = try integer(40), size = try integer(44)
        try require(count >= 1 && table >= 48 && tableSize == 3*count && table+tableSize <= payload && payload+size <= frame.count,
                    "Invalid index or payload")
        var offsets: [Int] = []
        for i in 0..<count { offsets.append(try integer(table+3*i,3)) }
        try require(offsets[0] == 0 && offsets[count-1] == size && zip(offsets,offsets.dropFirst()).allSatisfy { $0 <= $1 }, "Invalid index coverage")
        try require(streetID >= 0 && streetID < count-1, "Street outside index")
        var result = NumericStreet(queriedStreetID: streetID, canonicalStreetID: streetID)
        if entries == 0 || entries >= 0x80000000 { return result }
        var canonical = streetID
        while offsets[canonical] < offsets[canonical+1] && frame[payload+offsets[canonical]] == 0 {
            var c = Cursor(bytes: frame, end: payload+offsets[canonical+1], position: payload+offsets[canonical]+1)
            var distance = 0
            while true {
                let byte = try c.take(); distance = distance*128+(byte & 127)
                try require(distance <= 0xffffffff, "Alias overflows uint32")
                if byte < 128 { break }
            }
            try require(c.position == c.end, "Alias has trailing bytes")
            let target = canonical-1-distance
            try require(target >= 0 && target < canonical, "Alias outside earlier streets")
            result.aliases.append(NumericAlias(streetID: canonical, targetStreetID: target, distance: distance)); canonical = target
        }
        result.canonicalStreetID = canonical
        var c = Cursor(bytes: frame, end: payload+offsets[canonical+1], position: payload+offsets[canonical])
        var block: Int?, word: Int?, control = 0
        while c.position < c.end {
            let start = c.position, flag = try c.take(), low = flag & 15, high = flag >> 4
            try require(flag != 0, "Zero flag within numeric stream")
            if low == 4 { control = high; result.controls.append(NumericControl(frameOffset: start, value: control)); continue }
            try require(low != 12 && low != 13, "Derived descriptors require right slot")
            let left = try c.side(low), right = try c.side(high,left: left), chain = c.position
            var links: [NumericLink] = []
            while true {
                let head = try c.take()
                if head & 64 != 0 {
                    word = try (head & 63)*256+c.take()
                    let upper = try c.take()
                    if upper & 128 != 0 { block = try (upper & 127)*256+c.take() } else { block = upper }
                } else {
                    guard let previous = word, block != nil else { throw HouseNumericError.invalid("First reference must be absolute") }
                    let delta = try head & 32 != 0 ? ((head & 31)*256+c.take())-4096 : (head & 31)-16
                    word = (previous+delta) & 0x7fff
                }
                links.append(NumericLink(block: block!, wordIndex: word!))
                if head & 128 == 0 { break }
            }
            result.groups.append(NumericGroup(groupIndex: result.groups.count, frameOffset: start, frameEnd: c.position,
                flags: flag, control: control, left: left, right: right, chainOffset: chain, links: links))
        }
        result.terminalControl = control; result.status = result.groups.isEmpty ? -1 : 0
        return result
    }
}
