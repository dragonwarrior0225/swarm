#!/bin/sh
# after the v250 dev run: (a) v254 on the dd1 crew seeds (not those of the 80-seed trial), (b) v251 on the seeds where
# its box gate would fire in the v250 flights, (c) v252 (tilt -32) on the dd1 lone-thief seeds. One shuffled queue.
cd /root/swarm_dev
until [ -f c40/jobs_dd1_all.txt.done ]; do sleep 30; done
python3 dbg/an1209d/delta_qgate.py c40/dd1_v250 c40/jobs_qg_v251.txt v251 c40/qg_v251 > c40/chain_dd2.log 2>&1
python3 - >> c40/chain_dd2.log 2>&1 <<'PY'
import json, random
plan = json.load(open("c40/dev_day1209.json"))
trial = {l.split()[2] for l in open("c40/jobs_t254a.txt")}
crew = plan["crew"] if "crew" in plan else None
seeds = plan["seeds"] if "seeds" in plan else list(plan["base"].keys())
import glob
info = {}
for f in glob.glob("c40/dd1_v250/*.json"):
    j = json.load(open(f)); info[str(j["seed"])] = j["threats"]
jobs = [l.strip() for l in open("c40/jobs_qg_v251.txt") if l.strip()]
jobs += [f"v254 c40/dd1_v254 {s}" for s, c in info.items() if c >= 2 and s not in trial]
jobs += [f"v252 c40/dd1_v252 {s}" for s, c in info.items() if c == 1]
random.Random(0xDD2).shuffle(jobs)
open("c40/jobs_dd2.txt", "w").write("\n".join(jobs) + "\n")
print("dd2 jobs", len(jobs), {a: sum(1 for j in jobs if j.startswith(a)) for a in ("v251", "v254", "v252")})
PY
sh c40/run_c202m.sh c40/jobs_dd2.txt 76
