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
    static func attach(_ map:inout DecodedMap,dictionary:[Int],detailedBlockOffsets:[Int]?=nil) {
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
                if let offsets=detailedBlockOffsets,own.headerWord&0x3000 != 0 {
                    do {
                        var references=try LocalLinkTail.parse(own.localTail,mode:(own.headerWord>>12)&3)
                        for ri in references.indices {
                            let target=try references[ri].resolve(sourceSectionOffset:section,blockOffsets:offsets)
                            let targetSection=references[ri].explicitBlockOrdinal.map{offsets[$0]} ?? section
                            try demand(parts[target] != nil && sections[target]==targetSection,"Local link reference does not address a decoded forward descriptor in its target block")
                            references[ri].resolvedTargetByteOffset=target
                            if let summary=references[ri].wideSummaryWord,summary.sourceLinkedBits != word&LocalWideSummaryWord.sourceMask {
                                map.notes.append("Wide summary source bits at \(hex(edge.recordOffset)) disagree with expanded source attributes")
                            }
                        }
                        map.edges[i].attributeDecoding?.localReferences=references
                    } catch {map.notes.append("Local references at \(hex(edge.recordOffset)): \(error.localizedDescription)")}
                }
            } catch {map.notes.append("Attribute base at \(hex(edge.recordOffset)): \(error.localizedDescription)")}
        }
        if detailedBlockOffsets != nil {
            let lists=Dictionary(uniqueKeysWithValues:map.edges.compactMap{edge in edge.attributeDecoding?.localReferences.map{(edge.recordOffset,$0)}})
            for i in map.edges.indices {
                guard let attributes=map.edges[i].attributeDecoding,let records=attributes.localReferences else {continue}
                do {
                    let selections=try LocalLinkTail.endpointSelections(records,mode:attributes.localMode,reciprocals:records.map{r in
                        (lists[r.resolvedTargetByteOffset ?? -1] ?? []).filter{$0.resolvedTargetByteOffset==map.edges[i].recordOffset}
                    })
                    for j in records.indices {map.edges[i].attributeDecoding?.localReferences?[j].endpointSelection=selections[j]}
                } catch {map.notes.append("Local endpoint groups at \(hex(map.edges[i].recordOffset)): \(error.localizedDescription)")}
            }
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
    var localReferences:[LocalLinkReference]?
}

// Detailed-link tail records. Addresses and reciprocal endpoint groups are
// decoded. Five wide summary bits match source attributes; their semantic names
// and the remaining wide fields are unassigned.
struct LocalLinkReference:Codable {
    let tailWordOffset:Int
    let controlWord:Int // Header bits 0..<13; bits 13/14 are regenerated.
    let prefixValues:[Int] // Three u15 values when bit 8 is set, otherwise none.
    let targetDescriptorByteOffset:Int
    let targetLowBit:Int
    let explicitBlockOrdinal:Int?
    var resolvedTargetByteOffset:Int?
    var endpointSelection:LocalLinkEndpointSelection?
    var wideSummaryWord:LocalWideSummaryWord?
    func resolve(sourceSectionOffset:Int,blockOffsets:[Int]) throws -> Int {
        try demand((20...0x7ffe).contains(targetDescriptorByteOffset) && targetDescriptorByteOffset%2==0,"Invalid local descriptor byte offset")
        let base:Int
        if let ordinal=explicitBlockOrdinal {
            try demand(blockOffsets.indices.contains(ordinal),"Local reference block ordinal out of range")
            base=blockOffsets[ordinal]
        } else {base=sourceSectionOffset}
        try demand(base>=0 && base<=Int.max-targetDescriptorByteOffset,"Local reference address overflow")
        return base+targetDescriptorByteOffset
    }
    func relocating(targetDescriptorByteOffset:Int,explicitBlockOrdinal:Int?) throws -> LocalLinkReference {
        let changed=LocalLinkReference(tailWordOffset:tailWordOffset,controlWord:controlWord,prefixValues:prefixValues,targetDescriptorByteOffset:targetDescriptorByteOffset,targetLowBit:targetLowBit,explicitBlockOrdinal:explicitBlockOrdinal,wideSummaryWord:prefixValues.count==3 ? try LocalWideSummaryWord.decode(prefixValues[0]):nil)
        _ = try LocalLinkTail.encode([changed])
        return changed
    }
    // Updates only the established source-linked mask. Other summary fields may
    // also require recomputation after attribute changes; this is not a full writer.
    func replacingWideSourceBits(sourceAttributeWord:Int) throws -> LocalLinkReference {
        try demand(prefixValues.count==3,"Source summary bits require a wide local record")
        let summary=try LocalWideSummaryWord.decode(prefixValues[0]).replacingSourceBits(sourceAttributeWord)
        var prefix=prefixValues;prefix[0]=try summary.encode()
        let changed=LocalLinkReference(tailWordOffset:tailWordOffset,controlWord:controlWord,prefixValues:prefix,targetDescriptorByteOffset:targetDescriptorByteOffset,targetLowBit:targetLowBit,explicitBlockOrdinal:explicitBlockOrdinal,wideSummaryWord:summary)
        _ = try LocalLinkTail.encode([changed])
        return changed
    }
}

