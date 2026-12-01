import Foundation

// Candidate suffix number representation, not a confirmed physical unit or cost formula.
enum Base4Quantity {
    static func decode(_ code:Int) throws -> Int {
        try demand((0...0x7fff).contains(code),"Quantity code exceeds 15 bits")
        return (code&0xfff)<<(2*(code>>12))
    }
    static func encodePreservingExponent(_ value:Int,exponent:Int) throws -> Int {
        try demand((0...7).contains(exponent) && value>=0,"Invalid quantity or exponent")
        let step=1<<(2*exponent)
        try demand(value%step==0 && value/step<=4095,"Quantity is not exact at the requested exponent")
        return (exponent<<12)|(value/step)
    }
    static func encodeExact(_ value:Int) throws -> Int {
        try demand((0...(4095<<14)).contains(value),"Quantity outside candidate range")
        var mantissa=value,exponent=0
        while mantissa>4095 {
            try demand(mantissa%4==0,"Quantity needs an unverified rounding policy")
            mantissa/=4;exponent+=1
        }
        return (exponent<<12)|mantissa
    }
}

// Raw ETA-KOSTEN storage. Index meanings, numeric units and routing behavior are unresolved.
struct CostTables: Codable {
    static func decode(_ disc:Disc) throws -> CostTables {
        try demand(disc.contentIsVerified,"Costs require a verified ISO")
        guard let item=disc.members.first(where:{$0.name=="ED722.xah"}),let section=try disc.inspect(item).sections.first(where:{$0.name=="ETA-KOSTEN" && $0.missing==0}) else {throw ReadError.invalid("No intact cost table")}
        return try parse(disc.read(item.offset+section.offset+20,section.size-20))
    }
    func attach(to map:inout DecodedMap) {
        for i in map.edges.indices {if let index=map.edges[i].costPrimaryIndex {map.edges[i].costPrimaryValue=primaryValues[index]}}
    }
    let reservedWord:Int
    let primaryValues:[Int]
    let auxiliaryValues:[Int]
    // Empirical ED722 primary lookup. Field meanings and cost units remain
    // unassigned. Unlike the earlier global-profile hypothesis, the top three
    // table address bits come from each link's expanded attribute word.
    static func primaryIndex(attribute:Int) throws -> Int {
        try demand((0...0xffffffff).contains(attribute),"Cost attribute exceeds u32")
        return ((attribute>>10)&7)*64+(attribute&7)*8+((attribute>>5)&7)
    }
    static func replacingPrimaryIndex(_ index:Int,in attribute:Int) throws -> Int {
        _ = try primaryIndex(attribute:attribute)
        try demand((0..<512).contains(index),"Primary cost index exceeds nine bits")
        return (attribute & ~0x1ce7)|((index>>6)<<10)|((index>>3)&7)|((index&7)<<5)
    }
    static func parse(_ b:[UInt8]) throws -> CostTables {
        try demand(b.count==2100 && uint(b,0,2,big:true)==1,"Unsupported ETA-KOSTEN layout")
        try demand(uint(b,4,big:true)==40 && uint(b,8,big:true)==2048 && uint(b,12,big:true)==2088 && uint(b,16,big:true)==32,"Unexpected cost-region offsets or lengths")
        return CostTables(reservedWord:uint(b,2,2,big:true),primaryValues:stride(from:20,to:2068,by:4).map{uint(b,$0,big:true)},auxiliaryValues:stride(from:2068,to:2100,by:4).map{uint(b,$0,big:true)})
    }
    func encode() throws -> [UInt8] {
        try demand((0...65535).contains(reservedWord) && primaryValues.count==512 && auxiliaryValues.count==8,"Unsupported cost-table dimensions")
        try demand((primaryValues+auxiliaryValues).allSatisfy{(0...0xffffffff).contains($0)},"Cost value outside unsigned32")
        var bytes:[UInt8]=[0,1,UInt8(reservedWord>>8),UInt8(reservedWord&255)]
        for word in [40,2048,2088,32]+primaryValues+auxiliaryValues {
            for shift in [24,16,8,0] {bytes.append(UInt8((word>>shift)&255))}
        }
        return bytes
    }
}
