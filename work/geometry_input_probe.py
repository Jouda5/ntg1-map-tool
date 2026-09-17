"""Source-addressed geometry inventory and fixed-metric length controls, v0.20."""
import collections
import hashlib
import json
import math
from pathlib import Path


def metric_lengths(points):
    """Single local plane: an actual metric for the curve-length lower bound.

    Uses the existing empirical coordinate conversion and distance constant.
    No claim that this is the vendor's projection or geodetic convention.
    """
    latitude = sum(p['y'] for p in points) / len(points) * 9e-6
    sx = 111195 / 72000 * math.cos(math.radians(latitude))
    sy = 111195 * 9e-6
    lengths, lower, upper = [], [], []
    for a, b in zip(points, points[1:]):
        dx, dy = abs(b['x']-a['x']), abs(b['y']-a['y'])
        lengths.append(math.hypot(dx*sx, dy*sy))
        # Necessary conservative interval if each point represents rounding to
        # its nearest integer native X/Y. Shared-node dependencies are relaxed:
        # interval containment is not proof a joint latent path exists.
        lower.append(math.hypot(max(0, dx-1)*sx, max(0, dy-1)*sy))
        upper.append(math.hypot((dx+1)*sx, (dy+1)*sy))
    return lengths, (sum(lower), sum(upper))



def precision_cost_bounds(points, attributes, table):
    """Conservative bounds under independent +/-0.5 native-unit point cells.

    Keeps the same graph vertices, fixed metric and v18 coefficients. Shared
    vertex constraints are relaxed, so disjointness can reject this model but
    interval overlap cannot validate it.
    """
    if len(points) != len(attributes)+1 or len(attributes) < 3:
        raise ValueError('Incomplete boundary/interior path')
    factors = {table['auxiliaryValues'][a & 7] for a in attributes}
    if len(factors) != 1:
        raise ValueError('Mixed angular factors unsupported')
    factor = next(iter(factors))
    weights = [table['primaryValues'][64*((a >> 10) & 7)+8*(a & 7)+((a >> 5) & 7)] for a in attributes]
    if factor < 0 or min(weights) < 0:
        raise ValueError('Nonnegative coefficients required for interval bounds')
    latitude = sum(p['y'] for p in points)/len(points)*9e-6
    sx, sy = 111195/72000*math.cos(math.radians(latitude)), 111195*9e-6
    # Each endpoint may move by half a unit: the vector can move by a full
    # native unit per axis, contained in a disk of this radius.
    radius = math.hypot(sx, sy)
    vectors, length_bounds, heading_errors = [], [], []
    for a, b in zip(points, points[1:]):
        dx, dy = b['x']-a['x'], b['y']-a['y']
        v = (dx*sx, dy*sy)
        vectors.append(v)
        length_bounds.append((math.hypot(max(0, abs(dx)-1)*sx, max(0, abs(dy)-1)*sy),
                              math.hypot((abs(dx)+1)*sx, (abs(dy)+1)*sy)))
        length = math.hypot(*v)
        if length == 0:
            raise ValueError('Zero-length observed segment has no heading')
        heading_errors.append(math.degrees(math.asin(radius/length)) if length > radius else 180.)
    angles = [abs(math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0], a[0]*b[0]+a[1]*b[1])))
              for a, b in zip(vectors, vectors[1:])]
    angle_bounds = [(max(0, angle-a-b), min(180, angle+a+b))
                    for angle, a, b in zip(angles, heading_errors, heading_errors[1:])]
    linear = [sum(weights[i]*length_bounds[i][side] for i in range(1, len(weights)-1)) for side in (0, 1)]
    angular = [factor*sum(v[side] for v in angle_bounds) for side in (0, 1)]
    baseline = sum(w*math.hypot(*v) for w, v in zip(weights[1:-1], vectors[1:-1])) + factor*sum(angles)
    return {'fixed_plane_prediction': baseline, 'cost_bounds': [linear[i]+angular[i] for i in (0, 1)],
            'linear_bounds': linear, 'angular_bounds': angular, 'heading_error_bounds_degrees': heading_errors,
            'observed_angles_degrees': angles, 'segment_lengths': [math.hypot(*v) for v in vectors]}


