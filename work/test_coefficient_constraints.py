import itertools
import math
import unittest
from fractions import Fraction
from coefficient_constraints import solve,quantities,nearest_component,intersect


def exhaustive(points,length,angular):
    ds={abs(b[0]-a[0]) for a,b in zip(points,points[1:])}-{0}
    events={Fraction(0),Fraction(2)}
    for d in ds:
        events.update(Fraction(2*k+1,2*d) for k in range(2*d))
    events=sorted(events);out=[]
    for low,high in zip(events,events[1:]):
        l,a=quantities(points,(low+high)/2)
        if l==length and a is not None and angular[0]<=a<=angular[1]:
            if out and out[-1][1]==low:out[-1]=(out[-1][0],high)
            else:out.append((low,high))
    return out


class CoefficientTests(unittest.TestCase):
    def test_target_constraints_match_full_breakpoint_enumeration(self):
        paths=[[(0,0),(2,1),(5,4),(4,7),(6,9)],[(0,0),(1,1),(2,2),(3,3),(4,4)],
               [(4,4),(4,1),(4,-3),(4,-5)]]
        for points in paths:
            for length in range(0,18):
                for angular in ([0,720],[20,80],[180,180]):
                    self.assertEqual(solve(points,length,angular)['joint_intervals'],exhaustive(points,length,angular))

    def test_half_ties_are_included_on_the_correct_side(self):
        self.assertEqual(nearest_component(4,Fraction(9,8)),5)
        self.assertEqual(nearest_component(-4,Fraction(9,8)),5)
        self.assertEqual(nearest_component(4,Fraction(9,8)-Fraction(1,10**15)),4)

    def test_reversal_and_translated_integer_coordinates(self):
        p=[(0,0),(3,5),(7,12),(11,15),(15,22)]
        value=solve(p,16,[0,720])
        self.assertEqual(value,solve(p[::-1],16,[0,720]))
        self.assertEqual(value,solve([(x+500,y-900) for x,y in p],16,[0,720]))

    def test_unreachable_lengths_and_zero_headings_remain_explicit(self):
        p=[(0,0),(0,2),(0,5),(0,9)]
        self.assertIsNone(solve(p,4,[0,720])['length_interval'])
        self.assertEqual(solve(p,3,[0,0])['joint_intervals'],[(Fraction(0),Fraction(2))])
        p=[(0,0),(0,0),(0,5),(0,9)]
        self.assertFalse(solve(p,5,[0,720])['joint_intervals'])

    def test_simultaneous_component_jump_cannot_invent_missing_length(self):
        p=[(0,0),(0,8),(-7,28),(-8,30),(-10,30),(-20,27)]
        self.assertEqual(quantities(p,Fraction(3,2)-Fraction(1,1000000))[0],27)
        self.assertEqual(quantities(p,Fraction(3,2))[0],29)
        self.assertIsNone(solve(p,28,[0,720])['length_interval'])

    def test_union_intersection_preserves_gaps(self):
        a=[(Fraction(0),Fraction(1,2)),(Fraction(1),Fraction(3,2))]
        b=[(Fraction(1,4),Fraction(5,4))]
        self.assertEqual(intersect(a,b),[(Fraction(1,4),Fraction(1,2)),(Fraction(1),Fraction(5,4))])
        self.assertEqual(intersect(a,[(Fraction(1,2),Fraction(1))]),[])

    def test_reject_bad_integer_inputs(self):
        for p,l,a in [([],3,[0,9]),([(0.,0)]*4,0,[0,9]),([(0,0)]*4,-1,[0,9]),([(0,0)]*4,0,[9,0])]:
            with self.assertRaises(ValueError):solve(p,l,a)


if __name__=='__main__':unittest.main()
