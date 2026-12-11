"""Missed men at night (v119 family logs): how the thermal and colour frames saw each while he was inside.
  python therm_seen.py DIRS"""
import json, glob, os, sys, collections
os.chdir("/root/swarm_dev")
C = collections.Counter(); rows = []
for D in sys.argv[1].split(","):
    for f in sorted(glob.glob(f"c40/{D}/*.json")):
        r = json.load(open(f))
        if not r["night"] or not r["threats"]: continue
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
        nmen = max((len(row) - 2 for row in r["timeline"]), default=0)
        for k in range(nmen):
            ins = [row[0] for row in r["timeline"] if len(row) > 2 + k and row[2 + k] is not None and row[2 + k][3]]
            if not ins: continue
            th = [m for w in r["wide"] if w["net"] == "thermal" for m in w["men"] if m[0] == k and m[3]]
            co = [m for w in r["wide"] if w["net"] != "thermal" for m in w["men"] if m[0] == k and m[3]]
            th_big = [m for m in th if max(m[1], m[2]) >= 10]
            th_det = [m for m in th if m[5] == 0 and m[6] >= 0.6 and m[7] >= 0.3]
            th_plain = [m for m in th if m[5] == 0 and m[6] >= 0.85 and m[7] >= 0.5]
            co_big = [m for m in co if max(m[1], m[2]) >= 10]
            co_det = [m for m in co if m[5] == 0 and m[6] >= 0.5 and m[7] >= 0.3]
            zo = [x for x in r["reads"] if x.get("true") == k]
            kind = ("no thermal frame at all" if not th else "thermal frames only tiny (<10 px)" if not th_big else
                    "in thermal, never >= 0.6" if not th_det else "thermal >= 0.6, never plain (0.85 & IoU .5)" if not th_plain else
                    "plain in 1 thermal frame" if len(th_plain) == 1 else "plain in 2+ thermal frames")
            who = "MISSED" if k not in got else "got"
            C[(who, kind)] += 1
            if who == "MISSED":
                C[("MISSED", kind, "colour frames >=10 px: " + ("none" if not co_big else "1-3" if len(co_big) <= 3 else "4+"))] += 1
                rows.append((kind, len(ins), len(th), len(th_big), len(th_det), len(th_plain), len(co_big), len(co_det), len(zo), str(r["seed"])[:8], k))
tot = collections.Counter()
for (who, *rest), v in C.items():
    if len(rest) == 1: tot[who] += v
print("men inside at some time:", dict(tot))
for key in sorted(C, key=str):
    if len(key) == 2: print("  ", key, C[key], f"({100 * C[key] / tot[key[0]]:.0f}%)")
print()
for key in sorted(C, key=str):
    if len(key) == 3: print("     ", key, C[key])
print("missed men: kind, s inside, thermal frames, >=10px, det>=.6, plain, colour>=10px, colour det, close-ups on him, seed, man")
for q in sorted(rows): print("   ", q)
