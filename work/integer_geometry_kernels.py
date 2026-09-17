"""Fixed v25 arithmetic controls. No constants or coordinates fitted to costs.

These are falsifiable mathematical controls, not claimed vendor algorithms.
Length excludes the first/last vectors; turns include both boundary vectors.
"""
import math

VECTOR_MODELS = ('ground', 'fixed_plane', 'truncate_vector', 'nearest_vector',
                 'floor_absolute_plane', 'nearest_absolute_plane')
NORM_MODELS = ('hypot', 'max_plus_3_8_min', 'max_plus_1_2_min')
HEAD_MODELS = ('atan2', 'floor_heading_360', 'nearest_heading_360',
               'floor_heading_256', 'nearest_heading_256', 'linear_octant')
ROUNDS = {'floor': math.floor, 'nearest': lambda x: math.floor(x+.5), 'ceil': math.ceil}
LENGTH_MODELS = tuple(f'{n}/{s}_{p}' for n in NORM_MODELS for s in ('edge', 'final') for p in ROUNDS)
ANGLE_MODELS = tuple(f'{h}/{s}_{p}' for h in HEAD_MODELS for s in ('turn', 'final') for p in ROUNDS)


def vector_sets(points):
    if len(points) < 4 or any(len(p) != 2 or not all(math.isfinite(v) for v in p) for p in points):
        raise ValueError('Finite interior and boundary coordinates required')
    lat = math.fsum(p[1] for p in points)/len(points)*9e-6
    sx, sy = 111195/72000*math.cos(math.radians(lat)), 111195*9e-6
    native = [(b[0]-a[0], b[1]-a[1]) for a,b in zip(points, points[1:])]
    ground = [(dx*111195/72000*math.cos(math.radians((a[1]+b[1])/2*9e-6)), dy*sy)
              for (dx,dy),a,b in zip(native, points, points[1:])]
    out = {'ground': ground, 'fixed_plane': [(dx*sx, dy*sy) for dx,dy in native]}
    for name,fn in [('truncate_vector', math.trunc),
                    ('nearest_vector', lambda x: math.copysign(math.floor(abs(x)+.5), x))]:
        out[name] = [(fn(x),fn(y)) for x,y in ground]
    for name,bias in [('floor_absolute_plane', 0), ('nearest_absolute_plane', .5)]:
        q = [(math.floor(x*sx+bias), math.floor(y*sy+bias)) for x,y in points]
        out[name] = [(b[0]-a[0],b[1]-a[1]) for a,b in zip(q,q[1:])]
    return out


def norm(v, model):
    x,y = sorted(map(abs,v), reverse=True)
    if model == 'hypot': return math.hypot(x,y)
    if model == 'max_plus_3_8_min': return x+3*y/8
    if model == 'max_plus_1_2_min': return x+y/2
    raise ValueError('Unknown norm')


def linear_octant(x, y):
    """Piecewise-linear atan approximation with exact axis/diagonal anchors."""
    ax,ay = abs(x),abs(y)
    if max(ax,ay) == 0: raise ValueError('Zero heading')
    a = 45*ay/ax if ax >= ay else 90-45*ax/ay
    if x < 0: a = 180-a
    if y < 0: a = -a
    return a % 360


def predictions(vectors):
    lengths = {}
    for n in NORM_MODELS:
        values = [norm(v,n) for v in vectors[1:-1]]
        for p,fn in ROUNDS.items():
            lengths[f'{n}/edge_{p}'] = sum(fn(v) for v in values)
            lengths[f'{n}/final_{p}'] = fn(math.fsum(values))
    if any(x == y == 0 for x,y in vectors):
        return lengths, {}, 'Zero vector has no heading'
    base = [math.degrees(math.atan2(y,x)) % 360 for x,y in vectors]
    headings = {'atan2':base, 'linear_octant':[linear_octant(x,y) for x,y in vectors]}
    for bins in (360,256):
        for p,bias in [('floor',0),('nearest',.5)]:
            headings[f'{p}_heading_{bins}'] = [math.floor(h*bins/360+bias)*360/bins for h in base]
    angles = {}
    for h,hs in headings.items():
        values = [abs((b-a+180) % 360-180) for a,b in zip(hs,hs[1:])]
        for p,fn in ROUNDS.items():
            angles[f'{h}/turn_{p}'] = sum(fn(v) for v in values)
            angles[f'{h}/final_{p}'] = fn(math.fsum(values))
    return lengths, angles, None
