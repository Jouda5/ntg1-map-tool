import Foundation

@main struct LocalEndpointAudit {
    static func main() throws {
        try demand(CommandLine.arguments.count<=2,"Usage: local endpoint audit [verified.iso]")
        let disc=try Disc(url:URL(fileURLWithPath:CommandLine.arguments.dropFirst().first ?? "mbndvdca-entg1v19.iso"))
        let previous=Set(["CZ00","FRDX","DE28","GR0V","BE00","FR00","IT00","NL00","SP00","SW00","FI00","CZ01","DE00","FR01","NL01","SP01","FI01","SW01","IT01"].map{"ED722_\($0)_1.xac"})
        let members=disc.members.filter{$0.name.hasSuffix("_1.xac")}.sorted{$0.name<$1.name}.enumerated().filter{($0.offset%61==37 && !previous.contains($0.element.name)) || ["ED722_CZ00_1.xac","ED722_NL01_1.xac","ED722_FI01_1.xac"].contains($0.element.name)}.map(\.element)
        var counts:[String:Int]=[:],summaries:[[String:Any]]=[],errors:[[String:Any]]=[],examples:[[String:Any]]=[]
        for item in members {
            let map=try GeometryDecoder.decode(disc,item)
            try demand(map.skippedBlocks==0 && map.matchedLinks==map.declaredLinks,"Incomplete endpoint audit geometry")
            let edges=Dictionary(uniqueKeysWithValues:map.edges.map{($0.recordOffset,$0)})
            var stats:[String:Int]=[:]
            for edge in map.edges {
                guard let a=edge.attributeDecoding,a.localMode != 0 else {continue}
                do {
                    guard let records=a.localReferences else {throw ReadError.invalid("Missing decoded local references")}
                    var mask=0,lastEnd=1
                    for r in records {
                        guard let selection=r.endpointSelection,let targetOffset=r.resolvedTargetByteOffset,let target=edges[targetOffset],let targetAttributes=target.attributeDecoding else {throw ReadError.invalid("Missing local endpoint selection or target")}
                        let sourceBit=selection.source == .from ? 0:1,targetBit=selection.target == .from ? 0:1
                        try demand(sourceBit<=lastEnd && targetBit==1-r.targetLowBit,"Endpoint ordering or target-bit interpretation mismatch")
                        lastEnd=sourceBit;mask |= 1<<sourceBit
                        let reverse=(targetAttributes.localReferences ?? []).filter{$0.resolvedTargetByteOffset==edge.recordOffset && $0.prefixValues.isEmpty==r.prefixValues.isEmpty}
                        let compatible=reverse.filter{$0.endpointSelection?.source==selection.target && $0.endpointSelection?.target==selection.source}
                        try demand(!compatible.isEmpty && compatible.count==selection.compatibleReciprocalRecords,"Reciprocal endpoint selection does not return to both source ends")
                        let kind=r.prefixValues.isEmpty ? "short":"wide"
                        if kind=="short" {try demand((r.controlWord>>5)&1==sourceBit,"Short control endpoint mismatch")}
                        stats[kind+"_references",default:0]+=1
                        stats["compatible_reciprocals_\(compatible.count)",default:0]+=1
                        let sourceNode=selection.source == .from ? edge.from:edge.to
                        let targetNode=selection.target == .from ? target.from:target.to
                        if !Set([edge.from,edge.to]).isDisjoint(with:[target.from,target.to]) {
                            stats[kind+"_pairs_sharing_any_node",default:0]+=1
                            if sourceNode==targetNode {stats[kind+"_selected_nodes_equal",default:0]+=1}
                        }
                        if examples.count<12 {
                            examples.append(["member":item.name,"source_descriptor_byte":edge.recordOffset,"target_descriptor_byte":targetOffset,"source_endpoint":selection.source.rawValue,"target_endpoint":selection.target.rawValue,"source_node_byte":map.points[sourceNode].recordOffset,"target_node_byte":map.points[targetNode].recordOffset,"control_word":r.controlWord,"prefix_values":r.prefixValues,"compatible_reciprocals":compatible.count])
                        }
                    }
                    try demand(mask==a.localMode && LocalLinkTail.modeForEndpoints(records.map{$0.endpointSelection!.source})==mask,"Regenerated local mode differs from source")
                    try demand(LocalLinkTail.encode(records)==a.localTail,"Endpoint annotations alter raw local tails")
                    stats["tails",default:0]+=1;stats["mode_\(mask)",default:0]+=1
                } catch {errors.append(["member":item.name,"descriptor_byte":edge.recordOffset,"error":error.localizedDescription])}
            }
            for (key,value) in stats {counts[key,default:0]+=value}
            summaries.append(["member":item.name,"cohort":previous.contains(item.name) ? "regression":"fresh","counts":stats])
            print("Local endpoints: \(summaries.count)/\(members.count) members, \(counts["tails",default:0]) tails, \(errors.count) errors");fflush(stdout)
        }
        let report:[String:Any]=["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection":"Sorted detailed member index mod 61 == 37 excluding all 19 reference fixtures; CZ00, NL01 and FI01 regressions added. Mod-37 fresh tiles are disjoint from the earlier mod-17 local-link sample.","members":summaries,"counts":counts,"errors":errors,"examples":examples,"limitations":"Stored endpoint groups and reciprocal tags only. References may connect different nodes; they do not establish permitted turns, driving directions, cost or the meaning of wide prefix values. Multiple records can share endpoint tags."]
        try JSONSerialization.data(withJSONObject:report,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/local-endpoint-validation-v15.json"))
        try demand(errors.isEmpty,"Local endpoint counterexamples require investigation")
    }
}
