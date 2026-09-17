"""Independent SP3A certificates and complete stored-prediction score checks."""
import hashlib
import itertools
import json
import math
from pathlib import Path


def main():
    path=Path('outputs/arithmetic-extension-v27.json'); blob=path.read_bytes(); d=json.loads(blob)
    for name, expected in d['input_sha256'].items():
        assert hashlib.sha256(Path('outputs',name).read_bytes()).hexdigest()==expected
    # atan2-free heading calculation plus explicit enumeration of every
    # floor/ceil combination on the small counterexamples.
    certificates=0
    for r in d['cases']:
        if r['member']!='ED722_SP3A_1.xac': continue
        for direction in ('forward','reverse'):
            points=r['points'] if direction=='forward' else list(reversed(r['points']))
            for name in ('raw','magnitude_floor','magnitude_nearest','magnitude_ceil'):
                vectors=[]
                for a,b in zip(points,points[1:]):
                    x=(b[0]-a[0])*125*math.cos((a[1]+b[1])*math.pi/40000000)/81
                    y=b[1]-a[1]
                    if name!='raw':
                        v=abs(x)
                        v=math.floor(v) if name.endswith('floor') else math.ceil(v) if name.endswith('ceil') else math.floor(v+.5)
                        x=-v if x<0 else v
                    vectors.append((x,y))
                heads=[]
                for x,y in vectors:
                    h=math.degrees(math.acos(max(-1,min(1,x/math.sqrt(x*x+y*y)))))
                    heads.append(h if y>=0 else 360-h)
                choices=[set((math.floor(h),math.ceil(h))) for h in heads]
                totals=[]
                for hs in itertools.product(*choices):
                    turns=[]
                    for a,b in zip(hs,hs[1:]):
                        diff=abs(a-b)%360; turns.append(min(diff,360-diff))
                    totals.append(sum(turns))
                env=r[direction]['heading_envelopes'][name]
                assert (min(totals),max(totals))==(env['minimum'],env['maximum'])
                if r['source']==146962:
                    assert not any(r['angular_range'][0]<=a<=r['angular_range'][1] for a in totals)
                if name=='magnitude_ceil':
                    total=0
                    for x,y in vectors[1:-1]:
                        squared=int(x*x+y*y); base=math.isqrt(squared)
                        total+=base+(squared-base*base>base)
                    assert total==r['prefix'][2]
                certificates+=1
    # Recompute every model's matches from its retained forward and reverse
    # predictions, including disagreements, without calling the probe.
    for model in d['combined_models']:
        matches=[]; both=[]; different=[]
        for r in d['cases']:
            preds=[]; flags=[]
            for direction in ('forward','reverse'):
                p=r[direction]; l=p['lengths'][model['length_model']];a=p['angles'].get(model['angle_model'])
                preds.append((l,a));flags.append(l==r['prefix'][2] and a is not None and r['angular_range'][0]<=a<=r['angular_range'][1])
            if flags[0]:matches.append(r['case_id'])
            if all(flags):both.append(r['case_id'])
            if preds[0]!=preds[1]:different.append(r['case_id'])
        assert matches==model['matching_case_ids'] and both==model['bidirectional_matching_case_ids']
        assert different==model['reversal_disagreement_case_ids']
        assert len(matches)==model['matches'] and len(both)==model['bidirectional_matches']
    result=dict(input_sha256=hashlib.sha256(blob).hexdigest(),
        sp3a_heading_certificates_independently_recomputed=certificates,
        model_scores_rechecked=len(d['combined_models']),
        limitations='Independent source-only projection, acos headings, exhaustive small-case envelopes and integer norm checks for both SP3A cases in both orientations. All model scores checked against retained predictions; remaining numerical predictions are covered by the probe tests, not independently recomputed here.')
    Path('outputs/arithmetic-extension-verification-v27.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,sort_keys=True))

if __name__=='__main__':main()
