import copy
import unittest
from quantity_observability_probe import audit


def pair(ds=(10,20,30,40), start=0, ambiguous=False):
    row=dict(member='synthetic',source=ds[0],target=ds[-1],descriptors=list(ds),
        points=[[i,0] for i in range(start,start+len(ds)+1)],prefix=[7,8192,5],
        angular_range=[10,11 if ambiguous else 10],weight=100,factor=181)
    reverse=copy.deepcopy(row)
    reverse.update(source=row['target'],target=row['source'],
                   descriptors=row['descriptors'][::-1],points=copy.deepcopy(row['points'][::-1]))
    reverse['prefix'][0]=4103  # Source-linked flags may legitimately differ.
    return [row,reverse]


class ObservabilityTests(unittest.TestCase):
    def test_reciprocal_is_one_equation(self):
        out=audit(pair())
        self.assertEqual(out['counts']['physical_paths'],1)
        self.assertEqual(out['counts']['distinct_interior_links'],2)
        self.assertEqual(out['counts']['distinct_turn_nodes'],3)
        self.assertEqual(out['additive_information']['length_real_nullity'],1)
        self.assertEqual(out['additive_information']['angular_nullity_if_all_intervals_fixed'],2)

    def test_shared_subpaths_prevent_disjoint_rank_claim(self):
        out=audit(pair()+pair((20,30,40,50),start=1))
        self.assertEqual(out['counts']['interior_links_shared_by_paths'],1)
        self.assertEqual(out['counts']['turn_nodes_shared_by_paths'],2)
        self.assertEqual(out['counts']['interior_boundary_overlap'],2)
        self.assertFalse(out['additive_information']['length_supports_disjoint'])
        self.assertNotIn('length_real_nullity',out['additive_information'])

    def test_ambiguous_total_is_not_exact_equation(self):
        out=audit(pair(ambiguous=True))
        self.assertEqual(out['additive_information']['angular_exact_equation_rank'],0)
        self.assertEqual(out['additive_information']['angular_nullity_if_all_intervals_fixed'],2)

    def test_inconsistent_or_missing_reciprocals_rejected(self):
        for change in ('cost','geometry','missing','duplicate'):
            rows=pair()
            if change=='cost':rows[1]['prefix'][1]+=1
            if change=='geometry':rows[1]['points'][1][1]=1
            if change=='missing':rows.pop()
            if change=='duplicate':rows.append(copy.deepcopy(rows[0]))
            with self.subTest(change=change),self.assertRaises(ValueError):audit(rows)

if __name__=='__main__':unittest.main()
