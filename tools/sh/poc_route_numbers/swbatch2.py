# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""swbatch2.py ISO OUT ROUTES VARIANTS [PARALLEL]: as swbatch.py, ten times cheaper. One process per route waits
through the software's 45 seconds before a calculation; at the start of the route set-up (0x0C33E966, before the
tables are read) it forks one process per number set. Each of them overwrites the ROM constants in its own memory
and goes on. PARALLEL = routes at a time. Same output files as swbatch.py (existing ones are skipped).
Env QUICK=1 stops at the first reported route. Nothing but the JSON results is written."""
import json, multiprocessing, os, sys, time, traceback
import _paths
import navbox
from swbatch import addresses, FW, FLASH

SETUP, START, DECISION = 0x0C33E966, 0x0C33F6E8, 0x0C33FE30
CAP = None        # semaphore: at most env CAP simulator processes work at a time (the others sleep)


def route_all(box, places, name, a, b, variants, outdir, quick, fw=None):
    s16 = lambda at: int.from_bytes(box.read(at, 2), "big", signed=True)
    u16 = lambda at: int.from_bytes(box.read(at, 2), "big")
    u32 = lambda at: int.from_bytes(box.read(at, 4), "big")
    me = {"label": None, "spec": None, "kids": [], "setups": []}
    res = {"name": name, "from": a, "to": b, "quick": quick}
    searches = []

    def setup():
        me["setups"].append(round(box.ms))
        if me["label"] is not None:
            return
        me["label"], me["spec"] = variants[0]
        for lab, spec in variants[1:]:
            pid = os.fork()
            if pid == 0:
                me["label"], me["spec"], me["kids"] = lab, spec, []
                os.nice(3)
                if CAP: CAP.acquire()
                break
            me["kids"].append(pid)
        for at, v in addresses(me["spec"]):
            box.lib.sh3_load(box.m, at, (v & 0xFFFF).to_bytes(2, "big"), 2)
        res["patched"] = [[("%08x" % at), s16(at)] for at, v in addresses(me["spec"])]

    def start():
        searches.append({"ms0": box.ms, "ms1": box.ms, "stages": {}, "B": 0, "pool": 0, "tables": None, "ends": []})

    def qn(p):
        q = u32(p)
        return u32(q + 0x70) if q else -1

    def decision():
        if not searches:
            return
        s = searches[-1]
        idx = s16(0x0C646520)
        A = s16(0x0C6AB322) + (s16(0x0C657B0C) >> 1)
        B = s16(0x0C657B0E) + (s16(0x0C6524A2) >> 1)
        st = s["stages"].setdefault(idx, {"A": 0, "ms0": box.ms})
        if A > st["A"]:
            st["A"] = A
        st["ms1"] = box.ms
        st["wait"] = [qn(0x0C63F374), qn(0x0C6429C8)]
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
    try:
        box.at(SETUP, setup); box.at(START, start); box.at(DECISION, decision)
        t0 = box.ms
        ways = box.route(places[a], places[b], seconds=150.0, settle=1.5 if quick else 45.0)
        res["routes"] = [dict(id=w["id"], state=w["state"], metres=w["metres"], seconds=w.get("seconds"), eta=w.get("eta"),
                              links=w["links"]) for w in ways]
        res["searches"] = searches
        res["attempt"] = box.read(0x0C652080, 1)[0]
        res["scout"] = [t for ms, t in box.lines if ms >= t0 and "LOG END" in t][:12]
        res["setups"] = me["setups"]
    except Exception as e:
        res["error"] = "%s: %s" % (type(e).__name__, e)
        res["trace"] = traceback.format_exc()[-1500:]
    if me["label"] is None:                 # the set-up was never reached: the same failure for every set
        me["label"], me["spec"] = variants[0]
        res["error"] = res.get("error") or "no route set-up"
        rest = variants[1:]
    else:
        rest = []
    for lab, spec in [(me["label"], me["spec"])] + rest:
        res["variant"], res["spec"] = lab, spec
        out = "%s/%s/%s.json" % (outdir, lab, name)
        with open(out + ".tmp%d" % os.getpid(), "w") as f:
            json.dump(res, f)
        os.replace(out + ".tmp%d" % os.getpid(), out)
    if CAP: CAP.release()
    for pid in me["kids"]:
        try: os.waitpid(pid, 0)
        except OSError: pass


def main():
    iso, outdir, routes, variants = sys.argv[1:5]
    par = int(sys.argv[5]) if len(sys.argv) > 5 else 6
    quick = bool(os.environ.get("QUICK"))
    R = [l.strip().split("|") for l in open(routes) if l.strip() and not l.startswith("#")]
    V = [(l.rstrip("\n").split("|") + [""])[:2] for l in open(variants) if l.strip() and not l.startswith("#")]
    jobs = []
    for n, a, b in R:
        todo = [(lab, spec) for lab, spec in V if not os.path.exists("%s/%s/%s.json" % (outdir, lab, n))]
        if todo:
            jobs.append((n, a, b, todo))
    log = lambda *a: print(time.strftime("%T"), *a, flush=True)
    log("routes", len(jobs), "of", len(R), "runs", sum(len(j[3]) for j in jobs))
    if not jobs:
        log("nothing to do"); return
    for lab, _ in V:
        os.makedirs("%s/%s" % (outdir, lab), exist_ok=True)
    box = navbox.NavBox(os.environ.get("FW", FW), iso, os.environ.get("FLASH", FLASH))
    if box.run(120000, until="FULLY_OPERABLE") is None:
        log("not operable", box.stopped); sys.exit(1)
    box.run(1500)
    places, bad = {}, set()
    for t in sorted({t for j in jobs for t in j[1:3]}):
        try:
            places[t] = box.place(navbox.place(t))
        except Exception as e:
            bad.add(t); log("no place", t, e)
    log("places", len(places), "unknown", sorted(bad))
    jobs = [j for j in jobs if j[1] in places and j[2] in places]
    global CAP
    if os.environ.get("CAP"):
        CAP = multiprocessing.get_context("fork").Semaphore(int(os.environ["CAP"]))
    running, done = {}, 0
    while jobs or running:
        while jobs and len(running) < par:
            if CAP and not CAP.acquire(False):       # no free slot now: reap, then try again
                if running: break
                CAP.acquire()
            n, a, b, todo = jobs.pop(0)
            pid = os.fork()
            if pid == 0:
                try:
                    os.nice(5)
                    route_all(box, places, n, a, b, todo, outdir, quick)
                finally:
                    os._exit(0)
            running[pid] = (n, todo)
            time.sleep(float(os.environ.get("STAGGER", "0")))      # spread the routes' bursts of number sets over time
        pid, status = os.wait()
        if pid not in running:
            continue
        n, todo = running.pop(pid)
        done += 1
        km = []
        for lab, _ in todo:
            try:
                d = json.load(open("%s/%s/%s.json" % (outdir, lab, n)))
                km.append("%s %s" % (lab, d.get("error") or (round(d["routes"][0]["metres"] / 1000) if d.get("routes") else "none")))
            except Exception as e:
                km.append("%s NO RESULT" % lab)
        log(done, n, "; ".join(km), "left", len(jobs) + len(running))
    log("done")


if __name__ == "__main__":
    main()
