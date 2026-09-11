import Foundation
import CryptoKit

enum ReadError: Error, LocalizedError {
    case invalid(String)
    var errorDescription: String? { if case let .invalid(s) = self { return s }; return nil }
}
func demand(_ condition: Bool, _ message: String) throws {
    if !condition { throw ReadError.invalid(message) }
}
func uint(_ bytes: [UInt8], _ offset: Int, _ length: Int = 4, big: Bool = false) -> Int {
    guard offset >= 0, length <= 4, offset + length <= bytes.count else { return 0 }
    let part = Array(bytes[offset..<offset+length])
    return (big ? part : Array(part.reversed())).reduce(0) { ($0 << 8) | Int($1) }
}
func ascii(_ bytes: ArraySlice<UInt8>) -> String {
    String(bytes: bytes.prefix(while: { $0 != 0 }), encoding: .ascii) ?? ""
}
func hex(_ n: Int) -> String { String(format: "0x%08llX", Int64(n)) }
func pretty(_ n: Int) -> String { ByteCountFormatter.string(fromByteCount: Int64(n), countStyle: .file) }

struct Damage: Codable {
    let start: Int
    let size: Int
    let status: String
    var end: Int { start + size }
}
struct Item: Identifiable, Hashable, Codable {
    let id: String
    let name: String
    let parent: String
    let offset: Int
    let size: Int
    let directoryOffset: Int
    let storedWord: Int?
    let missing: Int
    var kind: String { (name as NSString).pathExtension.lowercased() }
}
struct Section: Identifiable, Codable {
    var id: Int { offset }
    let name: String
    let offset: Int
    let size: Int
    let versionWord: Int
    let missing: Int
}
struct Inspection {
    var sections: [Section] = []
    var consumed = 0
    var explanation = ""
}
struct StringHit: Identifiable {
    var id: Int { offset }
    let offset: Int
    let text: String
}

final class Disc: @unchecked Sendable {
    let url: URL
    let size: Int
    let mapURL: URL?
    let file: FileHandle
    let lock = NSLock()
    var damage: [Damage] = []
    var containers: [Item] = []
    var members: [Item] = []
    var warnings: [String] = []
    var expectedMD5: [String: String] = [:]
    var verifiedMD5Count = 0
    var contentIsVerified: Bool { verifiedMD5Count > 0 }
    var mapExtent = 0
    var knownMap = false
    var descriptor = ""
    var mapStamp = ""

    // Normal callers only get a source after its filesystem, recovery state, and
    // vendor manifest have all been verified.  The opt-out exists solely for the
    // synthetic malformed-image parser tests in Tests.swift.
    init(url: URL, mapURL: URL? = nil, requireFullIntegrity: Bool = true) throws {
        self.url = url.standardizedFileURL.resolvingSymlinksInPath()
        self.file = try FileHandle(forReadingFrom: self.url)
        self.size = Int(try FileManager.default.attributesOfItem(atPath: self.url.path)[.size] as? UInt64 ?? 0)
        let automatic = self.url.deletingPathExtension().appendingPathExtension("map")
        self.mapURL = mapURL ?? (FileManager.default.fileExists(atPath: automatic.path) ? automatic : nil)
        if let map = self.mapURL {
            try loadMap(map)
        }
        try parseISO()
        try parseArchives()
        if requireFullIntegrity { try verifyFullIntegrity() }
    }
    deinit { try? file.close() }

