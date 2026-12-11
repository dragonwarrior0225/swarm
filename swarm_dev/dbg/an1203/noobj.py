"""Reports judged no_object / wrong_class / not_threat in funnel logs: the reported box against the truth boxes of its
close-up.  python noobj.py [DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
def iou(p, q):
    w = max(0, min(p[2], q[2]) - max(p[0], q[0])); h = max(0, min(p[3], q[3]) - max(p[1], q[1]))
    u = (p[2]-p[0])*(p[3]-p[1]) + (q[2]-q[0])*(q[3]-q[1]) - w*h
    return w*h/u if u > 0 else 0
C = collections.Counter(); rows = []
nrep = collections.Counter()
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f))
    reps = r["truth_reports"]
    reads = [x for x in r["reads"] if x.get("report")]
    if len(reads) != len(reps):
        C["count mismatch"] += 1; continue
    got = {q["who"]["thief"] for q in reps if q["verdict"] == "valid" and q["who"]}
    for x, q in zip(reads, reps):
        nrep[(r["night"], q["verdict"])] += 1
        if q["verdict"] in ("valid", "repeat"): continue
        box = x.get("box")
        if x.get("refined") and x.get("ref"): box = x["ref"][0]
        labs = x.get("labs", [])
        best = max(((iou(box, l[2:6]), l) for l in labs), default=(0.0, None), key=lambda z: z[0]) if box else (0.0, None)
        l = best[1]
        desc = None
        if l is not None:
            desc = dict(kind=l[0], id=l[1], iou=round(best[0], 2), truth=[round(v) for v in l[2:6]], inside=l[6])
        k = x.get("true")
        rows.append(dict(night=r["night"], seed=str(r["seed"])[:8], t=x["t"], verdict=q["verdict"], p=x.get("p"), box=[round(v) for v in box] if box else None,
                         raw=[round(v) for v in x["box"]] if x.get("box") else None, refq=(x.get("ref") or [None, None])[1], refined=bool(x.get("refined")),
                         best=desc, n_labs=[(l2[0], l2[1]) for l2 in labs], true=k, later_valid=(k in got) if isinstance(k, int) else None,
                         dep=x.get("dep"), rng=round(math.hypot(x["xy"][0] - x["drone"][0], x["xy"][1] - x["drone"][1])) if x.get("xy") else None,
                         why=x.get("why"), runner=x.get("runner"), fused=x.get("fused")))
print("reports by verdict:", dict(nrep), dict(C))
for night in (False, True):
    R = [x for x in rows if x["night"] == night]
    print("==== NIGHT" if night else "==== DAY", len(R))
    for x in R: print("   ", {k: v for k, v in x.items() if k != "night"})
