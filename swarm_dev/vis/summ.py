"""Summarise the visibility study: per range and day/night, how often a man is seen and boxed from a stand-off."""
import json, glob, sys
from collections import defaultdict
rows = []
for f in glob.glob("/root/swarm_dev/vis/out/*.json"):
    d = json.load(open(f))
    for r in d["rows"]:
        r["night"] = d["night"]; rows.append(r)
print(len(rows), "views")
def share(x): return f"{100*sum(x)/max(1,len(x)):5.1f}%"
for night in (True, False):
    print("NIGHT" if night else "DAY")
    print("  range   n | thermal: seen>=8px  det>=.5&iou  det>=.75&iou  med_h | colour: seen>=8px det>=.5&iou med_h | zoom: seen>=24px det>=.6&iou det>=.45&iou med_h")
    for rg in (25, 40, 55, 70, 90, 110):
        R = [r for r in rows if r["night"] == night and r["r"] == rg]
        if not R: continue
        def col(key, minh, thr):
            seen = [r.get(key) is not None and (r[key][3] - r[key][1]) >= minh for r in R]
            ok = [bool(s and r.get(key + "_det") and r[key + "_det"][0] >= thr and r[key + "_det"][1] >= 0.5) for s, r in zip(seen, R)]
            hs = sorted((r[key][3] - r[key][1]) for r in R if r.get(key) is not None)
            return seen, ok, (hs[len(hs)//2] if hs else 0)
        ts, t5, th = col("th", 8, 0.5); _, t75, _ = col("th", 8, 0.75)
        cs, c5, ch = col("co", 8, 0.5)
        zs, z6, zh = col("zo", 24, 0.6); _, z45, _ = col("zo", 24, 0.45)
        print(f"  {rg:4d} {len(R):5d} | {share(ts)} {share(t5)} {share(t75)} {th:5.0f} | {share(cs)} {share(c5)} {ch:5.0f} | {share(zs)} {share(z6)} {share(z45)} {zh:5.0f}")
    # by bearing against the table rows at 55-90 m
    for lo, hi in ((0, 20), (20, 45), (45, 70), (70, 91)):
        R = [r for r in rows if r["night"] == night and r["r"] in (55, 70, 90) and r.get("rel_az") is not None and lo <= r["rel_az"] < hi]
        seen = [r.get("th") is not None and (r["th"][3] - r["th"][1]) >= 8 for r in R]
        full = [r.get("th") is not None and (r["th"][3] - r["th"][1]) >= 0.7 * 1.7 / (r["r"] * 1.008e-3) for r in R]
        print(f"    bearing to rows {lo:2d}-{hi:2d} deg: n {len(R):4d} seen {share(seen)} mostly whole {share(full)}")
    # by stage at 55-90 m
    st = defaultdict(list)
    for r in rows:
        if r["night"] == night and r["r"] in (55, 70, 90):
            st[r["stage"].split(":")[0][:28]].append(r.get("th") is not None and (r["th"][3] - r["th"][1]) >= 8)
    for k, v in sorted(st.items(), key=lambda z: -len(z[1]))[:10]:
        print(f"    stage {k:28s} n {len(v):4d} seen {share(v)}")
