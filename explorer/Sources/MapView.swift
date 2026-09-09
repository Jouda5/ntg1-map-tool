import SwiftUI
#if os(macOS)
import AppKit

private struct TrackpadScrollView: NSViewRepresentable {
    var onScroll: (CGFloat, CGFloat, NSEvent.ModifierFlags, CGPoint, Bool) -> Void

    func makeNSView(context: Context) -> ScrollCaptureView {
        let view = ScrollCaptureView()
        view.onScroll = onScroll
        return view
    }

    func updateNSView(_ view: ScrollCaptureView, context: Context) {
        view.onScroll = onScroll
    }

    final class ScrollCaptureView: NSView {
        var onScroll: ((CGFloat, CGFloat, NSEvent.ModifierFlags, CGPoint, Bool) -> Void)?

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
    var onInspect: (Int)->Void = {_ in}
    @State private var zoom=1.0
    @State private var pan=CGSize.zero
    @GestureState private var drag=CGSize.zero
    @State private var showNodes=false
    @State private var selected:Int?
    @State private var showCross=true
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
                Button("−"){zoom=max(1,zoom/1.5)}
                Button("+"){zoom=min(32,zoom*1.5)}
                Button("Fit"){zoom=1;pan = .zero}
            }
            Text("Experimental geometry · straight links between decoded nodes · native database coordinates").font(.callout).foregroundStyle(.secondary)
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
                    var lines=Path()
                    for e in map.edges where !e.crossBlock || showCross {lines.move(to:project(map.points[e.from]));lines.addLine(to:project(map.points[e.to]))}
                    context.stroke(lines,with:.color(.cyan.opacity(0.85)),style:StrokeStyle(lineWidth:1.2,lineCap:.round,lineJoin:.round))
                    var cross=Path(),adjacent=Path()
                    for e in map.edges {
                        if e.crossBlock && showCross {cross.move(to:project(map.points[e.from]));cross.addLine(to:project(map.points[e.to]))}
                        if let s=selected,e.from==s || e.to==s {adjacent.move(to:project(map.points[e.from]));adjacent.addLine(to:project(map.points[e.to]))}
                    }
                    context.stroke(cross,with:.color(.orange.opacity(0.8)),lineWidth:1.4)
                    context.stroke(adjacent,with:.color(.yellow),lineWidth:3)
                    if let s=selected {let xy=project(map.points[s]);context.fill(Path(ellipseIn:CGRect(x:xy.x-5,y:xy.y-5,width:10,height:10)),with:.color(.yellow))}
                    if showNodes || map.edges.isEmpty {
                        var dots=Path()
                        for p in map.points {let xy=project(p);dots.addEllipse(in:CGRect(x:xy.x-1.5,y:xy.y-1.5,width:3,height:3))}
                        context.fill(dots,with:.color(.white.opacity(0.8)))
                    }
                }.clipShape(RoundedRectangle(cornerRadius:10))
                #if os(macOS)
                .overlay {
                    TrackpadScrollView { dx, dy, modifiers, cursor, precise in
                        if !precise || modifiers.contains(.command) {
                            // Trackpad deltas are already high-resolution; applying a
                            // small exponential step keeps zoom smooth at any speed.
                            let oldZoom = zoom
                            let newZoom = min(32, max(1, oldZoom * exp(Double(dy) * 0.012)))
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
                    }
                    .background(Color.clear)
                }
                #endif
                .gesture(DragGesture(minimumDistance:0).updating($drag){value,state,_ in state=value.translation}.onEnded{value in
                    if hypot(value.translation.width,value.translation.height)<4 {
                        // Compute the transform once per click, avoiding quadratic point scans.
                        let origin=project(MapPoint(x:0,y:0,sectionOffset:0,recordOffset:0),geometry.size)
                        let unit=project(MapPoint(x:1,y:1,sectionOffset:0,recordOffset:0),geometry.size)
                        let sx=unit.x-origin.x,sy=unit.y-origin.y
                        var best=144.0;var found:Int?
                        for (i,p) in map.points.enumerated() {let dx=origin.x+Double(p.x)*sx-value.location.x,dy=origin.y+Double(p.y)*sy-value.location.y;let d=dx*dx+dy*dy;if d<best {best=d;found=i}}
                        selected=found
                    } else {pan.width+=value.translation.width;pan.height+=value.translation.height}
                })
                .overlay(alignment:.bottomLeading) {
                    Text("Click a node · drag to pan · orange links cross blocks · \(zoom,specifier:"%.1f")×").font(.caption).padding(8).background(.black.opacity(0.65)).padding(10).allowsHitTesting(false)
                }
                }
            }
            if let s=selected {
                let p=map.points[s]
                let links=map.edges.filter{$0.from==s || $0.to==s}
                HStack {Text("Node \(s) · (\(p.x), \(p.y)) · \(links.count) attached links").font(.callout.monospaced());Spacer();Button("Inspect source bytes"){onInspect(p.recordOffset)};Button("Clear"){selected=nil}}
                ScrollView(.horizontal) {HStack {ForEach(Array(links.enumerated()),id:\.offset) {_,e in
                    let neighbor=e.from==s ? e.to:e.from
                    Button("Node \(neighbor)\(e.crossBlock ? " ↗" : "")"){selected=neighbor}
                }}}.frame(height:28)
                if let r=map.records.first(where:{$0.pointIndex==s}) {
                    Text("Record \(hex(r.recordOffset)) · block \(hex(r.sectionOffset)) · words: "+r.words.map{String(format:"%04X",$0)}.joined(separator:" ")).font(.caption.monospaced()).textSelection(.enabled).lineLimit(3)
                }
            }
            Text("\(map.matchedLinks) / \(map.declaredLinks) declared links matched · \(map.crossBlockLinks) visible links across blocks · \(map.linksWithoutCoordinates) links lack coordinates").font(.caption)
            Text("\(map.decodedBlocks) decoded blocks · \(map.skippedBlocks) omitted blocks · \(map.skippedNodes) omitted nodes").font(.callout)
            Text("Connections are within this tile. Travel direction, restrictions, curved shapes, road classes and geographic projection remain undecoded; selecting neighbors explores connectivity, not a driving route.").font(.caption).foregroundStyle(.secondary)
            if !map.notes.isEmpty {
                DisclosureGroup("Decoder notes (\(map.notes.count))") {
                    ScrollView {Text(map.notes.joined(separator:"\n")).font(.caption.monospaced()).textSelection(.enabled).frame(maxWidth:.infinity,alignment:.leading)}.frame(maxHeight:100)
                }.font(.caption)
            }
        }
    }
}
