import Foundation

@main struct SideMinimumAudit {
    static func main() throws {
        try LocalSideMinimum.selfTest()
        let args=Array(CommandLine.arguments.dropFirst())
        if args==["--self-test"] {return}
        try demand(args.isEmpty,"Usage: side minimum audit [--self-test]")
        let choice=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:"work/side-minimum-selection-v22.json"))) as! [String:Any]
        let disc=try Disc(url:URL(fileURLWithPath:choice["iso"] as! String))
        let fresh=Set(choice["fresh_members"] as! [String]),regression=Set(choice["regression_members"] as! [String])
        let members=disc.members.filter{fresh.contains($0.name) || regression.contains($0.name)}.sorted{$0.name<$1.name}
        try demand(members.count==fresh.count+regression.count,"Missing selected member")
        var totals:[String:Int]=[:],reports:[[String:Any]]=[],failures:[[String:Any]]=[],unsupported:[[String:Any]]=[],examples:[[String:Any]]=[]
        for item in members {
            let map=try GeometryDecoder.decode(disc,item)
            try demand(map.skippedBlocks==0 && map.skippedNodes==0 && map.declaredLinks==map.matchedLinks,"Incomplete graph")
            let byOffset=Dictionary(uniqueKeysWithValues:map.edges.enumerated().map{($0.element.recordOffset,$0.offset)})
            var incident=Array(repeating:[Int](),count:map.points.count)
            for (i,e) in map.edges.enumerated() {incident[e.from].append(i);incident[e.to].append(i)}
            var counts:[String:Int]=[:]
            for (si,e) in map.edges.enumerated() {
                for r in e.attributeDecoding?.localReferences ?? [] where !r.prefixValues.isEmpty {
                    counts["wide_records",default:0]+=1
                    guard let selection=r.endpointSelection,let at=r.resolvedTargetByteOffset,let ti=byOffset[at] else {throw ReadError.invalid("Unresolved endpoints")}
                    let walk=ForcedLocalWalk.trace(edges:map.edges,incident:incident,source:si,target:ti,selection:selection)
                    counts[walk.status,default:0]+=1
                    guard walk.status=="forced" else {continue}
                    for (j,k) in walk.edgeIndices.enumerated() {try demand(Set([map.edges[k].from,map.edges[k].to])==Set([walk.nodes[j],walk.nodes[j+1]]),"Invalid path incidence")}
                    let path=Set(walk.edgeIndices+[si,ti])
                    let sides=Set(walk.nodes.flatMap{incident[$0]}).subtracting(path).sorted()
                    let attrs=try sides.map {k -> Int in guard let a=map.edges[k].attributeDecoding else {throw ReadError.invalid("Missing side attribute")};return a.expandedDictionaryWord}
                    let peers=(map.edges[ti].attributeDecoding?.localReferences ?? []).filter{$0.resolvedTargetByteOffset==e.recordOffset && !$0.prefixValues.isEmpty && $0.endpointSelection?.source==selection.target && $0.endpointSelection?.target==selection.source}
                    try demand(peers.count==1,"Ambiguous reciprocal")
                    let minimum:Int?
                    do {minimum=try LocalSideMinimum.fromSideAttributes(attrs)} catch {
                        unsupported.append(["member":item.name,"source":e.recordOffset,"target":at,"reason":error.localizedDescription,"side_attributes":attrs]);continue
                    }
                    let expected=try LocalSideMinimum.replacing(in:r.prefixValues[0],minimum:minimum)
                    let stored=try LocalSideMinimum.decode(r.prefixValues[0])
                    let reverse=try LocalSideMinimum.decode(peers[0].prefixValues[0])
                    counts["evaluated",default:0]+=1
                    if !sides.isEmpty {counts["with_side_links",default:0]+=1}
                    if stored==minimum {counts["field_matches",default:0]+=1}
                    if reverse==minimum {counts["reciprocal_field_matches",default:0]+=1}
                    if expected==r.prefixValues[0] {counts["exact_summary_word_reconstructions",default:0]+=1}
                    let record:[String:Any]=["member":item.name,"source":e.recordOffset,"target":at,"prefix":r.prefixValues,"reverse_prefix":peers[0].prefixValues,"path_descriptors":walk.edgeIndices.map{map.edges[$0].recordOffset},"side_descriptors":sides.map{map.edges[$0].recordOffset},"side_attributes":attrs,"expected_code":expected&7,"stored_code":r.prefixValues[0]&7]
                    if expected != r.prefixValues[0] || reverse != minimum {failures.append(record)}
                    if examples.count<12 || (item.name=="ED722_DE1W_1.xac" && [110378,223612].contains(e.recordOffset)) {examples.append(record)}
                }
            }
            for (k,v) in counts {totals[k,default:0]+=v}
            reports.append(["member":item.name,"cohort":fresh.contains(item.name) ? "fresh":"regression","counts":counts])
            print("Side minimum: \(reports.count)/\(members.count), \(totals["evaluated",default:0]) paths, \(failures.count) failures, \(unsupported.count) unsupported");fflush(stdout)
        }
        let out:[String:Any]=["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection":choice,"counts":totals,"members":reports,"failures":failures,"unsupported":unsupported,"examples":examples,"limitations":"Numerical minimum of low-three-bit side attributes for topology-forced paths; not road-class semantics, a branching path selector or an exact cost formula. Reciprocal checks reuse the known path, not an independently forced reverse." ]
        try JSONSerialization.data(withJSONObject:out,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/side-minimum-validation-v22.json"))
    }
}
