import Foundation

// Empirically validated against independent OSM junctions in six regions.
// Applicability is ED722, not an assertion about every NTG1 release or datum.
enum ED722Projection {
    static let identifier = "ED722-angular-v1"
    static let maximumLatitude = 85.0511287798066
    static func geographic(x:Double,y:Double) -> (longitude:Double,latitude:Double) {
        (x/72000,y*0.000009)
    }
    static func native(longitude:Double,latitude:Double) -> (x:Double,y:Double) {
        (longitude*72000,latitude/0.000009)
    }
    static func isValid(x:Double,y:Double) -> Bool {
        let p=geographic(x:x,y:y)
        return p.longitude.isFinite && p.latitude.isFinite && abs(p.longitude)<=180 && abs(p.latitude)<=maximumLatitude
    }
    // Unit Web Mercator square, with Y increasing northward.
    static func world(x:Double,y:Double) -> CGPoint {
        let p=geographic(x:x,y:y)
        let latitude=min(maximumLatitude,max(-maximumLatitude,p.latitude))*Double.pi/180
        return CGPoint(x:(p.longitude+180)/360,y:0.5+log(tan(Double.pi/4+latitude/2))/(2*Double.pi))
    }
    static func native(world:CGPoint) -> CGPoint {
        let longitude=world.x*360-180
        let latitude=atan(sinh((world.y-0.5)*2*Double.pi))*180/Double.pi
        let p=native(longitude:longitude,latitude:latitude)
        return CGPoint(x:p.x,y:p.y)
    }
    static func recognizes(header:[UInt8],name:String) -> Bool {
        header.count>=100 && TileBounds.header(header) != nil &&
        name.hasPrefix("ED722_") && ascii(header[28..<33]) == "ED722"
    }
}

struct TileBounds: Codable, Equatable {
    let minX: Int
    let minY: Int
    let maxX: Int
    let maxY: Int

    func contains(x: Double, y: Double) -> Bool {
        x >= Double(minX) && x <= Double(maxX) && y >= Double(minY) && y <= Double(maxY)
    }

    static func header(_ bytes: [UInt8]) -> TileBounds? {
        guard bytes.count >= 100,
              ascii(bytes[0..<16]).trimmingCharacters(in: .whitespaces) == "XAC HEADER",
              uint(bytes,20,2,big:true) == 9 else { return nil }
        let bounds = TileBounds(minX:GeometryDecoder.signed32(bytes,84), minY:GeometryDecoder.signed32(bytes,88),
                                maxX:GeometryDecoder.signed32(bytes,92), maxY:GeometryDecoder.signed32(bytes,96))
        return bounds.minX <= bounds.maxX && bounds.minY <= bounds.maxY ? bounds : nil
    }
}

struct MapPoint: Codable {
    let x: Int
    let y: Int
    let sectionOffset: Int
    let recordOffset: Int
    var gradeHint:String?
}
struct MapEdge: Codable {
    let from: Int
    let to: Int
    let recordOffset: Int
    var crossBlock = false
    var nameIDs:[Int]=[]
    var attributeWords:[Int]=[]
    var reverseRecordOffset:Int?
    var payloadReferenceOffset:Int?
    var attributeDecoding:DecodedPayload?
    var streetNames:[StreetName]=[]
    var roadTier:Int?
    var speedCategory:Int?
    var laneHint:String?
    var bit16:Bool?
    var dirTravelHint:String?
    var multiplyDigitisedHint:Bool?
    var costPrimaryIndex:Int?
    var costPrimaryValue:Int?

