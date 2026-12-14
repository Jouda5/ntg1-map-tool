"""navbox.py: the navigation computer in the simulator, driven from Python.

Runs the original software in sh3emu (built here as a shared library) with a disc image
in the drive and the MOST ring lit, and plays the other side of the MOST network: control
messages can be sent to the software, and what it sends is collected and decoded.

    python3 tools/sh/navbox.py IMAGE.decoded.bin --dvd DISC.iso --flash flash.bin \\
        [--seconds N] [--send "MS FBLOCK.INST.FKT.OP [DATA]"]... [--route FROM TO [--links FILE]] [--quiet]

IMAGE is the decoded application package of the user's own disc (python3 -m ntg1 firmware
ISO DIR); flash.bin a flash image kept by sh3emu --flash-out (see tools/README.md). Neither
is part of this repository. --send gives a control message to the software MS milliseconds
after the start, all numbers in hex but MS, e.g. "30000 52.01.000.1" (function block 52,
instance 0, function 000, operation 1 = Get).

--route asks the software for a route between two towns, each given as COUNTRY/TOWN in the
spelling of the disc's destination entry (e.g. CZ/BRNO CZ/PRAHA): the towns are looked up
with the software's own destination entry, the trip is handed over and guidance is started,
as a head unit does, and the routes the software then reports on its console are printed
with length, number of road links and the software's checksum over the links. There is no
GPS position; the first town's centre is given as the place to start from. --links FILE
also writes the routes with their road links as JSON, for `python3 -m ntg1 route DISC.iso
FILE` (the route's roads by name, a line to draw, a comparison with another disc's route)
and for the viewer.

--serve DIR starts the box once and then calculates routes for requests read from standard
input, one JSON line each ({"id": ..., "start": PLACE, "destination": PLACE}, a PLACE being
{"town": [COUNTRY, TOWN]} or {"lon": .., "lat": ..}), each in a forked copy of the started
box, so a route takes about a minute and a half instead of two; the state of each request is
kept in DIR/ID.json (see serve()). The viewer's route planner runs it. Without --flash,
--package FILE puts the application package as it is on the disc into the empty flash and
the software installs itself, as it does in the car.

The patch words are for the V19 software (see sh3emu.c).
"""
import argparse
import ctypes
import json
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
PER_MS = 36864                       # instructions in a simulated millisecond
V19_WAY_REPORT = 0x0C346B9C          # in the routine that writes a route to the trace: r8 = the route's record
V19_PATCHES = ((0x0C128C70, 0xAFC7),                    # the console keeps talking without a logging terminal
               (0x0C2296BA, 0xE064), (0x0C2296BC, 0x7064), (0x0C2296BE, 0x7064),   # GPS software version: 300
               (0x0C2296C0, 0x000B), (0x0C2296C2, 0x0009))
OPS = {0: "Set", 1: "Get", 2: "SetGet", 3: "Inc", 4: "Dec", 5: "GetInterface", 6: "StartResult", 7: "Abort",
       8: "StartAck", 9: "ErrorAck", 0xA: "ProcessingAck", 0xB: "Processing", 0xC: "Status/Result",
       0xD: "ResultAck", 0xE: "Interface", 0xF: "Error"}
_LINE = ctypes.CFUNCTYPE(None, ctypes.c_char_p)


