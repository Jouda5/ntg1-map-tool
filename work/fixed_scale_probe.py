"""Second v25 discovery screen: fixed scale precision, never per-record fitting."""
import collections
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path


def models():
    out=[]
    for metre in (111195.,111111.11111111111,111000.):
        out.append(dict(metre=metre,kind='raw',bits=None,policy='nearest'))
        for kind,bs in [('scale',range(3,13)),('cosine',range(5,13))]:
            for bits in bs:
                for policy in ('floor','nearest','ceil'):out.append(dict(metre=metre,kind=kind,bits=bits,policy=policy))
        for step in (1.,.5,.25):
            for policy in ('floor','nearest','ceil'):out.append(dict(metre=metre,kind='latitude',bits=step,policy=policy))
    return out


def quantize(x,step,policy):
    if policy=='floor':return math.floor(x/step)*step
    if policy=='nearest':return math.floor(x/step+.5)*step
    if policy=='ceil':return math.ceil(x/step)*step
    raise ValueError('Unknown policy')


def horizontal_scale(y,m):
    lat=y*9e-6
    if m['kind']=='latitude':lat=quantize(lat,m['bits'],m['policy'])
    cosine=math.cos(math.radians(lat))
    if m['kind']=='cosine':cosine=quantize(cosine,2.**-m['bits'],m['policy'])
    sx=m['metre']/72000*cosine
    if m['kind']=='scale':sx=quantize(sx,2.**-m['bits'],m['policy'])
    return sx


def integer_norm(x,y):
    n=x*x+y*y;f=math.isqrt(n)
    return f+(4*n >= (2*f+1)**2)


def estimator(m):
    @lru_cache(maxsize=200000)
    def edge(dx,dy,ymean):
        sx=horizontal_scale(ymean,m)
        x=int(math.copysign(math.floor(abs(dx)*sx+.5),dx))
        if x==dy==0:return (0,None)
        h=math.floor((math.degrees(math.atan2(dy,x)) % 360)+.5) % 360
        return integer_norm(x,dy),h
    def estimate(points):
        es=[edge(b[0]-a[0],b[1]-a[1],(a[1]+b[1])/2) for a,b in zip(points,points[1:])]
        l=sum(e[0] for e in es[1:-1]);h=[e[1] for e in es]
        if None in h:return l,None
        return l,sum(min((b-a)%360,(a-b)%360) for a,b in zip(h,h[1:]))
    return estimate


def main():
    data=Path('outputs/integer-geometry-inputs-v25.json').read_bytes();d=json.loads(data)
    rows=d['records'];spec=models();scores=[];retained=[]
    for i,m in enumerate(spec):
        estimate=estimator(m);stats=collections.defaultdict(collections.Counter);cases=[]
        for r in rows:
            l,a=estimate(r['points']);c=stats[r['cohort']];c['records']+=1
            lm=l==r['prefix'][2];am=a is not None and r['angular_range'][0]<=a<=r['angular_range'][1]
            c['length_matches']+=lm;c['angle_matches']+=am;c['joint_matches']+=lm and am;c['unsupported']+=a is None
            if r['cohort']=='short_regression':cases.append(dict(member=r['member'],source=r['source'],target=r['target'],length=l,angular=a,joint=lm and am))
        scores.append(dict(model=m,statistics=stats,short_controls=cases))
        if i%12==0:print('Scale models',i+1,'/',len(spec),stats['discovery']['joint_matches'],flush=True)
    scores.sort(key=lambda r:-r['statistics']['discovery']['joint_matches'])
    leader=scores[0];estimate=estimator(leader['model'])
    for r in rows:
        l,a=estimate(r['points'])
        if l!=r['prefix'][2] or a is None or not r['angular_range'][0]<=a<=r['angular_range'][1]:
            retained.append(dict(member=r['member'],source=r['source'],target=r['target'],cohort=r['cohort'],length=l,angular=a,target_length=r['prefix'][2],target_angular=r['angular_range']))
    out=dict(iso=d['iso'],verified_manifest_files=9,input_sha256=hashlib.sha256(data).hexdigest(),models=scores,leader_failures=retained,
             limitations='Adaptive discovery screen after v25 integer-vector result; all cohorts reused. Three stated constant scales and fixed binary/latitude quantizers, no per-record tuning. Y displacement uses the native integer. These mathematical controls are not evidence of a vendor lookup table without independent validation.')
    Path('outputs/fixed-scale-v25.json').write_text(json.dumps(out,indent=2)+'\n')
    print('LEADER',json.dumps({k:leader[k] for k in ('model','statistics')}))


if __name__=='__main__':main()
