import Foundation

@main struct BoundaryAudit {
    struct Target {let item:Item;let section:Section}
    static func main() throws {
        let args=CommandLine.arguments
        guard args.count==4 else {print("Usage: ntg-boundary-audit ISO MAP OUTPUT_JSON");return}
        let disc=try Disc(url:URL(fileURLWithPath:args[1]),mapURL:URL(fileURLWithPath:args[2]))
        var index:[Int:Target]=[:]
        var duplicateCopies=0
        for item in disc.members where item.kind=="xac" || item.kind=="b" {
            for s in try disc.inspect(item).sections where s.name=="VEKTORBLOCK" && s.missing==0 {
                let b=try disc.read(item.offset+s.offset+20,36),id=uint(b,32,2,big:true)
                if let previous=index[id] {
                    try demand(previous.section.size==s.size && (try disc.read(previous.item.offset+previous.section.offset,previous.section.size)) == (try disc.read(item.offset+s.offset,s.size)),"Conflicting readable copies of global block ID \(id)")
                    duplicateCopies+=1;continue
                }
                index[id]=Target(item:item,section:s)
            }
        }
        let names=["ED722_VA01_1.xac","ED722_MO00_1.xac","ED722_CZ00_1.xac","ED722_UK00_1.xac","ED722_FRDX_2.xac","ED722_PL1A_1.xac"]
        var rows:[[String:Any]]=[],total=0,coincident=0,reciprocal=0,unresolved=0
        for name in names {
            guard let item=disc.members.first(where:{$0.name==name}) else{continue}
            let map=try GeometryDecoder.decode(disc,item)
            let points=Dictionary(uniqueKeysWithValues:map.points.map{($0.recordOffset,$0)})
            var cache:[Int:DecodedMap]=[:]
            for node in map.boundaryNodes {
                for (slotIndex,slot) in node.slots.enumerated() where !slot.isEmpty {
                    total+=1
                    var row:[String:Any]=["source":name,"source_block":node.blockID,"source_node_byte":node.nodeByteOffset,"source_record_offset":node.recordOffset,"slot":slotIndex,"target_block":slot.blockID,"target_node_byte":slot.nodeByteOffset]
                    guard let target=index[slot.blockID],let point=points[node.recordOffset] else {row["status"]="unresolved source or target";unresolved+=1;rows.append(row);continue}
                    if cache[slot.blockID]==nil {
                        cache[slot.blockID]=try GeometryDecoder.block(disc.read(target.item.offset+target.section.offset+20,target.section.size-20),sectionOffset:target.section.offset)
                    }
                    let decoded=cache[slot.blockID]!,offset=target.section.offset+slot.nodeByteOffset
                    row["target"]=target.item.name;row["target_record_offset"]=offset
                    guard let peer=decoded.points.first(where:{$0.recordOffset==offset}) else{row["status"]="target node not found";unresolved+=1;rows.append(row);continue}
                    let same=point.x==peer.x && point.y==peer.y
                    let back=decoded.boundaryNodes.first(where:{$0.recordOffset==offset})?.slots.contains(where:{$0.blockID==node.blockID && $0.nodeByteOffset==node.nodeByteOffset}) ?? false
                    if same {coincident+=1};if back {reciprocal+=1}
                    row["same_coordinates"]=same;row["reciprocal"]=back;row["source_xy"]=[point.x,point.y];row["target_xy"]=[peer.x,peer.y];row["status"]="resolved"
                    rows.append(row)
                }
            }
            print("Boundary audit: \(name)");fflush(stdout)
        }
        let report:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"global_blocks_indexed":index.count,"identical_duplicate_copies":duplicateCopies,"source_tiles":names,"references_tested":total,"same_coordinates":coincident,"reciprocal":reciprocal,"unresolved":unresolved,"references":rows,"interpretation":"Boundary peer-node references; slot roles and inter-level semantics remain unresolved. Coincident peers do not establish legal travel permissions."]
        try JSONSerialization.data(withJSONObject:report,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:args[3]))
        print("Boundary references: \(total), coincident: \(coincident), reciprocal: \(reciprocal), unresolved: \(unresolved)")
    }
}
