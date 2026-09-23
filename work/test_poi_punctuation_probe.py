import unittest

from poi_punctuation_probe import search_key
from poi_text_probe import UnknownSearchByte, render


class POIPunctuationTests(unittest.TestCase):
    def test_original_counterexample_and_control(self):
        self.assertEqual(search_key(b'ELTEN (AS)')[0], b'ELTEN AS')
        self.assertEqual(search_key(b'ELTEN (AS)', 'v31')[0], b'ELTEN (A')
        self.assertNotEqual(search_key(b'ELTEN (AS)', 'space_selected')[0], b'ELTEN AS')

    def test_spaces_are_not_collapsed_or_deleted(self):
        for raw, expected in [(b'CUP & CINO', b'CUP   CI'),
                              (b'K & K KNOBLAUCH & KONSORTEN', b'K   K KN'),
                              (b'RAMSAU/ZILLERTAL ARENA', b'RAMSAU Z')]:
            with self.subTest(raw=raw):
                self.assertEqual(search_key(raw)[0], expected)
                self.assertNotEqual(search_key(raw, 'delete_selected')[0], expected)
        self.assertNotEqual(search_key(b'CUP & CINO', 'collapse_spaces')[0], b'CUP   CI')

    def test_display_does_not_use_search_weights(self):
        raw = b'K & K (A)'
        self.assertEqual(render(raw)['text'], 'K & K (A)')
        self.assertEqual(search_key(raw)[0], b'K   K A)')

    def test_closing_parenthesis_is_not_identified_by_elten(self):
        # Both predictions match the source: this observation cannot choose one.
        self.assertEqual(search_key(b'ELTEN (AS)')[0],
                         search_key(b'ELTEN (AS)', 'delete_both_parentheses')[0])
        self.assertNotEqual(search_key(b'A(B)C')[0],
                            search_key(b'A(B)C', 'delete_both_parentheses')[0])

    def test_expansion_truncation_and_original_offsets(self):
        key, trace = search_key(b'(ABCDEF\xdcX')
        self.assertEqual(key, b'ABCDEFUE')
        self.assertEqual(trace[0]['emitted_hex'], '')
        self.assertEqual(trace[-1]['name_byte_index'], 7)
        self.assertEqual(trace[-1]['key_begin'], 6)
        self.assertEqual(trace[-1]['key_end'], 8)
        self.assertEqual(search_key(b'(ABCDEFG\xdc')[0], b'ABCDEFGU')

    def test_unknown_byte_coverage_uses_output_not_input_length(self):
        with self.assertRaises(UnknownSearchByte) as caught:
            search_key(b'((((ABCD\xdf')
        self.assertEqual((caught.exception.position, caught.exception.value), (8, 223))
        self.assertEqual(search_key(b'ABCDEFGH\xdf')[0], b'ABCDEFGH')

    def test_short_key_padding_and_literal_spaces(self):
        self.assertEqual(search_key(b'(')[0], bytes(8))
        self.assertEqual(search_key(b' &/')[0], b'   ' + bytes(5))

    def test_unsupported_mode_fails(self):
        with self.assertRaises(ValueError):
            search_key(b'ABC', 'guess_everything')


if __name__ == '__main__':
    unittest.main()
