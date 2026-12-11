"""Audit of the half-hidden ("partial") veto and the other vetoes that stop a close-up report (deferred / unsure), day
or night, on v100 logs: what a report at that close-up would have been, and whether the man was got later anyway.
  python partial_audit.py day|night [DIRS]"""
import json, glob, os, sys, collections, math
os.chdir("/root/swarm_dev")
when = sys.argv[1]; dirs = (sys.argv[2] if len(sys.argv) > 2 else "a100,f5_v100,f6_v100,h5_v100").split(",")
seen = set(); C = collections.Counter(); ex = collections.defaultdict(list); nseeds = 0
for d in dirs:
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if not r["threats"] or r["night"] != (when == "night"): continue
        nseeds += 1
        rep_t = {}
        for q in r["truth_reports"]:
            if q["verdict"] == "valid" and q["who"]: rep_t.setdefault(q["who"]["thief"], q["t"])
        firstp = set()
        for x in r["reads"]:
            for flag in ("partial", "deferred", "unsure", "far_defer", "odd", "early", "veto"):
                if not x.get(flag): continue
                k = x.get("true")
                if isinstance(k, int):
                    if not x.get("inside"): out = "outside"
                    elif k in rep_t and rep_t[k] < x["t"]: out = "already reported (repeat)"
                    else: out = "valid"
                else: out = f"bad box ({k})"
                C[(flag, "reads", out)] += 1
                if (flag, k) in firstp or not isinstance(k, int): 
                    if not isinstance(k, int): ex[(flag, out)].append((s[:8], x["t"], round(x.get("p", 0), 2), x.get("why")))
                    continue
                firstp.add((flag, k))
                if out == "valid":
                    fate = "got later" if k in rep_t else "NEVER reported"
                    C[(flag, "men (first such read)", out, fate, x.get("why"))] += 1
                    if fate == "NEVER reported": ex[(flag, fate)].append((s[:8], k, x["t"], round(x.get("p", 0), 2), x.get("why")))
print(when, "theft seeds", nseeds)
for k, v in sorted(C.items(), key=lambda z: str(z)): print(f"   {str(k):90s} {v}")
for k, v in ex.items(): print(k, len(v), v[:12])