    func read(_ start: Int, _ count: Int) throws -> [UInt8] {
        try demand(start >= 0 && count >= 0 && start <= size && count <= size - start, "Read outside ISO bounds")
        lock.lock(); defer { lock.unlock() }
        try file.seek(toOffset: UInt64(start))
        let data = try file.read(upToCount: count) ?? Data()
        try demand(data.count == count, "Short read: source may have changed")
        return Array(data)
    }
    func missing(_ start: Int, _ length: Int) -> Int {
        damage.reduce(0) { $0 + max(0, min(start + length, $1.end) - max(start, $1.start)) }
    }
    func loadMap(_ url: URL) throws {
        let content = try String(contentsOf: url, encoding: .utf8)
        mapStamp = content.components(separatedBy:.newlines).first(where:{$0.hasPrefix("# Current time:")})?.replacingOccurrences(of:"# Current time:",with:"").trimmingCharacters(in:.whitespaces) ?? "Timestamp not present"
        var next = 0
        for line in content.components(separatedBy: .newlines) {
            let p = line.split(whereSeparator: { $0.isWhitespace }).map(String.init)
            guard !line.trimmingCharacters(in: .whitespaces).hasPrefix("#"), p.count == 3, ["+", "-", "/", "*", "?"].contains(p[2]) else { continue }
            func number(_ s: String) -> Int? { s.lowercased().hasPrefix("0x") ? Int(s.dropFirst(2), radix: 16) : Int(s) }
            guard let start = number(p[0]), let length = number(p[1]) else { throw ReadError.invalid("Invalid map number") }
            try demand(start == next && length > 0 && start <= size && length <= size-start, "Map has gaps, overlaps or ranges outside the ISO")
            if p[2] != "+" { damage.append(Damage(start: start, size: length, status: p[2])) }
            next = start + length
        }
        try demand(next == size, "Map extent differs from ISO size; choose the matching map")
        mapExtent = next; knownMap = true
    }
    func parseISO() throws {
        var chosen: [UInt8]?; var joliet = false; var terminated = false
        for sector in 16..<80 {
            let d = try read(sector*2048, 2048)
            try demand(Array(d[1..<6]) == Array("CD001".utf8), "Invalid ISO volume descriptor")
            try demand(missing(sector*2048,2048) == 0, "Volume descriptor overlaps unresolved sectors")
            if d[0] == 1 { chosen = d }
            if d[0] == 2 && d[88] == 0x25 && d[89] == 0x2f && [0x40,0x43,0x45].contains(d[90]) { chosen = d; joliet = true }
            if d[0] == 255 { terminated = true; break }
        }
        try demand(terminated, "ISO volume-descriptor sequence has no terminator")
        guard let d = chosen else { throw ReadError.invalid("No supported ISO directory") }
        try demand(uint(d,128,2)==2048, "Only 2048-byte ISO logical blocks are supported")
        try demand(uint(d,80) * 2048 <= size, "Truncated ISO volume")
        descriptor = "\(joliet ? "Joliet" : "ISO9660") · \(uint(d,80)) sectors · root LBA \(uint(d,158))"
        var visited = Set<Int>()
        func walk(_ offset: Int, _ length: Int, _ parent: String, _ depth: Int) throws {
            try demand(depth < 24 && length <= 16*1024*1024, "Directory limits exceeded")
            try demand(missing(offset,length)==0,"Directory overlaps unresolved sectors")
            if visited.contains(offset) { return }; visited.insert(offset)
            let data = try read(offset,length); var p=0
            while p < data.count {
                let n=Int(data[p]); if n==0 { p=(p/2048+1)*2048; continue }
                try demand(n>=34 && p+n<=data.count, "Malformed directory record")
                let r=Array(data[p..<p+n]); let recordOffset=offset+p; p+=n
                let nameSize=Int(r[32]); try demand(33+nameSize<=n,"Invalid ISO filename")
                let nb=Array(r[33..<33+nameSize]); if nb == [0] || nb == [1] { continue }
                let name=String(data:Data(nb), encoding:joliet ? .utf16BigEndian : .ascii) ?? "unknown"
                let start=uint(r,2)*2048;let bytes=uint(r,10)
                try demand(uint(r,2)==uint(r,6,big:true) && bytes==uint(r,14,big:true),"ISO endian fields disagree")
                try demand(start<=size && bytes<=size-start,"ISO file extent out of bounds")
                try demand(r[1]==0 && r[26]==0 && r[27]==0 && r[25]&128==0,"Unsupported extended, interleaved or multi-extent file")
                if r[25]&2 != 0 { try walk(start,bytes,parent+name+"/",depth+1) }
                else { containers.append(Item(id:"iso:\(start):\(name)",name:name,parent:parent,offset:start,size:bytes,directoryOffset:recordOffset,storedWord:nil,missing:missing(start,bytes))) }
            }
        }
        try walk(uint(d,158)*2048,uint(d,166),"",0)
        for item in containers where item.kind == "md5" && item.size < 1024*1024 {
            let text=String(bytes:try read(item.offset,item.size),encoding:.utf8) ?? ""
            for line in text.components(separatedBy:.newlines) {
                let parts=line.split(whereSeparator: { $0.isWhitespace })
                guard parts.count >= 2 else { continue }
                let digest=String(parts[0]).lowercased()
                let filename=String(parts[1]).trimmingCharacters(in:CharacterSet(charactersIn:"*"))
                guard digest.count == 32 && digest.allSatisfy({ $0.isHexDigit }) && !filename.isEmpty else { continue }
                expectedMD5[filename.lowercased()] = digest
            }
        }
    }
    func parseArchives() throws {
        for item in containers where item.size >= 544 {
            let h=try read(item.offset,544)
            guard ascii(h[20..<24]) == "FLDB" else { continue }
            try demand(missing(item.offset,544)==0,"FLDB header is unresolved")
            let table=uint(h,0), count=uint(h,12), stride=uint(h,16)
            try demand(table==544 && stride==36 && count<=100000 && table+count*stride<=item.size,"Unsupported FLDB table layout")
            try demand(missing(item.offset+table,count*stride)==0,"FLDB directory overlaps missing sectors")
            let data=try read(item.offset+table,count*stride)
            var end=table+count*stride
            for i in 0..<count {
                let r=Array(data[i*stride..<(i+1)*stride]);let off=uint(r,0), len=uint(r,4), name=ascii(r[8..<32])
                try demand(!name.isEmpty && off>=end && off<=item.size && len<=item.size-off,"Invalid or overlapping FLDB member \(i) in \(item.name)")
                let abs=item.offset+off
                members.append(Item(id:"member:\(abs):\(name)",name:name,parent:item.name,offset:abs,size:len,directoryOffset:item.offset+table+i*stride,storedWord:uint(r,32),missing:missing(abs,len)))
                end=off+len
            }
        }
    }
    func inspect(_ item: Item) throws -> Inspection {
        var result=Inspection();var pos=0
        while pos+20<=item.size && result.sections.count<50000 {
            if missing(item.offset+pos,20)>0 { result.explanation="Stopped at an unresolved section header at \(hex(pos)).";break }
            let h=try read(item.offset+pos,min(24,item.size-pos))
            guard h[0..<16].allSatisfy({$0>=32 && $0<=95}), h[0..<16].contains(where:{$0>=65 && $0<=90}) else { break }
            let name=ascii(h[0..<16]).trimmingCharacters(in:.whitespaces)
            let length=uint(h,16,big:true)
            guard length>=4, length<=item.size-pos-20 else { break }
            result.sections.append(Section(name:name,offset:pos,size:length+20,versionWord:uint(h,20,2,big:true),missing:missing(item.offset+pos,length+20)))
            pos+=length+20
        }
        result.consumed=pos
        if result.explanation.isEmpty {
            result.explanation=pos==item.size ? "Section boundaries account for every byte of this file." : "\(pos) of \(item.size) bytes accounted for by the observed section framing. Remaining bytes are undecoded."
        }
        return result
    }
    func strings(_ item: Item, offset: Int, count: Int = 65536) throws -> [StringHit] {
        let data=try read(item.offset+offset,min(count,item.size-offset));var hits:[StringHit]=[];var start=0;var run:[UInt8]=[]
        func flush() { if run.count>=6 { hits.append(StringHit(offset:offset+start,text:String(bytes:run,encoding:.ascii) ?? "")) };run=[] }
        for (i,b) in data.enumerated() {
            if b>=32 && b<=126 && missing(item.offset+offset+i,1)==0 { if run.isEmpty {start=i}; if run.count<512 {run.append(b)} }
            else {flush()}
        };flush();return Array(hits.prefix(1000))
    }
    func md5(_ item: Item) throws -> String {
        var hasher=Insecure.MD5();var p=0
        while p<item.size { let n=min(4*1024*1024,item.size-p);hasher.update(data:Data(try read(item.offset+p,n)));p+=n }
        return hasher.finalize().map {String(format:"%02x",$0)}.joined()
    }
    func verifyFullIntegrity() throws {
        try demand(damage.isEmpty, "ISO is not fully recovered: the selected ddrescue map marks \(damage.reduce(0) { $0 + $1.size }) unresolved bytes")
        let payloads=containers.filter { $0.kind != "md5" }
        try demand(!payloads.isEmpty, "ISO has no payload files to validate")
        try demand(!expectedMD5.isEmpty, "ISO has no readable MD5 manifest; full-content validation is required")
        var checked=0
        for item in payloads {
            guard let expected=expectedMD5[item.name.lowercased()] else {
                throw ReadError.invalid("MD5 manifest does not cover ISO file: \(item.name)")
            }
            let actual=try md5(item)
            try demand(actual == expected, "MD5 mismatch for ISO file: \(item.name)")
            checked += 1
        }
        try demand(expectedMD5.count == checked, "MD5 manifest contains entries that do not correspond to ISO files")
        verifiedMD5Count=checked
    }
    func extract(_ item: Item, to destination: URL) throws {
        let dest=destination.standardizedFileURL.resolvingSymlinksInPath()
        try demand(dest != url && dest != mapURL?.standardizedFileURL.resolvingSymlinksInPath(),"Cannot overwrite recovery inputs")
        try demand(!FileManager.default.fileExists(atPath:dest.path),"Choose a new filename; existing files are never overwritten")
        try demand(FileManager.default.createFile(atPath:dest.path,contents:nil),"Could not create output")
        let target=try FileHandle(forWritingTo:dest); defer {try? target.close()}
        var p=0
        while p<item.size {let n=min(4*1024*1024,item.size-p);try target.write(contentsOf:Data(try read(item.offset+p,n)));p+=n}
    }
}
