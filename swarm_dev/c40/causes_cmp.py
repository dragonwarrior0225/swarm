"""Causes of mistakes for several runs on their common seeds: python c40/causes_cmp.py [day|night|all] DIR ..."""
import json, glob, os, sys, collections
when = sys.argv[1]; dirs = sys.argv[2:]
def load(d):
    out = {}
    for f in glob.glob(f"c40/{d}/*.json"):
        r = json.load(open(f))
        if r["threats"] == 0 or (when != "all" and r["night"] != (when == "night")): continue
        out[os.path.basename(f)] = r
    return out
R = [load(d) for d in dirs]; common = set.intersection(*(set(r) for r in R))
print(f"{when}: {len(common)} common theft seeds")
for d, RR in zip(dirs, R):
    miss, fa = collections.Counter(), collections.Counter()
    for s in common:
        r = RR[s]
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for v in r["verdicts"]:
            if v != "valid": fa[v] += 1
        for k, st in r["stages"].items():
            k = int(k)
            if k in got or sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0: continue
            reads = [x for x in r["reads"] if x.get("true") == k]
            ran = any("run" in s2 for s2 in st); hid = any("hide" in s2 for s2 in st)
            if not reads: c = "never zoomed" + (" (ran)" if ran else " (hid)" if hid else "")
            elif any(isinstance(x.get("who"), int) for x in reads if x.get("inside") is not False): c = "held"
            elif any(x.get("unsure") for x in reads): c = "unsure"
            elif any(x.get("partial") for x in reads): c = "partial"
            elif any(x.get("deferred") for x in reads) or all(x.get("inside") is False for x in reads): c = "fence"
            else: c = "not confirmed" + (" (ran)" if ran else " (hid)" if hid else "")
            miss[c] += 1
    print(f"  {d:12s} missed {sum(miss.values()):3d}: " + ", ".join(f"{k} {v}" for k, v in miss.most_common()))
    print(f"  {'':12s} FA {sum(fa.values()):3d}: " + ", ".join(f"{k} {v}" for k, v in fa.most_common()))
