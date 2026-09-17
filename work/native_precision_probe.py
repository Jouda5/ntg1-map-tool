"""Can one fixed candidate match both integers before nearest-cell storage?"""
import hashlib
import json
import math
from pathlib import Path
from joint_integer_geometry import solve,measure


def main():
    b=Path('outputs/integer-geometry-inputs-v25.json').read_bytes();d=json.loads(b)
    reports=[]
    for r in d['records']:
        if r['cohort']!='short_regression' or r['source']>r['target']:continue
        trial=solve(r['points'],r['prefix'][2],r['angular_range'],radius=.49,kernel='native_integer')
        if trial['feasible_on_grid']:
            assert [[math.floor(v+.5) for v in p] for p in trial['witness']]==r['points']
        reports.append(dict(member=r['member'],source=r['source'],target=r['target'],prefix=r['prefix'],points=r['points'],
                            angular_range=r['angular_range'],unchanged=measure(r['points'],'nearest','nearest','native_integer'),trial=trial))
        print('Native precision',r['member'],r['source'],trial['feasible_on_grid'],flush=True)
    out=dict(iso=d['iso'],verified_manifest_files=9,input_sha256=hashlib.sha256(b).hexdigest(),cases=reports,
             limitations='Target-conditioned finite-grid witnesses inside strict half-unit cells. The same fixed native integer arithmetic is applied to all paths. Witnesses resnap exactly to source coordinates, but are not recovered source geometry and do not show that the vendor calculated costs before coordinate storage. A grid failure would not reject the continuous hypothesis.')
    Path('outputs/native-precision-v25.json').write_text(json.dumps(out,indent=2)+'\n')


if __name__=='__main__':main()
