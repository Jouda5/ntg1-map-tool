import Foundation

struct AttributeDictionary {
    let identityWord:Int
    let words:[Int]
    static func decode(_ disc:Disc) throws -> AttributeDictionary {
        try demand(disc.contentIsVerified || disc.knownMap,"Attributes require a fully verified ISO")
        guard let item=disc.members.first(where:{$0.name=="ED722.xah"}),
              let s=try disc.inspect(item).sections.first(where:{$0.name=="ATTRIBUTE" && $0.missing==0}) else {throw ReadError.invalid("No intact attribute dictionary")}
        let b=try disc.read(item.offset+s.offset+20,s.size-20)
        try demand(b.count==8200 && uint(b,0,2,big:true)==1,"Unsupported attribute dictionary")
        return AttributeDictionary(identityWord:uint(b,4,big:true),words:stride(from:8,to:b.count,by:4).map{uint(b,$0,big:true)})
    }
}

struct PayloadParts: Codable {
    let headerWord:Int
    let localScalarWord:Int?
    let dictionaryIndex:Int?
    let expandedDictionaryWord:Int?
    let highOverrideWord:Int?
    let lowOverrideWord:Int?
    let pairWords:[Int]
    let listWords:[Int]
    let localTail:[Int]
    var rebuilt:[Int] {
        [headerWord]+[localScalarWord,highOverrideWord,lowOverrideWord].compactMap{$0}+pairWords+listWords+localTail
    }
}

enum AttributeDecoder {
    static func encodeDirect(dictionaryIndex:Int,expandedWord:Int,pairValues:[Int],listValues:[Int],localScalar:Int?,localMode:Int,localTailValues:[Int],dictionary:[Int]) throws -> [Int] {
        try demand(dictionary.count==2048 && (0..<2048).contains(dictionaryIndex),"Invalid dictionary index")
        try demand((0...0xffffffff).contains(expandedWord) && expandedWord&0x80008000==0,"Expanded word still contains escape flags")
        try demand((0...3).contains(localMode),"Invalid local mode")
        let template=dictionary[dictionaryIndex]
        var values=[dictionaryIndex|(localMode<<12)|(localScalar == nil ? 0:0x4000)]
        if let scalar=localScalar {try demand((0...0x7fff).contains(scalar),"Scalar exceeds 15 bits");values.append(scalar)}
        if template&0x80000000 != 0 {values.append(expandedWord>>16)}
        else {try demand(template>>16==expandedWord>>16,"Selected dictionary entry cannot encode upper word")}
        if template&0x8000 != 0 {values.append(expandedWord&0xffff)}
        else {try demand(template&0xffff==expandedWord&0xffff,"Selected dictionary entry cannot encode lower word")}
        try demand(pairValues.count==(expandedWord&0x40000000 != 0 ? 2:0) && pairValues.allSatisfy{(0...0x7fff).contains($0)},"Invalid pair extension")
        try demand((expandedWord&0x20000000 != 0) == !listValues.isEmpty && listValues.allSatisfy{(0...0x3fff).contains($0)},"Invalid list extension")
        values.append(contentsOf:pairValues)
        for (i,v) in listValues.enumerated() {values.append(v|(i+1<listValues.count ? 0x4000:0))}
        try demand(localTailValues.allSatisfy{(0...0x7fff).contains($0)},"Local extension exceeds 15 bits")
        values.append(contentsOf:localTailValues)
        return values.enumerated().map{$0.element|($0.offset+1<values.count ? 0x8000:0)}
    }
    // These are structural fields. No road-class, access or routing meanings are assigned.
    static func split(_ payload:[Int],dictionary:[Int]) throws -> PayloadParts {
        try demand(!payload.isEmpty && dictionary.count==2048,"Missing payload or dictionary")
        try demand(payload.allSatisfy{(0...65535).contains($0)},"Payload word outside u16")
        try demand(payload.last!&0x8000==0 && payload.dropLast().allSatisfy{$0&0x8000 != 0},"Invalid outer payload continuation")
        let header=payload[0];var i=1
        func take() throws -> Int {try demand(i<payload.count,"Truncated attribute fields");defer{i+=1};return payload[i]}
        let scalar=header&0x4000 != 0 ? try take():nil
        var index:Int?,value:Int?,high:Int?,low:Int?,pair:[Int]=[],list:[Int]=[]
        if header&0x0800==0 {
            index=header&0x07ff;var word=dictionary[index!]
            if word&0x80000000 != 0 {high=try take();word=(word&0xffff)|((high!&0x7fff)<<16)}
            if word&0x8000 != 0 {low=try take();word=(word&0xffff0000)|(low!&0x7fff)}
            if word&0x40000000 != 0 {pair=[try take(),try take()]}
            if word&0x20000000 != 0 {
                repeat {list.append(try take())} while list.last!&0x4000 != 0
            }
            value=word
        }
        return PayloadParts(headerWord:header,localScalarWord:scalar,dictionaryIndex:index,expandedDictionaryWord:value,highOverrideWord:high,lowOverrideWord:low,pairWords:pair,listWords:list,localTail:Array(payload[i...]))
    }
    static func attach(_ map:inout DecodedMap,dictionary:[Int]) {
        var parts:[Int:PayloadParts]=[:],sections:[Int:Int]=[:]
        for record in map.records {
            do {
                for field in try GeometryDecoder.nodeLayout(record).links where field.word&0xc000==0xc000 {
                    let offset=record.recordOffset+field.position*2
                    do {parts[offset]=try split(field.payload,dictionary:dictionary);sections[offset]=record.sectionOffset}
                    catch {map.notes.append("Attribute fields at \(hex(offset)): \(error.localizedDescription)")}
                }
            } catch {continue} // Node-layout failure is already reported by topology.
        }
        for i in map.edges.indices {
            let edge=map.edges[i]
            guard let own=parts[edge.recordOffset],let section=sections[edge.recordOffset] else {continue}
            do {
                let target=try PayloadReference.targetWord(firstWord:own.headerWord,descriptorWord:(edge.recordOffset-section)/2)
                let baseOffset=target.map{section+$0*2} ?? edge.recordOffset
                guard let base=parts[baseOffset],let index=base.dictionaryIndex,let word=base.expandedDictionaryWord else {throw ReadError.invalid("Missing direct shared attribute record")}
                map.edges[i].attributeDecoding=DecodedPayload(localScalarWord:own.localScalarWord,localMode:(own.headerWord>>12)&3,localTail:own.localTail,sharedRecordOffset:baseOffset,dictionaryIndex:index,expandedDictionaryWord:word,pairWords:base.pairWords,listWords:base.listWords)
            } catch {map.notes.append("Attribute base at \(hex(edge.recordOffset)): \(error.localizedDescription)")}
        }
    }
}

struct DecodedPayload: Codable {
    let localScalarWord:Int?
    let localMode:Int
    let localTail:[Int]
    let sharedRecordOffset:Int
    let dictionaryIndex:Int
    let expandedDictionaryWord:Int
    let pairWords:[Int]
    let listWords:[Int]
}
