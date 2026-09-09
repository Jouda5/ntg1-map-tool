import Foundation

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
        guard disc.knownMap else{return []}
        return try disc.inspect(item).sections.compactMap {s in
            guard ["ZE-NAMEN","LOCAL POIS"].contains(s.name),s.missing==0 else{return nil}
            return try table(disc.read(item.offset+s.offset+20,s.size-20),section:s)
        }
    }
}
