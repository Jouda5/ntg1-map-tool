"""Polish street names: OSM's and the disc's spelling (ntg1/polish.py)."""
from __future__ import annotations

import unittest

from tests import support  # noqa: F401  (puts the repo on sys.path)

from ntg1.latin import style_for
from ntg1.model_osm import normalize_name
from ntg1.street_names import disc_text, writable

# as OSM writes a name, as the disc (V19) does
STREETS = [("Polna", "POLNA, ULICA"), ("Adama Mickiewicza", "ADAMA MICKIEWICZA, ULICA"), ("1 Maja", "1 MAJA, ULICA"),
           ("3 Maja", "3 MAJA, ULICA"), ("Aleja Jana Pawła II", "JANA PAWLA II, ALEJA"), ("Jana Pawła II", "JANA PAWLA II, ULICA"),
           ("Aleje Jerozolimskie", "JEROZOLIMSKIE, ALEJE"), ("Plac Wolności", "WOLNOSCI, PLAC"), ("Rondo Solidarności", "SOLIDARNOSCI, RONDO"),
           ("Osiedle Słoneczne", "SLONECZNE, OSIEDLE"), ("Rynek", "RYNEK, ULICA"), ("Rynek Główny", "GLOWNY, RYNEK"),
           ("Generała Józefa Bema", "GEN. JOZEFA BEMA, ULICA"), ("Księdza Jerzego Popiełuszki", "KS. JERZEGO POPIELUSZKI, ULICA"),
           ("Świętego Jana", "SW. JANA, ULICA"), ("Plac Marszałka Józefa Piłsudskiego", "MARSZ. JOZEFA PILSUDSKIEGO, PLAC"),
           ("Marii Skłodowskiej-Curie", "MARII SKLODOWSKIEJ-CURIE, ULICA"), ("Bitwy Warszawskiej 1920 roku", "BITWY WARSZAWSKIEJ 1920 R., ULICA"),
           ("Aleja „Solidarności”", "SOLIDARNOSCI, ALEJA"), ("Droga Krzyżowa", "DROGA KRZYZOWA, ULICA"),
           ("Autostrada Bursztynowa", "AUTOSTRADA BURSZTYNOWA"), ("Nabrzeże Kutrowe", "NABRZEZE KUTROWE"), ("PCK", "PCK, ULICA"),
           ("Doktor Ireny Białówny", "DR. IRENY BIALOWNY, ULICA"), ("Zaułek Rogoziński", "ZAULEK ROGOZINSKI, ULICA")]


class PolishTests(unittest.TestCase):
    def test_osm_and_the_disc_have_one_key(self):
        for code in ("PL", "PL2T"):                 # a country, a tile
            with style_for(code):
                for osm, disc in STREETS:
                    self.assertEqual(disc_text(osm), disc)
                    self.assertEqual(disc_text(disc), disc)
                    self.assertEqual(normalize_name(osm), normalize_name(disc), osm)
                    self.assertTrue(writable(disc), disc)
                self.assertEqual(len({normalize_name(osm) for osm, _ in STREETS}), len(STREETS))

    def test_the_same_street_written_in_another_way(self):
        with style_for("PL"):
            for a, b in (("Józefa Bema", "GEN. JOZEFA BEMA, ULICA"), ("Generała Andersa", "ANDERSA, ULICA"),
                         ("ul. Kościuszki", "Kościuszki"), ("al. Niepodległości", "NIEPODLEGLOSCI, ALEJA"),
                         ("Świętego Ducha", "DUCHA SWIETEGO, ULICA"), ("Szosa Bydgoska", "SZOSA BYDGOSKA, ULICA"),
                         ("Trakt Lubelski", "LUBELSKI, TRAKT"), ("Księcia Józefa Poniatowskiego", "KS. JOZEFA PONIATOWSKIEGO, ULICA"),
                         ("Aleje Solidarności", "SOLIDARNOSCI, ALEJA"), ("Osiedle 2 Pułku Lotniczego", "II PULKU LOTNICZEGO, OSIEDLE"),
                         ("28 Lipca 1943", "28 LIPCA 1943 R., ULICA"), ("Zaułek Rogoziński", "ROGOZINSKI, ZAULEK"),
                         ("Prymasa Stefana Wyszyńskiego", "KARD. STEFANA WYSZYNSKIEGO, ULICA"), ("Ojca Pio", "O. PIO, ULICA"),
                         ("Ojca Józefa Bocheńskiego", "JOZEFA BOCHENSKIEGO, ULICA"), ("Bulwary Wiślane", "WISLANE, BULWAR"),
                         ("Aleja Prezydenta Lecha Kaczyńskiego", "PREZ. LECHA KACZYNSKIEGO, ALEJA"),
                         ("Bohaterów Porytowego Wzgórza", "BOH. PORYTOWEGO WZGORZA, ULICA")):
                self.assertEqual(normalize_name(a), normalize_name(b), a)
            for a, b in (("Plac Wolności", "Wolności"), ("Świętego Jana", "Jana"), ("Prymasa Tysiąclecia", "Aleja Tysiąclecia"),
                         ("Księdza Romana Biskupa", "Romana"), ("Osiedle Leśne", "Leśna"), ("Jana Pawła II", "Jana Pawła I"),
                         ("Prymasa Tysiąclecia", "Tysiąclecia"), ("Ojca Pio", "Pio"), ("R. Traugutta", "Traugutta"),
                         ("Prymasa 1000-lecia", "1000-lecia"), ("R. Traugutta 1863", "Traugutta 1863")):
                self.assertNotEqual(normalize_name(a), normalize_name(b), a)
            self.assertEqual(disc_text("Księdza Romana Biskupa"), "KS. ROMANA BISKUPA, ULICA")
            self.assertEqual(disc_text("Księdza Biskupa Adriana Włodarskiego"), "BP. ADRIANA WLODARSKIEGO, ULICA")

    def test_what_the_disc_does_not_write(self):
        with style_for("PL"):
            for name, text in (("Jana Pawła II, Boczna", "JANA PAWLA II BOCZNA, ULICA"), ("Armii Krajowej - boczna", "ARMII KRAJOWEJ BOCZNA, ULICA"),
                               ("Polna; Leśna", "POLNA LESNA, ULICA"), ("Rynek", "RYNEK, ULICA"), ("", ""), ("„”", "")):
                self.assertEqual(disc_text(name), text)
                self.assertEqual(writable(disc_text(name)), bool(text))

    def test_a_change_of_the_rules_makes_the_cached_results_stale(self):
        from ntg1.osm_country import STAGE_MODULES
        self.assertLessEqual({"latin", "lithuanian", "polish", "street_names"}, set(STAGE_MODULES))

    def test_no_other_country(self):
        for code in ("", "CZ", "DE"):
            with style_for(code):
                self.assertEqual(disc_text("Polna"), "POLNA")
                self.assertEqual(normalize_name("1 Maja"), normalize_name("3 Maja"))


if __name__ == "__main__":
    unittest.main()
