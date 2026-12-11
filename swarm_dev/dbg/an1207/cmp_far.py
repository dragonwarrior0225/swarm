"""Dev test of the far wait on non-dark nights (c40/devFar.json): a candidate run against v100's own logs.
  python3 dbg/an1207/cmp_far.py dfar_v160 [OTHER_DIR ...]"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/devFar.json")); VD = plan["v100_dir"]
W = dict(moon=239.4, dim=80.2, empty=480.0)     # empties: the non-dark share of the 600 night empties

def res(f):
    try:
        r = json.load(open(f))
    except Exception:
        return None
    if "truth_reports" not in r:
        return None
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    th = int(r.get("threats") or 0)
    fa = collections.Counter(q["verdict"] for q in r["truth_reports"] if q["verdict"] != "valid")
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, cov=r.get("coverage"), landed=bool(r.get("landed")), zooms=len(r.get("reads", [])))

for D in sys.argv[1:]:
    print(f"===== {D}")
    total, var = 0.0, 0.0
    for g in ("moon", "dim", "empty"):
        rows = [(res(f"c40/{VD[s]}/{s}.json"), res(f"c40/{D}/{s}.json")) for s in plan[g]]
        rows = [(b, c) for b, c in rows if b is not None and c is not None]
        n = len(rows)
        if n < 2:
            print(f"{g}: {n} of {len(plan[g])} flown"); continue
        d = np.array([c["missed"] + c["fa"] - b["missed"] - b["fa"] for b, c in rows], float)
        se = d.std(ddof=1) / np.sqrt(n)
        fb, fc = collections.Counter(), collections.Counter()
        for b, c in rows:
            fb.update(b["fak"]); fc.update(c["fak"])
        print(f"{g:6s} n {n:3d}/{len(plan[g])} | v100 missed {sum(b['missed'] for b, c in rows):3d} fa {sum(b['fa'] for b, c in rows):2d} {dict(fb)} | cand missed {sum(c['missed'] for b, c in rows):3d} fa {sum(c['fa'] for b, c in rows):2d} {dict(fc)}"
              f" | diff {int(d.sum()):+d} {d.mean():+.3f} +- {se:.3f} (z {d.mean() / max(se, 1e-9):+.1f}) | better {int((d < 0).sum())} worse {int((d > 0).sum())} -> {W[g] * d.mean():+.1f} +- {W[g] * se:.1f} per 2000"
              f" | coverage {np.mean([c['cov'] for b, c in rows]):.4f} | landed {sum(c['landed'] for b, c in rows)}/{n} | close-ups {np.mean([c['zooms'] for b, c in rows]):.1f} (v100 {np.mean([b['zooms'] for b, c in rows]):.1f})")
        total += W[g] * d.mean(); var += (W[g] * se) ** 2
    print(f"=> non-dark nights TOTAL {total:+.1f} +- {np.sqrt(var):.1f} mistakes per 2000 seeds (z {total / max(np.sqrt(var), 1e-9):+.2f})")
