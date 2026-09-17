import Foundation

struct JunctionPairIncidence: Codable {
    let descriptor: Int
    let localDescriptor: Int
    let attribute: Int
}

// Analysis 0.23 hypothesis. Physical ordering and the max operation are still
// unproven vendor behavior. This cannot select a route or encode exact costs.
enum JunctionPairCandidate {
    static func factor(base: Int, incoming: Int, target: Int,
                       incident: [JunctionPairIncidence], tables: CostTables) throws -> Int {
        try demand(base >= 0 && tables.auxiliaryValues.count == 8 && tables.auxiliaryValues.allSatisfy{$0 >= 0}, "Invalid coefficient table")
        try demand(incident.allSatisfy{$0.localDescriptor >= 0 && (0...0xffffffff).contains($0.attribute)}, "Invalid incident attribute or address")
        try demand(Set(incident.map(\.localDescriptor)).count == incident.count && Set(incident.map(\.descriptor)).count == incident.count, "Ambiguous incidence")
        guard incoming != target, let a = incident.first(where:{$0.descriptor == incoming}),
              let b = incident.first(where:{$0.descriptor == target}) else {throw ReadError.invalid("Missing distinct incoming/target incidence")}
        return incident.filter{$0.localDescriptor > b.localDescriptor}.reduce(base) { result, side in
            let index = ((a.attribute & 7) + (side.attribute & 7)) / 2
            return max(result, tables.auxiliaryValues[index])
        }
    }

    static func selfTest() throws {
        let table = CostTables(reservedWord:0, primaryValues:Array(repeating:1,count:512), auxiliaryValues:[77,77,77,96,181,181,181,181])
        func fixture(_ a:Int,_ b:Int,_ side:Int,_ offset:Int = 30) -> [JunctionPairIncidence] {
            [JunctionPairIncidence(descriptor:100,localDescriptor:10,attribute:a),
             JunctionPairIncidence(descriptor:200,localDescriptor:20,attribute:b),
             JunctionPairIncidence(descriptor:300,localDescriptor:offset,attribute:side)]
        }
        for (a,side,expected) in [(0,4,77),(1,4,77),(1,6,96),(2,4,96),(3,4,96),(3,6,181)] {
            try demand(factor(base:table.auxiliaryValues[a],incoming:100,target:200,incident:fixture(a,a,side),tables:table) == expected, "Pair category lookup, not mean of table values")
        }
        try demand(factor(base:96,incoming:100,target:200,incident:fixture(3,3,6,15),tables:table) == 96, "Earlier descriptor excluded")
        try demand(factor(base:96,incoming:100,target:200,incident:fixture(3,3,6).reversed(),tables:table) == 181, "Input array order must not affect physical order")
        func fails(_ body:() throws -> Void) throws {do {try body()} catch {return};throw ReadError.invalid("Expected rejection")}
        try fails{_ = try factor(base:77,incoming:999,target:200,incident:fixture(2,2,4),tables:table)}
        try fails{_ = try factor(base:77,incoming:100,target:200,incident:fixture(2,2,4,20),tables:table)}
        try fails{_ = try factor(base:77,incoming:100,target:200,incident:fixture(-1,2,4),tables:table)}
        try fails{_ = try factor(base:77,incoming:100,target:200,incident:fixture(2,2,0x100000000),tables:table)}
        print("PASS: pair-category arithmetic, address ordering, table lookup and malformed inputs")
    }
}
