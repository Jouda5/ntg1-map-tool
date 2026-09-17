"""Bound and witness experiments kept separate from arithmetic-rule discovery."""
import hashlib
import json
from pathlib import Path
from integer_cost_probe import angular_range
from rounded_length_bounds import rounded_bounds
from joint_integer_geometry import solve


def main():
    blob=Path('outputs/integer-geometry-inputs-v25.json').read_bytes();d=json.loads(blob)
    rows=[r for r in d['records'] if r['cohort']=='short_regression' and r['source']<r['target']]
    assert len(rows)==10
    reports=[]
    for r in rows:
        bounds={str(div):rounded_bounds(r['points'][1:-1],.5,div) for div in (1,2,4,8)}
        trials=[solve(r['points'],r['prefix'][2],r['angular_range'],lp,ap)
                for lp in ('floor','nearest','ceil') for ap in ('floor','nearest','ceil')]
        # NL10's finer finite grid tests whether the coarse no-witness result was merely a missing midpoint.
        if r['source']==534978:
            trials.append(solve(r['points'],r['prefix'][2],r['angular_range'],grid=(-1,-.5,0,.5,1)))
        reports.append(dict(member=r['member'],source=r['source'],target=r['target'],prefix=r['prefix'],
                            angular_range=r['angular_range'],points=r['points'],bounds=bounds,trials=trials))
        print('Joint geometry',r['member'],r['source'],sum(t['feasible_on_grid'] for t in trials),'witnesses',flush=True)
    out=dict(iso=d['iso'],verified_manifest_files=9,input_sha256=hashlib.sha256(blob).hexdigest(),cases=reports,
             limitations='Existing empirical metric and half-unit native cells. Subdivision bounds relax positions inside each subcell per edge; they are necessary numerical enclosures with padding. A finite-grid witness is one target-conditioned construction, not recovered source geometry. No witness on a grid never rejects the continuous model. Boundary lengths excluded; both boundary headings included.')
    Path('outputs/joint-geometry-v25.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':main()
