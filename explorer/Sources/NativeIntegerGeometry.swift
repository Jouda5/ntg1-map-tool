import Foundation

// Analysis-only candidate. Failures are retained; this is not a general writer.
enum NativeIntegerGeometry {
    struct Measurement {
        let length:Int
        let angular:Int
        let lengths:[Int]
        let headings:[Int]
    }
    static func measure(_ points:[[Int]]) throws -> Measurement? {
        try demand(points.count>=4 && points.allSatisfy{$0.count==2 && abs($0[0])<20_000_000 && abs($0[1])<10_000_000},"Invalid native path")
        var lengths:[Int]=[],headings:[Int]=[]
        for i in 1..<points.count {
            let a=points[i-1],b=points[i],dx=b[0]-a[0],dy=b[1]-a[1]
            let latitude=Double(a[1]+b[1])*0.5*0.000009*Double.pi/180
            let xMagnitude=Int(floor(Double(abs(dx))*(125.0/81.0)*cos(latitude)+0.5))
            let x=dx<0 ? -xMagnitude:xMagnitude
            if x==0 && dy==0 {return nil}
            let squared=x*x+dy*dy
            var root=Int(sqrt(Double(squared)))
            while (root+1)*(root+1)<=squared {root+=1}
            while root*root>squared {root-=1}
            lengths.append(root+(4*squared >= (2*root+1)*(2*root+1) ? 1:0))
            let degrees=atan2(Double(dy),Double(x))*180/Double.pi
            headings.append(Int(floor((degrees<0 ? degrees+360:degrees)+0.5))%360)
        }
        let angular=zip(headings,headings.dropFirst()).reduce(0){sum,pair in
            let delta=abs(pair.1-pair.0);return sum+min(delta,360-delta)
        }
        return Measurement(length:lengths.dropFirst().dropLast().reduce(0,+),angular:angular,lengths:lengths,headings:headings)
    }
    static func selfTest() throws {
        let points=[[0,0],[0,100],[0,105],[0,-95]]
        guard let a=try measure(points),let b=try measure(Array(points.reversed())) else {throw ReadError.invalid("Missing candidate measurement")}
        try demand(a.length==5 && a.angular==180 && a.length==b.length && a.angular==b.angular,"Native integer geometry boundary/reversal test")
        try demand(try measure([[0,0],[0,1],[0,1],[0,2]])==nil,"Zero heading accepted")
        print("PASS: native integer geometry candidate self-tests")
    }
}
