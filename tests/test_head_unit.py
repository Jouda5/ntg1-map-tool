"""The head unit app: the destination entry of the navigation software (answers decoded in
tools/sh/navbox.py), questions served by forked copies of the box next to routes, and the
viewer's /unit endpoints. The stand-in box answers from a made-up gazetteer in the software's
formats (tests/planner_fakebox.py); no map data in the repository."""
from tests import support  # noqa: F401  (puts the repo root on sys.path)
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests.planner_fakebox import FakeBox, HERE, navbox
from tests.test_route_planner import wait_for
from viewer import planner as planner_module

FAKE = os.path.join(HERE, "planner_fakebox.py")


class Answers(unittest.TestCase):
    """The formats as the V19 software sends them (bytes made up in its layout)."""

    def test_spelling(self):
        self.assertEqual(navbox.read_spell(bytes.fromhex("01 4b 4f 00 01 42 43 48 00 00")),
                         {"unique": "KO", "letters": "BCH", "whole": False})
        self.assertEqual(navbox.read_spell(b"\x01AB\x00\x01\x00\x01"), {"unique": "AB", "letters": "", "whole": True})
        self.assertEqual(navbox.read_spell(b"\x01\x00\x01AB\xdc\x00\x00")["letters"], "ABÜ")   # Latin-1 letters

    def test_lists(self):
        data = bytes([0x60, 1]) + (2).to_bytes(4, "big") + b"\x01ALPHA\x00\x80\x01ALPHAVILLE\x00\x00"
        self.assertEqual(navbox.read_list(data), {"names": [{"name": "ALPHA", "place": True}, {"name": "ALPHAVILLE", "place": False}],
                                                  "more": True, "inside": True})
        self.assertEqual(navbox.read_list(bytes([0, 1, 0, 0, 0, 0])), {"names": [], "more": False, "inside": False})

    def test_counts_and_criteria(self):
        self.assertEqual(navbox.read_count(bytes.fromhex("00 00 07 6b 00")), {"count": 1899, "more": False})
        self.assertEqual(navbox.read_count(bytes.fromhex("00 00 00 64 01")), {"count": 100, "more": True})
        self.assertEqual(navbox.read_criteria(bytes.fromhex("00 00 00 02 00 04 01 00 00 05 01 00")), [4, 5])

    def test_a_position_as_two_numbers(self):
        # a house number's place comes as type 0x12: two signed 32-bit numbers, not text
        data = ((3).to_bytes(4, "big") + b"\x00\x03\x01\x01HLAVNI\x00"
                + b"\x00\x7c\x12" + (198087967).to_bytes(4, "big") + (-5).to_bytes(4, "big", signed=True)
                + b"\x01\x7e\x01\x011.00\x00")
        pairs, end = navbox.read_location(data)
        self.assertEqual(pairs, [(3, b"HLAVNI"), (124, b"198087967 -5"), (382, b"1.00")])
        self.assertEqual(end, len(data))

    def test_text_for_the_software(self):
        self.assertEqual(navbox.latin("Brünn"), "BRÜNN")             # kept: the disc spells German names so
        self.assertEqual(navbox.latin("Žďár"), "ZDÁR")               # Czech letters outside Latin-1 lose accents


