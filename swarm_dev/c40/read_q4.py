"""Fixed read-out of queue q4 (v260 on the 865 day dev seeds, paired with the logged baseline of c40/dev_day1209.json):
python3 c40/read_q4.py N   -- refuses unless the first N jobs in queue order are all done."""
import os, sys, subprocess
n = int(sys.argv[1])
jobs = [l.split() for l in open("c40/jobs_q4.txt") if l.strip()][:n]
miss = [s for _a, o, s in jobs if not (os.path.exists(f"{o}/{s}.json") and os.path.getsize(f"{o}/{s}.json") > 0)]
if miss:
    print(f"first {n} jobs: {len(miss)} not done yet: no read-out"); sys.exit(1)
tmp = f"c40/tmp_q4_{n}"
os.makedirs(tmp, exist_ok=True)
for f in os.listdir(tmp):
    os.unlink(os.path.join(tmp, f))
for _a, o, s in jobs:
    os.symlink(os.path.abspath(f"{o}/{s}.json"), f"{tmp}/{s}.json")
for cmd in (["python3", "dbg/an1209d/cmp_day.py", "c40/dev_day1209.json", tmp],
            ["python3", "dbg/an1209d/day_funnel.py", tmp, "--crew"],
            ["python3", "dbg/an1209d/lb_stats.py", tmp],
            ["python3", "dbg/an1209d/by_stats.py", tmp]):
    print("\n$", " ".join(cmd)); sys.stdout.flush()
    out = subprocess.run(cmd, capture_output=True, text=True)
    print("\n".join((out.stdout + out.stderr).splitlines()[:40]))
