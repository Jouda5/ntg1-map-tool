"""v27 audit of independent additive information in retained local summaries.

No geometry or new cost formula is assumed here. If each source L is a sum
of per-interior-link values and A a sum of per-node turns, disjoint supports
mean summaries cannot identify the component values. Reciprocal rows are
explicitly paired before computing this statement.
"""
import collections
import hashlib
import json
from pathlib import Path


def audit(records):
    lookup = {}
    for r in records:
        key = r['member'], r['source'], r['target']
        if key in lookup:
            raise ValueError('Duplicate directional relationship')
        if len(r['points']) != len(r['descriptors']) + 1 or len(r['descriptors']) < 3:
            raise ValueError('Missing boundary/interior geometry')
        lookup[key] = r
    physical = []
    for key, r in sorted(lookup.items()):
        reverse = lookup.get((key[0], key[2], key[1]))
        if reverse is None or r['source'] == r['target']:
            raise ValueError('Missing distinct reciprocal relationship')
        if r['prefix'][1:] != reverse['prefix'][1:]:
            raise ValueError('Unequal reciprocal quantity words')
        for field in ('angular_range', 'weight', 'factor'):
            if r[field] != reverse[field]:
                raise ValueError('Unequal reciprocal quantity context')
        if r['points'] != reverse['points'][::-1] or r['descriptors'] != reverse['descriptors'][::-1]:
            raise ValueError('Reverse geometry differs')
        if key[1] < key[2]:
            physical.append(r)
    interiors, boundaries, turns = (collections.Counter() for _ in range(3))
    cohorts = collections.defaultdict(collections.Counter)
    hist = collections.Counter()
    member_rows = []
    for r in physical:
        ds, points = r['descriptors'], r['points']
        if len(set(ds)) != len(ds):
            raise ValueError('Repeated physical link')
        c = cohorts[r['member']]
        c['physical_paths'] += 1
        c['interior_occurrences'] += len(ds)-2
        c['turn_occurrences'] += len(ds)-1
        c['singleton_angular_intervals'] += r['angular_range'][0] == r['angular_range'][1]
        hist[len(ds)-2] += 1
        for d in ds[1:-1]:
            interiors[r['member'],d] += 1
        for d in (ds[0],ds[-1]):
            boundaries[r['member'],d] += 1
        for i in range(1,len(points)-1):
            # A side-free degree-two incidence pair identifies the physical turn.
            # Retaining coordinates also distinguishes two parallel links that
            # meet at both ends, rather than merging those separate nodes.
            key = r['member'], tuple(sorted(ds[i-1:i+1])), tuple(points[i])
            turns[key] += 1
    for name, counts in sorted(cohorts.items()):
        member_rows.append(dict(member=name, counts=dict(counts)))
    disjoint_l = all(v == 1 for v in interiors.values())
    disjoint_a = all(v == 1 for v in turns.values())
    counts = dict(directional_records=len(records), physical_paths=len(physical),
        distinct_interior_links=len(interiors), distinct_boundary_links=len(boundaries),
        distinct_turn_nodes=len(turns),
        interior_links_shared_by_paths=sum(v > 1 for v in interiors.values()),
        boundary_links_shared_by_paths=sum(v > 1 for v in boundaries.values()),
        turn_nodes_shared_by_paths=sum(v > 1 for v in turns.values()),
        interior_boundary_overlap=len(set(interiors) & set(boundaries)),
        singleton_angular_intervals=sum(r['angular_range'][0] == r['angular_range'][1] for r in physical))
    algebra = dict(length_supports_disjoint=disjoint_l, angular_supports_disjoint=disjoint_a)
    if disjoint_l:
        algebra.update(length_equation_rank=len(physical),
            length_real_nullity=len(interiors)-len(physical),
            interpretation='Nonempty, disjoint sum rows are linearly independent. Nullity describes the additive model over real variables, not evidence that this is the vendor algorithm.')
    if disjoint_a:
        # Even if each ambiguous interval were replaced by a chosen exact total,
        # one equation per path would leave this many unconstrained dimensions.
        algebra.update(angular_nullity_if_all_intervals_fixed=len(turns)-len(physical),
            angular_exact_equation_rank=counts['singleton_angular_intervals'])
    return dict(counts=counts, interior_count_histogram=dict(sorted(hist.items())),
        interior_use_histogram=dict(collections.Counter(interiors.values())),
        boundary_use_histogram=dict(collections.Counter(boundaries.values())),
        turn_use_histogram=dict(collections.Counter(turns.values())),
        additive_information=algebra, members=member_rows)


def main():
    p=Path('outputs/integer-geometry-validation-v25.json'); blob=p.read_bytes(); d=json.loads(blob)
    if d['verified_manifest_files'] != 9:
        raise ValueError('Missing verified provenance')
    report=audit(d['records'])
    report.update(iso=d['iso'],verified_manifest_files=9,input_sha256={p.name:hashlib.sha256(blob).hexdigest()},
        limitations='Reused side-free, uniform-coefficient, length-exponent-zero v25 subset only. Reciprocal checks establish repeated observations, not new independent equations. Disjointness is not claimed for excluded short forms, branching paths, higher-level summaries or other tiles. No per-link lengths or headings are recovered.')
    Path('outputs/quantity-observability-v27.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report['counts'],sort_keys=True))
    print(json.dumps(report['additive_information'],sort_keys=True))

if __name__=='__main__': main()
