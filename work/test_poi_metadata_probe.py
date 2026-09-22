import unittest

from name_stream_probe import Unsupported, sha
from poi_metadata_probe import probe, read_field, search_prefix


def literal(value):
    return (b'\x03'+bytes([len(value)])+value if value else b'')+b'\x02'


def fixture(stream, metadata, anchors):
    dictionary = (b'Z\0'+bytes(8))*250
    do, so = 100, 2600
    mo, ao = so+len(stream), so+len(stream)+len(metadata)
    b = bytearray(ao+12*len(anchors))
    b[:16] = b'LOCAL POIS'.ljust(16,b' ')
    def put(at,value,width=4):
        b[at:at+width] = value.to_bytes(width,'big')
    put(16,len(b)-20);put(20,9,2);put(24,len(metadata)//2)
    for at,value in [(28,so),(32,len(stream)),(36,mo),(40,len(metadata)),(44,len(anchors)),(48,ao),(52,12*len(anchors)),(66,do),(70,len(dictionary))]:
        put(at,value)
    put(64,250,2)
    b[do:so] = dictionary
    b[so:mo] = stream
    b[mo:ao] = metadata
    for i,(key,offset) in enumerate(anchors):
        b[ao+12*i:ao+12*i+8] = key.ljust(8,b'\0')
        put(ao+12*i+8,offset)
    return {'section_hex':b.hex(),'section_sha256':sha(b),'section_size':len(b),
            'section':'LOCAL POIS','member':'synthetic','declared_names':len(metadata)//2,'section_iso_offset':1000}


class POIMetadataTests(unittest.TestCase):
    def test_prefix_and_whole_name_reuse(self):
        stream = literal(b'ALPHA')+literal(b'INE')+literal(b'B')
        r = probe(fixture(stream,bytes([0,0,0,3,0,7,0,0]),[(b'ALPHA',0)]))
        self.assertEqual(r['status'],'exact_byte_enumeration')
        self.assertEqual([x['fields'][0]['display'] for x in r['records']],['ALPHA','ALPINE','ALPINE','B'])
        self.assertEqual(r['reused_names'],1)
        self.assertEqual(r['records'][2]['start'],r['records'][2]['end'])

    def test_all_supported_bitmap_fields_in_order(self):
        values = [b'A',b'ZIP',b'CITY',b'STREET',b'12',b'PHONE',b'BRAND',b'$2=0']
        r = probe(fixture(b''.join(map(literal,values)),b'\xdf\0',[(b'A',0)]))
        self.assertEqual(r['status'],'exact_byte_enumeration')
        self.assertEqual([f['raw_hex'] for f in r['records'][0]['fields']],[v.hex() for v in values])
        self.assertEqual(r['records'][0]['fields'][-1]['role'],'opaque_bit7')

    def test_unknown_flag_source_address(self):
        r = probe(fixture(literal(b'A'),b'\x20\0',[(b'A',0)]))
        self.assertEqual(r['failure']['phase'],'metadata')
        self.assertEqual(r['failure']['source_iso_offset'],1000+r['metadata_offset'])
        self.assertEqual(r['complete_records'],0)

    def test_prefix_out_of_bounds_and_first_record(self):
        for metadata in [b'\0\1',b'\0\0\0\3']:
            r = probe(fixture(literal(b'A'),metadata,[(b'A',0)]))
            self.assertEqual(r['failure']['message'],'Prefix outside previous terminated name')

    def test_unresolved_non_ascii_preserves_bytes(self):
        r = probe(fixture(literal(b'B\xdcRO'),b'\0\0',[(b'BURO',0)]))
        self.assertEqual(r['status'],'exact_byte_enumeration')
        self.assertEqual(r['non_ascii_fields'],1)
        self.assertEqual(r['unresolved_character_anchors'],1)
        self.assertEqual(r['records'][0]['fields'][0]['display'],'B<DC>RO')

    def test_ascii_anchor_mismatch_rejects(self):
        r = probe(fixture(literal(b'ABC'),b'\0\0',[(b'XYZ',0)]))
        self.assertEqual(r['failure']['message'],'ASCII anchor key mismatch')

    def test_anchor_boundary_rejects(self):
        r = probe(fixture(literal(b'ABC'),b'\0\0',[(b'ABC',1)]))
        self.assertEqual(r['failure']['message'],'Anchor misses sixteenth record')

    def test_anchor_restart(self):
        streams = [literal(b'A')]*16+[literal(b'B')]
        r = probe(fixture(b''.join(streams),b'\0\0'*17,[(b'A',0),(b'B',sum(map(len,streams[:16])))]))
        self.assertEqual(r['status'],'exact_byte_enumeration')
        bad = probe(fixture(b''.join(streams),b'\0\0'*16+b'\0\1',[(b'A',0),(b'B',sum(map(len,streams[:16])))]))
        self.assertEqual(bad['failure']['message'],'Anchor record must reset prefix')

    def test_trailing_and_truncated_stream(self):
        r = probe(fixture(literal(b'A')+literal(b'B'),b'\0\0',[(b'A',0)]))
        self.assertEqual(r['failure']['message'],'Trailing bytes after declared records')
        for stream in [b'\1',b'\3',b'\3\4A',b'\4',b'\0',b'\5',b'\1\x10\2']:
            with self.subTest(stream=stream),self.assertRaises(Unsupported):
                read_field(stream,[b'Z']*250,0)

    def test_literal_byte_is_not_dictionary_code(self):
        self.assertEqual(read_field(b'\1A\2',[b'Z']*250,0)[0],b'A')

    def test_punctuation_key(self):
        self.assertEqual(search_prefix(b"DR. L'AMI-ABC"),b'DR LAMI ')


if __name__ == '__main__':
    unittest.main()
