"""Source-addressed context for the three v28 FI2G precision obstructions.

This inventories inputs and source-associated neighboring summaries. It does
not assign road semantics, select coordinates, or change a quantity formula.
"""
import collections
import hashlib
import json
import math
from pathlib import Path

from joint_integer_geometry import edge_vector, measure


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def expanded_quantity(word):
    return (word & 4095) * (4 ** (word >> 12))


def other(edge, node):
    assert node in (edge['from'], edge['to'])
    return edge['to'] if edge['from'] == node else edge['from']


def field_presence(edge):
    decoding = edge['attributeDecoding']
    return dict(descriptor=edge['recordOffset'], reverse_descriptor=edge['reverseRecordOffset'],
                attribute_words=edge['attributeWords'], expanded_attribute=decoding['expandedDictionaryWord'],
                dictionary_index=decoding['dictionaryIndex'], scalar=decoding.get('localScalarWord'),
                pair_words=decoding.get('pairWords', []), list_words=decoding.get('listWords', []),
                local_mode=decoding.get('localMode'), local_tail=decoding.get('localTail', []),
                local_references=decoding.get('localReferences', []),
                payload_reference_offset=edge.get('payloadReferenceOffset'),
                shared_record_offset=decoding.get('sharedRecordOffset'),
                name_ids=edge.get('nameIDs', []), cross_block=edge['crossBlock'])


