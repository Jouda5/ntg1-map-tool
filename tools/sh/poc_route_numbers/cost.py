# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""cost.py OUTDIR SET...: search cost of each set against base on the routes both have: totals and the worst route."""
import json, sys, glob, os, re
out = sys.argv[1]; sets = sys.argv[2:]
def load(v):
    r = {}
    for p in glob.glob("%s/%s/*.json" % (out, v)):
        d = json.load(open(p))
        if not d.get("routes") or not d.get("searches"): continue
        m = re.search(r"gv:(\d+)/(\d+)\+(\d+) exp:(-?\d+)\+(-?\d+)\+(-?\d+) zw:(\d+)\((-?\d+)\).* tm:(\d+)", d["scout"][-1]) if d.get("scout") else None
        r[d["name"]] = dict(B=max(s["B"] for s in d["searches"]), calls=max(s["pool"] for s in d["searches"]),
                            ms=sum(s["ms1"] - s["ms0"] for s in d["searches"]), gv=int(m.group(1)) if m else 0, tm=int(m.group(9)) if m else 0,
                            zw=int(m.group(7)) if m else 0, n=len(d["searches"]), attempt=d.get("attempt"))
    return r
base = load("base")
print("%-15s %4s %7s %7s %7s %7s | max: %6s %6s %6s %5s %6s | worst route ms" % ("set", "n", "steps", "time", "calls", "nodes", "steps", "calls", "nodes", "queue", "ms"))
for v in ["base"] + sets:
    r = load(v); c = [n for n in base if n in r]
    f = lambda k: 100.0 * sum(r[n][k] for n in c) / sum(base[n][k] for n in c) - 100
    worst = max(c, key=lambda n: r[n]["ms"] / base[n]["ms"])
    print("%-15s %4d %+6.1f%% %+6.1f%% %+6.1f%% %+6.1f%% |      %6d %6d %6d %5d %6.0f | %s %+.0f%% (%.0f -> %.0f ms)  retries %d" % (
        v, len(c), f("B"), f("ms"), f("calls"), f("gv"), max(r[n]["B"] for n in c), max(r[n]["calls"] for n in c), max(r[n]["gv"] for n in c),
        max(r[n]["zw"] for n in c), max(r[n]["ms"] for n in c), worst, 100 * r[worst]["ms"] / base[worst]["ms"] - 100, base[worst]["ms"], r[worst]["ms"],
        sum(1 for n in c if r[n]["n"] > 1 or (r[n]["attempt"] or 1) > 1)))