    mutating func attachHints() {
        guard let w=attributeDecoding?.expandedDictionaryWord else{return}
        roadTier=((w>>29)&1)*2+((w>>25)&1);speedCategory=(w>>5)&7
        laneHint=[2:"fewer lanes (~1-2, exp.)",0:"mid lanes (~2-3, exp.)",1:"more lanes (~3-4+, exp.)"][((w>>12)&1)*2+((w>>17)&1)] ?? "lanes: unclear (exp.)"
        bit16=(w>>16)&1 != 0;multiplyDigitisedHint=(w>>13)&1 != 0
        dirTravelHint=["uncertain, leans one-way (~69%, exp., Belgrade-only)","likely two-way (~45% one-way, exp., Belgrade-only)","very likely one-way (~98%, exp., Belgrade-only)","likely one-way (~87%, exp., Belgrade-only)"][((w>>10)&1)*2+((w>>16)&1)]
        costPrimaryIndex=((w>>10)&7)*64+(w&7)*8+((w>>5)&7)
    }
    var tooltip:String {
        var lines=streetNames.map(\.text)
        if lines.isEmpty {lines=["Name IDs: "+nameIDs.map(String.init).joined(separator:", ")]}
        if let roadTier {lines.append("Road tier \(roadTier)/3 (experimental)")}
        if let speedCategory {
            let labels=[">130 km/h","101–130 km/h","91–100 km/h","71–90 km/h","51–70 km/h","31–50 km/h","11–30 km/h","<11 km/h"]
            lines.append("Speed category \(speedCategory+1)/8: \(labels[speedCategory]) (experimental)")
        }
        if let laneHint {lines.append(laneHint)}
        if bit16==false {lines.append("Potential one-way (unconfirmed)")}
        if let dirTravelHint {lines.append(dirTravelHint)}
        if multiplyDigitisedHint==true {lines.append("Potential multiply digitised road (unconfirmed)")}
        if let index=costPrimaryIndex,let value=costPrimaryValue {lines.append("Cost table[\(index)] = \(value) (raw; units unknown)")}
        if let refs=attributeDecoding?.localReferences {lines.append("\(refs.count) local references · click to inspect")}
        lines.append("Link \(hex(recordOffset))"+(crossBlock ? " · cross-block":""))
        return lines.joined(separator:"\n")
    }
}
// The low 11 bits are a backward descriptor distance when bit 11 is set.
// Other bits and all following words retain their original, unresolved meaning.
enum PayloadReference {
    static func targetWord(firstWord:Int,descriptorWord:Int) throws -> Int? {
        try demand((0...65535).contains(firstWord) && descriptorWord>=10,"Invalid payload header address or word")
        guard firstWord&0x0800 != 0 else {return nil}
        let distance=firstWord&0x07ff,target=descriptorWord-distance
        try demand(distance>0 && target>=10,"Payload reference outside earlier section data")
        return target
    }
    static func encode(firstWord:Int,descriptorWord:Int,targetWord:Int) throws -> Int {
        try demand((0...65535).contains(firstWord) && firstWord&0x0800 != 0,"Payload reference header required")
        try demand(descriptorWord>=10 && targetWord>=10,"Payload descriptor outside section data")
        let distance=descriptorWord-targetWord
        try demand((1...2047).contains(distance),"Payload reference cannot reach relocated target")
        return (firstWord&0xf800)|distance
    }
}
struct MapRecord: Codable {
    let nodeIndex: Int
    let sectionOffset: Int
    let recordOffset: Int
    let coordinateWords: Int
    let words: [Int]
    var pointIndex: Int?
}
// ED722 v3 header field, validated on every source vector block. Its use in
// local routing quantities remains unresolved; geometry exports keep it explicit.
struct VectorBlockMetric: Codable {
    let sectionOffset:Int
    let minimumY:Int
    let maximumY:Int
    let latitudeMidpointY:Int
    let horizontalScaleQ15:Int
    var horizontalScale:Double {Double(horizontalScaleQ15)/32768}

