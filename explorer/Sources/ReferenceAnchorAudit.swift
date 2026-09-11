import Foundation
@main struct ReferenceAnchorAudit {
    static func main() throws {
        let disc=try Disc(url:URL(fileURLWithPath:"ntg1.iso"),mapURL:URL(fileURLWithPath:"ntg1.map"))
        var summaries:[[String:Any]]=[],proof:[[String:Any]]=[]
        let dictionary=try AttributeDictionary.decode(disc)
        var directories:[String:[SmartIndexEntry]]=[:]
        for item in disc.members where item.kind=="v" || item.kind=="b" {directories[item.name]=try SmartIndexDecoder.decode(disc,item)}
        for name in ["ED722_CZ00_1.xac","ED722_FRDX_1.xac","ED722_UK00_1.xac","ED722_DE28_1.xac","ED722_GR0V_1.xac"] {
            guard let item=disc.members.first(where:{$0.name==name}) else {continue}
            try demand(disc.missing(item.offset,100)==0,"Unresolved tile header")
            let tile=uint(try disc.read(item.offset,100),76,2,big:true)
            guard let sidecar=disc.members.first(where:{$0.name.hasSuffix("_3.v") && directories[$0.name]!.contains{$0.tileID==tile && $0.payloadSize>0}}),
                  let ve=directories[sidecar.name]!.first(where:{$0.tileID==tile}),
                  let container=disc.members.first(where:{$0.name==String(sidecar.name.dropLast())+"b"}),
                  let be=directories[container.name]!.first(where:{$0.tileID==tile}) else {continue}
            try demand(disc.missing(sidecar.offset+ve.payloadOffset,ve.payloadSize)==0 && disc.missing(container.offset+be.payloadOffset,be.payloadSize)==0,"Unresolved paired reference/vector data")
            let refs=try LayerReferences.parse(disc.read(sidecar.offset+ve.payloadOffset+20,ve.payloadSize-20))
            var high=try GeometryDecoder.block(disc.read(container.offset+be.payloadOffset+20,be.payloadSize-20),sectionOffset:0)
            GeometryDecoder.topology(&high,sectionOffsets:[0]);AttributeDecoder.attach(&high,dictionary:dictionary.words)
            let low=try GeometryDecoder.decode(disc,item)
            let lowSections=try disc.inspect(item).sections.filter{$0.name=="VEKTORBLOCK"}
            let lowEdges=Dictionary(uniqueKeysWithValues:low.edges.map{($0.recordOffset,$0)})
            let highEdges=Dictionary(uniqueKeysWithValues:high.edges.map{($0.recordOffset,$0)})
            let starts=refs.commands.indices.filter{refs.commands[$0].startsPath},offsets=refs.index.flatMap(\.descriptorOffsets)
            var matched=0,reversed=0,unresolved=0,mismatched=0,zeroPairs=0,zeroPairMatches=0,singles=0,singleMatches=0
            func endpoints(_ c:ReferenceCommand)->(MapPoint,MapPoint)? {
                guard let word=c.absoluteWord,let block=c.blockOrdinal,block<lowSections.count,let index=c.descriptorWord,
                      let edge=lowEdges[lowSections[block].offset+index*2] else{return nil}
                return word&0x8000 != 0 ? (low.points[edge.from],low.points[edge.to]):(low.points[edge.to],low.points[edge.from])
            }
            func same(_ a:MapPoint,_ b:MapPoint)->Bool {a.x==b.x && a.y==b.y}
            for (i,start) in starts.enumerated() {
                let command=refs.commands[start],end=i+1<starts.count ? starts[i+1]:refs.commands.count
                guard let edge=highEdges[offsets[i]],let pair=endpoints(command) else {unresolved+=1;continue}
                let hp=high.points[edge.from],hq=high.points[edge.to]
                if same(pair.0,hp){matched+=1}else if same(pair.0,hq){reversed+=1}else{mismatched+=1}
                if end-start==1 && command.opcode==0 {singles+=1;if same(pair.0,hp) && same(pair.1,hq){singleMatches+=1}}
                for j in start..<max(start,end-1) where refs.commands[j].opcode==0 && refs.commands[j+1].absoluteWord != nil {
                    guard let a=endpoints(refs.commands[j]),let b=endpoints(refs.commands[j+1]) else{continue}
                    zeroPairs+=1;if same(a.1,b.0){zeroPairMatches+=1}
                }
                if name=="ED722_CZ00_1.xac" {
                    let e=JSONEncoder()
                    proof.append(["high_descriptor_byte":offsets[i],"stream_offset":command.streamByteOffset,"commands":try JSONSerialization.jsonObject(with:e.encode(Array(refs.commands[start..<end]))),"higher_start":[hp.x,hp.y],"higher_end":[hq.x,hq.y],"first_anchor_start":[pair.0.x,pair.0.y],"first_anchor_end":[pair.1.x,pair.1.y]])
                }
            }
            summaries.append(["lower_member":name,"reference_member":sidecar.name,"reference_section":ve.payloadOffset,"higher_member":container.name,"higher_section":be.payloadOffset,"paths":starts.count,"start_matches":matched,"opposite_end_matches":reversed,"mismatches":mismatched,"unresolved":unresolved,"single_zero_command_paths":singles,"single_zero_command_matches":singleMatches,"consecutive_after_zero_opcode":zeroPairs,"consecutive_after_zero_matches":zeroPairMatches])
        }
        let output:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"samples":summaries,"cz00_paths":proof,"interpretation":"Absolute reference addresses and orientation are checked against exact native node coordinates. Nonzero absolute opcodes and compact commands are not expanded into complete paths."]
        try JSONSerialization.data(withJSONObject:output,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/reference-anchor-validation-v09.json"))
        print("Reference anchor audit: \(summaries)")
    }
}