// Empirical ED722 detailed-summary storage rule, not a permission bit decoder.
struct LocalWideSummaryWord:Codable {
    static let sourceMask=0x1c18 // bits 3, 4, 10, 11 and 12
    static let unassignedMask=0x7fff ^ sourceMask
    let sourceLinkedBits:Int
    let unassignedBits:Int
    static func decode(_ word:Int) throws -> LocalWideSummaryWord {
        try demand((0...0x7fff).contains(word),"Wide summary word exceeds u15")
        return LocalWideSummaryWord(sourceLinkedBits:word&sourceMask,unassignedBits:word&unassignedMask)
    }
    func encode() throws -> Int {
        try demand(sourceLinkedBits>=0 && sourceLinkedBits&(~Self.sourceMask)==0 && unassignedBits>=0 && unassignedBits&(~Self.unassignedMask)==0,"Wide summary fields overlap or exceed their masks")
        return sourceLinkedBits|unassignedBits
    }
    func replacingSourceBits(_ attribute:Int) throws -> LocalWideSummaryWord {
        _ = try encode()
        try demand((0...0xffffffff).contains(attribute),"Source attribute word exceeds u32")
        return LocalWideSummaryWord(sourceLinkedBits:attribute&Self.sourceMask,unassignedBits:unassignedBits)
    }
}

enum StoredLinkEnd:String,Codable {
    case from,to
    var bit:Int {self == .from ? 0:1}
    static func fromBit(_ value:Int) -> StoredLinkEnd {value==0 ? .from:.to}
}
struct LocalLinkEndpointSelection:Codable {
    let source:StoredLinkEnd
    let target:StoredLinkEnd
    // Multiple reciprocal records may share endpoint tags. This is not an
    // assertion that their still-opaque control/prefix fields are equivalent.
    let compatibleReciprocalRecords:Int
}

