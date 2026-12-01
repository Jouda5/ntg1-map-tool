import Foundation

private final class FakeDisc: AddressDiscSource {
    var contentIsVerified = true
    var member: [UInt8]
    var table: [UInt8]
    var damage = false
    var omitTable = false
    var members: [Item]
    let item: Item
    init() throws {
        member = Array(try Data(contentsOf: URL(fileURLWithPath: "outputs/member-repacker-v16/ED722_VA01_1.xac")))
        table = Array(try Data(contentsOf: URL(fileURLWithPath: "outputs/rea-trailer-table-origin-2026-10-22/XAC-STRUKTUR_L1.bin")))
        item = Item(id:"va",name:"ED722_VA01_1.xac",parent:"test",offset:0,size:member.count,directoryOffset:0,storedWord:nil,missing:0)
        let global = Item(id:"global",name:"ED722.xah",parent:"test",offset:200000,size:table.count,directoryOffset:0,storedWord:nil,missing:0)
        members = [item, global]
    }
    func read(_ start: Int, _ count: Int) throws -> [UInt8] {
        let bytes = start >= 200000 ? table : member, at = start >= 200000 ? start-200000 : start
        try demand(at >= 0 && at <= bytes.count && count <= bytes.count-at, "Fake read outside input")
        return Array(bytes[at..<at+count])
    }
    func missing(_ start: Int, _ length: Int) -> Int { damage ? 1 : 0 }
    func inspect(_ item: Item) throws -> Inspection {
        if item.id == "global" {
            return Inspection(sections: omitTable ? [] : [Section(name:"XAC-STRUKTUR L1",offset:0,size:table.count,versionWord:256,missing:damage ? 1 : 0)])
        }
        var at = 0, sections: [Section] = []
        while at < member.count {
            let size = try AddressBytes.read(member, at+16, 4)+20
            try demand(at+size <= member.count, "Fake frame extent")
            let name = String(decoding: member[at..<at+16], as: UTF8.self).trimmingCharacters(in:.whitespaces)
            sections.append(Section(name:name,offset:at,size:size,versionWord:0,missing:0)); at += size
        }
        return Inspection(sections:sections,consumed:at)
    }
}

private final class Counter {
    let lock = NSLock()
    private var value = 0
    func increment() { lock.lock(); value += 1; lock.unlock() }
    var count: Int { lock.lock(); defer { lock.unlock() }; return value }
}
private final class Gate {
    let entered = Counter()
    let semaphore = DispatchSemaphore(value:0)
    func wait() throws {
        entered.increment()
        try demand(semaphore.wait(timeout:.now()+10) == .success, "Test gate timeout")
    }
}
private struct StubSource: AddressLookupSource {
    var gate: Gate?
    var fail = false
    func lookup(streetIDs: [Int], number: Int) throws -> AddressSelection {
        if let gate { try gate.wait() }
        if fail { throw ReadError.invalid("Controlled failure") }
        var result = AddressSelection(requestedHouseNumber:number,selection:number > 0 ? "house-number" : "street-association")
        if number == 404 { return result }
        result.status=0; result.index=0; result.reference=123
        result.queriedStreetID=streetIDs[0]; result.nativeX=12; result.nativeY=34
        result.nativeScale=1; result.pointHex="0000000c0000002200000001"
        return result
    }
}