class Entry(unittest.TestCase):
    """NavBox.entry on the stand-in's answers."""

    def setUp(self):
        self.box = FakeBox()

    def test_a_town_letter_by_letter(self):
        self.assertEqual([c["id"] for c in self.box.entry("criteria", [[1, "CZ"]])["criteria"]], [6, 2, 0x4FF, 0x500])
        self.assertEqual(self.box.entry("spell", [[1, "CZ"], [2, "br"]]), {"unique": "BR", "letters": "AN", "whole": False})
        self.assertEqual(self.box.entry("count", [[1, "CZ"], [2, ""]]), {"count": 4, "more": False})
        names = self.box.entry("list", [[1, "CZ"], [2, "BRN"]], limit=500)["names"]      # at most 20 an answer
        self.assertEqual([n["name"] for n in names], ["BRNIK", "BRNO", "PRAHA"])

    def test_a_house_number_and_a_name_without_a_place(self):
        found = self.box.entry("detail", [[1, "CZ"], [2, "BRNO"], [3, "HLAVNI"], [5, "4"]])
        self.assertEqual(found["pairs"], [[1, "CZECH REPUBLIC"], [2, "BRNO"], [3, "HLAVNI"], [5, "2..20"]])
        self.assertAlmostEqual(found["place"]["lat"], 49.1951, places=4)
        self.assertIsNone(self.box.entry("detail", [[1, "CZ"], [2, "BRNO"], [3, "HRBITOVNI"]])["place"])
        self.assertEqual(self.box.entry("detail", [[1, "CZ"], [2, "BRNO"], [3, "HLAVNI"], [5, "30"]]), {"pairs": [], "place": None})
        with self.assertRaises(ValueError):
            self.box.entry("guess", [])

    def test_an_address_as_a_place_to_route_to(self):
        found = dict(self.box.place({"entry": [[1, "CZ"], [2, "Brno"], [3, "Hlavní"], [5, "3"]]}))
        self.assertEqual(found[5], b"1..9")
        self.assertIn(124, found)
        with self.assertRaises(LookupError):
            self.box.place({"entry": [[1, "CZ"], [2, "BRNO"], [3, "HRBITOVNI"]]})


@unittest.skipIf(os.name == "nt", "the simulator's serve loop is POSIX only (select on pipes, fork)")
class Serve(unittest.TestCase):
    def test_questions_are_answered_beside_routes(self):
        directory = tempfile.mkdtemp()
        proc = subprocess.Popen([sys.executable, FAKE, directory], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.addCleanup(proc.wait, 10)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.stdin.close)
        proc.stdout.readline()
        requests = [{"id": n, "start": {"town": ["CZ", "BRNO"]}, "destination": {"town": ["CZ", "PRAHA"]}} for n in (1, 2, 3)]
        requests += [{"id": "q1", "ask": "spell", "entry": [[1, "CZ"], [2, "PR"]]},
                     {"id": "q2", "ask": "detail", "entry": [[1, "CZ"], [2, "NOWHERE"]]},
                     {"id": "q3", "ask": "nonsense", "entry": []},
                     {"id": "q4", "ask": "spell", "entry": [[1, "CZ"], [2, "STUCK"]]},
                     {"id": "q5", "ask": "spell", "entry": [[1, "CZ"], [2, "BRN"]]},
                     {"id": 4, "start": {"entry": [[1, "CZ"], [2, "BRNO"], [3, "HLAVNI"]]},
                      "destination": {"entry": [[1, "CZ"], [2, "PRAHA"], [3, "DLOUHA"], [5, "7"]]}}]
        proc.stdin.write("".join(json.dumps(q) + "\n" for q in requests).encode())
        proc.stdin.flush()

        def state(name):
            try:
                with open(os.path.join(directory, name + ".json")) as f:
                    found = json.load(f)
            except (OSError, ValueError):
                return None
            return found if found["state"] in ("done", "failed") else None
        self.assertEqual(wait_for(lambda: state("q1"))["answer"], {"unique": "PRAHA", "letters": "", "whole": True})
        self.assertEqual(wait_for(lambda: state("q2"))["answer"], {"pairs": [], "place": None})
        self.assertEqual(wait_for(lambda: state("q3"))["state"], "failed")
        self.assertIn("no answer", wait_for(lambda: state("q4"))["error"])
        q5 = wait_for(lambda: state("q5"))                  # answered, by a fresh copy or, if queued, "ask again"
        self.assertIn(q5["state"], ("done", "failed"))
        if q5["state"] == "failed":
            self.assertEqual(q5["error"], "ask again")
        proc.stdin.write(b'{"id": "q6", "ask": "spell", "entry": [[1, "CZ"], [2, "BRN"]]}\n')
        proc.stdin.flush()
        self.assertEqual(wait_for(lambda: state("q6"))["answer"], {"unique": "BRN", "letters": "IO", "whole": False})
        four = wait_for(lambda: state("4"))
        self.assertEqual(four["state"], "done")
        self.assertEqual(four["described"], [[[1, "CZECH REPUBLIC"], [2, "BRNO"], [3, "HLAVNI"]],
                                             [[1, "CZECH REPUBLIC"], [2, "PRAHA"], [3, "DLOUHA"], [5, "1..41"]]])


