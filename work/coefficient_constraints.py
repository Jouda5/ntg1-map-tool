"""Exact X-scale breakpoints for the v25 integer geometry hypothesis.

Y displacements stay native integers. One nonnegative horizontal scale applies
to a whole path. Rational intervals are constraints, not a fitted decoder.
The search domain is [0,2), wider than the empirical native-unit cosine range.
"""
import collections
import math
from fractions import Fraction


def nearest_component(dx,scale):
    return (2*abs(dx)*scale.numerator+scale.denominator)//(2*scale.denominator)


def nearest_norm(x,y):
    n=x*x+y*y;r=math.isqrt(n)
    return r+(4*n >= (2*r+1)**2)


def quantities(points,scale):
    vectors=[]
    for a,b in zip(points,points[1:]):
        dx=b[0]-a[0];x=nearest_component(dx,scale)*(-1 if dx<0 else 1)
        vectors.append((x,b[1]-a[1]))
    length=sum(nearest_norm(x,y) for x,y in vectors[1:-1])
    if any(x==y==0 for x,y in vectors):return length,None
    hs=[math.floor(math.degrees(math.atan2(y,x)) % 360+.5) % 360 for x,y in vectors]
    angular=sum(min((b-a)%360,(a-b)%360) for a,b in zip(hs,hs[1:]))
    return length,angular


def length_interval(points,target):
    pairs=collections.Counter((abs(b[0]-a[0]),abs(b[1]-a[1])) for a,b in zip(points[1:-2],points[2:-1]))
    dmax=max(x for x,y in pairs)
    # Distinct event fractions have denominators <=2*dmax, hence spacing >=
    # 1/(4*dmax^2). A finer dyadic grid isolates the exact event in each cell.
    denominator=1 << max(1,(4*dmax*dmax).bit_length())
    def value(numerator):
        return sum(count*nearest_norm((2*x*numerator+denominator)//(2*denominator),y) for (x,y),count in pairs.items())
    def threshold(t):
        low,high=0,2*denominator
        if value(low)>=t:return Fraction(0)
        if value(high)<t:return Fraction(2)
        while low+1<high:
            mid=(low+high)//2
            if value(mid)>=t:high=mid
            else:low=mid
        events=set()
        for dx,dy in pairs:
            if not dx:continue
            a=(2*dx*low+denominator)//(2*denominator)
            b=(2*dx*high+denominator)//(2*denominator)
            if a!=b:
                assert b==a+1
                events.add(Fraction(2*b-1,2*dx))
        assert len(events)==1
        return events.pop()
    low,high=threshold(target),threshold(target+1)
    if low>=high:return None
    assert sum(count*nearest_norm(nearest_component(x,low),y) for (x,y),count in pairs.items())==target
    return low,high


def solve(points,length,angular_range):
    if (len(points)<4 or any(len(p)!=2 or any(type(v)!=int for v in p) for p in points) or
        type(length)!=int or length<0 or len(angular_range)!=2 or
        not 0<=angular_range[0]<=angular_range[1]):raise ValueError('Invalid integer path targets')
    interval=length_interval(points,length)
    if interval is None:return {'length_interval':None,'joint_intervals':[],'states':0,'reason':'Length unreachable for any coefficient in [0,2)'}
    low,high=interval;events={low,high}
    dxs={abs(b[0]-a[0]) for a,b in zip(points,points[1:])}-{0}
    for dx in dxs:
        k=nearest_component(dx,low)
        while True:
            event=Fraction(2*k+1,2*dx)
            if event>=high:break
            assert event>low
            events.add(event);k+=1
    events=sorted(events);valid=[];zero=0
    for a,b in zip(events,events[1:]):
        l,angular=quantities(points,a)
        assert l==length
        zero+=angular is None
        if angular is not None and angular_range[0]<=angular<=angular_range[1]:
            if valid and valid[-1][1]==a:valid[-1]=(valid[-1][0],b)
            else:valid.append((a,b))
    return {'length_interval':interval,'joint_intervals':valid,'states':len(events)-1,
            'zero_heading_states':zero,'reason':None if valid else 'Length attainable but no compatible angular value under a shared coefficient'}


def intersect(a,b):
    i=j=0;out=[]
    while i<len(a) and j<len(b):
        low=max(a[i][0],b[j][0]);high=min(a[i][1],b[j][1])
        if low<high:out.append((low,high))
        if a[i][1]<b[j][1]:i+=1
        else:j+=1
    return out


def encode(value):
    if isinstance(value,Fraction):return [value.numerator,value.denominator]
    if isinstance(value,(tuple,list)):return [encode(v) for v in value]
    if isinstance(value,dict):return {k:encode(v) for k,v in value.items()}
    return value
