"""Mistakes on the 120 dev seeds (funnel/seeds120.txt): v20 and v21 from funnel/, later runs from collect63/<name>/."""
import json, glob, collections, sys
def load_dir(d):
    out = {}
    for f in glob.glob(d + "/*.json"):
        try:
            r = json.load(open(f)); out[r["seed"]] = r
        except Exception: pass
    return out
runs = {"v20": {json.loads(l)["seed"]: json.loads(l) for l in open("/root/swarm_dev/funnel/v20.jsonl")},
        "v21": {json.loads(l)["seed"]: json.loads(l) for l in open("/root/swarm_dev/funnel/v21.jsonl")}}
for n in sys.argv[1:]:
    runs[n] = load_dir(f"/root/swarm_dev/collect63/{n}")
common = sorted(set.intersection(*(set(v) for v in runs.values())))
print(len(common), "seeds in common")
for night in (False, True, None):
    ss = [s for s in common if night is None or runs["v20"][s]["night"] == night]
    if not ss: continue
    print(("ALL" if night is None else ("night" if night else "day")), len(ss), "seeds")
    for name, R in runs.items():
        m = sum(R[s]["missed"] for s in ss); fa = sum(R[s]["fa"] for s in ss)
        c = collections.Counter(v for s in ss for v in R[s]["verdicts"] if v != "valid")
        print(f"   {name:5}: misses {m:3d} FA {fa:3d} -> mistakes {m+fa:3d}   {dict(c)}")
