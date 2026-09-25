import Foundation

@main struct POIZeroAudit {
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst())
        try demand(args.count==3,"Usage: poi-zero-audit ISO SELECTION NEW_DIRECTORY")
        let out=URL(fileURLWithPath:args[2],isDirectory:true)
        try demand(!FileManager.default.fileExists(atPath:out.path),"Output exists")
        let selection=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:args[1]))) as! [String:Any]
        let disc=try Disc(url:URL(fileURLWithPath:args[0]))
        try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        var total=0,extras=0,zeros=0
        for request in selection["members"] as! [[String:Any]] {
            let name=request["member"] as! String
            guard let item=disc.members.first(where:{$0.name==name}) else {throw ReadError.invalid("Missing member")}
            let inspection=try disc.inspect(item),global=name.hasSuffix(".poi")
            guard let s=inspection.sections.first(where:{$0.name==(global ? "GLOBAL POIS":"LOCAL POIS")}) else {throw ReadError.invalid("Missing POIs")}
            let pois=try POIDecoder.decode(disc.read(item.offset+s.offset+20,s.size-20),globalReferences:global)
            var names=[String:String]()
            if let ns=inspection.sections.first(where:{$0.name=="ZE-NAMEN"}) {
                for value in try NameDecoder.decodeAll(disc.read(item.offset+ns.offset+20,ns.size-20)) {names[String(value.nameID)]=value.text}
            }
            let serialized=try JSONSerialization.jsonObject(with:encoder.encode(pois))
            let result:[String:Any]=["member":name,"member_iso_offset":item.offset,"section_offset":s.offset,
                                     "pois":serialized,"area_names":names]
            try JSONSerialization.data(withJSONObject:result,options:.sortedKeys).write(to:out.appendingPathComponent(name+".json"),options:.withoutOverwriting)
            total+=pois.count;extras+=pois.filter{$0.recordExtra != nil}.count
            zeros+=pois.filter{$0.linkPrefix==0 && $0.linkOffset==0}.count
        }
        let summary=["verified_manifest_files":disc.verifiedMD5Count,"records":total,"extra_bytes":extras,"zero_pairs":zeros]
        try encoder.encode(summary).write(to:out.appendingPathComponent("summary.json"),options:.withoutOverwriting)
        print(summary)
    }
}
