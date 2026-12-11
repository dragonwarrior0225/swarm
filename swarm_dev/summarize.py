"""Summarise an eval log: per day/night, with/without thieves; verdicts; the x5 rule over these seeds."""
import json, sys, collections
R = [json.loads(l) for l in open(sys.argv[1])]
val = {int(x) for x in open(sys.argv[2]).read().split()} if len(sys.argv) > 2 else None
if val: R = [d for d in R if d["seed"] in val]
def line(name, s):
    if not s: return
    print(f"  {name:14s} seeds {len(s):2d} threats {sum(d['threats'] for d in s):3d} valid {sum(d['valid'] for d in s):3d} "
          f"FA {sum(d['false_alarms'] for d in s):3d} cov {sum(d['coverage'] for d in s)/len(s):.3f} "
          f"landed {sum(bool(d['landed']) for d in s)}/{len(s)} mean {sum(d['score'] for d in s)/len(s):.3f}")
print(sys.argv[1], len(R), "seeds")
for n in (False, True):
    line(("night" if n else "day") + " thieves", [d for d in R if d["night"] == n and d["threats"]])
    line(("night" if n else "day") + " empty", [d for d in R if d["night"] == n and not d["threats"]])
print("  verdicts", collections.Counter(("N" if d["night"] else "D", r["verdict"]) for d in R for r in d.get("reports", [])))
miss = sum(d["threats"] - d["valid"] for d in R); fa = sum(d["false_alarms"] for d in R)
print(f"  mistakes: misses {miss} + false alarms {fa} = {miss+fa} over {len(R)} seeds ({(miss+fa)/len(R):.2f} per seed; champion ~0.0035)")
print(f"  act ms p99 max {max(d['act_ms_p99'] for d in R)}  worst act {max(d['act_ms_max'] for d in R)}")
