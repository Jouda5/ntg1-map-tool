"""Represent explicit directed turn permissions as physical one-way ports.

Each permitted original traversal has its own straight road and two physical
ports. Zero-length one-way connectors encode exactly the allowed distinct-road
movements. This is an experimental topology compiler; native cost, presentation
and image admission remain separate requirements.
"""
from dataclasses import dataclass
import json

from .core import demand
from .detailed_vector_writer import GraphNode,GraphLink


@dataclass(frozen=True)
class DirectedTurnTopology:
    nodes: tuple[GraphNode,...]
    links: tuple[GraphLink,...]
    arcs: dict[str,tuple[str,int]]
    connectors: dict[str,tuple[str,str,str]]
    ports: dict[tuple[str,str],str]


def compile_directed_turn_topology(nodes,links,restrictions):
    """Preserve allowed directions and every declared distinct-road movement.

    Restrictions map a physical junction to ordered original road identities.
    U-turns on the same original road are outside the admitted semantic policy.
    Coincident coordinates never merge physical ports.
    """
    nodes,links=tuple(nodes),tuple(links)
    by_node={n.id:n for n in nodes};by_link={r.id:r for r in links}
    demand(nodes and len(by_node)==len(nodes) and len(by_link)==len(links),'Distinct original graph identities required')
    demand(all(type(n) is GraphNode for n in nodes) and all(type(r) is GraphLink and
        r.start in by_node and r.end in by_node and r.start!=r.end and
        r.direction in ('both','forward','reverse') and type(r.category) is int and 1<=r.category<=7 for r in links),
        'Supported original directed roads required')
    demand(type(restrictions) is dict and set(restrictions)<=set(by_node),'Known restriction junctions required')
    traversals=[]
    for road in links:
        if road.direction in ('both','forward'):
            traversals.append((road.id,road.id,1,road.start,road.end,road.category))
        if road.direction in ('both','reverse'):
            identity=road.id if road.direction=='reverse' else json.dumps(['reverse',road.id],separators=(',',':'))
            demand(identity==road.id or identity not in by_link,'Generated reverse-road identity collision')
            traversals.append((identity,road.id,0,road.end,road.start,road.category))
    incoming={n.id:[] for n in nodes};outgoing={n.id:[] for n in nodes}
    for row in traversals:
        outgoing[row[3]].append(row);incoming[row[4]].append(row)
    denied=set()
    for junction,movements in restrictions.items():
        demand(type(movements) in (list,tuple) and len(set(map(tuple,movements)))==len(movements),
               'Distinct explicit movement pairs required')
        for movement in movements:
            demand(type(movement) in (tuple,list) and len(movement)==2,'Ordered arrival/departure pair required')
            a,b=movement
            demand(a!=b and any(r[1]==a for r in incoming[junction]) and
                   any(r[1]==b for r in outgoing[junction]),'Restriction must be a possible directed movement')
            denied.add((junction,a,b))
    projected_nodes=[];projected_roads=[];ports={};arcs={};connectors={};used_nodes=set();used_roads=set()
    first=set()
    for identity,original,direction,a,b,category in traversals:
        ends=[]
        for kind,node in (('depart',a),('arrive',b)):
            key=node if node not in first else json.dumps(['port',node,kind,identity],separators=(',',':'))
            demand(key not in used_nodes and (key==node or key not in by_node),'Generated port identity collision')
            first.add(node);used_nodes.add(key)
            point=by_node[node];projected_nodes.append(GraphNode(key,point.x,point.y))
            ports[identity,kind]=key;ends.append(key)
        demand(identity not in used_roads,'Generated physical-road identity collision')
        projected_roads.append(GraphLink(identity,*ends,'forward',category));used_roads.add(identity)
        arcs[identity]=(original,direction)
    demand(first==set(by_node),'Isolated original nodes need an explicit projection policy')
    for node in nodes:
        for arrival in incoming[node.id]:
            for departure in outgoing[node.id]:
                if arrival[1]==departure[1] or (node.id,arrival[1],departure[1]) in denied:
                    continue
                key=json.dumps(['turn',node.id,arrival[0],departure[0]],separators=(',',':'))
                demand(key not in used_roads and key not in by_link,'Generated connector identity collision')
                projected_roads.append(GraphLink(key,ports[arrival[0],'arrive'],ports[departure[0],'depart'],
                                                  'forward',departure[5]));used_roads.add(key)
                connectors[key]=(node.id,arrival[0],departure[0])
    return DirectedTurnTopology(tuple(projected_nodes),tuple(projected_roads),arcs,connectors,ports)
