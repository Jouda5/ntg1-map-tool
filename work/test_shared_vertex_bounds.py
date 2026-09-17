import itertools
import math
import unittest
from shared_vertex_bounds import maximum_chain,shared_bounds,dual_lower,disjoint_intervals


class BoundTests(unittest.TestCase):
    def test_maximum_matches_exhaustive_corners(self):
        cells=[[(x+dx,y+dy) for dx,dy in itertools.product((-.5,.5),repeat=2)] for x,y in [(0,0),(4,6),(9,12),(11,19)]]
        maximum,choices=maximum_chain(cells)
        exhaustive=max(sum(math.dist(a,b) for a,b in zip(path,path[1:])) for path in itertools.product(*cells))
        self.assertAlmostEqual(maximum,exhaustive)
        path=[c[i] for c,i in zip(cells,choices)]
        self.assertAlmostEqual(maximum,sum(math.dist(a,b) for a,b in zip(path,path[1:])))

    def test_shared_vertex_upper_is_stricter_than_independent_edges(self):
        pts=[dict(x=x,y=y) for x,y in [(0,0),(0,10),(0,20)]]
        b=shared_bounds(pts)
        self.assertLess(b['upper'],b['independent_edge_bounds'][1]-.5)

    def test_dual_lower_encloses_dense_interior_samples(self):
        pts=[(0,0),(4,6),(5,13)];bound,unit=dual_lower(pts,.5,.5)
        self.assertTrue(all(math.hypot(*v)<=1 for v in unit))
        cells=[[(x+dx,y+dy) for dx,dy in itertools.product((-.5,-.2,0,.3,.5),repeat=2)] for x,y in pts]
        for p in itertools.product(*cells):
            self.assertLessEqual(bound,sum(math.dist(a,b) for a,b in zip(p,p[1:]))+1e-10)

    def test_reversal_and_zero_radius(self):
        pts=[dict(x=x,y=y) for x,y in [(378800,4825944),(378804,4825940),(378808,4825932)]]
        a,b=shared_bounds(pts),shared_bounds(pts[::-1])
        self.assertAlmostEqual(a['lower'],b['lower']);self.assertAlmostEqual(a['upper'],b['upper'])
        z=shared_bounds(pts,0)
        self.assertLessEqual(z['lower'],z['observed_length']);self.assertGreaterEqual(z['upper'],z['observed_length'])

    def test_variable_latitude_enclosure_and_malformed_input(self):
        pts=[dict(x=0,y=-1),dict(x=100,y=1),dict(x=100,y=100)]
        b=shared_bounds(pts)
        self.assertAlmostEqual(b['x_scale_interval'][1],111195/72000)
        self.assertLess(b['lower'],b['observed_length']);self.assertGreater(b['upper'],b['observed_length'])
        for p,r in [(pts,-1),([],1),([dict(x=0,y=11000000)]*2,.5)]:
            with self.assertRaises(ValueError):shared_bounds(p,r)

    def test_packing_policy_is_not_silently_assumed(self):
        result=disjoint_intervals({'lower':175.,'upper':184.1},185)
        self.assertEqual(result,{'floor':True,'nearest':True,'ceil':False})
        with self.assertRaises(ValueError):disjoint_intervals({'lower':0,'upper':1},32768)


if __name__=='__main__':unittest.main()
