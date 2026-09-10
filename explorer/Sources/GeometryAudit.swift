import Foundation
import AppKit

@main struct GeometryAudit {
    static func render(_ map:DecodedMap, name:String, to url:URL) throws {
        let width=1400,height=1000
        let bitmap=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:width,pixelsHigh:height,bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,bytesPerRow:0,bitsPerPixel:0)!
        NSGraphicsContext.saveGraphicsState();defer{NSGraphicsContext.restoreGraphicsState()}
        NSGraphicsContext.current=NSGraphicsContext(bitmapImageRep:bitmap)
        let ctx=NSGraphicsContext.current!.cgContext
        ctx.setFillColor(NSColor(calibratedRed:0.025,green:0.055,blue:0.085,alpha:1).cgColor);ctx.fill(CGRect(x:0,y:0,width:width,height:height))
        if !map.points.isEmpty {
            let minX=Double(map.points.map(\.x).min()!),maxX=Double(map.points.map(\.x).max()!)
            let minY=Double(map.points.map(\.y).min()!),maxY=Double(map.points.map(\.y).max()!)
            let scale=min(1300/max(1,maxX-minX),820/max(1,maxY-minY))
            func project(_ p:MapPoint)->CGPoint {CGPoint(x:700+(Double(p.x)-(minX+maxX)/2)*scale,y:470+(Double(p.y)-(minY+maxY)/2)*scale)}
            ctx.setStrokeColor(NSColor.cyan.withAlphaComponent(0.8).cgColor);ctx.setLineWidth(1.2)
            for edge in map.edges {ctx.move(to:project(map.points[edge.from]));ctx.addLine(to:project(map.points[edge.to]))};ctx.strokePath()
        }
        let title=NSAttributedString(string:name+" · experimental node/link geometry",attributes:[.font:NSFont.systemFont(ofSize:27,weight:.semibold),.foregroundColor:NSColor.white])
        title.draw(at:NSPoint(x:35,y:940))
        let subtitle=NSAttributedString(string:"\(map.points.count) nodes   ·   \(map.edges.count) links (\(map.crossBlockLinks) across blocks)   ·   native coordinates",attributes:[.font:NSFont.systemFont(ofSize:16),.foregroundColor:NSColor.lightGray])
        subtitle.draw(at:NSPoint(x:35,y:905))
        let data=bitmap.representation(using:.png,properties:[:])!;try data.write(to:url)
    }
    static func main() throws {
        let args=CommandLine.arguments
        guard args.count==4 || (args.count==5 && args[4]=="--all") else {print("Usage: ntg-geometry-audit ISO MAP OUTPUT_DIRECTORY [--all]");return}
        let all=args.count==5
        let disc=try Disc(url:URL(fileURLWithPath:args[1]),mapURL:URL(fileURLWithPath:args[2]))
        let output=URL(fileURLWithPath:args[3]);try FileManager.default.createDirectory(at:output,withIntermediateDirectories:true)
        let directory=try TileDirectory.decode(disc)
        let encoder=JSONEncoder();encoder.outputFormatting=[.prettyPrinted,.sortedKeys]
        try encoder.encode(directory).write(to:output.appendingPathComponent("tile-directory.json"))
        let named=["ED722_MO00_1.xac","ED722_VA01_1.xac","ED722_CZ00_1.xac","ED722_UK00_1.xac","ED722_GR0V_2.xac","ED722_DE28_1.xac"]
        let tiles=disc.members.filter{$0.kind=="xac"}
        var chosen=Set(named)
        for i in stride(from:0,to:tiles.count,by:97){chosen.insert(tiles[i].name)}
        if all {chosen=Set(tiles.map(\.name))}
        var rows:[[String:Any]]=[]
        var nameRows:[[String:Any]]=[]
        for item in tiles where chosen.contains(item.name) {
            let map=try GeometryDecoder.decode(disc,item)
            do {
                let tables=try NameDecoder.decode(disc,item)
                nameRows.append(["name":item.name,"tables":tables.count,"declared_names":tables.reduce(0){$0+$1.declaredNames},"entries":tables.reduce(0){$0+$1.entries.count}])
                if item.name=="ED722_MO00_1.xac" {let e=JSONEncoder();e.outputFormatting=[.prettyPrinted,.sortedKeys];try e.encode(tables).write(to:output.appendingPathComponent("monaco-name-tables.json"))}
            } catch {nameRows.append(["name":item.name,"error":error.localizedDescription])}
            rows.append(["name":item.name,"blocks":map.decodedBlocks,"skipped_blocks":map.skippedBlocks,"nodes":map.points.count,"skipped_nodes":map.skippedNodes,"links":map.edges.count,"matched_links":map.matchedLinks,"cross_block_links":map.crossBlockLinks,"links_without_coordinates":map.linksWithoutCoordinates,"name_associations":map.nameAssociations?.links.count ?? 0,"unmatched_name_links":map.unmatchedNameLinks,"declared_nodes":map.declaredNodes,"declared_links":map.declaredLinks,"notes":map.notes])
            if named.contains(item.name) {
                if ["ED722_MO00_1.xac","ED722_VA01_1.xac","ED722_CZ00_1.xac"].contains(item.name) {try render(map,name:item.name,to:output.appendingPathComponent(item.name+".png"))}
                if item.name=="ED722_MO00_1.xac" {
                    let e=JSONEncoder();e.outputFormatting=[.prettyPrinted,.sortedKeys]
                    try e.encode(map).write(to:output.appendingPathComponent("monaco-geometry.json"))
                }
            }
            if rows.count%100==0 {print("Audited \(rows.count) / \(chosen.count) tiles");fflush(stdout)}
        }
        let report:[String:Any]=["iso":disc.url.path,"map":disc.mapURL!.path,"selection":all ? "All XAC members":"Every 97th XAC file plus six named examples","tiles_tested":rows.count,"tiles":rows,"name_tables":nameRows]
        try JSONSerialization.data(withJSONObject:report,options:[.prettyPrinted,.sortedKeys]).write(to:output.appendingPathComponent("geometry-validation.json"))
        print("Geometry audit completed for \(rows.count) tiles.")
    }
}
