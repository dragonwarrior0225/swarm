"""All v100 mistakes on logged theft seeds (a100, f5_v100, f6_v100, h5_v100), by day/night x cause; crew rates."""
import json, glob, os, sys, collections
sys.path.insert(0, "/tmp/claude-0/-workspace/744727d2-6cd3-4ff2-b757-b358276d31e1/scratchpad")
os.chdir("/root/swarm_dev")
from causes_split import cause
seen = set(); C = {True: collections.Counter(), False: collections.Counter()}
crew = collections.defaultdict(lambda: [0, 0]); men = {True: 0, False: 0}; seeds = {True: 0, False: 0}
for d in ("a100", "f5_v100", "f6_v100", "h5_v100"):
    for f in glob.glob(f"c40/{d}/*.json"):
        s = os.path.basename(f)
        if s in seen: continue
        seen.add(s)
        r = json.load(open(f))
        if r["threats"] == 0: continue
        n = r["night"]; seeds[n] += 1; men[n] += r["threats"]
        got = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q["who"]}
        m = 0
        for k, st in r["stages"].items():
            if int(k) in got: continue
            if sum(c for s2, c in st.items() if not s2.startswith("out:")) == 0:
                C[n]["(never inside: not a threat?)"] += 1; continue
            C[n]["miss: " + cause(r, int(k))] += 1; m += 1
        for v in r["verdicts"]:
            if v != "valid": C[n]["FA: " + v] += 1; m += 1
        crew[(n, r["threats"])][0] += 1; crew[(n, r["threats"])][1] += m
for n in (False, True):
    tot = sum(v for k, v in C[n].items() if not k.startswith("("))
    print(("NIGHT" if n else "DAY"), "theft seeds", seeds[n], "men", men[n], "mistakes", tot, f"per seed {tot / seeds[n]:.3f}")
    for k, v in C[n].most_common(): print(f"   {k:32s} {v:4d}  {v / seeds[n]:.3f}/seed")
    print("   by crew:", "  ".join(f"{c}: {crew[(n, c)][1]}/{crew[(n, c)][0]}={crew[(n, c)][1] / max(1, crew[(n, c)][0]):.3f}" for c in range(1, 6)))
