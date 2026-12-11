"""For every report decision (read with who None that became a report), find earlier reports made from far (> FAR m)
whose placed xy is within R of this read's xy, within T s. Count truth: repeat of that man vs a new man."""
import json, glob, sys, math, collections
dirs = sys.argv[1].split(","); FAR = float(sys.argv[2]); R = float(sys.argv[3]); T = float(sys.argv[4])
when = sys.argv[5] if len(sys.argv) > 5 else "night"
C = collections.Counter(); ex = []
for d in dirs:
    for f in glob.glob(f"c40/{d}/*.json"):
        r = json.load(open(f))
        if when != "all" and r["night"] != (when == "night"): continue
        reps = r["truth_reports"]
        # match reads to reports by time: the report follows its read within ~1.5 s
        reads = [x for x in r["reads"] if "who" in x and x["who"] is None]
        rep_reads = []
        for q in reps:
            cand = [x for x in reads if 0 <= q["t"] - x["t"] <= 2.0]
            if cand: rep_reads.append((q, max(cand, key=lambda x: x["t"])))
        for i, (q, x) in enumerate(rep_reads):
            prior = []
            for q0, x0 in rep_reads[:i]:
                dist0 = math.hypot(x0["xy"][0] - x0["drone"][0], x0["xy"][1] - x0["drone"][1])
                if dist0 < FAR: continue
                if x["t"] - x0["t"] > T: continue
                if math.hypot(x["xy"][0] - x0["xy"][0], x["xy"][1] - x0["xy"][1]) > R: continue
                prior.append((q0, x0))
            if not prior: continue
            same = any(q0["who"] and q["who"] and q0["who"]["thief"] == q["who"]["thief"] for q0, x0 in prior)
            C[(q["verdict"], "same man as far prior" if same else "other")] += 1
            if len(ex) < 0: ex.append((r["seed"], q["t"], q["verdict"]))
print(dirs, f"far>{FAR} R{R} T{T}", dict(C))
