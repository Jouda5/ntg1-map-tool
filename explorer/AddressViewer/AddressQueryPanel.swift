import SwiftUI

struct AddressQueryPanel: View {
    @ObservedObject var model: AddressQueryModel
    var body: some View {
        VStack(alignment: .leading, spacing: 5) {
            HStack {
                Text("Street ID")
                TextField("Street ID", text: $model.streetID).frame(width: 72)
                    .accessibilityLabel("Address street ID").onSubmit { model.locate() }
                Text("House number")
                TextField("Optional", text: $model.number).frame(width: 78)
                    .accessibilityLabel("Address house number").onSubmit { model.locate() }
                Button("Locate address") { model.locate() }.disabled(!model.available || model.busy)
                Button("Clear address") { model.clear() }
                if model.busy { ProgressView().controlSize(.small) }
                Spacer(minLength: 0)
            }
            Text(model.message).font(.caption).textSelection(.enabled)
                .accessibilityElement(children:.ignore).accessibilityLabel(model.message)
                .accessibilityIdentifier("address-query-status").id(model.message)
        }.font(.callout)
    }
}
