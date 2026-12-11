"""Ceiling of single-frame group reports: for each missed man of v100 (funnel logs), how near he stood to a crew mate at
the time that mate was validly reported, whether he was inside then, and whether the wide frames around that time showed
him (detected by the agent's own net).  python group_ceiling.py [DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "fn_v100"
def man_at(tl, t, k):
    row = min(tl, key=lambda z: abs(z[0] - t))
    m = row[2 + k] if 2 + k < len(row) else None
    return m, row
BINS = ((0, 3), (3, 6), (6, 10), (10, 20), (20, 40), (40, 999))
out = {True: collections.Counter(), False: collections.Counter()}
tot = collections.Counter(); wide_seen = {True: collections.Counter(), False: collections.Counter()}
rep_near = {True: collections.Counter(), False: collections.Counter()}
for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f))
    if not r["threats"] or not r.get("timeline"): continue
    night = bool(r["night"])
    reps = r["truth_reports"]
    got = {q["who"]["thief"] for q in reps if q["verdict"] == "valid" and q.get("who")}
    nmen = max(len(row) - 2 for row in r["timeline"])
    missed = [k for k in range(nmen) if k not in got and any(len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3] for row in r["timeline"])]
    for k in missed:
        tot[night] += 1
        best = None
        for q in reps:
            if q["verdict"] != "valid" or not q.get("who"): continue
            m, row = man_at(r["timeline"], q["t"], k)
            mate, _ = man_at(r["timeline"], q["t"], q["who"]["thief"])
            if m is None or mate is None: continue
            d = math.hypot(m[0] - mate[0], m[1] - mate[1])
            cand = (d, bool(m[3]), q["t"], m[2], m[5])
            if m[3] and (best is None or d < best[0]): best = cand
        if best is None:
            out[night]["no mate reported while he was inside"] += 1; continue
        b = next(b for b in BINS if b[0] <= best[0] < b[1])
        out[night][f"nearest reported mate {b[0]}-{b[1]} m"] += 1
        # was he in a wide frame within 2 s of that report, and detected?
        fr = [w for w in r["wide"] if abs(w["t"] - best[2]) <= 2.0]
        seen = [m for w in fr for m in w["men"] if m[0] == k and m[3]]
        det = [m for m in seen if m[5] == 0 and m[6] >= 0.6 and m[7] >= 0.5]
        key = "detected >=0.6 IoU>=0.5" if det else ("in frame, not detected" if seen else "not in a wide frame")
        if best[0] < 10: wide_seen[night][(f"{b[0]}-{b[1]} m", key)] += 1
for night in (False, True):
    print("==== NIGHT" if night else "==== DAY", "missed men (inside at some time):", tot[night])
    for key in sorted(out[night]): print(f"   {key:45s} {out[night][key]}")
    for key in sorted(wide_seen[night]): print("      ", key, wide_seen[night][key])