@main struct AddressServiceTests {
    @MainActor private static func waitUntilEntered(_ gate: Gate) async throws {
        for _ in 0..<2000 {
            if gate.entered.count > 0 { return }
            try await Task.sleep(nanoseconds:1_000_000)
        }
        throw ReadError.invalid("Worker never entered")
    }
    static func refuse(_ body: () throws -> Void) throws {
        do { try body() } catch { return }
        throw ReadError.invalid("Expected refusal")
    }
    @MainActor static func main() async {
        var completed: [String] = []
        do {
            let fake = try FakeDisc(), service = try DiscAddressReader(disc:fake,item:fake.item)
            let hit = try service.lookup(streetIDs:[18],number:1)
            try demand(hit.reference == 0xfcd503f0 && hit.roadRecordOffset == 1388 && hit.nativeX == 896904 && hit.nativeY == 4656054, "Service result")
            try demand(service.provenance.runtimeVectorBase == 64725 && service.provenance.vectorCount == 3 && service.provenance.tablePairISOOffset == 200000+24+44*2904+16, "Actual table provenance")
            completed.append("service actual table provenance and physical road")
            fake.contentIsVerified=false
            try refuse { _ = try DiscAddressReader(disc:fake,item:fake.item) }
            fake.contentIsVerified=true; fake.damage=true
            try refuse { _ = try DiscAddressReader(disc:fake,item:fake.item) }
            completed.append("unverified and damaged source refusal")
            for mutation in 0..<7 {
                let source = try FakeDisc()
                switch mutation {
                case 0: source.members.removeLast()
                case 1: source.members.append(source.members.last!)
                case 2: source.omitTable=true
                case 3: source.table[16...19]=[0,0,0,0]
                case 4: source.table[24+44*2904+16]=0; source.table[24+44*2904+17]=2
                case 5: source.table[24+44*2904+18]=0
                default: source.member[76]=255; source.member[77]=255
                }
                try refuse { _ = try DiscAddressReader(disc:source,item:source.item) }
            }
            completed.append("missing duplicate malformed count base and section table refusals")
            let unsupported=Item(id:"other",name:"ED722_VA01_2.xac",parent:"test",offset:0,size:fake.item.size,directoryOffset:0,storedWord:nil,missing:0)
            try refuse { _ = try DiscAddressReader(disc:fake,item:unsupported) }
            completed.append("unsupported member refusal")

            let model=AddressQueryModel(), loads=Counter()
            model.configure(loader:{ loads.increment(); return StubSource() })
            model.streetID="0x12"; model.number="1"
            await model.locate()?.value
            try demand(model.result?.queriedStreetID == 18 && !model.busy, "Query publication")
            model.number=""
            try demand(model.result == nil, "Input edit clears result")
            await model.locate()?.value
            try demand(model.result?.requestedHouseNumber == 0 && loads.count == 1, "Blank fallback and cache")
            completed.append("query publication blank fallback input clearing and per-context cache")
            model.number="404"; await model.locate()?.value
            try demand(model.result == nil && model.message == "No matching address in this map.", "Miss output clearing")
            completed.append("miss clears outputs")
            for (street,number) in [("-1","1"),("65536","1"),("18","2147483648"),("18","-2147483649"),("","1"),("18","1.5")] {
                model.streetID=street; model.number=number
                try demand(model.locate() == nil && model.result == nil && !model.busy, "Invalid query refusal")
            }
            completed.append("input range and syntax refusal")

            for scenario in ["clear", "edit", "context", "newer", "late-error"] {
                let gate=Gate()
                model.configure(loader:{ StubSource(gate:gate,fail:scenario == "late-error") })
                model.streetID="18"; model.number="1"
                let old=model.locate()!
                try await waitUntilEntered(gate)
                if scenario == "edit" { model.number="2" }
                else if scenario == "clear" { model.clear() }
                else {
                    model.configure(loader:{ StubSource() })
                    if scenario != "context" { model.number="3"; await model.locate()?.value }
                }
                let message=model.message
                gate.semaphore.signal(); await old.value
                try demand(model.message == message && !model.busy, "Stale completion must not publish: \(scenario)")
                if scenario == "newer" || scenario == "late-error" {
                    try demand(model.result?.requestedHouseNumber == 3, "New query survives old completion")
                } else { try demand(model.result == nil, "Stale result suppressed") }
                completed.append("stale completion: \(scenario)")
            }
            let gate=Gate(), attempts=Counter()
            model.configure(loader:{
                attempts.increment()
                return StubSource(gate:attempts.count == 1 ? gate : nil)
            })
            model.number="1"
            let earlier=model.locate()!
            try await waitUntilEntered(gate)
            model.number="2"; await model.locate()?.value
            gate.semaphore.signal(); await earlier.value
            try demand(model.result?.requestedHouseNumber == 2 && attempts.count == 2 && !model.busy, "Newer query in same context survives earlier completion")
            completed.append("same-context overlapping query precedence")
            model.configure(loader:{ throw ReadError.invalid("Controlled loader failure") })
            await model.locate()?.value
            try demand(model.result == nil && !model.busy && model.message.contains("Controlled loader failure"), "Loader error visible")
            model.configure(loader:nil)
            try demand(!model.available && model.locate() == nil, "Unavailable context")
            completed.append("loader error and unavailable context")
            let data=try JSONSerialization.data(withJSONObject:["verified":true,"checks":completed,"checkCount":completed.count],options:[.prettyPrinted,.sortedKeys])
            print(String(decoding:data,as:UTF8.self))
        } catch {
            fputs("FAIL after \(completed): \(error)\n",stderr)
            exit(1)
        }
    }
}
