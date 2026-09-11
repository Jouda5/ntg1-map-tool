import Foundation
@main struct SuffixProbe {
    static func main() throws {
        let disc=try Disc(url:URL(fileURLWithPath:"ntg1.iso"),mapURL:URL(fileURLWithPath:"ntg1.map"))
        try demand(disc.knownMap,"Suffix analysis requires a recovery map")
        guard let global=disc.members.first(where:{$0.name=="ED722.xah"}),
              let section=try disc.inspect(global).sections.first(where:{$0.name=="ETA-KOSTEN" && $0.missing==0}) else {throw ReadError.invalid("No intact ETA-KOSTEN section")}
        let bytes=try disc.read(global.offset+section.offset+20,section.size-20)
        let costs=try CostTables.parse(bytes)
        try demand(costs.encode()==bytes,"Cost-table round trip differs from source")
        let encoder=JSONEncoder();encoder.outputFormatting=[.prettyPrinted,.sortedKeys]
        try encoder.encode(costs).write(to:URL(fileURLWithPath:"outputs/cost-tables-v08.json"))
        var rows:[[String:Any]]=[]
        for name in ["ED722_VA01_2.xac","ED722_MO00_2.xac","ED722_CZ00_2.xac","ED722_UK00_2.xac","ED722_FRDX_2.xac"] {
            let item=disc.members.first{$0.name==name}!,map=try GeometryDecoder.decode(disc,item)
            for e in map.edges {
                guard let a=e.attributeDecoding,a.localMode==0,a.localTail.count==2 else {continue}
                let p=map.points[e.from],q=map.points[e.to]
                rows.append(["name":name,"offset":e.recordOffset,"xy":[p.x,p.y,q.x,q.y],"suffix":a.localTail.map{$0&0x7fff},"attribute":a.expandedDictionaryWord])
            }
        }
        let output:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"cost_section_iso_offset":global.offset+section.offset,"cost_section_size":section.size,"cost_round_trip":true,"links":rows,"interpretation":"Two raw u15 suffix values on mode-0 higher-level links; no distance/cost units or numeric decompression selected."]
        try JSONSerialization.data(withJSONObject:output,options:[.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/suffix-sample-v08.json"))
        print("Suffix sample: \(rows.count) links")
    }
}
