"""Join explicit coarse roads to detailed physical paths before serialization."""
from __future__ import annotations

from dataclasses import dataclass

from .core import demand
from .layer_reference_paths import AbsolutePathEncoder,DirectedRoad,IndexedPath,encode_layer1_references


@dataclass(frozen=True)
class CoarsePathAssociation:
    coarse_descriptor: int
    detailed_path: tuple[DirectedRoad, ...]


def encode_associated_layer1_paths(coarse_graph, coarse_block_offsets, detailed_graph,
                                   detailed_block_offsets, node_pairs, associations):
    """Check complete coarse coverage and physical endpoints, then index paths.

    node_pairs maps each coarse physical node address to its detailed physical
    address. Coincident coordinates do not choose a port. Paths and node pairs
    are explicit compiler inputs; this does not select classes, aggregate
    quantities, or infer travel permissions.
    """
    coarse_block_offsets=tuple(coarse_block_offsets)
    AbsolutePathEncoder(coarse_graph,coarse_block_offsets)  # Complete graph/address validation.
    encoder=AbsolutePathEncoder(detailed_graph,detailed_block_offsets)
    coarse_nodes={p.recordOffset:p for p in coarse_graph.points}
    detailed_nodes={p.recordOffset:p for p in detailed_graph.points}
    demand(type(node_pairs) is dict and set(node_pairs)==set(coarse_nodes)
           and all(type(a) is int and type(b) is int and b in detailed_nodes for a,b in node_pairs.items()),
           'Every coarse physical node needs an explicit detailed physical node')
    demand(all((coarse_nodes[a].x,coarse_nodes[a].y)==(detailed_nodes[b].x,detailed_nodes[b].y)
               for a,b in node_pairs.items()),'Cross-level node coordinates disagree')
    coarse={e.recordOffset:e for e in coarse_graph.edges}
    detailed={e.recordOffset:e for e in detailed_graph.edges}
    associations=tuple(associations)
    demand(associations and all(isinstance(a,CoarsePathAssociation) for a in associations),
           'Explicit coarse-path associations are required')
    keys=[a.coarse_descriptor for a in associations]
    demand(all(type(k) is int for k in keys) and len(set(keys))==len(keys) and set(keys)==set(coarse),
           'Each real coarse forward descriptor needs exactly one detailed path')
    ordinal={at:i for i,at in enumerate(coarse_block_offsets)}
    paths=[]
    for association in associations:
        path=tuple(association.detailed_path)
        commands=encoder.encode(path)  # Checks selectors and every physical connection.
        edge=coarse[association.coarse_descriptor]
        first,last=detailed[path[0].descriptor],detailed[path[-1].descriptor]
        start=detailed_graph.points[first.from_ if path[0].orientation else first.to].recordOffset
        end=detailed_graph.points[last.to if path[-1].orientation else last.from_].recordOffset
        source,target=coarse_graph.points[edge.from_],coarse_graph.points[edge.to]
        demand((start,end)==(node_pairs[source.recordOffset],node_pairs[target.recordOffset]),
               'Detailed path endpoints do not match the declared coarse physical endpoints')
        paths.append(IndexedPath(ordinal[source.sectionOffset],edge.recordOffset-source.sectionOffset,commands))
    return encode_layer1_references(paths)
