"""Report close-ups: the reported box's size against a standing man's at that range, by verdict (funnel logs).
  python boxsize.py DIR[,DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
F = 240.0 / (math.tan(math.radians(7.5)) * 480 / math.hypot(640, 480))
rows = []
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        reps = r["truth_reports"]
        reads = [x for x in r["reads"] if x.get("report")]
        if len(reads) != len(reps): continue
        for x, q in zip(reads, reps):
            box = x.get("box")
            if x.get("refined") and x.get("ref"): box = x["ref"][0]
            if not box or x.get("dep") is None or not x.get("xy"): continue
            g = math.hypot(x["xy"][0] - x["drone"][0], x["xy"][1] - x["drone"][1])
            slant = max(5.0, g / max(0.2, math.cos(math.radians(x["dep"]))))
            exp = F * 1.75 / slant
            w, h = box[2] - box[0], box[3] - box[1]
            rows.append((r["night"], q["verdict"], h / exp, w / exp, max(w, h) / exp, x.get("p"), round(slant), [round(v) for v in box], str(r["seed"])[:8], x["t"]))
for night in (False, True):
    R = [x for x in rows if x[0] == night]
    print("==== NIGHT" if night else "==== DAY", len(R), collections.Counter(x[1] for x in R))
    for lo, hi in ((0, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.5), (0.5, 0.7), (0.7, 0.9), (0.9, 1.2), (1.2, 9)):
        S = [x for x in R if lo <= x[4] < hi]
        print(f"   longer side / standing height {lo:4.2f}-{hi:4.2f}: {len(S):4d}", dict(collections.Counter(x[1] for x in S)))
    for x in R:
        if x[1] not in ("valid", "repeat"): print("     ", x[1], "h/exp %.2f w/exp %.2f p %s slant %s box %s seed %s t %s" % (x[2], x[3], x[5], x[6], x[7], x[8], x[9]))
