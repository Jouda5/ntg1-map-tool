import Foundation

@main struct ReaderParityTests {
    static func put(_ b:inout [UInt8],_ at:Int,_ value:Int,_ width:Int=4) {
        for i in 0..<width {b[at+i]=UInt8((value>>(8*(width-i-1)))&255)}
    }
    static func rejects(_ label:String,_ operation:() throws -> Void) throws {
        do {try operation()} catch {return}
        throw ReadError.invalid("Accepted malformed fixture: "+label)
    }
    static func synthetic() throws {
        var b=[UInt8](repeating:0,count:2600)
        let stream:[UInt8]=[6,0x81,4,0,1,0xDC,2,0,0x27]
        put(&b,0,2,2);put(&b,4,1);put(&b,8,88);put(&b,12,12);put(&b,16,3)
        put(&b,20,100);put(&b,24,6);put(&b,28,250);put(&b,32,106);put(&b,36,2500)
        put(&b,44,2606);put(&b,48,stream.count)
        b[68]=65;put(&b,80,0x80,2);put(&b,82,0x82,2);put(&b,84,0x41,2)
        b[86]=65;b[87]=2;b.replaceSubrange(2586..<2586+stream.count,with:stream)
        let names=try NameDecoder.decodeAll(b)
        try demand(names.map(\.text)==["A","A","AÜ"] && names[0].trailer==513 && names[1].byteStart==3 && names[2].tag==39,"Street reuse, zero-byte duplicate, Latin-1, tag and trailer")
        var large=b
        let largeTrailer=[UInt8](repeating:0x83,count:10)+[0]
        let largeStream:[UInt8]=[6]+largeTrailer+[0,1,0xDC,2,0,0x27]
        large.replaceSubrange(2586..<2586+stream.count,with:largeStream);put(&large,48,largeStream.count)
        let largeNames=try NameDecoder.decodeAll(large)
        try demand(largeNames[0].trailer==nil && largeNames[0].trailerBytes==largeTrailer && largeNames.map(\.text)==["A","A","AÜ"],"Oversized opaque trailer retained without losing name boundaries")
        var bad=b;put(&bad,82,0x9f,2)
        try rejects("street prefix"){_ = try NameDecoder.decodeAll(bad)}
        bad=b;put(&bad,76,1)
        try rejects("street anchor"){_ = try NameDecoder.decodeAll(bad)}
        bad=b;put(&bad,48,stream.count-1)
        try rejects("street truncated tag"){_ = try NameDecoder.decodeAll(bad)}
        let dictionary=try NameDecoder.tokens(b,offset:86)
        for malformed:[UInt8] in [[1],[3],[3,2,65],[0],[4],[5],[6,1]] {
            var cursor=0
            // A completed token followed by bytes belongs to the next field;
            // test truncation only when the first field is incomplete.
            if malformed==[6,1] {cursor=1}
            try rejects("text escape/control"){_ = try NameDecoder.readText(malformed,at:&cursor,tokens:dictionary)}
        }
        func poiFixture(global:Bool=false,extra:UInt8?=nil)->[UInt8] {
            let text:[UInt8]=[6,3,1,57,2,3,4,36,50,61,49,2]
            var first:[UInt8]=global ? [0,10,255,2,3,4,0,99,0,1,2,20]:[0,16,255,2,3,4,0,0,20]
            if let extra {first[0]|=128;first.insert(extra,at:5)}
            let second:[UInt8]=[0,0,1,254,3,4,19,104]
            let records:[UInt8]=[46,56]+first+second
            let recordStart=3664+text.count+3
            var p=[UInt8](repeating:0,count:recordStart+records.count)
            put(&p,0,9,2);put(&p,4,2);put(&p,8,3684);put(&p,12,text.count)
            put(&p,16,1180);put(&p,20,4);put(&p,44,250,2);put(&p,46,1184);put(&p,50,2500)
            put(&p,56,recordStart+20);put(&p,60,records.count);put(&p,64,1);put(&p,68,3684+text.count);put(&p,72,3)
            put(&p,76,-72000);put(&p,80,5000000)
            put(&p,1160,0x8000,2);put(&p,1162,0x8002,2);p[1164]=65;p[1165]=2
            p.replaceSubrange(3664..<3664+text.count,with:text)
            p.replaceSubrange(recordStart..<p.count,with:records)
            return p
        }
        let fixture=poiFixture(),pois=try POIDecoder.decode(fixture)
        try demand(pois.map(\.name)==["A","A"] && pois[0].x == -72001 && pois[1].y==4999998,"POI name reuse and signed western coordinates")
        try demand(pois[0].subcategory?.name=="ITALIAN CUISINE" && pois[1].fields["extra"]=="$2=1" && pois[1].subcategory==nil,"Cuisine and unknown extra preservation")
        try demand(pois[0].linkBlock==0 && pois[0].linkOffset==20 && pois[1].linkBlock==19 && pois[1].linkOffset==104 && pois[1].linkPrefixBytes==1,"Full and short local references")
        let globals=try POIDecoder.decode(poiFixture(global:true),globalReferences:true)
        try demand(globals[0].linkPrefix==258 && globals[0].linkPrefixBytes==3 && globals[0].linkOffset==20 && globals[0].linkBlock==nil,"Global leading-zero prefix and optional city field")
        try demand(globals[0].cityReferenceExtra==99 && globals[1].cityReferenceExtra==nil && pois[0].cityReferenceExtra==nil,"Raw global city extra and absent local/global field")
        for value in [0,65535] {
            var withCity=poiFixture(global:true)
            let first=uint(withCity,56,big:true)-20+2
            put(&withCity,first+6,value,2)
            let decoded=try POIDecoder.decode(withCity,globalReferences:true)[0]
            try demand(decoded.cityReferenceExtra==value && decoded.cityNameID==4 && decoded.linkOffset==20,"Preserve zero/FFFF without semantic conversion")
        }
        try demand(globals[1].linkPrefix==19 && globals[1].linkPrefixBytes==1 && globals[1].linkOffset==104 && globals[1].linkBlock==nil,"Global short offset and separate address space")
        try demand(pois[0].recordExtra==nil && globals[0].recordExtra==nil,"Absent raw POI extra")
        for extra:UInt8 in [0,2,4,6,173] {
            for global in [false,true] {
                let value=try POIDecoder.decode(poiFixture(global:global,extra:extra),globalReferences:global)[0]
                try demand(value.recordExtra==Int(extra) && value.cityNameID==4 && value.linkOffset==20,"Preserve opaque extra, including zero and unknown values, without altering references")
            }
        }
        try rejects("global flags in local decoder"){_ = try POIDecoder.decode(poiFixture(global:true))}
        let mixed=try POIDecoder.referenceExtension([0,10,0,2,0x40,2,100,3,0x12,0x34])
        try demand(mixed.status=="decoded" && mixed.references.map(\.linkOffset)==[100,0x1234] && mixed.references.map(\.linkOffsetBytes)==[1,2],"Paired widths, low nibble first")
        let globalExtension=try POIDecoder.referenceExtension([0,9,0,1,2,0,0x9c,0xa5,100],globalReferences:true)
        try demand(globalExtension.references[0].linkBlock==nil && globalExtension.references[0].linkPrefix==0x9ca5 && globalExtension.references[0].linkPrefixBytes==3 && globalExtension.references[0].linkOffset==100,"Global extension ID width and short offset")
        for bytes:[UInt8] in [[0,8,0,1,8,2,0x20,0x3e],[0,8,0,1,0x44,2,0x20,0x3e],[0,8,0,2,4,2,0x20,0x3e],[0,5,0,0,0],[0,15,0,3,0x44,2,0,100,3,0,200,8,4,1,44]] {
            let opaque=try POIDecoder.referenceExtension(bytes)
            try demand(opaque.status=="opaque" && opaque.references.isEmpty && opaque.rawHex.count==2*bytes.count,"Opaque extensions retain bytes without partial links")
        }
        let duplicate=try POIDecoder.referenceExtension([0,11,0,2,0x44,2,0,100,2,0,100])
        try demand(duplicate.references.count==2 && duplicate.references.map(\.byteOffset)==[5,8],"Extension duplicates and order retained")
        try rejects("extension size"){_ = try POIDecoder.referenceExtension([0,9,0,1,4,2,0x20,0x3e])}
        try demand(POIDecoder.subcategory(category:44,extra:"64=5")?.inferred==true,"Rest-area label stays inferred")
        bad=fixture;put(&bad,60,uint(bad,60,big:true)-1)
        try rejects("truncated POI record"){_ = try POIDecoder.decode(bad)}
        bad=fixture;put(&bad,46,bad.count+20)
        try rejects("POI dictionary bounds"){_ = try POIDecoder.decode(bad)}
        bad=fixture;bad[1163]=255
        try rejects("POI prefix"){_ = try POIDecoder.decode(bad)}
        print("Reader synthetic tests passed")
    }
    static func main() throws {
        try synthetic()
        guard CommandLine.arguments.count>=3 else{return}
        let disc=try Disc(url:URL(fileURLWithPath:CommandLine.arguments[1]))
        let destination=URL(fileURLWithPath:CommandLine.arguments[2])
        try FileManager.default.createDirectory(at:destination,withIntermediateDirectories:true)
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        func save<T:Encodable>(_ value:T,_ name:String) throws {try encoder.encode(value).write(to:destination.appendingPathComponent(name),options:.withoutOverwriting)}
        let costs=try CostTables.decode(disc)
        try save(costs,"costs.json")
        try save(POIDecoder.global(disc),"global-pois.json")
        let selected=["MO00","VA01","CS0Y","UK00","DE7Z","AU0N","AU05","SW1R","PO0H","SP0H"]
        for code in selected {
            let name="ED722_\(code)_1.xac"
            guard let item=disc.members.first(where:{$0.name==name}) else {throw ReadError.invalid("Missing parity member "+name)}
            var map=try GeometryDecoder.decode(disc,item);costs.attach(to:&map)
            try demand(!map.notes.contains(where:{$0.hasPrefix("Street names:") || $0.hasPrefix("Local POIs:")}),"Name/POI error in "+name)
            try save(map,name+".json")
            try save(VectorBlockPartitions.decode(disc,item),name+".partitions.json")
            for section in try disc.inspect(item).sections where section.name=="ZE-NAMEN" {
                try save(NameDecoder.decodeAll(disc.read(item.offset+section.offset+20,section.size-20)),name+".names.json")
            }
            print("Exported \(name): \(map.pois.count) POIs, \(map.edges.count) roads")
        }
        if CommandLine.arguments.contains("--all-names-pois") {
            var streetSections=0,streetNames=0,poiSections=0,pois=0
            for item in disc.members where item.kind=="xac" {
                for section in try disc.inspect(item).sections where section.missing==0 {
                    if section.name=="ZE-NAMEN" {streetNames += try NameDecoder.decodeAll(disc.read(item.offset+section.offset+20,section.size-20)).count;streetSections+=1}
                    if section.name=="LOCAL POIS" {pois += try POIDecoder.decode(disc.read(item.offset+section.offset+20,section.size-20)).count;poiSections+=1}
                }
            }
            let summary=["streetSections":streetSections,"streetNames":streetNames,"poiSections":poiSections,"pois":pois]
            try save(summary,"whole-disc.json");print(summary)
        }
    }
}
