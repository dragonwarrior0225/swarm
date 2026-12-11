"""no_object / wrong_class / not_threat reports of several dirs with their close-up truth.  python noobj2.py DIRS"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
def iou(p, q):
    w = max(0, min(p[2], q[2]) - max(p[0], q[0])); h = max(0, min(p[3], q[3]) - max(p[1], q[1]))
    u = (p[2]-p[0])*(p[3]-p[1]) + (q[2]-q[0])*(q[3]-q[1]) - w*h
    return w*h/u if u > 0 else 0
nrep = collections.Counter(); rows = []; nseed = collections.Counter()
for d in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{d}/*.json")):
        r = json.load(open(f))
        if not r["threats"]: continue
        nseed[r["night"]] += 1
        reps = r["truth_reports"]; paths = r.get("rep_paths") or [None] * len(reps)
        got = {q["who"]["thief"] for q in reps if q["verdict"] == "valid" and q["who"]}
        reads = [x for x in r["reads"] if x.get("report")]
        for i, q in enumerate(reps):
            p = paths[i] if i < len(paths) else None
            nrep[(r["night"], (p[0] if isinstance(p, (list, tuple)) else str(p)) + ("|" + str(p[2]) if isinstance(p, (list, tuple)) and len(p) > 2 else ""), q["verdict"])] += 1
            if q["verdict"] in ("valid", "repeat"): continue
            rows.append((r["night"], str(r["seed"]), q, p, r["threats"], r["missed"], r["fa"], sorted(got)))
print("theft seeds", dict(nseed))
for k, v in sorted(nrep.items(), key=lambda z: str(z)): print("  ", k, v)
for x in rows:
    q = dict(x[2]); 
    print("NIGHT" if x[0] else "DAY", x[1], "path", x[3], "crew", x[4], "missed", x[5], "fa", x[6], "got", x[7]); print("      ", {k: (round(v, 2) if isinstance(v, float) else v) for k, v in q.items()})
