import unittest
from reference_full_paths import group_paths, compact_values


class GroupTests(unittest.TestCase):
    def fixture(self, commands):
        return {'commands': commands, 'index': [{'descriptorByteOffset': 100, 'deltas': [0]*16}]}

    def test_two_suffix_groups_reset_delta_origin(self):
        commands = [{'opcode': 0, 'absoluteWord': 0xc032}, {'opcode': 0x42}, {'opcode': 0x80}, {'opcode': 0x83}]
        descriptor, groups = list(group_paths(self.fixture(commands)))[0]
        self.assertEqual(descriptor, 100)
        self.assertEqual(compact_values(groups[1]), [2])
        self.assertEqual(compact_values(groups[2]), [0, 3])

    def test_group_inversion_and_resumed_literal_rejected(self):
        for tail in [[{'opcode': 0x82}, {'opcode': 0x41}],
                     [{'opcode': 0x82}, {'opcode': 0, 'absoluteWord': 0x8032}]]:
            with self.assertRaises(ValueError):
                list(group_paths(self.fixture([{'opcode': 0, 'absoluteWord': 0xc032}]+tail)))

    def test_initial_start_and_noninitial_zero_required(self):
        with self.assertRaises(ValueError):
            list(group_paths(self.fixture([{'opcode': 0, 'absoluteWord': 0x8032}])))
        with self.assertRaises(ValueError):
            compact_values([{'opcode': 0x82}, {'opcode': 0x80}])


if __name__ == '__main__':
    unittest.main()
