import Foundation

@main struct AddressDiscAudit {
    struct Query: Decodable { let member: String; let streetIDs: [Int]; let number: Int }
    struct Result: Encodable { let member: Item; let provenance: AddressProvenance; let result: AddressSelection }
    struct Report: Encodable { let path: String; let size: Int; let verifiedMD5Count: Int; let results: [Result] }
    static func main() throws {
        guard CommandLine.arguments.count == 3 else { throw ReadError.invalid("Usage: address-disc-audit ISO QUERIES_JSON") }
        let queries = try JSONDecoder().decode([Query].self,from:Data(contentsOf:URL(fileURLWithPath:CommandLine.arguments[2])))
        let disc = try Disc(url:URL(fileURLWithPath:CommandLine.arguments[1]))
        var sources: [String: DiscAddressReader] = [:], results: [Result] = []
        for query in queries {
            let candidates=disc.members.filter{$0.name == query.member}
            try demand(candidates.count == 1,"Unique address member required")
            let item=candidates[0]
            let source = try sources[item.id] ?? DiscAddressReader(disc:disc,item:item)
            sources[item.id]=source
            results.append(Result(member:item,provenance:source.provenance,result:try source.lookup(streetIDs:query.streetIDs,number:query.number)))
        }
        let report=Report(path:disc.url.path,size:disc.size,verifiedMD5Count:disc.verifiedMD5Count,results:results)
        let encoder=JSONEncoder();encoder.outputFormatting=[.prettyPrinted,.sortedKeys]
        print(String(decoding:try encoder.encode(report),as:UTF8.self))
    }
}
