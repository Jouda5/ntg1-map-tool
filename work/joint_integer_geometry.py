"""Finite-grid joint witnesses only; absence never rejects continuous cells."""
import itertools
import math
from rounded_length_bounds import POLICIES


def edge_vector(a,b,kernel='ground'):
    if kernel not in ('ground','native_integer'):raise ValueError('Unknown kernel')
    if kernel=='ground':
        return ((b[0]-a[0])*111195/72000*math.cos(math.radians((a[1]+b[1])/2*9e-6)),
                (b[1]-a[1])*111195*9e-6)
    x=(b[0]-a[0])*(125/81)*math.cos(math.radians((a[1]+b[1])/2*9e-6));y=b[1]-a[1]
    return tuple(math.copysign(math.floor(abs(v)+.5),v) for v in (x,y))


def angle(a,b,kernel='ground'):
    if kernel=='native_integer':
        h=[math.floor(math.degrees(math.atan2(y,x)) % 360+.5) % 360 for x,y in (a,b)]
        return min((h[1]-h[0])%360,(h[0]-h[1])%360)
    return abs(math.degrees(math.atan2(a[0]*b[1]-a[1]*b[0],a[0]*b[0]+a[1]*b[1])))


def measure(points,length_policy,angle_policy,kernel='ground'):
    vs=[edge_vector(a,b,kernel) for a,b in zip(points,points[1:])]
    if any(x==y==0 for x,y in vs):raise ValueError('Zero heading')
    lengths=[POLICIES[length_policy](math.hypot(*v)) for v in vs[1:-1]]
    turns=[POLICIES[angle_policy](angle(a,b,kernel)) for a,b in zip(vs,vs[1:])]
    return {'length':sum(lengths),'angular':sum(turns),'edge_lengths':lengths,'turns':turns}


def solve(points,target_length,angular_range,length_policy='nearest',angle_policy='nearest',radius=.5,grid=(-1,0,1),kernel='ground'):
    if (len(points)<4 or not 0<=target_length<=4095 or len(angular_range)!=2 or
        not 0<=angular_range[0]<=angular_range[1]<=20000 or not 0<=radius<=1 or
        not grid or len(grid)>5 or any(not -1<=g<=1 for g in grid)):
        raise ValueError('Unsupported finite-grid search')
    if kernel=='native_integer' and (length_policy!='nearest' or angle_policy!='nearest'):
        raise ValueError('Native integer candidate has a fixed rounding pipeline')
    lround,around=POLICIES[length_policy],POLICIES[angle_policy]
    offsets=list(itertools.product([radius*g for g in grid],repeat=2))
    cells=[[(x+dx,y+dy) for dx,dy in offsets] for x,y in points]
    n,k=len(points),len(offsets)
    vs=[[[edge_vector(a,b,kernel) for b in cells[i+1]] for a in cells[i]] for i in range(n-1)]
    lengths=[[[lround(math.hypot(*vs[i][a][b])) if 0<i<n-2 else 0 for b in range(k)] for a in range(k)] for i in range(n-1)]
    # A relaxed suffix length bound prunes impossible L totals independently of turns.
    mins,maxs=[[0]*k for _ in range(n)],[[0]*k for _ in range(n)]
    for i in range(n-2,-1,-1):
        for a in range(k):
            mins[i][a]=min(lengths[i][a][b]+mins[i+1][b] for b in range(k))
            maxs[i][a]=max(lengths[i][a][b]+maxs[i+1][b] for b in range(k))
    mask=(1<<(angular_range[1]+1))-1
    states={(a,b,0):1 for a in range(k) for b in range(k) if vs[0][a][b]!=(0.,0.)}
    history=[states];turn_tables=[];counts=[len(states)]
    for i in range(2,n):
        turns={}
        for a,b,c in itertools.product(range(k),repeat=3):
            u,v=vs[i-2][a][b],vs[i-1][b][c]
            if u!=(0.,0.) and v!=(0.,0.):turns[a,b,c]=around(angle(u,v,kernel))
        following={}
        for (a,b,l),bits in states.items():
            for c in range(k):
                extra=turns.get((a,b,c))
                if extra is None:continue
                nl=l+lengths[i-1][b][c]
                if nl+mins[i][c]>target_length or nl+maxs[i][c]<target_length:continue
                shifted=(bits<<extra)&mask
                if shifted:
                    key=(b,c,nl);following[key]=following.get(key,0)|shifted
        states=following;history.append(states);turn_tables.append(turns);counts.append(len(states))
        if not states:break
    allowed=mask^((1<<angular_range[0])-1)
    matches=[(key,bits&allowed) for key,bits in states.items() if key[2]==target_length and bits&allowed] if len(history)==n-1 else []
    out={'feasible_on_grid':bool(matches),'state_counts':counts,
         'grid_length_enclosure':[min(mins[0]),max(maxs[0])],
         'radius':radius,'grid':list(grid),'length_policy':length_policy,'angle_policy':angle_policy,'kernel':kernel}
    if not matches:return out
    key,bits=matches[0];angular=(bits&-bits).bit_length()-1
    choices=[None]*n;choices[-2],choices[-1]=key[:2];l,remaining=target_length,angular
    for i in range(n-1,1,-1):
        b,c=choices[i-1:i+1];prior_l=l-lengths[i-1][b][c]
        for a in range(k):
            extra=turn_tables[i-2].get((a,b,c))
            if extra is not None and remaining>=extra and history[i-2].get((a,b,prior_l),0)&(1<<(remaining-extra)):
                choices[i-2]=a;l=prior_l;remaining-=extra;break
        else:raise AssertionError('Missing witness predecessor')
    assert l==remaining==0
    witness=[c[a] for c,a in zip(cells,choices)]
    observed=measure(witness,length_policy,angle_policy,kernel)
    assert observed['length']==target_length and angular_range[0]<=observed['angular']<=angular_range[1]
    out.update(witness=witness,choices=choices,measurement=observed)
    return out
