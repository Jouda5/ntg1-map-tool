import Foundation

struct TileDirectory: Codable {
    var neighbors:[Int:[Int]]=[:]
    var memberTiles:[String:Int]=[:]
    var tileMembers:[Int:[String]]=[:]
    var asymmetricPairs:[[Int]]=[]
    var omittedHeaders:[String]=[]
    var sourceOffset=0
    static func parse(_ b:[UInt8]) throws -> [Int:[Int]] {
        try demand(b.count>=6 && b.count%2==0 && uint(b,0,2,big:true)==1,"Unsupported neighbor directory")
        var rows:[Int:[Int]]=[:],current:[Int]=[],padding=false
        for at in stride(from:4,to:b.count,by:2) {
            let w=uint(b,at,2,big:true)
            if w==65535 {
                if current.isEmpty {padding=true;continue}
                try demand(!padding && rows[current[0]]==nil,"Duplicate or misplaced tile directory row")
                rows[current[0]]=Array(current.dropFirst());current=[]
            } else {try demand(!padding,"Data after neighbor-directory padding");current.append(w)}
        }
        try demand(current.isEmpty,"Unterminated neighbor list")
        for (id,ns) in rows {try demand(Set(ns).count==ns.count && !ns.contains(id) && ns.allSatisfy{rows[$0] != nil},"Invalid neighbor references")}
        return rows
    }
    static func decode(_ disc:Disc) throws -> TileDirectory {
        try demand(disc.knownMap,"Tile directory requires recovery map")
        guard let xah=disc.members.first(where:{$0.name=="ED722.xah"}),let section=try disc.inspect(xah).sections.first(where:{$0.name=="NACHBARN" && $0.missing==0}) else {throw ReadError.invalid("No intact neighbor directory")}
        var result=TileDirectory();result.sourceOffset=xah.offset+section.offset
        result.neighbors=try parse(disc.read(xah.offset+section.offset+20,section.size-20))
        for item in disc.members where item.kind=="xac" {
            guard item.size>=100,disc.missing(item.offset,100)==0 else{result.omittedHeaders.append(item.name);continue}
            let b=try disc.read(item.offset,100)
            guard ascii(b[0..<16]).trimmingCharacters(in:.whitespaces)=="XAC HEADER",uint(b,20,2,big:true)==9 else {result.omittedHeaders.append(item.name);continue}
            let id=uint(b,76,2,big:true)
            try demand(result.neighbors[id] != nil,"Tile header ID absent from neighbor directory")
            result.memberTiles[item.name]=id;result.tileMembers[id,default:[]].append(item.name)
        }
        for id in result.neighbors.keys.sorted() {for other in result.neighbors[id]! where !result.neighbors[other]!.contains(id) {result.asymmetricPairs.append([id,other])}}
        return result
    }
}

struct NeighborMap {
    let name: String
    let map: DecodedMap
    var sparse: Bool { name.hasSuffix("_2.xac") }
}

extension TileDirectory {
    // Preserve outgoing directory relationships; never expand neighbors of neighbors.
    func directMembers(for name: String) -> [String] {
        guard let id = memberTiles[name] else { return [] }
        return (neighbors[id] ?? []).flatMap { tileMembers[$0] ?? [] }.sorted()
    }
}
