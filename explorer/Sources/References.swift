import Foundation

struct ReferenceIndexRow:Codable,Equatable {
    let descriptorByteOffset:Int
    let streamByteOffset:Int
    let deltas:[Int]
    var descriptorOffsets:[Int] {
        var offsets=[descriptorByteOffset]
        for delta in deltas where delta != 0 {offsets.append(offsets.last!+delta)}
        return offsets
    }
}
struct ReferenceCommand:Codable {
    let streamByteOffset:Int
    let opcode:Int
    let absoluteWord:Int?
    var startsPath:Bool {absoluteWord.map{$0&0x4000 != 0} ?? false}
    var blockOrdinal:Int? {absoluteWord.map{$0>>16}}
    var descriptorWord:Int? {absoluteWord.map{$0&0x3fff}}
    func relocatingAbsolute(blockOrdinal:Int,descriptorWord:Int) throws -> ReferenceCommand {
        guard let old=absoluteWord,opcode<64 else {throw ReadError.invalid("Compact command has no decoded absolute target")}
        try demand((0...65535).contains(blockOrdinal) && (10...0x3fff).contains(descriptorWord),"Relocated absolute reference is out of range")
        return ReferenceCommand(streamByteOffset:streamByteOffset,opcode:opcode,absoluteWord:(blockOrdinal<<16)|(old&0xc000)|descriptorWord)
    }
}
struct LayerReferences:Codable {
    let reservedWord:Int
    let index:[ReferenceIndexRow]
    let commands:[ReferenceCommand]
    static func makeIndex(descriptorOffsets:[Int],commands:[ReferenceCommand]) throws -> [ReferenceIndexRow] {
        let starts=commands.filter(\.startsPath)
        try demand(starts.count==descriptorOffsets.count && descriptorOffsets.allSatisfy{$0>=20 && $0<=0xffffffff && $0%2==0},"Invalid reference-path descriptor list")
        try demand(zip(descriptorOffsets,descriptorOffsets.dropFirst()).allSatisfy{$0<$1},"Reference descriptors must be strictly increasing")
        var rows:[ReferenceIndexRow]=[],i=0
        while i<descriptorOffsets.count {
            let first=i;var deltas:[Int]=[];i+=1
            while i<descriptorOffsets.count && deltas.count<16 {
                let delta=descriptorOffsets[i]-descriptorOffsets[i-1]
                if delta>255 {break}
                deltas.append(delta);i+=1
            }
            deltas.append(contentsOf:repeatElement(0,count:16-deltas.count))
            rows.append(ReferenceIndexRow(descriptorByteOffset:descriptorOffsets[first],streamByteOffset:starts[first].streamByteOffset,deltas:deltas))
        }
        return rows
    }
    func encode() throws -> [UInt8] {
        try demand((0...65535).contains(reservedWord),"Invalid reserved reference header word")
        try demand(Self.makeIndex(descriptorOffsets:index.flatMap(\.descriptorOffsets),commands:commands)==index,"Reference index is inconsistent with commands or packing")
        var stream:[UInt8]=[]
        func append(_ v:Int,_ width:Int,to b:inout [UInt8]) {for shift in stride(from:8*(width-1),through:0,by:-8){b.append(UInt8((v>>shift)&255))}}
        for command in commands {
            try demand(stream.count==command.streamByteOffset && (0...255).contains(command.opcode),"Reference command position or opcode invalid")
            stream.append(UInt8(command.opcode))
            if command.opcode<64 {
                guard let word=command.absoluteWord,(0...0xffffffff).contains(word) else {throw ReadError.invalid("Missing absolute reference word")}
                append(word,4,to:&stream)
            } else {try demand(command.absoluteWord==nil,"Compact command unexpectedly contains absolute word")}
        }
        var result:[UInt8]=[]
        append(1,2,to:&result);append(reservedWord,2,to:&result)
        for value in [index.count,48,index.count*24,commands.count,48+index.count*24,stream.count] {append(value,4,to:&result)}
        for row in index {
            try demand((0...0xffffffff).contains(row.descriptorByteOffset) && (0...0xffffffff).contains(row.streamByteOffset),"Invalid reference index address")
            append(row.descriptorByteOffset,4,to:&result);append(row.streamByteOffset,4,to:&result)
            try demand(row.deltas.count==16 && row.deltas.allSatisfy{(0...255).contains($0)},"Invalid reference index deltas")
            result.append(contentsOf:row.deltas.map{UInt8($0)})
        }
        result.append(contentsOf:stream);result.append(contentsOf:repeatElement(UInt8(0),count:(4-stream.count%4)%4));return result
    }
    static func parse(_ b:[UInt8]) throws -> LayerReferences {
        try demand(b.count>=28 && uint(b,0,2,big:true)==1,"Unsupported layer-reference section")
        let count=uint(b,4,big:true),indexOffset=uint(b,8,big:true),indexSize=uint(b,12,big:true),commandCount=uint(b,16,big:true),dataOffset=uint(b,20,big:true),dataSize=uint(b,24,big:true)
        let end=dataOffset-20+dataSize,padding=(4-dataSize%4)%4
        try demand(indexOffset==48 && indexSize==24*count && dataOffset==48+indexSize && end+padding==b.count,"Reference region boundaries disagree")
        try demand(b[end...].allSatisfy{$0==0},"Nonzero reference alignment padding")
        var rows:[ReferenceIndexRow]=[]
        for i in 0..<count {
            let p=28+i*24,offset=uint(b,p,big:true),stream=uint(b,p+4,big:true),deltas=Array(b[p+8..<p+24]).map{Int($0)}
            var ended=false
            for delta in deltas {if delta==0 {ended=true};try demand(!ended || delta==0,"Nonzero delta after index padding")}
            try demand(offset>=20 && offset%2==0 && deltas.allSatisfy{$0%2==0},"Invalid indexed descriptor byte offset")
            rows.append(ReferenceIndexRow(descriptorByteOffset:offset,streamByteOffset:stream,deltas:deltas))
        }
        var p=dataOffset-20,commands:[ReferenceCommand]=[]
        while p<end {
            let start=p-(dataOffset-20),opcode=Int(b[p]);p+=1
            var word:Int?
            if opcode<64 {try demand(p+4<=end,"Truncated absolute reference command");word=uint(b,p,big:true);p+=4}
            commands.append(ReferenceCommand(streamByteOffset:start,opcode:opcode,absoluteWord:word))
        }
        try demand(commands.count==commandCount,"Reference command count mismatch")
        let starts=commands.filter{ $0.startsPath }
        let offsets=rows.flatMap(\.descriptorOffsets)
        try demand(offsets.count==starts.count && zip(offsets,offsets.dropFirst()).allSatisfy{$0<$1},"Index and path-start counts disagree")
        var at=0
        for row in rows {try demand(starts[at].streamByteOffset==row.streamByteOffset,"Reference index anchor misses path start");at+=row.descriptorOffsets.count}
        let result=LayerReferences(reservedWord:uint(b,2,2,big:true),index:rows,commands:commands)
        try demand(result.encode()==b,"Layer-reference reconstruction mismatch")
        return result
    }
}