    static func decode(_ payload:[UInt8],sectionOffset:Int) throws -> VectorBlockMetric {
        try demand(payload.count>=28 && uint(payload,0,2,big:true)==3,"Invalid vector metric header")
        let low=GeometryDecoder.signed32(payload,8),high=GeometryDecoder.signed32(payload,16)
        try demand(low<=high,"Unordered vector metric latitude bounds")
        return VectorBlockMetric(sectionOffset:sectionOffset,minimumY:low,maximumY:high,
                                 latitudeMidpointY:low+(high-low)/2,horizontalScaleQ15:uint(payload,2,2,big:true))
    }
    static func generateWord(minimumY:Int,maximumY:Int) throws -> Int {
        // The source establishes midpoint floor for nonnegative northern Y.
        // Do not silently extend the inverse to an unobserved hemisphere.
        try demand(minimumY>=0 && maximumY<10_000_000 && minimumY<=maximumY,"Unsupported metric latitude bounds")
        let middle=minimumY+(maximumY-minimumY)/2
        let value=Int(floor(32768*(125.0/81.0)*cos(Double(middle)*0.000009*Double.pi/180)))
        try demand((0...65535).contains(value),"Metric coefficient outside u16")
        return value
    }
    static func encode(minimumY:Int,maximumY:Int) throws -> [UInt8] {
        let word=try generateWord(minimumY:minimumY,maximumY:maximumY)
        return [UInt8(word>>8),UInt8(word&255)]
    }
}
struct DecodedMap: Codable {
    var pois:[MapPOI]=[]
    var coordinateSystem:String?
    var tileBounds: TileBounds?
    var points: [MapPoint] = []
    var edges: [MapEdge] = []
    var vectorBlockMetrics:[VectorBlockMetric] = []
    var decodedBlocks = 0
    var skippedBlocks = 0
    var skippedNodes = 0
    var declaredNodes = 0
    var declaredLinks = 0
    var notes: [String] = []
    var records: [MapRecord] = []
    var matchedLinks = 0
    var crossBlockLinks = 0
    var linksWithoutCoordinates = 0
    var nameAssociations:NameLinks?
    var unmatchedNameLinks=0
    var boundaryNodes:[BoundaryNode]=[]
    var interpretation = "Experimental node/link geometry in native database coordinates. Lines join reciprocal references within and across blocks of this tile. Link orientation describes storage, not travel direction. Curved shapes, road classes, restrictions and geographic projection are not decoded."
}
private struct NodeRecord {
    let index: Int
    let start: Int
    let end: Int
    let coordinateBytes: Int
    let point: MapPoint?
}
struct LinkField {
    let position:Int
    let word:Int
    let payload:[Int]
}
struct NodeLayout {
    let metadata:[Int]
    let links:[LinkField]
    let tail:[Int]
}
struct BoundarySlot: Codable {
    let blockID:Int
    let nodeByteOffset:Int
    var isEmpty:Bool {blockID==0 && nodeByteOffset==0}
}
struct BoundaryNode: Codable {
    let blockID:Int
    let nodeByteOffset:Int
    let recordOffset:Int
    let slots:[BoundarySlot]
}

