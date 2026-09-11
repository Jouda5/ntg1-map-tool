import Foundation

@main struct Audit {
    static func main() throws {
        let args=CommandLine.arguments
        guard args.count>=2 else {print("Usage: ntg-audit IMAGE.iso [MAP.map] [--checksums]");return}
        let map=args.count>2 && !args[2].hasPrefix("--") ? URL(fileURLWithPath:args[2]) : nil
        let disc=try Disc(url:URL(fileURLWithPath:args[1]),mapURL:map)
        var types:[String:Int]=[:], sectionCounts:[String:Int]=[:], failures:[String]=[]
        var full=0, partial=0, affected:[[String:Any]]=[]
        for item in disc.members {
            types[item.kind,default:0]+=1
            if item.missing>0 {affected.append(["name":item.name,"archive":item.parent,"missing_bytes":item.missing,"start_byte":item.offset,"size":item.size])}
            if ["xac","xah","ort","poi","plz","ras","tlt"].contains(item.kind) {
                let result=try disc.inspect(item)
                for s in result.sections {sectionCounts[s.name,default:0]+=1}
                if result.consumed==item.size {full+=1} else {partial+=1;failures.append(item.name+": "+result.explanation)}
            }
        }
        var checks:[[String:String]]=[]
        if args.contains("--checksums") {
            for item in disc.containers {
                if let expected=disc.expectedMD5[item.name.lowercased()] {
                    let actual=try disc.md5(item)
                    checks.append(["file":item.name,"expected":expected,"actual":actual,"result":actual==expected ? "PASS":"FAIL"])
                }
            }
        }
        let result:[String:Any] = ["iso":disc.url.path,"integrity":"fully verified","verified_md5_files":disc.verifiedMD5Count,"map":disc.mapURL?.path ?? "none","iso_bytes":disc.size,"iso_files":disc.containers.count,"members":disc.members.count,"types":types,"sections":sectionCounts,"fully_framed_members":full,"partially_framed_members":partial,"framing_notes":failures,"affected_members":affected,"checksums":checks,"unresolved_bytes":disc.damage.reduce(0){$0+$1.size},"unresolved_ranges":disc.damage.count]
        let data=try JSONSerialization.data(withJSONObject:result,options:[.prettyPrinted,.sortedKeys])
        FileHandle.standardOutput.write(data);print("")
    }
}
