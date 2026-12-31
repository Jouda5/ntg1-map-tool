# PARKED PROOF OF CONCEPT (31 Dec 2026). Not part of the disc build. Not to be developed further, and not to be
# used on a real unit, without a new decision by the project owner. See docs/POC-ROUTE-NUMBERS.md.
"""ww.py ISO OUTDIR LABEL...: for full-mode results (not QUICK), the finished route of each run resolved against
the disc: km, hours, links driven against their one-way direction, links not found. One line per label with
totals, and one line per route that has wrong-way links."""
import json, os, sys, glob
from concurrent.futures import ProcessPoolExecutor
import _paths
from ntg1 import route_links as rl

def main():
    iso, out, labels = sys.argv[1], sys.argv[2], sys.argv[3:]
    with ProcessPoolExecutor(8) as pool:
        for lab in labels:
            got = {}
            for p in sorted(glob.glob("%s/%s/*.json" % (out, lab))):
                d = json.load(open(p))
                try: got[d["name"]] = rl.finished(d)
                except Exception: got[d["name"]] = None
            ok = [n for n in got if got[n]]
            flat = rl.resolve_parallel(iso, [x for n in ok for x in got[n]["links"]], pool); i = 0
            tot = [0, 0, 0]; bad = []
            for n in ok:
                k = len(got[n]["links"]); B = flat[i:i + k]; i += k
                w = len(rl.wrong_way(B)); u = sum(1 for x in B if not x.start)
                tot[0] += w; tot[1] += u; tot[2] += 1
                if w: bad.append("%s:%d" % (n, w))
            print("%-14s routes %3d of %3d  wrong-way links %d  not found %d  %s" % (lab, tot[2], len(got), tot[0], tot[1], " ".join(bad)), flush=True)

if __name__ == "__main__": main()
