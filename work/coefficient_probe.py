"""v26 reused-cohort coefficient constraints, retaining reciprocal identities."""
import collections
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from coefficient_constraints import solve,intersect,encode


def main():
    b=Path('outputs/integer-geometry-validation-v25.json').read_bytes();d=json.loads(b)
    assert d['verified_manifest_files']==9
    index={(r['member'],r['source'],r['target']):r for r in d['records']}
    assert len(index)==len(d['records'])
    out=[];counts=collections.Counter();members={};certificates={}
    for r in d['records']:
        if r['source']>r['target']:continue
        reverse=index[r['member'],r['target'],r['source']]
        assert r['points']==reverse['points'][::-1] and r['prefix'][1:]==reverse['prefix'][1:] and r['angular_range']==reverse['angular_range']
        result=solve(r['points'],r['prefix'][2],r['angular_range']);name=r['member'];prior=members.setdefault(name,[(Fraction(0),Fraction(2))])
        joint=result['joint_intervals'];following=intersect(prior,joint)
        if prior and not following:certificates[name]=[p for p in out if p['member']==name]+[dict(member=name,source=r['source'],target=r['target'],constraint=encode(result))]
        members[name]=following
        counts['physical_paths']+=1;counts['length_feasible']+=result['length_interval'] is not None
        counts['joint_feasible']+=bool(joint);counts['tested_integer_states']+=result['states']
        out.append(dict(member=name,source=r['source'],target=r['target'],source_length=r['prefix'][2],source_angular=r['angular_range'],
                        stored_vertex_candidate_matches=r['joint_match'],constraint=encode(result)))
        if len(out)%4000==0:print('Coefficient constraints',len(out),'paths,',counts['joint_feasible'],'joint feasible',flush=True)
    assert len(out)*2==len(d['records'])
    # Minimise each first contradictory prefix by deleting redundant paths.
    minimal={}
    def parse(row):return [(Fraction(*a),Fraction(*b)) for a,b in row['constraint']['joint_intervals']]
    for name,rows in certificates.items():
        selected=list(rows)
        for r in list(selected):
            candidate=[p for p in selected if p is not r];common=[(Fraction(0),Fraction(2))]
            for p in candidate:common=intersect(common,parse(p))
            if not common:selected=candidate
        minimal[name]=[dict(source=p['source'],target=p['target'],intervals=p['constraint']['joint_intervals']) for p in selected]
    report=dict(iso=d['iso'],verified_manifest_files=9,input_sha256=hashlib.sha256(b).hexdigest(),counts=counts,
                members={name:encode(v) for name,v in members.items()},minimal_member_contradictions=minimal,records=out,
                limitations='Reused v25 cohorts. One shared X coefficient per path, native integer Y displacement, and v25 nearest vector/norm/absolute-heading pipeline. Coefficient domain [0,2). Rational vector-rounding breakpoints are exhaustive; degree headings use host atan2. A feasible interval is a target-conditioned constraint, not a decoded coefficient. An empty member intersection rejects only a single coefficient for that member under this pipeline.')
    Path('outputs/coefficient-constraints-v26.json').write_text(json.dumps(report,separators=(',',':'))+'\n')
    print('COUNTS',dict(counts),'MEMBER INTERSECTIONS',sum(bool(v) for v in members.values()),'/',len(members))


if __name__=='__main__':main()
