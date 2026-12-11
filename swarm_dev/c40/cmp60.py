"""Compare runs on common seeds, with report channels: python c40/cmp60.py DIR_A DIR_B [...]"""
import json, glob, sys, collections, re
import numpy as np
R = {}
for d in sys.argv[1:]:
    R[d] = {}
    for f in glob.glob(f"/root/swarm_dev/c40/{d}/*.json"):
        try: r = json.load(open(f))
        except Exception: continue
        R[d][r["seed"]] = r
com = sorted(set.intersection(*(set(v) for v in R.values())))
base = None
for n, X in R.items():
    tot = collections.Counter()
    for s in com:
        r = X[s]; tot["miss"] += r["missed"]; tot["fa"] += r["fa"]
        for v in r["verdicts"]:
            if v != "valid": tot[v] += 1
        men = []
        for x in r["reads"]:
            if x.get("report"):
                ch = "thermal" if x.get("thermal") else "zoom"
                ok = isinstance(x["true"], int) and x["true"] not in men and x.get("inside") is not False
                tot[f"{ch} rep ok" if ok else f"{ch} rep BAD"] += 1
                men.append(x["true"])
    mist = [X[s]["missed"] + X[s]["fa"] for s in com]
    line = f"{n}: {len(com)} seeds miss {tot['miss']} FA {tot['fa']} total {sum(mist)} | " + ", ".join(f"{k} {v}" for k, v in sorted(tot.items()) if k not in ("miss", "fa"))
    if base is not None:
        d = np.array(mist) - base
        line += f" | vs first: {int(d.sum()):+d} (se {np.std(d) * len(d) ** 0.5:.1f})"
    else:
        base = np.array(mist)
    print(line)
