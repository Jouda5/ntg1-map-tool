import unittest
from poi_fbb_probe import trie,encode_nodes,parse,encode


def region(body,city=160,category=None):
    raw=(b'FBBT'+category.to_bytes(2,'big') if category is not None else b'')
    raw+=b'FBB1'+city.to_bytes(2,'big')+len(body).to_bytes(2,'big')+body+b'FBBx'
    return raw+b'\0'*(-len(raw)%4)


class FBBTests(unittest.TestCase):
    def test_leaf_flags_and_anchor_values(self):
        nodes=trie(bytes.fromhex('414f42501043d17f'))
        self.assertEqual([n['value'] for n in nodes],[15,16,255])
        self.assertEqual(encode_nodes(nodes),bytes.fromhex('414f42501043d17f'))

    def test_child_base_is_after_first_control_not_extended_integer(self):
        raw=bytes.fromhex('41900142c3')
        nodes=trie(raw)
        self.assertEqual(nodes[0]['child_offset'],3)
        self.assertEqual(nodes[1]['prefix_hex'],'4142')
        for base in ('entry_start','encoded_end','body_start'):
            with self.assertRaises(ValueError):trie(raw,base)

    def test_changed_value_inverse(self):
        nodes=trie(bytes.fromhex('41d010'));nodes[0]['value']=255
        self.assertEqual(encode_nodes(nodes),bytes.fromhex('41d17f'))
        self.assertEqual(trie(encode_nodes(nodes))[0]['value'],255)

    def test_category_city_and_alignment_roundtrip(self):
        raw=region(bytes.fromhex('41d01a'),170,54);entries=parse(raw)
        self.assertEqual((entries[1]['category'],entries[1]['city_name_id']),(54,170))
        self.assertEqual(encode(entries),raw)

    def test_terminal_zero_is_preserved(self):
        self.assertEqual(trie(b'\0\xc0')[0]['prefix_hex'],'00')

    def test_reserved_bit_and_longer_integer_unsupported(self):
        for raw in (bytes.fromhex('41e0'),bytes.fromhex('41d08000')):
            with self.assertRaises(ValueError):trie(raw)

    def test_truncated_node_and_integer(self):
        for raw in (b'A',bytes.fromhex('41d0')):
            with self.assertRaises(ValueError):trie(raw)

    def test_overlap_and_unreachable_bytes(self):
        for raw in (bytes.fromhex('4102428043c0'),bytes.fromhex('41c042c0')):
            with self.assertRaises(ValueError):trie(raw)

    def test_envelope_bounds_and_missing_end(self):
        raw=region(b'A\xc0')
        for bad in (raw[:9],raw[:10],raw.replace(b'FBB1',b'FBB2'),raw[:6]+b'\xff\xff'+raw[8:]):
            with self.assertRaises(ValueError):parse(bad)

    def test_nonzero_or_extra_padding_rejected(self):
        raw=region(b'A\xc0')
        for bad in (raw[:-1]+b'\x01',raw+b'\0'*4):
            with self.assertRaises(ValueError):parse(bad)


if __name__=='__main__':unittest.main()
