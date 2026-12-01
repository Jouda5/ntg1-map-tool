from tests import support  # noqa: F401  (puts the repo root on sys.path)
import unittest
from struct import unpack_from

from ntg1.quantity_codec import decode_base4,encode_base4_exact,MAX_QUANTITY
from ntg1.coarse_vector_writer import CoarseQuantities,encode_coarse_vector
from ntg1.detailed_vector_writer import GraphNode,GraphLink


class ExactQuantities(unittest.TestCase):
    def test_every_code_preserves_explicit_exponent(self):
        for code in range(32768):
            value=(code&4095)<<(2*(code>>12))
            self.assertEqual(decode_base4(code),value)
            self.assertEqual(encode_base4_exact(value,exponent=code>>12),code)

    def test_canonical_boundaries_and_aliases(self):
        for value,code in ((0,0),(1,1),(4095,4095),(4096,0x1400),
                           (16368,0x1ffc),(16384,0x2400),(MAX_QUANTITY,0x7fff)):
            self.assertEqual(encode_base4_exact(value),code)
        self.assertEqual(encode_base4_exact(16368,exponent=2),0x23ff)
        self.assertEqual(encode_base4_exact(0,exponent=7),0x7000)

    def test_inexact_and_invalid_quantities_refuse(self):
        for value in (-1,4097,MAX_QUANTITY+1,True,1.0,None):
            with self.assertRaises(Exception):encode_base4_exact(value)
        for exponent in (-1,8,True,1.0):
            with self.assertRaises(Exception):encode_base4_exact(16,exponent=exponent)
        with self.assertRaises(Exception):encode_base4_exact(1,exponent=1)


class CoarseVectors(unittest.TestCase):
    nodes=(GraphNode('a',1015800,5560030),GraphNode('b',1015821,5560044))
    links=(GraphLink('road','a','b','both',2),)

    def encode(self,**kwargs):
        return encode_coarse_vector(self.nodes,self.links,kwargs.pop('quantities',{'road':CoarseQuantities(4096,16368,1,2)}),
            runtime_id=47000,attribute_identity=7,**kwargs)

    def test_header_and_separate_numeric_words(self):
        result=self.encode();at=result.forward_offsets['road']
        self.assertEqual(unpack_from('>HHH',result.vector,at+2),(0x8000,0x9400,0x23ff))
        self.assertEqual(unpack_from('>HH',result.vector,52),(47000,47000))
        self.assertEqual((result.vector[57],result.vector[61]),(4,128))
        self.assertEqual(len(result.vector),120)

    def test_absent_second_and_dimension_four(self):
        result=self.encode(dimension=4,has_second=False,quantities={'road':CoarseQuantities(4096,None)})
        at=result.forward_offsets['road']
        self.assertEqual(unpack_from('>HH',result.vector,at+2),(0x8000,0x1400))
        self.assertEqual((result.vector[57],result.vector[61]),(0,0))

    def test_payload_growth_relocates_all_reciprocals(self):
        first=self.encode(has_second=False,quantities={'road':CoarseQuantities(1,None)})
        second=self.encode()
        self.assertEqual(second.node_offsets['b'],first.node_offsets['b']+2)
        self.assertEqual(unpack_from('>H',second.vector,second.forward_offsets['road'])[0]&16383,
                         second.node_offsets['b']//2)
        self.assertEqual(unpack_from('>H',second.vector,second.reverse_offsets['road'])[0]&16383,
                         second.forward_offsets['road']//2)

    def test_incomplete_or_inconsistent_inputs_refuse(self):
        for kwargs in ({'dimension':1},{'dimension':True},{'first_runtime_id':47001},
                       {'quantities':{}},{'quantities':{'road':CoarseQuantities(1,None)}},
                       {'has_second':False},{'has_second':False,'quantities':{'road':CoarseQuantities(1,None,None,0)}},
                       {'quantities':{'road':CoarseQuantities(4097,0)}}):
            with self.assertRaises(Exception):self.encode(**kwargs)


if __name__=='__main__':unittest.main()
