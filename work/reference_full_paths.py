"""Constrain complete absolute-run groups; preserve compact suffix groups separately."""
import collections
import json
from pathlib import Path
from reference_command_probe import load_fixture, geographic, xy
from reference_path_constraints import constrain


def group_paths(references):
    commands = references['commands']
    offsets = []
    for row in references['index']:
        value = row['descriptorByteOffset']
        offsets.append(value)
        for delta in row['deltas']:
            if delta:
                value += delta
                offsets.append(value)
    starts = [i for i, c in enumerate(commands) if c.get('absoluteWord', 0) & 0x4000]
    if len(starts) != len(offsets) or (commands and (not starts or starts[0] != 0)):
        raise ValueError('Missing indexed path start')
    for i, start in enumerate(starts):
        end = starts[i+1] if i+1 < len(starts) else len(commands)
        groups = [[], [], []]
        previous = 0
        for command in commands[start:end]:
            kind = command['opcode'] >> 6
            if kind not in (0, 1, 2) or kind < previous:
                raise ValueError('Unsupported or out-of-order path group')
            if (kind == 0) != ('absoluteWord' in command):
                raise ValueError('Command group/address mismatch')
            groups[kind].append(command)
            previous = kind
        yield offsets[i], groups


def compact_values(commands):
    values, value = [], 0
    for command in commands:
        delta = command['opcode'] & 63
        if values and not delta:
            raise ValueError('Zero compact delta after first value')
        value += delta
        values.append(value)
    return values


def main():
    document = json.load(open('outputs/reference-context-fixtures-v11.json'))
    totals, run_totals = collections.Counter(), collections.Counter()
    results, features = [], []
    for fixture in document['fixtures']:
        low, incident, anchor = load_fixture(fixture)
        coordinates = collections.defaultdict(set)
        for i, point in enumerate(low['points']):
            coordinates[xy(point)].add(i)
        high_edges = {e['recordOffset']: e for e in fixture['higher']['edges']}
        for descriptor, groups in group_paths(fixture['references']):
            high = high_edges[descriptor]
            block01, block10 = compact_values(groups[1]), compact_values(groups[2])
            literal_blocks = {c['absoluteWord'] >> 16 for c in groups[0]}
            assert not (literal_blocks & set(block01) or literal_blocks & set(block10) or set(block01) & set(block10))
            assert all(i < len(fixture['block_offsets']) for i in block01+block10)
            high_start = fixture['higher']['points'][high['from']]
            high_end = fixture['higher']['points'][high['to']]
            assert xy(low['points'][anchor(groups[0][0])[1]]) == xy(high_start)
            runs = []
            nodes, edges = [], []
            for i, command in enumerate(groups[0]):
                targets = {anchor(groups[0][i+1])[1]} if i+1 < len(groups[0]) else coordinates[xy(high_end)]
                result = constrain(incident, anchor(command), targets, command['opcode'])
                result.update(command=command, target_nodes=sorted(targets))
                run_totals[result['status']] += 1
                if result['status'] == 'unique':
                    # Consecutive absolute runs meet at their explicitly addressed node.
                    if nodes:
                        assert nodes[-1] == result['nodes'][0]
                    nodes.extend(result['nodes'] if not nodes else result['nodes'][1:])
                    edges.extend(result['edges'])
                    result['descriptor_bytes'] = [low['edges'][e]['recordOffset'] for e in result.pop('edges')]
                else:
                    # Stop concatenating once an unknown run interrupts the path.
                    nodes, edges = [], []
                runs.append(result)
            statuses = {r['status'] for r in runs}
            status = next((s for s in ('no_walk', 'budget_exceeded', 'ambiguous') if s in statuses), 'unique')
            totals[status] += 1
            result = {'member': fixture['member'], 'cohort': fixture['cohort'],
                      'higher_descriptor_byte': descriptor, 'status': status, 'runs': runs,
                      'compact01': groups[1], 'compact10': groups[2],
                      'compact01_block_ordinals': block01, 'compact10_block_ordinals': block10,
                      'compact01_member_offsets': [fixture['block_offsets'][i] for i in block01],
                      'compact10_member_offsets': [fixture['block_offsets'][i] for i in block10],
                      'higher_start': geographic(high_start), 'higher_end': geographic(high_end)}
            if status == 'unique':
                assert xy(low['points'][nodes[-1]]) == xy(high_end)
                assert len(edges) == sum(c['opcode']+1 for c in groups[0])
                result['descriptor_bytes'] = [low['edges'][e]['recordOffset'] for e in edges]
                result['coordinates'] = [geographic(low['points'][n]) for n in nodes]
                features.append({'type': 'Feature', 'properties': {
                    'member': fixture['member'], 'higher_descriptor_byte': descriptor,
                    'descriptor_bytes': result['descriptor_bytes'],
                    'interpretation': 'Unique absolute-group walk under count hypothesis; compact suffix semantics and legal routing unresolved'},
                    'geometry': {'type': 'LineString', 'coordinates': result['coordinates']}})
            results.append(result)
        print(fixture['member'], dict(totals), flush=True)
    report = {'source_iso': document['iso'], 'verified_manifest_files': document['verified_manifest_files'],
              'totals': totals, 'absolute_run_totals': run_totals, 'paths': results,
              'limitations': 'The ordered-group grammar is separate from the candidate additional-link count and within-run no-backtracking assumptions. '
              'Compact suffix block addresses are resolved, but their engine role remains unknown. Coincident destination nodes are all considered. '
              'A unique walk does not establish travel permissions, cost, intermediate shape points, or an encoder.'}
    Path('outputs/reference-full-paths-v12.json').write_text(json.dumps(report, indent=2)+'\n')
    Path('outputs/reference-full-paths-v12.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, indent=2)+'\n')
    print('Path totals:', dict(totals), 'Run totals:', dict(run_totals))


if __name__ == '__main__':
    main()
