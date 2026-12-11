"""Fixed-count read-out of queue q3: python3 c40/read_q3.py N [AGENT=v256] [OUT=c40/dd1_v256]
Takes the first N jobs of that agent in queue order (c40/jobs_q3.txt); refuses unless all N flights are done (a read of
whatever has finished would favour short flights). Prints the paired comparison with c40/dd1_v250 and the cause tables."""
import os, subprocess, sys, shutil
n = int(sys.argv[1]); agent = sys.argv[2] if len(sys.argv) > 2 else "v256"; out = sys.argv[3] if len(sys.argv) > 3 else "c40/dd1_v256"
seeds = [l.split()[2] for l in open("c40/jobs_q3.txt") if l.strip() and l.split()[0] == agent and l.split()[1] == out][:n]
miss = [s for s in seeds if not (os.path.exists(f"{out}/{s}.json") and os.path.getsize(f"{out}/{s}.json") > 0)]
nobase = [s for s in seeds if not os.path.exists(f"c40/dd1_v250/{s}.json")]
print(f"first {len(seeds)} {agent} jobs: missing {len(miss)}, without a v250 flight {len(nobase)}")
if miss:
    sys.exit("not complete yet: no read-out")
tmp = f"c40/tmp_q3_{agent}_{n}"
shutil.rmtree(tmp, ignore_errors=True)
os.makedirs(tmp + "/cand"); os.makedirs(tmp + "/base")
for s in seeds:
    if s in nobase:
        continue
    os.symlink(os.path.abspath(f"{out}/{s}.json"), f"{tmp}/cand/{s}.json")
    os.symlink(os.path.abspath(f"c40/dd1_v250/{s}.json"), f"{tmp}/base/{s}.json")
for cmd in (["python3", "dbg/an1209d/cmp_day.py", "c40/dev_day1209.json", tmp + "/cand", tmp + "/base"],
            ["python3", "dbg/an1209d/day_funnel.py", tmp + "/base", "--crew"],
            ["python3", "dbg/an1209d/day_funnel.py", tmp + "/cand", "--crew"],
            ["python3", "dbg/an1209d/lb_stats.py", tmp + "/cand"],
            ["python3", "dbg/an1209d/by_stats.py", tmp + "/cand"]):
    print("\n$", " ".join(cmd[1:]))
    r = subprocess.run(cmd, capture_output=True, text=True)
    print((r.stdout + r.stderr)[-3500:])
