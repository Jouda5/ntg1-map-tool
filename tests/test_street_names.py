"""Adding street names to ZE-NAMEN (ntg1/street_names.py)."""
from __future__ import annotations

import struct
import unittest

from tests.support import require_iso

from ntg1 import street_names as sn


class RuleTests(unittest.TestCase):
    def test_disc_text(self):
        self.assertEqual(sn.disc_text("Avenue de l'Annonciade"), "ANNONCIADE, AVENUE DE L")
        self.assertEqual(sn.disc_text("Boulevard du Larvotto"), "LARVOTTO, BOULEVARD DU")
        self.assertEqual(sn.disc_text("Allée Lazare-Sauvaigo"), "LAZARE SAUVAIGO, ALLEE")

    def test_writable(self):
        # a Belgian way named "µ" (Dec 8) left an empty text that stopped the build
        self.assertEqual(sn.disc_text("µ"), "")
        self.assertFalse(sn.writable(sn.disc_text("µ")))
        self.assertTrue(sn.writable(sn.disc_text("Улица")))         # Cyrillic is romanized (latin.py)
        self.assertTrue(sn.writable(sn.disc_text("Ερμού")))         # and Greek
        self.assertFalse(sn.writable(sn.disc_text("რუსთაველი")))    # Georgian is not
        self.assertFalse(sn.writable("A" * 224))
        self.assertFalse(sn.writable("A\x02B"))
        self.assertTrue(sn.writable(sn.disc_text("Rue de l'Abbaye")))
        # characters V19's names never have (Serbia from OSM, Dec 12)
        self.assertEqual(sn.disc_text('Ulica "Kralja Petra"; 2'), "ULICA KRALJA PETRA 2")
        self.assertEqual(sn.disc_text("A=B (Novi Sad) & C/D"), "A B (NOVI SAD) & C/D")

    def test_match_key(self):
        self.assertEqual(sn.match_key("Rue de l'Abbaye"), sn.match_key("ABBAYE, RUE DE L"))
        # names of short words only have a key of their own, not one empty key for all
        self.assertEqual(sn.match_key("Au"), sn.match_key("AU"))
        self.assertEqual(len({sn.match_key(n) for n in ("Au", "Öd", "KO", "E 55", "W 6", "W 7")}), 6)
        # no letter the disc has: no key (Greece, Dec 22: all its streets were named "KO",
        # before latin.py had Greek)
        for name in ("რუსთაველი", "შ. რუსთაველი", "µ"):
            self.assertEqual(sn.match_key(name), "")
            self.assertFalse(sn.writable(sn.disc_text(name)))
        self.assertEqual(sn.match_key("Οδός 14"), sn.match_key("14, ODOS"))
        self.assertNotEqual(sn.match_key("Οδός 14"), sn.match_key("6, ODOS"))

    def test_greek(self):
        """OSM's Greek names as V19 writes them: the right-hand names are on the disc."""
        from ntg1.gdb_country import display_text
        for osm, disc in (
                ("Μπουμπουλίνας", "BOUMPOULINAS"), ("Αναπαύσεως", "ANAPAFSEOS"), ("Χαλκίδας", "CHALKIDAS"),
                ("Αγίας Παρασκευής", "AGIAS PARASKEVIS"), ("Κωνσταντινουπόλεως", "KONSTANTINOUPOLEOS"),
                ("25ης Μαρτίου", "25IS MARTIOU"), ("28ΗΣ ΟΚΤΩΒΡΙΟΥ", "28IS OKTOVRIOU"),
                ("Οδός Ερμού", "ERMOU"), ("Οδός 6", "6, ODOS"),
                ("Λεωφόρος Νίκης", "NIKIS, LEOFOROS"), ("Πλατεία Ηρώων", "IROON, PLATEIA"),
                # the surname first; an accent on the wrong letter
                ("Ελευθερίου Βενιζέλου", "VENIZELOU ELEFTHERIOU"), ("Πάυλου Μελά", "MELA PAVLOU"),
                ("Γ. Παπανδρέου", "PAPANDREOU G."), ("Μεγάλου Αλεξάνδρου", "MEGALOU ALEXANDROU"),
                ("Αγίου Γεωργίου", "AGIOU GEORGIOU"), ("Αγ. Γεωργίου", "AG. GEORGIOU")):
            self.assertEqual(sn.disc_text(osm), disc)
            self.assertEqual(sn.match_key(osm), sn.match_key(disc))
        # the map has the kind first
        self.assertEqual(display_text("Λεωφόρος Ελευθερίου Βενιζέλου"), "LEOFOROS VENIZELOU ELEFTHERIOU")
        self.assertEqual(display_text("Μπότσαρη"), "BOTSARI")
        # a diaeresis is no pair; the micro sign is no Greek; Greek kinds in Greek names only
        self.assertEqual(sn.disc_text("Ταϋγέτου"), "TAYGETOU")
        self.assertEqual(sn.disc_text("Μαΐου"), "MAIOU")
        self.assertEqual(sn.disc_text("Parko gatvė"), "PARKO GATVE")
        self.assertEqual(sn.disc_text("Georgiou Street"), "GEORGIOU STREET")

    def test_anchor_key(self):
        self.assertEqual(sn.anchor_key("ABBAYE, RUE DE L"), b"ABBAYE R")
        self.assertEqual(sn.anchor_key("1ER MAI"), bytes([0xE1]) + b"ER MAI\0")
        # names that V19 has in Denmark, Norway, Sweden and Finland, with the keys that it has for them
        self.assertEqual(sn.anchor_key("AGERSØVEJ"), b"AGERS\x5dVE")
        self.assertEqual(sn.anchor_key("ANLÆGSVEJ"), b"ANL\x5cGSVE")
        self.assertEqual(sn.anchor_key("ÄNGDALAVÄGEN"), b"AENGDALA")
        self.assertEqual(sn.anchor_key("ÅS"), b"\x5bS\0\0\0\0\0\0")

    def test_the_names_of_a_tile_stand_in_the_order_of_their_keys(self):
        from ntg1.street_search_writer import _weights
        names = ["ALLE", "ÄNGSVÄGEN", "ALUNSJØVEIEN", "ZOFFMANNSVEJ", "ÅBENRAA", "ÆBLEVEJ", "ØSTERGADE", "1 MAJ VEJ"]
        by_weight = sorted(names, key=lambda n: _weights(n.encode("latin-1")))
        self.assertEqual(by_weight, ["ÄNGSVÄGEN", "ALLE", "ALUNSJØVEIEN", "ZOFFMANNSVEJ", "ÅBENRAA", "ÆBLEVEJ", "ØSTERGADE", "1 MAJ VEJ"])
        self.assertEqual(by_weight, sorted(names, key=sn.anchor_key))

    def test_encode_text(self):
        tokens = [b"RUE", b"DE\x02", b"AB"] + [b""] * 247
        self.assertEqual(sn.encode_text(b"RUE DE\x02", tokens), bytes([6, 3, 1, 32, 7]))
        self.assertEqual(sn.encode_text(b"\xc9\x02", tokens), bytes([1, 0xC9, 2]))


