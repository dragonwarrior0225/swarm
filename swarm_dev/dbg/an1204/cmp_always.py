"""Development run: v151 with the dark mode forced on every night (c40/al_v151) vs v100, on the dim dev seeds and a sample of
moonlit dev seeds (plan c40/always151.json).  Paired, by class and by the colour-frame brightness the agent measured.
  python cmp_always.py [DIR]         (FORCE=1 to read before the run is complete)"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
D = sys.argv[1] if len(sys.argv) > 1 else "al_v151"
plan = json.load(open("c40/always151.json")); lux = json.load(open("c40/moon_lux.json"))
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
    ds = r.get("dark_stats") or []
    return dict(threats=th, missed=th - len(valid), fa=sum(fa.values()), fak=fa, cov=r.get("coverage"), landed=r.get("landed"), errors=len(r.get("errors") or []),
                bright=float(np.median(ds)) if ds else None, dark=r.get("dark"))
allseeds = plan["dim_theft"] + plan["dim_empty"] + plan["moon_theft"] + plan["moon_empty"]
done = sum(os.path.exists(f"c40/{D}/{s}.json") for s in allseeds)
print(f"{D}: {done} of {len(allseeds)} finished")
if done < len(allseeds) and not os.environ.get("FORCE"):
    sys.exit(0)
def block(name, seeds, weight=None):
    rows = [(s, res(f"c40/{plan['dir'][s]}/{s}.json"), res(f"c40/{D}/{s}.json")) for s in seeds]
    rows = [(s, b, c) for s, b, c in rows if b is not None and c is not None]
    if not rows:
        return None
    d = np.array([c["missed"] + c["fa"] - b["missed"] - b["fa"] for s, b, c in rows], float)
    se = d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else 0.0
    fb, fc = collections.Counter(), collections.Counter()
    for s, b, c in rows:
        fb.update(b["fak"]); fc.update(c["fak"])
    cov = np.array([c["cov"] for s, b, c in rows if c["cov"] is not None], float)
    line = (f"{name:34s} n {len(rows):4d} | v100 missed {sum(b['missed'] for s, b, c in rows):3d} fa {sum(b['fa'] for s, b, c in rows):3d} | cand missed {sum(c['missed'] for s, b, c in rows):3d} fa {sum(c['fa'] for s, b, c in rows):3d}"
            f" | diff {int(d.sum()):+4d}  {d.mean():+.3f} +- {se:.3f} /seed (z {d.mean() / max(se, 1e-9):+.2f})")
    if weight:
        line += f" | {weight * d.mean():+.1f} +- {weight * se:.1f} per 2000"
    print(line)
    return rows, fb, fc, cov
for cls, wt, we in (("dim", 400 * 0.2, 600 * 0.2), ("moon", 400 * 0.6, 600 * 0.6)):
    print()
    out = block(f"{cls} theft", plan[f"{cls}_theft"], wt)
    if out:
        rows, fb, fc, cov = out
        print(f"   FA kinds v100 {dict(fb)} | cand {dict(fc)} | coverage mean {cov.mean():.4f} min {cov.min():.3f} | not landed {sum(not c['landed'] for s, b, c in rows)} | errors {sum(c['errors'] > 0 for s, b, c in rows)} | mode on in {sum(bool(c['dark']) for s, b, c in rows)}")
        block(f"   {cls} lone", [s for s, b, c in rows if b["threats"] == 1]); block(f"   {cls} crew", [s for s, b, c in rows if b["threats"] >= 2])
        block(f"   {cls} v100-mistake seeds", [s for s, b, c in rows if b["missed"] + b["fa"] > 0]); block(f"   {cls} v100-clean seeds", [s for s, b, c in rows if b["missed"] + b["fa"] == 0])
    block(f"{cls} empty", plan[f"{cls}_empty"], we)
print("\nby the colour-frame brightness the agent measured (theft seeds, dim + moonlit):")
rows = [(s, res(f"c40/{plan['dir'][s]}/{s}.json"), res(f"c40/{D}/{s}.json")) for s in plan["dim_theft"] + plan["moon_theft"]]
rows = [(s, b, c) for s, b, c in rows if b is not None and c is not None and c["bright"] is not None]
for lo, hi in ((0.0, 0.18), (0.18, 0.21), (0.21, 0.25), (0.25, 0.30), (0.30, 0.36), (0.36, 0.45), (0.45, 9)):
    sel = [(s, b, c) for s, b, c in rows if lo <= c["bright"] < hi]
    if sel:
        d = np.array([c["missed"] + c["fa"] - b["missed"] - b["fa"] for s, b, c in sel], float)
        print(f"   brightness {lo:.2f}-{hi:.2f}: n {len(sel):4d} | v100 {sum(b['missed'] + b['fa'] for s, b, c in sel):3d} ({np.mean([b['missed'] + b['fa'] for s, b, c in sel]):.3f}/seed) -> cand {sum(c['missed'] + c['fa'] for s, b, c in sel):3d} | diff {d.mean():+.3f} +- {d.std(ddof=1) / np.sqrt(len(d)) if len(d) > 1 else 0:.3f}")
