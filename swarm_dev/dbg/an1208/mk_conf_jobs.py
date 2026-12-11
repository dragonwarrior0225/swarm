"""Jobs for the crew-watch confirmation (c40/confirm1208.json).   python3 dbg/an1208/mk_conf_jobs.py STAGE
The candidate must already be named in the plan with its drone_agent.py sha256 (checked here against the dir).
Stage 1: candidate + v228 on the stage-1 theft seeds (c40/conf_cand_t, c40/conf_base_t), candidate on the empties
(c40/conf_cand_e); stage 2: both agents on the stage-2 theft seeds. One shuffled queue -> c40/jobs_conf1208_sSTAGE.txt"""
import hashlib, json, os, random, sys
os.chdir("/root/swarm_dev")
stage = int(sys.argv[1])
plan = json.load(open("c40/confirm1208.json"))
cand = plan.get("candidate_dir")
assert cand and os.path.isdir(cand), "name the candidate in c40/confirm1208.json first (candidate_dir + candidate_sha256)"
sha = hashlib.sha256(open(os.path.join(cand, "drone_agent.py"), "rb").read()).hexdigest()
assert sha == plan.get("candidate_sha256"), ("sha mismatch", sha, plan.get("candidate_sha256"))
base_sha = hashlib.sha256(open("v228/drone_agent.py", "rb").read()).hexdigest()
jobs = []
key = "stage1_theft" if stage == 1 else "stage2_theft"
for k, seeds in plan[key].items():
    for s in seeds:
        jobs.append(f"{cand} c40/conf_cand_t {s}")
        jobs.append(f"v228 c40/conf_base_t {s}")
if stage == 1:
    for s in plan["empty"]:
        jobs.append(f"{cand} c40/conf_cand_e {s}")
random.Random(1208 + stage).shuffle(jobs)
out = f"c40/jobs_conf1208_s{stage}.txt"
assert not os.path.exists(out), out + " exists"
open(out, "w").write("\n".join(jobs) + "\n")
print(f"wrote {out}: {len(jobs)} flights, candidate {cand} sha {sha[:12]}, baseline v228 sha {base_sha[:12]}")
