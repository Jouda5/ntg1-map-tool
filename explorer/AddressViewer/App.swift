import SwiftUI
import AppKit
import Combine

@MainActor final class Explorer: ObservableObject {
    let address = AddressQueryModel()
    private var addressObserver: AnyCancellable?
    init() {
        addressObserver = address.objectWillChange.sink { [weak self] _ in self?.objectWillChange.send() }
    }
    func configureAddress() {
        guard let d = disc, let item = selected, item.name.hasSuffix("_1.xac") else {
            address.configure(loader: nil); return
        }
        address.configure(loader: { try DiscAddressReader(disc: d, item: item) })
    }
    private let lastISOPathKey = "lastISOPath"
    @Published var disc: Disc?
    @Published var selection: String?
    @Published var search = ""
    @Published var group = "All internal files"
    @Published var sections: [Section] = []
    @Published var sectionNote = ""
    @Published var page = "0"
    @Published var hexText = ""
    @Published var strings: [StringHit] = []
    @Published var message = "Open a fully verified ISO to begin."
    @Published var busy = false
    @Published var tab = "Map"
    @Published var geometry: DecodedMap?
    @Published var geometryBusy = false
    @Published var neighborMaps: [NeighborMap] = []
    @Published var neighborNote = ""
    @Published var neighborsBusy = false
    @Published var nameTables:[NameTable]=[]
    @Published var nameNote=""
    @Published var tileDirectory:TileDirectory?
    @Published var directoryNote=""
    @Published var globalPOIs:[MapPOI]=[]
    @Published var costTables:CostTables?
    @Published var partitions:VectorBlockPartitions?
    @Published var featureNote=""
    var geometryGeneration=UUID()
    var selected: Item? { disc.flatMap { d in (d.members+d.containers).first {$0.id==selection} } }
    var items: [Item] {
        guard let d=disc else{return []}
        return (group == "ISO files" ? d.containers : d.members).filter {
            (group == "ISO files" || group == "All internal files" || $0.parent==group) &&
            search.isEmpty || $0.name.localizedCaseInsensitiveContains(search)
        }
    }
    /// Keeps the current file visible in the sidebar when it was selected from
    /// outside that list, such as by opening a neighboring map tile.
    func revealSelection() {
        guard let selection, !items.contains(where: {$0.id == selection}) else { return }
        group = "All internal files"
        search = ""
    }
    func load(_ url: URL, map: URL? = nil) {
        address.configure(loader: nil)
        busy=true;message="Reading ISO and archive directories…"
        Task {
            do {
                let (d,directory,note,pois,costs,features)=try await Task.detached {
                    let d=try Disc(url:url,mapURL:map)
                    var directory:TileDirectory?,note="",features="",pois:[MapPOI]=[],costs:CostTables?
                    do {directory=try TileDirectory.decode(d)} catch {note=error.localizedDescription}
                    do {pois=try POIDecoder.global(d)} catch {features+="Global POIs: \(error.localizedDescription)\n"}
                    do {costs=try CostTables.decode(d)} catch {features+="Cost tables: \(error.localizedDescription)\n"}
                    return (d,directory,note,pois,costs,features)
                }.value
                tileDirectory=directory;directoryNote=note
                globalPOIs=pois;costTables=costs;featureNote=features
                disc=d;selection=nil;group="All internal files";search=""
                selection=d.members.first(where:{$0.name=="ED722_MO00_1.xac"})?.id ?? d.members.first?.id
                UserDefaults.standard.set(url.standardizedFileURL.resolvingSymlinksInPath().path, forKey:lastISOPathKey)
                message="Verified \(d.verifiedMD5Count) MD5-protected ISO files; loaded \(d.members.count) internal files."
                refresh()
            } catch {message=error.localizedDescription;configureAddress()}
            busy=false
        }
    }
    func chooseISO() {
        let p=NSOpenPanel();p.allowedFileTypes=["iso"];p.canChooseDirectories=false
        if p.runModal() == .OK, let url=p.url {load(url)}
    }
    func startupISOURL() -> URL? {
        let fm=FileManager.default
        var candidates:[URL]=[]
        if let path=UserDefaults.standard.string(forKey:lastISOPathKey) {
            candidates.append(URL(fileURLWithPath:path))
        }
        let base=Bundle.main.bundleURL.deletingLastPathComponent().deletingLastPathComponent()
        candidates += [base.appendingPathComponent("dvd-recovery_clean/ntg1.iso"),base.appendingPathComponent("ntg1.iso"),URL(fileURLWithPath:fm.currentDirectoryPath).appendingPathComponent("ntg1.iso")]
        return candidates.first(where:{fm.fileExists(atPath:$0.path)})
    }
    func refresh() {
        configureAddress()
        page="0";sections=[];strings=[];hexText="";nameTables=[];nameNote="";partitions=nil
        geometry=nil;geometryBusy=false;geometryGeneration=UUID()
        neighborMaps=[];neighborNote="";neighborsBusy=false
        guard let d=disc,let item=selected else{return}
        do {let s=try d.inspect(item);sections=s.sections;sectionNote=s.explanation;try readPage()} catch {message=error.localizedDescription}
        do {nameTables=try NameDecoder.decode(d,item)} catch {nameNote=error.localizedDescription}
        if item.kind=="xac" {do {partitions=try VectorBlockPartitions.decode(d,item)} catch {sectionNote+="\nVector partitions: \(error.localizedDescription)"}}
        let generation=geometryGeneration
        let costs=costTables
        let neighborNames=tileDirectory?.directMembers(for:item.name) ?? []
        neighborNote=tileDirectory == nil ? "Neighbors unavailable: " + directoryNote : ""
        geometryBusy=true
        Task {
            do {
                let decoded=try await Task.detached {var map=try GeometryDecoder.decode(d,item);costs?.attach(to:&map);return map}.value
                guard geometryGeneration==generation else{return}
                geometry=decoded
                geometryBusy=false
                neighborsBusy = !neighborNames.isEmpty
                // Publish sparse context first, then each remaining tile as it finishes.
                // Each decode stays off the main actor, so map interactions remain available.
                let orderedNames=neighborNames.filter{$0.hasSuffix("_2.xac")} + neighborNames.filter{!$0.hasSuffix("_2.xac")}
                for name in orderedNames {
                    guard geometryGeneration==generation else{return}
                    guard let member=d.members.first(where:{$0.name==name}) else {continue}
                    let (layer,note)=await Task.detached { () -> (NeighborMap?,String?) in
                        do {
                            var map=try GeometryDecoder.decode(d,member)
                            costs?.attach(to:&map)
                            var note:String?
                            if map.points.isEmpty || map.skippedBlocks>0 || map.skippedNodes>0 {
                                note="\(name): \(map.points.count) nodes, \(map.skippedBlocks) omitted blocks, \(map.skippedNodes) omitted nodes"
                            }
                            // Context layers need geometry only, not inspection/name metadata.
                            map.records=[];map.nameAssociations=nil
                            return (NeighborMap(name:name,map:map),note)
                        } catch {return (nil,"\(name): \(error.localizedDescription)")}
                    }.value
                    guard geometryGeneration==generation else{return}
                    if let layer {neighborMaps.append(layer)}
                    if let note {neighborNote += (neighborNote.isEmpty ? "" : "\n") + note}
                }
                neighborsBusy=false
            } catch {if geometryGeneration==generation {message=error.localizedDescription}}
            if geometryGeneration==generation {geometryBusy=false}
        }
    }
    func readPage() throws {
        guard let d=disc, let item=selected else{return}
        let text=page.trimmingCharacters(in:.whitespaces)
        guard let p=text.lowercased().hasPrefix("0x") ? Int(text.dropFirst(2),radix:16) : Int(text), p>=0 && p<item.size else {throw ReadError.invalid("Enter a file offset between 0 and \(max(0,item.size-1)), in decimal or 0x hex.")}
        let bytes=try d.read(item.offset+p,min(512,item.size-p));var lines:[String]=[]
        for row in stride(from:0,to:bytes.count,by:16) {
            let chunk=Array(bytes[row..<min(row+16,bytes.count)])
            let hx=chunk.enumerated().map {d.missing(item.offset+p+row+$0.offset,1)>0 ? "??" : String(format:"%02X",$0.element)}.joined(separator:" ")
            let asc=chunk.enumerated().map {d.missing(item.offset+p+row+$0.offset,1)>0 ? "?" : ($0.element>=32 && $0.element<=126 ? String(UnicodeScalar($0.element)) : ".")}.joined()
            lines.append(String(format:"%08llX  ",Int64(p+row))+hx.padding(toLength:47,withPad:" ",startingAt:0)+"  "+asc)
        }
        hexText=lines.joined(separator:"\n")
        strings=try d.strings(item,offset:p)
    }
    func go(_ p: Int) {page=String(p);do {try readPage()}catch {message=error.localizedDescription}}
    func verify() {
        guard let d=disc,let item=selected else{return};busy=true;message="Computing MD5 of \(item.name)…"
        Task {
            do {let h=try await Task.detached {try d.md5(item)}.value
                if item.parent.isEmpty,let e=d.expectedMD5[item.name.lowercased()] {message="\(item.name): \(h == e ? "MATCH" : "MISMATCH") · MD5 \(h) · expected \(e)"}
                else {message="\(item.name) MD5: \(h). No reference hash is available for this internal file."}
            }catch {message=error.localizedDescription};busy=false
        }
    }
    func extract() {
        guard let d=disc,let item=selected else{return}
        let panel=NSSavePanel();panel.nameFieldStringValue=(item.name as NSString).lastPathComponent
        panel.message="Export a copy from the verified source. Existing files will not be overwritten."
        if panel.runModal() == .OK,let url=panel.url {
            busy=true
            Task {do {try await Task.detached {try d.extract(item,to:url)}.value;message="Extracted \(item.name) to \(url.path)."}catch{message=error.localizedDescription};busy=false}
        }
    }
    func exportGeometry() {
        guard let geometry=geometry,let item=selected,let d=disc else{return}
        let panel=NSSavePanel();panel.nameFieldStringValue=item.name+".geometry.json"
        panel.message="Native database coordinates with source offsets. This is not GeoJSON or a navigation-ready map."
        if panel.runModal() == .OK,let url=panel.url {
            do {
                struct Export: Encodable {let sourceISO:String;let sourceMap:String;let member:Item;let geometry:DecodedMap;let globalPOIs:[MapPOI]}
                let encoder=JSONEncoder();encoder.outputFormatting=[.prettyPrinted,.sortedKeys]
                let data=try encoder.encode(Export(sourceISO:d.url.path,sourceMap:d.mapURL?.path ?? "none",member:item,geometry:geometry,globalPOIs:globalPOIs))
                try data.write(to:url,options:.withoutOverwriting)
                message="Exported decoded geometry and provenance to \(url.path)."
            }catch {message=error.localizedDescription}
        }
    }
}

