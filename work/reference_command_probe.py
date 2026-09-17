"""Compare falsifiable hierarchy-command hypotheses; never export inferred routes as decoded roads."""
import collections
import json
import math
from pathlib import Path


def load_fixture(f):
    low = f['lower']
    edges = low['edges']
    lookup = {e['recordOffset']: i for i, e in enumerate(edges)}
    incident = collections.defaultdict(list)
    for i, e in enumerate(edges):
        incident[e['from']].append((e['recordOffset'], i, e['to']))
        incident[e['to']].append((e['reverseRecordOffset'], i, e['from']))
    for links in incident.values():
        links.sort()

    def anchor(command):
        word = command['absoluteWord']
        address = f['block_offsets'][word >> 16] + 2 * (word & 0x3fff)
        i = lookup[address]
        e = edges[i]
        return (i, e['from'], e['to']) if word & 0x8000 else (i, e['to'], e['from'])
    return low, incident, anchor


def xy(p):
    return p['x'], p['y']


def geographic(p):
    return [p['x'] / 72000, p['y'] * 0.000009]


def walk(low, incident, initial, count, rule):
    edge, source, node = initial
    path, traversed = [source, node], [edge]
    for _ in range(count):
        options = [o for o in incident[node] if o[1] != edge]
        if not options:
            return path, traversed, False
        if rule == 'last':
            choice = options[-1]
        elif rule == 'first':
            choice = options[0]
        else:
            if rule.startswith('attribute_'):
                old = low['edges'][edge].get('attributeDecoding', {}).get('expandedDictionaryWord')
                matches = [o for o in options if old is not None and
                           low['edges'][o[1]].get('attributeDecoding', {}).get('expandedDictionaryWord') == old]
                if matches:
                    options = matches
            p, q = low['points'][source], low['points'][node]
            # Fixed empirical ED722 formula; local tangent plane, no OSM fitting.
            sx = math.cos(math.radians(q['y'] * 0.000009)) / 72000 if rule.endswith('geographic') else 1
            sy = 0.000009 if rule.endswith('geographic') else 1
            dx, dy = (q['x']-p['x'])*sx, (q['y']-p['y'])*sy

            def score(option):
                t = low['points'][option[2]]
                x, y = (t['x']-q['x'])*sx, (t['y']-q['y'])*sy
                return -(dx*x+dy*y) / max(math.hypot(x, y), 1e-30)
            choice = min(options, key=score)
        edge, source, node = choice[1], node, choice[2]
        path.append(node)
        traversed.append(edge)
    return path, traversed, True


def shortest_hops(incident, initial, target, limit):
    blocked, _, start = initial
    distance = {start: 0}
    queue = collections.deque([start])
    while queue:
        p = queue.popleft()
        if p == target:
            return distance[p]
        if distance[p] >= limit:
            continue
        for _, edge, q in incident[p]:
            if edge != blocked and q not in distance:
                distance[q] = distance[p]+1
                queue.append(q)
    return None


