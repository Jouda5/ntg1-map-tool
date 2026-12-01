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
    var id:String {"\(offset):\(label)"}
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
    // Ported from Dzalex's Python decoder. Keep bytes through prefix reuse;
    // Latin-1 is the reader's display convention, not a complete collation rule.
    static func display(_ bytes:[UInt8]) -> String {String(String.UnicodeScalarView(bytes.map {UnicodeScalar($0)}))}
    static func tokens(_ b:[UInt8],offset:Int) throws -> [[UInt8]] {
        try demand(offset>=0 && offset<=b.count && 2500<=b.count-offset,"Name dictionary outside section")
        return (0..<250).map {i in
            var result:[UInt8]=[]
            for c in b[offset+i*10..<offset+i*10+10] {if c==0 {break};result.append(c);if c==2 {break}}
            return result
        }
    }
    static func readText(_ bytes:[UInt8],at p:inout Int,tokens:[[UInt8]],prefix:[UInt8]=[]) throws -> [UInt8] {
        var text=prefix
        while text.last != 2 {
            try demand(p>=0 && p<bytes.count,"Name text runs past stream")
            let code=Int(bytes[p]);p+=1
            switch code {
            case 1:
                try demand(p<bytes.count,"Truncated literal escape");text.append(bytes[p]);p+=1
            case 2: text.append(2)
            case 3:
                try demand(p<bytes.count,"Truncated literal-run length")
                let count=Int(bytes[p]);p+=1
                try demand(count<=bytes.count-p,"Truncated literal run")
                text.append(contentsOf:bytes[p..<p+count]);p+=count
            case 6...255: text.append(contentsOf:tokens[code-6])
            default: throw ReadError.invalid("Unexpected name control \(code)")
            }
        }
        return text
    }
    static func decodeAll(_ b:[UInt8]) throws -> [StreetName] {
        try demand(b.count>=68 && uint(b,0,2,big:true)==2,"Unsupported street name header")
        let count=uint(b,16,big:true),words=uint(b,20,big:true)-20
        let start=uint(b,44,big:true)-20,size=uint(b,48,big:true)
        let anchors=uint(b,4,big:true),anchorOffset=uint(b,8,big:true)-20
        try demand(words>=0 && words<=b.count && count<=(b.count-words)/2 && uint(b,24,big:true)==count*2,"Invalid street word table")
        try demand(start>=0 && start<=b.count && size<=b.count-start,"Invalid street text region")
        try demand(anchorOffset>=0 && anchorOffset<=b.count && anchors<=(b.count-anchorOffset)/12 && uint(b,12,big:true)==anchors*12,"Invalid street anchors")
        try demand(uint(b,28,big:true)==250 && uint(b,36,big:true)==2500,"Invalid street dictionary")
        let dictionary=try tokens(b,offset:uint(b,32,big:true)-20),stream=Array(b[start..<start+size])
        var p=0,previous:[UInt8]=[],result:[StreetName]=[]
        for id in 0..<count {
            let word=uint(b,words+id*2,2,big:true),reuse=word&31,at=p
            try demand(reuse<=previous.count,"Street prefix exceeds previous name")
            let name=try readText(stream,at:&p,tokens:dictionary,prefix:Array(previous.prefix(reuse)))
            var tag:Int?,trailer:Int?,trailerBytes:[UInt8]=[]
            if word&0x40 != 0 {try demand(p+2<=stream.count,"Truncated street tag");tag=uint(stream,p,2,big:true);p+=2}
            if word&0x80 != 0 {
                var value=0,shift=0,overflow=false
                while true {
                    try demand(p<stream.count,"Truncated street trailer")
                    let c=Int(stream[p]);trailerBytes.append(stream[p]);p+=1
                    if shift<=56 {value |= (c&127)<<shift} else if c&127 != 0 {overflow=true}
                    if c&128==0 {break};shift+=7
                }
                if !overflow {trailer=value}
            }
            result.append(StreetName(nameID:id,text:display(Array(name.dropLast())),byteStart:at,reuse:reuse,area:word>>8,tag:tag,trailer:trailer,trailerBytes:trailer==nil && !trailerBytes.isEmpty ? trailerBytes:nil))
            previous=name
        }
        try demand(p==stream.count,"Street stream not consumed exactly")
        let starts=Set(result.filter{$0.reuse==0}.map(\.byteStart))
        for i in 0..<anchors {try demand(starts.contains(uint(b,anchorOffset+i*12+8,big:true)),"Street anchor misses name start")}
        return result
    }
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
    // Complete street names plus independently addressable POI search anchors.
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
        let decoded=street ? try decodeAll(b):[]
        let dictionary=try tokens(b,offset:dictionaryOffset)
        let stream=Array(b[encodedOffset..<encodedOffset+encodedSize])
        func readable(_ bytes:ArraySlice<UInt8>)->String {
            bytes.prefix(while:{$0 != 0}).map {v in v>=32 && v<127 ? String(UnicodeScalar(v)):String(format:"<%02X>",v)}.joined()
        }
        for i in 0..<anchors {
            let p=anchorOffset+i*12,relative=uint(b,p+8,big:true)
            try demand(relative<encodedSize,"Search anchor outside compressed names")
            var cursor=relative
            let full=try readText(stream,at:&cursor,tokens:dictionary)
            entries.append(NameEntry(offset:section.offset+20+p,label:"Search anchor \(i)",value:readable(b[p..<p+8])+" → encoded +\(relative) ⇒ "+display(Array(full.dropLast()))))
        }
        for name in decoded {entries.append(NameEntry(offset:section.offset+20+encodedOffset+name.byteStart,label:"Name \(name.nameID)",value:name.text))}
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

