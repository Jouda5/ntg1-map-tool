import itertools
import math
import unittest
from heading_arithmetic_probe import estimates, phase_envelope, turn_sum
from junction_pair_probe import pair_factor, quantity


class PairTests(unittest.TestCase):
    aux = [77,77,77,96,181,181,181,181]

    def test_real_four_incidence_de1w(self):
        # Physical addresses at node 110214; the side-minimum field is 2, but
        # min-side capping would miss the later category-4 contribution.
        rows = [dict(descriptor=d,local_descriptor=p,attribute=a) for d,p,a in
                [(110196,110218,0x270110a2),(110694,110220,0x220110a3),
                 (110222,110222,0x270110a2),(110236,110236,0x010110a4)]]
        for perm in itertools.permutations(rows):
            self.assertEqual(pair_factor(77,110196,110222,perm,self.aux),96)

    def test_real_sweden_false_correction(self):
        rows = [dict(descriptor=d,local_descriptor=p,attribute=a) for d,p,a in
                [(24012,24068,0x24091080),(24070,24070,0x24091080),(24930,24106,0x210110a4)]]
        self.assertEqual(pair_factor(77,24012,24070,rows,self.aux),77)

    def test_rejects_ambiguous_or_missing_context(self):
        rows = [dict(descriptor=1,local_descriptor=10,attribute=2),dict(descriptor=2,local_descriptor=20,attribute=2)]
        for bad in [rows+rows[:1],rows[:1],[dict(rows[0],attribute=-1),rows[1]]]:
            with self.assertRaises(ValueError):
                pair_factor(77,1,2,bad,self.aux)
        with self.assertRaises(ValueError):
            quantity(0x8000)


class HeadingTests(unittest.TestCase):
    table = {'primaryValues':[2]*512,'auxiliaryValues':[3]*8}

    def test_boundary_lengths_and_circular_turn(self):
        pts = [dict(x=x,y=y) for x,y in [(-72000,0),(0,0),(72000,0),(72000,111111)]]
        v = estimates(pts,[0]*3,self.table)['baseline']
        self.assertAlmostEqual(v['length'],111195)
        self.assertAlmostEqual(v['turn_sum'],90)
        self.assertAlmostEqual(v['cost'],222660)
        self.assertEqual(turn_sum([359,1,359]),4)

    def test_reversal_preserves_fixed_models(self):
        pts = [dict(x=x,y=y) for x,y in [(378797,4825950),(378800,4825944),(378804,4825940),(378808,4825932),(378811,4825927)]]
        a,b = estimates(pts,[0]*4,self.table),estimates(pts[::-1],[0]*4,self.table)
        for label in a:
            if 'unsupported' not in a[label]:
                self.assertAlmostEqual(a[label]['cost'],b[label]['cost'],places=7,msg=label)

    def test_phase_enumeration_covers_dense_independent_sweep(self):
        headings = [2.3,31.7,350.2,8.9,183.1]
        for bins in [32,64,128,256,360]:
            possible = phase_envelope(headings,bins); step=360/bins
            for i in range(2000):
                phase=(i+.371)/2000*step
                rounded=[math.floor((h-phase)/step)*step for h in headings]
                value=turn_sum(rounded)
                self.assertTrue(any(abs(value-v)<1e-8 for v in possible))

    def test_phase_bounds_do_not_depend_on_heading_origin_or_reversal(self):
        h=[7.1,80.2,74.4,359.1,18.7]
        for bins in [32,128,256,360]:
            self.assertEqual(phase_envelope(h,bins),phase_envelope([v+33.137 for v in h],bins))
            self.assertEqual(phase_envelope(h,bins),phase_envelope([(v+180)%360 for v in h[::-1]],bins))

    def test_zero_heading_is_reported_not_assigned(self):
        pts=[dict(x=x,y=y) for x,y in [(0,9000000),(1,9000000),(2,9000000),(3,9000000)]]
        v=estimates(pts,[0]*3,self.table)
        self.assertIn('unsupported',v['nearest_vector_metres'])
        with self.assertRaises(ValueError):
            estimates([pts[0]]+pts[:3],[0]*3,self.table)


if __name__ == '__main__':
    unittest.main()
