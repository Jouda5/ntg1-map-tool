import Foundation
@main struct ReferencePhaseAudit {
    static func main() throws {
        let disc=try Disc(url:URL(fileURLWithPath:CommandLine.arguments.dropFirst().first ?? "mbndvdca-entg1v19.iso"))
        let directory=try TileDirectory.decode(disc)
        var partitions:[Int:VectorBlockPartitions]=[:],deltaChecks=0,disjointChecks=0
        let members=Dictionary(uniqueKeysWithValues:disc.members.map{($0.name,$0)})
        var groupCounts:[String:Int]=[:],pathShapes:[String:Int]=[:]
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
                    if partitions[entry.tileID]==nil {
                        guard let name=directory.tileMembers[entry.tileID]?.first(where:{$0.hasSuffix("_1.xac")}),let lower=members[name] else {throw ReadError.invalid("No detailed member for reference tile")}
                        let decoded=try VectorBlockPartitions.decode(disc,lower)
                        let ends=Array(decoded.blockOffsets.dropFirst())+[decoded.base+decoded.span]
                        let sizes=zip(decoded.blockOffsets,ends).map{$1-$0}
                        try demand(VectorBlockPartitions.encodeFields(base:decoded.base,blockSizes:sizes,cutoffOrdinals:decoded.cutoffOrdinals)==disc.read(lower.offset+112,28),"Vector partition field reconstruction mismatch")
                        partitions[entry.tileID]=decoded
                    }
                    let partition=partitions[entry.tileID]!
                    let grouped=try r.groupedPaths()
                    try demand(grouped.flatMap(\.commands).map(\.streamByteOffset)==r.commands.map(\.streamByteOffset),"Grouped paths lose command positions")
                    for path in grouped {
                        let explicitBlocks=Set(path.absoluteRuns.map{$0.blockOrdinal!})
                        let blocks01=Set(try ReferenceCompactDeltas.values(path.compact01,kind:1))
                        let blocks10=Set(try ReferenceCompactDeltas.values(path.compact10,kind:2))
                        try demand(explicitBlocks.isDisjoint(with:blocks01) && explicitBlocks.isDisjoint(with:blocks10) && blocks01.isDisjoint(with:blocks10),"Reference block groups overlap")
                        disjointChecks+=1
                        try demand(path.absoluteRuns.allSatisfy{$0.blockOrdinal!<partition.cutoffOrdinals[0]},"Absolute reference exceeds first vector cutoff")
                        for (kind,compact,limit) in [(1,path.compact01,partition.cutoffOrdinals[0]),(2,path.compact10,partition.cutoffOrdinals[2])] {
                            let values=try ReferenceCompactDeltas.values(compact,kind:kind)
                            try demand(values.allSatisfy{$0<limit},"Cumulative compact value exceeds corresponding vector cutoff")
                            let rebuilt=try ReferenceCompactDeltas.encode(values:values,kind:kind,streamOffset:compact.first?.streamByteOffset ?? 0)
                            try demand(rebuilt.map(\.opcode)==compact.map(\.opcode) && rebuilt.map(\.streamByteOffset)==compact.map(\.streamByteOffset),"Compact delta reconstruction mismatch")
                            deltaChecks+=compact.count
                        }
                        groupCounts["absolute_runs",default:0]+=path.absoluteRuns.count
                        groupCounts["compact_01",default:0]+=path.compact01.count
                        groupCounts["compact_10",default:0]+=path.compact10.count
                        let shape="0"+(path.compact01.isEmpty ? "":"1")+(path.compact10.isEmpty ? "":"2")
                        pathShapes[shape,default:0]+=1
                    }
                    regenerated+=1
                    sections+=1;paths+=offsets.count;commands+=r.commands.count
                    for c in r.commands {modes[String(c.opcode>>6),default:0]+=1;if c.absoluteWord != nil {absolute+=1}}
                    if item.name=="ED722_6_3.v" && entry.tileID==243 {let e=JSONEncoder();e.outputFormatting=[.prettyPrinted,.sortedKeys];try e.encode(r).write(to:URL(fileURLWithPath:"outputs/cz00-reference-phases-v12.json"))}
                } catch {errors.append(["name":item.name,"tile_id":entry.tileID,"section":entry.payloadOffset,"error":error.localizedDescription])}
            }
        }
        let encodedPartitions=try JSONSerialization.jsonObject(with:JSONEncoder().encode(partitions.values.sorted{$0.member<$1.member}))
        let result:[String:Any]=["disjoint_block_group_checks":disjointChecks,"vector_partition_field_checks":partitions.count,"vector_partitions":encodedPartitions,"compact_delta_checks":deltaChecks,"neighbor_lists":Dictionary(uniqueKeysWithValues:directory.neighbors.map{(String($0.key),$0.value)}),"member_tiles":directory.memberTiles,"iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"group_counts":groupCounts,"path_group_shapes":pathShapes,"sections":sections,"indexed_paths":paths,"commands":commands,"absolute_commands":absolute,"regenerated_indices":regenerated,"opcode_classes":modes,"errors":errors]
        try JSONSerialization.data(withJSONObject:result,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/reference-phase-validation-v12.json"))
        print("Reference audit: \(sections) sections, \(paths) paths, \(commands) commands, \(errors.count) errors")
        try demand(errors.isEmpty,"Reference counterexamples require investigation")
    }
}
