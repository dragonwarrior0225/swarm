"""Dev flights of the new night tracker (v218 flags) against the logged flights of the same seeds.
   python3 dbg/an1207/cmp_d218.py [CAND_H1_DIR] [CAND_H3_DIR]"""
import json, os, sys, collections
import numpy as np
os.chdir("/root/swarm_dev")
d1 = sys.argv[1] if len(sys.argv) > 1 else "d218_h1"
d3 = sys.argv[2] if len(sys.argv) > 2 else "d218_h3"
plan = json.load(open("c40/confirm215.json")); h1 = json.load(open("c40/confirm161.json"))
VD = h1["v100_dir"]


def load(f):
    try:
        r = json.load(open(f))
    except Exception:  # noqa: BLE001
        return None
    return r if "truth_reports" in r else None


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid), sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")


sets = [("dark", [(f"h3_v100", "h3_v215", d3, s) for s in plan["dark_theft"]] + [(VD.get(s, "h1_v100"), "h1_v213", d1, s) for s in h1["dark_theft_fresh"]]),
        ("dim", [(VD.get(s, "h1_v100"), "h1_v213", d1, s) for s in h1["dim_theft_fresh"]]),
        ("moon", [(VD.get(s, "h1_v100"), "h1_v213", d1, s) for s in h1["moon_theft_dev"]])]
tot = np.zeros(6); nn = 0; alld = []
print("class | seeds flown | v100 mistakes | stand-off as flown before (v213/v215) missed+FA | new tracker missed+FA | new - before per seed | z | act ms p99 max")
for cls, jobs in sets:
    rows = []
    for d100, dold, dnew, s in jobs:
        a, b, c = load(f"c40/{d100}/{s}.json"), load(f"c40/{dold}/{s}.json"), load(f"c40/{dnew}/{s}.json")
        if a is None or b is None or c is None:
            continue
        rows.append((sum(mist(a)),) + mist(b) + mist(c) + (c.get("act_ms_p99", 0), c.get("act_ms_max", 0), c.get("mode") == "night", int(c["threats"])))
    if not rows:
        print(cls, "nothing yet"); continue
    R = np.array(rows, dtype=float)
    d = (R[:, 3] + R[:, 4]) - (R[:, 1] + R[:, 2])
    z = d.mean() / (d.std(ddof=1) / np.sqrt(len(d)) + 1e-9)
    kinds = collections.Counter()
    print(f"{cls:5s} | {len(R):4d} of {len(jobs):4d} | {int(R[:, 0].sum()):4d} ({R[:, 0].mean():.3f}) | {int(R[:, 1].sum()):3d}+{int(R[:, 2].sum()):3d} = {int(R[:, 1].sum() + R[:, 2].sum()):4d} ({(R[:, 1] + R[:, 2]).mean():.3f})"
          f" | {int(R[:, 3].sum()):3d}+{int(R[:, 4].sum()):3d} = {int(R[:, 3].sum() + R[:, 4].sum()):4d} ({(R[:, 3] + R[:, 4]).mean():.3f}) | {d.mean():+.3f} | {z:+.2f} | {np.percentile(R[:, 5], 99):.0f} {R[:, 6].max():.0f} | night mode {int(R[:, 7].sum())}")
    alld += list(d); nn += len(R)
if alld:
    d = np.array(alld)
    print(f"ALL   | {nn} seeds | new - before per seed {d.mean():+.4f} +- {d.std(ddof=1) / np.sqrt(len(d)):.4f} (z {d.mean() / (d.std(ddof=1) / np.sqrt(len(d))):+.2f})")
