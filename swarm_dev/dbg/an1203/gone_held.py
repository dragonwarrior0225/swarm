"""Holds on a ledger man who had already left the scene (v100 funnel logs): what the agent last saw of him."""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
def row_at(tl, t): return min(tl, key=lambda z: abs(z[0] - t))
C = collections.Counter()
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f))
    if not r["threats"] or not r.get("timeline"): continue
    night = "night" if r["night"] else "day"
    reps = r["truth_reports"]
    got = {q["who"]["thief"] for q in reps if q["verdict"] == "valid" and q.get("who")}
    nrep = 0
    for x in r["reads"]:
        if x.get("report"): nrep += 1
        k = x.get("true"); who = x.get("who")
        if x.get("why") is None or x.get("gather") or not isinstance(who, int) or not isinstance(k, int) or not x.get("cands"): continue
        led = [q["who"]["thief"] if q.get("who") else None for q in reps[:nrep]]
        if who >= len(led) or led[who] is None: continue
        j = led[who]
        c = next((c for c in x["cands"] if c[0] == who), None)
        if c is None: continue
        res = "right" if j == k else ("WRONG missed" if k not in got else "wrong got")
        now = row_at(r["timeline"], x["t"]); Rn = now[2 + j] if 2 + j < len(now) else None
        if Rn is not None or res == "right": 
            continue
        then = row_at(r["timeline"], x["t"] - c[3]); Rt = then[2 + j] if 2 + j < len(then) else None
        # when did he leave the scene (last second with a row)?
        last = max((row[0] for row in r["timeline"] if 2 + j < len(row) and row[2 + j] is not None), default=None)
        last_in = max((row[0] for row in r["timeline"] if 2 + j < len(row) and row[2 + j] is not None and row[2 + j][3]), default=None)
        print(night, res, r["seed"] % 10**6, f"t {x['t']:6.1f} why {x['why']:12s} d {c[1]} dist {c[2]:5.1f} dt {c[3]:6.1f} | R last seen: stage {Rt[2] if Rt else None!s:18s} inside {Rt[3] if Rt else None} react {Rt[5] if Rt else None!s:8s} | R last inside at {last_in}, gone at {last} | M stage {now[2+k][2] if now[2+k] else None} react {now[2+k][5] if now[2+k] else None}")
        C[(night, res, Rt[2] if Rt else None, Rt[5] if Rt else None)] += 1
for key in sorted(C, key=str): print(key, C[key])
