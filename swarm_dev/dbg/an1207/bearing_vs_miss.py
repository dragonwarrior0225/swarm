"""Dark-night flights of the stand-off patrol (h3 v215, h1 v213): mistakes per seed by where the watching point lay, seen
from the way in (compass bearing; 0 = the drone watched from the north).   python3 dbg/an1207/bearing_vs_miss.py"""
import json, os, collections, sys
import numpy as np
os.chdir("/root/swarm_dev")
plan = json.load(open("c40/confirm215.json")); h1 = json.load(open("c40/confirm161.json"))
def load(f):
    try:
        r = json.load(open(f))
    except Exception:
        return None
    return r if "truth_reports" in r else None
def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid), sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")
sets = [("h3_v100", "h3_v215", plan["dark_theft"]), ("h1_v100", "h1_v213", h1["dark_theft_fresh"])]
if len(sys.argv) > 1 and sys.argv[1] == "all":
    VD = h1["v100_dir"]
    sets += [("h1_v100", "h1_v213", h1["dim_theft_fresh"]), (None, "h1_v213", h1["moon_theft_dev"])]
rows = []
for d100, dc, seeds in sets:
    for s in seeds:
        b = load(f"c40/{d100 or h1['v100_dir'].get(s, 'h1_v100')}/{s}.json"); c = load(f"c40/{dc}/{s}.json")
        if b is None or c is None or c.get("mode") != "night":
            continue
        ret = next((e for e in c["nlog"] if e["what"] in ("retreat", "stay")), None)
        hole = next((e for e in c["nlog"] if e["what"] == "hole"), None)
        m0, f0 = mist(b); m1, f1 = mist(c)
        row = dict(base=m0 + f0, cand=m1 + f1, miss=m1, fa=f1, men=int(c["threats"]))
        if hole is not None:
            H = np.array(hole["xy"])
            if ret is not None and ret["what"] == "retreat":
                P = np.array(ret["to"])
            else:
                # stayed where it was: the eye of the first frame after the way in was found
                fr = next((x for x in c["nframes"] if x["t"] >= hole["t"]), None)
                P = np.array(fr["eye"][:2]) if fr else None
            if P is not None:
                d = P - H
                row.update(brg=float(np.degrees(np.arctan2(d[0], d[1])) % 360), gap=float(np.hypot(*d)), kind=ret["what"] if ret else "none")
        rows.append(row)
print(f"night-patrol flights {len(rows)} | with a watching point {sum('brg' in r for r in rows)}")
def line(name, sel):
    if not sel: return
    print(f"  {name:38s} seeds {len(sel):3d} men {sum(r['men'] for r in sel):3d} | v100 {np.mean([r['base'] for r in sel]):.2f}/seed"
          f" | night patrol {sum(r['cand'] for r in sel):3d} mistakes = {np.mean([r['cand'] for r in sel]):.2f}/seed (missed {sum(r['miss'] for r in sel)}, FA {sum(r['fa'] for r in sel)}) | missed share of men {100 * sum(r['miss'] for r in sel) / max(1, sum(r['men'] for r in sel)):.1f}%")
T = [r for r in rows if "brg" in r]
for lo, hi, name in ((315, 45, "north (315-45)"), (45, 135, "east (45-135)"), (135, 225, "south (135-225)"), (225, 315, "west (225-315)")):
    sel = [r for r in T if (lo <= r["brg"] < hi) or (lo > hi and (r["brg"] >= lo or r["brg"] < hi))]
    line("watched from the " + name, sel)
line("north half (270-90)", [r for r in T if r["brg"] >= 270 or r["brg"] < 90])
line("south half (90-270)", [r for r in T if 90 <= r["brg"] < 270])
for lo, hi in ((0, 60), (60, 120), (120, 180), (180, 240), (240, 300), (300, 360)):
    line(f"bearing {lo}-{hi}", [r for r in T if lo <= r["brg"] < hi])
line("no watching point", [r for r in rows if "brg" not in r])
print("  gap m quartiles", np.round(np.percentile([r["gap"] for r in T], [10, 50, 90]), 1), "| kinds", dict(collections.Counter(r["kind"] for r in T)))
