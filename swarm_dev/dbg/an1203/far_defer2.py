"""Far-deferred close-ups: the trade-off of reporting at once, by close-up score, rule and range.  python far_defer2.py DIRS"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
rows = []
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"]: continue
        got_t = {}
        for q in r["truth_reports"]:
            if q["verdict"] == "valid" and q.get("who"): got_t.setdefault(q["who"]["thief"], q["t"])
        seen = set(); seen_tr = set()
        for x in r["reads"]:
            if not x.get("far_defer"): continue
            k = x.get("true")
            first_tr = x["track"] not in seen_tr; seen_tr.add(x["track"])
            rng = math.hypot(x["xy"][0] - x["drone"][0], x["xy"][1] - x["drone"][1])
            if isinstance(k, int) and x.get("inside"):
                first = k not in seen; seen.add(k)
                already = k in got_t and got_t[k] < x["t"]
                out = "repeat" if already else ("got later" if k in got_t else "MISSED")
            elif isinstance(k, int):
                out, first = "thief outside", first_tr
            else:
                out, first = str(k), first_tr
            rows.append(dict(out=out, first=first, rng=rng, p=x["p"], why=x.get("why"), wide=x.get("wide"), seed=str(r["seed"])[:6], t=x["t"]))
def tab(name, key):
    C = collections.Counter()
    for q in rows:
        if q["first"]: C[(key(q), q["out"])] += 1
    print(name)
    for k in sorted({a for a, _ in C}, key=str):
        print(f"   {k!s:22s} got later {C[(k,'got later')]:4d}  MISSED {C[(k,'MISSED')]:3d} | would be: repeat {C[(k,'repeat')]:3d}  badbox {C[(k,'badbox')]:3d}  none {C[(k,'none')]:3d}  outside {C[(k,'thief outside')]:3d}  dog {C[(k,'dog')]:3d}")
tab("by rule", lambda q: q["why"])
tab("by close-up score", lambda q: "p<0.7" if q["p"] < 0.7 else ("p 0.7-0.85" if q["p"] < 0.85 else "p>=0.85"))
tab("by range", lambda q: "55-65" if q["rng"] < 65 else ("65-80" if q["rng"] < 80 else "80+"))
tab("by thermal score of the track", lambda q: "wide<0.7" if q["wide"] < 0.7 else ("wide 0.7-0.85" if q["wide"] < 0.85 else "wide>=0.85"))
print([ (q["seed"], q["t"], round(q["rng"]), q["p"], q["why"], q["out"]) for q in rows if q["out"] in ("repeat", "badbox") ])