def build(directory=None):
    """The simulator as a shared library; returns the ctypes handle."""
    cc = os.environ.get("CC") or shutil.which("cc") or shutil.which("gcc") or shutil.which("clang")
    if not cc:
        raise RuntimeError("no C compiler")
    directory = directory or tempfile.mkdtemp(prefix="navbox-")
    out = os.path.join(directory, "libsh3emu.so")
    subprocess.check_call([cc, "-O2", "-shared", "-fPIC", "-DSH3EMU_LIB", "-o", out, os.path.join(HERE, "sh3emu.c")])
    lib = ctypes.CDLL(out)
    lib.sh3_new.restype = ctypes.c_void_p
    for name, args, res in (
            ("sh3_free", [ctypes.c_void_p], None),
            ("sh3_load", [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32], ctypes.c_int),
            ("sh3_read", [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32], ctypes.c_int),
            ("sh3_get", [ctypes.c_void_p, ctypes.c_int], ctypes.c_uint32),
            ("sh3_set", [ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32], None),
            ("sh3_run", [ctypes.c_void_p, ctypes.c_uint64], ctypes.c_int),
            ("sh3_message", [ctypes.c_void_p], ctypes.c_char_p),
            ("sh3_cycles", [ctypes.c_void_p], ctypes.c_uint64),
            ("sh3_dvd", [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int], ctypes.c_int),
            ("sh3_breakpoint", [ctypes.c_void_p, ctypes.c_uint32], None),
            ("sh3_most_ring", [ctypes.c_void_p, ctypes.c_int], None),
            ("sh3_most_receive", [ctypes.c_void_p, ctypes.c_char_p], ctypes.c_int),
            ("sh3_most_sent", [ctypes.c_void_p, ctypes.c_char_p], ctypes.c_int),
            ("sh3_most_register", [ctypes.c_void_p, ctypes.c_uint32], ctypes.c_uint32),
            ("sh3_console_lines", [ctypes.c_void_p, _LINE], None),
            ("sh3_flash_load", [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32], ctypes.c_int)):
        getattr(lib, name).argtypes, getattr(lib, name).restype = args, res
    return lib


class Message:
    """A MOST control message: who, which function of which function block, and up to 12 data bytes."""

    def __init__(self, address, fblock, inst, fkt, op, data=b"", tel_id=0, kind=0):
        self.address, self.fblock, self.inst, self.fkt, self.op = address, fblock, inst, fkt, op
        self.data, self.tel_id, self.kind = bytes(data), tel_id, kind

    @classmethod
    def decode(cls, address, kind, body):
        """body: the 17 data bytes of the chip's buffer."""
        length = body[4] & 15
        return cls(address, body[0], body[1], body[2] << 4 | body[3] >> 4, body[3] & 15, body[5:5 + min(length, 12)],
                   body[4] >> 4, kind)

    def body(self):
        if len(self.data) > 12:
            raise ValueError("more than 12 data bytes need a segmented transfer")
        head = bytes([self.fblock, self.inst, self.fkt >> 4, (self.fkt & 15) << 4 | self.op,
                      self.tel_id << 4 | len(self.data)])
        return (head + self.data).ljust(17, b"\0")

    def segments(self):
        """The message as the telegrams that carry it: one, or first / middle / last with a counter byte."""
        if len(self.data) <= 12:
            return [self]
        parts = [self.data[i:i + 11] for i in range(0, len(self.data), 11)]
        if len(parts) > 256:
            raise ValueError("too long for a segmented transfer")
        return [Message(self.address, self.fblock, self.inst, self.fkt, self.op, bytes([n]) + part,
                        1 if n == 0 else 3 if n == len(parts) - 1 else 2, self.kind) for n, part in enumerate(parts)]

    def key(self):
        return self.address, self.fblock, self.inst, self.fkt, self.op

    def __str__(self):
        return "%04x %02x.%02x.%03x.%x %-13s %s%s" % (
            self.address, self.fblock, self.inst, self.fkt, self.op, OPS[self.op], self.data.hex(" "),
            "  (segment kind %d)" % self.tel_id if self.tel_id else "")


def function_ids(data):
    """The functions a block reports under function 000: 12-bit numbers at which 'present' turns on, off, on..."""
    nibbles = data.hex()
    marks = [int(nibbles[i:i + 3], 16) for i in range(0, len(nibbles) - 2, 3)]
    while len(marks) > 1 and marks[-1] == 0:
        marks.pop()
    out, present, at = [], True, 0
    for mark in marks + [0x1000]:
        if present:
            out.extend(range(at, mark))
        present, at = not present, mark
    return out


def location(*pairs):
    """A location description as the destination entry functions take it: (criterion, text) pairs."""
    out = len(pairs).to_bytes(4, "big")
    for criterion, value in pairs:
        if isinstance(value, str):
            value = value.encode("latin-1")
        out += criterion.to_bytes(2, "big") + b"\x01\x01" + value + b"\0"
    return out


def position(lon, lat):
    """A location element for a point (criterion 124): longitude and latitude in units of 360/2^32 degrees.
    The software takes a point alone as a destination or as the place to start from; it starts on the
    nearest road."""
    return 124, "%d %d" % (round(lon * 2 ** 32 / 360), round(lat * 2 ** 32 / 360))


