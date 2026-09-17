"""Reconnect domain candidates without running the constrained-walk solver."""
import bisect
import json
from reference_command_probe import geographic, xy


def main():
    fixtures = json.load(open('outputs/reference-context-fixtures-v11.json'))
    baseline = json.load(open('outputs/reference-full-paths-v12.json'))
    report = json.load(open('outputs/reference-block-context-v13.json'))
    geometry = json.load(open('outputs/reference-domain-candidates-v13.geojson'))
    by_name = {f['member']: f for f in fixtures['fixtures']}
    by_key = {(p['member'], p['higher_descriptor_byte']): p for p in baseline['paths']}
    features = {(g['properties']['member'], g['properties']['higher_descriptor_byte']): g for g in geometry['features']}
    assert len(features) == len(geometry['features'])
    checked = 0
    for path in report['domain_filtered_ambiguous_paths']:
        if path['status'] != 'unique':
            continue
        key = path['member'], path['higher_descriptor_byte']
        f, original = by_name[path['member']], by_key[key]
        assert original['status'] == 'ambiguous'
        assert len(path['runs']) == len(original['runs'])
        edges = {e['recordOffset']: e for e in f['lower']['edges']}
        points, blocks = f['lower']['points'], f['block_offsets']
        allowed = {r['command']['absoluteWord'] >> 16 for r in original['runs']} | set(original['compact01_block_ordinals'])
        assert allowed == set(path['allowed_blocks'])
        all_nodes, all_descriptors = [], []
        for run, source_run in zip(path['runs'], original['runs']):
            word = source_run['command']['absoluteWord']
            descriptor = blocks[word >> 16] + 2*(word & 0x3fff)
            explicit = edges[descriptor]
            source, node = (explicit['from'], explicit['to']) if word & 0x8000 else (explicit['to'], explicit['from'])
            assert len(run['descriptor_bytes']) == source_run['command']['opcode']+1
            assert run['descriptor_bytes'][0] == descriptor
            nodes = [source, node]
            previous = descriptor
            for descriptor in run['descriptor_bytes'][1:]:
                assert descriptor != previous
                edge = edges[descriptor]
                assert node in (edge['from'], edge['to'])
                node = edge['to'] if node == edge['from'] else edge['from']
                nodes.append(node)
                previous = descriptor
            assert node in source_run['target_nodes']
            assert nodes == run['nodes']
            assert all(bisect.bisect_right(blocks, points[n]['recordOffset'])-1 in allowed for n in nodes)
            if all_nodes:
                assert all_nodes[-1] == source
            all_nodes.extend(nodes[1:] if all_nodes else nodes)
            all_descriptors.extend(run['descriptor_bytes'])
        high = next(e for e in f['higher']['edges'] if e['recordOffset'] == path['higher_descriptor_byte'])
        assert xy(points[all_nodes[0]]) == xy(f['higher']['points'][high['from']])
        assert xy(points[all_nodes[-1]]) == xy(f['higher']['points'][high['to']])
        assert all_descriptors == path['descriptor_bytes']
        assert [geographic(points[n]) for n in all_nodes] == path['coordinates']
        assert features[key]['geometry']['coordinates'] == path['coordinates']
        assert features[key]['properties']['descriptor_bytes'] == all_descriptors
        checked += 1
    assert checked == report['totals']['filtered_ambiguous_paths_unique'] == len(features)
    print(f'PASS: {checked} domain candidates independently reconnect every run, explicit orientation, endpoint and exported coordinate')


if __name__ == '__main__':
    main()
