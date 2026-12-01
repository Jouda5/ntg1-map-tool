"""Experimental single-junction contraction using native link-additive costs.

The supported source profile explicitly permits all distinct turns on direct
bidirectional roads. It does not infer vendor classes, partitions or turn data.
"""
from dataclasses import dataclass
from itertools import combinations
import json

from .core import demand
from .detailed_vector_writer import GraphNode,GraphLink,EncodedVector
from .coarse_vector_writer import CoarseQuantities,encode_coarse_vector
from .geometry import GeometryDecoder
from .native_path_quantities import DirectedRoad,NativePathQuantity,compile_native_path_quantities
from .street_associations import StreetBlock,_vector_layout


@dataclass(frozen=True)
class NativeContraction:
    nodes: tuple[GraphNode, ...]
    links: tuple[GraphLink, ...]
    paths: dict[str, tuple[DirectedRoad, ...]]
    quantities: tuple[NativePathQuantity, ...]
    coarse: EncodedVector


def contract_native_junction(detailed, junction, coefficients, *, allow_all_distinct_turns,
                            shortcut_category, runtime_id, attribute_identity):
    """Eliminate one declared physical junction and emit every nonloop shortcut.

    Retained roads keep their identity, endpoint order and category. Each pair
    of incident roads with distinct outer endpoints produces a bidirectional
    shortcut; parallel choices stay distinct. Positive costs make omitted
    return-to-the-same-node loops unnecessary for shortest routes. All retained
    vertex-pair costs are preserved under the explicit turn-unrestricted policy.
    Paths use actual physical roads in one detailed vector; coordinate aliases
    never create a connection.
    """
    demand(type(allow_all_distinct_turns) is bool and allow_all_distinct_turns,
           'Contraction requires the explicit all-distinct-turns semantic profile')
    demand(type(shortcut_category) is int and 1<=shortcut_category<=7,
           'Explicit supported shortcut category required')
    _vector_layout(detailed)
    demand(type(junction) is str and junction in detailed.node_offsets,'Existing physical junction identity required')
    raw,attributes=detailed.vector,detailed.attributes
    demand(type(attributes) is bytes and len(attributes)==8220
           and attributes[:24]==b'ATTRIBUTE       '+(8200).to_bytes(4,'big')+b'\0\1\0\0',
           'Complete direct ATTRIBUTE frame required')
    graph=GeometryDecoder.block(raw[20:],0);GeometryDecoder.topology(graph,[0])
    names={offset:identity for identity,offset in detailed.node_offsets.items()}
    nodes=tuple(GraphNode(names[p.recordOffset],p.x,p.y) for p in graph.points)
    physical={e.recordOffset:e for e in graph.edges}
    roads=[]
    for identity,offset in sorted(detailed.forward_offsets.items(),key=lambda row:row[1]):
        edge=physical[offset]
        index=int.from_bytes(raw[offset+2:offset+4],'big')
        demand(index<2048,'Direct contraction attribute index required')
        word=int.from_bytes(attributes[28+4*index:32+4*index],'big')
        demand(1<=word<=7,'Only direct bidirectional category words are admitted by this contraction policy')
        roads.append(GraphLink(identity,names[graph.points[edge.from_].recordOffset],
            names[graph.points[edge.to].recordOffset],'both',word))
    incident=[r for r in roads if junction in (r.start,r.end)]
    demand(len(incident)>=2,'Contraction needs a nonterminal physical junction')
    kept=tuple(n for n in nodes if n.id!=junction)
    paths={};links=[]
    for road in roads:
        if road not in incident:
            identity=json.dumps(['edge',road.id],separators=(',',':'))
            links.append(GraphLink(identity,road.start,road.end,'both',road.category))
            paths[identity]=(DirectedRoad('detailed',road.id),)
    for pair in combinations(sorted(incident,key=lambda r:r.id),2):
        ordered=sorted(pair,key=lambda r:(r.end if r.start==junction else r.start,r.id))
        first,last=ordered
        source=first.end if first.start==junction else first.start
        target=last.end if last.start==junction else last.start
        if source==target:continue
        identity=json.dumps(['via',junction,first.id,last.id],separators=(',',':'))
        links.append(GraphLink(identity,source,target,'both',shortcut_category))
        paths[identity]=(DirectedRoad('detailed',first.id,first.start==junction),
                         DirectedRoad('detailed',last.id,last.end==junction))
    demand(links,'Contraction must retain at least one road')
    directed=[]
    for road in roads:
        directed += [(DirectedRoad('detailed',road.id),road.start,road.end),
                     (DirectedRoad('detailed',road.id,True),road.end,road.start)]
    turns=tuple((a,b) for a,source,target in directed for b,next_source,next_target in directed
                if target==next_source and a.road!=b.road)
    quantities=compile_native_path_quantities([StreetBlock('detailed',0,detailed,0)],
        {('detailed',n.id):n.id for n in nodes},coefficients,paths,allowed_turns=turns)
    coarse=encode_coarse_vector(kept,links,{q.id:CoarseQuantities(q.scalar,q.second) for q in quantities},
        runtime_id=runtime_id,first_runtime_id=runtime_id,attribute_identity=attribute_identity,dimension=2,has_second=True)
    return NativeContraction(kept,tuple(links),paths,quantities,coarse)
