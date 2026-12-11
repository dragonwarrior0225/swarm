"""'no look' holds (a sighting put down by place as a man reported without a look) in v133+ logs: right or wrong, by
distance from his last place and time since.  python nolook.py DIRS"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
C = collections.Counter(); ex = []
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"]: continue
        reps = r["truth_reports"]
        got = {q["who"]["thief"] for q in reps if q["verdict"] == "valid" and q.get("who")}
        # ledger truth in report order (thermal reports and close-up reports interleaved by time)
        led = [q["who"]["thief"] if q.get("who") else None for q in reps]
        times = [q["t"] for q in reps]
        for x in r["reads"]:
            if x.get("why") not in ("no look", "no look, elsewhere") or x.get("gather"): continue
            k = x.get("true")
            if not isinstance(k, int): 
                C[("box not on a thief", x["why"])] += 1; continue
            who = x.get("who")
            c = (x.get("cands") or [None])
            if x["why"] == "no look" and isinstance(who, int):
                n_made = sum(1 for t in times if t <= x["t"] + 0.05)
                j = led[who] if who < n_made else "?"
                cc = next((q for q in c if q and q[0] == who), None)
                dist, dt = (cc[2], cc[3]) if cc else (None, None)
                res = "right" if j == k else ("WRONG, man missed" if k not in got else "wrong, man got later")
                db = "?" if dist is None else ("<3 m" if dist < 3 else "3-5 m" if dist < 5 else "5-8 m" if dist < 8 else "8-12 m" if dist < 12 else "12+ m")
                tb = "?" if dt is None else ("<2 s" if dt < 2 else "2-10 s" if dt < 10 else "10-60 s" if dt < 60 else "60+ s")
                C[("hold", res)] += 1; C[("hold", db, res)] += 1; C[("hold by dt", tb, res)] += 1
                near_rule = dist is not None and dist > 5.0 + 2.0 * dt
                C[("hold, new 5m+2m/s rule says elsewhere" if near_rule else "hold, rule keeps", res)] += 1
                if res != "right": ex.append((str(r["seed"])[:8], x["t"], who, j, k, dist, dt))
            else:
                C[("not held", x["why"], "report" if x.get("report") else "other")] += 1
for key in sorted(C, key=str): print("  ", key, C[key])
print(ex[:20])
