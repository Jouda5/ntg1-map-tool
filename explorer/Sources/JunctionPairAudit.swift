import Foundation
import CryptoKit

@main struct JunctionPairAudit {
    static func object<T: Encodable>(_ value:T) throws -> Any {try JSONSerialization.jsonObject(with:JSONEncoder().encode(value))}
    static func main() throws {
        try JunctionPairCandidate.selfTest()
        let args = Array(CommandLine.arguments.dropFirst())
        if args == ["--self-test"] {return}
        if args == ["--catalog"] {
            let disc = try Disc(url:URL(fileURLWithPath:"mbndvdca-entg1v19.iso"))
            let out:[String:Any] = ["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"members":disc.members.map{$0.name}.sorted()]
            try JSONSerialization.data(withJSONObject:out,options:[.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/junction-pair-catalog-v23.json"))
            print("Verified catalog: \(disc.members.count) members")
            return
        }
        try demand(args.isEmpty, "Usage: junction pair audit [--self-test]")
        let selectionData = try Data(contentsOf:URL(fileURLWithPath:"work/junction-pair-selection-v23.json"))
        let choice = try JSONSerialization.jsonObject(with:selectionData) as! [String:Any]
        let disc = try Disc(url:URL(fileURLWithPath:choice["iso"] as! String))
        let fresh = Set(choice["fresh_members"] as! [String]), regression = Set(choice["regression_members"] as! [String])
        let excluded = Set(choice["excluded_members"] as! [String])
        let detailed = disc.members.filter{$0.name.hasSuffix("_1.xac")}.sorted{$0.name < $1.name}
        let expected = Set(detailed.enumerated().filter{$0.offset % 61 == 19 && !excluded.contains($0.element.name)}.map{$0.element.name})
        try demand(expected == fresh && fresh.isDisjoint(with:regression), "Frozen selection differs from verified catalog or overlaps regressions")
        guard let global = disc.members.first(where:{$0.name == "ED722.xah"}),
              let section = try disc.inspect(global).sections.first(where:{$0.name == "ETA-KOSTEN" && $0.missing == 0}) else {throw ReadError.invalid("Missing cost table")}
        let bytes = try disc.read(global.offset+section.offset+20,section.size-20), tables = try CostTables.parse(bytes)
        try demand(tables.encode() == bytes, "Cost table inverse mismatch")
        let members = disc.members.filter{fresh.contains($0.name) || regression.contains($0.name)}.sorted{$0.name < $1.name}
        try demand(members.count == fresh.count+regression.count, "Missing selected member")
        var totals:[String:Int] = [:], reports:[[String:Any]] = [], retained:[[String:Any]] = [], controls:[[String:Any]] = [], unsupported:[[String:Any]] = []
        for item in members {
            let map = try GeometryDecoder.decode(disc,item)
            try demand(map.skippedBlocks == 0 && map.skippedNodes == 0 && map.matchedLinks == map.declaredLinks, "Incomplete geometry")
            let byOffset = Dictionary(uniqueKeysWithValues:map.edges.enumerated().map{($0.element.recordOffset,$0.offset)})
            var incident = Array(repeating:[Int](),count:map.points.count)
            for (i,e) in map.edges.enumerated() {incident[e.from].append(i);incident[e.to].append(i)}
            var counts:[String:Int] = [:]
            for (si,source) in map.edges.enumerated() {
                for r in source.attributeDecoding?.localReferences ?? [] where !r.prefixValues.isEmpty {
                    counts["wide_records",default:0] += 1
                    guard r.prefixValues.count == 3, let ends = r.endpointSelection, let at = r.resolvedTargetByteOffset, let ti = byOffset[at] else {throw ReadError.invalid("Incomplete relationship")}
                    let walk = ForcedLocalWalk.trace(edges:map.edges,incident:incident,source:si,target:ti,selection:ends)
                    counts[walk.status,default:0] += 1
                    guard walk.status == "forced", let last = walk.edgeIndices.last else {continue}
                    let target = map.edges[ti]
                    let nodes = [ends.source == .from ? source.to:source.from]+walk.nodes+[ends.target == .from ? target.to:target.from]
                    let links = [si]+walk.edgeIndices+[ti]
                    try demand(nodes.count == links.count+1, "Incomplete boundary path")
                    for (j,k) in links.enumerated() {try demand(Set([map.edges[k].from,map.edges[k].to]) == Set([nodes[j],nodes[j+1]]), "Disconnected path")}
                    let attrs = try links.map{k -> Int in guard let a = map.edges[k].attributeDecoding else {throw ReadError.invalid("Missing attribute")};return a.expandedDictionaryWord}
                    let baseline:LocalCostCandidate
                    do {baseline = try LocalCostCandidate.estimate(points:nodes.map{map.points[$0]},attributes:attrs,tables:tables)}
                    catch {unsupported.append(["member":item.name,"source":source.recordOffset,"target":at,"reason":error.localizedDescription]);counts["unsupported",default:0] += 1;continue}
                    let finalNode = walk.nodes.last!
                    let context = try incident[finalNode].map{k -> JunctionPairIncidence in
                        let e = map.edges[k]
                        guard let a = e.attributeDecoding, let local = e.from == finalNode ? e.recordOffset:e.reverseRecordOffset else {throw ReadError.invalid("Missing physical descriptor")}
                        return JunctionPairIncidence(descriptor:e.recordOffset,localDescriptor:local,attribute:a.expandedDictionaryWord)
                    }
                    let oldContext = context.map{JunctionIncidence(descriptor:$0.descriptor,localDescriptor:$0.localDescriptor,factor:tables.auxiliaryValues[$0.attribute & 7])}
                    let old = try JunctionCostCandidate.factors(base:baseline.auxiliaryFactor,target:at,summaryWord:r.prefixValues[0],incident:oldContext,tables:tables).ordered
                    let factor = try JunctionPairCandidate.factor(base:baseline.auxiliaryFactor,incoming:map.edges[last].recordOffset,target:at,incident:context,tables:tables)
                    let predicted = baseline.total+Double(factor-baseline.auxiliaryFactor)*baseline.angleDegrees.last!
                    let oldPrediction = baseline.total+Double(old-baseline.auxiliaryFactor)*baseline.angleDegrees.last!
                    let peers = (target.attributeDecoding?.localReferences ?? []).filter{$0.resolvedTargetByteOffset == source.recordOffset && !$0.prefixValues.isEmpty && $0.endpointSelection?.source == ends.target && $0.endpointSelection?.target == ends.source}
                    try demand(peers.count == 1, "Missing unique reciprocal")
                    let actual = try Base4Quantity.decode(r.prefixValues[1]), reverse = try Base4Quantity.decode(peers[0].prefixValues[1]), step = Double(1 << (2*(r.prefixValues[1] >> 12)))
                    let tolerance = max(64,Double(actual)*0.05), failed = abs(Double(actual)-predicted) > tolerance
                    counts["evaluated",default:0] += 1
                    for (label,p) in [("baseline",baseline.total),("v21",oldPrediction),("pair",predicted)] {
                        if abs(Double(actual)-p) <= tolerance {counts[label+"_matches",default:0] += 1}
                        if Double(actual) <= p && p < Double(actual)+step {counts[label+"_floor_interval_matches",default:0] += 1}
                        if Double(actual)-step/2 <= p && p < Double(actual)+step/2 {counts[label+"_nearest_interval_matches",default:0] += 1}
                    }
                    if factor != baseline.auxiliaryFactor {counts["pair_changed",default:0] += 1}
                    if factor != baseline.auxiliaryFactor && actual == reverse {counts["pair_changed_equal_reciprocal",default:0] += 1}
                    if actual != reverse {
                        counts["asymmetric",default:0] += 1
                        if factor != baseline.auxiliaryFactor {counts["pair_asymmetry_selected",default:0] += 1}
                        if old != baseline.auxiliaryFactor {counts["v21_asymmetry_selected",default:0] += 1}
                    }
                    if attrs[attrs.count-2] & 7 != attrs.last! & 7 {counts["incoming_target_categories_differ",default:0] += 1}
                    let record:[String:Any] = ["member":item.name,"source":source.recordOffset,"target":at,"source_end":ends.source.rawValue,"target_end":ends.target.rawValue,"prefix":r.prefixValues,"reverse_prefix":peers[0].prefixValues,"baseline":baseline.total,"linear":baseline.linear,"angles":baseline.angleDegrees,"base_factor":baseline.auxiliaryFactor,"pair_factor":factor,"v21_factor":old,"predicted":predicted,"v21_prediction":oldPrediction,"incident":try object(context),"attributes":attrs,"path_descriptors":walk.edgeIndices.map{map.edges[$0].recordOffset},"tolerance_failure":failed]
                    if context.count > 2 || failed {retained.append(record)}
                    // Fixed short-segment controls selected without reading quantity errors.
                    let lengths = zip(walk.nodes,walk.nodes.dropFirst()).map{ForcedLocalWalk.metres(map.points[$0],map.points[$1])}
                    let short = context.count == 2 && lengths.count >= 8 && lengths.allSatisfy{$0 > 0 && $0 <= 12} && Set(attrs).count == 1
                    if short {
                        var control = record
                        control["points"] = try object(nodes.map{map.points[$0]})
                        control["payload_words"] = try object(walk.edgeIndices.map{map.edges[$0].attributeWords})
                        controls.append(control);counts["short_controls",default:0] += 1
                    }
                }
            }
            for (k,v) in counts {totals[k,default:0] += v}
            reports.append(["member":item.name,"cohort":fresh.contains(item.name) ? "fresh":"regression","counts":counts])
            print("Pair costs: \(reports.count)/\(members.count), \(totals["evaluated",default:0]) evaluated, \(totals["asymmetric",default:0]) asymmetries");fflush(stdout)
        }
        let out:[String:Any] = ["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection":choice,"selection_sha256":SHA256.hash(data:selectionData).map{String(format:"%02x",$0)}.joined(),"counts":totals,"members":reports,"retained":retained,"short_controls":controls,"unsupported":unsupported,"limitations":"Fixed pair-category/order hypothesis on forced paths, not exact costs or vendor routing semantics. Reciprocal differences do not prove identical vendor paths. All destination junctions and numerical failures retained."]
        try JSONSerialization.data(withJSONObject:out,options:[.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/junction-pair-validation-v23.json"))
    }
}
