import Foundation

// An analysis estimate, not a vendor-exact cost encoder or a travel-time value.
struct LocalCostCandidate:Codable {
    let linear:Double
    let angular:Double
    let angleDegrees:[Double]
    let primaryIndices:[Int]
    let auxiliaryFactor:Int
    var total:Double {linear+angular}

    // Points include the outside endpoint of each boundary link. Attributes
    // describe every oriented segment, including those two boundary links.
    // Length costs exclude boundaries; angle costs include their transitions.
    static func estimate(points:[MapPoint],attributes:[Int],tables:CostTables) throws -> LocalCostCandidate {
        try demand(attributes.count>=3 && points.count==attributes.count+1,"Incomplete cost path context")
        try demand(tables.primaryValues.count==512 && tables.auxiliaryValues.count==8,"Invalid cost table dimensions")
        let indices=try attributes.map{try CostTables.primaryIndex(attribute:$0)}
        let factors=Set(attributes.map{tables.auxiliaryValues[$0&7]})
        try demand(factors.count==1,"Auxiliary selection at mixed-factor junctions is unresolved")
        let vectors=zip(points,points.dropFirst()).map{a,b -> (Double,Double) in
            let latitude=(Double(a.y)+Double(b.y))*0.5*0.000009*Double.pi/180
            return ((Double(b.x)-Double(a.x))/72000*111195*cos(latitude),(Double(b.y)-Double(a.y))*0.000009*111195)
        }
        try demand(vectors.allSatisfy{hypot($0.0,$0.1)>0},"A zero-length segment has no resolved heading")
        let angles=zip(vectors,vectors.dropFirst()).map{a,b in abs(atan2(a.0*b.1-a.1*b.0,a.0*b.0+a.1*b.1))*180/Double.pi}
        let linear=(1..<(attributes.count-1)).reduce(0.0){$0+hypot(vectors[$1].0,vectors[$1].1)*Double(tables.primaryValues[indices[$1]])}
        let factor=factors.first!
        return LocalCostCandidate(linear:linear,angular:angles.reduce(0,+)*Double(factor),angleDegrees:angles,primaryIndices:Array(indices.dropFirst().dropLast()),auxiliaryFactor:factor)
    }
}
