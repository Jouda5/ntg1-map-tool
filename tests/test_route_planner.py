"""The viewer's route planner: navbox.py --serve with a stand-in box (no firmware), the
planner that runs it, and the viewer's endpoints."""
from tests import support  # noqa: F401  (puts the repo root on sys.path)
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from tests.planner_fakebox import FakeBox, HERE, navbox
from viewer import planner as planner_module

FAKE = os.path.join(HERE, "planner_fakebox.py")


def wait_for(check, seconds=20.0):
    end = time.time() + seconds
    while time.time() < end:
        value = check()
        if value:
            return value
        time.sleep(0.05)
    raise AssertionError("timed out")


class Places(unittest.TestCase):
    def test_towns_and_points(self):
        self.assertEqual(navbox.place("cz/brno"), {"town": ["CZ", "BRNO"]})
        self.assertEqual(navbox.place(" CZ / Ceske Budejovice "), {"town": ["CZ", "CESKE BUDEJOVICE"]})
        self.assertEqual(navbox.place("50.0810, 14.4300"), {"lon": 14.43, "lat": 50.081})
        self.assertEqual(navbox.place("50.0810 N 14.4300 E"), {"lon": 14.43, "lat": 50.081})
        self.assertEqual(navbox.place("14.43 E 50.081 N"), {"lon": 14.43, "lat": 50.081})
        self.assertEqual(navbox.place("33.9 S, 18.4 E"), {"lon": 18.4, "lat": -33.9})
        for bad in ("BRNO", "", "95, 10", "CZ/"):
            with self.assertRaises(ValueError):
                navbox.place(bad)

    def test_positions(self):
        # the software's own description of a town (V19): 124 = "lon lat" in 360/2^32 degrees
        lon, lat = navbox.lonlat(b"198087967 586947653")                   # BRNO on V19
        self.assertAlmostEqual(lon, 16.603542, places=5)
        self.assertAlmostEqual(lat, 49.197384, places=5)
        self.assertEqual(navbox.position(lon, lat), (124, "198087967 586947653"))


@unittest.skipIf(os.name == "nt", "the simulator's serve loop is POSIX only (select on pipes, fork)")
class Serve(unittest.TestCase):
    """The real serve loop (one forked copy per request) around the stand-in box."""

    def run_serve(self, requests):
        """The stand-in box served by a separate process, as the viewer runs it; stdin stays open
        until every request is finished (closing it stops the copies still working)."""
        directory = tempfile.mkdtemp()
        proc = subprocess.Popen([sys.executable, FAKE, directory], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.addCleanup(proc.wait, 10)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.stdin.close)
        said = proc.stdout.readline().decode()
        proc.stdin.write("".join(json.dumps(q) + "\n" for q in requests).encode())
        proc.stdin.flush()
        return directory, said

    def result(self, directory, name):
        return wait_for(lambda: self._done(directory, name))

    @staticmethod
    def _done(directory, name):
        try:
            with open(os.path.join(directory, name + ".json")) as f:
                state = json.load(f)
        except (OSError, ValueError):
            return None
        return state if state["state"] in ("done", "failed") else None

    def test_routes_are_calculated_in_copies_of_the_box(self):
        directory, said = self.run_serve([
            {"id": 1, "start": {"town": ["CZ", "BRNO"]}, "destination": {"lon": 14.43, "lat": 50.081}},
            {"id": 2, "start": {"town": ["CZ", "NOWHERE"]}, "destination": {"town": ["CZ", "BRNO"]}},
            {"id": 3, "start": {"lon": 14.43, "lat": 50.081}, "destination": {"lon": 14.43, "lat": 50.081}}])
        self.assertIn("ready", json.loads(said.splitlines()[0]))
        one = self.result(directory, "1")
        self.assertEqual(one["state"], "done")
        self.assertEqual([r["links"] for r in one["routes"]], [[0x10001, 0x10003], [0x10001, 0x10005, 0x10009]])
        self.assertEqual(one["seconds"], 82.5)
        self.assertAlmostEqual(one["positions"][0][0], 16.6068, places=4)
        self.assertAlmostEqual(one["positions"][1][1], 50.081, places=4)
        two = self.result(directory, "2")
        self.assertEqual(two, {"id": 2, "state": "failed", "error": "the disc has no town CZ/NOWHERE"})
        three = self.result(directory, "3")
        self.assertIn("no road found", three["error"])
        self.assertEqual(sorted(f for f in os.listdir(directory)), ["1.json", "2.json", "3.json"])


