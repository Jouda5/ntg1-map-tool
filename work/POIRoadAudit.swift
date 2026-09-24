import Foundation

@main struct POIRoadAudit {
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst())
        try demand(args.count==3,"Usage: poi-road-audit ISO SELECTION NEW_DIRECTORY")
        let out=URL(fileURLWithPath:args[2],isDirectory:true)
        try demand(!FileManager.default.fileExists(atPath:out.path),"Output exists")
        let selection=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:args[1]))) as! [String:Any]
        let requests=selection["members"] as! [[String:Any]]
        let disc=try Disc(url:URL(fileURLWithPath:args[0]))
        try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        for request in requests {
            let name=request["member"] as! String
            guard let item=disc.members.first(where:{$0.name==name}) else {throw ReadError.invalid("Missing member")}
            let map=try GeometryDecoder.decode(disc,item)
            try demand(!map.notes.contains(where:{$0.hasPrefix("Local POIs:")}),"POI decode failed")
            let edges=map.edges.sorted(by:{$0.recordOffset<$1.recordOffset}).map { edge -> [String:Any] in
                let a=map.points[edge.from],b=map.points[edge.to]
                return ["offset":edge.recordOffset,"a":[a.x,a.y],"b":[b.x,b.y]]
            }
            let pois=try JSONSerialization.jsonObject(with:encoder.encode(map.pois))
            let result:[String:Any]=["member":name,"edges":edges,"pois":pois]
            try JSONSerialization.data(withJSONObject:result,options:.sortedKeys).write(to:out.appendingPathComponent(name+".json"),options:.withoutOverwriting)
            print("\(name): \(map.pois.count) POIs, \(edges.count) independently decoded descriptors")
        }
        try encoder.encode(POIDecoder.global(disc)).write(to:out.appendingPathComponent("global-pois.json"),options:.withoutOverwriting)
        var sections=0,count=0,short=0,zero=0
        for item in disc.members where item.kind=="xac" {
            for section in try disc.inspect(item).sections where section.name=="LOCAL POIS" {
                let pois=try POIDecoder.decode(disc.read(item.offset+section.offset+20,section.size-20))
                sections+=1;count+=pois.count
                short+=pois.filter{$0.linkFlags&16==0}.count
                zero+=pois.filter{$0.linkBlock==0 && $0.linkOffset==0}.count
            }
        }
        let summary:[String:Any]=["verified_manifest_files":disc.verifiedMD5Count,"sections":sections,"records":count,"short_records":short,"zero_pairs":zero,"scope":"Whole-disc structural reader check only; target associations validated on the selected four tiles."]
        try JSONSerialization.data(withJSONObject:summary,options:[.sortedKeys,.prettyPrinted]).write(to:out.appendingPathComponent("structural-check.json"),options:.withoutOverwriting)
        print("Whole-disc local POI structural decode: \(count) records, \(short) short references, \(zero) zero pairs")
    }
}
