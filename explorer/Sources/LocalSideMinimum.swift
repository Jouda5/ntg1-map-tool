import Foundation

// Numerical relationship only: no assignment of road/access semantics.
// Caller must establish the complete path and its side-link set independently.
enum LocalSideMinimum {
    static func decode(_ summaryWord:Int) throws -> Int? {
        try demand((0...0x7fff).contains(summaryWord),"Summary exceeds u15")
        let value=summaryWord&7
        return value==7 ? nil:value+1
    }
    static func replacing(in word:Int,minimum:Int?) throws -> Int {
        try demand((0...0x7fff).contains(word),"Summary exceeds u15")
        if let minimum {try demand((1...7).contains(minimum),"Side minimum zero or out-of-range is unsupported")}
        return (word&0x7ff8)|(minimum.map{$0-1} ?? 7)
    }
    static func fromSideAttributes(_ attributes:[Int]) throws -> Int? {
        try demand(attributes.allSatisfy{(0...0xffffffff).contains($0)},"Invalid expanded side attribute")
        guard let value=attributes.map({$0&7}).min() else {return nil}
        try demand(value>0,"Side value zero has no established encoding")
        return value
    }
    static func selfTest() throws {
        try demand(decode(0x1082)==3 && decode(0x10a5)==6 && decode(0x10a7)==nil,"DE1W/FR01 and absent-side representations")
        for minimum in 1...7 {
            let changed=try replacing(in:0x7fff,minimum:minimum)
            try demand(decode(changed)==minimum && changed&0x7ff8==0x7ff8,"Field inverse preserves every other summary bit")
        }
        try demand(replacing(in:0x1082,minimum:nil)==0x1087,"Clearing side field preserves other values")
        try demand(fromSideAttributes([0x123,0x234,0x343])==3 && fromSideAttributes([])==nil,"Minimum uses low three bits, preserves multiplicity neutrality")
        func rejects(_ body:() throws -> Void) throws {do {try body()} catch {return};throw ReadError.invalid("Expected field rejection")}
        try rejects{_ = try decode(0x8000)}
        try rejects{_ = try replacing(in:0,minimum:0)}
        try rejects{_ = try fromSideAttributes([8])}
        try rejects{_ = try fromSideAttributes([-1])}
        print("PASS: side minimum decoding, changed-field inverse, sentinel, masks and unsupported zero")
    }
}
