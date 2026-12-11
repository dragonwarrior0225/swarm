"""Per man: was his way in being watched when he stepped in, and in which stage was he reported?
python dbg/n200_phase.py DIR"""
import json, glob, sys, collections
import numpy as np
tab = collections.Counter(); rows = []
for f in sorted(glob.glob(sys.argv[1] + "/*.json")):
    r = json.load(open(f))
    if not r.get("timeline") or "nlog" not in r: continue
    tl = r["timeline"]; nmen = len(tl[0]) - 2
    holes = []   # (t_start, t_end)
    cur = None
    for x in r["nlog"]:
        if x["what"] == "hole": cur = [x["t"], 1e9, x["xy"]]; holes.append(cur)
        elif x["what"] in ("hole done", "hole dropped") and cur is not None: cur[1] = x["t"]; cur = None
    reps = {}
    for tr in r["truth_reports"]:
        # truth_reports rows: find (t, verdict, who)
        pass
    verd = r["truth_reports"]
    for n in range(nmen):
        t_in = next((row[0] for row in tl if row[2 + n] is not None and row[2 + n][3] == 1), None)
        if t_in is None: continue
        xy_in = next(np.array(row[2 + n][:2]) for row in tl if row[2 + n] is not None and row[2 + n][3] == 1)
        dock_d = float(np.hypot(*xy_in))
        watched = any(a <= t_in <= b for a, b, _ in holes)
        late = any(a > t_in for a, b, _ in holes)
        ok = None
        for v in verd:
            if isinstance(v, dict): who, vd, t = v.get("who"), v.get("verdict"), v.get("t")
            else: t, vd, who = v[0], v[1], v[2]
            if vd == "valid" and isinstance(who, dict) and who.get("thief") == n: ok = t
        stage = None
        if ok is not None:
            rep = min((x for x in r["nlog"] if x["what"] == "report"), key=lambda x: abs(x["t"] - ok), default=None)
            stage = rep["stage"] if rep else "?"
            if stage == "lighthouse" and rep.get("hole"): stage = "hole watch"
        key = ("watched at entry" if watched else "hole found later" if late else "hole never found", "reported: " + str(stage) if ok is not None else "MISSED")
        tab[key] += 1
        rows.append((r["seed"][:10], n, round(t_in), round(dock_d), key))
for k, v in sorted(tab.items()): print(f"{v:4d}  {k[0]:20s} {k[1]}")
print("by hole distance from the dock (missed/all):")
for lo, hi in ((30, 60), (60, 90), (90, 120), (120, 170)):
    s = [x for x in rows if lo <= x[3] < hi]
    print(f"  {lo}-{hi} m: {sum(1 for x in s if x[4][1]=='MISSED')}/{len(s)}  watched at entry {sum(1 for x in s if x[4][0]=='watched at entry')}")
print("by entry time (missed/all):")
for lo, hi in ((0, 40), (40, 100), (100, 170), (170, 240)):
    s = [x for x in rows if lo <= x[2] < hi]
    print(f"  {lo}-{hi} s: {sum(1 for x in s if x[4][1]=='MISSED')}/{len(s)}  watched at entry {sum(1 for x in s if x[4][0]=='watched at entry')}")
