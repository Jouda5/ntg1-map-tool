import unittest

from poi_text_probe import UnknownSearchByte, render, search_key


class POITextTests(unittest.TestCase):
    def test_digits_are_weights_not_display_characters(self):
        for digit in range(10):
            raw = bytes([48+digit])
            self.assertEqual(search_key(raw)[0],bytes([224+digit])+bytes(7))
            self.assertEqual(render(raw)['text'],str(digit))

    def test_original_austrian_failure(self):
        self.assertEqual(search_key(b'P1 KATSCHBERGH\xd6HE')[0],bytes.fromhex('50e1204b41545343'))

    def test_four_observed_display_letters(self):
        self.assertEqual(render(bytes.fromhex('c4c5d6dc'))['text'],'ÄÅÖÜ')

    def test_letter_weights_are_not_display_transliteration(self):
        self.assertEqual(search_key(bytes.fromhex('c4c5d6dc'))[0],b'AE[OEUE\0')
        self.assertEqual(render(bytes.fromhex('c4c5d6dc'))['text'],'ÄÅÖÜ')

    def test_expand_before_truncation(self):
        self.assertEqual(search_key(b'1234567\xc4')[0],bytes(range(225,232))+b'A')
        self.assertEqual(search_key(b'ABCDEF\xdc')[0],b'ABCDEFUE')

    def test_zero_padding_and_empty_key(self):
        self.assertEqual(search_key(b'A')[0],b'A'+bytes(7))
        self.assertEqual(search_key(b".,'")[0],bytes(8))

    def test_punctuation_keeps_display_original(self):
        raw = b"L'AMI, ST.-JEAN"
        self.assertEqual(search_key(raw)[0],b'LAMI ST ')
        self.assertEqual(render(raw)['text'],raw.decode())

    def test_unknown_character_is_not_silently_latin1(self):
        r = render(b'A\xdfB')
        self.assertIsNone(r['text'])
        self.assertEqual(r['escaped_display'],'A<DF>B')
        self.assertEqual(r['unknown_bytes'],[{'position':1,'byte':223}])
        with self.assertRaises(UnknownSearchByte) as caught:
            search_key(b'A\xdfB')
        self.assertEqual(caught.exception.position,1)

    def test_unknown_outside_key_prefix_does_not_block_key(self):
        self.assertEqual(search_key(b'ABCDEFGH\xdf')[0],b'ABCDEFGH')
        self.assertIsNone(render(b'ABCDEFGH\xdf')['text'])

    def test_controls_and_del_remain_unknown(self):
        for value in [0,2,31,127,128,255]:
            with self.subTest(value=value):
                self.assertIsNone(render(bytes([value]))['text'])
                with self.assertRaises(UnknownSearchByte):
                    search_key(bytes([value]))

    def test_retained_parenthesis_counterexample(self):
        predicted,_ = search_key(b'ELTEN (AS)')
        self.assertEqual(predicted,b'ELTEN (A')
        self.assertNotEqual(predicted,b'ELTEN AS')


if __name__ == '__main__':
    unittest.main()
