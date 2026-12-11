"""Jobs for a follow-up dev arm on the seeds of c40/dev_crew1208.json.  python3 dbg/an1208/mk_dev_jobs.py OUT_JOBS AGENT:OUTDIR [AGENT:OUTDIR ...]
One shuffled queue over all arms; skips seeds whose output already exists."""
import json, os, random, sys
os.chdir("/root/swarm_dev")
out = sys.argv[1]
arms = [a.split(":", 1) for a in sys.argv[2:]]
plan = json.load(open("c40/dev_crew1208.json"))
seeds = [s for v in plan["seeds"].values() for s in v]
jobs = [f"{a} {d} {s}" for a, d in arms for s in seeds if not os.path.exists(f"{d}/{s}.json")]
random.Random(4242).shuffle(jobs)
assert not os.path.exists(out), out + " exists"
open(out, "w").write("\n".join(jobs) + "\n")
print("wrote", out, len(jobs), "flights for", [a for a, _d in arms])
