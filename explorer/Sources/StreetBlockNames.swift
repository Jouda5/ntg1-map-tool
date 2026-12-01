import Foundation

struct BlockStreetName: Codable {
    let nameID: Int
    let text: String
    let byteStart: Int
    let byteEnd: Int
    let reuse: Int
    let area: Int
    let tag: Int?
    let blockOrdinals: [Int]
    let trailerBytes: [UInt8]
}

enum StreetBlockNames {
    static func read(_ frame: [UInt8]) throws -> [BlockStreetName] {
        try demand(frame.count >= 100 && ascii(frame[0..<16]) == "ZE-NAMEN        " &&
                   uint(frame,16,big:true)+20 == frame.count && uint(frame,20,2,big:true) == 2,
                   "Complete version-2 ZE frame required")
        let count = uint(frame,36,big:true), words = uint(frame,40,big:true)
        let start = uint(frame,64,big:true), size = uint(frame,68,big:true)
        let anchorCount = uint(frame,24,big:true), anchors = uint(frame,28,big:true)
        try demand(count == uint(frame,60,big:true) && words >= 100 && words <= frame.count &&
                   count <= (frame.count-words)/2 && uint(frame,44,big:true) == 2*count &&
                   start >= 100 && start <= frame.count && size <= frame.count-start &&
                   anchors >= 100 && anchors <= frame.count && anchorCount <= (frame.count-anchors)/12 &&
                   uint(frame,32,big:true) == anchorCount*12 && uint(frame,48,big:true) == 250 &&
                   uint(frame,56,big:true) == 2500, "Invalid block-name regions")
        let tokens = try NameDecoder.tokens(frame, offset: uint(frame,52,big:true))
        let stream = Array(frame[start..<start+size])
        var cursor = 0, previous: [UInt8] = [], result: [BlockStreetName] = []
        for index in 0..<count {
            let word = uint(frame,words+2*index,2,big:true), reuse = word & 31, begin = cursor
            try demand(reuse <= previous.count, "Block-name prefix exceeds previous text")
            let full = try NameDecoder.readText(stream,at: &cursor,tokens: tokens,prefix: Array(previous.prefix(reuse)))
            try demand(!full.dropLast().contains(2), "Embedded block-name terminator")
            var tag: Int?
            if word & 64 != 0 {
                try demand(cursor+2 <= stream.count, "Truncated block-name tag")
                tag = uint(stream,cursor,2,big:true); cursor += 2
            }
            let trailerStart = cursor
            var blocks: [Int] = []
            if word & 128 != 0 {
                while true {
                    try demand(cursor < stream.count, "Truncated block-list lead")
                    let lead = Int(stream[cursor]), code = lead & 127
                    cursor += 1
                    let value: Int
                    if code < 126 {
                        value = code
                    } else if code == 126 {
                        try demand(cursor < stream.count, "Truncated byte block extension")
                        value = 126+Int(stream[cursor]); cursor += 1
                    } else {
                        try demand(cursor+2 <= stream.count, "Truncated word block extension")
                        value = uint(stream,cursor,2,big:true) & 32767; cursor += 2
                    }
                    blocks.append(value)
                    if lead < 128 { break }
                }
            }
            result.append(BlockStreetName(nameID: index,text: NameDecoder.display(Array(full.dropLast())),
                byteStart: begin,byteEnd: cursor,reuse: reuse,area: word >> 8,tag: tag,blockOrdinals: blocks,
                trailerBytes: Array(stream[trailerStart..<cursor])))
            previous = full
        }
        try demand(cursor == stream.count, "Block names must consume the full stream")
        let resets = Set(result.filter { $0.reuse == 0 }.map(\.byteStart))
        for index in 0..<anchorCount {
            try demand(resets.contains(uint(frame,anchors+12*index+8,big:true)), "Block-name anchor misses reset")
        }
        return result
    }
}
