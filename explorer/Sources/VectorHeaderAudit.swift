import Foundation

// Read-only inventory of header candidates; field meanings are tested separately.
@main struct VectorHeaderAudit {
    static func main() throws {
        try demand(CommandLine.arguments.count<=2,"Usage: vector header audit [verified.iso]")
        let disc=try Disc(url:URL(fileURLWithPath:CommandLine.arguments.dropFirst().first ?? "mbndvdca-entg1v19.iso"))
        var rows:[[String:Any]]=[],errors:[[String:Any]]=[]
        var checkedBlocks=0,emptyMembers=0,partitionBytes=0
        for item in disc.members where item.kind=="xac" {
            do {
                let inspection=try disc.inspect(item)
                guard let headerSection=inspection.sections.first,headerSection.name=="XAC HEADER",headerSection.size>=172 else {throw ReadError.invalid("Missing versioned header")}
                let header=try disc.read(item.offset,headerSection.size)
                try demand(uint(header,20,2,big:true)==9,"Unsupported XAC header version")
                let sections=inspection.sections.filter{$0.name=="VEKTORBLOCK"}
                let partitions=try VectorBlockPartitions.parse(header:header,blocks:sections,member:item.name,memberSize:item.size)
                let sizes=sections.map(\.size)
                let rebuilt=try VectorBlockPartitions.encodeFields(base:partitions.base,blockSizes:sizes,cutoffOrdinals:partitions.cutoffOrdinals)
                let rebuiltSub=try VectorBlockPartitions.encodeSubcutoffFields(base:partitions.base,blockSizes:sizes,cutoffOrdinals:partitions.cutoffOrdinals,subcutoffOrdinals:partitions.subcutoffOrdinals)
                try demand(rebuilt==Array(header[112..<140]) && rebuiltSub==Array(header[164..<172]),"Vector boundary reconstruction differs from source")
                partitionBytes+=36
                if sections.isEmpty {emptyMembers+=1}
                var blocks:[[String:Any]]=[]
                var nodes=0,links=0
                let firstGlobalID=uint(header,108,big:true)
                try demand(firstGlobalID<=65535,"XAC first global ID outside u16")
                for (ordinal,s) in sections.enumerated() {
                    try demand(s.size>=76 && s.missing==0,"Missing vector header")
                    let b=try disc.read(item.offset+s.offset,76)
                    try demand(uint(b,20,2,big:true)==3,"Unsupported vector version")
                    try demand(uint(b,52,2,big:true)==firstGlobalID+ordinal && uint(b,54,2,big:true)==firstGlobalID,"Vector global ID sequence or repeated base mismatch")
                    nodes+=uint(b,50,2,big:true);links+=uint(b,48,2,big:true)
                    blocks.append(["offset":s.offset,"size":s.size,"links":uint(b,48,2,big:true),"nodes":uint(b,50,2,big:true),"global_id":uint(b,52,2,big:true),"bounds":stride(from:24,through:36,by:4).map{GeometryDecoder.signed32(b,$0)},"header_words":stride(from:54,through:74,by:2).map{uint(b,$0,2,big:true)}])
                }
                try demand(nodes==uint(header,100,big:true) && links==uint(header,104,big:true),"XAC vector count totals mismatch")
                checkedBlocks+=sections.count
                let fields=Dictionary(uniqueKeysWithValues:stride(from:100,to:header.count-3,by:4).map{(String($0),uint(header,$0,big:true))})
                rows.append(["member":item.name,"member_offset":item.offset,"member_size":item.size,"header_size":headerSection.size,"fields":fields,"blocks":blocks,"cutoff_ordinals":partitions.cutoffOrdinals,"subcutoff_ordinals":partitions.subcutoffOrdinals])
            } catch {errors.append(["member":item.name,"error":error.localizedDescription])}
        }
        let report:[String:Any]=["iso":disc.url.path,"iso_size":disc.size,"verified_manifest_files":disc.verifiedMD5Count,"members":rows,"errors":errors,"validated_blocks":checkedBlocks,"empty_members":emptyMembers,"rebuilt_partition_bytes":partitionBytes,"limitations":"Counts are reconciled against block header declarations. Geometry records and engine partition semantics are separate validations. Only fields 112..<140 and 164..<172 are inverse-encoded here."]
        try JSONSerialization.data(withJSONObject:report,options:[.sortedKeys]).write(to:URL(fileURLWithPath:"outputs/vector-header-inventory-v13.json"))
        print("Vector headers: \(rows.count) members, \(checkedBlocks) blocks, \(emptyMembers) empty members, \(partitionBytes) rebuilt bytes, \(errors.count) errors")
        try demand(errors.isEmpty,"Vector header inventory incomplete")
    }
}
