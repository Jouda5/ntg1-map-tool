import Foundation
import CryptoKit

@main struct IntegerGeometryAudit {
    static func main() throws {
        try IntegerLocalCost.selfTest()
        try NativeIntegerGeometry.selfTest()
        let args=Array(CommandLine.arguments.dropFirst())
        if args==["--self-test"] {return}
        try demand(args.isEmpty,"Usage: integer cost audit [--self-test]")
        let bytes=try Data(contentsOf:URL(fileURLWithPath:"work/integer-geometry-selection-v25.json"))
        let selection=try JSONSerialization.jsonObject(with:bytes) as! [String:Any]
        let disc=try Disc(url:URL(fileURLWithPath:selection["iso"] as! String))
        let fresh=Set(selection["fresh_members"] as! [String]),regression=Set(selection["regression_members"] as! [String]),excluded=Set(selection["excluded_members"] as! [String])
        let catalog=disc.members.filter{$0.name.hasSuffix("_1.xac")}.sorted{$0.name<$1.name}
        try demand(Set(catalog.enumerated().filter{$0.offset%61==23 && !excluded.contains($0.element.name)}.map{$0.element.name})==fresh && fresh.isDisjoint(with:regression),"Fresh selection mismatch")
        guard let global=disc.members.first(where:{$0.name=="ED722.xah"}),let section=try disc.inspect(global).sections.first(where:{$0.name=="ETA-KOSTEN" && $0.missing==0}) else {throw ReadError.invalid("Missing coefficient table")}
        let tb=try disc.read(global.offset+section.offset+20,section.size-20),tables=try CostTables.parse(tb)
        try demand(tables.encode()==tb,"Coefficient table inverse mismatch")
        let members=disc.members.filter{fresh.contains($0.name) || regression.contains($0.name)}.sorted{$0.name<$1.name}
        try demand(members.count==fresh.count+regression.count,"Missing selected member")
        var totals:[String:Int]=[:],reports:[[String:Any]]=[],records:[[String:Any]]=[],failures:[[String:Any]]=[]
        for item in members {
            let map=try GeometryDecoder.decode(disc,item)
            try demand(map.skippedNodes==0 && map.skippedBlocks==0 && map.matchedLinks==map.declaredLinks,"Incomplete graph")
            let byOffset=Dictionary(uniqueKeysWithValues:map.edges.enumerated().map{($0.element.recordOffset,$0.offset)})
            var incident=Array(repeating:[Int](),count:map.points.count)
            for (i,e) in map.edges.enumerated() {incident[e.from].append(i);incident[e.to].append(i)}
            var counts:[String:Int]=[:]
            for (si,e) in map.edges.enumerated() {
                for r in e.attributeDecoding?.localReferences ?? [] where !r.prefixValues.isEmpty {
                    counts["wide",default:0]+=1
                    guard let at=r.resolvedTargetByteOffset,let ti=byOffset[at],let ends=r.endpointSelection else {throw ReadError.invalid("Missing endpoint context")}
                    let path=ForcedLocalWalk.trace(edges:map.edges,incident:incident,source:si,target:ti,selection:ends)
                    counts[path.status,default:0]+=1
                    guard path.status=="forced" else {continue}
                    guard r.prefixValues[2]>>12==0 else {counts["length_exponent_excluded",default:0]+=1;continue}
                    let used=Set(path.edgeIndices+[si,ti]),sides=Set(path.nodes.flatMap{incident[$0]}).subtracting(used)
                    guard sides.isEmpty else {counts["side_links_excluded",default:0]+=1;continue}
                    try demand(r.prefixValues[0]&7==7,"No-side field contradicts graph")
                    let attrs=try ([si]+path.edgeIndices+[ti]).map{k -> Int in guard let a=map.edges[k].attributeDecoding else {throw ReadError.invalid("Missing attribute")};return a.expandedDictionaryWord}
                    let weights=try Set(attrs.dropFirst().dropLast().map{tables.primaryValues[try CostTables.primaryIndex(attribute:$0)]})
                    let factors=Set(attrs.map{tables.auxiliaryValues[$0&7]})
                    guard weights.count==1 && factors.count==1 else {counts["mixed_coefficients_excluded",default:0]+=1;continue}
                    let weight=weights.first!,factor=factors.first!,range=try IntegerLocalCost.angularRange(length:r.prefixValues[2],costWord:r.prefixValues[1],weight:weight,factor:factor)
                    counts["eligible",default:0]+=1
                    var row:[String:Any]=["member":item.name,"source":e.recordOffset,"target":at,"prefix":r.prefixValues,"weight":weight,"factor":factor,"interior_links":path.edgeIndices.count]
                    if let range {
                        row["angular_range"]=[range.lowerBound,range.upperBound]
                        counts["floor_compatible",default:0]+=1
                        counts[range.lowerBound==range.upperBound ? "unique_angular":"ambiguous_angular",default:0]+=1
                        for a in Set([range.lowerBound,range.upperBound]) {
                            try demand(IntegerLocalCost.pack(length:r.prefixValues[2],angular:a,weight:weight,factor:factor,exponent:r.prefixValues[1]>>12)==r.prefixValues[1],"Endpoint inverse does not reproduce source cost")
                        }
                        counts["exact_cost_word_reconstructions",default:0]+=1
                    } else {failures.append(row)}
                    func outside(_ edge:MapEdge,_ node:Int) throws -> Int {
                        try demand(edge.from==node || edge.to==node,"Boundary misses selected node")
                        return edge.from==node ? edge.to:edge.from
                    }
                    let ids=try [outside(e,path.nodes.first!)]+path.nodes+[outside(map.edges[ti],path.nodes.last!)]
                    let points=ids.map{[map.points[$0].x,map.points[$0].y]}
                    row["points"]=points
                    row["descriptors"]=([si]+path.edgeIndices+[ti]).map{map.edges[$0].recordOffset}
                    if let predicted=try NativeIntegerGeometry.measure(points) {
                        let lm=predicted.length==r.prefixValues[2],am=range?.contains(predicted.angular) ?? false
                        counts["geometry_evaluated",default:0]+=1
                        counts["length_matches",default:0]+=lm ? 1:0
                        counts["angle_matches",default:0]+=am ? 1:0
                        counts["joint_matches",default:0]+=lm && am ? 1:0
                        row["predicted_length"]=predicted.length;row["predicted_angular"]=predicted.angular
                        row["joint_match"]=lm && am
                        if lm && am {
                            try demand(IntegerLocalCost.pack(length:predicted.length,angular:predicted.angular,weight:weight,factor:factor,exponent:r.prefixValues[1]>>12)==r.prefixValues[1],"Geometry inputs do not reconstruct cost")
                            counts["geometry_exact_cost_word",default:0]+=1
                        } else {counts["geometry_mismatches",default:0]+=1}
                    } else {counts["zero_heading_unsupported",default:0]+=1;row["unsupported"]="Integer vector collapsed to zero"}
                    records.append(row)
                }
            }
            for (k,v) in counts {totals[k,default:0]+=v}
            reports.append(["member":item.name,"cohort":fresh.contains(item.name) ? "fresh":"regression","counts":counts])
            print("Integer geometry: \(reports.count)/\(members.count), \(totals["eligible",default:0]) eligible, \(totals["joint_matches",default:0]) joint matches");fflush(stdout)
        }
        let out:[String:Any]=["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection":selection,"selection_sha256":SHA256.hash(data:bytes).map{String(format:"%02x",$0)}.joined(),"counts":totals,"members":reports,"records":records,"integer_lattice_failures":failures,"limitations":"Frozen native integer geometry candidate on fresh members. All eligible rows include points and independent predictions, retaining failures and ambiguous source residuals. Geometry mismatches are counted explicitly and marked joint_match=false in records. This partial candidate is analysis only; general generation, original precision and exponent selection remain unresolved."]
        try JSONSerialization.data(withJSONObject:out,options:[.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/integer-geometry-validation-v25.json"))
    }
}