def lonlat(text):
    """Longitude and latitude of a position element's text."""
    x, y = (int(v) for v in (text.decode("latin-1") if isinstance(text, bytes) else text).split())
    return x * 360 / 2 ** 32, y * 360 / 2 ** 32


_NUMBER = r"([-+]?\d+(?:\.\d+)?)\s*([NSEW]?)"
_POINT = re.compile(r"^\s*" + _NUMBER + r"\s*[,;\s]\s*" + _NUMBER + r"\s*$", re.I)


def place(text):
    """A place as a person types it: COUNTRY/TOWN in the disc's spelling (CZ/BRNO), or a point as
    "latitude, longitude" in degrees ("50.0810, 14.4300" or "50.0810 N 14.4300 E"). Returns
    {"town": [COUNTRY, TOWN]} or {"lon": .., "lat": ..}."""
    text = (text or "").strip()
    m = _POINT.match(text)
    if m:
        (a, sa), (b, sb) = ((float(m.group(i)) * (-1 if m.group(i + 1).upper() in ("S", "W") else 1),
                             m.group(i + 1).upper()) for i in (1, 3))
        lat, lon = (b, a) if sa in ("E", "W") or sb in ("N", "S") else (a, b)
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("not a point on the earth: " + text)
        return {"lon": lon, "lat": lat}
    country, slash, town = text.partition("/")
    if not slash or not country.strip() or not town.strip():
        raise ValueError("give a town as COUNTRY/TOWN (e.g. CZ/BRNO) or a point as latitude, longitude: " + repr(text))
    return {"town": [country.strip().upper(), town.strip().upper()]}


def read_location(data, at=0):
    """The (criterion, bytes) pairs of a location description in a message, and where it ends."""
    count = int.from_bytes(data[at:at + 4], "big")
    at += 4
    pairs = []
    for _ in range(count):
        criterion, kind = int.from_bytes(data[at:at + 2], "big"), data[at + 2]
        if kind != 1:
            raise ValueError("location element of type %d" % kind)
        end = data.index(0, at + 4)
        pairs.append((criterion, data[at + 4:end]))
        at = end + 1
    return pairs, at


_WAY = re.compile(r"KDV WI \d+ wid=(\d+) .*?ws=(\w+) .*?i\.len=(\d+) .*?i\.tw=(\d+)")
_WAY_END = re.compile(r"KDV WE twids=(\d+) sum=([0-9a-f]+)")


def routes_in(lines):
    """The routes in console lines of the guidance task ("KDV WI ..." opens one, "KDV WE ..." closes it):
    dicts with id, state, metres, links and the software's checksum over the links."""
    found, current = [], None
    for text in lines:
        m = _WAY.search(text)
        if m:
            current = dict(id=int(m.group(1)), state=m.group(2), metres=int(m.group(3)), links=int(m.group(4)))
            continue
        m = _WAY_END.search(text)
        if m and current is not None and int(m.group(1)) == current["links"]:
            current["checksum"] = m.group(2)
            found.append(current)
            current = None
    return found