def analyze(document):
    rows, examples, controls, two_step = [], [], [], []
    rules = ['first', 'last', 'straight_native', 'straight_geographic',
             'attribute_native', 'attribute_geographic']
    for fixture in document['fixtures']:
        low, incident, anchor = load_fixture(fixture)
        commands = fixture['references']['commands']
        stats = {rule: collections.Counter(total=0, matches=0) for rule in rules}
        shifts = {str(shift): collections.Counter(total=0, matches=0) for shift in (-1, 0, 1)}
        hop_counts = collections.Counter(total=0, equal_opcode=0, shorter=0, unreachable_within_opcode=0)
        for a, b in zip(commands, commands[1:]):
            if 'absoluteWord' not in a or 'absoluteWord' not in b or b['absoluteWord'] & 0x4000:
                continue
            initial = anchor(a)
            target = anchor(b)[1]
            hops = shortest_hops(incident, initial, target, a['opcode'])
            hop_counts['total'] += 1
            hop_counts['equal_opcode' if hops == a['opcode'] else
                       'shorter' if hops is not None else 'unreachable_within_opcode'] += 1
            for rule in rules:
                path, edges, complete = walk(low, incident, initial, a['opcode'], rule)
                matched = complete and xy(low['points'][path[-1]]) == xy(low['points'][target])
                stats[rule]['total'] += 1
                stats[rule]['matches'] += int(matched)
                if rule == 'attribute_geographic' and not matched:
                    if a['opcode'] == 2:
                        alternatives = []
                        for _, e1, n1 in incident[initial[2]]:
                            for _, e2, n2 in incident[n1]:
                                if e1 != initial[0] and e2 != e1 and n2 == target:
                                    alternatives.append([low['edges'][e1]['recordOffset'], low['edges'][e2]['recordOffset']])
                        two_step.append({'member': fixture['member'], 'command': a, 'next_command': b,
                                         'additional_descriptor_sequences': alternatives,
                                         'interpretation': 'All two-hop non-backtracking graph walks to next anchor; conditional on count hypothesis.'})
                    examples.append({'member': fixture['member'], 'command': a, 'next_command': b,
                                     'rule': rule, 'shortest_hops': hops, 'complete': complete,
                                     'candidate_descriptor_bytes': [low['edges'][e]['recordOffset'] for e in edges],
                                     'candidate_coordinates': [geographic(low['points'][n]) for n in path],
                                     'target_coordinate': geographic(low['points'][target]),
                                     'actual_end_coordinate': geographic(low['points'][path[-1]])})
            for shift in (-1, 0, 1):
                # Use the same nonzero-opcode subset for all three controls.
                if a['opcode'] == 0:
                    continue
                path, _, complete = walk(low, incident, initial, a['opcode']+shift, 'attribute_geographic')
                shifts[str(shift)]['total'] += 1
                shifts[str(shift)]['matches'] += int(complete and xy(low['points'][path[-1]]) == xy(low['points'][target]))
        # No heuristic needed: locate trailing compact bytes after a zero opcode
        # whose explicit edge already reaches the independently decoded endpoint.
        starts = [i for i, c in enumerate(commands) if c.get('absoluteWord', 0) & 0x4000]
        offsets = []
        for row in fixture['references']['index']:
            value = row['descriptorByteOffset']
            offsets.append(value)
            for delta in row['deltas']:
                if delta:
                    value += delta
                    offsets.append(value)
        high_edges = {e['recordOffset']: e for e in fixture['higher']['edges']}
        for k, start in enumerate(starts):
            end = starts[k+1] if k+1 < len(starts) else len(commands)
            if end-start < 2:
                continue
            a, b = commands[end-2:end]
            if a['opcode'] != 0 or 'absoluteWord' not in a or b['opcode'] < 128:
                continue
            target = fixture['higher']['points'][high_edges[offsets[k]]['to']]
            explicit_end = low['points'][anchor(a)[2]]
            if xy(target) == xy(explicit_end):
                controls.append({'member': fixture['member'], 'higher_descriptor_byte': offsets[k],
                                 'absolute_command': a, 'trailing_compact_command': b,
                                 'exact_shared_endpoint_native': list(xy(target)),
                                 'exact_shared_endpoint_geographic': geographic(target)})
        rows.append({'member': fixture['member'], 'rules': stats, 'count_shift_controls': shifts,
                     'shortest_hops_controls': hop_counts})
    return {'source_iso': document['iso'], 'source_size': document['iso_size'],
            'verified_manifest_files': document['verified_manifest_files'],
            'skipped_requested_members': document['skipped_requested_members'], 'samples': rows,
            'counterexamples': examples, 'trailing_compact_controls': controls, 'two_step_constraints': two_step,
            'limitations': 'Candidate walks are heuristic counterexample probes, not decoded paths or legal routes. '
            'Endpoint agreement does not prove intermediate links. Node chords omit curves. '
            'The geographic transform is empirical ED722-angular-v1. No live OSM data is used.'}


def main():
    report = analyze(json.loads(Path('outputs/reference-command-fixtures-v10.json').read_text()))
    Path('outputs/reference-command-analysis-v10.json').write_text(json.dumps(report, indent=2)+'\n')
    features = []
    for example in report['counterexamples']:
        properties = {key: value for key, value in example.items() if 'coordinate' not in key}
        properties['interpretation'] = 'Rejected heuristic candidate; not a decoded route'
        features.append({'type': 'Feature', 'properties': properties,
                         'geometry': {'type': 'LineString', 'coordinates': example['candidate_coordinates']}})
        features.append({'type': 'Feature', 'properties': {'member': example['member'],
                         'stream_byte': example['command']['streamByteOffset'], 'role': 'independent next anchor'},
                         'geometry': {'type': 'Point', 'coordinates': example['target_coordinate']}})
    Path('outputs/reference-command-counterexamples-v10.geojson').write_text(json.dumps(
        {'type': 'FeatureCollection', 'features': features}, indent=2)+'\n')
    for row in report['samples']:
        print(row['member'], dict(row['rules']['attribute_geographic']), dict(row['shortest_hops_controls']))
    print('Rejected geographic candidate walks:', len(report['counterexamples']))
    print('Exact trailing-compact endpoint controls:', len(report['trailing_compact_controls']))


if __name__ == '__main__':
    main()
