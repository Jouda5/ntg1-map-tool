"""v23 fixed geometry arithmetic controls, never fitted vertex positions.

All source coordinates remain inputs. Grid phases below are exhaustively
bounded for FR9N to reject a family, not chosen to make an encoder fit.
"""
import collections
import hashlib
import json
import math
from pathlib import Path
from junction_pair_probe import quantity

GRIDS = (64, 128, 256, 360, 512, 1024)


def vectors(points, fixed=False):
    if len(points) < 4:
        raise ValueError('Missing interior or boundary geometry')
    lat = sum(p['y'] for p in points)/len(points)*9e-6
    out = []
    for a, b in zip(points, points[1:]):
        latitude = lat if fixed else (a['y']+b['y'])/2*9e-6
        out.append(((b['x']-a['x'])/72000*111195*math.cos(math.radians(latitude)),
                    (b['y']-a['y'])*9e-6*111195))
    return out


def turn_sum(headings):
    return sum(abs((b-a+180) % 360-180) for a, b in zip(headings, headings[1:]))


def estimates(points, attributes, table):
    if len(attributes)+1 != len(points) or len(table['primaryValues']) != 512 or len(table['auxiliaryValues']) != 8:
        raise ValueError('Invalid inputs')
    if any(not 0 <= a <= 0xffffffff for a in attributes):
        raise ValueError('Attribute outside u32')
    factors = {table['auxiliaryValues'][a & 7] for a in attributes}
    if len(factors) != 1:
        raise ValueError('Mixed factors unsupported')
    factor = next(iter(factors))
    weights = [table['primaryValues'][64*((a >> 10) & 7)+8*(a & 7)+((a >> 5) & 7)] for a in attributes[1:-1]]
    base = vectors(points)
    if any(math.hypot(*v) == 0 for v in base):
        raise ValueError('Observed zero-length heading')

    def measure(vs, lengths=None, headings=None):
        if any(math.hypot(*v) == 0 for v in vs):
            return {'unsupported':'Arithmetic collapsed a heading to zero'}
        lengths = lengths if lengths is not None else [math.hypot(*v) for v in vs[1:-1]]
        headings = headings if headings is not None else [math.degrees(math.atan2(y, x)) % 360 for x, y in vs]
        angles = turn_sum(headings)
        return {'cost':sum(w*d for w, d in zip(weights, lengths))+factor*angles,
                'length':sum(lengths), 'turn_sum':angles}

    out = {'baseline':measure(base), 'fixed_plane':measure(vectors(points, fixed=True))}
    h = [math.degrees(math.atan2(y,x)) % 360 for x,y in base]
    for bins in GRIDS:
        for policy, bias in [('floor',0),('nearest',.5)]:
            q = [math.floor(a*bins/360+bias)*360/bins for a in h]
            out[f'heading_{bins}_{policy}'] = measure(base, headings=q)
    native = [(b['x']-a['x'],b['y']-a['y']) for a,b in zip(points,points[1:])]
    out['native_heading_ground_length'] = measure(native, lengths=[math.hypot(*v) for v in base[1:-1]])
    for label, fn in [('truncate_vector_metres',math.trunc),
                      ('nearest_vector_metres',lambda x: math.copysign(math.floor(abs(x)+.5),x))]:
        out[label] = measure([tuple(fn(v) for v in xy) for xy in base])
    lat = sum(p['y'] for p in points)/len(points)*9e-6
    sx, sy = 111195/72000*math.cos(math.radians(lat)), 111195*9e-6
    q = [(math.floor(p['x']*sx+.5),math.floor(p['y']*sy+.5)) for p in points]
    out['nearest_absolute_plane_metres'] = measure([(b[0]-a[0],b[1]-a[1]) for a,b in zip(q,q[1:])])
    return out


def phase_envelope(headings, bins):
    """Every possible sum for a uniform circular grid with an arbitrary origin.

    Floor indices change only at heading residues modulo the grid step. A
    nearest grid is a phase-shifted floor grid, so this covers both policies.
    Each breakpoint equals one adjacent open-interval state under the common
    tie policy. Midpoints avoid floating point ambiguity at those breakpoints.
    """
    if bins < 2 or bins % 2 or not headings or any(not math.isfinite(h) for h in headings):
        raise ValueError('Finite headings and an even grid required')
    step = 360/bins
    breaks = sorted({0., step} | {h % step for h in headings})
    sums = set()
    for a,b in zip(breaks,breaks[1:]):
        phase = (a+b)/2
        q = [math.floor((h-phase)/step) % bins for h in headings]
        # Integer circular distances avoid cancellation near 0/360.
        sums.add(sum(min((y-x) % bins, (x-y) % bins) for x,y in zip(q,q[1:])))
    return sorted(v*step for v in sums)


def fr9n_bounds(points, attributes, table, prefix):
    vs = vectors(points); h = [math.degrees(math.atan2(y,x)) % 360 for x,y in vs]
    factor = table['auxiliaryValues'][attributes[0] & 7]
    weights = [table['primaryValues'][64*((a >> 10) & 7)+8*(a & 7)+((a >> 5) & 7)] for a in attributes[1:-1]]
    base = estimates(points,attributes,table)['baseline']; linear = base['cost']-factor*base['turn_sum']
    phase = {str(b):{'possible_turn_sums':sums,'maximum_cost':linear+factor*max(sums)}
             for b in (16,32,64,128,256,360,512,1024) for sums in [phase_envelope(h,b)]}
    # Any floor/nearest uniform heading grid with >=256 bins has per-heading
    # errors in an interval of width <=360/256. Adjacent turn error is therefore
    # <=360/256. Even adding <1 metre to EVERY interior length cannot reach FR9N.
    bound = base['cost']+(len(vs)-1)*factor*360/256+sum(weights)
    actual, step = quantity(prefix[1]),4**(prefix[1] >> 12)
    return {'phase_envelopes':phase,'all_grids_at_least_256_with_per_edge_metre_rounding_upper_cost':bound,
            'stored_floor_lower':actual,'stored_nearest_lower':actual-step/2,
            'fine_grid_family_rejected':bound < actual-step/2,
            'assumptions':'Same decoded vertices, v18 ground metric and coefficients; common uniform circular heading grid, floor or nearest with any phase; each interior length increased by less than one metre at most. Excludes altered coordinates, nonuniform heading tables and different cost terms.'}


