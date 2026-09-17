import Foundation

@main struct JunctionCostAudit {
    static func selfTest() throws {
        func p(_ x:Int,_ y:Int)->MapPoint {MapPoint(x:x,y:y,sectionOffset:0,recordOffset:0)}
        func fails(_ body:() throws -> Void) throws {do {try body()} catch {return};throw ReadError.invalid("Expected cost candidate rejection")}
        let tables=CostTables(reservedWord:0,primaryValues:Array(repeating:2,count:512),auxiliaryValues:Array(repeating:3,count:8))
        let turn=try LocalCostCandidate.estimate(points:[p(-72000,0),p(0,0),p(72000,0),p(72000,111111)],attributes:[0,0,0],tables:tables)
        try demand(abs(turn.linear-222390)<0.001 && abs(turn.angular-270)<0.001,"Boundary lengths excluded but terminal right-angle transition included")
        let backwards=try LocalCostCandidate.estimate(points:[p(72000,111111),p(72000,0),p(0,0),p(-72000,0)],attributes:[0,0,0],tables:tables)
        try demand(abs(backwards.total-turn.total)<0.001,"Uniform-factor reversal is symmetric")
        try demand(CostTables.primaryIndex(attribute:0x20030860)==131 && CostTables.primaryIndex(attribute:0x64092028)==1 && CostTables.primaryIndex(attribute:0x410118c6)==438,"Real attribute selectors address distinct primary table regions")
        try demand(CostTables.replacingPrimaryIndex(438,in:0xffffffff)==0xfffffbde,"Index replacement preserves all non-index attribute bits")
        for index in 0..<512 {let changed=try CostTables.replacingPrimaryIndex(index,in:0xa5a5a5a5);try demand(CostTables.primaryIndex(attribute:changed)==index && changed&(~0x1ce7)==0xa5a5a5a5&(~0x1ce7),"Nine-bit index inverse and unrelated-bit preservation")}
        try fails{_ = try CostTables.primaryIndex(attribute:-1)}
        try fails{_ = try CostTables.replacingPrimaryIndex(512,in:0)}
        try fails{_ = try CostTables.replacingPrimaryIndex(0,in:0x100000000)}
        try fails{_ = try LocalCostCandidate.estimate(points:[p(0,0),p(0,0),p(1,0),p(2,0)],attributes:[0,0,0],tables:tables)}
        let mixed=CostTables(reservedWord:0,primaryValues:tables.primaryValues,auxiliaryValues:[3,4,3,3,3,3,3,3])
        try fails{_ = try LocalCostCandidate.estimate(points:[p(0,0),p(1,0),p(2,0),p(3,0)],attributes:[0,1,0],tables:mixed)}
        print("PASS: cost selector/inverse, boundary exclusion, angular term, reversal and unsupported geometry")
    }
    static func main() throws {
        try selfTest()
        try JunctionCostCandidate.selfTest()
        if Array(CommandLine.arguments.dropFirst())==["--self-test"] {return}
        try demand(CommandLine.arguments.count<=2,"Usage: local cost audit [verified.iso | --self-test]")
        let disc=try Disc(url:URL(fileURLWithPath:CommandLine.arguments.dropFirst().first ?? "mbndvdca-entg1v19.iso"))
        guard let global=disc.members.first(where:{$0.name=="ED722.xah"}),let section=try disc.inspect(global).sections.first(where:{$0.name=="ETA-KOSTEN" && $0.missing==0}) else {throw ReadError.invalid("Missing cost table")}
        let bytes=try disc.read(global.offset+section.offset+20,section.size-20),tables=try CostTables.parse(bytes)
        try demand(tables.encode()==bytes,"Cost table inverse mismatch")
        let choice=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:"work/junction-cost-selection-v21.json"))) as! [String:Any]
        try demand((choice["iso"] as? String)==disc.url.path,"Selection source differs from audit source")
        let freshNames=Set(choice["fresh_members"] as! [String])
        let regressionNames=Set(["ED722_FR65_1.xac","ED722_FR01_1.xac"])
        let previous=regressionNames
        let members=disc.members.filter{freshNames.contains($0.name) || regressionNames.contains($0.name)}.sorted{$0.name<$1.name}
        try demand(members.count==freshNames.count+regressionNames.count,"Missing selected member")
        var totals:[String:Int]=[:],reports:[[String:Any]]=[],failures:[[String:Any]]=[],errors:[[String:Any]]=[],examples:[[String:Any]]=[],residuals:[Double]=[],unsupported:[[String:Any]]=[]
        for item in members {
            let map=try GeometryDecoder.decode(disc,item)
            try demand(map.skippedBlocks==0 && map.matchedLinks==map.declaredLinks,"Incomplete cost audit geometry")
            let byOffset=Dictionary(uniqueKeysWithValues:map.edges.enumerated().map{($0.element.recordOffset,$0.offset)})
            var incident=Array(repeating:[Int](),count:map.points.count)
            for (i,e) in map.edges.enumerated() {incident[e.from].append(i);incident[e.to].append(i)}
            var counts:[String:Int]=[:]
            for (i,edge) in map.edges.enumerated() {
                for r in edge.attributeDecoding?.localReferences ?? [] where !r.prefixValues.isEmpty {
                    do {
                        guard let selection=r.endpointSelection,let at=r.resolvedTargetByteOffset,let ti=byOffset[at] else {throw ReadError.invalid("Missing endpoint context")}
                        counts["wide_records",default:0]+=1
                        let walk=ForcedLocalWalk.trace(edges:map.edges,incident:incident,source:i,target:ti,selection:selection)
                        counts[walk.status,default:0]+=1
                        guard walk.status=="forced" else {continue}
                        let target=map.edges[ti],outsideSource=selection.source == .from ? edge.to:edge.from,outsideTarget=selection.target == .from ? target.to:target.from
                        let nodeIndices=[outsideSource]+walk.nodes+[outsideTarget],edgeIndices=[i]+walk.edgeIndices+[ti]
                        try demand(nodeIndices.count==edgeIndices.count+1,"Incomplete candidate incidence context")
                        for (j,k) in edgeIndices.enumerated() {try demand(Set([map.edges[k].from,map.edges[k].to])==Set([nodeIndices[j],nodeIndices[j+1]]),"Disconnected candidate path")}
                        let attrs=try edgeIndices.map{k -> Int in guard let a=map.edges[k].attributeDecoding else {throw ReadError.invalid("Missing candidate attributes")};return a.expandedDictionaryWord}
                        let prediction:LocalCostCandidate
                        do {prediction=try LocalCostCandidate.estimate(points:nodeIndices.map{map.points[$0]},attributes:attrs,tables:tables)}
                        catch {unsupported.append(["member":item.name,"source":edge.recordOffset,"target":at,"reason":error.localizedDescription]);counts["unsupported",default:0]+=1;continue}
                        let finalNode=walk.nodes.last!
                        let context=try incident[finalNode].map { k -> JunctionIncidence in
                            let e=map.edges[k]
                            guard let a=e.attributeDecoding,let local=(e.from==finalNode ? e.recordOffset:e.reverseRecordOffset) else {throw ReadError.invalid("Incomplete incident context")}
                            return JunctionIncidence(descriptor:e.recordOffset,localDescriptor:local,factor:tables.auxiliaryValues[a.expandedDictionaryWord&7])
                        }
                        let factors=try JunctionCostCandidate.factors(base:prediction.auxiliaryFactor,target:at,summaryWord:r.prefixValues[0],incident:context,tables:tables)
                        let lastAngle=prediction.angleDegrees.last!
                        let candidate=prediction.total+Double(factors.ordered-prediction.auxiliaryFactor)*lastAngle
                        let blanket=prediction.total+Double(factors.blanket-prediction.auxiliaryFactor)*lastAngle
                        let actual=try Base4Quantity.decode(r.prefixValues[1]),error=Double(actual)-candidate,tolerance=max(64,Double(actual)*0.05)
                        if abs(Double(actual)-prediction.total)<=tolerance {counts["baseline_matches",default:0]+=1}
                        if abs(Double(actual)-blanket)<=tolerance {counts["blanket_matches",default:0]+=1}
                        if factors.ordered != prediction.auxiliaryFactor {counts["ordered_factor_changed",default:0]+=1}
                        let peers=(target.attributeDecoding?.localReferences ?? []).filter{$0.resolvedTargetByteOffset==edge.recordOffset && !$0.prefixValues.isEmpty && $0.endpointSelection?.source==selection.target && $0.endpointSelection?.target==selection.source}
                        try demand(peers.count==1,"Missing unique reciprocal")
                        let reverseCost=try Base4Quantity.decode(peers[0].prefixValues[1])
                        if reverseCost != actual {
                            counts["asymmetric_records",default:0]+=1
                            if factors.ordered != prediction.auxiliaryFactor {counts["asymmetric_selected",default:0]+=1}
                        }
                        counts["evaluated",default:0]+=1;residuals.append(error)
                        let step=Double(1 << (2*(r.prefixValues[1]>>12)))
                        if candidate>=Double(actual) && candidate<Double(actual)+step {counts["source_exponent_floor_interval_matches",default:0]+=1}
                        if candidate>=Double(actual)-step*0.5 && candidate<Double(actual)+step*0.5 {counts["source_exponent_nearest_interval_matches",default:0]+=1}
                        if abs(error)<=tolerance {counts["matches",default:0]+=1}
                        if abs(Double(actual)-prediction.linear)<=tolerance {counts["length_only_matches",default:0]+=1}
                        // Fixed group 1 reproduces the older global-profile hypothesis.
                        let fixedLinear=zip(walk.nodes,walk.nodes.dropFirst()).enumerated().reduce(0.0){sum,pair in
                            let a=attrs[pair.offset+1],index=64+8*(a&7)+((a>>5)&7)
                            return sum+ForcedLocalWalk.metres(map.points[pair.element.0],map.points[pair.element.1])*Double(tables.primaryValues[index])
                        }
                        if abs(Double(actual)-fixedLinear-prediction.angular)<=tolerance {counts["fixed_group1_with_angles_matches",default:0]+=1}
                        let record:[String:Any]=["member":item.name,"source":edge.recordOffset,"target":at,"prefix":r.prefixValues,"actual":actual,"predicted":candidate,"baseline":prediction.total,"blanket":blanket,"ordered_factor":factors.ordered,"incident":try JSONSerialization.jsonObject(with:JSONEncoder().encode(context)),"reverse_cost":reverseCost,"linear":prediction.linear,"baseline_angular":prediction.angular,"angular":candidate-prediction.linear,"error":error,"tolerance":tolerance,"indices":prediction.primaryIndices,"auxiliary_factor":prediction.auxiliaryFactor,"angles":prediction.angleDegrees,"path_descriptors":walk.edgeIndices.map{map.edges[$0].recordOffset},"attributes":attrs]
                        if abs(error)>tolerance {failures.append(record)}
                        if factors.ordered != prediction.auxiliaryFactor || reverseCost != actual {examples.append(record)}
                        if examples.count<12 && factors.ordered==prediction.auxiliaryFactor && reverseCost==actual {examples.append(record)}
                    } catch {errors.append(["member":item.name,"source":edge.recordOffset,"error":error.localizedDescription])}
                }
            }
            for (key,value) in counts {totals[key,default:0]+=value}
            reports.append(["member":item.name,"cohort":previous.contains(item.name) ? "regression":"fresh","counts":counts])
            print("Local costs: \(reports.count)/\(members.count), \(totals["evaluated",default:0]) evaluated, \(failures.count) discrepancies, \(errors.count) errors");fflush(stdout)
        }
        func quantiles(_ a:[Double])->[Double] {let a=a.sorted();return a.isEmpty ? []:[0,0.01,0.1,0.5,0.9,0.99,1].map{a[Int(Double(a.count-1)*$0)]}}
        let report:[String:Any]=["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection_inputs":choice,"selection":"Frozen selection in work/junction-cost-selection-v21.json; detailed index mod 61 == 11 excluding all earlier local cohorts, discovery and geometry-input samples, plus FR65/FR01 regressions.","counts":totals,"members":reports,"failures":failures,"unsupported":unsupported,"errors":errors,"examples":examples,"residual_quantiles":quantiles(residuals),"absolute_error_quantiles":quantiles(residuals.map{abs($0)}),"tolerance":"max(64 candidate units, 5% of expanded second value)","limitations":"Experimental ordered-incident/summary-cap candidate, not established vendor semantics. Approximate costs over conditional forced paths only. Exact distance/heading arithmetic, rounding, second-quantity physical units, mixed auxiliary-factor selection and legal routing remain unresolved."]
        try JSONSerialization.data(withJSONObject:report,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/junction-cost-validation-v21.json"))
        try demand(errors.isEmpty,"Local cost structural errors require investigation")
    }
}
