"""Men the agent's thermal/day net saw plainly (>= 0.8) while they were still OUTSIDE the fence, before entering:
what became of them, by whether the drone was within their hearing when they stepped in.  python entry.py DIR"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1]
C = collections.Counter(); rows = []
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f))
    if not r["threats"]: continue
    got = {q["who"]["thief"]: q["t"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
    n = "night" if r["night"] else "day"
    for k in range(r["threats"]):
        tl = [(row[0], row[2 + k]) for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None]
        ins = [t for t, m in tl if m[3] == 1]
        if not ins: continue
        t_in = ins[0]
        C[(n, "men who got inside")] += 1
        if k not in got: C[(n, "men who got inside, missed")] += 1
        pre = [w for w in r["wide"] if w["t"] < t_in for m in w["men"] if m[0] == k and m[3] == 0 and len(m) > 6 and m[5] == 0 and m[6] >= 0.8]
        if not pre: continue
        h = r["hear"].get(str(k), {}); fh = h.get("first_hear") or {}
        t_hear = fh.get("t")
        at_entry = t_hear is not None and t_hear <= t_in + 3.0
        dist_in = next((m[6] for t, m in tl if t >= t_in), None)
        key = (n, "seen plainly outside first", "heard at entry" if at_entry else "entered unheard")
        C[key + ("all",)] += 1
        if k not in got: C[key + ("MISSED",)] += 1
        rows.append((n, str(r["seed"])[:8], k, round(t_in - pre[0]["t"], 1), len(pre), at_entry, fh.get("reaction"), fh.get("bolts"), round(dist_in or 0), k in got,
                     round(ins[-1] - ins[0])))
for k in sorted(C): print(k, C[k])
print("missed ones: (when, seed, man, seconds seen before entry, frames, heard at entry, reaction, bolts, drone dist at entry, got, seconds inside)")
for x in rows:
    if not x[9]: print("   ", x)
