import SwiftUI
import Foundation
#if os(macOS)
import AppKit

private struct OSMTile: Hashable {
    let z:Int
    let x:Int
    let y:Int
    var key:String {"\(z)/\(x)/\(y)"}
}

private enum OSMService {
    static let copyrightURL = URL(string: "https://www.openstreetmap.org/copyright")!
    static let issueURL = URL(string: "https://www.openstreetmap.org/fixthemap")!
    static let userAgent = "NTG1Explorer/0.2 (+https://github.com/Jouda5/ntg1-map-tool)"
}

// All drawing and pointer operations use this same invertible viewport.
struct GeometryViewport {
    let size:CGSize
    let center:CGPoint
    let scale:Double
    let offset:CGSize
    let geographic:Bool
    init(map:DecodedMap,size:CGSize,zoom:Double,pan:CGSize,drag:CGSize) {
        self.size=size
        geographic=map.coordinateSystem == ED722Projection.identifier &&
            !map.points.isEmpty && map.points.allSatisfy {ED722Projection.isValid(x:Double($0.x),y:Double($0.y))}
        let minX=Double(map.points.map(\.x).min() ?? 0),maxX=Double(map.points.map(\.x).max() ?? 1)
        let minY=Double(map.points.map(\.y).min() ?? 0),maxY=Double(map.points.map(\.y).max() ?? 1)
        let low=geographic ? ED722Projection.world(x:minX,y:minY):CGPoint(x:minX,y:minY)
        let high=geographic ? ED722Projection.world(x:maxX,y:maxY):CGPoint(x:maxX,y:maxY)
        center=CGPoint(x:(low.x+high.x)/2,y:(low.y+high.y)/2)
        let minimumSpan=geographic ? 1e-8:1
        scale=min(max(1,size.width-48)/max(minimumSpan,high.x-low.x),
                  max(1,size.height-48)/max(minimumSpan,high.y-low.y))*zoom
        offset=CGSize(width:pan.width+drag.width,height:pan.height+drag.height)
    }
    func screen(world:CGPoint) -> CGPoint {
        CGPoint(x:size.width/2+(world.x-center.x)*scale+offset.width,
                y:size.height/2-(world.y-center.y)*scale+offset.height)
    }
    func world(screen:CGPoint) -> CGPoint {
        CGPoint(x:(screen.x-size.width/2-offset.width)/scale+center.x,
                y:-(screen.y-size.height/2-offset.height)/scale+center.y)
    }
    func project(_ p:MapPoint) -> CGPoint {
        screen(world:geographic ? ED722Projection.world(x:Double(p.x),y:Double(p.y)):CGPoint(x:p.x,y:p.y))
    }
    func native(screen:CGPoint) -> CGPoint {
        let p=world(screen:screen)
        return geographic ? ED722Projection.native(world:p):p
    }
    fileprivate var tiles:[OSMTile] {
        guard geographic else {return []}
        let z=Int(min(19,max(0,log2(scale/256).rounded())))
        let n=1 << z
        let left=world(screen:.zero),right=world(screen:CGPoint(x:size.width,y:size.height))
        let firstX=max(0,Int(floor(left.x*Double(n)))),lastX=min(n-1,Int(floor(right.x*Double(n))))
        let firstY=max(0,Int(floor((1-left.y)*Double(n)))),lastY=min(n-1,Int(floor((1-right.y)*Double(n))))
        guard firstX<=lastX,firstY<=lastY,(lastX-firstX+1)*(lastY-firstY+1)<=256 else {return []}
        return (firstY...lastY).flatMap {y in (firstX...lastX).map {OSMTile(z:z,x:$0,y:y)}}
    }
    fileprivate func rectangle(_ tile:OSMTile) -> CGRect {
        let n=Double(1 << tile.z)
        let a=screen(world:CGPoint(x:Double(tile.x)/n,y:1-Double(tile.y)/n))
        let b=screen(world:CGPoint(x:Double(tile.x+1)/n,y:1-Double(tile.y+1)/n))
        return CGRect(x:a.x,y:a.y,width:b.x-a.x,height:b.y-a.y)
    }
}

