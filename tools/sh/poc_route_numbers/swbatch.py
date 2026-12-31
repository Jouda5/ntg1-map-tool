# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""swbatch.py ISO OUT ROUTES VARIANTS [PARALLEL]: route search numbers changed in the simulator's memory only.

Boots the simulator once on ISO (the unchanged V19 program), looks up every town of ROUTES (lines name|FROM|TO), then
runs each route once per line of VARIANTS (lines label|spec) in a forked copy of the box. In the copy the program's
constants named by the spec are overwritten in memory before the trip is handed over, as a changed program would have
them; nothing is written to any file but the result OUT/LABEL/NAME.json.

spec: comma separated, empty for the unchanged program:
  thrN=V     entry N of the waiting-count table 0c388144 [0,10,8,8,8,8]  (N = stage index + 1)
  softS=V hardS=V abortS=V runS=V   words 0..3 of record S (stage index) of the budget table 0c388244
  x:ADDR=V   any 16-bit word (hex address)
Env QUICK=1 stops at the first reported route (no road list of the detailed level, so no wrong-way check).
"""
import json, os, sys, time, traceback
import _paths
import navbox

FW = _paths.FW + "/B00306710.XBD.decoded.bin"
FLASH = _paths.FLASH
THR, REC = 0x0C388144, 0x0C388244
WORD = {"soft": 0, "hard": 2, "abort": 4, "run": 6}


def addresses(spec):
    out = []
    for item in filter(None, (s.strip() for s in spec.split(","))):
        k, v = item.split("=")
        if k.startswith("x:"):
            a = int(k[2:], 16)
        elif k.startswith("thr"):
            a = THR + 2 * int(k[3:])
        else:
            name = k.rstrip("0123456789")
            a = REC + 8 * int(k[len(name):]) + WORD[name]
        out.append((a, int(v)))
    return out


def one(box, places, name, a, b, label, spec, out, quick):
    res = {"name": name, "from": a, "to": b, "variant": label, "spec": spec, "quick": quick}
    s16 = lambda at: int.from_bytes(box.read(at, 2), "big", signed=True)
    u16 = lambda at: int.from_bytes(box.read(at, 2), "big")
    u32 = lambda at: int.from_bytes(box.read(at, 4), "big")
    try:
        for at, v in addresses(spec):
            box.lib.sh3_load(box.m, at, (v & 0xFFFF).to_bytes(2, "big"), 2)
        res["patched"] = [[("%08x" % at), s16(at)] for at, v in addresses(spec)]
        searches = []

        def start():
            searches.append({"ms0": box.ms, "ms1": box.ms, "stages": {}, "B": 0, "pool": 0, "tables": None, "ends": []})

        def qn(p):
            q = u32(p)
            return u32(q + 0x70) if q else -1

        def decision():
            if not searches:
                start()
            s = searches[-1]
            idx = s16(0x0C646520)
            A = s16(0x0C6AB322) + (s16(0x0C657B0C) >> 1)
            B = s16(0x0C657B0E) + (s16(0x0C6524A2) >> 1)
            st = s["stages"].setdefault(idx, {"A": 0, "ms0": box.ms})
            if A > st["A"]:
                st["A"] = A
            st["ms1"] = box.ms
            st["wait"] = [qn(0x0C63F374), qn(0x0C6429C8)]    # waiting pieces that go on into the next stage, start side / destination side
            st["meet"] = s16(0x0C646A88)
            s["B"] = max(s["B"], B)
            s["pool"] = max(s["pool"], u16(0x0C650E10))
            s["ms1"] = box.ms
            s["score"] = u32(0x0C65795C)
            s["meetings"] = s16(0x0C646A88)
            if s["tables"] is None or idx not in s["tables"]:
                s["tables"] = s["tables"] or {}
                s["tables"][idx] = [[s16(0x0C5E9EF0 + 2 * i) for i in range(6)], [s16(0x0C5E9F00 + 2 * i) for i in range(6)],
                                    [s16(0x0C5E9F10 + 2 * i) for i in range(6)]]
        box.at(0x0C33F6E8, start)
        box.at(0x0C33FE30, decision)
        t0 = box.ms
        ways = box.route(places[a], places[b], seconds=150.0, settle=1.5 if quick else 45.0)
        res["routes"] = [dict(id=w["id"], state=w["state"], metres=w["metres"], seconds=w.get("seconds"), eta=w.get("eta"),
                              links=w["links"]) for w in ways]
        res["searches"] = searches
        res["attempt"] = box.read(0x0C652080, 1)[0]
        res["scout"] = [t for ms, t in box.lines if ms >= t0 and "LOG END" in t][:12]
    except Exception as e:
        res["error"] = "%s: %s" % (type(e).__name__, e)
        res["trace"] = traceback.format_exc()[-1500:]
    with open(out + ".tmp", "w") as f:
        json.dump(res, f)
    os.replace(out + ".tmp", out)


def main():
    iso, outdir, routes, variants = sys.argv[1:5]
    par = int(sys.argv[5]) if len(sys.argv) > 5 else 12
    quick = bool(os.environ.get("QUICK"))
    R = [l.strip().split("|") for l in open(routes) if l.strip() and not l.startswith("#")]
    V = [(l.rstrip("\n").split("|") + [""])[:2] for l in open(variants) if l.strip() and not l.startswith("#")]
    jobs = [(n, a, b, lab, spec) for lab, spec in V for n, a, b in R
            if not os.path.exists("%s/%s/%s.json" % (outdir, lab, n))]
    log = lambda *a: print(time.strftime("%T"), *a, flush=True)
    log("jobs", len(jobs), "of", len(R) * len(V))
    if not jobs:
        log("EXIT 0"); return
    for lab, _ in V:
        os.makedirs("%s/%s" % (outdir, lab), exist_ok=True)
    box = navbox.NavBox(FW, iso, FLASH)
    if box.run(120000, until="FULLY_OPERABLE") is None:
        log("not operable", box.stopped, "EXIT 1"); sys.exit(1)
    box.run(1500)
    places, bad = {}, set()
    for t in sorted({t for j in jobs for t in j[1:3]}):
        try:
            places[t] = box.place(navbox.place(t))
        except Exception as e:
            bad.add(t); log("no place", t, e)
    log("places", len(places), "unknown", sorted(bad))
    running, done = {}, 0
    jobs = [j for j in jobs if j[1] in places and j[2] in places]
    while jobs or running:
        while jobs and len(running) < par:
            n, a, b, lab, spec = jobs.pop(0)
            pid = os.fork()
            if pid == 0:
                try:
                    os.nice(5)
                    one(box, places, n, a, b, lab, spec, "%s/%s/%s.json" % (outdir, lab, n), quick)
                finally:
                    os._exit(0)
            running[pid] = (lab, n)
        pid, status = os.wait()
        lab, n = running.pop(pid)
        done += 1
        try:
            d = json.load(open("%s/%s/%s.json" % (outdir, lab, n)))
            km = [round(r["metres"] / 1000, 1) for r in d.get("routes", [])]
            log(done, lab, n, d.get("error") or km, "left", len(jobs) + len(running))
        except Exception as e:
            log(done, lab, n, "NO RESULT", e, "status", status)
    log("EXIT 0")


if __name__ == "__main__":
    main()
