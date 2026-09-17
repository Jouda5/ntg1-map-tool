import Foundation
import CryptoKit

// Bounded spatial search. This preserves source bytes and makes no claim about
// unknown coordinate formats outside VEKTORBLOCK sections.
@main struct CompanionPrecisionAudit {
    static func object<T: Encodable>(_ value:T) throws -> Any {
        try JSONSerialization.jsonObject(with:JSONEncoder().encode(value))
    }
    static func hash(_ data:Data)->String { SHA256.hash(data:data).map{String(format:"%02x",$0)}.joined() }
    static func main() throws {
        let inputURL=URL(fileURLWithPath:"outputs/metric-counterexamples-v26.json")
        let inputBytes=try Data(contentsOf:inputURL)
        let input=try JSONSerialization.jsonObject(with:inputBytes) as! [String:Any]
        let cases=(input["cases"] as! [[String:Any]]).filter{($0["member"] as! String)=="ED722_SP3A_1.xac"}
        let targets=cases.flatMap{$0["points"] as! [[Int]]}
        try demand(cases.count==2 && targets.count==12,"Expected the two frozen SP3A cases")
        let disc=try Disc(url:URL(fileURLWithPath:input["iso"] as! String))
        var checkedSections=0,checkedMembers=0,selected:[[String:Any]]=[]
        var memberInventory:[[String:Any]]=[]
        let radius=2
        for item in disc.members where item.kind=="xac" || item.kind=="b" {
            checkedMembers+=1
            let sections=try disc.inspect(item).sections
            memberInventory.append(["member":item.name,"offset":item.offset,"size":item.size,"sections":try object(sections)])
            for section in sections where section.name=="VEKTORBLOCK" {
                checkedSections+=1
                let header=try disc.read(item.offset+section.offset+20,36)
                let bounds=[4,8,12,16].map{GeometryDecoder.signed32(header,$0)}
                guard targets.contains(where:{$0[0]+radius>=bounds[0] && $0[0]-radius<=bounds[2] && $0[1]+radius>=bounds[1] && $0[1]-radius<=bounds[3]}) else {continue}
                let bytes=try disc.read(item.offset+section.offset,section.size)
                let map=try GeometryDecoder.block(Array(bytes.dropFirst(20)),sectionOffset:section.offset)
                try demand(map.skippedNodes==0 && map.points.count==map.declaredNodes,"Incomplete candidate-block coordinates")
                var nodes:[[String:Any]]=[]
                for record in map.records {
                    guard let pointIndex=record.pointIndex else{throw ReadError.invalid("Missing candidate coordinates")}
                    let point=map.points[pointIndex]
                    let near=targets.enumerated().filter{abs(point.x-$0.element[0])<=radius && abs(point.y-$0.element[1])<=radius}.map{$0.offset}
                    guard !near.isEmpty else {continue}
                    let layout=try GeometryDecoder.nodeLayout(record)
                    nodes.append(["point":try object(point),"record":try object(record),"near_target_indices":near,"metadata_words":layout.metadata,"tail_words":layout.tail,"links":layout.links.map{["position":$0.position,"word":$0.word,"payload":$0.payload] as [String:Any]}])
                }
                selected.append(["member":item.name,"section_offset":section.offset,"iso_byte_offset":item.offset+section.offset,"section_size":section.size,"global_id":uint(header,32,2,big:true),"bounds":bounds,"block_sha256":hash(Data(bytes)),"decoded_nodes":map.points.count,"near_nodes":nodes])
            }
        }
        let output:[String:Any]=["iso":disc.url.path,"iso_size":disc.size,"verified_manifest_files":disc.verifiedMD5Count,"input_sha256":hash(inputBytes),"cases":cases.map{["member":$0["member"]!,"source":$0["source"]!,"target":$0["target"]!,"points":$0["points"]!,"node_records":$0["node_records"]!]},"radius_native_units":radius,"vector_members_scanned":checkedMembers,"vector_sections_scanned":checkedSections,"members":memberInventory,"selected_blocks":selected,"limitations":"Search covers decoded integer coordinates in every VEKTORBLOCK section of XAC and .b members. Blocks are selected by their declared bounding boxes. Unknown geometry representations and non-vector sections are not excluded as precision sources; coordinate coincidence alone is not a semantic association."]
        try JSONSerialization.data(withJSONObject:output,options:[.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/companion-precision-source-v27.json"))
        print("PASS: scanned \(checkedSections) vector sections in \(checkedMembers) members; selected \(selected.count) blocks")
    }
}
