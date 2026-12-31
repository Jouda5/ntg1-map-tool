# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""cmp.py OUTDIR [V19DIR] [--routes]: the sweep's number sets against the unchanged program (variant "base").
Per set: routes done, total km and driving hours, routes faster / slower by more than 2 minutes, detours left
(over 25 % more km than V19's route), search steps (B), firmware calculation time (tm), simulated search ms,
most expansion calls and largest gv (its node count)."""
import json, os, re, sys, glob
out = sys.argv[1]; v19dir = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else None
def load(p):
    try: d = json.load(open(p))
    except Exception: return None
    if not d.get("routes"): return dict(fail=True, name=d.get("name"))
    r = d["routes"][0]; s = d["searches"][-1] if d.get("searches") else {}
    m = re.search(r"gv:(\d+)/(\d+)\+(\d+) exp:(-?\d+)\+(-?\d+)\+(-?\d+) zw:(\d+)\((-?\d+)\).* tm:(\d+)", d["scout"][-1]) if d.get("scout") else None
    return dict(km=r["metres"] / 1000, h=(r.get("eta") or 0) / 3.6e6, links=r["links"], B=s.get("B", 0), pool=s.get("pool", 0),
                ms=sum(x["ms1"] - x["ms0"] for x in d.get("searches", [])), n=len(d.get("searches", [])), attempt=d.get("attempt"),
                gv=int(m.group(1)) if m else 0, tm=int(m.group(9)) if m else 0, exp=sum(int(m.group(i)) for i in (4, 5, 6)) if m else 0,
                stages={k: v["A"] for k, v in s.get("stages", {}).items()}, wait={k: v.get("wait") for k, v in s.get("stages", {}).items()})
res = {}
for vdir in sorted(glob.glob(out + "/*/")):
    v = os.path.basename(vdir.rstrip("/"))
    res[v] = {os.path.basename(p)[:-5]: load(p) for p in glob.glob(vdir + "*.json")}
v19 = {os.path.basename(p)[:-5]: load(p) for p in glob.glob(v19dir + "/base/*.json")} if v19dir else {}
base = res["base"]
names = sorted(n for n, r in base.items() if r and not r.get("fail"))
print("base routes", len(names), " V19 routes", len(v19))
hdr = "%-16s %3s %8s %7s %5s %5s %5s %5s %4s %8s %7s %8s %6s %6s" % ("set", "n", "km", "hours", "fast", "slow", "short", "long", "det", "B", "tm", "ms", "pool", "gv")
print(hdr)
order = ["base"] + sorted(v for v in res if v != "base")
for a in sys.argv:
    if a.startswith("--sets="): order = ["base"] + [v for v in a[7:].split(",") if v in res]
for v in order:
    rs = res[v]; common = [n for n in names if rs.get(n) and not rs[n].get("fail")]
    fails = [n for n in names if rs.get(n) and rs[n].get("fail")]
    if not common: continue
    km = sum(rs[n]["km"] for n in common); h = sum(rs[n]["h"] for n in common)
    bkm = sum(base[n]["km"] for n in common); bh = sum(base[n]["h"] for n in common)
    fast = sum(1 for n in common if rs[n]["h"] < base[n]["h"] - 2 / 60); slow = sum(1 for n in common if rs[n]["h"] > base[n]["h"] + 2 / 60)
    short = sum(1 for n in common if rs[n]["km"] < base[n]["km"] * 0.98); long_ = sum(1 for n in common if rs[n]["km"] > base[n]["km"] * 1.02)
    det = sum(1 for n in common if n in v19 and v19[n] and not v19[n].get("fail") and rs[n]["km"] > v19[n]["km"] * 1.25)
    print("%-16s %3d %8.0f %7.1f %5d %5d %5d %5d %4d %8d %7d %8.0f %6d %6d  %s" % (v, len(common), km, h, fast, slow, short, long_, det,
          sum(rs[n]["B"] for n in common), sum(rs[n]["tm"] for n in common), sum(rs[n]["ms"] for n in common),
          max(rs[n]["pool"] for n in common), max(rs[n]["gv"] for n in common),
          ("same routes as base: km %.0f h %.1f" % (bkm, bh) if len(common) < len(names) else "") + (" FAIL " + ",".join(fails) if fails else "")))
if "--routes" in sys.argv:
    vs = [v for v in order if v != "base"]
    print("\nroute            V19km  base km/h   " + " ".join("%-11s" % v[:11] for v in vs))
    for n in names:
        b = base[n]; row = []
        changed = False
        for v in vs:
            r = res[v].get(n)
            if not r: row.append("    .      "); continue
            if r.get("fail"): row.append("  FAIL     "); changed = True; continue
            if abs(r["km"] - b["km"]) < 0.5 and abs(r["h"] - b["h"]) < 0.01: row.append("    =      ")
            else: row.append("%5.0f/%4.2f " % (r["km"], r["h"])); changed = True
        if changed or "--all" in sys.argv:
            print("%-16s %5s %5.0f/%4.2f   %s" % (n[:16], "%5.0f" % v19[n]["km"] if n in v19 and v19[n] and not v19[n].get("fail") else "  ?", b["km"], b["h"], " ".join(row)))
