"""Replay read-out by crew size, re-weighted to the simulator's crew mix.   python3 dbg/an1208/rp_crew.py RP.json [RP2.json ...]
For each replay JSON (dbg/an1207/replay_id.py on k223): missed / FA per crew size, re-weighted per 2000 seeds, and the
main reason each missed crew man was not reported (most frequent 'why' over the frames he was in the picture)."""
import json, sys, collections
W = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
THEFT_PER_2000 = 400     # 2000 seeds x 0.2 theft nights (night share x theft share as used in reweight.py)
for f in sys.argv[1:]:
    res = json.load(open(f))
    th = [x for x in res if x["cls"] != "empty"]
    em = [x for x in res if x["cls"] == "empty"]
    by = collections.defaultdict(list)
    for x in th:
        by[x["threats"]].append(x)
    tot = 0.0
    print(f"== {f}: theft flights {len(th)}, empty {len(em)} (FA on empty {sum(len(x['fa']) for x in em)})")
    for k in sorted(by):
        sel = by[k]
        mi = sum(x["threats"] - len(x["valid"]) for x in sel)
        fa = sum(len(x["fa"]) for x in sel)
        rate = (mi + fa) / len(sel)
        tot += W.get(k, 0) * rate
        print(f"   crew {k}: nights {len(sel):3d} missed {mi:3d} FA {fa:3d} -> {rate:.3f} per night")
    print(f"   RE-WEIGHTED theft-night mistakes per 2000 seeds: {THEFT_PER_2000 * tot:.1f}")
    why = collections.Counter()
    for x in th:
        if x["threats"] < 2:
            continue
        for k, w in x["whys"].items():
            top = max(w, key=w.get)
            why[top] += 1
        why["never in picture"] += x["threats"] - len(x["valid"]) - len(x["whys"])
    print("   missed crew men (crew >= 2) by main reason:", dict(why.most_common()))
