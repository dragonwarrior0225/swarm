"""Paired three-way comparison on the night development seeds: v100 vs the sweep (v151, mode forced on) vs a candidate.
Dark seeds: c40/fd_v100, fd_v151, fd_<CAND>; dim / moonlit seeds: v100 from c40/always151.json's dirs, al_v151, al_<CAND>.
  python dbg/an1204b/cmp3.py CAND            (e.g. v160; only seeds all three have flown count)"""
import json, os, sys, glob, collections
import numpy as np
os.chdir("/root/swarm_dev")
cand = sys.argv[1]
plan = json.load(open("c40/always151.json"))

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
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, cov=r.get("coverage"), landed=r.get("landed"),
                errors=len(r.get("errors") or []), zooms=sum(1 for x in r.get("reads", [])), fard=sum(1 for x in r.get("reads", []) if x.get("far_defer")))

def block(name, trip, weight=None):
    rows = [(a, b, c) for a, b, c in trip if a is not None and b is not None and c is not None]
    if not rows:
        print(f"{name}: no common seeds"); return
    n = len(rows)
    def tot(i): return sum(r[i]["missed"] for r in rows), sum(r[i]["fa"] for r in rows)
    line = f"{name:22s} n {n:4d}"
    for i, lab in ((0, "v100"), (1, "v151"), (2, cand)):
        m, f = tot(i); line += f" | {lab} missed {m:3d} fa {f:3d} = {m + f:3d}"
    for i, lab in ((0, "v100"), (1, "v151")):
        d = np.array([r[2]["missed"] + r[2]["fa"] - r[i]["missed"] - r[i]["fa"] for r in rows], float)
        se = d.std(ddof=1) / np.sqrt(n) if n > 1 else 0.0
        line += f" | {cand}-{lab} {d.mean():+.3f} +- {se:.3f} (z {d.mean() / max(se, 1e-9):+.1f})"
        if weight and lab == "v100":
            line += f" = {weight * d.mean():+.1f} +- {weight * se:.1f} per 2000"
    print(line)
    for i, lab in ((0, "v100"), (1, "v151"), (2, cand)):
        fk = collections.Counter()
        for r in rows: fk.update(r[i]["fak"])
        print(f"      {lab:5s} FA kinds {dict(fk)}" + (f" | coverage mean {np.mean([r[i]['cov'] for r in rows]):.4f} | not landed {sum(not r[i]['landed'] for r in rows)} | errors {sum(r[i]['errors'] > 0 for r in rows)} | close-ups/seed {np.mean([r[i]['zooms'] for r in rows]):.1f} | far defers/seed {np.mean([r[i]['fard'] for r in rows]):.2f}" if i == 2 else f" | close-ups/seed {np.mean([r[i]['zooms'] for r in rows]):.1f}"))

fd = sorted(os.path.basename(f)[:-5] for f in glob.glob(f"c40/fd_{cand}/*.json"))
block("dark theft", [(res(f"c40/fd_v100/{s}.json"), res(f"c40/fd_v151/{s}.json"), res(f"c40/fd_{cand}/{s}.json")) for s in fd], 80)
for cls, wt, we in (("dim", 80, 120), ("moon", 240, 360)):
    block(f"{cls} theft", [(res(f"c40/{plan['dir'][s]}/{s}.json"), res(f"c40/al_v151/{s}.json"), res(f"c40/al_{cand}/{s}.json")) for s in plan[f"{cls}_theft"]], wt)
    block(f"{cls} empty", [(res(f"c40/{plan['dir'][s]}/{s}.json"), res(f"c40/al_v151/{s}.json"), res(f"c40/al_{cand}/{s}.json")) for s in plan[f"{cls}_empty"]], we)
