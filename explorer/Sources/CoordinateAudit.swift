import Foundation

@main struct CoordinateAudit {
    static func main() throws {
        let args=CommandLine.arguments
        guard args.count==4 else {print("Usage: ntg-coordinate-audit ISO MAP OUTPUT_JSON");return}
        let disc=try Disc(url:URL(fileURLWithPath:args[1]),mapURL:URL(fileURLWithPath:args[2]))
        var rows:[[String:Any]]=[],blocks=0,points=0,omitted=0,extended=0,roundTrips=0,framedLinks=0,nodeRoundTrips=0
        var layoutErrors:[String]=[],prefixModes:[String:Int]=[:]
        var boundaryNodes=0,boundaryReferences=0
        for item in disc.members where item.kind=="xac" {
            let inspection=try disc.inspect(item)
            var count=0,accepted=0,rejected=0,ext=0,notes:[String]=[]
            for s in inspection.sections where s.name=="VEKTORBLOCK" && s.missing==0 {
                do {
                    let bytes=try disc.read(item.offset+s.offset+20,s.size-20)
                    let map=try GeometryDecoder.block(bytes,sectionOffset:s.offset)
                    boundaryNodes+=map.boundaryNodes.count
                    boundaryReferences+=map.boundaryNodes.reduce(0){$0+$1.slots.filter{!$0.isEmpty}.count}
                    layoutErrors.append(contentsOf:map.notes.map{"\(item.name) "+$0})
                    do {
                        var forwardCount=0
                        for record in map.records {
                            let layout=try GeometryDecoder.nodeLayout(record)
                            var rebuilt=Array(record.words.prefix(record.coordinateWords))+layout.metadata
                            for link in layout.links {rebuilt.append(link.word);rebuilt.append(contentsOf:link.payload);if link.word&0xc000==0xc000{forwardCount+=1}}
                            rebuilt.append(contentsOf:layout.tail)
                            try demand(rebuilt==record.words,"Node layout round-trip mismatch")
                            nodeRoundTrips+=1
                            if record.coordinateWords==3 {prefixModes[String(format:"%02X",record.words[0]>>8),default:0]+=1}
                        }
                        try demand(forwardCount==map.declaredLinks,"Framed forward-link count differs from block header")
                        framedLinks+=forwardCount
                    } catch {layoutErrors.append("\(item.name) \(hex(s.offset)): \(error.localizedDescription)")}
                    for record in map.records where record.coordinateWords==3 {
                        guard let index=record.pointIndex else{continue}
                        let point=map.points[index]
                        let encoded=try GeometryDecoder.encodeExtendedCoordinates(x:point.x,y:point.y,originX:GeometryDecoder.signed32(bytes,20),originY:GeometryDecoder.signed32(bytes,24),preservingPrefix:record.words[0])
                        try demand(encoded==Array(record.words.prefix(3)),"Extended-coordinate round-trip mismatch")
                        roundTrips+=1
                    }
                    count+=1;accepted+=map.points.count;rejected+=map.skippedNodes
                    ext+=map.records.filter{$0.coordinateWords==3}.count
                } catch {notes.append("\(hex(s.offset)): \(error.localizedDescription)")}
            }
            blocks+=count;points+=accepted;omitted+=rejected;extended+=ext
            rows.append(["name":item.name,"blocks":count,"accepted_nodes":accepted,"omitted_nodes":rejected,"extended_nodes":ext,"notes":notes])
            if rows.count%1000==0 {print("Coordinate audit: \(rows.count) tiles");fflush(stdout)}
        }
        let output:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"blocks":blocks,"accepted_nodes":points,"omitted_nodes":omitted,"extended_nodes":extended,"round_trips":roundTrips,"framed_links":framedLinks,"node_round_trips":nodeRoundTrips,"boundary_nodes":boundaryNodes,"boundary_references":boundaryReferences,"layout_errors":layoutErrors,"prefix_modes":prefixModes,"tiles":rows,"interpretation":"Explicit biased X/Y upper nibbles plus low16 words; every accepted point independently checked against stored group bounds. Extended coordinates re-encoded unchanged. Node metadata lengths and descriptor/payload boundaries independently framed and reassembled with opaque fields preserved."]
        try JSONSerialization.data(withJSONObject:output,options:[.prettyPrinted,.sortedKeys]).write(to:URL(fileURLWithPath:args[3]))
        print("Coordinate audit: \(blocks) blocks, \(points) accepted nodes, \(extended) extended nodes, \(omitted) rejected.")
    }
}
