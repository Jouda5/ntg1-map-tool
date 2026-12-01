import Foundation
import CryptoKit

struct GeometryInputRequest: Codable {
    let member:String
    let source:Int
    let target:Int
    let reason:String
    let prefix:[Int]
}
struct GeometryInputSelection: Codable {
    let iso:String
    let verified_manifest_files:Int
    let requests:[GeometryInputRequest]
    let inventory_members:[String]?
}

@main struct GeometryInputAudit {
    static func object<T:Encodable>(_ value:T) throws -> Any {
        try JSONSerialization.jsonObject(with:JSONEncoder().encode(value))
    }
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst())
        try demand(args.isEmpty || args==["--fresh"] || args==["--junction"] || args==["--ordering"] || args==["--metric"] || args==["--precision"],"Usage: geometry input audit [--fresh | --junction | --ordering | --metric | --precision]")
        let fresh = args==["--fresh"]
        let junction = args==["--junction"]
        let ordering = args==["--ordering"]
        let metric = args==["--metric"]
        let precision = args==["--precision"]
        let selectionURL=URL(fileURLWithPath:precision ? "work/geometry-input-selection-v28.json":metric ? "work/geometry-input-selection-v26.json":ordering ? "work/geometry-input-selection-v24.json":junction ? "work/geometry-input-selection-v22.json":fresh ? "work/geometry-input-fresh-selection-v20.json":"work/geometry-input-selection-v20.json")
        let selectionBytes=try Data(contentsOf:selectionURL)
        let selection=try JSONDecoder().decode(GeometryInputSelection.self,from:selectionBytes)
        try demand(selection.verified_manifest_files==9,"Selection lacks verified provenance")
        let disc=try Disc(url:URL(fileURLWithPath:selection.iso))
        var exported:[[String:Any]]=[]
        for name in Set(selection.requests.map(\.member)+(selection.inventory_members ?? [])).sorted() {
            guard let item=disc.members.first(where:{$0.name==name}) else {throw ReadError.invalid("Selected member absent")}
            let map=try GeometryDecoder.decode(disc,item)
            try demand(map.skippedBlocks==0 && map.skippedNodes==0 && map.matchedLinks==map.declaredLinks,"Incomplete geometry")
            let byOffset=Dictionary(uniqueKeysWithValues:map.edges.enumerated().map{($0.element.recordOffset,$0.offset)})
            let byPoint=Dictionary(uniqueKeysWithValues:map.records.compactMap{r in r.pointIndex.map{($0,r)}})
            var incident=Array(repeating:[Int](),count:map.points.count)
            for (i,e) in map.edges.enumerated() {incident[e.from].append(i);incident[e.to].append(i)}
            var nodes=Set<Int>(), cases:[[String:Any]]=[]
            for request in selection.requests.filter({$0.member==name}) {
                guard let si=byOffset[request.source],let ti=byOffset[request.target] else {throw ReadError.invalid("Requested descriptor absent")}
                let refs=(map.edges[si].attributeDecoding?.localReferences ?? []).filter{$0.resolvedTargetByteOffset==request.target && $0.prefixValues==request.prefix}
                try demand(refs.count==1,"Selected reference is not unique")
                guard let ends=refs[0].endpointSelection else {throw ReadError.invalid("Missing endpoint context")}
                let walk=ForcedLocalWalk.trace(edges:map.edges,incident:incident,source:si,target:ti,selection:ends)
                try demand(walk.status=="forced","Selected forward path not forced")
                for (j,k) in walk.edgeIndices.enumerated() {
                    let e=map.edges[k]
                    try demand(Set([e.from,e.to])==Set([walk.nodes[j],walk.nodes[j+1]]) && k != si && k != ti,"Invalid independent path incidence")
                }
                let reverse=ForcedLocalWalk.trace(edges:map.edges,incident:incident,source:ti,target:si,selection:LocalLinkEndpointSelection(source:ends.target,target:ends.source,compatibleReciprocalRecords:1))
                nodes.formUnion(walk.nodes)
                for k in [si,ti] {nodes.insert(map.edges[k].from);nodes.insert(map.edges[k].to)}
                cases.append(["request":try object(request),"reference":try object(refs[0]),"node_indices":walk.nodes,"path_descriptors":walk.edgeIndices.map{map.edges[$0].recordOffset},"reverse_status":reverse.status,"reverse_path_descriptors":reverse.edgeIndices.map{map.edges[$0].recordOffset}])
            }
            // Deterministic raw-node controls, chosen independently of quantity residuals.
            let controlNodes=map.points.indices.filter{$0%997==13}
            nodes.formUnion(controlNodes)
            var edgeIndices=Set(nodes.flatMap{incident[$0]})
            if ordering {
                // One-hop reference closure: include every target payload and
                // reciprocal record of the selected incident links. Do not
                // imply that every further relationship is in this export.
                for k in Array(edgeIndices) {
                    for r in map.edges[k].attributeDecoding?.localReferences ?? [] {
                        guard let at=r.resolvedTargetByteOffset,let target=byOffset[at] else {throw ReadError.invalid("Missing selected relationship target")}
                        edgeIndices.insert(target)
                    }
                }
            }
            for k in edgeIndices {nodes.insert(map.edges[k].from);nodes.insert(map.edges[k].to)}
            var nodeObjects:[[String:Any]]=[]
            for n in nodes.sorted() {
                guard let record=byPoint[n] else {throw ReadError.invalid("Missing node record")}
                let layout=try GeometryDecoder.nodeLayout(record)
                let raw=try disc.read(item.offset+record.recordOffset,record.words.count*2+2)
                try demand(stride(from:0,to:raw.count-2,by:2).map{uint(raw,$0,2,big:true)}==record.words && uint(raw,raw.count-2,2,big:true)==record.nodeIndex,"Node source bytes or backlink mismatch")
                nodeObjects.append(["point_index":n,"point":try object(map.points[n]),"record":try object(record),"metadata_words":layout.metadata,"tail_words":layout.tail,"iso_byte_offset":item.offset+record.recordOffset,"backlink_word":record.nodeIndex,"incident_descriptors":incident[n].map{map.edges[$0].recordOffset},"is_control":controlNodes.contains(n)])
            }
            var histogram:[String:Int]=[:],metadataRecords:[[String:Any]]=[]
            var descriptorToEdge:[Int:Int]=[:]
            for e in map.edges {
                descriptorToEdge[e.recordOffset]=e.recordOffset
                if let reverse=e.reverseRecordOffset {descriptorToEdge[reverse]=e.recordOffset}
            }
            for r in map.records {
                let layout=try GeometryDecoder.nodeLayout(r)
                let degree=r.pointIndex.map{incident[$0].count} ?? -1
                histogram["\(r.coordinateWords)/\(layout.metadata.count)/\(degree)",default:0]+=1
                if !layout.metadata.isEmpty {
                    let ordered=try layout.links.map { field -> Int in
                        guard let at=descriptorToEdge[r.recordOffset+2*field.position] else {throw ReadError.invalid("Metadata node descriptor does not resolve")}
                        return at
                    }
                    metadataRecords.append(["record_offset":r.recordOffset,"section_offset":r.sectionOffset,"iso_byte_offset":item.offset+r.recordOffset,"prefix":r.words[0],"coordinate_words":r.coordinateWords,"metadata_words":layout.metadata,"ordered_incident_descriptors":ordered,"tail_words":layout.tail])
                }
            }
            let sections=try disc.inspect(item).sections
            let memberBytes=Data(try disc.read(item.offset,item.size))
            exported.append(["member":name,"member_iso_offset":item.offset,"member_size":item.size,"member_sha256":SHA256.hash(data:memberBytes).map{String(format:"%02x",$0)}.joined(),"sections":try object(sections),"cases":cases,"nodes":nodeObjects,"metadata_records":metadataRecords,"edges":try object(edgeIndices.sorted().map{map.edges[$0]}),"node_layout_histogram_coordinateWords_metadataWords_degree":histogram,"total_nodes":map.points.count,"total_edges":map.edges.count])
            print("Geometry inputs: \(name), \(nodeObjects.count) raw nodes, \(edgeIndices.count) incident edges");fflush(stdout)
        }
        let out:[String:Any]=["iso":disc.url.path,"verified_manifest_files":disc.verifiedMD5Count,"selection_sha256":SHA256.hash(data:selectionBytes).map{String(format:"%02x",$0)}.joined(),"members":exported,"limitations":"Targeted residual fixtures and deterministic controls, not untouched validation. Metadata remains raw. Every selected node checked against source bytes and backlink; source is read-only."]
        try JSONSerialization.data(withJSONObject:out,options:[.sortedKeys]).write(to:URL(fileURLWithPath:precision ? "outputs/geometry-input-fixtures-v28.json":metric ? "outputs/geometry-input-fixtures-v26.json":ordering ? "outputs/geometry-input-fixtures-v24.json":junction ? "outputs/geometry-input-fixtures-v22.json":fresh ? "outputs/geometry-input-fresh-v20.json":"outputs/geometry-input-fixtures-v20.json"))
    }
}
