import Foundation

@main struct POICityAudit {
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst())
        try demand(args.count==5,"Usage: poi-city-audit ISO SELECTION DISCOVERY RESERVED NEW_DIRECTORY")
        let out=URL(fileURLWithPath:args[4],isDirectory:true)
        try demand(!FileManager.default.fileExists(atPath:out.path),"Output exists")
        let disc=try Disc(url:URL(fileURLWithPath:args[0])),directory=try TileDirectory.decode(disc)
        let selection=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:args[1]))) as! [String:Any]
        var entries=[String:Any]()
        func hex(_ b:[UInt8])->String {b.map{String(format:"%02x",$0)}.joined()}
        for item in disc.members {
            guard let id=directory.memberTiles[item.name] else {continue}
            let header=try disc.read(item.offset,100)
            var tables=[[String:Any]]()
            for s in try disc.inspect(item).sections where s.name=="ZE-NAMEN" {
                let b=try disc.read(item.offset+s.offset+20,68)
                try demand(uint(b,0,2,big:true)==2,"Name header version")
                tables.append(["section_offset":s.offset,"section_size":s.size,"header_iso_offset":item.offset+s.offset+20,
                               "header_hex":hex(b),"declared_names":uint(b,16,big:true)])
            }
            entries[item.name]=["tile_id":id,"member_iso_offset":item.offset,"member_size":item.size,
                                "member_header_hex":hex(header),"name_tables":tables]
        }
        try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
        let neighbors=Dictionary(uniqueKeysWithValues:directory.neighbors.map{(String($0.key),$0.value)})
        try JSONSerialization.data(withJSONObject:["members":entries,"neighbors":neighbors],options:.sortedKeys).write(to:out.appendingPathComponent("directory.json"),options:.withoutOverwriting)
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        var count=0
        for request in selection["members"] as! [[String:Any]] {
            let name=request["member"] as! String
            guard let item=disc.members.first(where:{$0.name==name}),let s=try disc.inspect(item).sections.first(where:{$0.name=="GLOBAL POIS"}) else {throw ReadError.invalid("Missing POI member/section")}
            let pois=try POIDecoder.decode(disc.read(item.offset+s.offset+20,s.size-20),globalReferences:true)
            count+=pois.count
            try encoder.encode(pois).write(to:out.appendingPathComponent(name+".json"),options:.withoutOverwriting)
        }
        var witnesses=[[String:Any]]()
        for path in args[2...3] {
            let report=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:path))) as! [String:Any]
            for w in report["name_witnesses"] as! [[String:Any]] {
                let name=w["target_member"] as! String,id=w["name_id"] as! Int
                guard let item=disc.members.first(where:{$0.name==name}),let s=try disc.inspect(item).sections.first(where:{$0.name=="ZE-NAMEN"}) else {throw ReadError.invalid("Missing name table")}
                let value=try NameDecoder.decodeAll(disc.read(item.offset+s.offset+20,s.size-20))[id]
                witnesses.append(["poi_member":w["poi_member"]!,"poi_ordinal":w["poi_ordinal"]!,"target_member":name,
                                  "name_id":id,"decoded":["nameID":value.nameID,"text":value.text,"byteStart":value.byteStart,"reuse":value.reuse,"area":value.area]])
            }
        }
        try JSONSerialization.data(withJSONObject:witnesses,options:.sortedKeys).write(to:out.appendingPathComponent("name-witnesses.json"),options:.withoutOverwriting)
        let summary=["verified_manifest_files":disc.verifiedMD5Count,"records":count,"directory_members":entries.count,"tile_ids":directory.neighbors.count,"name_witnesses":witnesses.count]
        try encoder.encode(summary).write(to:out.appendingPathComponent("summary.json"),options:.withoutOverwriting)
        print(summary)
    }
}
