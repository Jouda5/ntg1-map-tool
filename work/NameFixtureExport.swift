import Foundation
import CryptoKit

// Research export only: uses the production source-admission and framing rules.
// Never opens a source for writing and refuses to overwrite derived evidence.
@main struct NameFixtureExport {
    static func digest(_ bytes: [UInt8]) -> String {
        SHA256.hash(data: Data(bytes)).map { String(format: "%02x", $0) }.joined()
    }
    static func main() throws {
        let args = Array(CommandLine.arguments.dropFirst())
        try demand(args.count == 2, "Usage: name-fixture-export ISO NEW_OUTPUT_DIRECTORY")
        let destination = URL(fileURLWithPath: args[1], isDirectory: true)
        try demand(!FileManager.default.fileExists(atPath: destination.path), "Output already exists")
        let disc = try Disc(url: URL(fileURLWithPath: args[0]))
        var fixtures: [(String, Data)] = [], inventory: [[String: Any]] = []
        for name in ["ED722_VA01_1.xac", "ED722_MO00_1.xac"] {
            guard let item = disc.members.first(where: { $0.name == name }) else { throw ReadError.invalid("Missing member") }
            let inspection = try disc.inspect(item)
            try demand(inspection.consumed == item.size, "Incomplete member framing")
            let vectors = inspection.sections.filter { $0.name == "VEKTORBLOCK" }.map(\.offset)
            for section in inspection.sections where ["ZE-NAMEN", "LOCAL POIS"].contains(section.name) {
                let bytes = try disc.read(item.offset + section.offset, section.size)
                let payload = Array(bytes.dropFirst(20))
                let table = try NameDecoder.table(payload, section: section)
                let street = section.name == "ZE-NAMEN"
                let associations = street ? try NameDecoder.associations(payload, sectionOffset: section.offset, vectorOffsets: vectors) : nil
                let filename = name + (street ? ".streets.json" : ".pois.json")
                var row: [String: Any] = [
                    "member": name, "member_iso_offset": item.offset, "member_size": item.size,
                    "member_sha256": digest(try disc.read(item.offset, item.size)),
                    "section": section.name, "section_member_offset": section.offset,
                    "section_iso_offset": item.offset + section.offset, "section_size": section.size,
                    "section_sha256": digest(bytes), "section_hex": bytes.map { String(format: "%02x", $0) }.joined(),
                    "declared_names": table.declaredNames, "encoded_size": table.encodedSize,
                    "vector_offsets": vectors
                ]
                if let associations = associations {
                    row["associations"] = try JSONSerialization.jsonObject(with: JSONEncoder().encode(associations))
                }
                fixtures.append((filename, try JSONSerialization.data(withJSONObject: row, options: [.sortedKeys, .prettyPrinted])))
                inventory.append(["fixture": filename, "declared_names": table.declaredNames,
                                  "encoded_size": table.encodedSize, "section_sha256": digest(bytes)])
            }
        }
        let manifest: [String: Any] = ["iso": disc.url.path, "iso_size": disc.size,
                                     "verified_manifest_files": disc.verifiedMD5Count,
                                     "vendor_md5": disc.expectedMD5, "fixtures": inventory]
        try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
        for (name, data) in fixtures { try data.write(to: destination.appendingPathComponent(name), options: .withoutOverwriting) }
        try JSONSerialization.data(withJSONObject: manifest, options: [.sortedKeys, .prettyPrinted]).write(to: destination.appendingPathComponent("manifest.json"), options: .withoutOverwriting)
        print(String(data: try JSONSerialization.data(withJSONObject: manifest, options: [.sortedKeys, .prettyPrinted]), encoding: .utf8)!)
    }
}
