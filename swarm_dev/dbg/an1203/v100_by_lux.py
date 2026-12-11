"""v100 night mistakes by cause x moon light (lux classes), all logged night theft seeds; also reaction of missed men.
  python v100_by_lux.py [DIRS]   (default: the v100 baselines)"""
import json, glob, os, sys, collections
sys.path.insert(0, "/root/swarm_dev/dbg/an1203")
os.chdir("/root/swarm_dev")
from causes_split import cause
lux = json.load(open("c40/moon_lux.json"))
dirs = sys.argv[1].split(",") if len(sys.argv) > 1 else ["a100", "f5_v100", "f6_v100", "h5_v100"]
CL = [("dark <0.011", 0, 0.0111), ("dim 0.011-0.023", 0.0111, 0.0226), ("moonlit >0.023", 0.0226, 9)]
def cls(s):
    v = lux[s][0]
    return next(n for n, a, b in CL if a <= v < b)
seen = set(); C = collections.defaultdict(collections.Counter); seeds = collections.Counter(); men = collections.Counter()
for d in dirs:
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)[:-5]
        if s in seen or s not in lux: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] == 0 or not r["night"]: continue
        k = cls(s); seeds[k] += 1; men[k] += r["threats"]
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for th, st in r["stages"].items():
            if int(th) in got: continue
            if sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0: continue
            C[k]["miss: " + cause(r, int(th))] += 1
        for v in r["verdicts"]:
            if v != "valid": C[k]["FA: " + v] += 1
keys = sorted({x for k in C for x in C[k]}, key=lambda x: -sum(C[k][x] for k in C))
print(f"{'':34s}" + "".join(f"{n:>24s}" for n, a, b in CL))
print(f"{'night theft seeds / men':34s}" + "".join(f"{str(seeds[n]) + ' / ' + str(men[n]):>24s}" for n, a, b in CL))
for x in keys:
    print(f"{x:34s}" + "".join(f"{C[n][x]:>10d} ({C[n][x] / max(1, seeds[n]):.3f}/seed)" for n, a, b in CL))
print(f"{'TOTAL':34s}" + "".join(f"{sum(C[n].values()):>10d} ({sum(C[n].values()) / max(1, seeds[n]):.3f}/seed)" for n, a, b in CL))