class NavBox:
    """The simulated box. run(ms) lets the software work; lines and sent collect what it says."""

    def __init__(self, image, dvd=None, flash=None, ring=True, patches=V19_PATCHES, echo=None, lib=None, package=None):
        self.lib = lib or build()
        self.m = self.lib.sh3_new()
        data = open(image, "rb").read()
        if data[:4] != b"\xe5VK0":
            raise ValueError("%s: not a decoded package" % image)
        load, entry = int.from_bytes(data[8:12], "big"), int.from_bytes(data[12:16], "big")
        if self.lib.sh3_load(self.m, load, data, len(data)):
            raise ValueError("cannot load at %08x" % load)
        self.lib.sh3_set(self.m, 16, entry)
        for address, word in patches:
            self.lib.sh3_load(self.m, address, word.to_bytes(2, "big"), 2)
        if flash:
            content = open(flash, "rb").read()
            self.lib.sh3_flash_load(self.m, 0, content, len(content))
        elif package:                       # the package as on the disc; the software installs the rest itself
            content = open(package, "rb").read()
            if self.lib.sh3_flash_load(self.m, 0x30000, content, len(content)):
                raise ValueError("%s does not fit into the flash" % package)
        if dvd and self.lib.sh3_dvd(self.m, dvd.encode(), 1):
            raise OSError("cannot open " + dvd)
        self.lib.sh3_most_ring(self.m, 1 if ring else 0)
        self.lines, self.sent, self.echo, self.stopped = [], [], echo, None
        self.messages, self._parts = [], {}             # whole messages, segmented ones put together
        self.breaks, self.ways = {}, []                 # address -> what to do when the software gets there
        self._cb = _LINE(self._line)
        self.lib.sh3_console_lines(self.m, self._cb)

    def close(self):
        if self.m:
            self.lib.sh3_free(self.m)
            self.m = None

    def _line(self, text):
        text = text.decode("latin-1")
        self.lines.append((self.ms, text))
        if self.echo:
            self.echo("%9.3f %s" % (self.ms / 1000, text))

    @property
    def ms(self):
        return self.lib.sh3_cycles(self.m) / PER_MS

    def run(self, ms, until=None, step=1.0):
        """Run for ms simulated milliseconds, or until the text `until` appears on the console
        or until(message) is true for a sent message. Returns what matched, or None."""
        end = self.ms + ms
        seen = len(self.lines)
        while self.ms < end and self.stopped is None:
            stop = self.lib.sh3_run(self.m, int(min(step, end - self.ms) * PER_MS) + 1)
            if stop == 2 and self.lib.sh3_get(self.m, 16) in self.breaks:
                self.breaks[self.lib.sh3_get(self.m, 16)]()
            elif stop != 1:                                     # not the instruction limit
                self.stopped = (self.lib.sh3_message(self.m) or b"").decode("latin-1") or "stop %d" % stop
            raw = ctypes.create_string_buffer(21)
            hit = None
            while self.lib.sh3_most_sent(self.m, raw):
                message = Message.decode(raw.raw[2] << 8 | raw.raw[3], raw.raw[1], raw.raw[4:21])
                self.sent.append((self.ms, message))
                if self.echo:
                    self.echo("%9.3f [most] box -> %s" % (self.ms / 1000, message))
                whole = self._whole(message)
                if whole is None:
                    continue
                self.messages.append((self.ms, whole))
                if self.echo and whole is not message:
                    self.echo("%9.3f [most] box => %s" % (self.ms / 1000, whole))
                self.on_message(whole)
                if callable(until) and until(whole):
                    hit = whole
            if isinstance(until, str):
                for _, text in self.lines[seen:]:
                    if until in text:
                        hit = text
                seen = len(self.lines)
            if hit is not None:
                return hit
        return None

    def _whole(self, message):
        if message.tel_id == 0:
            return message
        key = message.key()
        if message.tel_id == 1:
            self._parts[key] = b""
        if key not in self._parts or not message.data:
            return None
        self._parts[key] += message.data[1:]
        if message.tel_id != 3:
            return None
        return Message(message.address, message.fblock, message.inst, message.fkt, message.op, self._parts.pop(key))

    def on_message(self, message):
        """Called for every whole message the software sends; a head unit model answers here."""

    def send(self, fblock, inst, fkt, op, data=b"", source=0x0100, tel_id=0, kind=0):
        """Give the software a control message from the node `source`."""
        message = Message(source, fblock, inst, fkt, op, data, tel_id, kind)
        for part in message.segments():
            raw = bytes([kind, source >> 8, source & 255]) + part.body()
            if self.lib.sh3_most_receive(self.m, raw):
                raise OverflowError("the receive queue is full")
        if self.echo:
            self.echo("%9.3f [most] box <- %s" % (self.ms / 1000, message))
        return message

    def call(self, fkt, data=b"", fblock=0x52, inst=0, timeout=8000):
        """Start a method (StartResult) and run until its result arrives. Returns the result message,
        or the error message when no result follows, or None."""
        first = len(self.messages)
        self.send(fblock, inst, fkt, 2, data)
        end, error = self.ms + timeout, None
        while self.ms < end and self.stopped is None:
            self.run(10)
            for _, m in self.messages[first:]:
                if m.fblock == fblock and m.fkt == fkt and m.op == 0xC:
                    return m
                if m.fblock == fblock and m.fkt == fkt and m.op == 0xF and error is None:
                    error, end = m, min(end, self.ms + 1500)
        return error

    # The navigation function block (52.00) as the head unit uses it. Formats read from the V19 software.

    def describe(self, country, town):
        """The software's full description of a town, from its destination entry (ValueDetailGet):
        (criterion, bytes) pairs, among them 124 = the position as text."""
        r = self.call(0x456, location((1, country), (2, town)))
        if r is None or r.op != 0xC:
            raise LookupError("no description for %s/%s: %s" % (country, town, r))
        return read_location(r.data, 5)[0]

    def new_trip(self, destination, start):
        """Hand over a trip with one destination (NewTrip). `start` is where the route begins, since
        the simulated box has no position of its own. Returns the route handle."""
        data = (1).to_bytes(4, "big") + location(*destination) + b"\0" + (0).to_bytes(4, "big")
        r = self.call(0x260, data + b"\0" + location(*start), timeout=20000)
        if r is None or r.op != 0xC:
            raise RuntimeError("the trip was not taken: %s" % r)
        return int.from_bytes(r.data[:2], "big")

    def start_guidance(self, handle):
        """RG_StartGuidance: the software starts to calculate the route."""
        r = self.call(0x274, handle.to_bytes(2, "big"), timeout=20000)
        if r is None or r.op != 0xC:
            raise RuntimeError("guidance was not started: %s" % r)

    def read(self, address, length):
        """Bytes of the software's memory."""
        out = ctypes.create_string_buffer(length)
        if self.lib.sh3_read(self.m, address, out, length):
            raise ValueError("no memory at %08x" % address)
        return out.raw

    def at(self, address, action):
        """Call action() whenever the software reaches the instruction at `address`."""
        if address not in self.breaks:
            self.lib.sh3_breakpoint(self.m, address)
        self.breaks[address] = action

    def watch_ways(self):
        """Collect every route the guidance task reports in self.ways, with its links: dicts with id,
        state (1 = good), metres and links. A link is the software's own number for a road link, the
        number of its block on the disc * 65536 + the offset of its entry in the block, + 1 when it is
        driven from its first node to its second (ntg1/route_links.py turns the numbers into roads).
        Read where the "KDV WI" trace line is made; the address is for the V19 software."""
        def way():
            record = self.read(self.lib.sh3_get(self.m, 8), 68)
            word = lambda at: int.from_bytes(record[at:at + 4], "big")
            count = int.from_bytes(record[34:36], "big")
            links = self.read(word(64), 4 * count) if count else b""
            self.ways.append(dict(id=word(4), state=word(0), metres=word(16), ms=self.ms,
                                  links=[int.from_bytes(links[i:i + 4], "big") for i in range(0, 4 * count, 4)]))
        self.at(V19_WAY_REPORT, way)

    def routes(self, since=0):
        """The routes the guidance task has reported on the console from line number `since` on."""
        return routes_in(text for _, text in self.lines[since:])

    def place(self, where):
        """The location description of a place as place() gives it: a town as the destination entry
        describes it, or a point alone."""
        if "town" in where:
            country, town = where["town"]
            plain = unicodedata.normalize("NFKD", town).encode("ascii", "ignore").decode()
            for name in dict.fromkeys((town, plain)):   # Czech names are on the disc without accents
                try:
                    found = self.describe(country, name)
                except (LookupError, UnicodeEncodeError):
                    continue
                if 124 in dict(found):                  # an unknown town is described without a position
                    return found
            raise LookupError("the disc has no town %s/%s" % (country, town))
        return [position(where["lon"], where["lat"])]

    def route(self, start, destination, seconds=110.0, settle=45.0, progress=None):
        """Hand over a trip from `start` to `destination` (location descriptions), start guidance and
        collect the routes the software reports (see watch_ways): it reports a first route after about
        50 simulated seconds and the finished one, all of it on the detailed level, about 35 s later;
        short routes may stay with the first. Stops at the second good route, `settle` seconds after
        the first, or after `seconds`. progress(seconds, ways) is called every few seconds.
        Returns the ways."""
        if V19_WAY_REPORT not in self.breaks:
            self.watch_ways()
        first = len(self.ways)
        handle = self.new_trip(destination, start)
        if handle == 0:                     # seen when it finds no road near a point given as the start
            raise RuntimeError("the software did not take the trip: no road found near the start or the destination")
        self.start_guidance(handle)
        asked, told = self.ms, -1
        while self.stopped is None:
            ways = self.ways[first:]
            good = [w for w in ways if w["state"] == 1 and w["links"]]
            now = (self.ms - asked) / 1000
            if len(good) >= 2 or (good and now - (good[0]["ms"] - asked) / 1000 >= settle) or now >= seconds:
                break
            if progress and int(now / 5) != told:
                told = int(now / 5)
                progress(now, ways)
            self.run(500, step=50)
        if self.stopped:
            raise RuntimeError("the software stopped: " + self.stopped)
        for w in self.ways[first:]:
            w["seconds"] = round((w["ms"] - asked) / 1000, 1)
        return self.ways[first:]

    def node_address(self):
        return self.lib.sh3_most_register(self.m, 0x8A) << 8 | self.lib.sh3_most_register(self.m, 0x8B)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("image")
    ap.add_argument("--dvd")
    ap.add_argument("--flash")
    ap.add_argument("--seconds", type=float, help="simulated seconds to run (default 40); with --route: after the request (default 120)")
    ap.add_argument("--send", action="append", default=[], metavar='"MS FB.INST.FKT.OP [DATA]"')
    ap.add_argument("--route", nargs=2, metavar=("FROM", "TO"), help="two towns as COUNTRY/TOWN, e.g. CZ/BRNO CZ/PRAHA")
    ap.add_argument("--links", metavar="FILE", help="with --route: write the routes with their road links as JSON")
    ap.add_argument("--quiet", action="store_true", help="print only the MOST messages (with --route: only the result)")
    ap.add_argument("--package", help="without --flash: the application package as on the disc, put into the empty flash")
    ap.add_argument("--serve", metavar="DIR", help="calculate routes for requests on stdin (see serve())")
    ap.add_argument("--jobs", type=int, default=4, help="with --serve: routes calculated at the same time")
    args = ap.parse_args(argv)
    plan = []
    for item in args.send:
        parts = item.split()
        fb, inst, fkt, op = (int(x, 16) for x in parts[1].split("."))
        plan.append((float(parts[0]), fb, inst, fkt, op, bytes.fromhex("".join(parts[2:]))))
    plan.sort()

    def echo(text):
        if not args.quiet or ("[most]" in text and not args.route):
            print(text, flush=True)
    box = NavBox(args.image, args.dvd, args.flash, echo=None if args.serve else echo, package=args.package)
    if args.serve:
        return serve(box, args.serve, args.jobs)
    if args.route:
        return ask_route(box, args.route[0], args.route[1], args.seconds or 120.0, args.links)
    for at, fb, inst, fkt, op, data in plan:
        box.run(at - box.ms)
        box.send(fb, inst, fkt, op, data)
    box.run((args.seconds or 40.0) * 1000 - box.ms)
    print("stopped at %.3f s%s; node address %04x; %d messages from the box" % (
        box.ms / 1000, ": " + box.stopped if box.stopped else "", box.node_address(), len(box.sent)))
    return 0


