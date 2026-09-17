import Foundation

// XAC v9 header offsets partition a contiguous vector-block region. Their
// routing/display meanings are deliberately not assigned here.
struct VectorBlockPartitions:Codable {
    let member:String
    let base:Int
    let span:Int
    let blockOffsets:[Int]
    let cutoffBytes:[Int]
    let cutoffOrdinals:[Int]
    // Fields 164 and 168 subdivide the first and third partition bands.
    // These names describe placement only, not navigation behavior.
    let subcutoffBytes:[Int]
    let subcutoffOrdinals:[Int]
    // Encodes only header bytes 112..<140; callers must supply valid blocks and
    // update every other relocated reference independently.
    static func encodeFields(base:Int,blockSizes:[Int],cutoffOrdinals:[Int]) throws -> [UInt8] {
        try demand(cutoffOrdinals.count==4 && cutoffOrdinals.allSatisfy{(0...blockSizes.count).contains($0)} && zip(cutoffOrdinals,cutoffOrdinals.dropFirst()).allSatisfy{$0<=$1},"Invalid vector cutoff ordinals")
        if blockSizes.isEmpty {
            try demand(base==0xffffffff,"Empty vector region requires absent-base sentinel")
            return [0,0,0,0,255,255,255,255]+[UInt8](repeating:0,count:20)
        }
        try demand((140...0xffffffff).contains(base) && base%4==0 && blockSizes.count<=0xffffffff,"Invalid vector region base or count")
        var starts=[0]
        for size in blockSizes {
            try demand((24...0xffffffff).contains(size) && size%4==0 && starts.last!<=0xffffffff-size,"Invalid vector block size or span overflow")
            starts.append(starts.last!+size)
        }
        try demand(base<=0xffffffff-starts.last!,"Vector region end exceeds u32")
        let fields=[blockSizes.count,base,starts.last!]+cutoffOrdinals.map{starts[$0]}
        return fields.flatMap{value in stride(from:24,through:0,by:-8).map{UInt8((value>>$0)&255)}}
    }
    // Only bytes 164..<172. Unknown intervening fields are never regenerated.
    static func encodeSubcutoffFields(base:Int,blockSizes:[Int],cutoffOrdinals:[Int],subcutoffOrdinals:[Int]) throws -> [UInt8] {
        _ = try encodeFields(base:base,blockSizes:blockSizes,cutoffOrdinals:cutoffOrdinals)
        try demand(blockSizes.isEmpty || base>=172,"Vector base overlaps subcutoff fields")
        try demand(subcutoffOrdinals.count==2 && (0...cutoffOrdinals[0]).contains(subcutoffOrdinals[0]) && (cutoffOrdinals[1]...cutoffOrdinals[2]).contains(subcutoffOrdinals[1]),"Invalid vector subcutoff ordinals")
        let values=subcutoffOrdinals.map{blockSizes.prefix($0).reduce(0,+)}
        return values.flatMap{value in stride(from:24,through:0,by:-8).map{UInt8((value>>$0)&255)}}
    }
    static func decode(_ disc:Disc,_ item:Item) throws -> VectorBlockPartitions {
        try demand(item.size>=172 && disc.missing(item.offset,172)==0,"Truncated or unresolved vector partition header")
        let header=try disc.read(item.offset,172)
        let blocks=try disc.inspect(item).sections.filter{$0.name=="VEKTORBLOCK"}
        return try parse(header:header,blocks:blocks,member:item.name,memberSize:item.size)
    }
    static func parse(header:[UInt8],blocks:[Section],member:String,memberSize:Int) throws -> VectorBlockPartitions {
        try demand(header.count>=172 && ascii(header[0..<16]).trimmingCharacters(in:.whitespaces)=="XAC HEADER" && uint(header,20,2,big:true)==9,"Unsupported vector partition header")
        let headerSize=uint(header,16,big:true)+20
        try demand(headerSize>=172 && headerSize<=memberSize,"Invalid XAC header size")
        let base=uint(header,116,big:true),span=uint(header,120,big:true)
        try demand(blocks.count==uint(header,112,big:true),"Vector partition count mismatch")
        if blocks.isEmpty {
            try demand(base==0xffffffff && span==0,"Invalid empty vector region")
        } else {
            try demand(base>=headerSize && base%4==0 && base<=memberSize && span<=memberSize-base,"Vector region outside member")
            var cursor=base
            for block in blocks {
                try demand(block.name=="VEKTORBLOCK" && block.offset==cursor && block.size>=24 && block.size%4==0 && block.size<=memberSize-cursor,"Invalid or noncontiguous vector region")
                cursor+=block.size
            }
            try demand(cursor==base+span,"Vector partition span mismatch")
        }
        let starts=blocks.map{$0.offset-base}+[span]
        let bytes=stride(from:124,through:136,by:4).map{uint(header,$0,big:true)}
        try demand(zip(bytes,bytes.dropFirst()).allSatisfy{$0<=$1},"Unordered vector cutoffs")
        var ordinals:[Int]=[]
        for value in bytes {
            guard let ordinal=starts.firstIndex(of:value) else {throw ReadError.invalid("Vector cutoff misses block boundary")}
            ordinals.append(ordinal)
        }
        let subbytes=[164,168].map{uint(header,$0,big:true)}
        var subordinals:[Int]=[]
        for value in subbytes {
            guard let ordinal=starts.firstIndex(of:value) else {throw ReadError.invalid("Vector subcutoff misses block boundary")}
            subordinals.append(ordinal)
        }
        try demand(subordinals[0]<=ordinals[0] && (ordinals[1]...ordinals[2]).contains(subordinals[1]),"Vector subcutoff outside partition band")
        return VectorBlockPartitions(member:member,base:base,span:span,blockOffsets:blocks.map(\.offset),cutoffBytes:bytes,cutoffOrdinals:ordinals,subcutoffBytes:subbytes,subcutoffOrdinals:subordinals)
    }
}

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
