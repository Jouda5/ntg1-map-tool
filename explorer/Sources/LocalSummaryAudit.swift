import Foundation

@main struct LocalSummaryAudit {
    static func main() throws {
        try demand(CommandLine.arguments.count<=2,"Usage: local summary audit [verified.iso]")
        let disc=try Disc(url:URL(fileURLWithPath:CommandLine.arguments.dropFirst().first ?? "mbndvdca-entg1v19.iso"))
        guard let global=disc.members.first(where:{$0.name=="ED722.xah"}),let section=try disc.inspect(global).sections.first(where:{$0.name=="ETA-KOSTEN" && $0.missing==0}) else {throw ReadError.invalid("Missing verified cost table")}
        let bytes=try disc.read(global.offset+section.offset+20,section.size-20),costs=try CostTables.parse(bytes)
        try demand(costs.encode()==bytes,"Cost table inverse mismatch")
        let enc=JSONEncoder();enc.outputFormatting=[.prettyPrinted,.sortedKeys]
        try enc.encode(costs).write(to:URL(fileURLWithPath:"outputs/cost-tables-v17.json"))
        let previous=Set(["CZ00","FRDX","DE28","GR0V","BE00","FR00","IT00","NL00","SP00","SW00","FI00","CZ01","DE00","FR01","NL01","SP01","FI01","SW01","IT01"].map{"ED722_\($0)_1.xac"})
        let members=disc.members.filter{$0.name.hasSuffix("_1.xac")}.sorted{$0.name<$1.name}.enumerated().filter{($0.offset%61==57 && !previous.contains($0.element.name)) || ["ED722_CZ00_1.xac","ED722_FRDX_1.xac"].contains($0.element.name)}.map(\.element)
        var counts:[String:Int]=[:],summaries:[[String:Any]]=[],errors:[[String:Any]]=[],counterexamples:[[String:Any]]=[],examples:[[String:Any]]=[],bit8Counterexamples:[[String:Any]]=[]
        for item in members {
            let map=try GeometryDecoder.decode(disc,item)
            try demand(map.skippedBlocks==0 && map.matchedLinks==map.declaredLinks,"Incomplete local summary geometry")
            let byOffset=Dictionary(uniqueKeysWithValues:map.edges.enumerated().map{($0.element.recordOffset,$0.offset)})
            var stats:[String:Int]=[:]
            for edge in map.edges {
                guard let a=edge.attributeDecoding else {continue}
                for r in a.localReferences ?? [] where !r.prefixValues.isEmpty {
                    do {
                        let packed=r.prefixValues[0],word=a.expandedDictionaryWord
                        guard let selection=r.endpointSelection,let at=r.resolvedTargetByteOffset,let ti=byOffset[at],let targetAttributes=map.edges[ti].attributeDecoding else {throw ReadError.invalid("Unresolved local summary")}
                        stats["wide_records",default:0]+=1
                        guard let decoded=r.wideSummaryWord else {throw ReadError.invalid("Missing wide summary field export")}
                        try demand(decoded.encode()==packed,"Wide summary field inverse mismatch")
                        stats["packed_word_round_trips",default:0]+=1
                        for bit in [3,4,10,11,12] {if ((word>>bit)&1)==((packed>>bit)&1) {stats["source_bit_\(bit)_matches",default:0]+=1}}
                        if packed&0x1c18==word&0x1c18 {
                            stats["source_mask_1c18_matches",default:0]+=1
                            try demand(LocalLinkTail.encode([r.replacingWideSourceBits(sourceAttributeWord:word)])==LocalLinkTail.encode([r]),"Unchanged-source summary update changes record bytes")
                            stats["source_update_record_round_trips",default:0]+=1
                        }
                        else {counterexamples.append(["member":item.name,"source_descriptor_byte":edge.recordOffset,"target_descriptor_byte":at,"source_attribute":word,"packed_word":packed,"rule":"source_mask_1c18"])}
                        if ((word>>19)&1)==((packed>>8)&1) {stats["source_bit19_to_summary_bit8_matches",default:0]+=1}
                        else {bit8Counterexamples.append(["member":item.name,"source_descriptor_byte":edge.recordOffset,"target_descriptor_byte":at,"source_attribute":word,"prefix":r.prefixValues])}
                        let reciprocal=(targetAttributes.localReferences ?? []).filter{$0.resolvedTargetByteOffset==edge.recordOffset && !$0.prefixValues.isEmpty && $0.endpointSelection?.source==selection.target && $0.endpointSelection?.target==selection.source}
                        try demand(reciprocal.count==1,"Ambiguous reciprocal summary")
                        let reverse=reciprocal[0].prefixValues[0]
                        if (packed^reverse)&0x1c18 == (word^targetAttributes.expandedDictionaryWord)&0x1c18 {stats["reciprocal_mask_difference_explained",default:0]+=1}
                        if examples.count<12 || (packed != reverse && examples.count<24) {examples.append(["member":item.name,"source_descriptor_byte":edge.recordOffset,"target_descriptor_byte":at,"source_attribute":word,"target_attribute":targetAttributes.expandedDictionaryWord,"prefix":r.prefixValues,"reverse_prefix":reciprocal[0].prefixValues,"decoded_summary":try JSONSerialization.jsonObject(with:JSONEncoder().encode(decoded))])}
                    } catch {errors.append(["member":item.name,"source_descriptor_byte":edge.recordOffset,"error":error.localizedDescription])}
                }
            }
            for (key,value) in stats {counts[key,default:0]+=value}
            summaries.append(["member":item.name,"cohort":previous.contains(item.name) ? "regression":"fresh","counts":stats])
            print("Local summaries: \(summaries.count)/\(members.count) members, \(counts["wide_records",default:0]) records, \(counterexamples.count) mask counterexamples, \(errors.count) errors");fflush(stdout)
        }
        let report:[String:Any]=["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection":"Sorted detailed member index mod 61 == 57 excluding 19 discovery fixtures; CZ00/FRDX regressions added. Fresh cohort disjoint from earlier mod-17, mod-37 and mod-47 samples.","cost_section_offset":global.offset+section.offset,"cost_section_size":section.size,"cost_table_round_trip":true,"members":summaries,"counts":counts,"counterexamples":counterexamples,"errors":errors,"examples":examples,"rejected_bit8_rule_counterexamples":bit8Counterexamples,"limitations":"Source-to-summary bit consistency only. Full summary generation, legal travel, cost formula and physical units of the second quantity remain unknown."]
        try JSONSerialization.data(withJSONObject:report,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/local-summary-validation-v17.json"))
        try demand(errors.isEmpty,"Local summary structural errors require investigation")
    }
}
