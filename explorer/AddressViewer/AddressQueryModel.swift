import Foundation
import Combine

@MainActor final class AddressQueryModel: ObservableObject {
    @Published var streetID = "" { didSet { clear() } }
    @Published var number = "" { didSet { clear() } }
    @Published private(set) var result: AddressSelection?
    @Published private(set) var message = "Enter a street ID; leave the number blank for a street point."
    @Published private(set) var busy = false
    @Published private(set) var available = false
    @Published private(set) var revision = UUID()
    private var loader: (() throws -> AddressLookupSource)?
    private var cached: AddressLookupSource?

    func configure(loader: (() throws -> AddressLookupSource)?) {
        self.loader = loader
        cached = nil
        available = loader != nil
        clear()
    }

    func clear() {
        revision = UUID()
        result = nil
        busy = false
        message = available ? "Enter a street ID; leave the number blank for a street point." : "Choose a detailed map to locate an address."
    }

    @discardableResult func locate() -> Task<Void, Never>? {
        clear()
        guard let loader else { return nil }
        let streetText = streetID.trimmingCharacters(in: .whitespacesAndNewlines)
        let numberText = number.trimmingCharacters(in: .whitespacesAndNewlines)
        let street = streetText.lowercased().hasPrefix("0x") ? Int(streetText.dropFirst(2), radix: 16) : Int(streetText)
        guard let street, (0...65535).contains(street),
              let query = numberText.isEmpty ? 0 : Int(numberText), (-0x80000000...0x7fffffff).contains(query) else {
            message = "Enter a street ID from 0 to 65535 and a whole house number, or leave the number blank."
            return nil
        }
        let token = revision, prior = cached
        busy = true
        message = "Locating address…"
        return Task {
            do {
                let (source, selection) = try await Task.detached {
                    let source = try prior ?? loader()
                    return (source, try source.lookup(streetIDs: [street], number: query))
                }.value
                guard token == revision else { return }
                cached = source
                busy = false
                if selection.status == 0 {
                    result = selection
                    let x = Int(Int32(bitPattern: UInt32(selection.nativeX!)))
                    let y = Int(Int32(bitPattern: UInt32(selection.nativeY!)))
                    message = "\(query > 0 ? "Address" : "Street point") · road \(String(format: "%08X", selection.reference)) · point (\(x), \(y))"
                } else {
                    message = "No matching address in this map."
                }
            } catch {
                guard token == revision else { return }
                busy = false
                message = "Address unavailable: \(error.localizedDescription)"
            }
        }
    }
}
