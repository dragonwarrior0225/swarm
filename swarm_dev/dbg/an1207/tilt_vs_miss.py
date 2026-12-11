"""Dark-night confirmation flights (h3 v215, h1 v213): mistakes per seed by how steeply the watching point looks down on
the way in (median camera tilt of the thermal frames taken from the watching point).  python3 dbg/an1207/tilt_vs_miss.py"""
import json, os, collections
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
rows = []
for d100, dc, seeds in (("h3_v100", "h3_v215", plan["dark_theft"]), ("h1_v100", "h1_v213", h1["dark_theft_fresh"])):
    for s in seeds:
        b, c = load(f"c40/{d100}/{s}.json"), load(f"c40/{dc}/{s}.json")
        if b is None or c is None or c.get("mode") != "night":
            continue
        ret = next((e for e in c["nlog"] if e["what"] == "retreat"), None)
        hole = next((e for e in c["nlog"] if e["what"] == "hole"), None)
        m0, f0 = mist(b); m1, f1 = mist(c)
        row = dict(seed=s, base=m0 + f0, cand=m1 + f1, miss=m1, fa=f1, men=int(c["threats"]), hole=hole is not None, retreat=ret is not None)
        if hole is not None:
            st = np.array(ret["to"]) if ret is not None else None
            fr = [x for x in c["nframes"] if x["t"] >= hole["t"] + 2 and x["stage"] == "lighthouse"
                  and (st is None or np.hypot(x["eye"][0] - st[0], x["eye"][1] - st[1]) < 4.0)]
            # frames that look towards the way in
            H = np.array(hole["xy"]); sel = []
            for x in fr:
                to = H - np.array(x["eye"][:2]); brg = np.degrees(np.arctan2(to[0], to[1]))
                if abs((x["heading"] - brg + 180) % 360 - 180) < 12:
                    sel.append(x)
            if sel:
                e = np.array(sel[0]["eye"]); g = float(np.hypot(*(H - e[:2])))
                row.update(tilt=float(np.median([x["tilt"] for x in sel])), gap=g, n=len(sel), hole_t=hole["t"])
        rows.append(row)
print(f"night-patrol dark flights {len(rows)} | way in found on {sum(r['hole'] for r in rows)} | watched from a point on {sum('tilt' in r for r in rows)}")
def line(name, sel):
    if not sel: return
    print(f"  {name:34s} seeds {len(sel):3d} men {sum(r['men'] for r in sel):3d} | v100 {sum(r['base'] for r in sel):3d} mistakes ({np.mean([r['base'] for r in sel]):.2f}/seed)"
          f" | night patrol {sum(r['cand'] for r in sel):3d} ({np.mean([r['cand'] for r in sel]):.2f}/seed; missed {sum(r['miss'] for r in sel)}, FA {sum(r['fa'] for r in sel)})")
line("way in never found", [r for r in rows if not r["hole"]])
line("way in found, no frames at a point", [r for r in rows if r["hole"] and "tilt" not in r])
T = [r for r in rows if "tilt" in r]
for lo, hi in ((-90, -24), (-24, -18), (-18, -13), (-13, -8), (-8, 0)):
    line(f"camera tilt {lo} to {hi} deg", [r for r in T if lo <= r["tilt"] < hi])
ts = np.array([r["tilt"] for r in T]); ms = np.array([r["cand"] for r in T], float)
print("  correlation of tilt with the night patrol's mistakes:", round(float(np.corrcoef(ts, ms)[0, 1]), 3), "| tilt quartiles", np.round(np.percentile(ts, [10, 25, 50, 75, 90]), 1))
for lo, hi in ((0, 60), (60, 120), (120, 180), (180, 400)):
    line(f"way in found at {lo}-{hi} s", [r for r in T if lo <= r["hole_t"] < hi])