def ask_route(box, start, destination, seconds, links=None):
    """--route: look both towns up, hand the trip over, start guidance and print the routes reported.
    With `links`, a file name, the routes go there as JSON with their road links (see watch_ways)."""
    box.watch_ways()
    if box.run(120000, until="FULLY_OPERABLE") is None:
        print("the software did not become operable: %s" % (box.stopped or "still starting after 120 s"))
        return 1
    box.run(1500)
    places = []
    for name in (start, destination):
        country, _, town = name.partition("/")
        places.append(box.describe(country, town))
        print("%s: position %s" % (name, dict(places[-1]).get(124, b"?").decode("latin-1")), flush=True)
    since = len(box.lines)
    box.start_guidance(box.new_trip(places[1], places[0]))
    asked, shown = box.ms, 0
    while box.ms < asked + seconds * 1000 and box.stopped is None:
        box.run(1000)
        found = box.routes(since)
        for r in found[shown:]:
            print("%6.1f s after the request: route %d %s, %.1f km, %d links, checksum %s" % (
                (box.ms - asked) / 1000, r["id"], r["state"], r["metres"] / 1000, r["links"], r["checksum"]), flush=True)
        shown = len(found)
    if box.stopped:
        print("the software stopped: %s" % box.stopped)
    if not shown:
        print("no route was reported within %g simulated seconds" % seconds)
    if links:
        import json
        sums = {r["checksum"] for r in box.routes(since)}
        for way in box.ways:                # the software's checksum is the sum of the link numbers
            if "%x" % (sum(way["links"]) & 0xFFFFFFFF) not in sums:
                print("route %d: the links read from memory do not add up to the software's checksum" % way["id"])
        with open(links, "w") as f:
            json.dump({"from": start, "to": destination, "positions": [dict(p).get(124, b"").decode("latin-1") for p in places],
                       "routes": [dict(id=w["id"], state=w["state"], metres=w["metres"],
                                       seconds=round((w["ms"] - asked) / 1000, 1), links=w["links"]) for w in box.ways]}, f)
        print("%d routes with their links written to %s" % (len(box.ways), links))
    return 0 if shown and not box.stopped else 1


