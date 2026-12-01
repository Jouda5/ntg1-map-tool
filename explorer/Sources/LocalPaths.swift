import Foundation

// Analysis only: topology forces these walks under the stated exclusions.
// A forced walk is not an assertion of vendor routing or legal travel.
struct ForcedLocalWalk {
    let status:String
    let nodes:[Int]
    let edgeIndices:[Int]
    static func trace(edges:[MapEdge],incident:[[Int]],source:Int,target:Int,selection:LocalLinkEndpointSelection) -> ForcedLocalWalk {
        let a=edges[source],b=edges[target]
        var node=selection.source == .from ? a.from:a.to
        let end=selection.target == .from ? b.from:b.to
        var nodes=[node],walk:[Int]=[],seen:Set<Int>=[node],previous=source
        while node != end {
            let options=incident[node].filter{$0 != previous}
            guard options.count==1 else {return ForcedLocalWalk(status:options.isEmpty ? "dead_end":"branch",nodes:nodes,edgeIndices:walk)}
            let index=options[0],edge=edges[index]
            let next=edge.from==node ? edge.to:edge.from
            if index==target || seen.contains(next) {return ForcedLocalWalk(status:"excluded_edge_or_cycle",nodes:nodes,edgeIndices:walk)}
            walk.append(index);nodes.append(next);seen.insert(next);previous=index;node=next
        }
        return ForcedLocalWalk(status:"forced",nodes:nodes,edgeIndices:walk)
    }
    // Equirectangular ground distance using the independently established ED722
    // transform. This local-chord approximation does not include unknown shapes.
    static func metres(_ a:MapPoint,_ b:MapPoint) -> Double {
        let meanLat=Double(a.y+b.y)*0.5*0.000009*Double.pi/180
        return hypot(Double(a.x-b.x)/72000*111195*cos(meanLat),Double(a.y-b.y)*0.000009*111195)
    }
}

