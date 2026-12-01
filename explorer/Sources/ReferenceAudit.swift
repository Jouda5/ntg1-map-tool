import Foundation
@main struct ReferenceAudit {
    static func main() throws {
        let disc=try Disc(url:URL(fileURLWithPath:"ntg1.iso"),mapURL:URL(fileURLWithPath:"ntg1.map"))
        var sections=0,paths=0,commands=0,absolute=0,regenerated=0,errors:[[String:Any]]=[],modes:[String:Int]=[:]
        for item in disc.members where item.kind=="v" {
            guard let vector=disc.members.first(where:{$0.name==String(item.name.dropLast())+"b"}) else {continue}
            let vi=try SmartIndexDecoder.decode(disc,item),bi=try SmartIndexDecoder.decode(disc,vector)
            let byTile=Dictionary(uniqueKeysWithValues:bi.map{($0.tileID,$0)})
            for entry in vi where entry.payloadSize>0 {
                do {
                    try demand(disc.missing(item.offset+entry.payloadOffset,entry.payloadSize)==0,"Unresolved reference section")
                    let r=try LayerReferences.parse(disc.read(item.offset+entry.payloadOffset+20,entry.payloadSize-20))
                    guard let peer=byTile[entry.tileID],peer.payloadSize>0 else {throw ReadError.invalid("No matching vector entry")}
                    try demand(disc.missing(vector.offset+peer.payloadOffset,peer.payloadSize)==0,"Unresolved paired vector")
                    let map=try GeometryDecoder.block(disc.read(vector.offset+peer.payloadOffset+20,peer.payloadSize-20),sectionOffset:0)
                    var offsets:[Int]=[]
                    for record in map.records {for f in try GeometryDecoder.nodeLayout(record).links where f.word&0xc000==0xc000 {offsets.append(record.recordOffset+2*f.position)}}
                    try demand(offsets.sorted()==r.index.flatMap(\.descriptorOffsets),"Reference index differs from paired vector forward descriptors")
                    try demand(LayerReferences.makeIndex(descriptorOffsets:offsets.sorted(),commands:r.commands)==r.index,"Regenerated reference index differs from source")
                    regenerated+=1
                    sections+=1;paths+=offsets.count;commands+=r.commands.count
                    for c in r.commands {modes[String(c.opcode>>6),default:0]+=1;if c.absoluteWord != nil {absolute+=1}}
                    if item.name=="ED722_6_3.v" && entry.tileID==243 {let e=JSONEncoder();e.outputFormatting=[.prettyPrinted,.sortedKeys];try e.encode(r).write(to:URL(fileURLWithPath:"outputs/cz00-layer-references-v09.json"))}
                } catch {errors.append(["name":item.name,"tile_id":entry.tileID,"section":entry.payloadOffset,"error":error.localizedDescription])}
            }
        }
        let result:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"sections":sections,"indexed_paths":paths,"commands":commands,"absolute_commands":absolute,"regenerated_indices":regenerated,"opcode_classes":modes,"errors":errors]
        try JSONSerialization.data(withJSONObject:result,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/reference-validation-v09.json"))
        print("Reference audit: \(sections) sections, \(paths) paths, \(commands) commands, \(errors.count) errors")
        try demand(errors.isEmpty,"Reference counterexamples require investigation")
    }
}
