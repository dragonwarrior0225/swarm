"""x5 estimate on the natural mix: theft seeds reweighted by crew size (1:.45 2:.35 3:.13 4:.05 5:.02), 40% theft,
60% empty (FA rate from EMPTY_DIR, else 0).  python c40/x5n.py THEFT_DIR [EMPTY_DIR]"""
import glob, json, sys, collections
W = {1: .45, 2: .35, 3: .13, 4: .05, 5: .02}
th = [json.load(open(f)) for f in glob.glob(sys.argv[1] + "/*.json")]
em = [json.load(open(f)) for f in glob.glob(sys.argv[2] + "/*.json")] if len(sys.argv) > 2 else []
by = collections.defaultdict(list)
for r in th:
    if r["threats"] >= 1:
        by[min(r["threats"], 5)].append(r)
wt = sum(W[k] for k in by)
m = sum(W[k] / wt * sum(r["missed"] + r["fa"] for r in v) / len(v) for k, v in by.items())
s = sum(W[k] / wt * sum(r["score"] for r in v) / len(v) for k, v in by.items())
fe = sum(r["fa"] for r in em) / len(em) if em else 0.0
se = sum(r["score"] for r in em) / len(em) if em else 1.0
per = 0.4 * m + 0.6 * fe
mean = 0.4 * s + 0.6 * se
print(f"{sys.argv[1]}: {len(th)} theft seeds, crews {dict(sorted((k, len(v)) for k, v in by.items()))}, "
      f"mistakes per theft seed {m:.3f}, empties {len(em)} FA/seed {fe:.3f} -> x5 ~ {max(0.0, mean - 5 * per):.3f}")