@unittest.skipIf(os.name == "nt", "the simulator's serve loop is POSIX only (select on pipes, fork)")
class Planner(unittest.TestCase):
    def setUp(self):
        self.planner = planner_module.Planner(jobs=2, command=[sys.executable, FAKE, "routes"])

    def tearDown(self):
        self.planner.stop()

    def test_a_route_on_two_discs(self):
        plan = self.planner.ask("CZ/Brno", "50.081, 14.43", [(None, "/discs/new.iso"), (None, "/discs/v19.iso")])
        self.assertEqual(plan["places"], [{"town": ["CZ", "BRNO"]}, {"lon": 14.43, "lat": 50.081}])
        self.assertEqual(len(self.planner.boxes), 2)

        def finished():
            self.planner.send_waiting()
            outcomes = [self.planner.outcome(plan, path) for path in plan["discs"]]
            return outcomes if all(o["state"] == "done" for o in outcomes) else None
        outcomes = wait_for(finished)
        self.assertEqual([o["routes"][-1]["metres"] for o in outcomes], [5100, 5100])
        # the same disc again: the started box is used, not a second one
        again = self.planner.ask("CZ/PRAHA", "CZ/BRNO", [(None, "/discs/new.iso")])
        self.assertEqual(len(self.planner.boxes), 2)
        wait_for(lambda: (self.planner.send_waiting(), self.planner.outcome(again, again["discs"][0])["state"] == "done")[1])
        self.planner.forget(plan["id"])
        self.assertEqual([p["id"] for p in self.planner.plans], [again["id"]])

    def test_a_place_that_cannot_be_read_is_refused_at_once(self):
        with self.assertRaises(ValueError):
            self.planner.ask("Brno", "CZ/PRAHA", [(None, "/discs/new.iso")])
        self.assertEqual(self.planner.plans, [])

    def test_a_box_that_does_not_start(self):
        broken = planner_module.Planner(command=[sys.executable, "-c", "print('{\"failed\": \"no disc\"}')"])
        try:
            plan = broken.ask("CZ/BRNO", "CZ/PRAHA", [(None, "/discs/new.iso")])
            outcome = wait_for(lambda: broken.outcome(plan, plan["discs"][0]) if broken.boxes[plan["discs"][0]].state == "failed" else None)
            self.assertEqual(outcome["state"], "failed")
            self.assertIn("no disc", outcome["error"])
        finally:
            broken.stop()

    def test_the_package_is_taken_from_the_disc(self):
        class Member:
            def __init__(self, name, offset, size):
                self.name, self.offset, self.size = name, offset, size

        class Disc:
            members = [Member("B00306790.XBD", 0, 4), Member("B00306710.XBD", 4, 3)]

            def read(self, offset, size):
                return b"abcdefg"[offset:offset + size]
        self.assertEqual(planner_module.application_package(Disc()), b"efg")
        Disc.members = Disc.members[:1]
        with self.assertRaises(LookupError):
            planner_module.application_package(Disc())


try:
    import flask  # noqa: F401
except ImportError:
    flask = None


@unittest.skipIf(flask is None, "flask is not installed")
class Endpoints(unittest.TestCase):
    """The viewer's /api/planner endpoints, with the stand-in box and made-up road links."""

    def setUp(self):
        import viewer.app as app_module
        from ntg1.route_links import RouteLink
        self.app = app_module
        self.client = app_module.app.test_client()
        self.disc = type("D", (), {"path": "/discs/new.iso"})()
        app_module.PLANNER = planner_module.Planner(command=[sys.executable, FAKE, "routes"])

        def resolve(path, numbers):         # made-up road links, 500 m each, in a row from west to east
            out = []
            for n in numbers:
                x = 1000000.0 + 500 * (n >> 2 & 3)
                out.append(RouteLink(number=n, tile="AA00", level=1, block=1, offset=n & 0xFFFE, forward=True,
                                     start=(x, 5000000.0), end=(x + 500, 5000000.0), names=["ROAD %d" % (n & 15)], road_class=3))
            return out
        self.patches = [patch.object(app_module, "disc", lambda: self.disc),
                        patch.object(app_module, "disc_at", lambda path: self.disc),
                        patch.object(app_module, "_resolve_links", resolve)]
        for p in self.patches:
            p.start()

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.app.PLANNER.stop()
        self.app.PLANNER = None

    def test_ask_follow_and_draw(self):
        r = self.client.post("/api/planner/route", json={"start": "CZ/BRNO", "destination": "50.081, 14.43", "compare": ""})
        self.assertEqual(r.status_code, 200, r.get_json())
        plan_id = r.get_json()["id"]

        def done():
            s = self.client.get("/api/planner").get_json()
            results = s["plans"][0]["results"]
            return s if results[0]["state"] == "done" else None
        s = wait_for(done)
        self.assertEqual(s["boxes"][0]["state"], "ready")
        self.assertEqual(s["plans"][0]["results"][0]["metres"], 5100)
        self.assertEqual(s["plans"][0]["results"][0]["links"], 3)
        d = self.client.get(f"/api/planner/route/{plan_id}").get_json()
        one = d["results"][0]
        self.assertEqual(one["softwareMetres"], 5100)
        self.assertEqual(one["resolved"], 3)
        self.assertEqual(one["pieces"], [[[1000000.0, 5000000.0], [1000500.0, 5000000.0], [1001000.0, 5000000.0], [1001500.0, 5000000.0]]])
        self.assertEqual([r["name"] for r in one["roads"]], ["ROAD 1", "ROAD 5", "ROAD 9"])
        self.assertAlmostEqual(one["positions"][0][0], 16.6068 * 72000, delta=1)
        self.assertNotIn("apart", one)
        self.assertEqual(self.client.post(f"/api/planner/route/{plan_id}/forget").status_code, 200)
        self.assertEqual(self.client.get(f"/api/planner/route/{plan_id}").status_code, 404)

    def test_a_bad_place(self):
        r = self.client.post("/api/planner/route", json={"start": "Brno", "destination": "CZ/PRAHA"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("COUNTRY/TOWN", r.get_json()["error"])


if __name__ == "__main__":
    unittest.main()