// Fetches are scheduled outside Canvas; four requests at most, with cancellation
// on viewport changes. HTTP caching and a bounded decoded-image cache are separate.
@MainActor private final class OSMTileStore: ObservableObject {
    @Published private(set) var images:[OSMTile:NSImage]=[:]
    @Published private(set) var failureCount=0
    private var failed:Set<OSMTile>=[]
    private var order:[OSMTile]=[]
    private static let session:URLSession = {
        let configuration=URLSessionConfiguration.default
        configuration.urlCache=URLCache(memoryCapacity:16*1024*1024,diskCapacity:64*1024*1024,diskPath:"ntg1-osm-tiles")
        configuration.requestCachePolicy = .useProtocolCachePolicy
        configuration.httpMaximumConnectionsPerHost=4
        configuration.timeoutIntervalForRequest=20
        return URLSession(configuration:configuration)
    }()
    func retry() {failed=[];failureCount=0}
    func load(_ tiles:[OSMTile]) async {
        // Keep already-visible cached tiles when newly requested tiles arrive.
        let visible=Set(tiles)
        order.removeAll {visible.contains($0)}
        order.append(contentsOf:tiles.filter {images[$0] != nil})
        let missing=tiles.filter {images[$0]==nil && !failed.contains($0)}
        await withTaskGroup(of:(OSMTile,Data?).self) { group in
            var next=0
            func enqueue(_ tile:OSMTile) {
                group.addTask {
                    guard !Task.isCancelled,let url=URL(string:"https://tile.openstreetmap.org/\(tile.key).png") else {return (tile,nil)}
                    var request=URLRequest(url:url)
                    request.setValue(OSMService.userAgent,forHTTPHeaderField:"User-Agent")
                    do {
                        let (data,response)=try await Self.session.data(for:request)
                        guard (response as? HTTPURLResponse)?.statusCode==200 else {return (tile,nil)}
                        return (tile,data)
                    } catch {return (tile,nil)}
                }
            }
            for _ in 0..<min(4,missing.count) {enqueue(missing[next]);next+=1}
            for await (tile,data) in group {
                if Task.isCancelled {group.cancelAll();return}
                if let data,let image=NSImage(data:data) {
                    images[tile]=image;order.append(tile)
                    while order.count>256 {images.removeValue(forKey:order.removeFirst())}
                } else {
                    failed.insert(tile);failureCount=failed.count
                }
                if next<missing.count {enqueue(missing[next]);next+=1}
            }
        }
    }
}

private struct TileMenuEntry {
    let name: String
    let summary: String
    let isMain: Bool
}

private struct TrackpadScrollView: NSViewRepresentable {
    var onScroll: (CGFloat, CGFloat, NSEvent.ModifierFlags, CGPoint, Bool) -> Void
    var onHover: (CGPoint?) -> Void
    var onClick: (CGPoint) -> Void
    var onDrag: (CGSize, Bool) -> Void
    var menuEntries: (CGPoint) -> [TileMenuEntry]
    var onOpenTile: (String) -> Void

    func makeNSView(context: Context) -> ScrollCaptureView {
        let view = ScrollCaptureView()
        view.onScroll = onScroll
        view.onHover = onHover
        view.onClick = onClick
        view.onDrag = onDrag
        view.menuEntries = menuEntries
        view.onOpenTile = onOpenTile
        return view
    }

    func updateNSView(_ view: ScrollCaptureView, context: Context) {
        view.onScroll = onScroll
        view.onHover = onHover
        view.onClick = onClick
        view.onDrag = onDrag
        view.menuEntries = menuEntries
        view.onOpenTile = onOpenTile
    }

