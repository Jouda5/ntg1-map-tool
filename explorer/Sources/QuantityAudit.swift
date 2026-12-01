import Foundation
@main struct QuantityAudit {
    static func main() throws {
        let disc=try Disc(url:URL(fileURLWithPath:"ntg1.iso"),mapURL:URL(fileURLWithPath:"ntg1.map"))
        let dictionary=try AttributeDictionary.decode(disc)
        var members=0,blocks=0,links=0,values=0,exponents=[Int](repeating:0,count:8),errors:[[String:Any]]=[],aliases:[[String:Any]]=[]
        for item in disc.members where item.kind=="b" || item.name.hasSuffix("_2.xac") {
            for s in try disc.inspect(item).sections where s.name=="VEKTORBLOCK" && s.missing==0 {
                do {
                    let map=try GeometryDecoder.block(disc.read(item.offset+s.offset+20,s.size-20),sectionOffset:s.offset)
                    for record in map.records {
                        for f in try GeometryDecoder.nodeLayout(record).links where f.word&0xc000==0xc000 && f.payload[0]&0x3000==0 {
                            let p=try AttributeDecoder.split(f.payload,dictionary:dictionary.words)
                            try demand(p.localTail.count==2,"Unexpected mode-0 suffix length")
                            links+=1
                            for raw in p.localTail {
                                let code=raw&0x7fff
                                do {
                                    let value=try Base4Quantity.decode(code)
                                    try demand(Base4Quantity.encodePreservingExponent(value,exponent:code>>12)==code,"Exponent-preserving quantity round-trip mismatch")
                                    let canonical=try Base4Quantity.encodeExact(value)
                                    if canonical != code {aliases.append(["name":item.name,"section":s.offset,"descriptor_word":record.nodeIndex+f.position,"code":code,"canonical_code":canonical,"candidate_value":value])}
                                    values+=1;exponents[code>>12]+=1
                                } catch {errors.append(["name":item.name,"section":s.offset,"descriptor_word":record.nodeIndex+f.position,"code":code,"error":error.localizedDescription])}
                            }
                        }
                    }
                    blocks+=1
                } catch {errors.append(["name":item.name,"section":s.offset,"error":error.localizedDescription])}
            }
            members+=1
        }
        let output:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"members":members,"blocks":blocks,"mode_zero_links":links,"exponent_preserving_round_trips":values,"noncanonical_encodings":aliases,"exponent_counts":exponents,"errors":errors,"interpretation":"Candidate base4 integer representation: (code & 4095) << (2 * (code >> 12)). Noncanonical source exponents are preserved. Units, aggregation and rounding of newly computed quantities remain unresolved."]
        try JSONSerialization.data(withJSONObject:output,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/quantity-validation-v08.json"))
        print("Quantity audit: \(links) links, \(values) exact field round trips, \(aliases.count) noncanonical encodings, \(errors.count) errors")
        try demand(errors.isEmpty,"Unresolved quantity errors")
    }
}
