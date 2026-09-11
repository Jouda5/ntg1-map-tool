import Foundation

struct NameLink: Codable {
    let nameID:Int
    let blockOrdinal:Int
    let linkOffset:Int
    let sourceOffset:Int
}
struct NameLinks: Codable {
    var links:[NameLink]=[]
    var groups=0
    var declaredGroups=0
    var declaredLinks=0
    var roundTripVerified=false
}

struct NameEntry: Identifiable, Codable {
    var id:Int {offset}
    let offset:Int
    let label:String
    let value:String
}
struct NameTable: Identifiable, Codable {
    var id:Int {offset}
    let offset:Int
    let section:String
    let declaredNames:Int
    let encodedOffset:Int
    let encodedSize:Int
    let entries:[NameEntry]
}
enum NameDecoder {
    static func associations(_ b:[UInt8], sectionOffset:Int, vectorOffsets:[Int]) throws -> NameLinks {
        try demand(b.count>=68 && uint(b,0,2,big:true)==2,"Unsupported street association header")
        let names=uint(b,16,big:true),start=uint(b,60,big:true)-20,size=uint(b,64,big:true)
        try demand(start>=0 && start<=b.count && size>=8 && size<=b.count-start,"Street association bounds")
        let end=start+size
        var p=start,result=NameLinks(),rebuilt:[UInt8]=[]
        func emit(_ value:Int,_ width:Int) {for i in (0..<width).reversed(){rebuilt.append(UInt8((value>>(8*i))&255))}}
        result.declaredGroups=uint(b,52,big:true);result.declaredLinks=uint(b,56,big:true)
        var terminated=false
        while p+8<=end {
            if b[p..<p+8].allSatisfy({$0==255}) {try demand(p+8==end,"Unexpected association trailer");rebuilt.append(contentsOf:repeatElement(255,count:8));terminated=true;break}
            let block=uint(b,p,2,big:true),length=uint(b,p+4,big:true)
            try demand(block<vectorOffsets.count && length%2==0 && length<=end-p-8,"Invalid street association block")
            emit(block,2);emit(uint(b,p+2,2,big:true),2);emit(length,4)
            var name:Int?
            for at in stride(from:p+8,to:p+8+length,by:2) {
                let word=uint(b,at,2,big:true)
                if word&0x8000 != 0 {name=word&0x7fff;try demand(name!<names,"Street name ID outside table");result.groups+=1;emit(0x8000|name!,2)}
                else {
                    try demand(name != nil && word>=20 && word%2==0,"Street link without name or invalid address")
                    result.links.append(NameLink(nameID:name!,blockOrdinal:block,linkOffset:vectorOffsets[block]+word,sourceOffset:sectionOffset+20+at))
                    emit(result.links.last!.linkOffset-vectorOffsets[block],2)
                }
            }
            let next=(p+8+length+3) & ~3
            try demand(next<=end,"Association alignment outside region")
            rebuilt.append(contentsOf:b[p+8+length..<next]);p=next
        }
        try demand(terminated && result.groups==result.declaredGroups && result.links.count==result.declaredLinks,"Street association count or termination mismatch")
        try demand(rebuilt==Array(b[start..<end]),"Street association round-trip mismatch")
        result.roundTripVerified=true
        return result
    }
    // These are verified table boundaries, not a complete compressed-name grammar.
    static func table(_ b:[UInt8], section:Section) throws -> NameTable {
        let street=section.name=="ZE-NAMEN"
        try demand(b.count>=64 && (street || section.name=="LOCAL POIS"),"Unsupported name section")
        try demand(uint(b,0,2,big:true)==(street ? 2:9),"Unsupported name version")
        let count=uint(b,street ? 16:4,big:true)
        let anchors=uint(b,street ? 4:24,big:true)
        let anchorOffset=uint(b,street ? 8:28,big:true)-20
        let anchorSize=uint(b,street ? 12:32,big:true)
        let dictionaryCount=uint(b,street ? 28:44,street ? 4:2,big:true)
        let dictionaryOffset=uint(b,street ? 32:46,big:true)-20
        let dictionarySize=uint(b,street ? 36:50,big:true)
        let encodedOffset=uint(b,street ? 44:8,big:true)-20
        let encodedSize=uint(b,street ? 48:12,big:true)
        func fits(_ offset:Int,_ size:Int)->Bool {offset>=0 && size>=0 && offset<=b.count && size<=b.count-offset}
        try demand(anchors<=b.count/12 && anchorSize==anchors*12 && fits(anchorOffset,anchorSize),"Invalid name search index")
        try demand(dictionaryCount==250 && dictionarySize==2500 && fits(dictionaryOffset,dictionarySize),"Unsupported name dictionary")
        try demand(fits(encodedOffset,encodedSize),"Invalid compressed name region")
        var entries:[NameEntry]=[]
        func readable(_ bytes:ArraySlice<UInt8>)->String {
            bytes.prefix(while:{$0 != 0}).map {v in v>=32 && v<127 ? String(UnicodeScalar(v)):String(format:"<%02X>",v)}.joined()
        }
        for i in 0..<anchors {
            let p=anchorOffset+i*12,relative=uint(b,p+8,big:true)
            try demand(relative<encodedSize,"Search anchor outside compressed names")
            entries.append(NameEntry(offset:section.offset+20+p,label:"Search anchor \(i)",value:readable(b[p..<p+8])+" → encoded +\(relative)"))
        }
        for i in 0..<dictionaryCount {
            let p=dictionaryOffset+i*10
            entries.append(NameEntry(offset:section.offset+20+p,label:String(format:"Token %02X",i+6),value:readable(b[p..<p+10])))
        }
        return NameTable(offset:section.offset,section:section.name,declaredNames:count,encodedOffset:section.offset+20+encodedOffset,encodedSize:encodedSize,entries:entries)
    }
    static func decode(_ disc:Disc,_ item:Item) throws -> [NameTable] {
        guard disc.contentIsVerified || disc.knownMap else{return []}
        return try disc.inspect(item).sections.compactMap {s in
            guard ["ZE-NAMEN","LOCAL POIS"].contains(s.name),s.missing==0 else{return nil}
            return try table(disc.read(item.offset+s.offset+20,s.size-20),section:s)
        }
    }
}
