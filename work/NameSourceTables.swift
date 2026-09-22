import Foundation
import CryptoKit

// Bounded independent source-association probe following frozen v31 validation.
// Hypothesis: global ZF-LTMAP/ZF-TOKEN may define text transforms. No edits to
// v31 rules are made from these bytes; preserve a negative result if unrelated.
@main struct NameSourceTables {
    static func main() throws {
        let args = Array(CommandLine.arguments.dropFirst())
        try demand(args.count == 2, "Usage: name-source-tables ISO NEW_OUTPUT")
        let out = URL(fileURLWithPath: args[1])
        try demand(!FileManager.default.fileExists(atPath: out.path), "Output exists")
        let disc = try Disc(url: URL(fileURLWithPath: args[0]))
        guard let item = disc.members.first(where: { $0.name == "ED722.xah" }) else { throw ReadError.invalid("Missing global header") }
        let inspection = try disc.inspect(item)
        try demand(inspection.consumed == item.size, "Incomplete global framing")
        var sections: [[String: Any]] = []
        for section in inspection.sections where ["ZF-LTMAP","ZF-TOKEN"].contains(section.name) {
            let raw = try disc.read(item.offset+section.offset, section.size)
            sections.append(["name": section.name, "member_offset": section.offset, "iso_offset": item.offset+section.offset,
                             "size": section.size, "sha256": SHA256.hash(data: Data(raw)).map { String(format:"%02x",$0) }.joined(),
                             "hex": raw.map { String(format:"%02x",$0) }.joined()])
            print("\(section.name): \(section.size) bytes at member +\(section.offset), ISO \(item.offset+section.offset)")
        }
        let result: [String: Any] = ["iso": disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,
                                     "member": item.name,"member_iso_offset":item.offset,"sections":sections,
                                     "hypothesis":"Source-associated global text transforms; section name alone is not a semantic proof."]
        try JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted,.sortedKeys]).write(to: out, options: .withoutOverwriting)
    }
}
