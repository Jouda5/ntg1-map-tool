import unittest
from poi_locality_probe import mmi_rows,inverse,membership


def fixture(words):
    b=bytearray(40);b[:2]=(2).to_bytes(2,'big');b[4:8]=len(words).to_bytes(4,'big');b[8:12]=(60).to_bytes(4,'big');b[12:16]=(3*len(words)).to_bytes(4,'big')
    return bytes(b)+b''.join(w.to_bytes(3,'big') for w in words)


class LocalityTests(unittest.TestCase):
    def setUp(self):
        self.rows=mmi_rows(fixture([0x640001,0x780002,0x3fffff]),3)['rows']
        self.names=[{'area':2},{'area':13},{'area':13}]

    def test_direct_parent_and_identity(self):
        self.assertTrue(membership(0,1,self.rows,self.names,'self_or_parent'))
        self.assertTrue(membership(0,0,self.rows,self.names,'self_or_parent'))
        self.assertFalse(membership(1,0,self.rows,self.names,'self_or_parent'))

    def test_direct_rule_does_not_silently_promote_transitivity(self):
        self.assertFalse(membership(0,2,self.rows,self.names,'self_or_parent'))
        self.assertTrue(membership(0,2,self.rows,self.names,'ancestors'))

    def test_area_equality_is_not_parent_relation(self):
        self.assertFalse(membership(0,1,self.rows,self.names,'shared_area'))
        self.assertTrue(membership(2,1,self.rows,self.names,'shared_area'))
        self.assertFalse(membership(2,1,self.rows,self.names,'self_or_parent'))

    def test_exact_inverse_preserves_metadata_and_terminal(self):
        self.assertEqual(inverse(self.rows),bytes.fromhex('6400017800023fffff'))
        self.assertIsNone(self.rows[2]['parent_id'])
        self.assertEqual(self.rows[2]['parent_value'],0x3ffff)

    def test_changed_parent_and_metadata_inverse(self):
        self.rows[0].update(metadata=17,parent_value=2)
        self.assertEqual(inverse(self.rows)[:3],bytes.fromhex('440002'))

    def test_rejects_count_size_and_bounds(self):
        b=fixture([0x3fffff])
        for bad,count in ((b,2),(b[:-1],1),(b[:12]+b'\0\0\0\x04'+b[16:],1),(b[:8]+b'\0\0\0\x13'+b[12:],1)):
            with self.assertRaises(ValueError):mmi_rows(bad,count)

    def test_out_of_range_link_is_not_silently_terminal(self):
        for word in (0xffff,0x10000,0x3fffe):
            with self.assertRaises(ValueError):mmi_rows(fixture([word]),1)

    def test_cycle_in_ancestry_is_rejected(self):
        rows=mmi_rows(fixture([1,0,0x3fffff]),3)['rows']
        with self.assertRaises(ValueError):membership(0,2,rows,self.names,'ancestors')

    def test_name_index_bounds(self):
        for a,b in ((-1,1),(3,1),(0,3)):
            with self.assertRaises(ValueError):membership(a,b,self.rows,self.names,'self_or_parent')


if __name__=='__main__':unittest.main()
