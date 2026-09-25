import Foundation

// Whole-disc implementation coverage, separate from v37's fixed target trial.
@main struct POIExtensionCoverage {
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst())
        try demand(args.count==2,"Usage: poi-extension-coverage ISO NEW_JSON")
        try demand(!FileManager.default.fileExists(atPath:args[1]),"Output exists")
        let disc=try Disc(url:URL(fileURLWithPath:args[0]))
        var local=0,global=0,sections=0,extensions=0,references=0,bytes=0
        var statuses=[String:Int](),widths=[String:Int](),opaque=[[String:Any]]()
        for member in disc.members where member.kind=="xac" || member.kind=="poi" {
            for section in try disc.inspect(member).sections where section.name=="LOCAL POIS" || section.name=="GLOBAL POIS" {
                let isGlobal=section.name=="GLOBAL POIS"
                let pois=try POIDecoder.decode(disc.read(member.offset+section.offset+20,section.size-20),globalReferences:isGlobal)
                if isGlobal {global+=pois.count} else {local+=pois.count};sections+=1
                for poi in pois {
                    guard let ext=poi.referenceExtension else {continue}
                    extensions+=1;bytes+=poi.extensionBytes;statuses[ext.status,default:0]+=1
                    references+=ext.references.count
                    for r in ext.references {widths["\(r.linkPrefixBytes)+\(r.linkOffsetBytes)",default:0]+=1}
                    if ext.status != "decoded" {
                        opaque.append(["member":member.name,"poi_ordinal":poi.poiID,"reason":ext.reason ?? "unknown","raw_hex":ext.rawHex])
                    }
                }
            }
        }
        try demand(local==3040978 && global==15383,"Whole-disc POI counts")
        let result:[String:Any]=["verified_manifest_files":disc.verifiedMD5Count,"local_pois":local,"global_pois":global,"sections":sections,
                                 "extensions":extensions,"extension_bytes":bytes,"references":references,"statuses":statuses,"widths":widths,
                                 "opaque":opaque,"scope":"Whole-disc structural reader coverage only; target addresses and reference semantics validated only in the fixed v37 trial."]
        try JSONSerialization.data(withJSONObject:result,options:[.sortedKeys,.prettyPrinted]).write(to:URL(fileURLWithPath:args[1]),options:.withoutOverwriting)
        print("\(local) local + \(global) global POIs; \(extensions) extensions, \(references) decoded references, \(opaque.count) opaque")
    }
}
