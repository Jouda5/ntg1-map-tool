import Foundation
import CryptoKit

@main struct NameKeyFixtureExport {
    static func digest(_ b: [UInt8]) -> String {
        SHA256.hash(data: Data(b)).map { String(format: "%02x", $0) }.joined()
    }
    static func main() throws {
        let args = Array(CommandLine.arguments.dropFirst())
        try demand(args.count == 3, "Usage: name-key-export ISO SELECTION NEW_DIRECTORY")
        let out = URL(fileURLWithPath: args[2], isDirectory: true)
        try demand(!FileManager.default.fileExists(atPath: out.path), "Output exists")
        let selectionData = try Data(contentsOf: URL(fileURLWithPath: args[1]))
        let selection = try JSONSerialization.jsonObject(with: selectionData) as! [String: Any]
        let requests = selection["members"] as! [[String: Any]]
        let disc = try Disc(url: URL(fileURLWithPath: args[0]))
        var files: [(String, [String: Any])] = [], summary: [[String: Any]] = []
        for request in requests {
            let name = request["member"] as! String, cohort = request["cohort"] as! String
            guard let item = disc.members.first(where: { $0.name == name }) else { throw ReadError.invalid("Missing member") }
            let inspection = try disc.inspect(item)
            try demand(inspection.consumed == item.size, "Incomplete member framing")
            guard let s = inspection.sections.first(where: { $0.name == "LOCAL POIS" }) else { throw ReadError.invalid("Missing POI section") }
            let b = try disc.read(item.offset+s.offset, s.size)
            let table = try NameDecoder.table(Array(b.dropFirst(20)), section: s)
            try demand(table.declaredNames == request["declared_names"] as! Int && table.encodedSize == request["encoded_size"] as! Int, "Selection header changed")
            let f: [String: Any] = ["member": name, "cohort": cohort, "member_iso_offset": item.offset, "member_size": item.size,
                                  "member_sha256": digest(try disc.read(item.offset, item.size)), "section": s.name,
                                  "section_member_offset": s.offset, "section_iso_offset": item.offset+s.offset,
                                  "section_size": s.size, "section_sha256": digest(b),
                                  "section_hex": b.map { String(format: "%02x", $0) }.joined(),
                                  "declared_names": table.declaredNames, "encoded_size": table.encodedSize]
            files.append((name+".json", f))
            summary.append(["member": name, "cohort": cohort, "declared_names": table.declaredNames, "section_sha256": digest(b)])
        }
        let manifest: [String: Any] = ["iso": disc.url.path, "iso_size": disc.size, "verified_manifest_files": disc.verifiedMD5Count,
                                      "vendor_md5": disc.expectedMD5, "selection_sha256": digest(Array(selectionData)), "fixtures": summary]
        try FileManager.default.createDirectory(at: out, withIntermediateDirectories: true)
        for (name, object) in files+[("manifest.json",manifest)] {
            try JSONSerialization.data(withJSONObject: object, options: [.sortedKeys,.prettyPrinted]).write(to: out.appendingPathComponent(name), options: .withoutOverwriting)
        }
        print("Exported \(files.count) selected POI sections after \(disc.verifiedMD5Count) manifest checks; reserved text not printed.")
    }
}
