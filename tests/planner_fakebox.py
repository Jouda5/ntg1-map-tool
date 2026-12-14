"""A stand-in for the simulated navigation box (tools/sh/navbox.py NavBox), for the planner's tests:
no firmware, answers at once. Run as a script it is a `navbox.py --serve DIR` with that box."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools", "sh"))
import navbox  # noqa: E402

TOWNS = {("CZ", "BRNO"): (16.6068, 49.1951), ("CZ", "PRAHA"): (14.4213, 50.0874)}


class FakeBox:
    def __init__(self):
        self.ms, self.stopped, self.echo, self.asked = 0.0, None, None, []

    def watch_ways(self):
        pass

    def run(self, ms, until=None, step=1.0):
        self.ms += ms
        return "[NavTask] StateOfOperation = FULLY_OPERABLE" if until else None

    def place(self, where):
        if "town" in where:
            key = tuple(where["town"])
            if key not in TOWNS:
                raise LookupError("the disc has no town %s/%s" % key)
            return [(1, key[0].encode()), (2, key[1].encode()), navbox.position(*TOWNS[key])]
        return [navbox.position(where["lon"], where["lat"])]

    def route(self, start, destination, progress=None):
        self.asked.append((start, destination))
        if progress:
            progress(10.0, [])
        if dict(destination).get(124) == dict(start).get(124):
            raise RuntimeError("the software did not take the trip: no road found near the start or the destination")
        return [dict(id=11, state=1, metres=5000, ms=0, seconds=48.8, links=[0x10001, 0x10003]),
                dict(id=14, state=1, metres=5100, ms=0, seconds=82.5, links=[0x10001, 0x10005, 0x10009])]


if __name__ == "__main__":
    sys.exit(navbox.serve(FakeBox(), sys.argv[1], jobs=2))
