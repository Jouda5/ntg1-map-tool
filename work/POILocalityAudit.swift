import Foundation

@main struct POILocalityAudit {
    static func hex(_ b:[UInt8])->String {b.map{String(format:"%02x",$0)}.joined()}
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst())
        try demand(args.count==3,"Usage: locality-audit ISO SELECTION NEW_DIRECTORY")
        let out=URL(fileURLWithPath:args[2],isDirectory:true)
        try demand(!FileManager.default.fileExists(atPath:out.path),"Output exists")
        let disc=try Disc(url:URL(fileURLWithPath:args[0]))
        let selection=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:args[1]))) as! [String:Any]
        try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
        var count=0,bytes=0
        let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
        for request in selection["members"] as! [[String:Any]] {
            let name=request["member"] as! String
            guard let item=disc.members.first(where:{$0.name==name}) else {throw ReadError.invalid("Member absent")}
            let inspection=try disc.inspect(item)
            guard let ns=inspection.sections.first(where:{$0.name=="ZE-NAMEN"}),let ms=inspection.sections.first(where:{$0.name=="ZE-NAMEN-MMI"}) else {throw ReadError.invalid("Name/MMI sections absent")}
            let names=try NameDecoder.decodeAll(disc.read(item.offset+ns.offset+20,ns.size-20))
            let b=try disc.read(item.offset+ms.offset+20,ms.size-20)
            try demand(b.count>=40 && uint(b,0,2,big:true)==2,"MMI version")
            let n=uint(b,4,big:true),start=uint(b,8,big:true)-20,size=uint(b,12,big:true)
            try demand(n==names.count && size==3*n && start>=40 && size<=b.count-start,"MMI/name table framing")
            var rows=[[String:Any]](),rebuilt=[UInt8]()
            for id in 0..<n {
                let at=start+3*id,word=uint(b,at,3,big:true),target=word%262144,metadata=word/262144
                try demand(target==262143 || target<n,"Related name outside table")
                rows.append(["name_id":id,"offset":at,"iso_offset":item.offset+ms.offset+20+at,"raw_hex":hex(Array(b[at..<at+3])),
                             "metadata":metadata,"parent_value":target,"parent_id":target==262143 ? NSNull():target])
                let encoded=metadata*262144+target
                rebuilt += [UInt8(encoded>>16),UInt8((encoded>>8)&255),UInt8(encoded&255)]
            }
            try demand(rebuilt==Array(b[start..<start+size]),"MMI field inverse")
            let report:[String:Any]=["offset":start,"size":size,"rows":rows]
            try JSONSerialization.data(withJSONObject:report,options:.sortedKeys).write(to:out.appendingPathComponent(name+".mmi.json"),options:.withoutOverwriting)
            try encoder.encode(names).write(to:out.appendingPathComponent(name+".names.json"),options:.withoutOverwriting)
            count+=n;bytes+=size
        }
        let summary=["verified_manifest_files":disc.verifiedMD5Count,"name_rows":count,"mmi_bytes":bytes]
        try encoder.encode(summary).write(to:out.appendingPathComponent("summary.json"),options:.withoutOverwriting)
        print(summary)
    }
}
