import Foundation
struct JunctionIncidence:Codable {
    let descriptor:Int
    let localDescriptor:Int
    let factor:Int
}
// Experimental analysis candidate only; never selects the graph path.
enum JunctionCostCandidate {
    static func factors(base:Int,target:Int,summaryWord:Int,incident:[JunctionIncidence],tables:CostTables) throws -> (blanket:Int,ordered:Int) {
        try demand((0...0x7fff).contains(summaryWord) && tables.auxiliaryValues.count==8,"Invalid summary or auxiliary table")
        try demand(!incident.isEmpty && incident.allSatisfy{$0.factor>=0 && $0.localDescriptor>=0},"Invalid incidence")
        let order=incident.sorted{$0.localDescriptor<$1.localDescriptor}
        try demand(Set(order.map(\.localDescriptor)).count==order.count && order.filter{$0.descriptor==target}.count==1,"Ambiguous local descriptor ordering")
        let at=order.firstIndex{$0.descriptor==target}!
        let after=max(base,order.dropFirst(at+1).map(\.factor).max() ?? base)
        let capped=max(base,min(after,tables.auxiliaryValues[summaryWord&7]))
        return (max(base,order.map(\.factor).max()!),capped)
    }
    static func selfTest() throws {
        let table=CostTables(reservedWord:0,primaryValues:Array(repeating:1,count:512),auxiliaryValues:[77,77,77,96,181,181,181,181])
        let before=[JunctionIncidence(descriptor:8,localDescriptor:10,factor:181),JunctionIncidence(descriptor:9,localDescriptor:12,factor:96)]
        let a=try factors(base:96,target:9,summaryWord:5,incident:before,tables:table)
        try demand(a.blanket==181 && a.ordered==96,"Earlier high factor does not trigger ordered candidate")
        let after=[JunctionIncidence(descriptor:9,localDescriptor:10,factor:77),JunctionIncidence(descriptor:8,localDescriptor:12,factor:181)]
        try demand(factors(base:77,target:9,summaryWord:3,incident:after,tables:table).ordered==96,"Summary cap limits later factor")
        try demand(factors(base:77,target:9,summaryWord:5,incident:after.reversed(),tables:table).ordered==181,"Input array order is irrelevant; physical descriptor order used")
        do {_ = try factors(base:77,target:100,summaryWord:5,incident:after,tables:table)} catch {print("PASS: junction candidate ordering, cap and missing-target rejection");return}
        throw ReadError.invalid("Missing target was not rejected")
    }
}