def main():
    path = Path('outputs/geometry-input-fixtures-v20.json')
    blob = path.read_bytes()
    d = json.loads(blob)
    if d['verified_manifest_files'] != 9:
        raise ValueError('Input lacks strict source verification')
    table_blob = Path('outputs/cost-tables-v17.json').read_bytes()
    table = json.loads(table_blob)
    counts, controls, metadata_hist, scalar_hist = (collections.Counter() for _ in range(4))
    cases = []
    for m in d['members']:
        nodes = {r['point_index']: r for r in m['nodes']}
        edges = {r['recordOffset']: r for r in m['edges']}
        for n in nodes.values():
            counts['raw_nodes'] += 1
            counts['nodes_with_metadata'] += bool(n['metadata_words'])
            counts['metadata_words'] += len(n['metadata_words'])
            for word in n['metadata_words']:
                metadata_hist[word] += 1
            if n['is_control']:
                controls['nodes'] += 1
                controls['with_metadata'] += bool(n['metadata_words'])
        for c in m['cases']:
            r = c['request']
            chain = [nodes[n] for n in c['node_indices']]
            boundary = [edges[r['source']], edges[r['target']]]
            selected = [boundary[0]] + [edges[v] for v in c['path_descriptors']] + [boundary[1]]
            all_point_ids = sorted({n for e in selected for n in (e['from'], e['to'])})
            local_points = [nodes[n] for n in all_point_ids]
            lengths, bounds = metric_lengths([n['point'] for n in chain])
            word = r['prefix'][2]
            stored = (word & 4095) * 4**(word >> 12)
            scalars = []
            for e in selected:
                value = (e['attributeWords'][1] & 0x7fff) if e['attributeWords'][0] & 0x4000 else None
                scalars.append(value)
                if value is not None:
                    scalar_hist[value] += 1
            out = {'member': m['member'], 'source': r['source'], 'target': r['target'],
                'reason': r['reason'], 'prefix': r['prefix'], 'path_descriptors': c['path_descriptors'],
                'reverse_status': c['reverse_status'], 'fixed_plane_edge_lengths': lengths,
                'fixed_plane_length': sum(lengths), 'stored_length': stored,
                'stored_minus_fixed_plane_length': stored-sum(lengths),
                'nearest_native_cell_relaxed_length_bounds': bounds,
                'stored_length_inside_relaxed_bounds': bounds[0] <= stored <= bounds[1],
                'edge_scalars_including_boundaries': scalars,
                'path_and_boundary_node_records': [n['record']['recordOffset'] for n in local_points],
                'node_metadata': [{'record': n['record']['recordOffset'],
                    'iso_byte_offset': n['iso_byte_offset'],
                    'coordinate_words': n['record']['coordinateWords'],
                    'prefix': n['record']['words'][0] if n['record']['coordinateWords'] == 3 else None,
                    'metadata': n['metadata_words'], 'tail': n['tail_words']} for n in local_points]}
            chain_ids = c['node_indices']
            def outside(edge, node):
                return edge['to'] if edge['from'] == node else edge['from']
            oriented = [outside(boundary[0], chain_ids[0])] + chain_ids + [outside(boundary[1], chain_ids[-1])]
            cost = precision_cost_bounds([nodes[n]['point'] for n in oriented],
                                         [e['attributeDecoding']['expandedDictionaryWord'] for e in selected], table)
            cost_word = r['prefix'][1]
            actual, step = (cost_word & 4095)*4**(cost_word >> 12), 4**(cost_word >> 12)
            cost['stored_expanded_cost'] = actual
            cost['floor_interval_disjoint'] = cost['cost_bounds'][1] < actual or cost['cost_bounds'][0] >= actual+step
            cost['nearest_interval_disjoint'] = cost['cost_bounds'][1] < actual-step/2 or cost['cost_bounds'][0] >= actual+step/2
            out['nearest_native_cell_cost_control'] = cost
            cases.append(out)
            counts['cases'] += 1
            counts['case_nodes_with_metadata'] += sum(bool(n['metadata_words']) for n in local_points)
            counts['cases_with_metadata'] += any(n['metadata_words'] for n in local_points)
            if r['reason'] == 'length_failure':
                counts['length_failure_records'] += 1
                counts['length_failures_stored_shorter_than_chords'] += stored < sum(lengths)
                counts['length_failures_inside_relaxed_native_cell_bounds'] += bounds[0] <= stored <= bounds[1]
        print(m['member'], 'nodes', len(nodes), 'metadata', sum(bool(n['metadata_words']) for n in nodes.values()), flush=True)
    report = {'iso': d['iso'], 'verified_manifest_files': 9,
        'input_sha256': hashlib.sha256(blob).hexdigest(), 'cost_table_sha256': hashlib.sha256(table_blob).hexdigest(), 'counts': counts,
        'control_node_counts': controls, 'metadata_word_histogram': metadata_hist,
        'selected_case_scalar_histogram': scalar_hist, 'cases': cases,
        'limitations': 'Targeted fixtures, not an untouched audit. A longer curve cannot shorten a path with fixed vertices in the same metric. Relaxed quantization bounds are necessary-only under a hypothetical nearest-native-cell model, not recovered original precision or a proven writer rule.'}
    Path('outputs/geometry-input-analysis-v20.json').write_text(json.dumps(report, indent=2)+'\n')
    print('COUNTS', counts)
    for c in cases:
        print(c['member'], c['source'], c['reason'], 'metres', round(c['stored_minus_fixed_plane_length'],4),
              'metadata', [(n['record'], hex(n['prefix'] or 0), n['metadata']) for n in c['node_metadata'] if n['metadata']],
              'scalars', c['edge_scalars_including_boundaries'])


if __name__ == '__main__':
    main()
