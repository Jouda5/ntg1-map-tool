"""Independent support/rank verification; does not import the generating audit.

Groups unordered boundary pairs, then sorts variable postings to establish
disjoint rows. Linear-algebra statements concern unconstrained real additive
variables only, not the vendor implementation or feasible integer solutions.
"""
import hashlib
import itertools
import json
from pathlib import Path


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def main():
    source_path = Path('outputs/integer-geometry-validation-v25.json')
    report_path = Path('outputs/quantity-observability-v27.json')
    source_blob, report_blob = source_path.read_bytes(), report_path.read_bytes()
    source, report = json.loads(source_blob), json.loads(report_blob)
    assert source['verified_manifest_files'] == report['verified_manifest_files'] == 9
    assert source['iso'] == report['iso']
    assert report['input_sha256'][source_path.name] == sha(source_blob)
    grouped = {}
    for row in source['records']:
        assert row['source'] != row['target']
        key = (row['member'], frozenset((row['source'], row['target'])))
        grouped.setdefault(key, []).append(row)
    physical = []
    differing_prefix_zero = 0
    for key, pair in grouped.items():
        assert len(pair) == 2
        left, right = pair
        assert left['source'] == right['target'] and left['target'] == right['source']
        assert left['member'] == right['member'] == key[0]
        assert left['prefix'][1:] == right['prefix'][1:]
        assert len(left['prefix']) == len(right['prefix']) == 3
        differing_prefix_zero += left['prefix'][0] != right['prefix'][0]
        for field in ('angular_range', 'weight', 'factor'):
            assert left[field] == right[field]
        assert left['points'] == list(reversed(right['points']))
        assert left['descriptors'] == list(reversed(right['descriptors']))
        # Choose orientation by the point sequence, not descriptor-address order.
        physical.append(min(pair, key=lambda r: tuple(map(tuple, r['points']))))
    edge_postings, turn_postings = [], []
    interior_histogram = {}
    exact_angular_rows = 0
    member_counts = {}
    for i, row in enumerate(physical):
        ds, ps = row['descriptors'], row['points']
        assert len(ps) == len(ds) + 1 and len(ds) >= 3
        assert ds[0] == row['source'] and ds[-1] == row['target']
        assert len(set(ds)) == len(ds)
        interior_count = len(ds) - 2
        interior_histogram[str(interior_count)] = interior_histogram.get(str(interior_count), 0) + 1
        exact = row['angular_range'][0] == row['angular_range'][1]
        exact_angular_rows += exact
        m = member_counts.setdefault(row['member'], dict(physical_paths=0,interior_occurrences=0,turn_occurrences=0,singleton_angular_intervals=0))
        m['physical_paths'] += 1
        m['interior_occurrences'] += interior_count
        m['turn_occurrences'] += len(ds)-1
        m['singleton_angular_intervals'] += exact
        for j, descriptor in enumerate(ds):
            edge_postings.append(((row['member'],descriptor), i, 'boundary' if j in (0,len(ds)-1) else 'interior'))
        # Traversing points and the two adjacent descriptors gives incidence
        # identity without assuming coordinates alone identify a graph node.
        for j in range(1,len(ps)-1):
            e1,e2 = ds[j-1],ds[j]
            turn_id = (row['member'], min(e1,e2), max(e1,e2), ps[j][0], ps[j][1])
            turn_postings.append((turn_id,i))
    interiors = boundaries = turns = 0
    for variable, postings in itertools.groupby(sorted(edge_postings), key=lambda p:p[0]):
        uses = list(postings)
        assert len(uses) == 1, ('edge overlap',variable,uses)
        if uses[0][2] == 'interior':
            interiors += 1
        else:
            boundaries += 1
    for variable, postings in itertools.groupby(sorted(turn_postings), key=lambda p:p[0]):
        uses = list(postings)
        assert len(uses) == 1, ('turn overlap',variable,uses)
        turns += 1
    expected_counts = dict(directional_records=len(source['records']),physical_paths=len(physical),
                           distinct_interior_links=interiors,distinct_boundary_links=boundaries,distinct_turn_nodes=turns,
                           interior_links_shared_by_paths=0,boundary_links_shared_by_paths=0,turn_nodes_shared_by_paths=0,
                           interior_boundary_overlap=0,singleton_angular_intervals=exact_angular_rows)
    assert expected_counts == report['counts']
    assert interior_histogram == report['interior_count_histogram']
    for field, count in [('interior',interiors),('boundary',boundaries),('turn',turns)]:
        assert report[field+'_use_histogram'] == {'1':count}
    assert {r['member']:r['counts'] for r in report['members']} == member_counts
    # A variable selected from each nonempty row is a unique pivot column,
    # because the posting checks proved no variable occurs in another row.
    length_rank = len(physical)
    fixed_angle_rank = len(physical)
    expected_algebra = dict(length_supports_disjoint=True,angular_supports_disjoint=True,
                            length_equation_rank=length_rank,length_real_nullity=interiors-length_rank,
                            angular_nullity_if_all_intervals_fixed=turns-fixed_angle_rank,
                            angular_exact_equation_rank=exact_angular_rows)
    for k,v in expected_algebra.items():
        assert report['additive_information'][k] == v
    output = dict(verified=True,iso=source['iso'],verified_manifest_files=9,
                  input_sha256={source_path.name:sha(source_blob),report_path.name:sha(report_blob)},
                  method='Unordered boundary-pair grouping; canonical point-sequence orientation; sorted edge and turn-incidence postings; disjoint-row pivot argument for rank.',
                  reciprocal_pairs=len(physical),reciprocal_prefix_zero_differences=differing_prefix_zero,
                  counts=expected_counts,verified_additive_information=expected_algebra,
                  additional_algebra=dict(angular_rank_if_all_intervals_fixed=fixed_angle_rank,
                                          angular_nullity_of_exact_equalities_only=turns-exact_angular_rows),
                  terminology='distinct_turn_nodes counts turn incidences (member, unordered adjacent-link pair, coordinate), not separately identified physical graph nodes.',
                  limitations='Only retained v25 records. No claim about other summaries or vendor arithmetic. Rank/nullity uses unconstrained real additive component variables; nonnegative, integer or geometric constraints may shrink the feasible set and are not counted by this argument. Prefix word zero can encode source-linked flags and is intentionally excluded from equality of reciprocal quantity words.')
    Path('outputs/quantity-observability-verification-v27.json').write_text(json.dumps(output,indent=2)+'\n')
    print('PASS: {} reciprocal pairs, {} distinct interior links, {} turn incidences'.format(len(physical),interiors,turns))
    print('Reciprocal first-prefix differences:',differing_prefix_zero)


if __name__ == '__main__':
    main()
