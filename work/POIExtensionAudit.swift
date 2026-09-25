import Foundation

// Independent Swift node-field parsing and selected POI extension decoding.
// Report-supplied addresses are checked against the independently read directory.
@main struct POIExtensionAudit {
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst())
        try demand(args.count==5,"Usage: poi-extension-audit ISO SELECTION DISCOVERY RESERVED NEW_DIRECTORY")
        let out=URL(fileURLWithPath:args[4],isDirectory:true)
        try demand(!FileManager.default.fileExists(atPath:out.path),"Output exists")
        let disc=try Disc(url:URL(fileURLWithPath:args[0]))
        var entries=[String:[String:Any]]()
        for path in args[2...3] {
            let report=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:path))) as! [String:Any]
            for (id,entry) in report["used_vectors"] as! [String:[String:Any]] {entries[id]=entry}
        }
        var inventories=[String:[String:Any]](),copies=0
        var inspections=[String:[Section]]()
        for (id,entry) in entries {
            var original:[UInt8]?
            for copy in entry["copies"] as! [[String:Any]] {
                let name=copy["member"] as! String
                guard let member=disc.members.first(where:{$0.name==name}) else {throw ReadError.invalid("Missing vector member")}
                if inspections[name]==nil {inspections[name]=try disc.inspect(member).sections}
                let offset=copy["section_offset"] as! Int,size=copy["size"] as! Int
                try demand(member.offset==copy["member_iso_offset"] as! Int && member.offset+offset==copy["iso_offset"] as! Int,"Member directory identity")
                try demand(inspections[name]!.contains(where:{$0.name=="VEKTORBLOCK" && $0.offset==offset && $0.size==size}),"Vector section identity")
                let raw=try disc.read(member.offset+offset,size)
                try demand(uint(raw,52,2,big:true)==Int(id),"Global header ID")
                if let first=original {try demand(first==raw,"Conflicting copies")} else {original=raw}
                copies+=1
            }
            let map=try GeometryDecoder.block(Array(original!.dropFirst(20)),sectionOffset:0)
            var fields=[String:Any]()
            for record in map.records {
                for link in try GeometryDecoder.nodeLayout(record).links where link.word&0xc000==0xc000 {
                    let offset=record.recordOffset+2*link.position
                    let xy:Any=record.pointIndex.map{[map.points[$0].x,map.points[$0].y]} ?? NSNull()
                    fields[String(offset)]=["offset":offset,"word":link.word,"owner_node_index":record.nodeIndex,"owner_xy":xy]
                }
            }
            inventories[id]=fields
        }
        try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        let selection=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:args[1]))) as! [String:Any]
        var poiCount=0,extensionCount=0,referenceCount=0
        for request in selection["members"] as! [[String:Any]] {
            let name=request["member"] as! String
            guard let member=disc.members.first(where:{$0.name==name}) else {throw ReadError.invalid("Missing POI member")}
            let global=name.hasSuffix(".poi")
            guard let section=try disc.inspect(member).sections.first(where:{$0.name==(global ? "GLOBAL POIS":"LOCAL POIS")}) else {throw ReadError.invalid("Missing POI section")}
            let pois=try POIDecoder.decode(disc.read(member.offset+section.offset+20,section.size-20),globalReferences:global)
            try encoder.encode(pois).write(to:out.appendingPathComponent(name+".json"),options:.withoutOverwriting)
            poiCount+=pois.count
            extensionCount+=pois.filter{$0.referenceExtension != nil}.count
            referenceCount+=pois.reduce(0){$0+($1.referenceExtension?.references.count ?? 0)}
        }
        try JSONSerialization.data(withJSONObject:inventories,options:.sortedKeys).write(to:out.appendingPathComponent("descriptors.json"),options:.withoutOverwriting)
        let summary:[String:Any]=["verified_manifest_files":disc.verifiedMD5Count,"pois":poiCount,"extensions":extensionCount,"references":referenceCount,"target_blocks":entries.count,"physical_copies":copies,"descriptors":inventories.values.reduce(0){$0+$1.count}]
        try JSONSerialization.data(withJSONObject:summary,options:[.sortedKeys,.prettyPrinted]).write(to:out.appendingPathComponent("summary.json"),options:.withoutOverwriting)
        print(summary)
    }
}
