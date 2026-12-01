import Foundation

@main struct LocalLinkAudit {
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst()),all=args.contains("--all"),paths=args.filter{$0 != "--all"}
        try demand(paths.count<=1,"Usage: local link audit [--all] [verified.iso]")
        let disc=try Disc(url:URL(fileURLWithPath:paths.first ?? "mbndvdca-entg1v19.iso"))
        let dictionary=try AttributeDictionary.decode(disc)
        let baseline=Set(["CZ00","FRDX","DE28","GR0V","BE00","FR00","IT00","NL00","SP00","SW00","FI00","CZ01","DE00","FR01","NL01","SP01","FI01","SW01","IT01"].map{"ED722_\($0)_1.xac"})
        let candidates=disc.members.filter{$0.name.hasSuffix("_1.xac")}.sorted{$0.name<$1.name}
        let selected=candidates.enumerated().filter{all || ($0.offset%61==17 && !baseline.contains($0.element.name)) || ["ED722_NL01_1.xac","ED722_FI01_1.xac"].contains($0.element.name)}.map(\.element)
        var summaries:[[String:Any]]=[],errors:[[String:Any]]=[],examples:[[String:Any]]=[],integration:[[String:Any]]=[]
        var blockCount=0,links=0,tails=0,references=0,wide=0,external=0,roundTripWords=0,lowBits=[0,0]
        for item in selected {
            let sections=try disc.inspect(item).sections.filter{$0.name=="VEKTORBLOCK"}
            let offsets=sections.map(\.offset)
            var parts:[Int:(Int,PayloadParts)]=[:]
            for (ordinal,s) in sections.enumerated() {
                try demand(s.missing==0,"Unresolved vector block")
                let map=try GeometryDecoder.block(disc.read(item.offset+s.offset+20,s.size-20),sectionOffset:s.offset)
                for node in map.records {
                    for link in try GeometryDecoder.nodeLayout(node).links where link.word&0xc000==0xc000 {
                        let at=node.recordOffset+link.position*2
                        parts[at]=(ordinal,try AttributeDecoder.split(link.payload,dictionary:dictionary.words))
                    }
                }
            }
            var memberTails=0,memberReferences=0,memberWide=0,memberExternal=0
            for at in parts.keys.sorted() {
                let (ordinal,part)=parts[at]!,mode=(part.headerWord>>12)&3
                if mode==0 {try demand(part.localTail.isEmpty,"Detailed mode-0 tail is not empty");continue}
                do {
                    let records=try LocalLinkTail.parse(part.localTail,mode:mode)
                    try demand(LocalLinkTail.encode(records)==part.localTail,"Local tail inverse differs from source")
                    for record in records {
                        let targetOrdinal=record.explicitBlockOrdinal ?? ordinal
                        let target=try record.resolve(sourceSectionOffset:offsets[ordinal],blockOffsets:offsets)
                        try demand(record.targetDescriptorByteOffset<sections[targetOrdinal].size && parts[target]?.0==targetOrdinal,"Local reference misses forward descriptor in its target block")
                        if !record.prefixValues.isEmpty {memberWide+=1}
                        if record.explicitBlockOrdinal != nil {memberExternal+=1}
                        lowBits[record.targetLowBit]+=1
                        if examples.count<16 {
                            examples.append(["member":item.name,"source_descriptor_byte":at,"tail_word_offset":record.tailWordOffset,"control_word":record.controlWord,"prefix_values":record.prefixValues,"target_descriptor_byte":target,"target_low_bit":record.targetLowBit,"target_block_ordinal":targetOrdinal])
                        }
                    }
                    memberTails+=1;memberReferences+=records.count;roundTripWords+=part.localTail.count
                } catch {errors.append(["member":item.name,"descriptor_byte":at,"mode":mode,"tail_words":part.localTail,"error":error.localizedDescription])}
            }
            blockCount+=sections.count;links+=parts.count;tails+=memberTails;references+=memberReferences;wide+=memberWide;external+=memberExternal
            summaries.append(["member":item.name,"cohort":baseline.contains(item.name) ? "regression":"fresh","blocks":sections.count,"links":parts.count,"tails":memberTails,"references":memberReferences,"wide_records":memberWide,"explicit_block_records":memberExternal])
            if ["ED722_NL01_1.xac","ED722_FI01_1.xac"].contains(item.name) {
                let map=try GeometryDecoder.decode(disc,item)
                var attached=0,sample:[DecodedPayload]=[]
                for edge in map.edges {
                    guard let attributes=edge.attributeDecoding,attributes.localMode != 0 else {continue}
                    guard let refs=attributes.localReferences else {throw ReadError.invalid("Detailed geometry omitted local reference export")}
                    try demand(!refs.isEmpty && refs.allSatisfy{$0.resolvedTargetByteOffset != nil},"Unresolved geometry local reference export")
                    attached+=refs.count
                    if sample.count<2 {sample.append(attributes)}
                }
                try demand(attached==memberReferences,"Geometry export differs from independent structural local reference count")
                let encoded=try JSONSerialization.jsonObject(with:JSONEncoder().encode(sample))
                integration.append(["member":item.name,"attached_references":attached,"sample_attribute_exports":encoded])
            }
            print("Local link audit: \(summaries.count)/\(selected.count) members, \(references) references, \(errors.count) errors");fflush(stdout)
        }
        let report:[String:Any]=["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection":all ? "all detailed members":"Sorted detailed member index mod 61 == 17, excluding all 19 previous reference tiles, plus NL01 and FI01 regression fixtures","members":summaries,"blocks":blockCount,"links":links,"tails":tails,"references":references,"wide_records":wide,"explicit_block_records":external,"target_low_bit_counts":lowBits,"round_trip_words":roundTripWords,"geometry_integration":integration,"examples":examples,"errors":errors,"limitations":"Detailed local-tail framing and target addresses only. Target low-bit meaning, control semantics and the three wide-record prefix values remain unassigned. Higher-level quantity suffixes are outside this audit." ]
        try JSONSerialization.data(withJSONObject:report,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:all ? "outputs/local-link-validation-v14-all.json":"outputs/local-link-validation-v14.json"))
        print("Local links: \(selected.count) members, \(tails) tails, \(references) references, \(roundTripWords) exact words, \(errors.count) errors")
        try demand(errors.isEmpty,"Local link counterexamples require investigation")
    }
}