def main():
    provenance = []
    def read(name):
        b = Path('outputs',name).read_bytes();provenance.append({'file':name,'sha256':hashlib.sha256(b).hexdigest()});return json.loads(b)
    table = read('cost-tables-v17.json')
    summary = read('local-summary-fixtures-v17.json')
    graph = read('reference-context-fixtures-v11.json')
    raw = read('geometry-input-fixtures-v22.json')
    fresh = read('junction-pair-validation-v23.json')
    assert all(d['verified_manifest_files'] == 9 and d['iso'] == summary['iso'] for d in [graph,raw,fresh])
    grouped = collections.defaultdict(list)
    for r in summary['records']:
        grouped[r['member']].append(r)
    stats = collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    retained, fr9n = [], []

    def evaluate(cohort, r, points, attrs):
        values = estimates(points,attrs,table)
        cost, length = quantity(r['prefix'][1]), quantity(r['prefix'][2])
        step, lstep = 4**(r['prefix'][1] >> 12), 4**(r['prefix'][2] >> 12)
        for model, v in values.items():
            c = stats[cohort][model];c['records'] += 1
            if 'unsupported' in v:
                c['unsupported'] += 1
                continue
            c['cost_tolerance_matches'] += abs(cost-v['cost']) <= max(64,.05*cost)
            c['cost_floor_interval_matches'] += cost <= v['cost'] < cost+step
            c['cost_nearest_interval_matches'] += cost-step/2 <= v['cost'] < cost+step/2
            c['length_floor_interval_matches'] += length <= v['length'] < length+lstep
            c['length_nearest_interval_matches'] += length-lstep/2 <= v['length'] < length+lstep/2
            c['cost_absolute_error_sum'] += abs(cost-v['cost'])
        if cohort != 'discovery' or abs(cost-values['baseline']['cost']) > max(64,.05*cost):
            record = {k:r[k] for k in ['member','source','target','prefix']}
            record.update(cohort=cohort,models=values)
            retained.append(record)
        return values

    for f in graph['fixtures']:
        points = f['lower']['points']; es = {e['recordOffset']:e for e in f['lower']['edges']}
        for r in grouped[f['member']]:
            seq = [(es[r['source']],r['source_end'] == 1)]+[(es[e['descriptor']],e['forward']) for e in r['path']]+[(es[r['target']],r['target_end'] == 0)]
            ns = [(e['from'],e['to']) if forward else (e['to'],e['from']) for e,forward in seq]
            if any(a[1] != b[0] for a,b in zip(ns,ns[1:])):
                raise ValueError('Disconnected discovery path')
            attrs = [e['attributeDecoding']['expandedDictionaryWord'] for e,_ in seq]
            evaluate('discovery',r,[points[ns[0][0]]]+[points[b] for _,b in ns],attrs)
        print('Headings:',f['member'],flush=True)
    for m in raw['members']:
        if m['member'] != 'ED722_FR9N_1.xac':
            continue
        ns = {n['point_index']:n['point'] for n in m['nodes']};es = {e['recordOffset']:e for e in m['edges']}
        for c in m['cases']:
            r = c['request'];ids = c['node_indices']
            def outside(e,n):return e['to'] if e['from'] == n else e['from']
            pts = [ns[outside(es[r['source']],ids[0])]]+[ns[n] for n in ids]+[ns[outside(es[r['target']],ids[-1])]]
            attrs = [es[d]['attributeDecoding']['expandedDictionaryWord'] for d in [r['source']]+c['path_descriptors']+[r['target']]]
            evaluate('fr9n_regression',r,pts,attrs)
            fr9n.append(dict(r,bounds=fr9n_bounds(pts,attrs,table,r['prefix'])))
    fresh_names = set(fresh['selection']['fresh_members'])
    for r in fresh['short_controls']:
        cohort = 'fresh_short_controls' if r['member'] in fresh_names else 'regression_short_controls'
        evaluate(cohort,r,r['points'],r['attributes'])
    for models in stats.values():
        for c in models.values():
            c['cost_mean_absolute_error'] = c.pop('cost_absolute_error_sum',0)/(c['records']-c['unsupported']) if c['records'] != c['unsupported'] else None
    out = {'iso':summary['iso'],'verified_manifest_files':9,'inputs':provenance,
           'statistics':stats,'fr9n':fr9n,'retained_cases':retained,
           'limitations':'Fixed arithmetic controls, not a learned decoder. Discovery is reused. Short fresh controls are selected by topology, length and identical attributes, not residuals. No coordinates are fitted. A phase envelope rejects only its stated metric/formula family.'}
    Path('outputs/heading-arithmetic-v23.json').write_text(json.dumps(out,indent=2)+'\n')
    print('COUNTS',{c:{m:v['records'] for m,v in s.items()} for c,s in stats.items()})


if __name__ == '__main__':
    main()