struct ContentView: View {
    @StateObject var model=Explorer()
    var body: some View {
        VStack(spacing:0) {
            HStack(spacing:16) {
                Image(systemName:"externaldrive.fill").font(.largeTitle).foregroundStyle(.cyan)
                VStack(alignment:.leading,spacing:4) {
                    Text("NTG1 Explorer").font(.title2.bold())
                    Text(model.disc?.url.path ?? "Navigation database research").font(.caption).foregroundStyle(.secondary).textSelection(.enabled)
                }
                Spacer()
                if model.busy {ProgressView().controlSize(.small)}
                Button("Open ISO…",action:model.chooseISO).disabled(model.busy)
            }.padding(20)
            Divider()
            if let d=model.disc {
                HStack(spacing:28) {
                    metric("INTERNAL FILES",String(d.members.count))
                    metric("ISO SIZE",pretty(d.size))
                    metric("MD5 VERIFIED",String(d.verifiedMD5Count))
                    metric("INTEGRITY","VALID")
                    Spacer()
                    Text("Read-only source").foregroundStyle(.cyan)
                }.padding(.horizontal,20).padding(.vertical,14).background(Color.cyan.opacity(0.06))
                HSplitView {
                    VStack(alignment:.leading,spacing:12) {
                        Picker("Archive",selection:$model.group) {
                            Text("All internal files").tag("All internal files")
                            Text("ISO files / checksums").tag("ISO files")
                            ForEach(d.containers.filter {c in d.members.contains{$0.parent==c.name}}) {item in Text(item.name).tag(item.name)}
                        }.labelsHidden()
                        TextField("Search internal filenames",text:$model.search)
                        Text("\(model.items.count) files").font(.caption).foregroundStyle(.secondary)
                        ScrollViewReader { proxy in
                            List(selection:$model.selection) {
                                ForEach(model.items) {item in
                                    VStack(alignment:.leading,spacing:4) {
                                        HStack {Image(systemName:"checkmark.seal.fill").foregroundStyle(.cyan);Text(item.name).lineLimit(1)}
                                        HStack {Text(pretty(item.size));Spacer();Text(item.kind.uppercased())}.font(.caption).foregroundStyle(.secondary)
                                    }.padding(.vertical,3).tag(item.id).id(item.id)
                                }
                            }.listStyle(.inset)
                            .onChange(of:model.selection) { _ in
                                model.revealSelection()
                                scrollSidebar(to:model.selection, using:proxy)
                            }
                            .onChange(of:model.items.map { $0.id }) { _ in
                                scrollSidebar(to:model.selection, using:proxy)
                            }
                            .onAppear { scrollSidebar(to:model.selection, using:proxy) }
                        }
                    }.padding(14).frame(minWidth:260,idealWidth:310,maxWidth:400)
                    inspector(d).frame(minWidth:560,maxWidth:.infinity,maxHeight:.infinity)
                }
            } else {
                VStack(spacing:20) {
                    Image(systemName:"map").font(.system(size:64)).foregroundStyle(.cyan)
                    Text("Explore the database inside your DVD").font(.title)
                    Text("Browse FLDB archives, view experimental node/link maps, and export internal files.\nRouting and curved road shapes are not yet decoded.").multilineTextAlignment(.center).foregroundStyle(.secondary)
                    Button("Choose verified ISO…",action:model.chooseISO).buttonStyle(.borderedProminent)
                }.frame(maxWidth:.infinity,maxHeight:.infinity)
            }
            Divider()
            Text(model.message).font(.callout).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading).padding(12).background(.bar)
        }.frame(minWidth:980,minHeight:680)
        .onChange(of:model.selection){_ in model.refresh()}
        .onChange(of:model.group){_ in model.selection=model.items.first?.id}
        .onAppear {
            if model.disc==nil {
                if let u=model.startupISOURL() {model.load(u)}
            }
        }
    }
    private func scrollSidebar(to selection: String?, using proxy: ScrollViewProxy) {
        guard let selection else { return }
        DispatchQueue.main.async {
            withAnimation { proxy.scrollTo(selection, anchor: .center) }
        }
    }
    func metric(_ label:String,_ value:String)->some View {
        VStack(alignment:.leading,spacing:4){Text(label).font(.caption).foregroundStyle(.secondary);Text(value).font(.title2.monospacedDigit().bold())}
    }
    @ViewBuilder func inspector(_ d:Disc)->some View {
        if let item=model.selected {
            VStack(alignment:.leading,spacing:14) {
                Text(item.name).font(.title2.bold()).textSelection(.enabled)
                Text(item.parent.isEmpty ? "ISO file" : item.parent).font(.callout).foregroundStyle(.secondary)
                HStack {Text("\(pretty(item.size)) · ISO \(hex(item.offset)) · LBA \(item.offset/2048)").textSelection(.enabled);Spacer()}.font(.callout.monospaced())
                Text("Source image passed ISO structure checks and all \(d.verifiedMD5Count) vendor MD5 checks.").foregroundStyle(.secondary).font(.callout)
                HStack {
                    Button("Export file…",action:model.extract)
                    Button("Compute MD5",action:model.verify)
                    Spacer()
                    Picker("View",selection:$model.tab){ForEach(["Map","Names","Tiles","Structure","Bytes","Strings","Research"],id:\.self){Text($0)}}.pickerStyle(.segmented).frame(width:490)
                }.disabled(model.busy)
                Divider()
                if model.tab=="Map" {
                    if model.geometryBusy {ProgressView("Decoding vector blocks…").frame(maxWidth:.infinity,maxHeight:.infinity)}
                    else if let geometry=model.geometry {
                        GeometryReader { available in
                        ScrollView {
                        VStack(alignment:.leading,spacing:12) {
                        AddressQueryPanel(model:model.address).disabled(model.busy)
                        GeometryMapView(map:geometry,mainName:item.name,neighbors:model.neighborMaps,neighborsBusy:model.neighborsBusy,neighborNote:model.neighborNote,globalPOIs:model.globalPOIs,address:model.address.result,addressRevision:model.address.revision,onOpenTile:{name in
                            model.selection=d.members.first(where:{$0.name==name})?.id
                            model.tab="Map"
                        }).id(item.id).frame(minHeight:max(680,available.size.height-100))
                        if !model.featureNote.isEmpty {Text(model.featureNote).font(.caption).foregroundStyle(.orange)}
                        Button("Export geometry JSON…",action:model.exportGeometry).disabled(geometry.points.isEmpty)
                        }
                        }
                        }
                    }
                } else if model.tab=="Tiles" {
                    if let directory=model.tileDirectory {
                        Text("\(directory.neighbors.count) tile IDs · \(directory.asymmetricPairs.count) asymmetric neighbor entries").font(.headline)
                        Text("Recorded neighbor lists describe database relationships. They do not establish traversable roads across tile boundaries. Damaged headers are omitted from the filename mapping.").font(.callout).foregroundStyle(.secondary)
                        if let id=directory.memberTiles[item.name] {
                            Text("Selected tile ID: \(id)").textSelection(.enabled)
                            ScrollView {VStack(alignment:.leading,spacing:12) {
                                ForEach(directory.neighbors[id] ?? [],id:\.self) {other in
                                    Text("Neighbor \(other)\((directory.neighbors[other] ?? []).contains(id) ? "" : " · one-sided entry")").font(.headline)
                                    ForEach(directory.tileMembers[other] ?? [],id:\.self) {name in
                                        Button(name){model.selection=d.members.first(where:{$0.name==name})?.id}
                                    }
                                }
                            }}
                        } else {Text("Select a tile with an intact header to browse its neighbors.")}
                    } else {Text(model.directoryNote)}
                } else if model.tab=="Names" {
                    Text("Complete street names, decoded POI search anchors and compression dictionaries. Display uses the Python reader’s Latin-1 convention; full search-key generation remains under investigation.").font(.callout).foregroundStyle(.secondary)
                    if model.nameTables.isEmpty {Text(model.nameNote.isEmpty ? "No intact supported name tables in this file.":model.nameNote)}
                    ScrollView {LazyVStack(alignment:.leading,spacing:8) {
                        ForEach(model.nameTables) {table in
                            Text("\(table.section) · \(table.declaredNames) declared names").font(.headline)
                            Button("Inspect compressed names (\(table.encodedSize) bytes)"){model.go(table.encodedOffset);model.tab="Bytes"}
                            ForEach(table.entries) {entry in
                                HStack {Button(hex(entry.offset)){model.go(entry.offset);model.tab="Bytes"}.frame(width:110,alignment:.leading);Text(entry.label).frame(width:145,alignment:.leading);Text(entry.value).textSelection(.enabled)}.font(.callout.monospaced())
                            }
                        }
                    }}
                } else if model.tab=="Structure" {
                    Text(model.sectionNote).font(.callout).foregroundStyle(.secondary)
                    if model.sections.isEmpty {
                        Text("No supported map-section framing found. Use Bytes or Strings to inspect this format.").padding(.vertical)
                    }
                    ScrollView {
                        LazyVStack(alignment:.leading,spacing:1) {
                            if let p=model.partitions {
                                DisclosureGroup("Vector-block partitions · \(p.blockOffsets.count) blocks") {
                                    Text("Base \(hex(p.base)) · span \(p.span) bytes\nCutoffs (bytes): \(p.cutoffBytes.map(String.init).joined(separator:", "))\nCutoffs (ordinals): \(p.cutoffOrdinals.map(String.init).joined(separator:", "))\nSubcutoffs (bytes): \(p.subcutoffBytes.map(String.init).joined(separator:", "))\nSubcutoffs (ordinals): \(p.subcutoffOrdinals.map(String.init).joined(separator:", "))").font(.caption.monospaced()).textSelection(.enabled)
                                }
                            }
                            if let costs=model.costTables {
                                DisclosureGroup("ETA-KOSTEN · 512 primary + 8 auxiliary values") {
                                    Text("Raw storage; numeric units and routing meaning remain unconfirmed.").font(.caption)
                                    Text("Auxiliary: "+costs.auxiliaryValues.map(String.init).joined(separator:", ")).font(.caption.monospaced()).textSelection(.enabled)
                                    ForEach(0..<64,id:\.self) {row in
                                        Text("\(row*8): "+costs.primaryValues[row*8..<row*8+8].map(String.init).joined(separator:"  ")).font(.caption.monospaced()).textSelection(.enabled)
                                    }
                                }
                            }
                            ForEach(model.sections) {s in
                                Button {model.go(s.offset);model.tab="Bytes"} label: {
                                    HStack {
                                        VStack(alignment:.leading,spacing:4){Text(s.name).font(.body.weight(.medium));Text("\(hex(s.offset)) · version word \(s.versionWord)").font(.caption.monospaced()).foregroundStyle(.secondary)}
                                        Spacer();Text(pretty(s.size)).font(.callout)
                                        Image(systemName:s.missing>0 ? "exclamationmark.triangle.fill" : "chevron.right").foregroundStyle(s.missing>0 ? .orange : .secondary)
                                    }.padding(10).background(Color.primary.opacity(0.035))
                                }.buttonStyle(.plain)
                            }
                        }
                    }
                } else if model.tab=="Bytes" || model.tab=="Strings" {
                    HStack {
                        Text("File offset");TextField("0 or 0x…",text:$model.page).frame(width:150).onSubmit{do{try model.readPage()}catch{model.message=error.localizedDescription}}
                        Button("Go"){do{try model.readPage()}catch{model.message=error.localizedDescription}}
                        Button("Next \(model.tab=="Bytes" ? "512 B" : "64 KiB")") {
                            let p=model.page.lowercased().hasPrefix("0x") ? Int(model.page.dropFirst(2),radix:16) : Int(model.page)
                            model.go(min(max(0,item.size-1),(p ?? 0)+(model.tab=="Bytes" ? 512 : 65536)))
                        }
                    }.font(.callout)
                    if model.tab=="Bytes" {
                        Text("?? marks bytes unresolved in the map. Offsets below are relative to this file.").font(.caption).foregroundStyle(.secondary)
                        ScrollView([.horizontal,.vertical]) {Text(model.hexText).font(.system(size:13,design:.monospaced)).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)}
                    } else {
                        Text("Printable ASCII runs in the next 64 KiB. These are observations, not decoded name records. Unresolved bytes break runs.").font(.caption).foregroundStyle(.secondary)
                        List(model.strings){hit in HStack(alignment:.top){Button(hex(hit.offset)){model.go(hit.offset);model.tab="Bytes"}.font(.caption.monospaced());Text(hit.text).font(.system(.body,design:.monospaced)).textSelection(.enabled)}}
                    }
                } else {
                    ScrollView {
                        VStack(alignment:.leading,spacing:18) {
                            Text("What is decoded").font(.headline)
                            Text("ISO/FLDB containers, vector records and reciprocal links, full street names, local/global POIs, categories and cuisines. Names exposes decoded street text and POI search anchors. Road tiers, speed, lanes, direction and bridge/tunnel overlays are experimental correlations. Rest-area subtypes are inferred. Source admission requires all vendor MD5 checks.")
                            Text("Observed FLDB layout").font(.headline)
                            Text("Little-endian header: +0 table offset (544), +12 member count, +16 entry stride (36), +20 FLDB. Each entry holds +0 data offset, +4 byte length, +8 a 24-byte filename, and +32 an unidentified 32-bit word. The last word is not assumed to be CRC32.").textSelection(.enabled)
                            Text("Observed map-section layout").font(.headline)
                            Text("16 ASCII bytes name the section. A big-endian length at +16 counts the payload after the 20-byte header. The next section begins at current offset + 20 + length. The first payload halfword is shown as a version word; deeper field semantics remain unverified.")
                            Text("Next reverse-engineering milestones").font(.headline)
                            Text("1. Complete unchanged-member reconstruction and validate address/integrity dependencies.\n2. Decode the local relationship and routing controls needed for new roads.\n3. Generate supported quantities, hierarchy, street/search data and addresses for a non-POI map.\n4. Validate controlled changes and device behavior. POI work and exact-vendor cost searches are parked.")
                            Text("Map updates are not implemented").font(.headline)
                            Text("The Map tab shows partial node/link geometry in database coordinates. The reader cannot yet produce a DVD the car can use. OpenStreetMap is a candidate update source under ODbL; Google Maps content should not be treated as an exportable database.")
                            if let word=item.storedWord {Text("This member’s unidentified directory word: \(hex(word)). Record at ISO \(hex(item.directoryOffset)).").font(.callout.monospaced()).textSelection(.enabled)}
                            Text(d.descriptor).font(.caption).foregroundStyle(.secondary)
                            Text("Map: \(d.mapURL?.path ?? "none")\nMap timestamp: \(d.mapStamp)").font(.caption).foregroundStyle(.secondary).textSelection(.enabled)
                        }.padding(.bottom,20)
                    }
                }
                Spacer(minLength:0)
            }.padding(20)
        } else {Text("Select an internal file to inspect it.").foregroundStyle(.secondary).frame(maxWidth:.infinity,maxHeight:.infinity)}
    }
}

@main struct NTGExplorerApp: App {
    var body: some Scene {
        WindowGroup {ContentView().preferredColorScheme(.dark)}
        .windowStyle(.titleBar)
        .commands {CommandGroup(replacing:.newItem){}}
    }
}
