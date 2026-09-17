"""Read completed v28 report and verify witnesses by a separate data path."""
import collections
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path

from axis_precision_probe import enclosed_edge, pack, relaxed, symmetric_nearest, turn
from joint_integer_geometry import measure


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    path = Path('outputs/shared-x-precision-v28.json')
    blob = path.read_bytes()
    report = json.loads(blob)
    for file, expected in list(report['input_sha256'].items()) + list(report['code_sha256'].items()):
        assert digest(file) == expected, file
    source_paths = [file for file in report['input_sha256'] if file != 'outputs/x-precision-screen-v28.json']
    lookup = {}
    for file in source_paths:
        source = json.loads(Path(file).read_text())
        for row in source.get('cases', source.get('records', [])):
            lookup[row['member'], row['source'], row['target']] = row
    counts, members = collections.Counter(), set()
    minimum_margin = None
    for row in report['cases']:
        key = row['member'], row['source'], row['target']
        source = lookup[key]
        for field in ('points', 'angular_range'):
            assert row[field] == source[field], (key, field)
        assert row['target_length'] == source['prefix'][2]
        result = row['analysis']
        radius = F(*result['radius'])
        counts[result['status']] += 1
        assert len(set(map(tuple, row['points']))) == len(row['points']), key
        members.add(row['member'])
        if result['status'] == 'continuous_x_rejected':
            # The one admitted source rejection is also rejected by the earlier
            # independent-edge overapproximation, without using the new DP.
            necessary = relaxed(row['points'], radius, 'x', row['target_length'], row['angular_range'])
            assert not necessary['feasible_in_relaxation'], key
            counts['rejections_independently_verified'] += 1
            continue
        assert result['status'] == 'continuous_x_witness', key
        witness = [[F(*v) for v in p] for p in result['inner']['exact_rational_witness']]
        assert all(abs(p[0] - q[0]) <= radius and p[1] == q[1] for p, q in zip(witness, row['points']))
        assert [[symmetric_nearest(v) for v in p] for p in witness] == row['points']
        boxes = [(x, x, y, y) for x, y in witness]
        enclosed = [enclosed_edge(a, b) for a, b in zip(boxes, boxes[1:])]
        assert all(len(e['vectors']) == 1 and not e['zero_vector_enclosed'] for e in enclosed), key
        vectors = [e['vectors'][0] for e in enclosed]
        assert [v['vector'] for v in vectors] == result['inner']['integer_vectors']
        length = sum(v['length'] for v in vectors[1:-1])
        angular = sum(turn(a['heading'], b['heading']) for a, b in zip(vectors, vectors[1:]))
        assert length == row['target_length'] and row['angular_range'][0] <= angular <= row['angular_range'][1], key
        floating = measure([[float(v) for v in p] for p in witness], 'nearest', 'nearest', 'native_integer')
        assert (floating['length'], floating['angular']) == (length, angular), key
        margin = F(*result['witness_verification']['minimum_projected_component_margin'])
        minimum_margin = margin if minimum_margin is None else min(margin, minimum_margin)
        counts['witnesses_rationally_verified'] += 1
        counts['witnesses_binary64_verified'] += 1
        counts['witnesses_resnap_to_source'] += 1
    paths = [Path(__file__), Path('work/axis_precision_probe.py'), Path('work/joint_integer_geometry.py')]
    output = dict(input_sha256={str(path): hashlib.sha256(blob).hexdigest()},
                  code_sha256={str(p): digest(p) for p in paths},
                  input_and_solver_hashes_verified=True, source_case_values_verified=True,
                  counts=dict(counts), members=len(members), duplicate_coordinate_cases=0,
                  minimum_solver_certified_component_margin=pack(minimum_margin),
                  method='Serialized rational coordinates are separately forwarded through the v27 closed-box vector enclosure, requiring exactly one integer vector per edge. Norms and heading differences reproduce targets. Binary64 frozen-v25 measurement and nearest source resnapping are also checked. The reported DE3X rejection is independently excluded by the v27 independent-edge relaxation.',
                  limitation='Constructed target-conditioned witnesses under the candidate kernel, not recovered vendor coordinates; 1,000-case lexicographic prefix is not a representative corpus-wide acceptance claim.')
    Path('outputs/shared-x-precision-verification-v28.json').write_text(json.dumps(output, indent=2) + '\n')
    print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
