import unittest

from poi_prefix_coverage import analyze_anchor, predict, summarize


class POIPrefixCoverageTests(unittest.TestCase):
    def test_source_terminal_closing_examples_and_remaining_ambiguity(self):
        for raw, expected in [(b'B7 (AS)', bytes.fromhex('42e7204153000000')),
                              (b'AOL (UK)', b'AOL UK\0\0')]:
            for policy in ('closing_delete', 'closing_terminal_delete'):
                self.assertEqual(bytes.fromhex(predict(raw, policy)[0]['key_hex']), expected)
            for policy in ('v32', 'closing_space'):
                self.assertNotEqual(bytes.fromhex(predict(raw, policy)[0]['key_hex']), expected)
        self.assertNotEqual(predict(b'A(B)C', 'closing_delete')[0],
                            predict(b'A(B)C', 'closing_terminal_delete')[0])

    def test_closing_parenthesis_can_discriminate_before_padding(self):
        raw = b'A(B)'
        self.assertEqual(bytes.fromhex(predict(raw)[0]['key_hex']), b'AB)' + bytes(5))
        self.assertEqual(bytes.fromhex(predict(raw, 'closing_delete')[0]['key_hex']), b'AB' + bytes(6))
        self.assertEqual(bytes.fromhex(predict(raw, 'closing_space')[0]['key_hex']), b'AB ' + bytes(5))

    def test_closing_beyond_key_is_not_coverage(self):
        anchor = {'name_hex': b'ELTEN (AS)'.hex(), 'key_hex': b'ELTEN AS'.hex()}
        row = analyze_anchor(anchor)
        self.assertEqual(row['all_target_positions'][-1]['context'], 'closing')
        for policy in ('v32', 'closing_delete', 'closing_space'):
            self.assertEqual(row['predictions'][policy]['status'], 'exact')
            self.assertNotIn('closing', [x['context'] for x in row['observations'][policy]])

    def test_opening_context_uses_original_previous_byte(self):
        for raw, context in [(b'(ABC)', 'opening_start'), (b'A(B)', 'opening_other'),
                             (b'A (B)', 'opening_after_space'), (b'A.(B)', 'opening_other')]:
            with self.subTest(raw=raw):
                self.assertEqual(predict(raw)[1][0]['context'], context)
                self.assertEqual(predict(raw)[0] == predict(raw, 'opening_after_space')[0],
                                 context == 'opening_after_space')

    def test_expansion_changes_which_punctuation_is_observable(self):
        _, observations = predict(b'ABCDEF\xdc)')
        self.assertEqual(observations, [])
        _, observations = predict(b'((((AB/)')
        self.assertEqual([v['output_position'] for v in observations], [0, 0, 0, 0, 2, 3])

    def test_slash_controls_preserve_neighbor_spaces(self):
        raw = b'A /B'
        self.assertEqual(bytes.fromhex(predict(raw)[0]['key_hex']), b'A  B' + bytes(4))
        self.assertEqual(bytes.fromhex(predict(raw, 'slash_delete')[0]['key_hex']), b'A B' + bytes(5))
        self.assertEqual(bytes.fromhex(predict(raw, 'slash_identity')[0]['key_hex']), b'A /B' + bytes(4))

    def test_unknown_prefix_is_not_positive_rule_evidence(self):
        anchor = {'name_hex': b'A/\xdf'.hex(), 'key_hex': b'A SS'.ljust(8, b'\0').hex()}
        anchor['prefix_study'] = analyze_anchor(anchor)
        result = summarize([anchor])
        self.assertEqual(result['policy_counts']['v32'], {'unknown_input_byte': 1})
        self.assertEqual(result['coverage']['v32']['traversed'], {'slash': 1})
        self.assertEqual(result['coverage']['v32']['exact'], {})
        self.assertEqual(predict(b'ABCDEFGH\xdf')[0]['key_hex'], b'ABCDEFGH'.hex())

    def test_invalid_policy_fails(self):
        with self.assertRaises(ValueError):
            predict(b'A', 'all_punctuation_deleted')


if __name__ == '__main__':
    unittest.main()
