"""Checks the added common unit-cell-origin control and source certificates."""
import itertools
import json
import unittest
from fractions import Fraction as F
from pathlib import Path
from axis_precision_probe import edge_vector
from precision_counterexamples_v28 import translated_unit_cell_edge


class CounterexampleTests(unittest.TestCase):
    def test_common_translation_cancels_in_differences(self):
        a,b=[1973649,7161301],[1973650,7161299]
        edge=translated_unit_cell_edge(a,b)
        allowed={(v[2],v[3]) for v in edge['vectors']}
        values=(-.5,0.,.5)
        for beta_x,beta_y,ax,ay,bx,by in itertools.product(values,repeat=6):
            p=[a[0]+beta_x+ax,a[1]+beta_y+ay]
            q=[b[0]+beta_x+bx,b[1]+beta_y+by]
            vector=tuple(map(int,edge_vector(p,q,'native_integer')))
            self.assertIn(vector,allowed)
        self.assertEqual(edge['rounded_y_interval'],[-3,-1])

    def test_fi2g_source_certificates_and_cell_origin(self):
        data=json.loads(Path('outputs/precision-counterexamples-v28.json').read_text())
        expected={234462:(265,410,261,360),239700:(778,142,134,140),285148:(667,225,241,324)}
        seen=set()
        for row in data['cases']:
            if row['member']!='ED722_FI2G_1.xac':continue
            length,angle,minimum,maximum=expected[row['source']];seen.add(row['source'])
            self.assertEqual(row['prefix'][2],length)
            self.assertEqual(row['angular_range'],[angle,angle])
            ordinary=row['xy_closed_half_cell_relaxation']['target_length_angular_values']
            shifted=row['common_cell_translation_control']['target_length_angular_values']
            self.assertEqual(ordinary,shifted)
            self.assertEqual((min(ordinary),max(ordinary)),(minimum,maximum))
            self.assertNotIn(angle,ordinary)
            self.assertTrue(all(not words for words in row['node_metadata']))
            self.assertTrue(all(len(words)==1 for words in row['interior_payloads']))
        self.assertEqual(seen,set(expected))

    def test_de3x_witness_reconstructs_source_cost(self):
        data=json.loads(Path('outputs/precision-counterexamples-v28.json').read_text())
        row=next(r for r in data['cases'] if r['member']=='ED722_DE3X_1.xac')
        self.assertEqual(row['witness_cost_reconstruction']['unpacked_cost'],15120)
        self.assertEqual(row['witness_cost_reconstruction']['reconstructed_cost_word'],7876)
        x=row['axis_trials'][0]['closed_half_cell_relaxation']
        self.assertEqual(x['target_length_angular_values'],[26,28,29,30,31,32,33,34])
        self.assertFalse(x['feasible_in_relaxation'])

if __name__=='__main__':unittest.main()
