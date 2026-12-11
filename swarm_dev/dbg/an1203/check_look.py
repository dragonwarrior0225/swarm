"""Would a look back at the held man's last seen place settle identity?  For every hold of v100 in the funnel logs:
where the held (ledger) man truly was at that moment, relative to his last seen place A; and how far A was from the drone.
  python check_look.py [DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
def man_at(tl, t, k):
    row = min(tl, key=lambda z: abs(z[0] - t))
    return row[2 + k] if 2 + k < len(row) else None
C = collections.Counter(); ex = []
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
        if who >= len(led): continue
        j = led[who]
        c = next((c for c in x["cands"] if c[0] == who), None)
        if c is None or j is None: continue
        res = "right" if j == k else ("WRONG missed" if k not in got else "wrong got")
        A = c[8]; dist = c[2]; dt = c[3]
        Rm = man_at(r["timeline"], x["t"], j)
        if Rm is None:
            C[(night, res, "held man gone from the scene")] += 1; continue
        moved = math.hypot(Rm[0] - A[0], Rm[1] - A[1])
        dA = math.hypot(A[0] - x["drone"][0], A[1] - x["drone"][1])
        far = "B<7m from A" if dist < 7 else "B>=7m from A"
        near = "R within 4 m of A" if moved < 4 else ("R 4-8 m from A" if moved < 8 else "R moved on")
        rng = "A<50m" if dA < 50 else ("A 50-80m" if dA < 80 else "A>80m")
        C[(night, res, far, near, rng)] += 1
        C[(night, res, far, near)] += 1
for key in sorted(C, key=str):
    if len(key) == 4 or len(key) == 3: print(key, C[key])
print()
for key in sorted(C, key=str):
    if len(key) == 5 and key[2] == "B>=7m from A": print(key, C[key])
