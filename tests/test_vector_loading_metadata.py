from tests import support  # noqa: F401  (puts the repo root on sys.path)
import sys
from pathlib import Path
import unittest

from ntg1.detailed_vector_writer import GraphNode,GraphLink,encode_detailed_vector
from ntg1.core import InvalidError
from ntg1.vector_loading_metadata import derive_vector_loading_metadata


def frame(count, identity):
    encoded = encode_detailed_vector([GraphNode(str(i),1000+7*i,5000000+i%2) for i in range(count)],
        [GraphLink(str(i),str(i),str(i+1),'both',2) for i in range(count-1)],
        runtime_id=identity,attribute_identity=9)
    raw = bytearray(encoded.vector)
    raw[54:56]=(7).to_bytes(2,'big')
    return bytes(raw)


class LoadingMetadataTests(unittest.TestCase):
    def test_changed_frames_relocate_lengths_counts_and_ranges(self):
        frames=[frame(2,7),frame(4,8),frame(6,9)]
        meta=derive_vector_loading_metadata(b'TS01',frames,vector_offset=196,
            cutoff_ordinals=(0,1,1,3),subcutoff_ordinals=(0,1))
        self.assertEqual([len(raw) for raw in frames],[116,140,164])
        self.assertEqual((meta.vector_count,meta.runtime_base,meta.vector_span,meta.node_count,meta.link_count),(3,7,420,12,9))
        self.assertEqual(meta.cutoffs,(0,116,116,420))
        self.assertEqual(meta.subcutoffs,(0,116))
        self.assertEqual(meta.bounds,(1000,5000000,1035,5000001))
        self.assertEqual(meta.layer_row.suffix_words,(196,420,0,0,0,0))
        self.assertEqual(int.from_bytes(meta.base_record[8:12],'big'),116)
        self.assertEqual(int.from_bytes(meta.base_record[16:20],'big'),420)
        changed=derive_vector_loading_metadata(b'TS01',[frames[0],frame(8,8),frames[2]],vector_offset=380,
            cutoff_ordinals=(0,1,2,3),subcutoff_ordinals=(0,2))
        self.assertEqual((changed.vector_span,changed.node_count,changed.link_count),(468,16,13))
        self.assertEqual(changed.layer_row.suffix_words[:2],(380,468))

    def test_empty_region_is_explicitly_absent(self):
        meta=derive_vector_loading_metadata(b'EM00',[],vector_offset=196,
            cutoff_ordinals=(0,0,0,0),subcutoff_ordinals=(0,0))
        self.assertEqual((meta.vector_count,meta.vector_span,meta.vector_offset),(0,0,0xffffffff))
        self.assertEqual(meta.layer_row.count,0)
        self.assertEqual(meta.layer_row.suffix_words,(0,0,0,0,0,0))

    def test_refuse_id_gaps_and_repeated_base_mismatch(self):
        for frames in ([frame(2,7),frame(4,9)], [frame(2,8)]):
            with self.assertRaises(InvalidError):
                derive_vector_loading_metadata(b'TS01',frames,vector_offset=196,
                    cutoff_ordinals=(0,0,0,len(frames)),subcutoff_ordinals=(0,0))

    def test_refuse_partition_outside_frame_boundary_and_bad_frame(self):
        raw=frame(2,7)
        for frames,cutoffs,subcuts in (([raw],(0,2,2,2),(0,2)),
                ([raw[:-4]],(0,1,1,1),(0,1)),([raw],(0,0,0,1),(1,0))):
            with self.assertRaises(InvalidError):
                derive_vector_loading_metadata(b'TS01',frames,vector_offset=196,
                    cutoff_ordinals=cutoffs,subcutoff_ordinals=subcuts)


if __name__=='__main__':
    unittest.main()
