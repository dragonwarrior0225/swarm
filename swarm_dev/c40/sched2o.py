"""Run a jobs file (lines: AGENT_DIR OUT_DIR SEED, collect202 on each) while keeping the number of flights on the whole
machine at or under TOTAL and this scheduler's own flights at or under OWN: python3 c40/sched2.py JOBS TOTAL OWN
(starts at most 6 new flights every 5 s; skips done files). Both caps can be changed while it runs: write a number
to JOBS.cap (TOTAL) or JOBS.own (OWN). Unlike sched.py, a side queue with a higher TOTAL cannot starve the main one."""
import os, subprocess, sys, time
jobs_path, total, own = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
jobs = [l.split() for l in open(jobs_path) if l.strip()]
PY = "/root/swarm/miner_env/bin/python"


def n_all():
    out = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    return sum(1 for l in out.splitlines() if l.lstrip().startswith(PY) and "dbg/collect202.py" in l)


running, i = [], 0
while i < len(jobs) or running:
    running = [p for p in running if p.poll() is None]
    try:
        total = int(open(jobs_path + ".cap").read().strip())
    except Exception:
        pass
    try:
        own = int(open(jobs_path + ".own").read().strip())
    except Exception:
        pass
    free, started = min(total - n_all(), own - len(running)), 0
    while i < len(jobs) and free > 0 and started < 6:
        agent, odir, seed = jobs[i]
        i += 1
        out = f"{odir}/{seed}.json"
        if os.path.exists(out) and os.path.getsize(out) > 0:
            continue
        os.makedirs(odir, exist_ok=True)
        log = open(f"{odir}/log.txt", "a")
        running.append(subprocess.Popen(["timeout", "7200", PY, "/root/swarm_dev/orc/dbg/collect202.py", f"{agent}/drone_agent.py", seed, out],
                                        stdout=log, stderr=subprocess.STDOUT, cwd="/root/swarm_dev"))
        free -= 1
        started += 1
    time.sleep(5)
open(jobs_path + ".done", "a").write("done\n")