def main():
    filenames = ['geometry-input-fixtures-v28.json', 'integer-geometry-validation-v25.json',
                 'header-metric-v26.json', 'xy-precision-verification-v28.json']
    blobs = {name: Path('outputs', name).read_bytes() for name in filenames}
    fixture, source, metrics, verified = [json.loads(blobs[name]) for name in filenames]
    assert verified['verified'] is True
    assert all(r['iso'] == fixture['iso'] and r['verified_manifest_files'] == 9
               for r in (source, metrics, verified))
    member = next(m for m in fixture['members'] if m['member'] == 'ED722_FI2G_1.xac')
    assert len(member['cases']) == 6
    nodes = {n['point_index']: n for n in member['nodes']}
    edges = {e['recordOffset']: e for e in member['edges']}
    records = {(r['source'], r['target']): r for r in source['records'] if r['member'] == member['member']}
    header_by_offset = {b['offset']: b for b in metrics['blocks'] if b['member'] == member['member']}
    xy = {(r['source'], r['target']): r for r in verified['results'] if r['member'] == member['member']}
    selected_nodes, headers, cases, neighbor_pairs = set(), {}, [], set()
    with open(fixture['iso'], 'rb') as handle:
        # The strict exporter checked all manifests. Independently re-read
        # all 139 retained FI2G nodes, including outer-junction neighbors.
        for node in member['nodes']:
            words = node['record']['words'] + [node['backlink_word']]
            handle.seek(node['iso_byte_offset'])
            assert handle.read(2 * len(words)) == b''.join(w.to_bytes(2, 'big') for w in words)
        for case in member['cases']:
            request = case['request']
            src, dst = request['source'], request['target']
            record = records[src, dst]
            inner_ids = case['node_indices']
            ids = [other(edges[src], inner_ids[0])] + inner_ids + [other(edges[dst], inner_ids[-1])]
            points = [[nodes[n]['point']['x'], nodes[n]['point']['y']] for n in ids]
            assert points == record['points']
            assert request['prefix'] == record['prefix']
            assert case['path_descriptors'] == record['descriptors'][1:-1]
            if src > dst:
                continue
            selected_nodes.update(ids)
            block_offsets = sorted({nodes[n]['record']['sectionOffset'] for n in ids})
            assert len(block_offsets) == 1
            block = header_by_offset[block_offsets[0]]
            raw_header = bytes.fromhex(block['header_hex'])
            handle.seek(block['iso_offset'])
            assert handle.read(len(raw_header)) == raw_header
            assert sha(raw_header) == block['header_sha256']
            assert int.from_bytes(raw_header[22:24], 'big') == block['scale_word']
            assert [int.from_bytes(raw_header[i:i+4], 'big', signed=True) for i in (24, 28, 32, 36)] == block['bounds']
            assert [int.from_bytes(raw_header[i:i+4], 'big', signed=True) for i in (40, 44)] == block['reference']
            headers[block['offset']] = {key: block[key] for key in ('offset', 'size', 'iso_offset', 'global_id', 'bounds', 'reference', 'scale_word', 'header_sha256')}
            headers[block['offset']]['horizontal_scale'] = block['scale_word'] / 32768
            node_rows = []
            for i, node_id in enumerate(ids):
                node = nodes[node_id]
                assert not node['metadata_words'] and not node['tail_words']
                assert node['record']['coordinateWords'] == (3 if src == 285148 else 2)
                expected_degree = 3 if i in (0, len(ids) - 1) else 2
                assert len(node['incident_descriptors']) == expected_degree
                node_rows.append(dict(point_index=node_id, coordinates=points[i],
                                      record_offset=node['record']['recordOffset'], section_offset=node['record']['sectionOffset'],
                                      coordinate_words=node['record']['coordinateWords'], metadata_words=node['metadata_words'],
                                      tail_words=node['tail_words'], incident_descriptors=node['incident_descriptors']))
            edge_rows = []
            for i, descriptor in enumerate(record['descriptors']):
                edge = edges[descriptor]
                assert {edge['from'], edge['to']} == set(ids[i:i+2])
                assert block['offset'] <= descriptor < block['offset'] + block['size']
                dx, dy = points[i+1][0]-points[i][0], points[i+1][1]-points[i][1]
                vector = list(map(int, edge_vector(points[i], points[i+1], 'native_integer')))
                values = field_presence(edge)
                values.update(node_ids=[edge['from'], edge['to']], walk_delta=[dx, dy],
                              walk_agrees_with_stored_orientation=edge['from'] == ids[i],
                              native_candidate_vector=vector,
                              source_owner_block=block['offset'], source_owner_scale_word=block['scale_word'])
                if 0 < i < len(record['descriptors']) - 1:
                    assert len(edge['attributeWords']) == 1
                    assert not any((values['scalar'] is not None, values['pair_words'], values['list_words'],
                                    values['local_tail'], values['payload_reference_offset'] is not None))
                    assert values['shared_record_offset'] == descriptor
                edge_rows.append(values)
            outer_context = []
            for node_id, boundary in ((ids[0], src), (ids[-1], dst)):
                others = [edges[d] for d in nodes[node_id]['incident_descriptors'] if d != boundary]
                assert len(others) == 2
                for edge in others:
                    for reference in edge['attributeDecoding'].get('localReferences', []):
                        target = reference.get('resolvedTargetByteOffset')
                        if target is not None and len(reference['prefixValues']) == 3:
                            pair = tuple(sorted((edge['recordOffset'], target)))
                            assert pair in records and records[pair]['prefix'] == reference['prefixValues']
                            neighbor_pairs.add(pair)
                outer_context.append(dict(node_id=node_id, coordinates=[nodes[node_id]['point']['x'], nodes[node_id]['point']['y']],
                                          selected_boundary=boundary, other_edges=[field_presence(e) for e in others]))
            measurement = measure(points, 'nearest', 'nearest', 'native_integer')
            assert measurement['length'] == record['predicted_length'] and measurement['angular'] == record['predicted_angular']
            angular = xy[src, dst]['all_angular_values_at_target_length']
            cost_lo = expanded_quantity(record['prefix'][1])
            step = 4 ** (record['prefix'][1] >> 12)
            length = record['prefix'][2]
            lower = record['weight'] * length + record['factor'] * min(angular)
            upper = record['weight'] * length + record['factor'] * max(angular)
            correction = dict(source_cost_interval_inclusive_exclusive=[cost_lo, cost_lo + step],
                              conditional_geometry_raw_cost_minimum=lower, conditional_geometry_raw_cost_maximum=upper,
                              angular_minimum=min(angular), angular_maximum=max(angular),
                              necessary_additive_integer_correction_range=[cost_lo - upper, cost_lo + step - 1 - lower],
                              intersects_nonnegative_correction=cost_lo + step - 1 >= lower)
            cases.append(dict(member=member['member'], source=src, target=dst, prefix=record['prefix'],
                              target_length=length, target_angular=record['angular_range'], weight=record['weight'], factor=record['factor'],
                              all_vertices_and_descriptors_in_one_block=True, block_offset=block['offset'],
                              nodes=node_rows, edges=edge_rows, outer_boundary_incidence=outer_context,
                              candidate_measurement=measurement, smallest_candidate_interior_length=min(measurement['edge_lengths']),
                              raw_cost_correction_certificate=correction))
    neighbors = []
    for pair in sorted(neighbor_pairs):
        row = records[pair]
        neighbors.append(dict(source=row['source'], target=row['target'], prefix=row['prefix'], points=row['points'],
                              interior_links=row['interior_links'], weight=row['weight'], factor=row['factor'],
                              target_angular=row['angular_range'], predicted_length=row['predicted_length'],
                              predicted_angular=row['predicted_angular'], joint_match=row['joint_match'],
                              provenance='Existing v25 source-verified record; selected because its boundary edge is incident to an outer junction of a v28 FI2G obstruction. Full neighboring path has not been re-exported by this context script.'))
    assert len(cases) == 3 and len(selected_nodes) == 27 and len(neighbors) == 5
    output = dict(iso=fixture['iso'], verified_manifest_files=9,
                  input_sha256={name: sha(blob) for name, blob in blobs.items()},
                  member=member['member'], member_sha256=member['member_sha256'],
                  independently_rechecked_raw_node_records=len(member['nodes']), selected_physical_nodes=len(selected_nodes),
                  raw_vector_headers_rechecked=len(headers), headers=list(headers.values()), cases=cases,
                  independently_selected_neighbor_controls=neighbors,
                  conclusions=['All 18 interior payloads are single dictionary words; no per-link scalar/pair/list/tail or shared payload reference is available here.',
                               'All 27 selected vertices including boundary endpoints have no metadata/tails. First two paths have two-word coordinates; the third has three-word coordinates.',
                               'All selected inner vertices have degree two. Each outer boundary endpoint has degree three and its other two edges are explicitly retained.',
                               'The 239700-to-240928 failure has minimum candidate interior length 30, so a fix restricted to tiny interior segments cannot handle all three.',
                               'With the frozen length/weight contract and both-axis half-cell relaxation, the first two cases require a positive extra raw cost, whereas the third requires a negative correction. A universal nonnegative omitted penalty alone cannot repair all three.'],
                  next_experiment='Use these three source-addressed paths plus the five neighboring summaries selected only by outer-junction incidence as a fixed diagnostic set. Separate the independently packed length term from the residual cost, then test an explicitly stated heading/turn aggregation change or independently associated geometry input. Require the same rule to cover both signs of correction and the long-edge 239700-to-240928 case; retain the neighboring exact control. If seeking other geometry, resolve explicit hierarchy absolute-reference addresses into these two detailed blocks before using higher-level coordinates or quantities. Do not choose external branch continuations, coordinates, or a scale from the desired cost.',
                  limitations='Reused source data and conditional candidate arithmetic, not a new validation cohort or recovered original geometry. Absence of local payload/metadata fields does not exclude external associations or pre-storage geometry. Neighbor controls are associated through graph incidence, not independent overlapping per-edge equations. Cost corrections are conditional numeric bounds, not assigned time or penalty semantics.')
    output['input_sha256'][Path(__file__).name] = sha(Path(__file__).read_bytes())
    Path('outputs/fi2g-context-v28.json').write_text(json.dumps(output, indent=2) + '\n')
    print('PASS FI2G context:', len(cases), 'cases;', len(member['nodes']), 'raw nodes;', len(headers), 'headers;', len(neighbors), 'source-associated neighbor controls')
    for case in cases:
        print(case['source'], case['target'], case['raw_cost_correction_certificate'])


if __name__ == '__main__':
    main()
