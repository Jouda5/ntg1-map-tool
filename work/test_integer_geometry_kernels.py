import itertools
import math
import unittest
from fixed_scale_probe import integer_norm, quantize
from integer_geometry_kernels import predictions, vector_sets, linear_octant
from rounded_length_bounds import rounded_bounds, POLICIES
from joint_integer_geometry import solve, measure


class IntegerKernelTests(unittest.TestCase):
    def test_boundary_lengths_excluded_turns_included(self):
        lengths,angles,error=predictions([(0,100),(3,4),(0,-200)])
        self.assertIsNone(error)
        self.assertEqual(lengths['hypot/edge_nearest'],5)
        self.assertEqual(angles['nearest_heading_360/final_floor'],180)

    def test_heading_wrap_and_reversal(self):
        vs=[(-100,1),(-100,-1),(3,-4),(0,10)]
        a=predictions(vs);b=predictions([(-x,-y) for x,y in vs[::-1]])
        self.assertEqual(a,b)
        _,angles,_=predictions([(-100,1),(-100,-1),(-100,1)])
        self.assertEqual(angles['nearest_heading_360/turn_nearest'],4)

    def test_integer_norm_against_squared_half_boundaries(self):
        for x,y in itertools.product(range(-35,36),repeat=2):
            v=integer_norm(x,y);n=x*x+y*y
            self.assertLessEqual((max(0,v-.5))**2,n)
            self.assertGreater((v+.5)**2,n)
        self.assertEqual(integer_norm(3*10**12,4*10**12),5*10**12)

    def test_zero_heading_and_bad_coordinates(self):
        lengths,angles,error=predictions([(0,1),(0,0),(1,0)])
        self.assertEqual(lengths['hypot/edge_floor'],0)
        self.assertEqual(angles,{})
        self.assertIsNotNone(error)
        for pts in ([],[(0,0)]*3,[(0,float('nan'))]*4):
            with self.assertRaises(ValueError):vector_sets(pts)

    def test_octant_anchors_and_quantizer_ties(self):
        for x,y,a in [(1,0,0),(1,1,45),(0,1,90),(-1,1,135),(-1,0,180),(-1,-1,225),(0,-1,270),(1,-1,315)]:
            self.assertEqual(linear_octant(x,y),a)
        self.assertEqual(quantize(1.125,.25,'nearest'),1.25)
        self.assertEqual(quantize(1.125,.25,'floor'),1.)


class RoundedGeometryTests(unittest.TestCase):
    def test_subdivision_encloses_dense_shared_vertex_samples(self):
        p=[(100,4825944),(103,4825949),(107,4825953)]
        b=rounded_bounds(p,.5,2);c=rounded_bounds(p,.5,4)
        for policy in POLICIES:
            self.assertGreaterEqual(c[policy][0],b[policy][0])
            self.assertLessEqual(c[policy][1],b[policy][1])
        offsets=list(itertools.product((-.5,0,.5),repeat=2))
        from joint_integer_geometry import edge_vector
        for shifts in itertools.product(offsets,repeat=3):
            ps=[(x+dx,y+dy) for (x,y),(dx,dy) in zip(p,shifts)]
            ds=[math.hypot(*edge_vector(a,b)) for a,b in zip(ps,ps[1:])]
            for policy,fn in POLICIES.items():
                value=sum(fn(v) for v in ds)
                self.assertLessEqual(c[policy][0],value)
                self.assertGreaterEqual(c[policy][1],value)
        self.assertEqual(c,rounded_bounds(p[::-1],.5,4))

    def test_joint_search_matches_exhaustive_grid(self):
        p=[(0,0),(3,4),(6,4),(9,8)]
        cells=[[(x+dx,y+dy) for dx,dy in itertools.product((-.5,.5),repeat=2)] for x,y in p]
        outcomes=set()
        for ps in itertools.product(*cells):
            v=measure(ps,'nearest','nearest');outcomes.add((v['length'],v['angular']))
        for l,a in sorted(outcomes)[::max(1,len(outcomes)//12)]+[(3,720)]:
            r=solve(p,l,[a,a],grid=(-1,1))
            self.assertEqual(r['feasible_on_grid'],(l,a) in outcomes)
            if r['feasible_on_grid']:
                self.assertEqual(r['measurement']['length'],l)
                self.assertEqual(r['measurement']['angular'],a)

    def test_bounds_and_search_reject_malformed_inputs(self):
        with self.assertRaises(ValueError):rounded_bounds([(0,0),(1,2)],-.5)
        with self.assertRaises(ValueError):rounded_bounds([(0,0),(1,2)],.5,0)
        with self.assertRaises(ValueError):solve([(0,0)]*4,10,[20,10])


if __name__=='__main__':unittest.main()
