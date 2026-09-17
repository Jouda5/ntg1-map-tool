import Foundation

// Analysis-only arithmetic contract. Angular units are inferred from stored
// quantities, not decoded from geometry. The caller must establish scope and
// supply the exponent; a valid packing is not a complete map encoder.
enum IntegerLocalCost {
    static func angularRange(length:Int,costWord:Int,weight:Int,factor:Int) throws -> ClosedRange<Int>? {
        try demand((0...4095).contains(length) && (0...0xffffffff).contains(weight) && (1...0xffffffff).contains(factor),"Invalid integer-cost inputs")
        let cost=try Base4Quantity.decode(costWord),step=1 << (2*(costWord>>12)),base=length*weight
        let lowNumerator=cost-base,highNumerator=cost+step-1-base
        let low=max(0,lowNumerator>=0 ? (lowNumerator+factor-1)/factor:lowNumerator/factor)
        let high=highNumerator>=0 ? highNumerator/factor : -((-highNumerator+factor-1)/factor)
        return low<=high ? low...high:nil
    }
    static func pack(length:Int,angular:Int,weight:Int,factor:Int,exponent:Int) throws -> Int {
        try demand((0...4095).contains(length) && angular>=0 && (0...0xffffffff).contains(weight) && (1...0xffffffff).contains(factor) && (0...7).contains(exponent),"Invalid integer-cost packing inputs")
        let (angleCost,overflow)=angular.multipliedReportingOverflow(by:factor)
        let (value,overflow2)=angleCost.addingReportingOverflow(length*weight)
        try demand(!overflow && !overflow2,"Integer cost overflow")
        let step=1 << (2*exponent)
        return try Base4Quantity.encodePreservingExponent((value/step)*step,exponent:exponent)
    }
    static func selfTest() throws {
        try demand(angularRange(length:185,costWord:11452,weight:100,factor:181)==186...186,"FR9N angular residual")
        try demand(angularRange(length:98,costWord:7722,weight:100,factor:181)==26...26,"NL10 angular residual")
        try demand(pack(length:185,angular:186,weight:100,factor:181,exponent:2)==11452,"FR9N exact packing")
        try demand(pack(length:185,angular:187,weight:100,factor:181,exponent:2)==11463,"Changed angular input")
        try demand(angularRange(length:0,costWord:0x4001,weight:100,factor:77)==4...6,"Coarse exponent retains ambiguity")
        try demand(angularRange(length:100,costWord:1,weight:100,factor:181)==nil,"Incompatible nonnegative angular input")
        func fails(_ body:() throws -> Void) throws {do {try body()} catch {return};throw ReadError.invalid("Expected rejection")}
        try fails{_ = try pack(length:1,angular:Int.max,weight:100,factor:181,exponent:2)}
        try fails{_ = try pack(length:4096,angular:1,weight:100,factor:181,exponent:2)}
        try fails{_ = try pack(length:1,angular:1,weight:100,factor:0,exponent:2)}
        try fails{_ = try pack(length:185,angular:186,weight:100,factor:181,exponent:0)}
        print("PASS: integer-cost residual, ambiguity, changed input, exact source packing and rejection guards")
    }
}