struct StreetName:Codable {
    let nameID:Int
    let text:String
    let byteStart:Int
    let reuse:Int
    let area:Int
    let tag:Int?
    let trailer:Int?
    // Some source trailers exceed Int64. Their meaning is unknown; retain the
    // exact continuation bytes instead of overflowing or dropping the name.
    var trailerBytes:[UInt8]?
    var reliable=true
}

struct POISubcategory:Codable {
    let id:Int
    let name:String?
    let kind:String
    let inferred:Bool
}
struct POIExtensionReference:Codable {
    let byteOffset:Int
    let linkBlock:Int?
    let linkPrefix:Int
    let linkPrefixBytes:Int
    let linkOffset:Int
    let linkOffsetBytes:Int
}
struct POIReferenceExtension:Codable {
    let rawHex:String
    let referenceCount:Int
    let status:String
    let references:[POIExtensionReference]
    var reason:String?
}
struct MapPOI:Codable {
    let poiID:Int
    let name:String
    let fields:[String:String]
    let category:Int
    let categoryName:String?
    let x:Int
    let y:Int
    let reference:Int
    let z:Int
    let recordExtra:Int?
    let cityNameID:Int
    let cityReferenceExtra:Int?
    let linkBlock:Int?
    let linkPrefix:Int?
    let linkPrefixBytes:Int
    let linkOffset:Int
    let extensionBytes:Int
    let referenceExtension:POIReferenceExtension?
    let flags:Int
    let linkFlags:Int
    let subcategory:POISubcategory?
    var linkRecordOffset:Int?
    var source:String?
    var tooltip:String {
        var lines=[name,categoryName ?? "Category \(category)"]
        if let subcategory {lines.append((subcategory.name ?? "\(subcategory.kind) \(subcategory.id)")+(subcategory.inferred ? " (inferred)":""))}
        for key in POIDecoder.fieldNames {if let value=fields[key],!value.isEmpty {lines.append("\(key): \(value)")}}
        lines.append("POI \(poiID)"+(source.map{" · "+$0} ?? ""))
        return lines.joined(separator:"\n")
    }
}

