import Foundation

struct SmartIndexEntry: Codable {
    let tileID:Int
    let unknownWord:Int
    let directoryOffset:Int
    let payloadOffset:Int
    let payloadSize:Int
    let namesSize:Int
}
enum SmartIndexDecoder {
    static func decode(_ disc:Disc,_ item:Item) throws -> [SmartIndexEntry] {
        try demand(["b","v"].contains(item.kind) && (disc.contentIsVerified || disc.knownMap),"Unsupported smart container")
        let inspection=try disc.inspect(item)
        guard let header=inspection.sections.first,header.name=="VERYSMART XAC HD",header.missing==0 else {throw ReadError.invalid("No intact smart directory")}
        let b=try disc.read(item.offset+20,header.size-20),stride=item.kind=="b" ? 16:12
        try demand(b.count>=4 && uint(b,0,2,big:true)==1,"Unsupported smart directory version")
        let count=uint(b,2,2,big:true)
        try demand(b.count==4+count*stride,"Smart directory stride mismatch")
        let sections=Dictionary(uniqueKeysWithValues:inspection.sections.map{($0.offset,$0)})
        var entries:[SmartIndexEntry]=[],cursor=header.size
        for i in 0..<count {
            let p=4+i*stride,tile=uint(b,p,2,big:true),offset=uint(b,p+4,big:true),length=uint(b,p+8,big:true),names=item.kind=="b" ? uint(b,p+12,big:true):0
            guard let marker=sections[cursor],marker.name=="SMART XAC HEADER",marker.size==24,marker.missing==0 else {throw ReadError.invalid("Unresolved or missing smart entry sections")}
            let mh=try disc.read(item.offset+cursor+20,4)
            try demand(uint(mh,0,2,big:true)==1 && uint(mh,2,2,big:true)==tile && offset==cursor+24,"Smart tile ID or offset mismatch")
            if length>0 {
                guard let data=sections[offset] else {throw ReadError.invalid("Missing smart payload section")}
                try demand(data.name==(item.kind=="b" ? "VEKTORBLOCK":"LAYER 1 VERWEISE") && data.size==length,"Smart payload length or kind mismatch")
            }
            if item.kind=="b" {
                guard let text=sections[offset+length] else {throw ReadError.invalid("Missing smart names section")}
                try demand(text.name=="ZF-NAMEN" && text.size==names,"Smart names length mismatch")
            }
            entries.append(SmartIndexEntry(tileID:tile,unknownWord:uint(b,p+2,2,big:true),directoryOffset:20+p,payloadOffset:offset,payloadSize:length,namesSize:names))
            cursor=offset+length+names
        }
        try demand(cursor==item.size,"Smart directory does not account for the entire container")
        return entries
    }
}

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
        try demand(disc.contentIsVerified || disc.knownMap,"Tile directory requires a fully verified ISO")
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
