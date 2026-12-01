import Foundation

@main struct Tests {
    static func main() throws {
        var header=[UInt8](repeating:0,count:100)
        for (i,byte) in "XAC HEADER      ".utf8.enumerated() {header[i]=byte}
        header[21]=9
        func headerInt(_ offset:Int,_ value:Int32) {
            let word=UInt32(bitPattern:value)
            for i in 0..<4 {header[offset+i]=UInt8((word >> (8*(3-i))) & 255)}
        }
        headerInt(84,-100);headerInt(88,-200);headerInt(92,100);headerInt(96,200)
        let bounds=TileBounds.header(header)
        try demand(bounds == TileBounds(minX:-100,minY:-200,maxX:100,maxY:200),"Signed tile-header extents")
        try demand(bounds!.contains(x:-100,y:200) && !bounds!.contains(x:101,y:0),"Tile boundary hit testing includes edges, excludes exterior")
        try demand(TileBounds.header(Array(header.prefix(99))) == nil,"Truncated tile extent header")
        headerInt(92,-101)
        try demand(TileBounds.header(header) == nil,"Inverted tile extent rejected")
        var directory=TileDirectory()
        directory.memberTiles=["main_1.xac":1]
        directory.neighbors=[1:[2],2:[3],3:[1]]
        directory.tileMembers=[1:["main_1.xac","main_2.xac"],2:["neighbor_2.xac","neighbor_1.xac"],3:["nested_1.xac"]]
        try demand(directory.directMembers(for:"main_1.xac")==["neighbor_1.xac","neighbor_2.xac"],"Only outgoing direct neighbors, both levels, no same-tile sibling or recursion")
        try demand(directory.directMembers(for:"unknown.xac").isEmpty,"Unknown tile has no inferred neighbors")
        let dir=FileManager.default.temporaryDirectory.appendingPathComponent("ntg-tests-"+UUID().uuidString)
        try FileManager.default.createDirectory(at:dir,withIntermediateDirectories:true)
        var b=[UInt8](repeating:0,count:64*2048)
        func put(_ offset:Int,_ value:Int,_ len:Int=4,_ big:Bool=false) {
            for i in 0..<len {b[offset+i]=UInt8((value >> (8*(big ? len-i-1 : i)))&255)}
        }
        func text(_ offset:Int,_ s:String) {for (i,v) in s.utf8.enumerated(){b[offset+i]=v}}
        let pvd=16*2048
        b[pvd]=1;text(pvd+1,"CD001");b[pvd+6]=1;put(pvd+80,64);put(pvd+128,2048,2)
        put(pvd+158,20);put(pvd+166,2048)
        b[17*2048]=255;text(17*2048+1,"CD001");b[17*2048+6]=1
        let root=20*2048;let name="TEST.DB";let start=21*2048
        b[root]=40;put(root+2,21);put(root+6,21,4,true);put(root+10,4096);put(root+14,4096,4,true);b[root+32]=7;text(root+33,name)
        put(start,544);put(start+12,1);put(start+16,36);text(start+20,"FLDB")
        put(start+544,2048);put(start+548,64);text(start+552,"TEST.xac");put(start+576,0x12345678)
        let payload=start+2048
        text(payload,"XAC HEADER      ");put(payload+16,44,4,true);put(payload+20,9,2,true);text(payload+24,"SAMPLE CONTENT")
        let iso=dir.appendingPathComponent("test.iso"),map=dir.appendingPathComponent("test.map")
        try Data(b).write(to:iso)
        try "0x0 0x20000 +\n".write(to:map,atomically:true,encoding:.utf8)
        var d=try Disc(url:iso,requireFullIntegrity:false)
        try fails("unsigned ISO rejected in strict mode"){_ = try Disc(url:iso)}
        try demand(d.members.count==1 && d.containers.count==1,"Fixture inventory")
        let item=d.members[0];try demand(item.offset==payload && item.size==64 && item.name=="TEST.xac","FLDB offsets")
        let s=try d.inspect(item);try demand(s.consumed==64 && s.sections.count==1 && s.sections[0].versionWord==9,"Big-endian section framing")
        let export=dir.appendingPathComponent("export.bin");try d.extract(item,to:export)
        try demand(try Data(contentsOf:export)==Data(b[payload..<payload+64]),"Exact extraction")
        func fails(_ name:String,_ block:() throws -> Void) throws {
            do {try block()}catch {return};throw ReadError.invalid("Did not reject: "+name)
        }
        try fails("overwrite input"){try d.extract(item,to:iso)}
        try fails("overwrite output"){try d.extract(item,to:export)}
        try fails("out of bounds"){_ = try d.read(d.size,1)}
        try "0x0 0x10000 +\n".write(to:map,atomically:true,encoding:.utf8)
        try fails("map extent mismatch"){_ = try Disc(url:iso,requireFullIntegrity:false)}
        let damagedStart=payload+32
        try "0 \(damagedStart) +\n\(damagedStart) 8 -\n\(damagedStart+8) \(b.count-damagedStart-8) +\n".write(to:map,atomically:true,encoding:.utf8)
        d=try Disc(url:iso,requireFullIntegrity:false)
        try demand(d.members[0].missing==8 && (try d.inspect(d.members[0])).sections[0].missing==8,"Damage propagation")
        try "0 \(payload) +\n\(payload) 8 -\n\(payload+8) \(b.count-payload-8) +\n".write(to:map,atomically:true,encoding:.utf8)
        d=try Disc(url:iso,requireFullIntegrity:false)
        try demand((try d.inspect(d.members[0])).sections.isEmpty,"Unresolved section header must not decode")
        try "0 \(start+544) +\n\(start+544) 8 -\n\(start+552) \(b.count-start-552) +\n".write(to:map,atomically:true,encoding:.utf8)
        try fails("unresolved archive directory"){_ = try Disc(url:iso,requireFullIntegrity:false)}
        try "0 \(b.count) +\n".write(to:map,atomically:true,encoding:.utf8)
        put(start+548,Int(UInt32.max));try Data(b).write(to:iso)
        try fails("member outside container"){_ = try Disc(url:iso,requireFullIntegrity:false)}
        var vector=[UInt8](repeating:0,count:96)
        func vput(_ offset:Int,_ value:Int,_ len:Int=2) {
            for i in 0..<len {vector[offset+i]=UInt8((value >> (8*(len-i-1)))&255)}
        }
        vput(0,3);vput(12,1000,4);vput(16,1000,4);vput(20,100,4);vput(24,100,4)
        vput(28,1);vput(30,2);vput(56,0xc002)
        vput(60,100,4);vput(64,100,4);vput(68,120,4);vput(72,132,4)
        vput(76,0x4000);vput(78,0x8000);vput(80,0xc035);vput(82,48);vput(84,48)
        vput(86,0x4014);vput(88,0x8020);vput(90,0x4032);vput(92,53)
        let g=try GeometryDecoder.block(vector,sectionOffset:200)
        try demand(g.points.count==2 && g.edges.count==1 && g.points[1].x==120 && g.points[1].y==132,"Node coordinates and reciprocal links")
        try demand(g.points[0].recordOffset==296 && g.edges[0].recordOffset==300,"Geometry source provenance")
        var topology=DecodedMap()
        topology.points=g.points;topology.declaredLinks=1
        topology.records=[
            MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:2,words:[0,0,0xc035,0x0161],pointIndex:0),
            MapRecord(nodeIndex:53,sectionOffset:1000,recordOffset:1106,coordinateWords:2,words:[0,0,0x8032,0],pointIndex:1)
        ]
        GeometryDecoder.topology(&topology,sectionOffsets:[0,1000])
        try demand(topology.matchedLinks==1 && topology.edges.count==1 && topology.crossBlockLinks==1 && topology.edges[0].recordOffset==100,"Cross-block ordinal and reciprocal address")
        GeometryDecoder.topology(&topology,sectionOffsets:[0,500,1000])
        try demand(topology.matchedLinks==1,"Omitted intervening block preserves ordinal")
        topology.records[1].pointIndex=nil
        GeometryDecoder.topology(&topology,sectionOffsets:[0,1000])
        try demand(topology.matchedLinks==1 && topology.edges.isEmpty && topology.linksWithoutCoordinates==1,"Structural link retained without coordinate")
        topology.records.removeFirst()
        GeometryDecoder.topology(&topology,sectionOffsets:[0,1000])
        try demand(topology.matchedLinks==0,"Missing forward block cannot invent a link")
        var collision=DecodedMap();collision.points=g.points;collision.declaredLinks=2
        collision.records=[
            MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:2,words:[0,0,0xc035,0x0161],pointIndex:0),
            MapRecord(nodeIndex:53,sectionOffset:0,recordOffset:106,coordinateWords:2,words:[0,0,0x4032],pointIndex:1),
            MapRecord(nodeIndex:53,sectionOffset:1000,recordOffset:1106,coordinateWords:2,words:[0,0,0xc03c,0x9168,0x8032,0],pointIndex:0),
            MapRecord(nodeIndex:60,sectionOffset:1000,recordOffset:1120,coordinateWords:2,words:[0,0,0x4037],pointIndex:1)
        ]
        GeometryDecoder.topology(&collision,sectionOffsets:[0,1000])
        try demand(collision.matchedLinks==2 && collision.edges[1].attributeWords==[0x9168,0x8032,0],"Continuation payload must not impersonate a cross-block reverse descriptor")
        try demand(collision.edges[0].reverseRecordOffset==110,"Reverse descriptor provenance")
        var prefixed=DecodedMap();prefixed.points=g.points;prefixed.declaredLinks=1
        prefixed.records=[
            MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:3,words:[0x8478,0,0,0xfe05,0x8301,0xfe05,0x8310,0xc050,0x0161],pointIndex:0),
            MapRecord(nodeIndex:80,sectionOffset:0,recordOffset:160,coordinateWords:2,words:[0,0,0x4037,0,0xc030,0x0161],pointIndex:1)
        ]
        GeometryDecoder.topology(&prefixed,sectionOffsets:[0])
        try demand(prefixed.matchedLinks==1 && prefixed.edges[0].recordOffset==110,"Opaque node prefix and zero boundary must not become link descriptors")
        let layout=try GeometryDecoder.nodeLayout(prefixed.records[0])
        try demand(layout.metadata==[0xfe05,0x8301,0xfe05,0x8310] && layout.links.count==1 && layout.links[0].position==7,"Explicit node prefix length locates descriptor independently of reciprocals")
        let mode=MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:3,words:[0x9178,0,0,0x20ff,0x0f00,0xc050,0x0161],pointIndex:0)
        try demand((try GeometryDecoder.nodeLayout(mode)).metadata.count==2,"Node prefix combines count nibble and optional metadata word")
        let optionalMode=MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:3,words:[0xb088,0,0,0x995c,0x1100,0x4032],pointIndex:0)
        try demand((try GeometryDecoder.nodeLayout(optionalMode)).metadata==[0x995c,0x1100],"Both optional metadata flags contribute one word")
        let longMode=MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:3,words:[0x8f88,0,0,15]+Array(repeating:0x1525,count:15)+[0x4032],pointIndex:0)
        try demand((try GeometryDecoder.nodeLayout(longMode)).links[0].position==19,"Count nibble 15 uses explicit following word")
        let boundaryRecord=MapRecord(nodeIndex:48,sectionOffset:200,recordOffset:296,coordinateWords:2,words:[0,0,0,0x8a57,0x9444,0x8a6a,0xa0f6,0,0x8000,0,0],pointIndex:0)
        let boundary=try GeometryDecoder.boundaryNode(boundaryRecord,blockID:0xfcd5)!
        try demand(boundary.nodeByteOffset==96 && boundary.slots[0].nodeByteOffset==0x1444 && boundary.slots[2].isEmpty,"Boundary references use byte offsets and preserve empty slots")
        var names=[UInt8](repeating:0,count:2600)
        func nput(_ p:Int,_ v:Int,_ length:Int=4) {for i in 0..<length {names[p+i]=UInt8((v>>(8*(length-i-1)))&255)}}
        nput(0,2,2);nput(4,1);nput(8,84);nput(12,12);nput(16,1)
        nput(20,96);nput(24,2)
        nput(28,250);nput(32,100);nput(36,2500);nput(44,2600);nput(48,1)
        names[2580]=6
        names[64]=65;names[80]=66;names[81]=2
        let nameSection=Section(name:"ZE-NAMEN",offset:100,size:2620,versionWord:2,missing:0)
        let nameTable=try NameDecoder.table(names,section:nameSection)
        try demand(nameTable.entries.count==252 && nameTable.entries[1].value=="B" && nameTable.entries[2].value=="B<02>" && nameTable.entries[2].offset==200,"Full name, dictionary framing, controls and provenance")
        nput(72,20)
        try fails("name anchor outside encoded data"){_ = try NameDecoder.table(names,section:nameSection)}
        var assoc=[UInt8](repeating:0,count:96)
        func aput(_ p:Int,_ v:Int,_ length:Int=4) {for i in 0..<length {assoc[p+i]=UInt8((v>>(8*(length-i-1)))&255)}}
        aput(0,2,2);aput(16,3);aput(52,1);aput(56,1);aput(60,88);aput(64,20)
        aput(68,1,2);aput(72,4);aput(76,0x8002,2);aput(78,100,2)
        for i in 80..<88 {assoc[i]=255}
        let links=try NameDecoder.associations(assoc,sectionOffset:2000,vectorOffsets:[0,1000])
        try demand(links.links.count==1 && links.links[0].nameID==2 && links.links[0].linkOffset==1100 && links.links[0].sourceOffset==2098,"Name/link address and provenance")
        aput(78,101,2)
        try fails("unaligned name link"){_ = try NameDecoder.associations(assoc,sectionOffset:0,vectorOffsets:[0,1000])}
        let neighbors=try TileDirectory.parse([0,1,0,0,0,0,0,1,255,255,0,1,255,255,255,255])
        try demand(neighbors[0]==[1] && neighbors[1]==[],"Directed neighbor records and trailing padding")
        try fails("unknown neighbor"){_ = try TileDirectory.parse([0,1,0,0,0,0,0,2,255,255])}
        try fails("unterminated neighbors"){_ = try TileDirectory.parse([0,1,0,0,0,0])}
        // Attribute word 48 equals the first record's backlink. Reverse traversal must ignore it.
        vput(90,0x4033)
        try demand((try GeometryDecoder.block(vector,sectionOffset:0)).edges.isEmpty,"One-sided link rejected")
        vput(92,1)
        try fails("malformed backlink"){_ = try GeometryDecoder.block(vector,sectionOffset:0)}
        try demand(GeometryDecoder.unwrap(100000,28441,62000,65000)==62905,"Extended negative coordinate wrap")
        try demand(GeometryDecoder.unwrap(0,5,0,70000)==nil,"Ambiguous coordinate wrap rejected")
        let extended=GeometryDecoder.extendedCoordinates(0x8078,4202,28441,1000000,5438827)
        try demand(extended.0==1004202 && extended.1==5401732,"Explicit upper nibbles: X positive and Y negative beyond signed16")
        let wide=GeometryDecoder.extendedCoordinates(0x8087,653,3513,1280519,5894663)
        try demand(wide.0==1215636 && wide.1==5898176,"Explicit coordinate chooses correct wrap in wide group")
        let extreme=GeometryDecoder.extendedCoordinates(0x800f,65535,0,0,0)
        try demand(extreme.0==524287 && extreme.1 == -524288,"Biased upper nibbles cover signed20 range")
        let encoded=try GeometryDecoder.encodeExtendedCoordinates(x:1215636,y:5898176,originX:1280519,originY:5894663,preservingPrefix:0x9088)
        try demand(encoded==[0x9087,653,3513],"Extended-coordinate encoding preserves unknown upper prefix byte")
        try fails("coordinate encoding overflow"){_ = try GeometryDecoder.encodeExtendedCoordinates(x:524288,y:0,originX:0,originY:0,preservingPrefix:0x8000)}
        // Payload references are separate from graph-node and reciprocal addresses.
        try demand(try PayloadReference.targetWord(firstWord:0x0809,descriptorWord:0x62)==0x59,"Vatican backward payload reference uses descriptor word address")
        try demand(try PayloadReference.targetWord(firstWord:0xa84e,descriptorWord:0x107)==0xb9,"Reference preserves independent upper header bits")
        try demand(try PayloadReference.targetWord(firstWord:0x0222,descriptorWord:0x32)==nil,"Inline value is not a backward reference")
        let moved=try PayloadReference.encode(firstWord:0xa84e,descriptorWord:0x117,targetWord:0xb9)
        try demand(moved==0xa85e && (try PayloadReference.targetWord(firstWord:moved,descriptorWord:0x117))==0xb9,"Moving only referring record regenerates word distance")
        try demand(try PayloadReference.encode(firstWord:0xa84e,descriptorWord:0x117,targetWord:0xc9)==0xa84e,"Moving both records equally preserves distance")
        try demand(try PayloadReference.encode(firstWord:0x8801,descriptorWord:2057,targetWord:10)==0x8fff,"Maximum backward distance fits 11 bits")
        try fails("zero reference distance"){_ = try PayloadReference.targetWord(firstWord:0x0800,descriptorWord:100)}
        try fails("reference into section header"){_ = try PayloadReference.targetWord(firstWord:0x0860,descriptorWord:100)}
        try fails("forward relocation unsupported"){_ = try PayloadReference.encode(firstWord:0x0801,descriptorWord:100,targetWord:101)}
        try fails("distance overflow"){_ = try PayloadReference.encode(firstWord:0x0801,descriptorWord:2058,targetWord:10)}
        try fails("inline value cannot be relocated as reference"){_ = try PayloadReference.encode(firstWord:0x0222,descriptorWord:100,targetWord:50)}
        for upper in stride(from:0x0800,through:0xf800,by:0x1000) {
            for distance in 1...2047 {
                let original=upper|distance
                let target=try PayloadReference.targetWord(firstWord:original,descriptorWord:100+distance)
                try demand(target==100,"Every header mode and 11-bit distance decodes")
                try demand(try PayloadReference.encode(firstWord:original,descriptorWord:100+distance,targetWord:100)==original,"Every header mode and distance round-trips unchanged")
            }
        }
        var attributeTable=[Int](repeating:0,count:2048)
        attributeTable[0]=0x80008000;attributeTable[1]=0x610010a2
        let attributePayload=[0xe000,0x8005,0xe100,0x90a2,0x8001,0x8002,0xc003,0x8004,0x0006]
        let parts=try AttributeDecoder.split(attributePayload,dictionary:attributeTable)
        try demand(parts.expandedDictionaryWord==0x610010a2 && parts.localScalarWord==0x8005,"Dynamic high and low dictionary overrides follow local scalar")
        try demand(parts.pairWords==[0x8001,0x8002] && parts.listWords==[0xc003,0x8004] && parts.localTail==[6],"Independent pair, bit14 list continuation and local tail boundaries")
        let rebuiltAttributes=try AttributeDecoder.encodeDirect(dictionaryIndex:0,expandedWord:0x610010a2,pairValues:[1,2],listValues:[3,4],localScalar:5,localMode:2,localTailValues:[6],dictionary:attributeTable)
        try demand(rebuiltAttributes==attributePayload,"Structured encoder reconstructs both continuation layers")
        let changedAttributes=try AttributeDecoder.encodeDirect(dictionaryIndex:0,expandedWord:0x610010a3,pairValues:[1,2],listValues:[3,4,7],localScalar:9,localMode:2,localTailValues:[6],dictionary:attributeTable)
        let changedParts=try AttributeDecoder.split(changedAttributes,dictionary:attributeTable)
        try demand(changedParts.expandedDictionaryWord==0x610010a3 && changedParts.listWords.map{$0&0x3fff}==[3,4,7] && changedParts.localScalarWord==0x8009,"Controlled field and list-length mutations decode independently")
        try fails("missing dynamic word"){_ = try AttributeDecoder.split([0],dictionary:attributeTable)}
        try fails("unterminated attribute list"){_ = try AttributeDecoder.split([0x8001,0x8000,0x8000,0x4001],dictionary:attributeTable)}
        try fails("dictionary mismatch"){_ = try AttributeDecoder.encodeDirect(dictionaryIndex:1,expandedWord:0x610010a3,pairValues:[1,2],listValues:[3],localScalar:nil,localMode:0,localTailValues:[],dictionary:attributeTable)}
        var sharing=DecodedMap()
        sharing.records=[MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:2,words:[0,0,0xc060,0x9001,0x8001,0x8002,0x8003,4]),MapRecord(nodeIndex:60,sectionOffset:0,recordOffset:120,coordinateWords:2,words:[0,0,0xc030,0xc80c,1])]
        sharing.edges=[MapEdge(from:0,to:0,recordOffset:124)]
        AttributeDecoder.attach(&sharing,dictionary:attributeTable)
        let shared=sharing.edges[0].attributeDecoding
        try demand(shared?.sharedRecordOffset==100 && shared?.expandedDictionaryWord==0x610010a2 && shared?.localScalarWord==1 && shared?.localTail==[],"Reference selects shared fields without importing target's local scalar or extension")
        let costTable=CostTables(reservedWord:0x1234,primaryValues:Array(0..<512),auxiliaryValues:[0,1,2,3,4,5,6,0xffffffff])
        let costBytes=try costTable.encode(),parsedCosts=try CostTables.parse(costBytes)
        try demand(parsedCosts.primaryValues==costTable.primaryValues && parsedCosts.auxiliaryValues==costTable.auxiliaryValues && parsedCosts.reservedWord==0x1234,"Cost regions preserve unsigned32 extremes and reserved header word")
        var modifiedPrimary=parsedCosts.primaryValues;modifiedPrimary[511]=123456
        let modifiedCostBytes=try CostTables(reservedWord:parsedCosts.reservedWord,primaryValues:modifiedPrimary,auxiliaryValues:parsedCosts.auxiliaryValues).encode()
        let modifiedCosts=try CostTables.parse(modifiedCostBytes)
        try demand(modifiedCosts.primaryValues[511]==123456 && modifiedCosts.auxiliaryValues==costTable.auxiliaryValues,"Last primary entry mutation does not overwrite auxiliary region")
        var brokenCostBytes=costBytes;brokenCostBytes[15]=0
        try fails("cost region overlap"){_ = try CostTables.parse(brokenCostBytes)}
        try fails("truncated cost table"){_ = try CostTables.parse(Array(costBytes.dropLast()))}
        try fails("invalid cost cardinality"){_ = try CostTables(reservedWord:0,primaryValues:[1],auxiliaryValues:[]).encode()}
        try demand(Base4Quantity.decode(0xfff)==4095 && Base4Quantity.decode(0x1400)==4096,"Candidate quantity exponent transition")
        try demand(Base4Quantity.decode(0x1666)==6552 && Base4Quantity.encodeExact(6552)==0x1666,"Candidate suffix encoding example")
        try demand(Base4Quantity.decode(0x7fff)==67092480,"Candidate upper representable bound")
        try demand(Base4Quantity.decode(0x23ff)==16368 && Base4Quantity.encodeExact(16368)==0x1ffc && Base4Quantity.encodePreservingExponent(16368,exponent:2)==0x23ff,"Observed boundary alias preserves its source exponent")
        try fails("quantity field width"){_ = try Base4Quantity.decode(0x8000)}
        try fails("quantity cannot retain exponent"){_ = try Base4Quantity.encodePreservingExponent(16369,exponent:2)}
        try fails("quantity requires rounding"){_ = try Base4Quantity.encodeExact(4097)}
        try fails("quantity overflow"){_ = try Base4Quantity.encodeExact(67092481)}
        for code in 0...0x7fff {
            try demand(Base4Quantity.encodePreservingExponent(Base4Quantity.decode(code),exponent:code>>12)==code,"Every candidate quantity retains original exponent and mantissa")
        }
        let referenceCommands=[ReferenceCommand(streamByteOffset:0,opcode:0,absoluteWord:0xc032),ReferenceCommand(streamByteOffset:5,opcode:0x87,absoluteWord:nil),ReferenceCommand(streamByteOffset:6,opcode:2,absoluteWord:0x14040)]
        let relocatedCommand=try referenceCommands[0].relocatingAbsolute(blockOrdinal:7,descriptorWord:1234)
        try demand(relocatedCommand.blockOrdinal==7 && relocatedCommand.descriptorWord==1234 && relocatedCommand.startsPath && relocatedCommand.absoluteWord!&0x8000 != 0 && relocatedCommand.opcode==0,"Absolute relocation retains path-start and storage-orientation flags")
        try fails("compact reference relocation"){_ = try referenceCommands[1].relocatingAbsolute(blockOrdinal:7,descriptorWord:1234)}
        try fails("reference target beyond 14 bits"){_ = try referenceCommands[0].relocatingAbsolute(blockOrdinal:0,descriptorWord:0x4000)}
        let referenceIndex=try LayerReferences.makeIndex(descriptorOffsets:[100,120],commands:referenceCommands)
        let referenceBytes=try LayerReferences(reservedWord:0x1234,index:referenceIndex,commands:referenceCommands).encode()
        let referenceParsed=try LayerReferences.parse(referenceBytes)
        try demand(referenceParsed.index.flatMap(\.descriptorOffsets)==[100,120] && referenceParsed.commands.count==3 && referenceParsed.reservedWord==0x1234,"Reference index, variable-width commands and padding round-trip")
        let referenceGroups=try referenceParsed.groupedPaths()
        try demand(referenceGroups.count==2 && referenceGroups[0].compact10.map(\.opcode)==[0x87] && referenceGroups[1].absoluteRuns.count==1,"Path starts reset ordered groups")
        let orderedCommands=[ReferenceCommand(streamByteOffset:0,opcode:2,absoluteWord:0xc032),ReferenceCommand(streamByteOffset:5,opcode:0x41,absoluteWord:nil),ReferenceCommand(streamByteOffset:6,opcode:0x82,absoluteWord:nil)]
        let orderedIndex=try LayerReferences.makeIndex(descriptorOffsets:[100],commands:orderedCommands)
        let orderedGroups=try LayerReferences(reservedWord:0,index:orderedIndex,commands:orderedCommands).groupedPaths()
        try demand(orderedGroups[0].compact01.count==1 && orderedGroups[0].compact10.count==1 && orderedGroups[0].commands.map(\.opcode)==[2,0x41,0x82],"Ordered groups preserve both compact suffix classes")
        let invertedCommands=[orderedCommands[0],ReferenceCommand(streamByteOffset:5,opcode:0x82,absoluteWord:nil),ReferenceCommand(streamByteOffset:6,opcode:0x41,absoluteWord:nil)]
        try fails("compact group inversion"){_ = try LayerReferences(reservedWord:0,index:orderedIndex,commands:invertedCommands).groupedPaths()}
        let resumedAbsolute=[orderedCommands[0],orderedCommands[1],ReferenceCommand(streamByteOffset:6,opcode:0,absoluteWord:0x8034)]
        try fails("absolute run after compact suffix"){_ = try LayerReferences(reservedWord:0,index:orderedIndex,commands:resumedAbsolute).groupedPaths()}
        try fails("unknown group class"){_ = try LayerReferences(reservedWord:0,index:orderedIndex,commands:[orderedCommands[0],ReferenceCommand(streamByteOffset:5,opcode:0xc0,absoluteWord:nil)]).groupedPaths()}
        try demand(LayerReferences(reservedWord:0,index:[],commands:[]).groupedPaths().isEmpty,"Empty reference groups")
        let compactList=try ReferenceCompactDeltas.encode(values:[0,2,65],kind:2,streamOffset:9)
        try demand(compactList.map(\.opcode)==[0x80,0x82,0xbf] && compactList.map(\.streamByteOffset)==[9,10,11],"Compact cumulative values regenerate six-bit deltas and positions")
        try demand(ReferenceCompactDeltas.values(compactList,kind:2)==[0,2,65],"Compact zero-first and maximum-delta round trip")
        try demand(ReferenceCompactDeltas.encode(values:[2,4],kind:1,streamOffset:5).map(\.opcode)==[0x42,0x42],"Relocated compact values change only their corresponding deltas")
        try fails("compact repeated value"){_ = try ReferenceCompactDeltas.encode(values:[2,2],kind:1,streamOffset:0)}
        try fails("compact negative value"){_ = try ReferenceCompactDeltas.encode(values:[-1],kind:1,streamOffset:0)}
        try fails("compact unestablished escape"){_ = try ReferenceCompactDeltas.encode(values:[0,64],kind:1,streamOffset:0)}
        try fails("compact zero after first"){_ = try ReferenceCompactDeltas.values([ReferenceCommand(streamByteOffset:0,opcode:0x82,absoluteWord:nil),ReferenceCommand(streamByteOffset:1,opcode:0x80,absoluteWord:nil)],kind:2)}
        try fails("compact wrong tag"){_ = try ReferenceCompactDeltas.values(compactList,kind:1)}
        let partitionFields=try VectorBlockPartitions.encodeFields(base:192,blockSizes:[100,120,140],cutoffOrdinals:[1,1,2,3])
        try demand(stride(from:0,to:28,by:4).map{uint(partitionFields,$0,big:true)}==[3,192,360,100,100,220,360],"Vector partition fields use header-inclusive block sizes")
        let resizedPartition=try VectorBlockPartitions.encodeFields(base:256,blockSizes:[104,120,140],cutoffOrdinals:[1,1,2,3])
        try demand(stride(from:0,to:28,by:4).map{uint(resizedPartition,$0,big:true)}==[3,256,364,104,104,224,364],"Resizing and moving the region recalculates each cutoff")
        try fails("unordered vector cutoffs"){_ = try VectorBlockPartitions.encodeFields(base:192,blockSizes:[100,120],cutoffOrdinals:[1,0,1,2])}
        try fails("cutoff outside block list"){_ = try VectorBlockPartitions.encodeFields(base:192,blockSizes:[100],cutoffOrdinals:[0,1,1,2])}
        try fails("unaligned vector size"){_ = try VectorBlockPartitions.encodeFields(base:192,blockSizes:[101],cutoffOrdinals:[0,1,1,1])}
        try fails("vector span overflow"){_ = try VectorBlockPartitions.encodeFields(base:192,blockSizes:[0xfffffffc,100],cutoffOrdinals:[0,1,2,2])}
        let subfields=try VectorBlockPartitions.encodeSubcutoffFields(base:192,blockSizes:[100,120,140],cutoffOrdinals:[1,1,2,3],subcutoffOrdinals:[0,2])
        try demand(uint(subfields,0,big:true)==0 && uint(subfields,4,big:true)==220,"Subcutoffs are vector-base-relative byte boundaries")
        let resizedSubfields=try VectorBlockPartitions.encodeSubcutoffFields(base:256,blockSizes:[104,120,140],cutoffOrdinals:[1,1,2,3],subcutoffOrdinals:[1,2])
        try demand(uint(resizedSubfields,0,big:true)==104 && uint(resizedSubfields,4,big:true)==224,"Resized blocks and changed subcutoff ordinals relocate independently of base")
        try fails("subcutoff outside first band"){_ = try VectorBlockPartitions.encodeSubcutoffFields(base:192,blockSizes:[100,120,140],cutoffOrdinals:[1,1,2,3],subcutoffOrdinals:[2,2])}
        try fails("subcutoff below third band"){_ = try VectorBlockPartitions.encodeSubcutoffFields(base:192,blockSizes:[100,120,140],cutoffOrdinals:[1,1,2,3],subcutoffOrdinals:[0,0])}
        try fails("subcutoff above third band"){_ = try VectorBlockPartitions.encodeSubcutoffFields(base:192,blockSizes:[100,120,140],cutoffOrdinals:[1,1,2,3],subcutoffOrdinals:[0,3])}
        try fails("vector base overlaps subcutoff fields"){_ = try VectorBlockPartitions.encodeSubcutoffFields(base:140,blockSizes:[100],cutoffOrdinals:[1,1,1,1],subcutoffOrdinals:[0,1])}
        let emptyFields=try VectorBlockPartitions.encodeFields(base:0xffffffff,blockSizes:[],cutoffOrdinals:[0,0,0,0])
        try demand(uint(emptyFields,4,big:true)==0xffffffff && emptyFields.enumerated().allSatisfy{(4..<8).contains($0.offset) || $0.element==0},"Empty vector region uses sentinel, not a valid byte offset")
        try fails("empty region valid base"){_ = try VectorBlockPartitions.encodeFields(base:192,blockSizes:[],cutoffOrdinals:[0,0,0,0])}
        try fails("empty region nonzero cutoff"){_ = try VectorBlockPartitions.encodeFields(base:0xffffffff,blockSizes:[],cutoffOrdinals:[0,0,0,1])}
        var ph=[UInt8](repeating:0,count:192)
        for (i,c) in "XAC HEADER      ".utf8.enumerated(){ph[i]=c}
        ph[19]=172;ph[21]=9
        ph.replaceSubrange(112..<140,with:partitionFields)
        ph.replaceSubrange(164..<172,with:subfields)
        let ps=zip([192,292,412],[100,120,140]).map{Section(name:"VEKTORBLOCK",offset:$0,size:$1,versionWord:3,missing:0)}
        let parsedPartitions=try VectorBlockPartitions.parse(header:ph,blocks:ps,member:"fixture",memberSize:552)
        try demand(parsedPartitions.cutoffOrdinals==[1,1,2,3] && parsedPartitions.subcutoffOrdinals==[0,2],"Independent declared sections resolve all six cutoffs")
        var corrupted=ph;corrupted[167]=1
        try fails("subcutoff inside a block"){_ = try VectorBlockPartitions.parse(header:corrupted,blocks:ps,member:"fixture",memberSize:552)}
        corrupted=ph;corrupted[171]=0
        try fails("subcutoff outside third band after parse"){_ = try VectorBlockPartitions.parse(header:corrupted,blocks:ps,member:"fixture",memberSize:552)}
        try fails("truncated partition fields"){_ = try VectorBlockPartitions.parse(header:Array(ph.prefix(171)),blocks:ps,member:"fixture",memberSize:552)}
        try fails("vector region exceeds member"){_ = try VectorBlockPartitions.parse(header:ph,blocks:ps,member:"fixture",memberSize:551)}
        corrupted=ph;corrupted[19]=100
        try fails("fields outside declared XAC header"){_ = try VectorBlockPartitions.parse(header:corrupted,blocks:ps,member:"fixture",memberSize:552)}
        ph.replaceSubrange(112..<140,with:emptyFields);ph.replaceSubrange(164..<172,with:[UInt8](repeating:0,count:8))
        try demand(VectorBlockPartitions.parse(header:ph,blocks:[],member:"empty",memberSize:192).blockOffsets.isEmpty,"Legitimate empty member parses")
        corrupted=ph;corrupted[123]=4
        try fails("empty member with span"){_ = try VectorBlockPartitions.parse(header:corrupted,blocks:[],member:"empty",memberSize:192)}
        // Real FI01 tail: compact targets use even byte offsets plus a retained low bit.
        let localWords=[0xca90,0xd674,0xda90,0xd71d,0xca90,0xd636,0x8a90,0x56fb]
        let localRefs=try LocalLinkTail.parse(localWords,mode:1)
        try demand(localRefs.map(\.targetDescriptorByteOffset)==[22132,22300,22070,22266] && localRefs.map(\.targetLowBit)==[0,1,0,1],"Local references separate descriptor byte address from low bit")
        try demand(localRefs.map{try $0.resolve(sourceSectionOffset:38140,blockOffsets:[])}==[60272,60440,60210,60406],"FI01 local references resolve exact forward addresses")
        try demand(LocalLinkTail.encode(localRefs)==localWords,"Compact local references preserve control bits and both continuation layers")
        // Real wide form: three unassigned values precede the target and optional block.
        let wideLocalWords=[0xa700,0x9067,0xb4b1,0x869b,0xa01f,0x0002]
        let wideLocal=try LocalLinkTail.parse(wideLocalWords,mode:3)[0]
        try demand(wideLocal.prefixValues==[4199,13489,1691] && wideLocal.targetDescriptorByteOffset==8222 && wideLocal.targetLowBit==1 && wideLocal.explicitBlockOrdinal==2,"Wide values precede address and explicit block ordinal")
        try demand(wideLocal.resolve(sourceSectionOffset:0,blockOffsets:[3744,35000,66104])==74326,"Explicit target keeps physical block ordinal including any skipped blocks")
        try demand(LocalLinkTail.encode([wideLocal])==wideLocalWords,"Wide local reference exact inverse")
        try demand(wideLocal.wideSummaryWord?.sourceLinkedBits==0x1000 && wideLocal.wideSummaryWord?.unassignedBits==0x67,"Wide source-linked fields remain separate from unassigned fields")
        let changedSource=try wideLocal.replacingWideSourceBits(sourceAttributeWord:0x20000818)
        try demand(LocalLinkTail.encode([changedSource])==[0xa700,0x887f,0xb4b1,0x869b,0xa01f,2],"Updating source flags changes only five first-prefix bits, retaining quantities and target")
        try demand(changedSource.endpointSelection==nil && changedSource.resolvedTargetByteOffset==nil,"Source-summary changes discard derived contextual evidence")
        let allSummaryBits=try LocalWideSummaryWord.decode(0x7fff)
        try demand(allSummaryBits.replacingSourceBits(0).encode()==0x63e7,"Source update preserves every unassigned bit, including upper u15 bits")
        try demand(LocalWideSummaryWord.decode(0x0867).replacingSourceBits(0x20030860).encode()==0x0867,"Real CZ00 unchanged source-summary inverse")
        try fails("wide summary u15 overflow"){_ = try LocalWideSummaryWord.decode(0x8000)}
        try fails("wide summary negative"){_ = try LocalWideSummaryWord.decode(-1)}
        try fails("wide source attribute overflow"){_ = try allSummaryBits.replacingSourceBits(0x100000000)}
        try fails("overlapping wide summary masks"){_ = try LocalWideSummaryWord(sourceLinkedBits:1,unassignedBits:0).encode()}
        try fails("source bits in unassigned mask"){_ = try LocalWideSummaryWord(sourceLinkedBits:0,unassignedBits:8).encode()}
        try fails("source-summary update on short record"){_ = try localRefs[0].replacingWideSourceBits(sourceAttributeWord:0)}
        let movedLocal=try wideLocal.relocating(targetDescriptorByteOffset:8226,explicitBlockOrdinal:3)
        try demand(LocalLinkTail.encode([movedLocal])==[0xa700,0x9067,0xb4b1,0x869b,0xa023,3],"Moving a wide target changes only address and explicit block")
        let implicitLocal=try wideLocal.relocating(targetDescriptorByteOffset:8226,explicitBlockOrdinal:nil)
        try demand(LocalLinkTail.encode([implicitLocal])==[0x8700,0x9067,0xb4b1,0x869b,0x2023],"Removing explicit block adjusts header and final outer continuation")
        try fails("local reference address overflow"){_ = try wideLocal.relocating(targetDescriptorByteOffset:32768,explicitBlockOrdinal:0)}
        try fails("local odd descriptor address"){_ = try wideLocal.relocating(targetDescriptorByteOffset:101,explicitBlockOrdinal:nil)}
        try fails("local target in header"){_ = try LocalLinkTail.parse([0x8a90,1],mode:1)}
        try fails("local block ordinal overflow"){_ = try wideLocal.relocating(targetDescriptorByteOffset:100,explicitBlockOrdinal:32768)}
        try fails("missing local block"){_ = try wideLocal.resolve(sourceSectionOffset:0,blockOffsets:[100])}
        try fails("local mode zero"){_ = try LocalLinkTail.parse(localWords,mode:0)}
        try fails("early local list terminator"){_ = try LocalLinkTail.parse([0x8a90,0x8064,0x8a90,102],mode:1)}
        try fails("unterminated local list"){_ = try LocalLinkTail.parse([0xca90,100],mode:1)}
        try fails("truncated wide local reference"){_ = try LocalLinkTail.parse([0x8700,100],mode:3)}
        try fails("invalid local outer continuation"){_ = try LocalLinkTail.parse([0x0a90,100],mode:1)}
        var localMap=DecodedMap()
        localMap.records=[MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:2,words:[0,0,0xc040,0x9002,0x8a90,108,0xc042,2],pointIndex:0)]
        localMap.edges=[MapEdge(from:0,to:1,recordOffset:100),MapEdge(from:0,to:1,recordOffset:108)]
        AttributeDecoder.attach(&localMap,dictionary:attributeTable,detailedBlockOffsets:[0])
        try demand(localMap.edges[0].attributeDecoding?.localReferences?.first?.resolvedTargetByteOffset==108,"Detailed geometry exports resolved local references")
        try demand(localMap.edges[0].attributeDecoding?.localReferences?.first?.endpointSelection==nil && localMap.notes.contains{$0.contains("Local endpoint groups")},"Missing reciprocals retain the address and expose an endpoint diagnostic")
        func endpointRecord(_ sourceBit:Int,_ targetLowBit:Int,wide:Bool=false) -> LocalLinkReference {
            LocalLinkReference(tailWordOffset:0,controlWord:wide ? 0x100:sourceBit<<5,prefixValues:wide ? [7,8,9]:[],targetDescriptorByteOffset:100,targetLowBit:targetLowBit,explicitBlockOrdinal:nil)
        }
        let fromTo=endpointRecord(0,0),toFrom=endpointRecord(1,1)
        let endpointGroups=try LocalLinkTail.endpointSelections([toFrom,fromTo],mode:3,reciprocals:[[fromTo],[toFrom,toFrom]])
        try demand(endpointGroups.map(\.source)==[.to,.from] && endpointGroups.map(\.target)==[.from,.to] && endpointGroups.map(\.compatibleReciprocalRecords)==[1,2],"Both endpoint groups retain reciprocal multiplicity")
        try demand(LocalLinkTail.modeForEndpoints([.from,.from])==1 && LocalLinkTail.modeForEndpoints([.to])==2 && LocalLinkTail.modeForEndpoints([.to,.to,.from])==3,"Mode encodes occupied stored ends in to-then-from order")
        try fails("reversed endpoint groups"){_ = try LocalLinkTail.modeForEndpoints([.from,.to])}
        try fails("empty endpoint groups"){_ = try LocalLinkTail.modeForEndpoints([])}
        try fails("endpoint mode disagrees"){_ = try LocalLinkTail.endpointSelections([fromTo],mode:2,reciprocals:[[toFrom]])}
        try fails("missing endpoint context"){_ = try LocalLinkTail.endpointSelections([fromTo],mode:1,reciprocals:[])}
        try fails("wrong reverse target end"){_ = try LocalLinkTail.endpointSelections([fromTo],mode:1,reciprocals:[[endpointRecord(1,0)]])}
        try fails("wrong reverse source end"){_ = try LocalLinkTail.endpointSelections([fromTo],mode:1,reciprocals:[[endpointRecord(0,1)]])}
        try fails("invalid target endpoint"){_ = try LocalLinkTail.endpointSelections([endpointRecord(0,2)],mode:1,reciprocals:[[toFrom]])}
        let wideToFrom=endpointRecord(0,1,wide:true),wideFromTo=endpointRecord(0,0,wide:true)
        let wideSelection=try LocalLinkTail.endpointSelections([wideToFrom],mode:2,reciprocals:[[wideFromTo,wideFromTo,fromTo]])[0]
        try demand(wideSelection.source == .to && wideSelection.target == .from && wideSelection.compatibleReciprocalRecords==2,"Wide source end comes from reciprocal target bits, not short bit 5; other widths are excluded")
        try fails("ambiguous wide reciprocal ends"){_ = try LocalLinkTail.endpointSelections([wideToFrom],mode:2,reciprocals:[[wideFromTo,wideToFrom]])}
        try fails("missing same-width reciprocals"){_ = try LocalLinkTail.endpointSelections([wideToFrom],mode:2,reciprocals:[[fromTo]])}
        try fails("invalid reciprocal endpoint"){_ = try LocalLinkTail.endpointSelections([wideToFrom],mode:2,reciprocals:[[endpointRecord(0,2,wide:true)]])}
        var annotated=toFrom;annotated.endpointSelection=endpointGroups[0];annotated.resolvedTargetByteOffset=100
        try demand(LocalLinkTail.encode([annotated])==LocalLinkTail.encode([toFrom]),"Endpoint annotations do not alter raw encoding")
        let relocatedEndpoint=try annotated.relocating(targetDescriptorByteOffset:102,explicitBlockOrdinal:nil)
        try demand(relocatedEndpoint.endpointSelection==nil && relocatedEndpoint.resolvedTargetByteOffset==nil,"Relocation invalidates derived reciprocal evidence")
        var reciprocalMap=DecodedMap()
        reciprocalMap.records=[MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:2,words:[0,0,0xc040,0x9002,0x8000,108,0xc042,0xa002,0x8020,101],pointIndex:0)]
        reciprocalMap.edges=[MapEdge(from:0,to:1,recordOffset:100),MapEdge(from:0,to:1,recordOffset:108)]
        AttributeDecoder.attach(&reciprocalMap,dictionary:attributeTable,detailedBlockOffsets:[0])
        try demand(reciprocalMap.edges[0].attributeDecoding?.localReferences?.first?.endpointSelection?.source == .from && reciprocalMap.edges[1].attributeDecoding?.localReferences?.first?.endpointSelection?.source == .to,"Detailed geometry attaches reciprocal endpoint annotations")
        let movedIndex=try LayerReferences.makeIndex(descriptorOffsets:[100,700],commands:referenceCommands)
        try demand(movedIndex.count==2 && movedIndex[1].streamByteOffset==6,"Descriptor gap exceeding delta byte starts a new index row")
        let movedReferences=try LayerReferences.parse(LayerReferences(reservedWord:0,index:movedIndex,commands:referenceCommands).encode())
        try demand(movedReferences.index.flatMap(\.descriptorOffsets)==[100,700] && movedReferences.commands.map(\.opcode)==[0,0x87,2],"Reference relocation regenerates region offsets while preserving commands")
        var badReference=referenceBytes;badReference[19]=4
        try fails("incorrect reference count"){_ = try LayerReferences.parse(badReference)}
        badReference=referenceBytes;badReference[badReference.count-1]=1
        try fails("reference alignment padding"){_ = try LayerReferences.parse(badReference)}
        try fails("duplicate indexed reference"){_ = try LayerReferences.makeIndex(descriptorOffsets:[100,100],commands:referenceCommands)}
        // Declare a valid framed vector section damaged: the app must omit the entire block.
        vput(92,53);vput(90,0x4032)
        put(start+548,116);put(payload+16,96,4,true)
        text(payload,"VEKTORBLOCK     ")
        for (i,byte) in vector.enumerated(){b[payload+20+i]=byte}
        try Data(b).write(to:iso)
        try "0 \(payload+40) +\n\(payload+40) 8 -\n\(payload+48) \(b.count-payload-48) +\n".write(to:map,atomically:true,encoding:.utf8)
        d=try Disc(url:iso,requireFullIntegrity:false)
        let omitted=try GeometryDecoder.decode(d,d.members[0])
        try demand(omitted.points.isEmpty && omitted.skippedBlocks==1,"Damaged vector block must be omitted")
        print("PASS: geometry backlinks, attribute collision, coordinate bounds, reciprocal links, provenance, ambiguous wraps, damaged-block omission.")
        print("PASS: ISO/FLDB decoding, strict manifest admission, section framing, exact extraction, source/output overwrite guards, read bounds, map extent, damage propagation, unresolved headers, invalid member bounds.")
        print("Synthetic test files: \(dir.path)")
    }
}
