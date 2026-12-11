"""Apply the pre-registered follow-up rule of c40/dev_crew1208.json once the dev screen is complete, write the follow-up
jobs and launch them (dev only).   python3 dbg/an1208/auto_followup.py"""
import json, os, subprocess, datetime, collections
import numpy as np
os.chdir("/root/swarm_dev")
CREW = {1: 0.45, 2: 0.35, 3: 0.13, 4: 0.05, 5: 0.02}
plan = json.load(open("c40/dev_crew1208.json"))
seeds = [(int(k), s) for k, v in plan["seeds"].items() for s in v]


def load(f):
    try:
        r = json.load(open(f))
    except Exception:  # noqa: BLE001
        return None
    return r if "truth_reports" in r else None


def mist(r):
    valid = {q["who"]["thief"] for q in r["truth_reports"] if q["verdict"] == "valid" and q.get("who")}
    return int(r["threats"]) - len(valid) + sum(1 for q in r["truth_reports"] if q["verdict"] != "valid")


B = {s: load(f"c40/dcrew_v228/{s}.json") for _k, s in seeds}
stat = {}
for a in ("v231", "v232", "v233"):
    C = {s: load(f"c40/dcrew_{a}/{s}.json") for _k, s in seeds}
    m = 0.0
    cov_loss = []
    for k in CREW:
        d = [mist(C[s]) - mist(B[s]) for kk, s in seeds if kk == k and B[s] is not None and C[s] is not None]
        if d:
            m += CREW[k] * float(np.mean(d))
        cov_loss += [B[s]["coverage"] - C[s]["coverage"] for kk, s in seeds if kk == k and B[s] is not None and C[s] is not None]
    stat[a] = (400 * m, float(np.mean(cov_loss)))
order = {"v231": 0, "v232": 1, "v233": 2}
best = min(stat, key=lambda a: stat[a][0])
ties = [a for a in stat if stat[a][0] <= stat[best][0] + 2.0]
base = min(ties, key=lambda a: (round(stat[a][1], 3), order[a]))
follow = {"v232": [("v235", "c40/dside_v235"), ("v237", "c40/dfit_v237")],
          "v231": [("v236", "c40/dside_v236"), ("v238", "c40/dfit_v238")],
          "v233": [("v239", "c40/dside_v239")]}[base]
now = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
msg = f"{now} workspace-86: dev screen complete; re-weighted diff vs v228 per 2000 (coverage loss): " + \
      ", ".join(f"{a} {stat[a][0]:+.1f} ({stat[a][1]:+.3f})" for a in sorted(stat)) + f"; base by the rule = {base}; follow-ups {[f[0] for f in follow]}"
print(msg)
json.dump(dict(base=base, follow=follow, stat=stat, made=now), open("c40/dfollow_decision.json", "w"), indent=1)
if os.environ.get("DRY") == "1":
    print("DRY: nothing written or launched")
else:
    jobs = "c40/jobs_dfollow.txt"
    subprocess.run(["python3", "dbg/an1208/mk_dev_jobs.py", jobs] + [f"{a}:{d}" for a, d in follow], check=True)
    subprocess.Popen(f"setsid nohup sh c40/run_c202m.sh {jobs} 88 > c40/jobs_dfollow.log 2>&1 &", shell=True)
    open("c40/k223_actions.log", "a").write(msg + f"; launched {jobs} (marker {jobs}.done). Dev only.\n")
    print("launched", jobs)
