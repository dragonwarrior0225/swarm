"""First wrong hold of each finally missed man, in detail (funnel logs).  python3 ident3.py [DIR] [max]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
MAXP = int(sys.argv[2]) if len(sys.argv) > 2 else 40
def pos(r, k, t):
    best = None
    for row in r["timeline"]:
        if len(row) > 2 + k and row[2 + k] is not None:
            if best is None or abs(row[0] - t) < abs(best[0] - t): best = (row[0], row[2 + k], row[1])
    return best
rows = []
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f)); reps = r["truth_reports"]
    first = {q["who"]["thief"]: q for q in reps if q["verdict"] == "valid" and q["who"]}
    seen = set()
    for x in r["reads"]:
        k = x.get("true")
        if not isinstance(k, int) or not x.get("inside") or k in first or k in seen: continue
        if not isinstance(x.get("who"), int): continue
        made = [q for q in reps if q["t"] <= x["t"] + 0.05]
        led = made[x["who"]] if x["who"] < len(made) else None
        j = led["who"]["thief"] if led and led.get("who") else None
        seen.add(k)
        a = pos(r, k, x["t"]); b = pos(r, j, x["t"]) if j is not None else None
        sep = math.hypot(a[1][0] - b[1][0], a[1][1] - b[1][1]) if a and b else None
        # where the agent thought man j was (cands row for who)
        c = next((c for c in x.get("cands", []) if c[0] == x["who"]), None)
        nth = [l for l in x.get("labs", []) if l[0] == "thief"]
        cen = lambda l: math.hypot((l[2] + l[4]) / 2 - 320, (l[3] + l[5]) / 2 - 240)
        box = x.get("box")
        def iou(p, q):
            w = max(0, min(p[2], q[2]) - max(p[0], q[0])); h = max(0, min(p[3], q[3]) - max(p[1], q[1]))
            u = (p[2]-p[0])*(p[3]-p[1]) + (q[2]-q[0])*(q[3]-q[1]) - w*h
            return w*h/u if u > 0 else 0
        covis = sum(1 for w in r["wide"] if abs(w["t"] - x["t"]) <= 30 and j is not None and {m[0] for m in w["men"]} >= {k, j})
        rows.append(dict(night=r["night"], crew=r["threats"], seed=str(r["seed"])[:8], k=k, j=j, led_verdict=led["verdict"] if led else None,
                         t=x["t"], since=None if led is None else round(x["t"] - led["t"], 1), sep=None if sep is None else round(sep, 1),
                         why=x.get("why"), p_same=x.get("p_same"), cand=c, p=x.get("p"),
                         men_in_image=[(l[1], round(l[5] - l[3]), round(cen(l))) for l in nth], covis=covis,
                         stage_k=a[1][5] or a[1][2] if a else None, stage_j=(b[1][5] or b[1][2]) if b else None,
                         drone_rng=round(math.hypot(a[1][0] - x["drone"][0], a[1][1] - x["drone"][1])) if a else None))
for night in (False, True):
    R = [x for x in rows if x["night"] == night]
    print("==== NIGHT" if night else "==== DAY", "missed men with a wrong hold:", len(R))
    print("  why:", collections.Counter(x["why"] for x in R))
    print("  ledger entry was:", collections.Counter(x["led_verdict"] for x in R))
    print("  2+ men in the image:", sum(len(x["men_in_image"]) >= 2 for x in R), " reported man j himself in the image:", sum(any(m[0] == x["j"] for m in x["men_in_image"]) for x in R))
    for lo, hi in ((0, 4), (4, 10), (10, 25), (25, 1e9)):
        print(f"  true separation {lo}-{hi} m:", sum(1 for x in R if x["sep"] is not None and lo <= x["sep"] < hi))
    for lo, hi in ((0, 5), (5, 30), (30, 90), (90, 1e9)):
        print(f"  since j's report {lo}-{hi} s:", sum(1 for x in R if x["since"] is not None and lo <= x["since"] < hi))
    for x in R[:MAXP]:
        print("   ", {k: v for k, v in x.items() if k not in ("night",)})