@unittest.skipIf(os.name == "nt", "the simulator's serve loop is POSIX only (select on pipes, fork)")
class PlannerEntry(unittest.TestCase):
    def setUp(self):
        self.planner = planner_module.Planner(jobs=2, command=[sys.executable, FAKE, "routes"])

    def tearDown(self):
        self.planner.stop()

    def test_questions_wait_for_the_box_and_then_are_answered(self):
        first = self.planner.entry(None, "/discs/new.iso", "spell", [[1, "CZ"], [2, "B"]])
        if first["state"] != "ready":
            self.assertEqual(first["state"], "starting")
            first = wait_for(lambda: (lambda a: a if a["state"] == "ready" else None)(
                self.planner.entry(None, "/discs/new.iso", "spell", [[1, "CZ"], [2, "B"]])))
        self.assertEqual(first["answer"], {"unique": "BR", "letters": "AN", "whole": False})
        self.assertEqual(os.listdir(self.planner.boxes["/discs/new.iso"].directory), [])     # answers are not kept
        with self.assertRaises(LookupError):
            self.planner.entry(None, "/discs/new.iso", "nonsense", [])

    def test_an_address_route_is_labelled_as_the_car_shows_it(self):
        plan = self.planner.ask({"entry": [[1, "CZ"], [2, "BRNO"], [3, "HLAVNI"]], "label": "BRNO, HLAVNI"},
                                {"lon": 14.43, "lat": 50.081}, [(None, "/discs/new.iso")])
        self.assertEqual((plan["start"], plan["destination"]), ("BRNO, HLAVNI", "50.08100, 14.43000"))
        self.assertEqual(plan["places"][0], {"entry": [[1, "CZ"], [2, "BRNO"], [3, "HLAVNI"]]})
        with self.assertRaises(ValueError):
            self.planner.ask({"label": "nowhere"}, "CZ/BRNO", [(None, "/discs/new.iso")])


try:
    import flask  # noqa: F401
except ImportError:
    flask = None


@unittest.skipIf(flask is None, "flask is not installed")
class Endpoints(unittest.TestCase):
    def setUp(self):
        import viewer.app as app_module
        self.app = app_module
        self.client = app_module.app.test_client()
        self.disc = type("D", (), {"path": "/discs/new.iso"})()
        app_module.PLANNER = planner_module.Planner(command=[sys.executable, FAKE, "routes"])
        self.patch = patch.object(app_module, "disc", lambda: self.disc)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.app.PLANNER.stop()
        self.app.PLANNER = None

    def entry(self, **body):
        return wait_for(lambda: (lambda r: r if r.status_code != 200 or r.get_json().get("state") == "ready" else None)(
            self.client.post("/api/unit/entry", json=body)))

    def test_the_page_and_a_destination_entry(self):
        page = self.client.get("/unit")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"unit.js", page.data)
        r = self.entry(ask="list", entry=[[1, "CZ"], [2, "B"]], limit=2)
        self.assertEqual([n["name"] for n in r.get_json()["answer"]["names"]], ["BRANKA", "BRNIK"])
        self.assertTrue(r.get_json()["answer"]["more"])
        r = self.client.post("/api/unit/entry", json={"ask": "drop tables", "entry": []})
        self.assertEqual(r.status_code, 400)

    def test_a_route_between_addresses(self):
        r = self.client.post("/api/unit/route", json={
            "start": {"entry": [[1, "CZ"], [2, "BRNO"], [3, "HLAVNI"], [5, "3"]], "label": "BRNO, HLAVNI 3"},
            "destination": {"lon": 14.43, "lat": 50.081}})
        self.assertEqual(r.status_code, 200, r.get_json())
        plan_id = r.get_json()["id"]
        s = wait_for(lambda: (lambda s: s if s["plans"][0]["results"][0]["state"] == "done" else None)(
            self.client.get("/api/planner").get_json()))
        self.assertEqual(s["plans"][0]["start"], "BRNO, HLAVNI 3")
        self.assertEqual(s["plans"][0]["id"], plan_id)
        self.assertEqual(self.client.post("/api/unit/route", json={"start": "CZ/BRNO"}).status_code, 400)

    def test_no_disc(self):
        with patch.object(self.app, "disc", lambda: None):
            self.assertEqual(self.client.post("/api/unit/entry", json={"ask": "spell", "entry": []}).status_code, 404)


if __name__ == "__main__":
    unittest.main()
