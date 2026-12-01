import Foundation

// Standalone JSON-lines adapter for independent native-reader checks.
@main struct HouseNumericAudit {
    static func main() throws {
        while let line = readLine() {
            do {
                let request = try JSONSerialization.jsonObject(with: Data(line.utf8)) as! [String: Any]
                let frame = (request["frame"] as! [Int]).map { UInt8($0) }
                let result = try HouseNumericReader.read(frame, streetID: request["street"] as! Int)
                let encoded = try JSONEncoder().encode(result)
                var response = try JSONSerialization.jsonObject(with: encoded) as! [String: Any]
                if let queries = request["queries"] as? [Int] {
                    response["membership"] = queries.map { n in result.groups.contains { $0.left.contains(n) || $0.right.contains(n) } }
                }
                let output = try JSONSerialization.data(withJSONObject: response)
                print(String(decoding: output, as: UTF8.self))
            } catch {
                let data = try JSONSerialization.data(withJSONObject: ["error": String(describing: error)])
                print(String(decoding: data, as: UTF8.self))
            }
        }
    }
}
