import json, glob, os, sys, collections
sys.path.insert(0, "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad")
os.chdir("/root/swarm_dev")
from causes_split import cause
seen = set(); C = collections.defaultdict(collections.Counter); N = collections.Counter()
for d in ("a100", "f5_v100", "f6_v100", "h5_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] == 0: continue
        key = ("N" if r["night"] else "D", min(r["threats"], 3))
        N[key] += 1
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for k, st in r["stages"].items():
            if int(k) in got or sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0: continue
            C[key]["miss: " + cause(r, int(k))] += 1
        for v in r["verdicts"]:
            if v != "valid": C[key]["FA: " + v] += 1
keys = sorted({k for c in C.values() for k in c})
print(f"{'cause':22s}" + "".join(f"{a}{b if b < 3 else '3+'}({N[(a, b)]:3d}) ".rjust(12) for a in "DN" for b in (1, 2, 3)))
for k in keys:
    print(f"{k:22s}" + "".join(f"{C[(a, b)][k]:4d} {C[(a, b)][k] / N[(a, b)]:.3f}".rjust(12) for a in "DN" for b in (1, 2, 3)))
print(f"{'TOTAL':22s}" + "".join(f"{sum(C[(a, b)].values()):4d} {sum(C[(a, b)].values()) / N[(a, b)]:.3f}".rjust(12) for a in "DN" for b in (1, 2, 3)))
