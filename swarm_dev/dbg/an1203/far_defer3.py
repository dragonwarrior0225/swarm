"""Night close-ups put off as 'far' (far_defer) though the identity rule called a new man: what a report there would
have been (valid / repeat / bad box / outside), whether the man was got later anyway, by time left and range.
  python far_defer3.py DIRS"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
C = collections.Counter(); rows = []
for d in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        r = json.load(open(f))
        if not r["night"]: continue
        reps = r["truth_reports"]
        rep_t = {}
        for q in reps:
            if q["verdict"] == "valid" and q["who"]: rep_t.setdefault(q["who"]["thief"], q["t"])
        end_t = r["timeline"][-1][0] if r.get("timeline") else 380.0
        seen = set()
        for x in r["reads"]:
            if not x.get("far_defer") or x.get("why") not in ("first", "out of reach", "no look, elsewhere"): continue
            if x.get("p", 0) < 0.6: continue
            k = x.get("true"); rng = math.hypot(x["xy"][0] - x["drone"][0], x["xy"][1] - x["drone"][1])
            if isinstance(k, int):
                if not x.get("inside"): out = "outside (not_threat)"
                elif k in rep_t and rep_t[k] < x["t"]: out = "repeat"
                else: out = "valid"
            else: out = f"bad ({k})"
            late = "last 60 s" if end_t - x["t"] <= 60 else "earlier"
            first = (r["seed"], k) not in seen
            seen.add((r["seed"], k))
            C[("all far-deferred new-man reads", out)] += 1
            if not first: continue
            fate = ""
            if out == "valid": fate = "got later anyway" if k in rep_t else "NEVER reported"
            C[("first per man", late, out, fate)] += 1
            if out == "valid" and k not in rep_t or out != "valid":
                rows.append((str(r["seed"])[:8], k, x["t"], round(end_t - x["t"]), round(rng), round(x["p"], 2), x.get("why"), out, fate, r["threats"]))
for k, v in sorted(C.items(), key=lambda z: str(z)): print(f"   {str(k):80s} {v}")
for x in rows: print("  ", x)