// LOCAL/GLOBAL POIS v9, ported from webapp/ntg/pois.py. Storage is shared;
// the two UIs remain independent. Every variable read is bounded by its region.
enum POIDecoder {
    // v37 storage subset. Opaque layouts retain bytes without partial links.
    static func referenceExtension(_ raw:[UInt8],globalReferences:Bool=false) throws -> POIReferenceExtension {
        try demand(raw.count>=4 && uint(raw,0,2,big:true)==raw.count,"POI extension size")
        let count=uint(raw,2,2,big:true),hex=raw.map{String(format:"%02x",$0)}.joined()
        func opaque(_ reason:String)->POIReferenceExtension {
            POIReferenceExtension(rawHex:hex,referenceCount:count,status:"opaque",references:[],reason:reason)
        }
        var p=4,refs=[POIExtensionReference]()
        var control=0
        for index in 0..<count {
            // Each even reference starts a new pair, described low nibble first.
            if index%2==0 {
                if p>=raw.count {return opaque("missing control")}
                control=Int(raw[p]);p+=1
                if index==count-1 && control&0xf0 != 0 {return opaque("unused control nibble")}
            }
            let nibble=(control>>(index%2*4))&15
            if nibble&8 != 0 {return opaque("unknown control bit")}
            let pw=(nibble&3)+1,ow=(nibble&4)==0 ? 1:2
            if pw+ow>raw.count-p {return opaque("reference bounds")}
            let prefix=uint(raw,p,pw,big:true)
            refs.append(POIExtensionReference(byteOffset:p,linkBlock:globalReferences ? nil:prefix,linkPrefix:prefix,linkPrefixBytes:pw,linkOffset:uint(raw,p+pw,ow,big:true),linkOffsetBytes:ow))
            p+=pw+ow
        }
        if p != raw.count {return opaque("unconsumed bytes")}
        return POIReferenceExtension(rawHex:hex,referenceCount:count,status:"decoded",references:refs)
    }
    static let fieldNames=["postcode","city","street","houseNumber","phone","field20","brand","extra"]
    static let categories:[Int:String]=[
        1:"MOTORWAY ACCESS",2:"M-WAY JUNCTION",5:"CAR RENTAL",7:"STATION",9:"LIBRARY",10:"POST OFFICE",11:"BUS STATION",12:"CASINO",13:"HIST. MONUMENT",15:"SHOPPING CENTRE",16:"ICE SKATING",17:"FERRY/AUTORAIL",18:"AIRPORT",21:"PARK/RECREATION",22:"ATM CASH",24:"LAW COURT",25:"COMPANY BRANCH",27:"GOLF COURSE",29:"HOTEL/MOTEL",30:"CINEMA",31:"HOSPITAL",32:"GROCERY STORE",33:"EXHIBITION CENTRE",34:"MUSEUM",37:"AERODROME",38:"PARK & RIDE",39:"M.-S. CAR PARK",40:"CAR PARK",41:"LOCAL TRAIN",44:"REST AREA",45:"POLICE STATION",46:"RESTAURANT",47:"SCHOOL",50:"SKI RESORT",51:"WINERY",52:"BOWLING CENTRE",53:"ACTIVE SPORTS",54:"STADIUM/ARENA",55:"CITY HALL",56:"PETROL STATION",57:"THEATRE",58:"TOURIST INFO",59:"TOURIST SITE",60:"UNIV./COLLEGE",62:"AMUSEMENT PARK",63:"MARINA",68:"NIGHTLIFE",69:"MERCEDES-BENZ DEALER",72:"BORDER XING",73:"M-WAY SERVICES",74:"PARKING FACIL.",93:"EMBASSY"]
    static let cuisines:[Int:String]=[
        1:"AMERICAN CUISINE",2:"CALIFORNIAN CUISINE",3:"CHINESE CUISINE",4:"CONTINENTAL CUISINE",5:"FRENCH CUISINE",6:"GERMAN CUISINE",7:"GREEK CUISINE",8:"INDIAN CUISINE",9:"ITALIAN CUISINE",10:"JAPANESE CUISINE",11:"MEXICAN CUISINE",12:"OTHER TYPES OF CUISINE",13:"SEAFOOD",14:"THAI CUISINE",15:"VEGETARIAN CUISINE",16:"VIETNAMESE CUISINE",18:"AUSTRIAN CUISINE",19:"BARBECUE",20:"BELGIAN CUISINE",22:"BREWERY PUB",23:"BRITISH CUISINE",24:"CAJUN/CARIBBEAN CUISINE",25:"DUTCH CUISINE",26:"EAST EUROPEAN CUISINE",27:"FAST FOOD",28:"GRILL",29:"HAWAIIAN/POLY. CUISINE",30:"HUNGARIAN CUISINE",31:"INDONES./MALAYS. CUISINE",32:"JEWISH/KOSHER CUISINE",33:"KOREAN CUISINE",34:"LATIN AMERICAN CUISINE",35:"MALTESE CUISINE",36:"MIDDLE EASTERN CUISINE",37:"FILIPINO CUISINE",38:"POLISH CUISINE",39:"PORTUGUESE CUISINE",40:"RUSSIAN CUISINE",41:"SANDWICHES",42:"SCANDINAVIAN CUISINE",43:"SOUTH AMERICAN CUISINE",44:"S. EAST ASIAN CUISINE",45:"TEX-MEX CUISINE",46:"SURINAMESE CUISINE",47:"SPANISH CUISINE",48:"STEAK HOUSE",49:"SWISS CUISINE",50:"TURKISH CUISINE",51:"AFRICAN CUISINE",52:"CANADIAN CUISINE",53:"INTERNATIONAL CUISINE",54:"BOHEMIAN CUISINE",55:"BALKAN CUISINE",56:"FINNISH CUISINE",57:"AUSTRALIAN CUISINE",73:"SNACKS & BEVERAGES",101:"NIGHTLIFE",102:"COFFEE SHOP"]
    static func subcategory(category:Int,extra:String?) -> POISubcategory? {
        for part in (extra ?? "").split(separator:",") {
            if category==46,part.allSatisfy({$0.isASCII && $0.isNumber}),let id=Int(part) {return POISubcategory(id:id,name:cuisines[id],kind:"cuisine",inferred:false)}
            if category==44,part.hasPrefix("64="),let id=Int(part.dropFirst(3)) {return POISubcategory(id:id,name:[2:"PARKING ONLY",3:"REST AREA",4:"SERVICE AREA",5:"SCENIC VIEWPOINT"][id],kind:"rest area type",inferred:true)}
        }
        return nil
    }
    static func decode(_ b:[UInt8],globalReferences:Bool=false) throws -> [MapPOI] {
        try demand(b.count>=1160 && uint(b,0,2,big:true)==9,"Unsupported POI header")
        func region(_ at:Int) throws -> (Int,Int) {
            let start=uint(b,at,big:true)-20,size=uint(b,at+4,big:true)
            try demand(start>=0 && start<=b.count && size<=b.count-start,"POI region outside section")
            return (start,size)
        }
        let count=uint(b,4,big:true),text=try region(8),words=try region(16),records=try region(56),blocks=try region(68)
        let blockCount=uint(b,64,big:true)
        try demand(words.1==count*2 && blockCount==(count+15)/16 && blocks.1==blockCount*3,"POI count/table size mismatch")
        try demand(uint(b,44,2,big:true)==250 && uint(b,50,big:true)==2500,"POI dictionary size")
        let dictionary=try NameDecoder.tokens(b,offset:uint(b,46,big:true)-20)
        let stream=Array(b[text.0..<text.0+text.1])
        var cursor=0,previous:[UInt8]=[],names:[(String,[String:String])]=[]
        for i in 0..<count {
            let word=uint(b,words.0+2*i,2,big:true),reuse=word&255
            try demand(reuse<=previous.count,"POI prefix exceeds previous name")
            let name=try NameDecoder.readText(stream,at:&cursor,tokens:dictionary,prefix:Array(previous.prefix(reuse)))
            previous=name
            var fields:[String:String]=[:]
            for bit in 0..<8 where (word>>8)&(1<<bit) != 0 {
                fields[fieldNames[bit]]=NameDecoder.display(Array(try NameDecoder.readText(stream,at:&cursor,tokens:dictionary).dropLast()))
            }
            names.append((NameDecoder.display(Array(name.dropLast())),fields))
        }
        try demand(cursor==stream.count,"POI text not consumed exactly")
        let offsets=(0..<blockCount).map{uint(b,blocks.0+3*$0,3,big:true)}+[records.1]
        try demand(offsets.first==0 && zip(offsets,offsets.dropFirst()).allSatisfy{$0<=$1},"Invalid POI block offsets")
        var result:[MapPOI]=[]
        for block in 0..<blockCount {
            var p=records.0+offsets[block]
            let end=records.0+offsets[block+1],n=min(16,count-16*block)
            try demand(end<=records.0+records.1 && n<=end-p,"POI categories outside block")
            let categoryBytes=Array(b[p..<p+n]);p+=n
            func take(_ width:Int,signed:Bool=false) throws -> Int {
                try demand(width>=0 && p<=end && width<=end-p,"POI record outside block")
                let value=uint(b,p,width,big:true);p+=width
                return signed && width>0 && value&(1<<(width*8-1)) != 0 ? value-(1<<(width*8)):value
            }
            for j in 0..<n {
                let flags=try take(1),linkFlags=try take(1)
                let dx=try take(1+(flags&3),signed:true),dy=try take(1+((flags>>2)&3),signed:true),z=try take(1+((flags>>4)&1))
                let recordExtra=flags&128 != 0 ? try take(1):nil
                let city=try take(linkFlags&1 != 0 ? 2:1)
                // Local cityNameID is established; global first-value/extra semantics remain open.
                let cityReferenceExtra=linkFlags&2 != 0 ? try take(2):nil
                // Local bit 4 selects offset width, not presence of a block.
                // Global bits 3:2 select global vector-ID width minus one.
                if !globalReferences {try demand(linkFlags&0x0e==0,"Unsupported local POI reference flags")}
                let width=globalReferences ? 1+((linkFlags>>2)&3):1
                let offsetWidth=1+((linkFlags>>4)&1)
                let prefix=width>0 ? try take(width):nil,link=try take(offsetWidth)
                var extensionSize=0
                var referenceExtension:POIReferenceExtension?
                if linkFlags&128 != 0 {
                    extensionSize=try take(2)
                    try demand(extensionSize>=4 && extensionSize-2<=end-p,"Invalid POI extension")
                    referenceExtension=try Self.referenceExtension(Array(b[p-2..<p+extensionSize-2]),globalReferences:globalReferences)
                    p+=extensionSize-2
                }
                let ref=(flags>>5)&3,referenceOffset=76+10*ref
                func signed32(_ at:Int)->Int {Int(Int32(bitPattern:UInt32(uint(b,at,big:true))))}
                let id=16*block+j,category=Int(categoryBytes[j]),fields=names[id].1
                result.append(MapPOI(poiID:id,name:names[id].0,fields:fields,category:category,categoryName:categories[category],x:signed32(referenceOffset)+dx,y:signed32(referenceOffset+4)+dy,reference:ref,z:z,recordExtra:recordExtra,cityNameID:city,cityReferenceExtra:cityReferenceExtra,linkBlock:globalReferences ? nil:prefix,linkPrefix:prefix,linkPrefixBytes:width,linkOffset:link,extensionBytes:extensionSize,referenceExtension:referenceExtension,flags:flags,linkFlags:linkFlags,subcategory:subcategory(category:category,extra:fields["extra"])))
            }
            try demand(p==end,"POI block not consumed exactly")
        }
        return result
    }
    static func global(_ disc:Disc) throws -> [MapPOI] {
        try demand(disc.contentIsVerified,"Global POIs require a verified ISO")
        var result:[MapPOI]=[]
        for item in disc.members.filter({$0.kind=="poi"}).sorted(by:{$0.name<$1.name}) {
            for section in try disc.inspect(item).sections where section.name=="GLOBAL POIS" && section.missing==0 {
                var pois=try decode(disc.read(item.offset+section.offset+20,section.size-20),globalReferences:true)
                for i in pois.indices {pois[i].source=item.name}
                result.append(contentsOf:pois)
            }
        }
        return result
    }
}