enum GeometryDecoder {
    static func boundaryNode(_ record:MapRecord,blockID:Int) throws -> BoundaryNode? {
        let tail=try nodeLayout(record).tail
        if tail.isEmpty {return nil}
        try demand(tail.count==9 && tail[0]==0,"Unsupported boundary-node tail")
        var slots:[BoundarySlot]=[]
        for i in 0..<4 {
            let block=tail[1+i*2],word=tail[2+i*2]
            try demand((word&0x8000 != 0)==(i<3),"Boundary-slot continuation mismatch")
            let offset=word&0x7fff
            try demand((block==0 && offset==0) || (offset>=20 && offset%2==0),"Invalid boundary-node byte offset")
            slots.append(BoundarySlot(blockID:block,nodeByteOffset:offset))
        }
        return BoundaryNode(blockID:blockID,nodeByteOffset:record.recordOffset-record.sectionOffset,recordOffset:record.recordOffset,slots:slots)
    }
    static func nodeLayout(_ record:MapRecord) throws -> NodeLayout {
        let words=record.words
        try demand(words.count>=record.coordinateWords,"Truncated node coordinates")
        var metadataCount=0
        if record.coordinateWords==3 {
            try demand(words[0]&0xc000==0x8000,"Unsupported extended node metadata mode")
            let shortCount=(words[0]>>8)&15
            let optional=((words[0]>>12)&1)+((words[0]>>13)&1)
            if shortCount==15 {
                try demand(optional==0 && words.count>record.coordinateWords,"Unsupported extended metadata-count combination")
                metadataCount=1+words[record.coordinateWords]
            } else {metadataCount=shortCount+optional}
        }
        var wi=record.coordinateWords+metadataCount
        try demand(wi<=words.count,"Truncated node metadata")
        let metadata=Array(words[record.coordinateWords..<wi])
        var links:[LinkField]=[]
        while wi<words.count {
            let position=wi,word=words[wi],tag=word&0xc000
            if word==0 {return NodeLayout(metadata:metadata,links:links,tail:Array(words[wi...]))}
            wi+=1
            if tag==0xc000 {
                let start=wi
                while wi<words.count && words[wi]&0x8000 != 0 {wi+=1}
                try demand(wi<words.count,"Unterminated forward-link payload")
                wi+=1;links.append(LinkField(position:position,word:word,payload:Array(words[start..<wi])))
            } else if tag==0x4000 {links.append(LinkField(position:position,word:word,payload:[]))}
            else if tag==0x8000 {
                try demand(wi<words.count,"Truncated cross-block reverse descriptor")
                links.append(LinkField(position:position,word:word,payload:[words[wi]]));wi+=1
            } else {throw ReadError.invalid("Unexpected word in internal-link sequence")}
        }
        return NodeLayout(metadata:metadata,links:links,tail:[])
    }
    static func extendedCoordinates(_ prefix:Int,_ rawX:Int,_ rawY:Int,_ originX:Int,_ originY:Int)->(Int,Int) {
        // Low nibble: X upper bits; next nibble: Y upper bits. Both are biased by 8.
        (originX+rawX+((prefix&15)-8)*65536,
         originY+rawY+(((prefix>>4)&15)-8)*65536)
    }
    static func encodeExtendedCoordinates(x:Int,y:Int,originX:Int,originY:Int,preservingPrefix:Int) throws -> [Int] {
        let dx=x-originX,dy=y-originY
        try demand(preservingPrefix&0x8000 != 0 && preservingPrefix<=65535,"Extended-coordinate prefix required")
        try demand((-524288...524287).contains(dx) && (-524288...524287).contains(dy),"Coordinate outside signed20 range")
        let prefix=(preservingPrefix&0xff00)|(((dy>>16)+8)<<4)|((dx>>16)+8)
        return [prefix,dx&0xffff,dy&0xffff]
    }
    static func signed32(_ b: [UInt8], _ p: Int) -> Int {
        Int(Int32(bitPattern: UInt32(uint(b,p,big:true))))
    }
    // Legacy diagnostic retained for regression comparisons; production decoding uses
    // explicit upper nibbles in extendedCoordinates instead of inferring a wrap.
    static func unwrap(_ origin: Int, _ raw: Int, _ low: Int, _ high: Int) -> Int? {
        guard low<=high, high-low<65536 else {return nil}
        let k=Int(ceil(Double(low-origin-raw)/65536.0))
        let result=origin+raw+k*65536
        return result>=low && result<=high ? result : nil
    }
    static func block(_ b: [UInt8], sectionOffset: Int) throws -> DecodedMap {
        try demand(b.count>=80 && b.count<=32768 && b.count%2==0,"Unsupported vector block length")
        try demand(uint(b,0,2,big:true)==3,"Unsupported vector block version")
        let outer=(signed32(b,4),signed32(b,8),signed32(b,12),signed32(b,16))
        try demand(outer.0<=outer.2 && outer.1<=outer.3,"Invalid block bounds")
        let ox=signed32(b,20),oy=signed32(b,24)
        var result=DecodedMap();result.declaredNodes=uint(b,30,2,big:true);result.declaredLinks=uint(b,28,2,big:true)
        result.vectorBlockMetrics=[try VectorBlockMetric.decode(b,sectionOffset:sectionOffset)]
        var group=56, records:[NodeRecord]=[]
        var visited=Set<Int>()
        while group+20<=b.count {
            try demand(!visited.contains(group),"Group loop");visited.insert(group)
            let flags=uint(b,group,2,big:true),next=uint(b,group+2,2,big:true)
            try demand(flags&0xc000==0xc000,"Unrecognized group marker")
            let count=flags&0x3fff
            let box=(signed32(b,group+4),signed32(b,group+8),signed32(b,group+12),signed32(b,group+16))
            try demand(count>0 && box.0<=box.2 && box.1<=box.3 && box.0>=outer.0 && box.1>=outer.1 && box.2<=outer.2 && box.3<=outer.3,"Invalid group bounds or count")
            let start=group+20, end=next==0 ? b.count : next-20
            try demand(end>start && end<=b.count && end%2==0,"Group boundary outside vector block")
            var trailer=end-2
            if next==0 && uint(b,trailer,2,big:true)==0 {trailer-=2}
            var reversed:[NodeRecord]=[]
            for _ in 0..<count {
                try demand(trailer>=start+4,"Truncated node record")
                let index=uint(b,trailer,2,big:true),pos=index*2-20
                try demand(pos>=start && pos+4<=trailer,"Invalid node backlink")
                let first=uint(b,pos,2,big:true),second=uint(b,pos+2,2,big:true)
                let extended=first&0x8000 != 0
                try demand(!extended || pos+6<=trailer,"Truncated extended coordinate")
                var xy:(Int,Int)?
                if !extended {xy=(ox+first-16384,oy+second-32768)}
                else {xy=extendedCoordinates(first,second,uint(b,pos+4,2,big:true),ox,oy)}
                var point:MapPoint?
                if let (x,y)=xy,x>=box.0,y>=box.1,x<=box.2,y<=box.3 {
                    point=MapPoint(x:x,y:y,sectionOffset:sectionOffset,recordOffset:sectionOffset+20+pos)
                }
                reversed.append(NodeRecord(index:index,start:pos,end:trailer,coordinateBytes:extended ? 6:4,point:point))
                trailer=pos-2
            }
            try demand(trailer+2==start,"Node chain does not account for its group")
            records.append(contentsOf:reversed.reversed())
            if next==0 {group=b.count;break}
            group=end
        }
        try demand(group==b.count && records.count==result.declaredNodes,"Block node count or coverage mismatch")
        var lookup:[Int:Int]=[:], nodeByIndex:[Int:NodeRecord]=[:]
        var reversePointers:[Int:[Int]] = [:]
        for r in records {
            try demand(nodeByIndex[r.index]==nil,"Duplicate node address")
            nodeByIndex[r.index]=r
            if let point=r.point {lookup[r.index]=result.points.count;result.points.append(point)} else {result.skippedNodes+=1}
            result.records.append(MapRecord(nodeIndex:r.index,sectionOffset:sectionOffset,recordOffset:sectionOffset+20+r.start,coordinateWords:r.coordinateBytes/2,words:stride(from:r.start,to:r.end,by:2).map{uint(b,$0,2,big:true)},pointIndex:lookup[r.index]))
            for pos in stride(from:r.start+r.coordinateBytes,to:r.end,by:2) {
                let w=uint(b,pos,2,big:true)
                if w&0xc000==0x4000 {reversePointers[w&0x3fff,default:[]].append(r.index)}
            }
        }
        for r in records {
            guard let from=lookup[r.index] else{continue}
            for pos in stride(from:r.start+r.coordinateBytes,to:r.end,by:2) {
                let index=(pos+20)/2,w=uint(b,pos,2,big:true),target=w&0x3fff
                guard w&0xc000==0xc000,let to=lookup[target],from != to,
                      let owners=reversePointers[index],owners.count==1,owners[0]==target else{continue}
                // Both records independently identify this same link. One-sided candidates are omitted.
                result.edges.append(MapEdge(from:from,to:to,recordOffset:sectionOffset+20+pos))
            }
        }
        result.decodedBlocks=1
        for record in result.records {
            do {if let boundary=try boundaryNode(record,blockID:uint(b,32,2,big:true)) {result.boundaryNodes.append(boundary)}}
            catch {result.notes.append("Node \(hex(record.recordOffset)): \(error.localizedDescription)")}
        }
        return result
    }
    // Resolve reverse descriptors globally within the tile. A reverse descriptor identifies
    // the forward word's block and address; the forward word must independently identify its node.
    static func topology(_ map: inout DecodedMap, sectionOffsets: [Int]) {
        struct Address: Hashable {let block:Int;let word:Int}
        struct Word {let owner:Int;let value:Int;let position:Int}
        let ordinal=Dictionary(uniqueKeysWithValues:sectionOffsets.enumerated().map{($0.element,$0.offset)})
        var table:[Address:Word]=[:]
        var forwardPayloads:[Address:[Int]]=[:]
        for (ri,r) in map.records.enumerated() {
            guard let block=ordinal[r.sectionOffset] else{continue}
            let base=(r.recordOffset-r.sectionOffset)/2
            do {
                for field in try nodeLayout(r).links {
                    let address=Address(block:block,word:base+field.position)
                    table[address]=Word(owner:ri,value:field.word,position:field.position)
                    if field.word&0xc000==0xc000 {forwardPayloads[address]=field.payload}
                }
            } catch {map.notes.append("Node \(hex(r.recordOffset)): \(error.localizedDescription)")}
        }
        var candidates:[Address:Set<Int>]=[:]
        var reverseAddresses:[Address:[Address]]=[:]
        for (address,word) in table {
            let r=map.records[word.owner],tag=word.value&0xc000
            var other=address.block
            if tag==0x8000 {
                guard word.position+1<r.words.count else{continue}
                other=r.words[word.position+1]
                guard other<sectionOffsets.count && other != address.block else{continue}
            } else if tag != 0x4000 {continue}
            let forward=Address(block:other,word:word.value&0x3fff)
            guard let target=table[forward],target.value==(0xc000|r.nodeIndex) else{continue}
            candidates[forward,default:[]].insert(word.owner)
            reverseAddresses[forward,default:[]].append(address)
        }
        map.edges=[];map.matchedLinks=0;map.crossBlockLinks=0;map.linksWithoutCoordinates=0
        for address in candidates.keys.sorted(by:{$0.block == $1.block ? $0.word<$1.word : $0.block<$1.block}) {
            let owners=candidates[address]!
            guard owners.count==1,let targetOwner=owners.first,let source=table[address] else{continue}
            let sourceRecord=map.records[source.owner],targetRecord=map.records[targetOwner]
            map.matchedLinks+=1
            guard let from=sourceRecord.pointIndex,let to=targetRecord.pointIndex else{map.linksWithoutCoordinates+=1;continue}
            let cross=sourceRecord.sectionOffset != targetRecord.sectionOffset
            if cross {map.crossBlockLinks+=1}
            let reverse=reverseAddresses[address]!.first{table[$0]!.owner==targetOwner}!
            let payload=forwardPayloads[address]!
            var referenceOffset:Int?
            do {
                if let target=try PayloadReference.targetWord(firstWord:payload[0],descriptorWord:address.word) {
                    try demand(forwardPayloads[Address(block:address.block,word:target)] != nil,"Payload reference does not address a forward descriptor")
                    referenceOffset=sectionOffsets[address.block]+target*2
                }
            } catch {map.notes.append("Payload at \(hex(sectionOffsets[address.block]+address.word*2)): \(error.localizedDescription)")}
            map.edges.append(MapEdge(from:from,to:to,recordOffset:sectionOffsets[address.block]+address.word*2,crossBlock:cross,attributeWords:payload,reverseRecordOffset:sectionOffsets[reverse.block]+reverse.word*2,payloadReferenceOffset:referenceOffset))
        }
        if map.matchedLinks != map.declaredLinks {map.notes.append("Topology coverage: \(map.matchedLinks) reciprocal links matched out of \(map.declaredLinks) links declared by the decoded blocks.")}
    }
    static func decode(_ disc: Disc, _ item: Item) throws -> DecodedMap {
        let inspection=try disc.inspect(item)
        var output=DecodedMap()
        guard disc.contentIsVerified || disc.knownMap else {
            output.notes=["Geometry requires a fully verified ISO."]
            return output
        }
        if item.size >= 100 && disc.missing(item.offset,100) == 0 {
            let header=try disc.read(item.offset,100)
            output.tileBounds = TileBounds.header(header)
            if ED722Projection.recognizes(header:header,name:item.name) {
                output.coordinateSystem=ED722Projection.identifier
                output.interpretation="Native ED722 integer coordinates; longitude = x / 72000, latitude = y * 0.000009, empirically checked against OSM in six regions. Datum metadata is not decoded. Lines join decoded nodes; curves, travel permissions and routing remain incomplete."
            }
        }
        for section in inspection.sections where section.name=="VEKTORBLOCK" {
            if section.missing>0 {output.skippedBlocks+=1;output.notes.append("\(hex(section.offset)): unresolved vector block omitted");continue}
            do {
                let part=try block(disc.read(item.offset+section.offset+20,section.size-20),sectionOffset:section.offset)
                let base=output.points.count
                output.points.append(contentsOf:part.points)
                output.vectorBlockMetrics.append(contentsOf:part.vectorBlockMetrics)
                output.edges.append(contentsOf:part.edges.map {MapEdge(from:$0.from+base,to:$0.to+base,recordOffset:$0.recordOffset)})
                output.records.append(contentsOf:part.records.map {record in var copy=record;if let p=copy.pointIndex{copy.pointIndex=p+base};return copy})
                output.boundaryNodes.append(contentsOf:part.boundaryNodes);output.notes.append(contentsOf:part.notes)
                output.decodedBlocks+=1;output.declaredNodes+=part.declaredNodes;output.declaredLinks+=part.declaredLinks;output.skippedNodes+=part.skippedNodes
            } catch {output.skippedBlocks+=1;output.notes.append("\(hex(section.offset)): \(error.localizedDescription)")}
        }
        if inspection.consumed<item.size {output.notes.append(inspection.explanation)}
        topology(&output,sectionOffsets:inspection.sections.filter{$0.name=="VEKTORBLOCK"}.map(\.offset))
        do {AttributeDecoder.attach(&output,dictionary:try AttributeDictionary.decode(disc).words,detailedBlockOffsets:item.name.hasSuffix("_1.xac") ? inspection.sections.filter{$0.name=="VEKTORBLOCK"}.map(\.offset):nil)}
        catch {output.notes.append("Attribute dictionary: \(error.localizedDescription)")}
        for i in output.edges.indices {output.edges[i].attachHints()}
        for record in output.records {
            if record.coordinateWords==3,let point=record.pointIndex,let metadata=try? nodeLayout(record).metadata,let word=metadata.first {
                output.points[point].gradeHint=word>>8==0x11 ? "elevated":(word>>8==0x0f ? "depressed":nil)
            }
        }
        if let names=inspection.sections.first(where:{$0.name=="ZE-NAMEN" && $0.missing==0}) {
            do {
                let links=try NameDecoder.associations(disc.read(item.offset+names.offset+20,names.size-20),sectionOffset:names.offset,vectorOffsets:inspection.sections.filter{$0.name=="VEKTORBLOCK"}.map(\.offset))
                output.nameAssociations=links
                let byOffset=Dictionary(grouping:links.links,by:{$0.linkOffset})
                for i in output.edges.indices {output.edges[i].nameIDs=Array(Set((byOffset[output.edges[i].recordOffset] ?? []).map(\.nameID))).sorted()}
                do {
                    let texts=try NameDecoder.decodeAll(disc.read(item.offset+names.offset+20,names.size-20))
                    for i in output.edges.indices {output.edges[i].streetNames=output.edges[i].nameIDs.map{texts[$0]}}
                } catch {output.notes.append("Street names: \(error.localizedDescription)")}
                let drawn=Set(output.edges.map(\.recordOffset))
                output.unmatchedNameLinks=links.links.filter{!drawn.contains($0.linkOffset)}.count
                if output.unmatchedNameLinks>0 {output.notes.append("\(output.unmatchedNameLinks) name associations refer to links without accepted visible geometry.")}
            } catch {output.notes.append("Street associations: \(error.localizedDescription)")}
        }
        if let section=inspection.sections.first(where:{$0.name=="LOCAL POIS" && $0.missing==0}) {
            do {
                output.pois=try POIDecoder.decode(disc.read(item.offset+section.offset+20,section.size-20))
                let offsets=inspection.sections.filter{$0.name=="VEKTORBLOCK"}.map(\.offset)
                let poiLinkOffsets=Set(output.edges.map(\.recordOffset))
                for i in output.pois.indices {
                    if let block=output.pois[i].linkBlock,offsets.indices.contains(block) {
                        let target=offsets[block]+output.pois[i].linkOffset
                        if poiLinkOffsets.contains(target) {output.pois[i].linkRecordOffset=target}
                    }
                }
            } catch {output.notes.append("Local POIs: \(error.localizedDescription)")}
        }
        if output.decodedBlocks==0 {output.notes.append("No intact, supported version-3 vector block was decoded in this file.")}
        return output
    }
}
