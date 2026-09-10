import Foundation

@main struct RegressionAudit {
    static func main() throws {
        let args=CommandLine.arguments
        guard args.count==5 else {print("Usage: ntg-regressions ISO MAP BASELINE_JSON OUTPUT_JSON");return}
        let disc=try Disc(url:URL(fileURLWithPath:args[1]),mapURL:URL(fileURLWithPath:args[2]))
        let baseline=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:args[3]))) as! [String:Any]
        let rows=baseline["tiles"] as! [[String:Any]]
        var results:[[String:Any]]=[]
        for row in rows where (row["skipped_blocks"] as? Int == 0 && row["matched_links"] as? Int != row["declared_links"] as? Int) || ["ED722_SP3A_2.xac","ED722_UK0L_1.xac"].contains(row["name"] as? String ?? "") {
            let name=row["name"] as! String
            guard let item=disc.members.first(where:{$0.name==name}) else{throw ReadError.invalid("Missing regression tile: "+name)}
            let map=try GeometryDecoder.decode(disc,item)
            results.append(["name":name,"old_matched":row["matched_links"]!,"declared":map.declaredLinks,"new_matched":map.matchedLinks,"pass":map.matchedLinks==map.declaredLinks,"notes":map.notes])
            print("\(name): \(map.matchedLinks) / \(map.declaredLinks)")
        }
        let output:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"baseline":args[3],"regressions":results]
        try JSONSerialization.data(withJSONObject:output,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:args[4]))
        try demand(!results.isEmpty && results.allSatisfy{$0["pass"] as? Bool==true},"Not all regression tiles match their declared counts")
        print("PASS: \(results.count) real-disc counterexamples")
    }
}
