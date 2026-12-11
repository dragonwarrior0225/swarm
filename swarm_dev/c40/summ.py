"""Summarise collect40 runs: mistakes by kind, paired with v20G on the same seeds (ev62 records).
  python c40/summ.py DIR [DIR...]"""
import json, sys, glob, re, collections, os
import numpy as np
def cats_from(r, stages, truth_reports):
    tag = "N" if r["night"] else "D"
    c = collections.Counter(); valid = set()
    for t in truth_reports:
        m = re.match(r"\('thief', (\d+)\)", str(t.get("hit")))
        if t["verdict"] == "valid" and m: valid.add(int(m.group(1)))
        if t["verdict"] != "valid": c[(tag, "FA " + t["verdict"])] += 1
    for k in range(r["threats"]):
        if k in valid: continue
        st = stages.get(str(k), {})
        c[(tag, "miss " + ("runner" if any("reaction:run" in x for x in st) else "other"))] += 1
    return c
v20 = {}
for l in open("/root/swarm_dev/ev62/v20G.jsonl"):
    if l.strip():
        r = json.loads(l); v20[r["seed"]] = r
for d in sys.argv[1:]:
    rows = [json.load(open(f)) for f in glob.glob(os.path.join(d, "*.json"))]
    rows = [r for r in rows if r.get("threats") is not None]
    C, C20 = collections.Counter(), collections.Counter()
    m40 = m20 = paired = 0; diffs = []
    ends = collections.Counter(r["end"] for r in rows)
    for r in rows:
        c = cats_from(r, r["stages"], r["truth_reports"]); C += c
        if r["seed"] in v20:
            q = v20[r["seed"]]
            c2 = cats_from(q, {k: v.get("stages", {}) for k, v in q["track"].items()}, q["truth_reports"]); C20 += c2
            paired += 1; a, b = sum(c.values()), sum(c2.values()); m40 += a; m20 += b; diffs.append(a - b)
    print(f"{d}: {len(rows)} seeds ({sum(r['threats']>0 for r in rows)} theft), ends {dict(ends)}, "
          f"mean cov {np.mean([r['coverage'] for r in rows]):.3f}, max_h {max(r['max_h'] for r in rows):.1f}, act p99 max {max(r['act_ms_p99'] for r in rows):.0f} ms, act max {max(r['act_ms_max'] for r in rows):.0f} ms")
    print(f"  mistakes {sum(C.values())}  " + "  ".join(f"{k[0]} {k[1]}:{C[k]}" for k in sorted(C)))
    if paired:
        se = np.std(diffs) * np.sqrt(len(diffs))
        print(f"  paired with v20G on {paired}: v40 {m40} vs v20G {m20} (diff {m40 - m20:+d}, se {se:.1f})")
        print(f"  v20G same seeds   " + "  ".join(f"{k[0]} {k[1]}:{C20[k]}" for k in sorted(C20)))
