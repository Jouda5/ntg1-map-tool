"""Exact bounded walk constraints under the unproven absolute-opcode count hypothesis.

No bearings, name continuity, road ranking, turn permissions, or shortest-path
assumptions select paths. Parallel edges and longer cycles remain distinct.
"""
import argparse
import collections
import json
from functools import lru_cache
from pathlib import Path
from reference_command_probe import load_fixture, geographic


class BudgetExceeded(Exception):
    pass


def constrain(incident, initial, target, hops, state_budget=100000):
    """Count 0, 1 or >=2 exact-length non-backtracking walks after the anchor edge."""
    if not 0 <= hops <= 63 or state_budget < 1:
        raise ValueError('Invalid hop limit or state budget')
    targets = {target} if isinstance(target, int) else set(target)
    incoming, source, start = initial
    distance = {node: 0 for node in targets}
    queue = collections.deque(targets)
    while queue:
        p = queue.popleft()
        if distance[p] >= hops:
            continue
        for _, _, q in incident.get(p, []):
            if q not in distance:
                distance[q] = distance[p]+1
                queue.append(q)
    evaluated = 0

    @lru_cache(maxsize=None)
    def count(node, previous, remaining):
        nonlocal evaluated
        evaluated += 1
        if evaluated > state_budget:
            raise BudgetExceeded()
        if remaining == 0:
            return int(node in targets)
        if distance.get(node, hops+1) > remaining:
            return 0
        total = 0
        for _, edge, q in incident.get(node, []):
            if edge != previous:
                total += count(q, edge, remaining-1)
                if total >= 2:
                    return 2
        return total

    try:
        matches = count(start, incoming, hops)
        result = {'status': ['no_walk', 'unique', 'ambiguous'][matches], 'states': evaluated}
        if matches == 1:
            node, previous, remaining = start, incoming, hops
            nodes, edges = [source, start], [incoming]
            while remaining:
                options = [(edge, q) for _, edge, q in incident[node]
                           if edge != previous and count(q, edge, remaining-1)]
                assert len(options) == 1
                previous, node = options[0]
                edges.append(previous)
                nodes.append(node)
                remaining -= 1
            result.update(nodes=nodes, edges=edges)
        return result
    except BudgetExceeded:
        return {'status': 'budget_exceeded', 'states': evaluated}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--max-hops', type=int, default=12)
    parser.add_argument('--state-budget', type=int, default=100000)
    args = parser.parse_args()
    if not 0 <= args.max_hops <= 63 or args.state_budget < 1:
        parser.error('max-hops must be 0..63 and state-budget must be positive')
    document = json.load(open('outputs/reference-context-fixtures-v11.json'))
    totals = collections.Counter()
    results, features = [], []
    for fixture in document['fixtures']:
        low, incident, anchor = load_fixture(fixture)
        commands = fixture['references']['commands']
        for a, b in zip(commands, commands[1:]):
            if 'absoluteWord' not in a or 'absoluteWord' not in b or b['absoluteWord'] & 0x4000:
                continue
            if a['opcode'] > args.max_hops:
                totals['outside_hop_limit'] += 1
                continue
            result = constrain(incident, anchor(a), anchor(b)[1], a['opcode'], args.state_budget)
            totals[result['status']] += 1
            result.update(member=fixture['member'], cohort=fixture['cohort'], command=a, next_command=b)
            if result['status'] == 'unique':
                result['descriptor_bytes'] = [low['edges'][i]['recordOffset'] for i in result.pop('edges')]
                result['coordinates'] = [geographic(low['points'][i]) for i in result['nodes']]
                features.append({'type': 'Feature', 'properties': {
                    'member': fixture['member'], 'stream_byte': a['streamByteOffset'],
                    'additional_links': a['opcode'], 'descriptor_bytes': result['descriptor_bytes'],
                    'interpretation': 'Unique non-backtracking walk under candidate count; not confirmed bytecode execution or legal route'},
                    'geometry': {'type': 'LineString', 'coordinates': result['coordinates']}})
            results.append(result)
    report = {'source_iso': document['iso'], 'verified_manifest_files': document['verified_manifest_files'],
              'max_hops': args.max_hops, 'state_budget': args.state_budget, 'totals': totals, 'segments': results,
              'limitations': 'Uniqueness is conditional on opcode meaning and no immediate backtracking. '
              'Longer cycles and parallel edges are retained. Counts saturate at two. '
              'Budget exhaustion never establishes uniqueness. No compact commands are executed.'}
    stem = f'outputs/reference-path-constraints-v11-h{args.max_hops}'
    Path(stem+'.json').write_text(json.dumps(report, indent=2)+'\n')
    Path(stem+'.geojson').write_text(json.dumps({'type': 'FeatureCollection', 'features': features}, indent=2)+'\n')
    print(json.dumps(totals, indent=2))


if __name__ == '__main__':
    main()
