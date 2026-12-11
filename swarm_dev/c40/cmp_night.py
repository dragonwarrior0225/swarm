"""Mistakes on common seeds of several runs (theft seeds), crew-weighted to the natural mix, plus paired diffs.
python c40/cmp_night.py [night|day|all] DIR_A DIR_B [DIR_C ...]"""
import json, glob, os, sys, math
CREW = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
when = sys.argv[1]; dirs = sys.argv[2:]
def load(d):
    out = {}
    for f in glob.glob(f"c40/{d}/*.json") if not d.startswith("/") else glob.glob(d + "/*.json"):
        r = json.load(open(f))
        if r["threats"] == 0: continue
        if when != "all" and r["night"] != (when == "night"): continue
        out[os.path.basename(f)] = r
    return out
R = [load(d) for d in dirs]
common = set.intersection(*(set(r) for r in R))
cnt = {}
for s in common:
    c = R[0][s]["threats"]; cnt[c] = cnt.get(c, 0) + 1
w = {s: CREW[R[0][s]["threats"]] / cnt[R[0][s]["threats"]] for s in common}
print(f"{when}: {len(common)} common theft seeds, crews {dict(sorted(cnt.items()))}")
base = None
for d, r in zip(dirs, R):
    miss = sum(r[s]["missed"] for s in common); fa = sum(r[s]["fa"] for s in common)
    wm = sum(w[s] * (r[s]["missed"] + r[s]["fa"]) for s in common)
    line = f"  {d:14s} missed {miss:4d} FA {fa:4d} total {miss+fa:4d}  natural-mix mistakes/theft seed {wm:.4f}"
    if base is None: base = r
    else:
        diffs = [(r[s]["missed"] + r[s]["fa"]) - (base[s]["missed"] + base[s]["fa"]) for s in common]
        nz = [x for x in diffs if x]
        se = math.sqrt(sum(x * x for x in diffs))
        line += f"  vs {dirs[0]}: {sum(diffs):+d} (se {se:.1f}, {len(nz)} seeds differ)"
    print(line)
