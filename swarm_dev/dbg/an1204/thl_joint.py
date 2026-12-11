"""Joint rule on logged holds: colour evidence (p_same of the hold, its rule) x thermal distance.  Reads thl_replay_rows.json.
  python thl_joint.py [W]"""
import json, sys, collections
import numpy as np
W = int(sys.argv[1]) if len(sys.argv) > 1 else 5
R = json.load(open("/root/swarm_dev/dbg/an1204/thl_replay_rows.json"))
H = R["holds"]
seeds = {h["seed"] for h in H} | {r["seed"] for r in R["reps"]}
print("seeds with decisions:", len(seeds), " holds", len(H))
whys = collections.Counter((h["why"], h["out"], h["right"]) for h in H)
print("by rule:")
for w in sorted({h["why"] for h in H}, key=str):
    print(f"   {str(w):22s} right {sum(1 for h in H if h['why'] == w and h['right'])}  save {sum(1 for h in H if h['why'] == w and h['out'] == 'save')}"
          f"  zero {sum(1 for h in H if h['why'] == w and h['out'] == 'zero')}  other-fa {sum(1 for h in H if h['why'] == w and h['out'] == 'fa' and not h['right'])}")
have = [h for h in H if h[f"d{W}"] is not None]
print(f"\nwith thermal evidence at +{W}s: {len(have)}; p_same present: {sum(h['p'] is not None for h in have)}")
def tab(rows, name):
    print(f"\n{name}: thermal d bands x colour p_same bands -> right-or-fa / save(men) / zero")
    pb = [(0, 0.9), (0.9, 0.97), (0.97, 0.99), (0.99, 0.997), (0.997, 1.01), (None, None)]
    db = [(0, 0.8), (0.8, 1.2), (1.2, 1.6), (1.6, 2.0), (2.0, 4.1)]
    print("      p band          " + "".join(f"  d {a:.1f}-{b:.1f}    " for a, b in db))
    for a, b in pb:
        line = f"   {('none' if a is None else f'{a:.3f}-{b:.3f}'):14s}"
        for da, dbb in db:
            sel = [h for h in rows if da <= h[f"d{W}"] < dbb and ((h["p"] is None) if a is None else (h["p"] is not None and a <= h["p"] < b))]
            fa = sum(h["out"] == "fa" for h in sel); sv = len({(h["seed"], h["Tq"]) for h in sel if h["out"] == "save"}); z = sum(h["out"] == "zero" for h in sel)
            line += f"   {fa:4d}/{sv:2d}/{z:2d}  "
        print(line)
tab(have, "all holds")
for w in ("look", "close look"):
    tab([h for h in have if h["why"] == w], f"rule '{w}'")
# men saved by count of decisions: a man is saved if ANY of his wrong holds is overturned
print("\njoint rule: overturn when d_th > T and p_same < P (rows with thermal evidence, nq>=NQ, nm>=NM): saved men / FA, net")
for nq, nm in ((1, 1), (2, 2)):
    for P in (0.9, 0.97, 0.99, 0.997, 1.01):
        line = f"   nq>={nq} nm>={nm} p<{P:5.3f}:"
        for T in (1.2, 1.4, 1.6, 1.8, 2.0):
            sel = [h for h in have if h[f"d{W}"] > T and h[f"nq{W}"] >= nq and h[f"nm{W}"] >= nm and h["p"] is not None and h["p"] < P]
            fa = sum(h["out"] == "fa" for h in sel); sv = len({(h["seed"], h["Tq"]) for h in sel if h["out"] == "save"})
            line += f"  >{T}: {sv}/{fa} ({fa - sv:+d})"
        print(line)
