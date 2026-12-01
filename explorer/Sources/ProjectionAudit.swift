import Foundation
import CryptoKit

@main struct ProjectionAudit {
    static func main() throws {
        let disc=try Disc(url:URL(fileURLWithPath:"ntg1.iso"),mapURL:URL(fileURLWithPath:"ntg1.map"))
        var rows:[[String:Any]]=[],omitted:[[String:Any]]=[]
        for item in disc.members where item.kind=="xac" {
            guard item.size>=100 && disc.missing(item.offset,100)==0 else {
                omitted.append(["name":item.name,"reason":"short or unreadable header"]);continue
            }
            guard let bounds=TileBounds.header(try disc.read(item.offset,100)) else {
                omitted.append(["name":item.name,"reason":"unsupported header or unordered bounds"]);continue
            }
            rows.append(["name":item.name,"offset":item.offset,"bounds":[bounds.minX,bounds.minY,bounds.maxX,bounds.maxY]])
        }
        let names=CommandLine.arguments.dropFirst()
        var samples:[[String:Any]]=[]
        for name in names {
            guard let item=disc.members.first(where:{$0.name==name}) else {continue}
            let map=try GeometryDecoder.decode(disc,item)
            samples.append(["name":name,"offset":item.offset,"points":map.points.map{[$0.x,$0.y,$0.sectionOffset,$0.recordOffset]},"edges":map.edges.map{[$0.from,$0.to]},"notes":map.notes])
        }
        let mapData=try Data(contentsOf:disc.mapURL!)
        let digest=SHA256.hash(data:mapData).map{String(format:"%02x",$0)}.joined()
        var headers:[[String:Any]]=[]
        for name in ["ED722.xah","ED722_MO00_1.xac","ED722_VA01_1.xac"] {
            guard let item=disc.members.first(where:{$0.name==name}),let first=try disc.inspect(item).sections.first,first.missing==0 else {continue}
            headers.append(["name":name,"iso_offset":item.offset,"hex":try disc.read(item.offset,first.size).map{String(format:"%02x",$0)}.joined()])
        }
        let report:[String:Any]=["bounds":rows,"omitted_headers":omitted,"raw_headers":headers,"samples":samples,"iso":disc.url.path,"iso_bytes":disc.size,"map":disc.mapURL!.path,"map_sha256":digest]
        try JSONSerialization.data(withJSONObject:report,options:[.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/projection-inventory.json"))
        print("Inventoried \(rows.count) headers and \(samples.count) decoded samples")
    }
}
