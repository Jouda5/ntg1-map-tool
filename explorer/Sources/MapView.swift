import SwiftUI
#if os(macOS)
import AppKit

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
    @State private var nameID=""
    @State private var highlightedName:Int?
    private var visibleTiles: [NeighborMap] {
        [NeighborMap(name:mainName,map:map)] + (neighborLevel == "Hidden" ? [] : neighbors.filter { $0.sparse == (neighborLevel == "Sparse") })
    }
    private func tiles(at location: CGPoint?, size: CGSize) -> [NeighborMap] {
        guard let location else { return [] }
        let origin=project(MapPoint(x:0,y:0,sectionOffset:0,recordOffset:0),size)
        let unit=project(MapPoint(x:1,y:1,sectionOffset:0,recordOffset:0),size)
        let x=(location.x-origin.x-drag.width)/(unit.x-origin.x)
        let y=(location.y-origin.y-drag.height)/(unit.y-origin.y)
        return visibleTiles.filter { $0.map.tileBounds?.contains(x:x,y:y) == true }
    }
    private func nearestNode(_ location: CGPoint?, size: CGSize) -> NodeHit? {
        guard let location else {return nil}
        let origin=project(MapPoint(x:0,y:0,sectionOffset:0,recordOffset:0),size)
        let unit=project(MapPoint(x:1,y:1,sectionOffset:0,recordOffset:0),size)
        let sx=unit.x-origin.x,sy=unit.y-origin.y
        var best=64.0;var found:NodeHit?
        for tile in visibleTiles {
            for (i,p) in tile.map.points.enumerated() {
                let dx=origin.x+Double(p.x)*sx+drag.width-location.x,dy=origin.y+Double(p.y)*sy+drag.height-location.y
                let d=dx*dx+dy*dy
                if d<best {best=d;found=NodeHit(name:tile.name,index:i)}
            }
        }
        return found
    }
    private func project(_ p:MapPoint,_ size:CGSize)->CGPoint {
        let xs=map.points.map(\.x),ys=map.points.map(\.y)
        let minX=Double(xs.min() ?? 0),maxX=Double(xs.max() ?? 1)
        let minY=Double(ys.min() ?? 0),maxY=Double(ys.max() ?? 1)
        let scale=min(max(1,size.width-48)/max(1,maxX-minX),max(1,size.height-48)/max(1,maxY-minY))*zoom
        return CGPoint(x:size.width/2+(Double(p.x)-(minX+maxX)/2)*scale+pan.width,
                       y:size.height/2-(Double(p.y)-(minY+maxY)/2)*scale+pan.height)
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
            Text("Experimental geometry · straight links between decoded nodes · native database coordinates").font(.callout).foregroundStyle(.secondary)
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
                Canvas {context,size in
                    let minX=Double(map.points.map(\.x).min()!),maxX=Double(map.points.map(\.x).max()!)
                    let minY=Double(map.points.map(\.y).min()!),maxY=Double(map.points.map(\.y).max()!)
                    let scale=min(max(1,size.width-48)/max(1,maxX-minX),max(1,size.height-48)/max(1,maxY-minY))*zoom
                    func project(_ p:MapPoint)->CGPoint {
                        CGPoint(x:size.width/2+(Double(p.x)-(minX+maxX)/2)*scale+pan.width+drag.width,
                                y:size.height/2-(Double(p.y)-(minY+maxY)/2)*scale+pan.height+drag.height)
                    }
                    context.fill(Path(CGRect(origin:.zero,size:size)),with:.color(Color(red:0.025,green:0.055,blue:0.085)))
                    var grid=Path()
                    for x in stride(from:0.0,to:size.width,by:64){grid.move(to:CGPoint(x:x,y:0));grid.addLine(to:CGPoint(x:x,y:size.height))}
                    for y in stride(from:0.0,to:size.height,by:64){grid.move(to:CGPoint(x:0,y:y));grid.addLine(to:CGPoint(x:size.width,y:y))}
                    context.stroke(grid,with:.color(.white.opacity(0.045)),lineWidth:1)
                    // All layers share the main tile's transform and native coordinates.
                    // Draw context first so it cannot obscure main-tile highlights.
                    if neighborLevel != "Hidden" {
                        var contextLines=Path()
                        for layer in neighbors where layer.sparse == (neighborLevel == "Sparse") {
                            for edge in layer.map.edges where !edge.crossBlock || showCross {
                                contextLines.move(to:project(layer.map.points[edge.from]))
                                contextLines.addLine(to:project(layer.map.points[edge.to]))
                            }
                        }
                        context.stroke(contextLines,with:.color(.purple.opacity(0.65)),lineWidth:1)
                    }
                    var lines=Path()
                    for e in map.edges where !e.crossBlock || showCross {lines.move(to:project(map.points[e.from]));lines.addLine(to:project(map.points[e.to]))}
                    context.stroke(lines,with:.color(.cyan.opacity(0.85)),style:StrokeStyle(lineWidth:1.2,lineCap:.round,lineJoin:.round))
                    var cross=Path(),adjacent=Path()
                    for e in map.edges {
                        if e.crossBlock && showCross {cross.move(to:project(map.points[e.from]));cross.addLine(to:project(map.points[e.to]))}
                        if highlightedName != nil && e.nameIDs.contains(highlightedName!) {adjacent.move(to:project(map.points[e.from]));adjacent.addLine(to:project(map.points[e.to]))}
                    }
                    context.stroke(cross,with:.color(.orange.opacity(0.8)),lineWidth:1.4)
                    context.stroke(adjacent,with:.color(.yellow),lineWidth:3)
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
                }.clipShape(RoundedRectangle(cornerRadius:10))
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
                    }, onHover: { pointer=$0 }, onClick: { selected=nearestNode($0,size:geometry.size) }, onDrag: { delta, ended in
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
                    Text("Click to select a node · right-click for tiles · drag to pan · \(zoom,specifier:"%.1f")×").font(.caption).padding(8).background(.black.opacity(0.65)).padding(10).allowsHitTesting(false)
                }
                .overlay(alignment:.topLeading) {
                    if neighborsBusy {
                        HStack(spacing:8) {ProgressView().controlSize(.small);Text("Loading neighboring tiles…")}
                            .font(.caption).padding(10).background(.black.opacity(0.8)).cornerRadius(6).padding(10).allowsHitTesting(false)
                    }
                }
                }
            }
            Text("\(map.matchedLinks) / \(map.declaredLinks) declared links matched · \(map.crossBlockLinks) visible links across blocks · \(map.linksWithoutCoordinates) links lack coordinates").font(.caption)
            Text("\(map.decodedBlocks) decoded blocks · \(map.skippedBlocks) omitted blocks · \(map.skippedNodes) omitted nodes").font(.callout)
            Text("Purple context shows direct neighbor tiles; inspection and counts apply to the main tile. Inter-tile road connections are not decoded. Travel direction, restrictions, curved shapes, road classes and geographic projection remain undecoded; selecting neighbors explores connectivity, not a driving route.").font(.caption).foregroundStyle(.secondary)
            if !map.notes.isEmpty {
                DisclosureGroup("Decoder notes (\(map.notes.count))") {
                    ScrollView {Text(map.notes.joined(separator:"\n")).font(.caption.monospaced()).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)}.frame(maxHeight:100)
                }.font(.caption)
            }
        }.onChange(of:neighborLevel) {_ in selected=nil}
    }
}
