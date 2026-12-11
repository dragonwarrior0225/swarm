"""Offline: an "elsewhere" veto on holds.  A confirmed sighting put down as reported man k, standing further from where
k was last seen (the agent's own last_xy) than R0 + V*dt, both standing: called another man instead.
Counts right holds turned into repeats against wrong holds turned into finds.  Clean seeds weighted W_CLEAN.
  python3 elsewhere.py [DIR,DIR]"""
import json, glob, os, sys, math, collections
os.chdir("/root/swarm_dev")
dirs = (sys.argv[1] if len(sys.argv) > 1 else "fn_v100").split(",")
W_CLEAN = float(os.environ.get("W_CLEAN", 7.5))
rows = []
for D in dirs:
  for f in sorted(glob.glob(f"c40/{D}/*.json")):
    r = json.load(open(f)); night = r["night"]
    wgt = 1.0 if (r["missed"] + r["fa"]) > 0 else W_CLEAN
    reps = r["truth_reports"]
    rep_t = {}
    for q in reps:
        if q["verdict"] == "valid" and q["who"]: rep_t.setdefault(q["who"]["thief"], q["t"])
    tl = {int(round(row[0])): row for row in r["timeline"]}
    def at(k, t):
        row = tl.get(int(round(t)))
        if row is None or k is None or len(row) <= 2 + k or row[2 + k] is None: return None
        return row[2 + k]
    def speed(k, t):
        a, b = at(k, t - 3), at(k, t)
        if a is None or b is None: return None
        return math.hypot(a[0] - b[0], a[1] - b[1]) / 3.0
    for x in r["reads"]:
        who = x.get("who")
        if not isinstance(who, int): continue
        k = x.get("true")
        if not isinstance(k, int): continue
        c = next((c for c in x.get("cands", []) if c[0] == who), None)
        if c is None: continue
        made = [q for q in reps if q["t"] <= x["t"] + 0.05]
        led = made[who] if who < len(made) else None
        j = led["who"]["thief"] if led and led.get("who") else None
        right = (j == k)
        # was the sighting's man already reported (then calling him new = repeat), else a find
        already = k in rep_t and rep_t[k] < x["t"] - 0.3
        dist, dt = c[2], c[3]
        sk = speed(k, x["t"]); sj = speed(j, x["t"] - dt) if j is not None else None
        rows.append(dict(night=night, w=wgt, right=right, already=already, dist=dist, dt=dt, why=x.get("why"), d=c[1],
                         sk=sk, sj=sj, inside=bool(x.get("inside")), missed=k not in rep_t))
for night in (False, True):
    R = [x for x in rows if x["night"] == night]
    print("==== NIGHT" if night else "==== DAY", "holds:", len(R), "weighted", round(sum(x["w"] for x in R)),
          "| man already reported (right to hold):", round(sum(x["w"] for x in R if x["already"])), "| not yet reported (wrong hold):", round(sum(x["w"] for x in R if not x["already"])))
    for cond in ("any", "both standing (truth)"):
        print("  ", cond)
        for R0, V in ((10, 0.3), (10, 0.45), (15, 0.45), (15, 0.6), (20, 0.5), (20, 0.75), (25, 1.0), (30, 1.0)):
            sel = [x for x in R if x["dist"] > R0 + V * x["dt"] and x["inside"]
                   and (cond == "any" or (x["sk"] is not None and x["sk"] < 0.5 and x["sj"] is not None and x["sj"] < 0.5))]
            rep = sum(x["w"] for x in sel if x["already"]); find = sum(x["w"] for x in sel if not x["already"])
            findm = len({id(x) for x in sel if not x["already"] and x["missed"]})
            cl = sum(1 for x in sel if x["why"] == "close look")
            print(f"     R0 {R0:2d} V {V:.2f}: vetoed {len(sel):3d}  -> repeats (weighted) {rep:6.1f}   finds {find:5.1f} (decisions on men finally missed {findm})   close looks among them {cl}")
