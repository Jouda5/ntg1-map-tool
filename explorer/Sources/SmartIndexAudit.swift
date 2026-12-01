import Foundation
@main struct SmartIndexAudit {
    static func main() throws {
        let args=CommandLine.arguments
        guard args.count==4 else {print("Usage: ntg-smart-index-audit ISO MAP OUTPUT_JSON");return}
        let disc=try Disc(url:URL(fileURLWithPath:args[1]),mapURL:URL(fileURLWithPath:args[2]))
        var rows:[[String:Any]]=[]
        for item in disc.members where ["b","v"].contains(item.kind) {
            do {
                let entries=try SmartIndexDecoder.decode(disc,item)
                let data=try JSONEncoder().encode(entries)
                rows.append(["name":item.name,"entries":try JSONSerialization.jsonObject(with:data),"entry_count":entries.count,"iso_offset":item.offset,"status":"verified"])
            } catch {rows.append(["name":item.name,"status":"unresolved","error":error.localizedDescription])}
        }
        try JSONSerialization.data(withJSONObject:["iso":disc.url.path,"map":disc.mapURL!.path,"containers":rows],options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:args[3]))
        print("Smart directories: \(rows.filter{$0["status"] as? String=="verified"}.count) / \(rows.count) verified")
    }
}