class DiscTests(unittest.TestCase):
    def test_append_to_monaco(self):
        require_iso()
        from tests.support import disc
        from ntg1.names import NameDecoder
        d = disc()
        m = next(x for x in d.members if x.name == "ED722_MO00_1.xac")
        secs = {s.name: s for s in d.inspect(m).sections}
        ze = d.read(m.offset + secs["ZE-NAMEN"].offset + 20, secs["ZE-NAMEN"].size - 20)
        old = NameDecoder.decode_all(ze, secs["ZE-NAMEN"])
        tokens = sn.tokens_of(ze)
        for n in old:                                   # every disc name re-encodes
            enc = sn.encode_text(n["text"].encode("latin-1") + b"\x02", tokens)
            self.assertEqual(NameDecoder._decode_from(enc, tokens, 0), n["text"])
        for i in range(struct.unpack_from(">I", ze, 4)[0]):
            self.assertEqual(ze[80 + 12 * i:88 + 12 * i], sn.anchor_key(old[16 * i]["text"]))
        names = sorted((sn.disc_text("Rue Test %d" % i), 0, 1) for i in range(40))
        new, first = sn.append_names(ze, names)
        back = NameDecoder.decode_all(new, secs["ZE-NAMEN"])
        self.assertEqual(first, len(old))
        self.assertEqual([n["text"] for n in back[:first]], [n["text"] for n in old])
        self.assertEqual([n["text"] for n in back[first:]], [t for t, _, _ in names])
        self.assertEqual(struct.unpack_from(">I", new, 4)[0], (len(back) + 15) // 16)
        mmi = d.read(m.offset + secs["ZE-NAMEN-MMI"].offset + 20, secs["ZE-NAMEN-MMI"].size - 20)
        new_mmi = sn.append_mmi_entries(mmi, [b"\xc0\x00\xa0"] * 40)
        self.assertEqual(struct.unpack_from(">I", new_mmi, 4)[0], len(back))
        at_old, at_new = struct.unpack_from(">I", mmi, 16)[0] - 20, struct.unpack_from(">I", new_mmi, 16)[0] - 20
        self.assertEqual(new_mmi[at_new:], mmi[at_old:])


if __name__ == "__main__":
    unittest.main()
