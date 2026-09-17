"""Certified-style bounds for one shared coordinate per path vertex.

Assumes continuous points within axis-aligned native-coordinate cells and the
existing ED722 equirectangular chord metric. No source coordinates are changed.
The maximum in a fixed metric is convex in all coordinates, so a maximum is
attained at cell corners. Four-state dynamic programming finds that maximum;
unlike independent edge bounds it cannot move one shared vertex two ways.
"""
import itertools
import math


def maximum_chain(cells):
    """Maximum additive Euclidean length through finite candidate sets."""
    if len(cells)<2 or any(not cell for cell in cells):
        raise ValueError('At least two nonempty vertex cells required')
    values=[0.]*len(cells[0]);parents=[]
    for before,after in zip(cells,cells[1:]):
        scores=[];back=[]
        for b in after:
            candidates=[v+math.dist(a,b) for a,v in zip(before,values)]
            j=max(range(len(candidates)),key=candidates.__getitem__)
            scores.append(candidates[j]);back.append(j)
        values=scores;parents.append(back)
    j=max(range(len(values)),key=values.__getitem__);maximum=values[j];choices=[j]
    for back in reversed(parents):
        j=back[j];choices.append(j)
    return maximum,list(reversed(choices))


def dual_lower(points,rx,ry):
    """A feasible norm dual gives a verifiable lower bound, not a fitted path."""
    vectors=[(b[0]-a[0],b[1]-a[1]) for a,b in zip(points,points[1:])]
    unit=[]
    for x,y in vectors:
        length=math.hypot(x,y)
        unit.append((x/length,y/length) if length else (0.,0.))
    # Slight contraction avoids a floating point unit norm exceeding one.
    unit=[(x*(1-1e-14),y*(1-1e-14)) for x,y in unit]
    gradient=[(-unit[0][0],-unit[0][1])]+[(a[0]-b[0],a[1]-b[1]) for a,b in zip(unit,unit[1:])]+[unit[-1]]
    value=sum(x*u+y*v for (x,y),(u,v) in zip(vectors,unit))-sum(abs(x)*rx+abs(y)*ry for x,y in gradient)
    return max(0.,value),unit


def shared_bounds(native_points,radius=.5):
    if len(native_points)<2 or not math.isfinite(radius) or radius<0:
        raise ValueError('Invalid path or radius')
    if any(not math.isfinite(p[k]) for p in native_points for k in ('x','y')):
        raise ValueError('Finite coordinates required')
    lo=(min(p['y'] for p in native_points)-radius)*9e-6
    hi=(max(p['y'] for p in native_points)+radius)*9e-6
    if lo < -90 or hi > 90:
        raise ValueError('Cell outside supported latitude range')
    # All actual edge mean latitudes lie in this interval. These scales enclose
    # the varying-latitude metric, not just a common-plane approximation.
    max_abs=max(abs(lo),abs(hi));min_abs=0 if lo<=0<=hi else min(abs(lo),abs(hi))
    sx_low=111195/72000*math.cos(math.radians(max_abs))
    sx_high=111195/72000*math.cos(math.radians(min_abs));sy=111195*9e-6
    ox,oy=native_points[0]['x'],native_points[0]['y']
    centres=[(p['x']-ox,p['y']-oy) for p in native_points]
    corners=[[(sx_high*(x+dx*radius),sy*(y+dy*radius)) for dx,dy in itertools.product((-1,1),repeat=2)] for x,y in centres]
    upper,choices=maximum_chain(corners)
    lower,dual=dual_lower([(x*sx_low,y*sy) for x,y in centres],radius*sx_low,radius*sy)
    # Explicit outward margin for floating point arithmetic. This is a
    # numerical enclosure, not interval-arithmetic formal verification.
    pad=1e-7*(len(native_points)+upper+1)
    independent_lower=independent_upper=0.
    observed=0.
    for a,b in zip(native_points,native_points[1:]):
        dx,dy=abs(b['x']-a['x']),abs(b['y']-a['y'])
        independent_lower+=math.hypot(max(0,dx-2*radius)*sx_low,max(0,dy-2*radius)*sy)
        independent_upper+=math.hypot((dx+2*radius)*sx_high,(dy+2*radius)*sy)
        sx=111195/72000*math.cos(math.radians((a['y']+b['y'])/2*9e-6))
        observed+=math.hypot(dx*sx,dy*sy)
    return {'radius_native':radius,'lower':max(0,lower-pad),'upper':upper+pad,
            'observed_length':observed,'x_scale_interval':[sx_low,sx_high],'y_scale':sy,
            'latitude_interval': [lo,hi], 'outward_numerical_margin':pad,
            'upper_corner_choices':choices,'lower_dual_vectors':dual,
            'independent_edge_bounds':[max(0,independent_lower-pad),independent_upper+pad]}


def quantity_intervals(word):
    if not isinstance(word,int) or not 0<=word<=0x7fff:
        raise ValueError('Expected u15 quantity')
    step=4**(word>>12);q=(word&4095)*step
    # Closed envelopes are deliberately conservative at half-open/tie limits.
    return {'floor':[q,q+step],'nearest':[q-step/2,q+step/2],'ceil':[q-step,q]}


def disjoint_intervals(bounds,word):
    return {k:bounds['upper']<lo or bounds['lower']>hi for k,(lo,hi) in quantity_intervals(word).items()}
