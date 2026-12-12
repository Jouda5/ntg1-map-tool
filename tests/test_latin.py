"""OSM names in Latin letters (ntg1/latin.py)."""
from __future__ import annotations

import unittest

from tests import support  # noqa: F401  (puts the repo on sys.path)

from ntg1.latin import fold, style_for, to_latin
from ntg1.model_osm import normalize_name
from ntg1.street_names import disc_text, writable


class LatinTests(unittest.TestCase):
    def test_serbian_and_macedonian_cyrillic(self):
        self.assertEqual(to_latin("Кнеза Милоша"), "Kneza Miloša")
        self.assertEqual(fold("Кнеза Милоша"), "Kneza Milosa")
        self.assertEqual(fold("Љубе Ненадовића"), "Ljube Nenadovica")
        self.assertEqual(fold("Џорџа Вашингтона"), "Dzordza Vasingtona")
        self.assertEqual(fold("Ђорђа Станојевића"), "Djordja Stanojevica")
        self.assertEqual(fold("Ѓорче Петров"), "Gjorce Petrov")
        self.assertEqual(fold("ЃОРЧЕ ПЕТРОВ"), "GJORCE PETROV")

    def test_macedonian_as_v19_spells_it(self):
        self.assertEqual(fold("Александар Турунџиев", "mk"), "Aleksandar Turundzhiev")
        self.assertEqual(fold("Свети Прохор Пчињски", "mk"), "Sveti Prohor Pchinjski")
        self.assertEqual(fold("Вељко Влаховиќ", "mk"), "Veljko Vlahovikj")
        with style_for("MK03"):
            self.assertEqual(fold("Жеравна"), "Zheravna")
            self.assertEqual(normalize_name("Пчињски"), "PCHINJSKI")
            self.assertEqual(disc_text("Шар Планина"), "SHAR PLANINA")
        self.assertEqual(fold("Жеравна"), "Zeravna")           # Serbian outside
        with style_for("CS"):
            self.assertEqual(fold("Шар Планина"), "Sar Planina")

    def test_a_cyrillic_name_is_a_street_name_on_the_disc(self):
        text = disc_text("Булевар Партизански Одреди")
        self.assertEqual(text, "BULEVAR PARTIZANSKI ODREDI")
        self.assertTrue(writable(text))
        # and finds the same street as the Latin spelling (NAVTEQ's, OSM's name:sr-Latn)
        self.assertEqual(normalize_name("Кнеза Милоша"), normalize_name("KNEZA MILOSA"))

    def test_latin_letters_without_a_decomposition(self):
        self.assertEqual(fold("Đure Đakovića"), "Djure Djakovica")
        self.assertEqual(fold("Łódź"), "Lodz")
        self.assertEqual(fold("Søndergade"), "Sondergade")
        self.assertEqual(fold("Straße"), "Strasse")
        self.assertEqual(fold("Æbeløgade"), "AEbelogade")

    def test_unchanged_where_nfkd_did_it_already(self):
        for s in ("Náměstí Míru", "Rue de l'Abbaye", "Grand-Rue", "Avenue J.-F. Kennedy"):
            import unicodedata
            self.assertEqual(fold(s), unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode())


if __name__ == "__main__":
    unittest.main()
