import Foundation

// JSON lines audit entry point; compiled separately from the viewer's @main.
@main struct AddressAudit {
    struct Request: Decodable {
        let action: String
        let memberPath: String?
        let memberHex: String?
        let runtimeVectorBase: Int?
        let knownMissingBlocks: [Int]?
        let streetIDs: [Int]?
        let number: Int?
        let vectorHex: String?
        let sourceOffset: Int?
        let targetOffset: Int?
        let primaryHex: String?
        let secondaryHex: String?
    }
    static func bytes(_ text: String?) throws -> [UInt8] {
        guard let text = text, text.utf8.count % 2 == 0 else { throw AddressReadError.invalid("Expected complete hex bytes") }
        let characters = Array(text.utf8)
        return try stride(from: 0, to: characters.count, by: 2).map { at in
            guard let byte = UInt8(String(decoding: characters[at..<at+2], as: UTF8.self), radix: 16) else {
                throw AddressReadError.invalid("Invalid hex byte")
            }
            return byte
        }
    }
    static func main() {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        while let line = readLine() {
            do {
                let request = try JSONDecoder().decode(Request.self, from: Data(line.utf8))
                switch request.action {
                case "lookup":
                    let member: [UInt8]
                    if let path = request.memberPath {
                        let url = URL(fileURLWithPath: path)
                        let size = try FileManager.default.attributesOfItem(atPath: path)[.size] as? NSNumber
                        try AddressBytes.require(size != nil && size!.intValue <= 64*1024*1024, "Audit input must be a bounded member")
                        member = Array(try Data(contentsOf: url))
                    } else { member = try bytes(request.memberHex) }
                    guard let base = request.runtimeVectorBase, let ids = request.streetIDs, let number = request.number else {
                        throw AddressReadError.invalid("Explicit runtime base, candidates and number required")
                    }
                    let reader = try AddressPositionReader(member: member, runtimeVectorBase: base, knownMissingBlocks: Set(request.knownMissingBlocks ?? []))
                    let result = try reader.lookup(streetIDs: ids, number: number)
                    print(String(decoding: try encoder.encode(result), as: UTF8.self))
                case "points":
                    guard let sourceAt = request.sourceOffset, let targetAt = request.targetOffset else { throw AddressReadError.invalid("Point offsets required") }
                    let vector = try bytes(request.vectorHex)
                    let source = try AddressBytes.point(vector, sourceAt), target = try AddressBytes.point(vector, targetAt)
                    let result = ["sourcePointHex": AddressBytes.hex(source), "targetPointHex": AddressBytes.hex(target),
                                  "pointHex": AddressBytes.hex(try AddressBytes.midpoint(target, source))]
                    print(String(decoding: try encoder.encode(result), as: UTF8.self))
                case "midpoint":
                    let result = try AddressBytes.midpoint(bytes(request.primaryHex), bytes(request.secondaryHex))
                    print(String(decoding: try encoder.encode(["pointHex": AddressBytes.hex(result)]), as: UTF8.self))
                default: throw AddressReadError.invalid("Unknown audit action")
                }
            } catch {
                let data = try! encoder.encode(["error": error.localizedDescription])
                print(String(decoding: data, as: UTF8.self))
            }
        }
    }
}
