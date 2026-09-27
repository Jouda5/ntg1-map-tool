import Foundation

@main struct POIFBBAudit {
    static func hex(_ b:[UInt8])->String {b.map{String(format:"%02x",$0)}.joined()}
    // Independent physical scan, followed by graph traversal over exact node starts.
    static func nodes(_ b:[UInt8],base:String="control_end") throws -> [[String:Any]] {
        var physical=[Int:[String:Any]](),at=0
        while at<b.count {
            let start=at
            try demand(at+2<=b.count,"FBB node bounds")
            let symbol=Int(b[at]),control=Int(b[at+1]);at+=2
            try demand(control&32==0,"Unsupported control bit")
            var value=control&15
            if control&16 != 0 {
                try demand(at<b.count && b[at]<128,"Unsupported/truncated integer")
                value=value*128+Int(b[at]);at+=1
            }
            let leaf=control&64 != 0
            let origin = base=="entry_start" ? start : base=="encoded_end" ? at : base=="body_start" ? 0 : start+2
            physical[start] = ["offset":start,"size":at-start,"byte":symbol,"control":control,"value":value,"leaf":leaf,
                               "child_offset":leaf ? NSNull():origin+value]
        }
        var queue:[(Int,[UInt8])]=[(0,[])],head=0,seen=Set<Int>()
        while head<queue.count {
            let (first,prefix)=queue[head];head+=1
            var cursor=first
            while true {
                guard var n=physical[cursor] else {throw ReadError.invalid("Child is not a node boundary")}
                try demand(seen.insert(cursor).inserted,"Shared/revisited node")
                let path=prefix+[UInt8(n["byte"] as! Int)],control=n["control"] as! Int
                n["prefix_hex"]=hex(path);physical[cursor]=n
                if control&64==0 {
                    let target=n["child_offset"] as! Int
                    try demand(target>=cursor+(n["size"] as! Int),"Non-forward child")
                    queue.append((target,path))
                }
                cursor+=n["size"] as! Int
                if control&128 != 0 {break}
            }
        }
        try demand(seen.count==physical.count,"Unreachable nodes")
        return physical.keys.sorted().map{physical[$0]!}
    }
    static func entries(_ b:[UInt8]) throws -> [[String:Any]] {
        var result=[[String:Any]](),at=0,category:Int?=nil,ended=false
        while at<b.count {
            let start=at
            try demand(at+4<=b.count,"Marker bounds")
            let magic=String(bytes:b[at..<at+4],encoding:.ascii);at+=4
            if magic=="FBBT" {
                try demand(at+2<=b.count,"Category bounds");category=uint(b,at,2,big:true);at+=2
                result.append(["kind":"category","offset":start,"category":category!])
            } else if magic=="FBB1" {
                try demand(at+4<=b.count,"Tree bounds")
                let city=uint(b,at,2,big:true),size=uint(b,at+2,2,big:true);at+=4
                try demand(size>0 && size<=b.count-at,"Body bounds")
                result.append(["kind":"tree","offset":start,"category":category.map{$0 as Any} ?? NSNull(),"city_name_id":city,"body_size":size,"nodes":try nodes(Array(b[at..<at+size]))]);at+=size
            } else if magic=="FBBx" {
                let padding=Array(b[at...]);try demand(padding.count==(4-at%4)%4 && padding.allSatisfy{$0==0},"Alignment")
                result.append(["kind":"end","offset":start,"padding_hex":hex(padding)]);ended=true;break
            } else {throw ReadError.invalid("Unknown marker")}
        }
        try demand(ended,"Missing terminator");return result
    }
    static func main() throws {
        let args=Array(CommandLine.arguments.dropFirst())
        try demand(args.count==3,"Usage: poi-fbb-audit ISO SELECTION NEW_DIRECTORY")
        let out=URL(fileURLWithPath:args[2],isDirectory:true)
        try demand(!FileManager.default.fileExists(atPath:out.path),"Output exists")
        let disc=try Disc(url:URL(fileURLWithPath:args[0]))
        let selection=try JSONSerialization.jsonObject(with:Data(contentsOf:URL(fileURLWithPath:args[1]))) as! [String:Any]
        try FileManager.default.createDirectory(at:out,withIntermediateDirectories:true)
        var total=0
        for requested in selection["members"] as! [[String:Any]] {
            let name=requested["member"] as! String
            guard let item=disc.members.first(where:{$0.name==name}),let s=try disc.inspect(item).sections.first(where:{$0.name=="LOCAL POIS"}) else {throw ReadError.invalid("Missing selected member")}
            let b=try disc.read(item.offset+s.offset+20,s.size-20),pois=try POIDecoder.decode(b)
            let start=uint(b,36,big:true)-20,size=uint(b,40,big:true)
            try demand(start>=0 && size<=b.count-start,"FBB region")
            let fbb=Array(b[start..<start+size]),trees=try entries(fbb)
            let streamStart=uint(b,8,big:true)-20,streamSize=uint(b,12,big:true),words=uint(b,16,big:true)-20
            let stream=Array(b[streamStart..<streamStart+streamSize]),tokens=try NameDecoder.tokens(b,offset:uint(b,46,big:true)-20)
            var cursor=0,previous:[UInt8]=[],starts=[Int]()
            for i in 0..<pois.count {
                let word=uint(b,words+2*i,2,big:true);starts.append(cursor)
                try demand(word&255<=previous.count,"Prefix")
                previous=try NameDecoder.readText(stream,at:&cursor,tokens:tokens,prefix:Array(previous.prefix(word&255)))
                for bit in 8..<16 where word&(1<<bit) != 0 {_ = try NameDecoder.readText(stream,at:&cursor,tokens:tokens)}
            }
            try demand(cursor==streamSize,"Text consumption")
            let ac=uint(b,24,big:true),ao=uint(b,28,big:true)-20
            try demand(ac==(pois.count+15)/16 && uint(b,32,big:true)==12*ac && ao>=0 && 12*ac<=b.count-ao,"Anchor framing")
            var anchors=[[String:Any]]()
            for i in 0..<ac {
                let p=ao+12*i,offset=uint(b,p+8,big:true)
                try demand(offset==starts[16*i],"Anchor text start")
                anchors.append(["index":i,"offset":p,"key_hex":hex(Array(b[p..<p+8])),"text_offset":offset,"poi_ordinal":16*i])
            }
            var controls=[String:Int]()
            for tree in trees where tree["kind"] as? String == "tree" {
                let p=(tree["offset"] as! Int)+8,n=tree["body_size"] as! Int
                for base in ["entry_start","encoded_end","body_start"] {
                    let valid=(try? nodes(Array(fbb[p..<p+n]),base:base)) != nil
                    controls[base+(valid ? ":structurally_valid":":rejected"),default:0]+=1
                }
            }
            let data:[String:Any] = ["member":name,"fbb_iso_offset":item.offset+s.offset+20+start,"fbb_raw_hex":hex(fbb),"entries":trees,"anchors":anchors,"text_starts":starts,"address_controls":controls]
            try JSONSerialization.data(withJSONObject:data,options:.sortedKeys).write(to:out.appendingPathComponent(name+".fbb.json"),options:.withoutOverwriting)
            let encoder=JSONEncoder();encoder.outputFormatting=[.sortedKeys]
            try encoder.encode(pois).write(to:out.appendingPathComponent(name+".pois.json"),options:.withoutOverwriting);total+=pois.count
        }
        let summary=["verified_manifest_files":disc.verifiedMD5Count,"records":total]
        try JSONSerialization.data(withJSONObject:summary,options:.sortedKeys).write(to:out.appendingPathComponent("summary.json"),options:.withoutOverwriting)
        print(summary)
    }
}
