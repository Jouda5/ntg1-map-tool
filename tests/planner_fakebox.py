"""A stand-in for the simulated navigation box (tools/sh/navbox.py NavBox), for the planner's tests:
no firmware, answers at once. Run as a script it is a `navbox.py --serve DIR` with that box."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools", "sh"))
import navbox  # noqa: E402

TOWNS = {("CZ", "BRNO"): (16.6068, 49.1951), ("CZ", "PRAHA"): (14.4213, 50.0874)}

# A made-up gazetteer for the destination entry, answered in the formats of the V19 software:
# country -> town -> street -> house number ranges; a name without a place (as a town part listed
# among the streets) has None.
PLACES = {"CZ": {"BRNO": {"HLAVNI": ["1..9", "2..20"], "HORNI": ["1..3"], "HRBITOVNI": None},
                 "BRANKA": {}, "BRNIK": {}, "PRAHA": {"DLOUHA": ["1..41"]}}}
COUNTRY = "CZECH REPUBLIC"


def _s(text):
    return b"\x01" + text.encode("latin-1") + b"\0"


def _children(pairs):
    """The names that can follow the pairs but the last, for the last pair's criterion."""
    country = PLACES.get(pairs[0][1].decode("latin-1")) if pairs and pairs[0][0] == 1 else None
    level = {1: PLACES, 2: country}
    if len(pairs) >= 3 and country is not None:
        level[3] = country.get(pairs[1][1].decode("latin-1"))
    if len(pairs) >= 4 and level.get(3) is not None:
        level[5] = (level[3].get(pairs[2][1].decode("latin-1")) or [])
    return level.get(pairs[-1][0]) if pairs else None


def _in_range(number, span):
    low, _, high = span.partition("..")
    return number.isdigit() and int(low) <= int(number) <= int(high) and int(number) % 2 == int(low) % 2


class FakeBox:
    def __init__(self):
        self.ms, self.stopped, self.echo, self.asked = 0.0, None, None, []

    def watch_ways(self):
        pass

    def run(self, ms, until=None, step=1.0):
        self.ms += ms
        return "[NavTask] StateOfOperation = FULLY_OPERABLE" if until else None

    # the destination entry: NavBox's own code, on answers made up here
    detail, criteria, spell, count, names, entry = (navbox.NavBox.detail, navbox.NavBox.criteria, navbox.NavBox.spell,
                                                    navbox.NavBox.count, navbox.NavBox.names, navbox.NavBox.entry)

    def _ask(self, fkt, data):
        pairs, at = navbox.read_location(data)
        names = _children(pairs) or {}
        names = sorted(names) if isinstance(names, (dict, list)) else []
        typed = pairs[-1][1].decode("latin-1") if pairs else ""
        if typed == "STUCK":                # as when the software does not answer in time
            raise LookupError("the destination entry gave no answer (%03x): None" % fkt)
        if fkt == 0x251:                   # what can follow
            follow = {0: [1, 0x4FF], 1: [6, 2, 0x4FF, 0x500], 2: [0x10, 0x4FF, 0x500, 3], 3: [4, 5]}.get(len(pairs), [])
            return len(follow).to_bytes(4, "big") + b"".join(c.to_bytes(2, "big") + b"\x01\x00" for c in follow)
        if fkt == 0x255 and pairs[-1][0] == 5:      # house numbers: any digits
            return _s(typed) + _s("0123456789" if typed else "123456789") + bytes([typed.isdigit()])
        if fkt == 0x255:                   # spelling
            fitting = [n for n in names if n.startswith(typed)]
            unique = os.path.commonprefix(fitting) if fitting else typed
            letters = "".join(sorted({n[len(unique)] for n in fitting if len(n) > len(unique)}))
            return _s(unique) + _s(letters) + bytes([unique in fitting])
        if fkt == 0x253:
            limit = int.from_bytes(data[at:at + 4], "big")
            fitting = [n for n in names if n.startswith(typed)]
            return min(len(fitting), limit).to_bytes(4, "big") + bytes([len(fitting) > limit])
        if fkt == 0x254:
            limit = int.from_bytes(data[at:at + 4], "big")
            first = next((i for i, n in enumerate(names) if n >= typed), len(names))
            shown = names[first:first + limit]
            level = _children(pairs) or {}
            out = bytes([(0x20 if first + limit < len(names) else 0) | (0x40 if first else 0), 1]) + len(shown).to_bytes(4, "big")
            for n in shown:
                out += _s(n) + (b"\x00" if isinstance(level, dict) and level.get(n) is None and pairs[-1][0] == 3 else b"\x80")
            return out
        if fkt == 0x456:
            found, level = [], PLACES
            for i, (c, v) in enumerate(pairs):
                name = v.decode("latin-1")
                if c == 5:
                    hit = next((r for r in level or () if _in_range(name, r)), None)
                    if hit is None:
                        return bytes(5) + navbox.location()
                    found.append((5, hit))
                    continue
                if not isinstance(level, dict) or name not in level:
                    return bytes([0, 0, 0, 1, 0x13]) + navbox.location()
                found.append((c, COUNTRY if c == 1 else name))
                level = level[name]
            if level is None:                   # a name without a place
                return bytes([0, 0, 0, 1, 0x13]) + navbox.location(*found)
            if len(found) == 1:
                return bytes([0, 0, 0, 1, 0x13]) + navbox.location(*found)
            lon, lat = TOWNS.get(("CZ", found[1][1]), (15.0, 50.0))
            lon += 0.001 * len(found)
            return bytes([0, 0, 0, 1, 0x13]) + navbox.location(*found, navbox.position(lon, lat), (121, "\xff\xfd"))
        raise LookupError("no answer for %03x" % fkt)

    def place(self, where):
        if "entry" in where:
            return navbox.NavBox.place(self, where)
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
