"""Seed-check verdicts for the seeds in a file: pass rate and why seeds failed."""
import glob, json, os, sys, collections
D = glob.glob(os.path.expanduser("~/.cache/swarm/seed_checks/*-c16"))[0]
seeds = [int(x) for x in open(sys.argv[1]).read().split()]
V = {}
for s in seeds:
    try:
        V[s] = json.load(open(f"{D}/{s}.json"))
    except FileNotFoundError:
        pass
print(f"{len(V)}/{len(seeds)} judged, passed {sum(v['passed'] for v in V.values())}")
print(collections.Counter(v["reason"].split(":")[0] for v in V.values() if not v["passed"]))
if len(sys.argv) > 2:
    for s in seeds:
        if s in V and not V[s]["passed"]:
            print(s, V[s]["reason"], V[s]["threats"], V[s]["seen"], V[s]["best_px"], "night" if V[s]["night"] else "day")
