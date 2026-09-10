import Foundation

@main struct PayloadAudit {
    static func main() throws {
        let args=CommandLine.arguments
        guard args.count==4 else {fatalError("Usage: payload-audit ISO MAP OUTPUT")}
        let disc=try Disc(url:URL(fileURLWithPath:args[1]),mapURL:URL(fileURLWithPath:args[2]))
        try demand(disc.knownMap,"Payload audit requires a readable recovery map")
        var blocks=0,links=0,references=0,chained=0,tiles=0,errors:[[String:Any]]=[],examples:[[String:Any]]=[]
        var modes:[String:Int]=[:],directIDs:[String:Int]=[:],targetModes:[String:Int]=[:]
        for item in disc.members where item.kind=="xac" || item.kind=="b" {
            for section in try disc.inspect(item).sections where section.name=="VEKTORBLOCK" && section.missing==0 {
                do {
                    let map=try GeometryDecoder.block(disc.read(item.offset+section.offset+20,section.size-20),sectionOffset:section.offset)
                    var fields:[Int:[Int]]=[:]
                    for record in map.records {
                        for link in try GeometryDecoder.nodeLayout(record).links where link.word&0xc000==0xc000 {
                            fields[record.nodeIndex+link.position]=link.payload
                        }
                    }
                    try demand(fields.count==map.declaredLinks,"Forward count mismatch")
                    blocks+=1;links+=fields.count
                    for at in fields.keys.sorted() {
                        let payload=fields[at]!,first=payload[0]
                        modes[String(format:"%X",first>>11),default:0]+=1
                        if first&0x0800==0 {directIDs[String(first&0x7ff),default:0]+=1;continue}
                        references+=1
                        let distance=first&0x7ff,target=at-distance
                        guard distance>0,let prior=fields[target] else {
                            errors.append(["name":item.name,"section":section.offset,"word":at,"first":first,"target_word":target,"error":"Back-reference does not address earlier forward descriptor"]);continue
                        }
                        targetModes[String(format:"%X",prior[0]>>11),default:0]+=1
                        if prior[0]&0x0800 != 0 {chained+=1}
                        if examples.count<20 {examples.append(["name":item.name,"section":section.offset,"descriptor_word":at,"payload":payload,"target_word":target,"target_payload":prior])}
                    }
                } catch {errors.append(["name":item.name,"section":section.offset,"error":error.localizedDescription])}
            }
            tiles+=1
            if tiles%1000==0 {print("Payload audit: \(tiles) members");fflush(stdout)}
        }
        let output:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"members":tiles,"blocks":blocks,"links":links,"references":references,"chained_references":chained,"first_word_modes":modes,"direct_ids":directIDs,"target_modes":targetModes,"errors":errors,"examples":examples]
        try JSONSerialization.data(withJSONObject:output,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:args[3]))
        print("Payload audit: \(links) links, \(references) references, \(chained) chains, \(errors.count) errors")
        try demand(errors.isEmpty,"Payload audit found unresolved structural counterexamples; inspect the report")
    }
}
