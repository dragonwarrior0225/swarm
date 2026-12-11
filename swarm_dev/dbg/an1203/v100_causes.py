"""v100 mistakes by cause, day/night, over all v100 theft runs (a100 + f5_v100 + f6_v100)."""
import json, glob, os, collections, sys
sys.path.insert(0, "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad")
from causes_split import cause
tot = {"day": collections.Counter(), "night": collections.Counter()}
for d in ("a100", "f5_v100", "f6_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        r = json.load(open(f))
        if r["threats"] == 0: continue
        dn = "night" if r["night"] else "day"
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        for k, st in r["stages"].items():
            if int(k) in got or sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0: continue
            tot[dn]["miss: " + cause(r, int(k))] += 1
        for v in r["verdicts"]:
            if v != "valid": tot[dn]["FA: " + v] += 1
        tot[dn]["reports"] += len(r["verdicts"])
        tot[dn]["seeds"] += 1
for dn in tot:
    print(dn, dict(sorted(tot[dn].items())))
