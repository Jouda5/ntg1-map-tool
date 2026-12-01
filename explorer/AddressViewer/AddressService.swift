import Foundation

protocol AddressDiscSource: AnyObject {
    var contentIsVerified: Bool { get }
    var members: [Item] { get }
    func read(_ start: Int, _ count: Int) throws -> [UInt8]
    func missing(_ start: Int, _ length: Int) -> Int
    func inspect(_ item: Item) throws -> Inspection
}
extension Disc: AddressDiscSource {}

struct AddressProvenance: Codable {
    let member: String
    let section: Int
    let runtimeVectorBase: Int
    let vectorCount: Int
    let table: String
    let tablePairISOOffset: Int
}

protocol AddressLookupSource {
    func lookup(streetIDs: [Int], number: Int) throws -> AddressSelection
}

final class DiscAddressReader: AddressLookupSource {
    let provenance: AddressProvenance
    private let reader: AddressPositionReader

    init(disc: AddressDiscSource, item: Item) throws {
        try demand(disc.contentIsVerified, "Address lookup requires a fully verified ISO")
        try demand(item.kind == "xac" && item.name.hasSuffix("_1.xac"), "Address lookup currently supports detailed (_1.xac) members")
        try demand(item.size >= 100 && disc.missing(item.offset, item.size) == 0, "Address member is truncated or has unresolved bytes")
        let member = try disc.read(item.offset, item.size)
        func tag(_ bytes: [UInt8]) -> String {
            String(decoding: bytes.prefix(16), as: UTF8.self).trimmingCharacters(in: CharacterSet(charactersIn: " \0"))
        }
        try demand(tag(member) == "XAC HEADER" && AddressBytes.read(member, 20) == 9, "Unsupported XAC header")
        let section = try AddressBytes.read(member, 76)
        let globals = disc.members.filter { $0.name == "ED722.xah" }
        try demand(globals.count == 1, "Expected one ED722 global member")
        let global = globals[0]
        let tables = try disc.inspect(global).sections.filter { $0.name == "XAC-STRUKTUR L1" }
        try demand(tables.count == 1 && tables[0].missing == 0, "Expected one intact L1 vector table")
        let table = tables[0]
        try demand(table.size >= 24 && (table.size-24) % 44 == 0, "Unsupported L1 table record layout")
        try demand(section < (table.size-24)/44, "Member section absent from L1 table")
        let start = global.offset+table.offset
        let header = try disc.read(start, 24)
        try demand(tag(header) == "XAC-STRUKTUR L1" && AddressBytes.read(header, 16, 4)+20 == table.size, "L1 table frame mismatch")
        let pairAt = start+24+44*section+16
        let pair = try disc.read(pairAt, 4)
        let count = try AddressBytes.read(pair, 0), base = try AddressBytes.read(pair, 2)
        let vectors = try disc.inspect(item).sections.filter { $0.name == "VEKTORBLOCK" }
        try demand(count > 0 && count == vectors.count, "L1 vector count disagrees with member")
        reader = try AddressPositionReader(member: member, runtimeVectorBase: base)
        provenance = AddressProvenance(member: item.name, section: section, runtimeVectorBase: base,
                                       vectorCount: count, table: "XAC-STRUKTUR L1", tablePairISOOffset: pairAt)
    }

    func lookup(streetIDs: [Int], number: Int) throws -> AddressSelection {
        try reader.lookup(streetIDs: streetIDs, number: number)
    }
}
