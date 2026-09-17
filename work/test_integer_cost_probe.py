import unittest
from integer_cost_probe import angular_range
from junction_pair_probe import quantity


class IntegerCostTests(unittest.TestCase):
    def test_real_residuals_and_ambiguity(self):
        self.assertEqual(angular_range(185,11452,100,181),[186,186])
        self.assertEqual(angular_range(98,7722,100,181),[26,26])
        self.assertEqual(angular_range(0,0x4001,100,77),[4,6])
        self.assertIsNone(angular_range(100,1,100,181))

    def test_all_policies_against_direct_integer_enumeration(self):
        for word in [0,1,1000,0x1001,0x2cbc,0x4001]:
            cost=quantity(word);step=4**(word>>12)
            for length in [0,1,98,185,4095]:
                for factor in [1,2,77,181]:
                    for policy in ['floor','nearest','ceil']:
                        expected=[]
                        for a in range(257):
                            value=100*length+factor*a
                            valid=(cost<=value<cost+step) if policy=='floor' else (2*cost-step<=2*value<2*cost+step) if policy=='nearest' else (cost-step<value<=cost)
                            if valid:expected.append(a)
                        r=angular_range(length,word,100,factor,policy)
                        got=[] if r is None else list(range(max(0,r[0]),min(256,r[1])+1))
                        self.assertEqual(got,expected,(word,length,factor,policy))

    def test_bad_width_and_zero_factor_rejected(self):
        for args in [(4096,1,100,181),(0,32768,100,181),(1,1,100,0)]:
            with self.assertRaises(ValueError):angular_range(*args)


if __name__=='__main__':unittest.main()
