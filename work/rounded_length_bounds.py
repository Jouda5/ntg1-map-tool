"""Necessary bounds for rounded edge-length sums with shared vertex cells.

Subdivision labels are shared; positions inside a label are relaxed per edge.
Thus failures can reject a continuous model, but interval overlap is not a
geometry witness. Distances use the existing empirical, varying-latitude metric.
Numerical padding is conservative in intent, not formal interval arithmetic.
"""
import math

POLICIES = {'floor':math.floor,'nearest':lambda x:math.floor(x+.5),'ceil':math.ceil}


def cells(point,radius,divisions):
    x,y=point
    return [(x-radius+2*radius*i/divisions,x-radius+2*radius*(i+1)/divisions,
             y-radius+2*radius*j/divisions,y-radius+2*radius*(j+1)/divisions)
            for i in range(divisions) for j in range(divisions)]


def distance_interval(a,b):
    dx=(b[0]-a[1],b[1]-a[0]);dy=(b[2]-a[3],b[3]-a[2])
    def absolute_range(v): return (0 if v[0]<=0<=v[1] else min(map(abs,v)),max(map(abs,v)))
    ax,ay=absolute_range(dx),absolute_range(dy)
    lat=((a[2]+b[2])/2*9e-6,(a[3]+b[3])/2*9e-6)
    cs=[math.cos(math.radians(v)) for v in lat]
    if lat[0]<=0<=lat[1]:cs.append(1.)
    sx0,sx1=111195/72000*min(cs),111195/72000*max(cs);sy=111195*9e-6
    lo=math.hypot(ax[0]*sx0,ay[0]*sy);hi=math.hypot(ax[1]*sx1,ay[1]*sy)
    pad=1e-8*(1+hi)
    return max(0,lo-pad),hi+pad


def rounded_bounds(points,radius=.5,divisions=4):
    if (len(points)<2 or not isinstance(divisions,int) or not 1<=divisions<=32 or
        not math.isfinite(radius) or radius<0 or radius>10 or
        any(len(p)!=2 or not all(math.isfinite(v) for v in p) or abs(p[1])+radius>=1e7 for p in points)):
        raise ValueError('Invalid native geometry or subdivision')
    boxes=[cells(p,radius,divisions) for p in points]
    k=divisions**2
    low={p:[0]*k for p in POLICIES};high={p:[0]*k for p in POLICIES}
    for left,right in zip(boxes,boxes[1:]):
        nl={p:[math.inf]*k for p in POLICIES};nh={p:[-math.inf]*k for p in POLICIES}
        for j,b in enumerate(right):
            for i,a in enumerate(left):
                lo,hi=distance_interval(a,b)
                for p,fn in POLICIES.items():
                    nl[p][j]=min(nl[p][j],low[p][i]+fn(lo))
                    nh[p][j]=max(nh[p][j],high[p][i]+fn(hi))
        low,high=nl,nh
    return {p:[min(low[p]),max(high[p])] for p in POLICIES}


if __name__=='__main__':
    import json
    from pathlib import Path
    controls=json.loads(Path('outputs/junction-pair-validation-v23.json').read_text())['short_controls']
    for r in controls:
        if r['source']>r['target'] or r['source'] not in (356244,534978):continue
        pts=[(p['x'],p['y']) for p in r['points'][1:-1]]
        print(r['member'],r['source'],r['prefix'][2],flush=True)
        for div in (1,2,4,8):print(div,rounded_bounds(pts,.5,div),flush=True)
