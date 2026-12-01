import Foundation

@main struct ProjectionTests {
    static func main() throws {
        // Independent OSM controls, including source addresses and branch checks.
        let data=try Data(contentsOf:URL(fileURLWithPath:"outputs/projection-validation.json"))
        let report=try JSONSerialization.jsonObject(with:data) as! [String:Any]
        let controls=report["controls"] as! [[String:Any]]
        try demand(controls.count>=300,"Missing independent geographic fixtures")
        var regions=Set<String>()
        for c in controls {
            regions.insert(c["region"] as! String)
            let p=c["native"] as! [Int],osm=c["osm_lon_lat"] as! [Double]
            let g=ED722Projection.geographic(x:Double(p[0]),y:Double(p[1]))
            let dx=(g.longitude-osm[0])*111320*cos(osm[1]*Double.pi/180)
            let dy=(g.latitude-osm[1])*111320
            try demand(hypot(dx,dy)<10.1,"OSM fixture regression")
        }
        try demand(regions.count==6,"Missing withheld regions")
        try demand(!ED722Projection.isValid(x:.nan,y:0) && !ED722Projection.isValid(x:0,y:.infinity),"Nonfinite input accepted")
        try demand(!ED722Projection.isValid(x:13_000_000,y:0) && !ED722Projection.isValid(x:0,y:10_000_000),"Out-of-world coordinates accepted")
        var header=[UInt8](repeating:0,count:100)
        for (i,b) in Array("XAC HEADER      ".utf8).enumerated() {header[i]=b}
        header[21]=9
        for (i,b) in Array("ED722".utf8).enumerated() {header[28+i]=b}
        try demand(ED722Projection.recognizes(header:header,name:"ED722_MO00_1.xac"),"ED722 header not recognized")
        header[32]=51
        try demand(!ED722Projection.recognizes(header:header,name:"ED722_MO00_1.xac"),"Filename alone trusted")
        for geographic in [true,false] {
            var map=DecodedMap()
            map.coordinateSystem=geographic ? ED722Projection.identifier:nil
            map.points=[MapPoint(x:-82800,y:6683333,sectionOffset:0,recordOffset:0),MapPoint(x:896600,y:4655900,sectionOffset:0,recordOffset:0)]
            for zoom in [0.05,1,32] {
                let view=GeometryViewport(map:map,size:CGSize(width:1024,height:700),zoom:zoom,pan:CGSize(width:91,height:-73),drag:CGSize(width:13,height:29))
                try demand(view.geographic==geographic,"Wrong viewport mode")
                for p in map.points {
                    let inverse=view.native(screen:view.project(p))
                    try demand(abs(inverse.x-Double(p.x))<0.0001 && abs(inverse.y-Double(p.y))<0.0001,"Pointer inverse drift")
                }
                let cursor=CGPoint(x:123,y:321),world=view.world(screen:cursor)
                let factor=1.5,center=CGPoint(x:512,y:350)
                let pan=CGSize(width:cursor.x-center.x-(cursor.x-center.x-91)*factor,height:cursor.y-center.y-(cursor.y-center.y+73)*factor)
                let a=GeometryViewport(map:map,size:view.size,zoom:zoom,pan:CGSize(width:91,height:-73),drag:.zero)
                let b=GeometryViewport(map:map,size:view.size,zoom:zoom*factor,pan:pan,drag:.zero)
                let fixed=b.screen(world:a.world(screen:cursor))
                try demand(hypot(fixed.x-cursor.x,fixed.y-cursor.y)<0.0001,"Cursor zoom drift")
                try demand(world.x.isFinite && world.y.isFinite,"Invalid world coordinate")
            }
        }
        print("Projection: \(controls.count) OSM fixtures across six regions; header gates, invalid ranges, viewport inverse and cursor zoom passed")
    }
}
