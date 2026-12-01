import Foundation

@main struct LocalPathAudit {
    static func selfTest() throws {
        func incidence(_ edges:[MapEdge],_ count:Int) -> [[Int]] {
            var result=Array(repeating:[Int](),count:count)
            for (i,e) in edges.enumerated() {result[e.from].append(i);result[e.to].append(i)}
            return result
        }
        let selection=LocalLinkEndpointSelection(source:.to,target:.from,compatibleReciprocalRecords:1)
        let chain=[MapEdge(from:0,to:1,recordOffset:20),MapEdge(from:1,to:2,recordOffset:22),MapEdge(from:3,to:2,recordOffset:24),MapEdge(from:3,to:4,recordOffset:26)]
        let result=ForcedLocalWalk.trace(edges:chain,incident:incidence(chain,5),source:0,target:3,selection:selection)
        try demand(result.status=="forced" && result.nodes==[1,2,3] && result.edgeIndices==[1,2],"Forced path excludes boundary edges and follows either stored orientation")
        let reverse=ForcedLocalWalk.trace(edges:chain,incident:incidence(chain,5),source:3,target:0,selection:LocalLinkEndpointSelection(source:.from,target:.to,compatibleReciprocalRecords:1))
        try demand(reverse.edgeIndices==[2,1] && reverse.nodes==[3,2,1],"Reciprocal forced path reverses every edge")
        let parallel=chain+[MapEdge(from:1,to:2,recordOffset:28)]
        try demand(ForcedLocalWalk.trace(edges:parallel,incident:incidence(parallel,5),source:0,target:3,selection:selection).status=="branch","Parallel edges remain ambiguous")
        let branch=chain+[MapEdge(from:2,to:5,recordOffset:28)]
        let stopped=ForcedLocalWalk.trace(edges:branch,incident:incidence(branch,6),source:0,target:3,selection:selection)
        try demand(stopped.status=="branch" && stopped.edgeIndices==[1],"Do not choose a continuation at a branch")
        let dead=[chain[0],chain[3]]
        try demand(ForcedLocalWalk.trace(edges:dead,incident:incidence(dead,5),source:0,target:1,selection:selection).status=="dead_end","Disconnected target is not an empty successful path")
        let boundary=[MapEdge(from:0,to:1,recordOffset:20),MapEdge(from:2,to:1,recordOffset:22)]
        try demand(ForcedLocalWalk.trace(edges:boundary,incident:incidence(boundary,3),source:0,target:1,selection:selection).status=="excluded_edge_or_cycle","Never traverse the target boundary edge to reach its selected end")
        let coincident=ForcedLocalWalk.trace(edges:boundary,incident:incidence(boundary,3),source:0,target:1,selection:LocalLinkEndpointSelection(source:.to,target:.to,compatibleReciprocalRecords:1))
        try demand(coincident.status=="forced" && coincident.edgeIndices.isEmpty,"Coincident selected endpoints have an empty interior walk")
        let loop=[MapEdge(from:0,to:1,recordOffset:20),MapEdge(from:1,to:1,recordOffset:22),MapEdge(from:2,to:3,recordOffset:24)]
        try demand(ForcedLocalWalk.trace(edges:loop,incident:incidence(loop,4),source:0,target:2,selection:selection).status=="branch","Self-loop contributes two incidences and cannot force a route")
        print("PASS: forced local paths, reverse orientation, branches, parallel edges, dead ends, boundary exclusions and self-loops")
    }
    static func main() throws {
        try selfTest()
        if Array(CommandLine.arguments.dropFirst())==["--self-test"] {return}
        try demand(CommandLine.arguments.count<=2,"Usage: local path audit [verified.iso | --self-test]")
        let disc=try Disc(url:URL(fileURLWithPath:CommandLine.arguments.dropFirst().first ?? "mbndvdca-entg1v19.iso"))
        let previous=Set(["CZ00","FRDX","DE28","GR0V","BE00","FR00","IT00","NL00","SP00","SW00","FI00","CZ01","DE00","FR01","NL01","SP01","FI01","SW01","IT01"].map{"ED722_\($0)_1.xac"})
        let members=disc.members.filter{$0.name.hasSuffix("_1.xac")}.sorted{$0.name<$1.name}.enumerated().filter{($0.offset%61==47 && !previous.contains($0.element.name)) || ["ED722_CZ00_1.xac","ED722_NL01_1.xac","ED722_FI01_1.xac"].contains($0.element.name)}.map(\.element)
        var counts:[String:Int]=[:],summaries:[[String:Any]]=[],errors:[[String:Any]]=[],outliers:[[String:Any]]=[],features:[[String:Any]]=[]
        var differences:[Double]=[],ratios:[Double]=[],shortControl:[String:Int]=[:]
        for item in members {
            let map=try GeometryDecoder.decode(disc,item)
            try demand(map.skippedBlocks==0 && map.matchedLinks==map.declaredLinks,"Incomplete local path geometry")
            let byOffset=Dictionary(uniqueKeysWithValues:map.edges.enumerated().map{($0.element.recordOffset,$0.offset)})
            var incident=Array(repeating:[Int](),count:map.points.count)
            for (i,e) in map.edges.enumerated() {incident[e.from].append(i);incident[e.to].append(i)}
            var stats:[String:Int]=[:],memberExample=false
            for (i,edge) in map.edges.enumerated() {
                for r in edge.attributeDecoding?.localReferences ?? [] {
                    guard !r.prefixValues.isEmpty else {shortControl[String(r.controlWord),default:0]+=1;continue}
                    do {
                        guard let s=r.endpointSelection,let at=r.resolvedTargetByteOffset,let target=byOffset[at] else {throw ReadError.invalid("Unresolved wide endpoint context")}
                        stats["wide_records",default:0]+=1
                        stats["control_\(r.controlWord)",default:0]+=1
                        let peers=(map.edges[target].attributeDecoding?.localReferences ?? []).filter{$0.resolvedTargetByteOffset==edge.recordOffset && !$0.prefixValues.isEmpty && $0.endpointSelection?.source==s.target && $0.endpointSelection?.target==s.source}
                        try demand(peers.count==1,"Wide endpoint tags do not select one reciprocal record")
                        let reverse=peers[0]
                        for k in 0..<3 {if r.prefixValues[k]==reverse.prefixValues[k] {stats["symmetric_prefix_\(k)",default:0]+=1}}
                        for word in r.prefixValues.suffix(2) {try demand(Base4Quantity.encodePreservingExponent(Base4Quantity.decode(word),exponent:word>>12)==word,"Quantity inverse mismatch")}
                        let walk=ForcedLocalWalk.trace(edges:map.edges,incident:incident,source:i,target:target,selection:s)
                        stats[walk.status,default:0]+=1
                        guard walk.status=="forced" else {continue}
                        // Validate actual edge incidences independently of the tracer.
                        try demand(walk.nodes.count==walk.edgeIndices.count+1,"Broken walk shape")
                        for (j,k) in walk.edgeIndices.enumerated() {
                            let e=map.edges[k]
                            try demand(Set([e.from,e.to])==Set([walk.nodes[j],walk.nodes[j+1]]) && k != i && k != target,"Disconnected walk or included boundary edge")
                        }
                        let chordSum=zip(walk.nodes,walk.nodes.dropFirst()).reduce(0.0){$0+ForcedLocalWalk.metres(map.points[$1.0],map.points[$1.1])}
                        let direct=ForcedLocalWalk.metres(map.points[walk.nodes.first!],map.points[walk.nodes.last!])
                        let quantity=try Base4Quantity.decode(r.prefixValues[2]),tolerance=max(2,chordSum*0.05)
                        let difference=Double(quantity)-chordSum
                        differences.append(difference);if chordSum>0 {ratios.append(Double(quantity)/chordSum)}
                        stats["walk_edges",default:0]+=walk.edgeIndices.count
                        if walk.edgeIndices.allSatisfy({map.edges[$0].attributeDecoding.map{($0.expandedDictionaryWord&0x1800)==(r.prefixValues[0]&0x1800)} ?? false}) {stats["packed_bits11_12_match_all_path_edges",default:0]+=1}
                        for (label,value) in [("base4",Double(quantity)),("raw",Double(r.prefixValues[2])),("times10",Double(quantity)*10),("divide10",Double(quantity)/10)] {
                            if abs(value-chordSum)<=tolerance {stats[label+"_within_5pct_or_2m",default:0]+=1}
                        }
                        if abs(Double(quantity)-direct)<=max(2,direct*0.05) {stats["direct_chord_within_5pct_or_2m",default:0]+=1}
                        let example:[String:Any]=["member":item.name,"source_descriptor_byte":edge.recordOffset,"target_descriptor_byte":at,"source_end":s.source.rawValue,"target_end":s.target.rawValue,"prefix":r.prefixValues,"candidate_quantity1":try Base4Quantity.decode(r.prefixValues[1]),"candidate_quantity2":quantity,"chain_chord_sum_metres":chordSum,"endpoint_chord_metres":direct,"difference_metres":difference,"path_descriptor_bytes":walk.edgeIndices.map{map.edges[$0].recordOffset}]
                        if abs(difference)>tolerance {outliers.append(example)}
                        if !memberExample || abs(difference)>tolerance {
                            features.append(["type":"Feature","properties":example.merging(["status":"conditional_forced_walk","limitations":"Topology only, excludes boundary edges and immediate backtracking. Does not establish legal travel, vendor route choice, exact distance rounding or complete shape geometry."]){_,b in b},"geometry":["type":"LineString","coordinates":walk.nodes.map{[Double(map.points[$0].x)/72000,Double(map.points[$0].y)*0.000009]}]])
                            memberExample=true
                        }
                    } catch {errors.append(["member":item.name,"source_descriptor_byte":edge.recordOffset,"error":error.localizedDescription])}
                }
            }
            for (key,value) in stats {counts[key,default:0]+=value}
            summaries.append(["member":item.name,"cohort":previous.contains(item.name) ? "regression":"fresh","counts":stats])
            print("Local paths: \(summaries.count)/\(members.count) members, \(counts["forced",default:0]) forced walks, \(outliers.count) distance outliers, \(errors.count) errors");fflush(stdout)
        }
        func quantiles(_ values:[Double]) -> [Double] {let v=values.sorted();return v.isEmpty ? []:[0,0.01,0.1,0.5,0.9,0.99,1].map{v[Int(Double(v.count-1)*$0)]}}
        let report:[String:Any]=["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection":"Detailed index mod 61 == 47, excluding 19 discovery tiles, plus CZ00/NL01/FI01. Fresh cohort disjoint from earlier mod-17 and mod-37 audits.","counts":counts,"members":summaries,"errors":errors,"distance_outliers":outliers,"difference_metres_quantiles":quantiles(differences),"quantity_to_chord_sum_quantiles":quantiles(ratios),"quantile_probabilities":[0,0.01,0.1,0.5,0.9,0.99,1],"short_control_histogram":shortControl,"limitations":"Forced walks are conditional on no immediate backtracking and excluding both boundary links. Branches remain unresolved. The third word expanded in base four is empirically metre-scaled; exact vendor distance computation and rounding, first/second values and route legality are unestablished."]
        try JSONSerialization.data(withJSONObject:report,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/local-path-validation-v16.json"))
        try JSONSerialization.data(withJSONObject:["type":"FeatureCollection","features":features],options:[.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/local-path-candidates-v16.geojson"))
        try demand(errors.isEmpty,"Local path structural errors require investigation")
    }
}
