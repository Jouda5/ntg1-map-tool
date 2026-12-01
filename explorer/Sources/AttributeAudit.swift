import Foundation

@main struct AttributeAudit {
    static func main() throws {
        let args=CommandLine.arguments
        guard args.count==4 || (args.count==5 && args[4]=="--sample") else {fatalError("Usage: attribute-audit ISO MAP OUTPUT [--sample]")}
        let disc=try Disc(url:URL(fileURLWithPath:args[1]),mapURL:URL(fileURLWithPath:args[2]))
        let dictionary=try AttributeDictionary.decode(disc)
        var members=0,blocks=0,links=0,refs=0,high=0,low=0,pairs=0,lists=0,scalars=0,roundTrips=0
        var errors:[[String:Any]]=[],tails:[String:Int]=[:],examples:[[String:Any]]=[]
        let candidates=disc.members.filter{["xac","b"].contains($0.kind)}
        let sampleNames=Set(["ED722_VA01_1.xac","ED722_MO00_1.xac","ED722_CZ00_1.xac","ED722_FRDX_2.xac","ED722_0_4.b"])
        let chosen=candidates.enumerated().filter{args.count==4 || $0.offset%97==0 || sampleNames.contains($0.element.name)}.map(\.element)
        var encodedDirect=0
        for item in chosen {
            let detailed=item.name.hasSuffix("_1.xac")
            for s in try disc.inspect(item).sections where s.name=="VEKTORBLOCK" && s.missing==0 {
                do {
                    let map=try GeometryDecoder.block(disc.read(item.offset+s.offset+20,s.size-20),sectionOffset:s.offset)
                    var parts:[Int:PayloadParts]=[:]
                    for record in map.records {
                        for field in try GeometryDecoder.nodeLayout(record).links where field.word&0xc000==0xc000 {
                            let at=record.nodeIndex+field.position
                            do {
                                let p=try AttributeDecoder.split(field.payload,dictionary:dictionary.words)
                                try demand(p.rebuilt==field.payload,"Payload reconstruction mismatch")
                                if let index=p.dictionaryIndex,let word=p.expandedDictionaryWord {
                                    let rebuilt=try AttributeDecoder.encodeDirect(dictionaryIndex:index,expandedWord:word,pairValues:p.pairWords.map{$0&0x7fff},listValues:p.listWords.map{$0&0x3fff},localScalar:p.localScalarWord.map{$0&0x7fff},localMode:(p.headerWord>>12)&3,localTailValues:p.localTail.map{$0&0x7fff},dictionary:dictionary.words)
                                    try demand(rebuilt==field.payload,"Structured direct encoding differs from original")
                                    encodedDirect+=1
                                }
                                parts[at]=p;roundTrips+=1
                                if p.localScalarWord != nil {scalars+=1}
                                if p.highOverrideWord != nil {high+=1};if p.lowOverrideWord != nil {low+=1}
                                if !p.pairWords.isEmpty {pairs+=1};if !p.listWords.isEmpty {lists+=1}
                                let mode=(p.headerWord>>12)&3
                                if mode==0 {try demand(p.localTail.count==(detailed ? 0:2),"Unexpected local tail length without mode bits")}
                                else {try demand(p.localTail.count>(detailed ? 0:2),"Mode has no local extension")}
                                tails["\(detailed ? "detail":"higher")/mode\(mode)/words\(p.localTail.count)",default:0]+=1
                            } catch {errors.append(["name":item.name,"section":s.offset,"descriptor_word":at,"error":error.localizedDescription,"payload":field.payload])}
                        }
                    }
                    for (at,p) in parts where p.headerWord&0x0800 != 0 {
                        refs+=1
                        let target=try PayloadReference.targetWord(firstWord:p.headerWord,descriptorWord:at)!
                        guard let base=parts[target],base.dictionaryIndex != nil else {throw ReadError.invalid("Missing direct attribute base")}
                        if examples.count<12 {
                            examples.append(["name":item.name,"section":s.offset,"descriptor_word":at,"target_word":target,"dictionary_index":base.dictionaryIndex!,"expanded_dictionary_word":base.expandedDictionaryWord!,"local_words":p.localTail,"base_local_words":base.localTail])
                        }
                    }
                    blocks+=1;links+=map.declaredLinks
                } catch {errors.append(["name":item.name,"section":s.offset,"error":error.localizedDescription])}
            }
            members+=1
            if members%1000==0 {print("Attribute audit: \(members) members, \(errors.count) errors");fflush(stdout)}
        }
        let output:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"selection":args.count==4 ? "all":"Every 97th XAC/B member plus five named fixtures","members":members,"blocks":blocks,"links":links,"references":refs,"round_trips":roundTrips,"encoded_direct_records":encodedDirect,"high_overrides":high,"low_overrides":low,"pair_extensions":pairs,"list_extensions":lists,"local_scalars":scalars,"tail_lengths":tails,"errors":errors,"examples":examples,"dictionary_identity_word":dictionary.identityWord]
        try JSONSerialization.data(withJSONObject:output,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:args[3]))
        print("Attribute audit: \(links) links, \(roundTrips) round trips, \(errors.count) errors")
        try demand(errors.isEmpty,"Attribute counterexamples require investigation")
    }
}