    final class ScrollCaptureView: NSView {
        var onScroll: ((CGFloat, CGFloat, NSEvent.ModifierFlags, CGPoint, Bool) -> Void)?
        var onHover: ((CGPoint?) -> Void)?
        var onClick: ((CGPoint) -> Void)?
        var onDrag: ((CGSize, Bool) -> Void)?
        var menuEntries: ((CGPoint) -> [TileMenuEntry])?
        var onOpenTile: ((String) -> Void)?
        override func menu(for event: NSEvent) -> NSMenu? {
            let menu=NSMenu()
            menu.addItem(withTitle:"Tiles at selected position",action:nil,keyEquivalent:"")
            let entries=menuEntries?(convert(event.locationInWindow,from:nil)) ?? []
            if entries.isEmpty {menu.addItem(withTitle:"No known tile at this position",action:nil,keyEquivalent:"")}
            for entry in entries {
                menu.addItem(.separator())
                menu.addItem(withTitle:entry.name + (entry.isMain ? " · main" : " · neighbor"),action:nil,keyEquivalent:"")
                menu.addItem(withTitle:entry.summary,action:nil,keyEquivalent:"")
                let open=menu.addItem(withTitle:entry.isMain ? "Current sector" : "Open sector",action:entry.isMain ? nil : #selector(openSector(_:)),keyEquivalent:"")
                open.target=self;open.representedObject=entry.name
            }
            menu.addItem(.separator())
            menu.addItem(withTitle:"Tile extents may overlap",action:nil,keyEquivalent:"")
            return menu
        }
        @objc private func openSector(_ sender: NSMenuItem) {
            if let name=sender.representedObject as? String {onOpenTile?(name)}
        }
        override func rightMouseDown(with event: NSEvent) {
            onHover?(nil)
            if let menu=menu(for:event) {NSMenu.popUpContextMenu(menu,with:event,for:self)}
        }
        private var tracking: NSTrackingArea?
        private var down: CGPoint?
        private var dragged = false
        override var isFlipped: Bool { true }
        override func updateTrackingAreas() {
            super.updateTrackingAreas()
            if let tracking { removeTrackingArea(tracking) }
            let area = NSTrackingArea(rect: .zero, options: [.mouseMoved, .mouseEnteredAndExited, .activeInKeyWindow, .inVisibleRect], owner: self)
            addTrackingArea(area); tracking = area
        }
        override func mouseEntered(with event: NSEvent) { mouseMoved(with: event) }
        override func mouseMoved(with event: NSEvent) { onHover?(convert(event.locationInWindow, from:nil)) }
        override func mouseExited(with event: NSEvent) { onHover?(nil) }
        override func mouseDown(with event: NSEvent) {
            if event.modifierFlags.contains(.control) {rightMouseDown(with:event);return}
            down = convert(event.locationInWindow,from:nil); dragged = false
        }
        override func mouseDragged(with event: NSEvent) {
            guard let down else { return }
            let point = convert(event.locationInWindow,from:nil)
            let delta = CGSize(width:point.x-down.x,height:point.y-down.y)
            dragged = dragged || hypot(delta.width,delta.height) >= 4
            if dragged { onDrag?(delta,false); onHover?(nil) }
        }
        override func mouseUp(with event: NSEvent) {
            guard let down else { return }
            let point = convert(event.locationInWindow,from:nil)
            if dragged { onDrag?(CGSize(width:point.x-down.x,height:point.y-down.y),true) }
            else { onClick?(point) }
            self.down = nil; onHover?(point)
        }

        override func scrollWheel(with event: NSEvent) {
            let point = convert(event.locationInWindow, from: nil)
            onScroll?(event.scrollingDeltaX, event.scrollingDeltaY,
                      event.modifierFlags, point, event.hasPreciseScrollingDeltas)
        }
    }
}
#endif

struct GeometryMapView: View {
    let map: DecodedMap
    var mainName = "Main tile"
    var neighbors: [NeighborMap] = []
    var neighborsBusy = false
    var neighborNote = ""
    var globalPOIs:[MapPOI]=[]
    var address: AddressSelection?
    var addressRevision: UUID
    var onOpenTile: (String)->Void = {_ in}
    @State private var neighborLevel="Sparse"
    @State private var zoom=1.0
    @State private var pan=CGSize.zero
    @State private var drag=CGSize.zero
    @State private var pointer: CGPoint?
    @State private var showNodes=false
    private struct NodeHit {
        let name: String
        let index: Int
    }
    @State private var selected:NodeHit?
    @State private var showCross=true
    @State private var showPOIs=true
    @State private var showGlobalPOIs=true
    @State private var showTiers=true
    @State private var showOneWay=false
    @State private var showDivided=false
    @State private var showGrade=true
    @State private var selectedEdge:EdgeHit?
    @State private var manuallyDismissedRevision: UUID?
    private var currentEdge: EdgeHit? {
        if manuallyDismissedRevision != addressRevision, let offset = address?.roadRecordOffset,
           let index = map.edges.firstIndex(where: { $0.recordOffset == offset }) {
            return EdgeHit(name: mainName, index: index)
        }
        return selectedEdge
    }
    private struct EdgeHit {let name:String;let index:Int}
    private struct POIHit {let name:String;let poi:MapPOI;let global:Bool}
    @State private var nameID=""
    @State private var highlightedName:Int?
    @AppStorage("showOSMBackground") private var showOSM=false
    @State private var tileRetry=0
    @StateObject private var osmTiles=OSMTileStore()
    private var supportsOSM:Bool {
        map.coordinateSystem == ED722Projection.identifier && !map.points.isEmpty &&
        map.points.allSatisfy {ED722Projection.isValid(x:Double($0.x),y:Double($0.y))}
    }
    private var visibleTiles: [NeighborMap] {
        [NeighborMap(name:mainName,map:map)] + (neighborLevel == "Hidden" ? [] : neighbors.filter { $0.sparse == (neighborLevel == "Sparse") && (!supportsOSM || $0.map.coordinateSystem == map.coordinateSystem) })
    }
    private func viewport(_ size:CGSize) -> GeometryViewport {
        GeometryViewport(map:map,size:size,zoom:zoom,pan:pan,drag:drag)
    }
    private func tiles(at location:CGPoint?,size:CGSize) -> [NeighborMap] {
        guard let location else {return []}
        let p=viewport(size).native(screen:location)
        return visibleTiles.filter {$0.map.tileBounds?.contains(x:p.x,y:p.y)==true}
    }
    private func nearestNode(_ location:CGPoint?,size:CGSize) -> NodeHit? {
        guard let location else {return nil}
        let view=viewport(size)
        var best=64.0;var found:NodeHit?
        for tile in visibleTiles {
            for (i,p) in tile.map.points.enumerated() {
                let xy=view.project(p),dx=xy.x-location.x,dy=xy.y-location.y
                let distance=dx*dx+dy*dy
                if distance<best {best=distance;found=NodeHit(name:tile.name,index:i)}
            }
        }
        return found
    }
    private func nearestEdge(_ location:CGPoint?,size:CGSize) -> EdgeHit? {
        guard let location else{return nil}
        let view=viewport(size)
        var best=8.0,hit:EdgeHit?
        for tile in visibleTiles {
            for (index,edge) in tile.map.edges.enumerated() where showCross || !edge.crossBlock {
                let a=view.project(tile.map.points[edge.from]),b=view.project(tile.map.points[edge.to])
                let dx=b.x-a.x,dy=b.y-a.y,length=dx*dx+dy*dy
                let t=length==0 ? 0:min(1,max(0,((location.x-a.x)*dx+(location.y-a.y)*dy)/length))
                let distance=hypot(location.x-a.x-t*dx,location.y-a.y-t*dy)
                if distance<best {best=distance;hit=EdgeHit(name:tile.name,index:index)}
            }
        }
        return hit
    }
    private func poiPoint(_ poi:MapPOI)->MapPoint {MapPoint(x:poi.x,y:poi.y,sectionOffset:0,recordOffset:0)}
    private func nearestPOI(_ location:CGPoint?,size:CGSize)->POIHit? {
        guard let location else{return nil}
        let view=viewport(size)
        var best=9.0,hit:POIHit?
        func consider(_ poi:MapPOI,name:String,global:Bool) {
            let xy=view.project(poiPoint(poi)),distance=hypot(xy.x-location.x,xy.y-location.y)
            if distance<best {best=distance;hit=POIHit(name:name,poi:poi,global:global)}
        }
        if showPOIs {for tile in visibleTiles {for poi in tile.map.pois {consider(poi,name:tile.name,global:false)}}}
        if showGlobalPOIs && supportsOSM {for poi in globalPOIs {consider(poi,name:poi.source ?? "Global",global:true)}}
        return hit
    }
    private func drawFeatures(_ context:inout GraphicsContext,size:CGSize,view:GeometryViewport) {
        func segment(_ edge:MapEdge,_ map:DecodedMap)->Path {
            var path=Path();path.move(to:view.project(map.points[edge.from]));path.addLine(to:view.project(map.points[edge.to]));return path
        }
        let rectangle=CGRect(origin:.zero,size:size).insetBy(dx:-10,dy:-10)
        for tile in visibleTiles {
            if showTiers {
                for tier in 0...3 {
                    var path=Path()
                    for edge in tile.map.edges where edge.roadTier==tier && (showCross || !edge.crossBlock) {path.addPath(segment(edge,tile.map))}
                    let color:Color=tile.name==mainName ? .cyan:.purple
                    context.stroke(path,with:.color(color.opacity(0.25+Double(tier)*0.2)),lineWidth:[0.65,1.0,1.6,2.4][tier])
                }
            }
            for edge in tile.map.edges where showCross || !edge.crossBlock {
                if showOneWay && edge.bit16==false {context.stroke(segment(edge,tile.map),with:.color(.yellow.opacity(0.75)),lineWidth:2)}
                if showDivided && edge.multiplyDigitisedHint==true {context.stroke(segment(edge,tile.map),with:.color(.green.opacity(0.8)),lineWidth:2)}
            }
            if showGrade {
                for point in tile.map.points where point.gradeHint != nil {
                    let xy=view.project(point)
                    if rectangle.contains(xy) {context.fill(Path(ellipseIn:CGRect(x:xy.x-2,y:xy.y-2,width:4,height:4)),with:.color(point.gradeHint=="elevated" ? .orange:.blue))}
                }
            }
            if showPOIs {
                var dots=Path()
                for poi in tile.map.pois {let xy=view.project(poiPoint(poi));if rectangle.contains(xy) {dots.addEllipse(in:CGRect(x:xy.x-3,y:xy.y-3,width:6,height:6))}}
                context.fill(dots,with:.color(.orange))
            }
        }
        if showGlobalPOIs && supportsOSM {
            var diamonds=Path()
            for poi in globalPOIs {
                let xy=view.project(poiPoint(poi));guard rectangle.contains(xy) else{continue}
                diamonds.move(to:CGPoint(x:xy.x,y:xy.y-5));diamonds.addLine(to:CGPoint(x:xy.x+5,y:xy.y));diamonds.addLine(to:CGPoint(x:xy.x,y:xy.y+5));diamonds.addLine(to:CGPoint(x:xy.x-5,y:xy.y));diamonds.closeSubpath()
            }
            context.fill(diamonds,with:.color(.pink))
        }
        if let hit=currentEdge,let tile=visibleTiles.first(where:{$0.name==hit.name}),tile.map.edges.indices.contains(hit.index) {
            let edge=tile.map.edges[hit.index]
            context.stroke(segment(edge,tile.map),with:.color(.yellow),lineWidth:4)
            let a=view.project(tile.map.points[edge.from]),b=view.project(tile.map.points[edge.to]),center=CGPoint(x:(a.x+b.x)/2,y:(a.y+b.y)/2)
            let targets=Set((edge.attributeDecoding?.localReferences ?? []).compactMap(\.resolvedTargetByteOffset))
            var links=Path()
            for target in tile.map.edges where targets.contains(target.recordOffset) {
                let c=view.project(tile.map.points[target.from]),d=view.project(tile.map.points[target.to])
                links.move(to:center);links.addLine(to:CGPoint(x:(c.x+d.x)/2,y:(c.y+d.y)/2))
                context.stroke(segment(target,tile.map),with:.color(.pink),lineWidth:3)
            }
            context.stroke(links,with:.color(.pink),style:StrokeStyle(lineWidth:1.5,dash:[4,3]))
        }
        if let poi=nearestPOI(pointer,size:size),!poi.global,let tile=visibleTiles.first(where:{$0.name==poi.name}),let edge=tile.map.edges.first(where:{$0.recordOffset==poi.poi.linkRecordOffset}) {
            context.stroke(segment(edge,tile.map),with:.color(.orange),lineWidth:4)
        } else if let hit=nearestEdge(pointer,size:size),let tile=visibleTiles.first(where:{$0.name==hit.name}) {
            context.stroke(segment(tile.map.edges[hit.index],tile.map),with:.color(.white),lineWidth:2.5)
        }
    }
    private func hoverDescription(size:CGSize)->String? {
        if let hit=nearestPOI(pointer,size:size) {return hit.poi.tooltip}
        if let hit=nearestEdge(pointer,size:size),let tile=visibleTiles.first(where:{$0.name==hit.name}) {return hit.name+"\n"+tile.map.edges[hit.index].tooltip}
        return nil
    }
    var body: some View {
        VStack(alignment:.leading,spacing:10) {
            HStack {
                Text("\(map.points.count) nodes · \(map.edges.count) links").font(.headline)
                Spacer()
                Toggle("Block links",isOn:$showCross).toggleStyle(.checkbox)
                Toggle("Nodes",isOn:$showNodes).toggleStyle(.checkbox)
                Button("−"){zoom=max(0.05,zoom/1.5)}
                Button("+"){zoom=min(32,zoom*1.5)}
                Button("Fit"){zoom=1;pan = .zero}
            }
            HStack {
                Toggle("OpenStreetMap background",isOn:$showOSM).toggleStyle(.checkbox).disabled(!supportsOSM)
                Text(supportsOSM ? "ED722 geographic alignment · straight decoded links" : "Automatic alignment unavailable for this dataset")
                    .font(.caption).foregroundStyle(.secondary)
                if showOSM && supportsOSM && osmTiles.failureCount>0 {
                    Text("Some background tiles failed").font(.caption).foregroundStyle(.orange)
                    Button("Retry") {osmTiles.retry();tileRetry+=1}
                }
            }
            HStack {
                Picker("Neighbors",selection:$neighborLevel) {
                    Text("Detailed (_1)").tag("Detailed")
                    Text("Sparse (_2)").tag("Sparse")
                    Text("Hidden").tag("Hidden")
                }.frame(width:260)
                Text("Main").foregroundStyle(.cyan)
                Text("Neighbors").foregroundStyle(.purple)
                Text("\(visibleTiles.count-1) direct tiles").foregroundStyle(.secondary)
            }.font(.caption)
            ScrollView(.horizontal) {
                HStack {
                    Toggle("POIs (orange)",isOn:$showPOIs)
                    Toggle("Global POIs (pink)",isOn:$showGlobalPOIs).disabled(!supportsOSM)
                    Toggle("Road tiers (exp.)",isOn:$showTiers)
                    Toggle("Potential one-way",isOn:$showOneWay)
                    Toggle("Potential divided roads",isOn:$showDivided)
                    Toggle("Bridge/tunnel hints",isOn:$showGrade).help("Experimental node metadata: orange = elevated/bridge-like; blue = depressed/tunnel-like.")
                }.toggleStyle(.checkbox).font(.caption)
            }
            Text("Road attributes are experimental; direction is a statistical hint, not a travel permission. Click a road to inspect its stored local references.").font(.caption).foregroundStyle(.secondary)
            if !neighborNote.isEmpty {
                DisclosureGroup("Neighbor coverage") {Text(neighborNote).font(.caption).textSelection(.enabled)}
            }
            if let names=map.nameAssociations {
                HStack {
                    Text("Street name ID")
                    TextField("0…",text:$nameID).frame(width:65).onSubmit{highlightedName=Int(nameID)}
                    Button("Highlight links"){highlightedName=Int(nameID)}
                    Button("Reset highlight"){highlightedName=nil;nameID=""}
                    Spacer()
                    Text("\(names.links.count) name/link associations").foregroundStyle(.secondary)
                }.font(.caption)
            }
            if map.points.isEmpty {
                Text(map.notes.joined(separator:"\n")).frame(maxWidth:.infinity,maxHeight:.infinity)
            } else {
                GeometryReader {geometry in
                let view=viewport(geometry.size)
                let requestedTiles=showOSM && view.geographic ? view.tiles:[]
                Canvas {context,size in
                    func project(_ p:MapPoint)->CGPoint {view.project(p)}
                    // Keep the original thin, low-key geometry when the background is
                    // off.  Over a detailed OSM tile, make the decoded roads stand out
                    // and grow their screen width as the user inspects individual streets.
                    let hasOSMBackground=showOSM && view.geographic
                    // Do not thin roads below their overview width; only enlarge them
                    // once the user starts zooming into street-level detail.
                    let roadWidthMultiplier=hasOSMBackground ? min(3.5,max(1,pow(zoom,0.55))):1
                    let contextLineWidth=hasOSMBackground ? 0.94 * roadWidthMultiplier:1
                    let roadLineWidth=hasOSMBackground ? 1.2 * roadWidthMultiplier:1.2
                    let crossLineWidth=hasOSMBackground ? 1.31 * roadWidthMultiplier:1.4
                    let mainRoadColor=hasOSMBackground ? Color(red:0.0,green:0.95,blue:1.0).opacity(0.25):Color.cyan.opacity(0.85)
                    context.fill(Path(CGRect(origin:.zero,size:size)),with:.color(Color(red:0.025,green:0.055,blue:0.085)))
                    for tile in requestedTiles {
                        if let image=osmTiles.images[tile] {
                            context.draw(Image(nsImage:image),in:view.rectangle(tile))
                        }
                    }
                    if !requestedTiles.isEmpty {
                        context.fill(Path(CGRect(origin:.zero,size:size)),with:.color(.black.opacity(0.28)))
                    }
                    var grid=Path()
                    for x in stride(from:0.0,to:size.width,by:64){grid.move(to:CGPoint(x:x,y:0));grid.addLine(to:CGPoint(x:x,y:size.height))}
                    for y in stride(from:0.0,to:size.height,by:64){grid.move(to:CGPoint(x:0,y:y));grid.addLine(to:CGPoint(x:size.width,y:y))}
                    context.stroke(grid,with:.color(.white.opacity(0.045)),lineWidth:1)
                    // All layers share the main tile's transform and native coordinates.
                    // Draw context first so it cannot obscure main-tile highlights.
                    if neighborLevel != "Hidden" {
                        var contextLines=Path()
                        for layer in visibleTiles.dropFirst() {
                            for edge in layer.map.edges where !edge.crossBlock || showCross {
                                contextLines.move(to:project(layer.map.points[edge.from]))
                                contextLines.addLine(to:project(layer.map.points[edge.to]))
                            }
                        }
                        context.stroke(contextLines,
                                       with:.color(hasOSMBackground ? .purple.opacity(0.25) : .purple.opacity(0.65)),
                                       lineWidth:contextLineWidth)
                    }
                    var lines=Path()
                    for e in map.edges where !e.crossBlock || showCross {lines.move(to:project(map.points[e.from]));lines.addLine(to:project(map.points[e.to]))}
                    if hasOSMBackground {
                        // A narrow dark casing keeps bright roads legible over pale and
                        // saturated map features without changing the no-background view.
                        context.stroke(lines,with:.color(.black.opacity(0.17)),style:StrokeStyle(lineWidth:roadLineWidth+1.5,lineCap:.round,lineJoin:.round))
                    }
                    context.stroke(lines,with:.color(mainRoadColor),style:StrokeStyle(lineWidth:roadLineWidth,lineCap:.round,lineJoin:.round))
                    var cross=Path(),adjacent=Path()
                    for e in map.edges {
                        if e.crossBlock && showCross {cross.move(to:project(map.points[e.from]));cross.addLine(to:project(map.points[e.to]))}
                        if highlightedName != nil && e.nameIDs.contains(highlightedName!) {adjacent.move(to:project(map.points[e.from]));adjacent.addLine(to:project(map.points[e.to]))}
                    }
                    context.stroke(cross,with:.color(.orange.opacity(hasOSMBackground ? 0.25 : 0.8)),lineWidth:crossLineWidth)
                    context.stroke(adjacent,with:.color(.yellow),lineWidth:3)
                    drawFeatures(&context,size:size,view:view)
                    if showNodes || map.edges.isEmpty {
                        var dots=Path()
                        for p in map.points {let xy=project(p);dots.addEllipse(in:CGRect(x:xy.x-1.5,y:xy.y-1.5,width:3,height:3))}
                        context.fill(dots,with:.color(.white.opacity(0.8)))
                    }
                    if let hit=nearestNode(pointer,size:size),let tile=visibleTiles.first(where:{$0.name==hit.name}) {
                        let xy=project(tile.map.points[hit.index])
                        context.fill(Path(ellipseIn:CGRect(x:xy.x-8,y:xy.y-8,width:16,height:16)),with:.color(.white.opacity(0.18)))
                        context.stroke(Path(ellipseIn:CGRect(x:xy.x-5,y:xy.y-5,width:10,height:10)),with:.color(.white),lineWidth:2)
                    }
                    if let hit=selected,let tile=visibleTiles.first(where:{$0.name==hit.name}),tile.map.points.indices.contains(hit.index) {
                        let xy=project(tile.map.points[hit.index])
                        context.fill(Path(ellipseIn:CGRect(x:xy.x-4,y:xy.y-4,width:8,height:8)),with:.color(.yellow))
                    }
                    if let address, let x = address.nativeX, let y = address.nativeY {
                        let point = MapPoint(x:Int(Int32(bitPattern:UInt32(x))),y:Int(Int32(bitPattern:UInt32(y))),sectionOffset:0,recordOffset:address.roadRecordOffset ?? 0)
                        let xy = project(point)
                        let marker = Path(ellipseIn:CGRect(x:xy.x-7,y:xy.y-7,width:14,height:14))
                        context.fill(marker,with:.color(.yellow))
                        context.stroke(marker,with:.color(.black),lineWidth:2)
                    }
                }.clipShape(RoundedRectangle(cornerRadius:10))
                .task(id:requestedTiles.map(\.key).joined(separator:",")+"-\(tileRetry)") {
                    await osmTiles.load(requestedTiles)
                }

                #if os(macOS)
                .overlay {
                    TrackpadScrollView(onScroll: { dx, dy, modifiers, cursor, precise in
                        pointer=cursor
                        if !precise || modifiers.contains(.command) {
                            // Trackpad deltas are already high-resolution; applying a
                            // small exponential step keeps zoom smooth at any speed.
                            let oldZoom = zoom
                            let newZoom = min(32, max(0.05, oldZoom * exp(Double(dy) * 0.012)))
                            if newZoom != oldZoom {
                                // Keep the map coordinate beneath the pointer fixed
                                // while changing scale around the view's center.
                                let factor = newZoom / oldZoom
                                let center = CGPoint(x: geometry.size.width / 2,
                                                     y: geometry.size.height / 2)
                                pan.width = cursor.x - center.x -
                                    (cursor.x - center.x - pan.width) * factor
                                pan.height = cursor.y - center.y -
                                    (cursor.y - center.y - pan.height) * factor
                                zoom = newZoom
                            }
                        } else {
                            pan.width += dx
                            pan.height += dy
                        }
                    }, onHover: { pointer=$0 }, onClick: { manuallyDismissedRevision=addressRevision;selected=nearestNode($0,size:geometry.size);selectedEdge=nearestEdge($0,size:geometry.size) }, onDrag: { delta, ended in
                        if ended {pan.width+=delta.width;pan.height+=delta.height;drag = .zero}
                        else {drag=delta}
                    }, menuEntries: { location in
                        tiles(at:location,size:geometry.size).map {tile in
                            TileMenuEntry(name:tile.name,summary:"\(tile.sparse ? "Sparse (_2)" : "Detailed (_1)") · \(tile.map.points.count) nodes · \(tile.map.edges.count) links · \(tile.map.skippedBlocks) omitted blocks",isMain:tile.name==mainName)
                        }
                    }, onOpenTile:onOpenTile)
                    .background(Color.clear)
                }
                #endif
                .overlay(alignment:.bottomTrailing) {
                    if showOSM && view.geographic {
                        HStack(spacing:6) {
                            Link("Map data © OpenStreetMap contributors · ODbL",destination:OSMService.copyrightURL)
                            Text("·")
                            Link("Report a map issue",destination:OSMService.issueURL)
                        }
                        .font(.caption)
                        .padding(6)
                        .background(.black.opacity(0.85))
                        .cornerRadius(4)
                        .padding(10)
                    }
                }
                .overlay(alignment:.topTrailing) {
                    let hovered=tiles(at:pointer,size:geometry.size)
                    VStack(alignment:.trailing,spacing:3) {
                        if hovered.isEmpty {Text(pointer == nil ? "Hover a tile to identify it" : "Outside known tile extents")}
                        else {
                            ForEach(hovered,id:\.name) {tile in
                                Text("\(tile.name) · \(tile.name == mainName ? "main" : "neighbor")")
                                    .foregroundStyle(tile.name == mainName ? Color.cyan : Color.purple)
                            }
                            if hovered.count>1 {Text("Overlapping extents · right-click to choose")}
                        }
                    }.font(.caption).padding(8).background(.black.opacity(0.8)).cornerRadius(6).padding(10).allowsHitTesting(false)
                }
                .overlay(alignment:.bottomLeading) {
                    Text("Drag to pan · right-click for tiles · \(zoom,specifier:"%.1f")×").font(.caption).padding(8).background(.black.opacity(0.65)).padding(10).allowsHitTesting(false)
                }
                .overlay(alignment:.topLeading) {
                    VStack(alignment:.leading,spacing:6) {
                        if neighborsBusy {HStack(spacing:8) {ProgressView().controlSize(.small);Text("Loading neighboring tiles…")}}
                        if let description=hoverDescription(size:geometry.size) {Text(description).fixedSize(horizontal:false,vertical:true)}
                    }.font(.caption).padding(10).frame(maxWidth:380,alignment:.leading).background(.black.opacity(0.85)).cornerRadius(6).padding(10).allowsHitTesting(false)
                }
                }.frame(minHeight:260)
            }
            Text("\(map.matchedLinks) / \(map.declaredLinks) declared links matched · \(map.crossBlockLinks) visible links across blocks · \(map.linksWithoutCoordinates) links lack coordinates").font(.caption)
            Text("\(map.decodedBlocks) decoded blocks · \(map.skippedBlocks) omitted blocks · \(map.skippedNodes) omitted nodes").font(.callout)
            Text("\(map.pois.count) local POIs · \(globalPOIs.count) global POIs loaded").font(.caption)
            if let hit=currentEdge,let tile=visibleTiles.first(where:{$0.name==hit.name}),tile.map.edges.indices.contains(hit.index) {
                DisclosureGroup("Selected road · local references") {
                    Text(tile.map.edges[hit.index].tooltip).font(.caption).textSelection(.enabled)
                    ForEach(Array((tile.map.edges[hit.index].attributeDecoding?.localReferences ?? []).enumerated()),id:\.offset) {entry in
                        Text("Target \(entry.element.resolvedTargetByteOffset.map(hex) ?? "unresolved") · block \(entry.element.explicitBlockOrdinal.map(String.init) ?? "same") · ends \(entry.element.endpointSelection?.source.rawValue ?? "unknown") → \(entry.element.endpointSelection?.target.rawValue ?? "unknown")").font(.caption.monospaced()).textSelection(.enabled)
                    }
                }
            }
            Text("Purple context shows direct neighbor tiles; inspection and counts apply to the main tile. Inter-tile road connections are not decoded. Travel direction, restrictions, curved shapes and road classes remain undecoded; selecting neighbors explores connectivity, not a driving route.").font(.caption).foregroundStyle(.secondary)
            if !map.notes.isEmpty {
                DisclosureGroup("Decoder notes (\(map.notes.count))") {
                    ScrollView {Text(map.notes.joined(separator:"\n")).font(.caption.monospaced()).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)}.frame(maxHeight:100)
                }.font(.caption)
            }
        }.onChange(of:neighborLevel) {_ in selected=nil;selectedEdge=nil;manuallyDismissedRevision=nil}
    }
}