def _write(directory, name, state):
    """DIR/NAME.json, replaced whole so that a reader never sees half of it."""
    path = os.path.join(directory, name + ".json")
    with open(path + ".tmp", "w") as f:
        json.dump(state, f)
    os.replace(path + ".tmp", path)


def _calculate(box, request, directory):
    """One request of serve(), in its own copy of the box."""
    name, state = str(request["id"]), dict(id=request["id"], state="calculating", seconds=0, routes=[])
    places = [box.place(request["start"]), box.place(request["destination"])]
    state["positions"] = [lonlat(dict(p).get(124, b"0 0")) for p in places]
    _write(directory, name, state)

    def progress(seconds, ways):
        state.update(seconds=round(seconds), routes=[dict(id=w["id"], state=w["state"], metres=w["metres"],
                                                          links=len(w["links"])) for w in ways])
        _write(directory, name, state)
    ways = box.route(places[0], places[1], progress=progress)
    good = [w for w in ways if w["state"] == 1 and w["links"]]
    state.update(state="done" if good else "failed", seconds=ways[-1]["seconds"] if ways else None,
                 routes=[dict(id=w["id"], state=w["state"], metres=w["metres"], seconds=w["seconds"], links=w["links"])
                         for w in ways])
    if not good:
        state["error"] = "the software reported no route"
    _write(directory, name, state)