enum LocalLinkTail {
    // The caller supplies each target descriptor's records pointing back to the
    // source descriptor. End tags describe storage orientation, not legal travel.
    static func endpointSelections(_ records:[LocalLinkReference],mode:Int,reciprocals:[[LocalLinkReference]]) throws -> [LocalLinkEndpointSelection] {
        try demand(!records.isEmpty && records.count==reciprocals.count && (1...3).contains(mode),"Missing local endpoint context")
        var result:[LocalLinkEndpointSelection]=[]
        for (r,reverse) in zip(records,reciprocals) {
            try demand((0...1).contains(r.targetLowBit),"Invalid target endpoint bit")
            let target=1-r.targetLowBit
            let peers=reverse.filter{$0.prefixValues.isEmpty==r.prefixValues.isEmpty}
            try demand(peers.allSatisfy{(0...1).contains($0.targetLowBit)},"Invalid reciprocal endpoint bit")
            let source:Int,compatible:Int
            if r.prefixValues.isEmpty {
                source=(r.controlWord>>5)&1
                compatible=peers.filter{(($0.controlWord>>5)&1)==target && 1-$0.targetLowBit==source}.count
                try demand(compatible>0,"No reciprocal short reference with matching endpoint tags")
            } else {
                let sides=Set(peers.map{1-$0.targetLowBit})
                try demand(sides.count==1,"Missing or ambiguous reciprocal wide-reference source endpoint")
                source=sides.first!;compatible=peers.count
            }
            result.append(LocalLinkEndpointSelection(source:StoredLinkEnd.fromBit(source),target:StoredLinkEnd.fromBit(target),compatibleReciprocalRecords:compatible))
        }
        try demand(modeForEndpoints(result.map(\.source))==mode,"Local endpoint groups disagree with payload mode")
        return result
    }
    // Payload mode bits name the occupied stored-link ends: bit 0 from, bit 1
    // to. Lists are serialized to-end first, then from-end, preserving each
    // group's internal order. This does not encode travel permissions.
    static func modeForEndpoints(_ endpoints:[StoredLinkEnd]) throws -> Int {
        try demand(!endpoints.isEmpty && zip(endpoints,endpoints.dropFirst()).allSatisfy{$0.bit >= $1.bit},"Local endpoint groups must be nonempty and ordered to then from")
        return endpoints.reduce(0){$0 | (1<<$1.bit)}
    }
    // This API is for detailed _1.xac tails only. Higher-level quantity suffixes
    // require their own framing and are not consumed by this parser.
    static func parse(_ words:[Int],mode:Int) throws -> [LocalLinkReference] {
        try demand((1...3).contains(mode) && words.count>=2,"Missing or unsupported local link tail")
        try demand(words.allSatisfy{(0...65535).contains($0)} && words.last!&0x8000==0 && words.dropLast().allSatisfy{$0&0x8000 != 0},"Invalid local-tail outer continuation")
        var result:[LocalLinkReference]=[],at=0
        while at<words.count {
            let start=at,header=words[at]&0x7fff,wide=header&0x0100 != 0
            let prefixCount=wide ? 3:0
            let size=2+prefixCount+(header&0x2000 != 0 ? 1:0)
            try demand(size<=words.count-at,"Truncated local link reference")
            let prefix=Array(words[(at+1)..<(at+1+prefixCount)]).map{$0&0x7fff}
            let target=words[at+1+prefixCount]&0x7fff
            let block=header&0x2000 != 0 ? words[at+size-1]&0x7fff:nil
            try demand(target&0x7ffe>=20,"Local reference targets section header")
            result.append(LocalLinkReference(tailWordOffset:start,controlWord:header&0x1fff,prefixValues:prefix,targetDescriptorByteOffset:target&0x7ffe,targetLowBit:target&1,explicitBlockOrdinal:block,wideSummaryWord:wide ? try LocalWideSummaryWord.decode(prefix[0]):nil))
            at+=size
            try demand((header&0x4000 != 0)==(at<words.count),"Local reference list termination mismatch")
        }
        return result
    }
    static func encode(_ records:[LocalLinkReference]) throws -> [Int] {
        try demand(!records.isEmpty,"Empty local reference list")
        var values:[Int]=[]
        for (i,r) in records.enumerated() {
            try demand((0...0x1fff).contains(r.controlWord),"Local reference control bits exceed field")
            try demand(r.prefixValues.count==(r.controlWord&0x0100 != 0 ? 3:0) && r.prefixValues.allSatisfy{(0...0x7fff).contains($0)},"Local reference prefix length or value mismatch")
            try demand((20...0x7ffe).contains(r.targetDescriptorByteOffset) && r.targetDescriptorByteOffset%2==0 && (0...1).contains(r.targetLowBit),"Invalid local descriptor byte address or low bit")
            let header=r.controlWord|(i+1<records.count ? 0x4000:0)|(r.explicitBlockOrdinal == nil ? 0:0x2000)
            values.append(header);values.append(contentsOf:r.prefixValues)
            values.append(r.targetDescriptorByteOffset|r.targetLowBit)
            if let ordinal=r.explicitBlockOrdinal {try demand((0...0x7fff).contains(ordinal),"Local reference block ordinal exceeds u15");values.append(ordinal)}
        }
        return values.enumerated().map{$0.element|($0.offset+1<values.count ? 0x8000:0)}
    }
}
