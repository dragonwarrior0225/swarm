"""Night mistakes per 2000 seeds re-weighted to the simulator's crew mix (theft.py CREW), v100 vs v223, on the 700 fresh
theft nights of c40/confirm223.json.   python3 dbg/an1208/reweight.py"""
import json, os, collections
import numpy as np
os.chdir("/root/swarm_dev")
CREW = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
plan = json.load(open("c40/confirm223.json"))


def load(f):
    r = json.load(open(f))
    return r


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid) + sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")


rows = []
for st in ("stage1_theft", "stage2_theft"):
    for s in plan[st]:
        b215, c = load(f"c40/k215_t/{s}.json"), load(f"c40/k223_t/{s}.json")
        dark = b215.get("mode") == "night"
        b = load(f"c40/k100_t/{s}.json") if dark else b215
        rows.append(dict(st=st[:6], n=int(c["threats"]), dark=dark, b=mist(b), c=mist(c), b215=mist(b215)))


def est(sel, key):
    """Re-weighted mistakes per theft night and its standard error (stratified by crew size)."""
    m, v = 0.0, 0.0
    for k, w in CREW.items():
        x = np.array([r[key] for r in sel if r["n"] == k], float)
        if len(x) == 0:
            continue
        m += w * x.mean()
        v += w * w * (x.var(ddof=1) / len(x) if len(x) > 1 else x.mean() ** 2)
    return m, v ** 0.5


def dif(sel, a, b):
    m, v = 0.0, 0.0
    for k, w in CREW.items():
        x = np.array([r[a] - r[b] for r in sel if r["n"] == k], float)
        if len(x) == 0:
            continue
        m += w * x.mean()
        v += w * w * (x.var(ddof=1) / len(x) if len(x) > 1 else x.mean() ** 2)
    return m, v ** 0.5


print("crew mix of the test:", dict(sorted(collections.Counter(r["n"] for r in rows).items())), "| simulator:", CREW)
for name, sel in (("ALL 700", rows), ("stage 1", [r for r in rows if r["st"] == "stage1"]), ("stage 2", [r for r in rows if r["st"] == "stage2"]),
                  ("dark", [r for r in rows if r["dark"]]), ("dim/moonlit", [r for r in rows if not r["dark"]])):
    (mb, sb), (mc, sc), (md, sd) = est(sel, "b"), est(sel, "c"), dif(sel, "c", "b")
    print(f"  {name:12s} per 2000 (400 theft nights): v100 {400 * mb:5.1f} +- {400 * sb:4.1f} | v223/v228 {400 * mc:5.1f} +- {400 * sc:4.1f} | difference {400 * md:+6.1f} +- {400 * sd:4.1f}")
print("per crew size (mistakes per theft night):")
for k in CREW:
    sel = [r for r in rows if r["n"] == k]
    print(f"  crew {k}: nights {len(sel):3d} | v100 {np.mean([r['b'] for r in sel]):.3f} | v223 {np.mean([r['c'] for r in sel]):.3f} | share of v223 night mistakes at the natural mix {CREW[k] * np.mean([r['c'] for r in sel]) / est(rows, 'c')[0]:.0%}")
