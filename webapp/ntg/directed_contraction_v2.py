"""Contract one explicit physical junction in a direct directed graph.

The emitted walk permissions are derived from actual road directions. This
supports topology-projected turns, not vendor hierarchy class selection or
native whole-route transfer-cost aggregation.
"""
import json

from .core import demand
from .detailed_vector_writer import GraphNode,GraphLink
from .coarse_vector_writer import CoarseQuantities,encode_coarse_vector
from .native_contraction import NativeContraction
from .native_path_quantities import DirectedRoad
from .native_path_quantities_internal import compile_internal_path_quantities
from .street_associations import StreetBlock,_vector_layout
from .geometry import GeometryDecoder


def contract_directed_junction(detailed,junction,coefficients,*,shortcut_category,runtime_id,attribute_identity,internal_connectors):
    _vector_layout(detailed)
    demand(junction in detailed.node_offsets and type(shortcut_category) is int and 1<=shortcut_category<=7,
           'Existing junction and explicit shortcut category required')
    graph=GeometryDecoder.block(detailed.vector[20:],0);GeometryDecoder.topology(graph,[0])
    names={at:key for key,at in detailed.node_offsets.items()}
    nodes=tuple(GraphNode(names[p.recordOffset],p.x,p.y) for p in graph.points)
    edges={e.recordOffset:e for e in graph.edges};roads=[]
    for key,at in sorted(detailed.forward_offsets.items(),key=lambda x:x[1]):
        index=int.from_bytes(detailed.vector[at+2:at+4],'big')
        demand(index<2048,'Direct contraction dictionary required')
        word=int.from_bytes(detailed.attributes[28+4*index:32+4*index],'big')
        demand(word&~31==0 and 1<=word&7<=7 and word>>3 in (0,1,2),'Supported direct direction/category required')
        e=edges[at]
        roads.append(GraphLink(key,names[graph.points[e.from_].recordOffset],names[graph.points[e.to].recordOffset],
                               ('both','forward','reverse')[word>>3],word&7))
    incident={r.id for r in roads if junction in (r.start,r.end)}
    demand(len(incident)>=2,'Nonterminal contraction junction required')
    arcs=[]
    for road in roads:
        if road.direction in ('forward','both'):arcs.append((DirectedRoad('detailed',road.id),road.start,road.end))
        if road.direction in ('reverse','both'):arcs.append((DirectedRoad('detailed',road.id,True),road.end,road.start))
    turns=tuple((a,b) for a,start,end in arcs for b,next_start,next_end in arcs if end==next_start and a.road!=b.road)
    kept=tuple(n for n in nodes if n.id!=junction);links=[];paths={}
    for road in roads:
        if road.id not in incident:
            identity=json.dumps(['edge',road.id],separators=(',',':'))
            source,target,reverse=(road.end,road.start,True) if road.direction=='reverse' else (road.start,road.end,False)
            links.append(GraphLink(identity,source,target,'both' if road.direction=='both' else 'forward',road.category))
            paths[identity]=(DirectedRoad('detailed',road.id,reverse),)
    for left,start,middle in arcs:
        if middle!=junction:continue
        for right,middle2,end in arcs:
            if middle2!=junction or start==end or left.road==right.road:continue
            identity=json.dumps(['via',junction,left.road,left.reverse,right.road,right.reverse],separators=(',',':'))
            links.append(GraphLink(identity,start,end,'forward',shortcut_category))
            paths[identity]=(left,right)
    demand(links,'Contraction must retain a physical road')
    values=compile_internal_path_quantities([StreetBlock('detailed',0,detailed,0)],
        {('detailed',n.id):n.id for n in nodes},coefficients,paths,allowed_turns=turns,internal_connectors=internal_connectors)
    coarse=encode_coarse_vector(kept,links,{q.id:CoarseQuantities(q.scalar,q.second) for q in values},
        runtime_id=runtime_id,first_runtime_id=runtime_id,attribute_identity=attribute_identity,dimension=2,has_second=True)
    return NativeContraction(kept,tuple(links),paths,values,coarse)
