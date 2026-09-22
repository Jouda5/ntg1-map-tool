import Foundation
import CryptoKit

// v30 header-only selection before any reserved compressed contents are inspected.
@main struct NameReservationExport {
    static func digest(_ b: [UInt8]) -> String {
        SHA256.hash(data: Data(b)).map { String(format: "%02x", $0) }.joined()
    }
    static func main() throws {
        let args = Array(CommandLine.arguments.dropFirst())
        try demand(args.count == 2, "Usage: name-reservation-export ISO NEW_DIRECTORY")
        let output = URL(fileURLWithPath: args[1], isDirectory: true)
        try demand(!FileManager.default.fileExists(atPath: output.path), "Output exists")
        let disc = try Disc(url: URL(fileURLWithPath: args[0]))
        var inventory: [[String: Any]] = []
        var candidates: [(Item, Section, Int, Int)] = []
        for item in disc.members where item.kind == "xac" {
            let inspected = try disc.inspect(item)
            try demand(inspected.consumed == item.size, "Incomplete framing")
            for section in inspected.sections where section.name == "LOCAL POIS" {
                try demand(section.size >= 74, "Short POI header")
                let header = try disc.read(item.offset+section.offset+20, 54)
                try demand(uint(header, 0, 2, big: true) == 9, "Unsupported POI version")
                let count = uint(header, 4, big: true), size = uint(header, 12, big: true)
                inventory.append(["member": item.name, "declared_names": count, "encoded_size": size,
                                  "section_iso_offset": item.offset+section.offset])
                if item.name.hasSuffix("_1.xac") && !["ED722_VA01_1.xac", "ED722_MO00_1.xac"].contains(item.name) && count >= 100 {
                    candidates.append((item, section, count, size))
                }
            }
        }
        candidates.sort { a, b in a.2 == b.2 ? a.0.name < b.0.name : a.2 < b.2 }
        try demand(!candidates.isEmpty, "No reservation candidate")
        let (item, section, count, encodedSize) = candidates[0]
        let bytes = try disc.read(item.offset+section.offset, section.size)
        _ = try NameDecoder.table(Array(bytes.dropFirst(20)), section: section)
        let fixture: [String: Any] = ["member": item.name, "member_iso_offset": item.offset, "member_size": item.size,
                                     "member_sha256": digest(try disc.read(item.offset, item.size)), "section": section.name,
                                     "section_member_offset": section.offset, "section_iso_offset": item.offset+section.offset,
                                     "section_size": section.size, "section_sha256": digest(bytes),
                                     "section_hex": bytes.map { String(format: "%02x", $0) }.joined(),
                                     "declared_names": count, "encoded_size": encodedSize]
        let manifest: [String: Any] = ["iso": disc.url.path, "iso_size": disc.size,
                                      "verified_manifest_files": disc.verifiedMD5Count, "vendor_md5": disc.expectedMD5,
                                      "selection_rule": "Among detail-level-1 POI tables other than VA01/MO00 with at least 100 records, choose minimum (declared count, member name). Only header sizes/counts inspected before selection.",
                                      "reserved_member": item.name, "declared_names": count, "encoded_size": encodedSize,
                                      "section_sha256": digest(bytes), "catalog_count": inventory.count,
                                      "prior_use": "Other structural/geometry audits may include this member; this session reserves compressed content only. No claim of globally untouched source." ]
        try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        for (name, object) in [("inventory.json", inventory as Any), ("reserved.json", fixture as Any), ("manifest.json", manifest as Any)] {
            try JSONSerialization.data(withJSONObject: object, options: [.prettyPrinted, .sortedKeys]).write(to: output.appendingPathComponent(name), options: .withoutOverwriting)
        }
        print(String(data: try JSONSerialization.data(withJSONObject: manifest, options: [.sortedKeys, .prettyPrinted]), encoding: .utf8)!)
    }
}
