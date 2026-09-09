import Foundation

@main struct Tests {
    static func main() throws {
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
        var d=try Disc(url:iso)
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
        try fails("map extent mismatch"){_ = try Disc(url:iso)}
        let damagedStart=payload+32
        try "0 \(damagedStart) +\n\(damagedStart) 8 -\n\(damagedStart+8) \(b.count-damagedStart-8) +\n".write(to:map,atomically:true,encoding:.utf8)
        d=try Disc(url:iso)
        try demand(d.members[0].missing==8 && (try d.inspect(d.members[0])).sections[0].missing==8,"Damage propagation")
        try "0 \(payload) +\n\(payload) 8 -\n\(payload+8) \(b.count-payload-8) +\n".write(to:map,atomically:true,encoding:.utf8)
        d=try Disc(url:iso)
        try demand((try d.inspect(d.members[0])).sections.isEmpty,"Unresolved section header must not decode")
        try "0 \(start+544) +\n\(start+544) 8 -\n\(start+552) \(b.count-start-552) +\n".write(to:map,atomically:true,encoding:.utf8)
        try fails("unresolved archive directory"){_ = try Disc(url:iso)}
        try "0 \(b.count) +\n".write(to:map,atomically:true,encoding:.utf8)
        put(start+548,Int(UInt32.max));try Data(b).write(to:iso)
        try fails("member outside container"){_ = try Disc(url:iso)}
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
            MapRecord(nodeIndex:48,sectionOffset:0,recordOffset:96,coordinateWords:2,words:[0,0,0xc035],pointIndex:0),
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
        var names=[UInt8](repeating:0,count:2600)
        func nput(_ p:Int,_ v:Int,_ length:Int=4) {for i in 0..<length {names[p+i]=UInt8((v>>(8*(length-i-1)))&255)}}
        nput(0,2,2);nput(4,1);nput(8,84);nput(12,12);nput(16,1)
        nput(28,250);nput(32,100);nput(36,2500);nput(44,2600);nput(48,20)
        names[64]=65;names[80]=66;names[81]=2
        let nameSection=Section(name:"ZE-NAMEN",offset:100,size:2620,versionWord:2,missing:0)
        let nameTable=try NameDecoder.table(names,section:nameSection)
        try demand(nameTable.entries.count==251 && nameTable.entries[1].value=="B<02>" && nameTable.entries[1].offset==200,"Name dictionary framing, controls and provenance")
        nput(72,20)
        try fails("name anchor outside encoded data"){_ = try NameDecoder.table(names,section:nameSection)}
        // Attribute word 48 equals the first record's backlink. Reverse traversal must ignore it.
        vput(90,0x4033)
        try demand((try GeometryDecoder.block(vector,sectionOffset:0)).edges.isEmpty,"One-sided link rejected")
        vput(92,1)
        try fails("malformed backlink"){_ = try GeometryDecoder.block(vector,sectionOffset:0)}
        try demand(GeometryDecoder.unwrap(100000,28441,62000,65000)==62905,"Extended negative coordinate wrap")
        try demand(GeometryDecoder.unwrap(0,5,0,70000)==nil,"Ambiguous coordinate wrap rejected")
        // Declare a valid framed vector section damaged: the app must omit the entire block.
        vput(92,53);vput(90,0x4032)
        put(start+548,116);put(payload+16,96,4,true)
        text(payload,"VEKTORBLOCK     ")
        for (i,byte) in vector.enumerated(){b[payload+20+i]=byte}
        try Data(b).write(to:iso)
        try "0 \(payload+40) +\n\(payload+40) 8 -\n\(payload+48) \(b.count-payload-48) +\n".write(to:map,atomically:true,encoding:.utf8)
        d=try Disc(url:iso)
        let omitted=try GeometryDecoder.decode(d,d.members[0])
        try demand(omitted.points.isEmpty && omitted.skippedBlocks==1,"Damaged vector block must be omitted")
        print("PASS: geometry backlinks, attribute collision, coordinate bounds, reciprocal links, provenance, ambiguous wraps, damaged-block omission.")
        print("PASS: ISO/FLDB decoding, section framing, exact extraction, source/output overwrite guards, read bounds, map extent, damage propagation, unresolved headers, invalid member bounds.")
        print("Synthetic test files: \(dir.path)")
    }
}
