"""Paired comparison of two agents on the night development seeds (dirs c40/al_<TAG>, c40/fd_<TAG>), by night class.
  python3 dbg/an1204b/cmp2.py TAG_A TAG_B"""
import json, os, sys, glob, collections
import numpy as np
os.chdir("/root/swarm_dev")
A, B = sys.argv[1], sys.argv[2]
plan = json.load(open("c40/always151.json"))
cls_of = {}
for c in ("dim", "moon"):
    for s in plan[f"{c}_theft"]: cls_of[s] = (c, "theft")
    for s in plan[f"{c}_empty"]: cls_of[s] = (c, "empty")
def res(f):
    try: r = json.load(open(f))
    except Exception: return None
    if "truth_reports" not in r: return None
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    th = int(r.get("threats") or 0)
    fa = collections.Counter(q["verdict"] for q in r["truth_reports"] if q["verdict"] != "valid")
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, cov=r.get("coverage"), landed=bool(r.get("landed")), errors=len(r.get("errors") or []),
                watches=len(r.get("watch_log") or []), zooms=len(r.get("reads", [])))
groups = collections.defaultdict(list)
for pre in ("al", "fd"):
    for f in glob.glob(f"c40/{pre}_{A}/*.json"):
        s = os.path.basename(f)[:-5]; g = f"c40/{pre}_{B}/{s}.json"
        if not os.path.exists(g): continue
        a, b = res(f), res(g)
        if a is None or b is None: continue
        key = ("dark", "theft") if pre == "fd" else cls_of.get(s, ("?", "theft" if a["threats"] else "empty"))
        groups[key].append((s, a, b))
allrows = []
for key in sorted(groups):
    rows = groups[key]; n = len(rows)
    d = np.array([b["missed"] + b["fa"] - a["missed"] - a["fa"] for s, a, b in rows], float)
    se = d.std(ddof=1) / np.sqrt(n) if n > 1 else 0.0
    fa_, fb_ = collections.Counter(), collections.Counter()
    for s, a, b in rows: fa_.update(a["fak"]); fb_.update(b["fak"])
    print(f"{key[0]:5s} {key[1]:5s} n {n:3d} | {A} missed {sum(a['missed'] for s,a,b in rows):3d} fa {sum(a['fa'] for s,a,b in rows):2d} {dict(fa_)} | {B} missed {sum(b['missed'] for s,a,b in rows):3d} fa {sum(b['fa'] for s,a,b in rows):2d} {dict(fb_)}"
          f" | diff {int(d.sum()):+d} {d.mean():+.3f} +- {se:.3f} (z {d.mean()/max(se,1e-9):+.1f}) | seeds changed {int((d!=0).sum())} (better {int((d<0).sum())} worse {int((d>0).sum())})"
          f" | {B}: errors {sum(b['errors']>0 for s,a,b in rows)} not landed {sum(not b['landed'] for s,a,b in rows)} cov {np.mean([b['cov'] for s,a,b in rows]):.4f} zooms {np.mean([b['zooms'] for s,a,b in rows]):.1f} (A {np.mean([a['zooms'] for s,a,b in rows]):.1f})")
    if key[1] == "theft": allrows += rows
if allrows:
    d = np.array([b["missed"] + b["fa"] - a["missed"] - a["fa"] for s, a, b in allrows], float)
    print(f"ALL theft n {len(allrows)}: {A} {sum(a['missed']+a['fa'] for s,a,b in allrows)} -> {B} {sum(b['missed']+b['fa'] for s,a,b in allrows)} | diff {d.mean():+.3f} +- {d.std(ddof=1)/np.sqrt(len(d)):.3f} (z {d.mean()/(d.std(ddof=1)/np.sqrt(len(d))):+.1f})")