def serve(box, directory, jobs=4, stdin=None, stdout=None):
    """--serve: start the box, say {"ready": seconds} (or {"failed": why}) on stdout, then take one
    request per line on stdin and calculate it in a forked copy of the started box, up to `jobs`
    at a time. DIR/ID.json holds the request's state: "calculating" with the simulated seconds so
    far, "done" with the routes and their links, or "failed" with an error. Ends when stdin closes."""
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    box.watch_ways()
    if box.run(120000, until="FULLY_OPERABLE", step=20) is None:
        print(json.dumps({"failed": box.stopped or "the software did not become operable in 120 s"}), file=stdout, flush=True)
        return 1
    box.run(1500, step=20)
    box.echo = None
    print(json.dumps({"ready": round(box.ms / 1000, 1)}), file=stdout, flush=True)
    os.makedirs(directory, exist_ok=True)
    running, pending, fd = {}, b"", stdin.fileno()
    while True:
        while running:
            pid, _ = os.waitpid(-1, os.WNOHANG)
            if not pid:
                break
            running.pop(pid, None)
        if b"\n" not in pending:
            if not select.select([fd], [], [], 0.5)[0]:
                continue
            chunk = os.read(fd, 65536)
            if not chunk:
                break
            pending += chunk
            continue
        line, pending = pending.split(b"\n", 1)
        if not line.strip():
            continue
        request = json.loads(line)
        while len(running) >= jobs:
            running.pop(os.waitpid(-1, 0)[0], None)
        pid = os.fork()
        if pid == 0:
            code = 0
            try:
                _calculate(box, request, directory)
            except BaseException as e:
                code = 1
                try:
                    _write(directory, str(request.get("id")), dict(id=request.get("id"), state="failed", error=str(e) or type(e).__name__))
                except OSError:
                    pass
            finally:
                os._exit(code)
        running[pid] = request.get("id")
    for pid in running:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
